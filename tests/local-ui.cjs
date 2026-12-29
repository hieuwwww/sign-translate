// Run against the Compose stack with playwright-core and its Chromium browser.
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const {chromium} = require('playwright-core');

const origin = 'http://127.0.0.1:8080';
const endpoint = `${origin}/api/translate`;
const dictionary = `${origin}/api/dictionary`;
const file = process.env.VSL_POSE || '.vsl/poses/mat-toi-bi-dau.pose';
const sentence = 'Mắt tôi bị đau.';

async function testLocalTranslation(page) {
  const outbound = [], posts = [], errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(() => {
    window.violations = [];
    document.addEventListener('securitypolicyviolation', e => window.violations.push(e.blockedURI));
  });
  await page.route('**/*', route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.protocol.startsWith('http') && url.origin !== origin) {
      outbound.push(url.href);
      return route.abort();
    }
    if (request.method() === 'POST' && request.url() !== dictionary) posts.push([request.url(), request.postDataJSON()]);
    return route.continue();
  });
  page.setDefaultTimeout(6000);
  await page.goto(origin + '/sign/translate/?spl=en&sil=ase', {waitUntil: 'networkidle'});
  const input = page.getByRole('textbox', {name: 'Tiếng Việt'});
  const action = name => page.getByRole('button', {name, exact: true});
  const viewer = page.locator('pose-viewer');
  const alert = page.getByRole('alert');
  const play = action('Phát');
  const pause = action('Tạm dừng');
  const speed = page.getByRole('combobox', {name: 'Tốc độ'});
  const waitForText = text => page.waitForFunction(value => document.querySelector('textarea').value === value, text);
  assert.equal(await input.count(), 1, 'Thiếu ô nhập Tiếng Việt');
  assert.equal(await page.locator('html').getAttribute('lang'), 'vi');
  assert.equal(await page.getByRole('combobox').count(), 0);
  await page.getByText('Ký hiệu miền Bắc (Thái Nguyên)', {exact: true}).waitFor();
  await action('Dịch').click();
  await alert.getByText(/nhập/i).waitFor();
  assert.ok(await input.evaluate(el => el === document.activeElement && el.ariaInvalid === 'true'));
  await input.fill('tôi');
  await page.waitForFunction(() => document.querySelector('textarea').ariaInvalid === 'false');
  await input.dispatchEvent('keydown', {key: 'Enter', ctrlKey: true, isComposing: true});
  await page.waitForFunction(() => !document.querySelector('section[aria-busy=true]'));
  assert.equal(await input.getAttribute('aria-describedby'), null);
  assert.equal(await alert.innerText(), '');
  assert.equal(posts.length, 0);
  await input.press('Control+Enter');
  await pause.waitFor();
  assert.deepEqual(posts, [[endpoint, {text: 'tôi'}]]);

  async function checkPreview(text, labels, signer = 'S010') {
    await input.fill(text);
    const pending = page.waitForResponse(endpoint);
    await action('Dịch').press('Enter');
    const response = await pending;
    assert.equal(response.status(), 200);
    assert.deepEqual(posts.at(-1), [endpoint, {text}]);
    const meta = JSON.parse(response.headers()['x-vsl-metadata']);
    assert.equal(meta.signer, signer);
    await page.getByText(labels, {exact: true}).waitFor();
    await pause.waitFor();
    await page.waitForFunction(() => document.querySelector('pose-viewer')?.currentTime > 0.1);
    const frames = await viewer.evaluate(async v => (await v.getPose()).body.frames.length);
    assert.equal(frames, meta.frames);
    assert.ok(frames > 1);
  }

  async function checkSpeed() {
    assert.equal(await speed.count(), 1, 'Thiếu bộ chọn Tốc độ');
    assert.equal(await speed.inputValue(), '0.75');
    assert.equal(await viewer.evaluate(v => v.playbackRate), 0.75);
    const before = posts.length;
    const url = await viewer.getAttribute('src');
    await speed.selectOption('0.5');
    assert.equal(await viewer.evaluate(v => v.playbackRate), 0.5);
    const measured = await viewer.evaluate(async v => {
      const start = performance.now(), t = v.currentTime;
      while (performance.now() - start < 500) await new Promise(requestAnimationFrame);
      const delta = v.currentTime - t;
      return (delta < 0 ? v.duration + delta : delta) * 1000 / (performance.now() - start);
    });
    assert.ok(measured > 0.35 && measured < 0.65, `Tốc độ thực tế ${measured}`);
    await pause.click();
    await play.waitFor();
    const time = await viewer.evaluate(v => v.currentTime);
    await speed.press('ArrowUp');
    assert.equal(await speed.inputValue(), '0.25');
    assert.deepEqual(await viewer.evaluate(v => [v.playbackRate, v.paused, v.currentTime]), [0.25, true, time]);
    assert.equal(await viewer.getAttribute('src'), url);
    assert.equal(posts.length, before);
    await play.click();
    await pause.waitFor();
  }

  await checkPreview(sentence, 'MẮT → TÔI → ĐAU');
  await checkSpeed();
  await pause.click();
  await play.waitFor();
  assert.equal(await viewer.evaluate(v => v.paused), true);
  const stopped = await viewer.evaluate(v => v.currentTime);
  await play.click();
  await page.waitForFunction(t => document.querySelector('pose-viewer').currentTime !== t, stopped);
  const blob = await viewer.getAttribute('src');
  await input.fill('Xin chào.');
  await viewer.waitFor({state: 'detached'});
  assert.equal(await page.evaluate(url => fetch(url).then(() => true, () => false), blob), false);
  await action('Dịch').click();
  await alert.getByText(/chưa có mẫu/i).waitFor();
  assert.equal(await input.inputValue(), 'Xin chào.');
  await checkPreview('Tôi không biết.', 'TÔI → BIẾT → KHÔNG');
  await checkPreview('Cái nào là của bạn?', 'CÁI → BẠN', 'S010_1');

  // Hold a completed response until an edit or a file selection has superseded it.
  async function whileTranslating(change) {
    const delayed = Promise.withResolvers();
    const intercepted = Promise.withResolvers();
    await page.route(endpoint, async route => {
      const response = await route.fetch();
      intercepted.resolve();
      await delayed.promise;
      await route.fulfill({response});
    }, {times: 1});
    await input.fill(sentence);
    await action('Dịch').click();
    await intercepted.promise;
    try {
      await change();
    } finally {
      delayed.resolve();
    }
  }
  await whileTranslating(() => input.fill('bác sĩ'));
  await checkPreview('bác sĩ', 'BÁC SĨ');
  await action('Xóa').click();
  await waitForText('');
  await viewer.waitFor({state: 'detached'});
  await page.route(endpoint, route => route.abort(), {times: 1});
  await input.fill(sentence);
  await action('Dịch').click();
  await alert.getByText(/kết nối/i).waitFor();
  assert.equal(await input.inputValue(), sentence);

  const count = posts.length;
  const picker = page.locator('input[type=file]');
  await whileTranslating(() => picker.setInputFiles({
    name: 'thiếu-khung.pose', mimeType: 'application/pose', buffer: fs.readFileSync(file).subarray(0, 1024),
  }));
  await alert.getByText(/không phát được/i).waitFor();
  assert.equal(await input.inputValue(), sentence);
  assert.equal(await input.getAttribute('aria-invalid'), 'false');
  assert.equal(await viewer.count(), 0);
  await picker.setInputFiles(file);
  await pause.waitFor();
  assert.equal(await viewer.evaluate(v => v.playbackRate), 0.25);
  assert.equal(await input.inputValue(), '');
  await action('Xóa').click();
  await page.evaluate(base64 => {
    const dataTransfer = new DataTransfer();
    const bytes = Uint8Array.from(atob(base64), c => c.charCodeAt(0));
    dataTransfer.items.add(new File([bytes], 'thử.pose'));
    document.querySelector('main').dispatchEvent(new DragEvent('drop', {dataTransfer, bubbles: true}));
  }, fs.readFileSync(file).toString('base64'));
  await pause.waitFor();
  await picker.setInputFiles({name: 'sai.pose', mimeType: 'application/pose', buffer: Buffer.from('bad')});
  await alert.getByText(/tệp/i).waitFor();
  assert.equal(posts.length, count);
  assert.deepEqual(await page.evaluate(() => window.violations), []);

  await page.setViewportSize({width: 390, height: 844});
  await page.reload({waitUntil: 'networkidle'});
  await action(sentence).click();
  await waitForText(sentence);
  await checkPreview('Tôi bị đau mắt.', 'TÔI → ĐAU → MẮT');
  assert.equal(await speed.inputValue(), '0.25');
  assert.equal(await viewer.evaluate(v => v.playbackRate), 0.25);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.setViewportSize({width: 320, height: 700});
  await page.emulateMedia({reducedMotion: 'reduce', colorScheme: 'dark'});
  await page.evaluate(() => localStorage.setItem('vsl.playbackRate', '999'));
  for (const blocked of [false, true]) {
    if (blocked) await page.addInitScript(() => Object.defineProperty(window, 'localStorage', {
      get() { throw new DOMException('Storage blocked', 'SecurityError'); },
    }));
    await page.reload();
    await page.getByRole('button', {name: /Xem thử/}).click();
    await play.waitFor();
    assert.equal(await speed.inputValue(), '0.75');
    await speed.selectOption('1.5');
    assert.deepEqual(await viewer.evaluate(v => [v.paused, v.playbackRate]), [true, 1.5]);
    await play.click();
    await pause.waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  }
  assert.deepEqual(await page.evaluate(() => window.violations), []);
  assert.deepEqual(errors, []);
  assert.deepEqual(outbound, []);
  console.log('OK: Vietnamese input, playback speed, errors, files, mobile, reduced motion, storage, 0 external requests');
}

async function testDictionary(page) {
  const outbound = [], queries = [], translations = [], errors = [];
  const media = id => `https://qipedc.moet.gov.vn/videos/${id}.mp4`;
  const mp4 = execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'color=c=blue:s=320x180:d=5',
    '-c:v', 'libx264', '-movflags', 'frag_keyframe+empty_moov', '-f', 'mp4', 'pipe:1']);
  page.setDefaultTimeout(6000);
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(() => {
    window.violations = [];
    document.addEventListener('securitypolicyviolation', e => window.violations.push(e.blockedURI));
  });
  await page.route('**/*', route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.protocol.startsWith('http') && url.origin !== origin) {
      outbound.push(url.href);
      return route.fulfill({contentType: 'video/mp4', body: mp4});
    }
    if (url.href === endpoint) translations.push(request.postDataJSON().text);
    if (url.href === dictionary) queries.push(request.postDataJSON().text);
    // Simulate a B3 catalog without any locally prepared QIPEDC pairs.
    if ([endpoint, dictionary].includes(url.href)) {
      return route.continue({headers: {...request.headers(), 'x-vsl-playback': 'paired'}});
    }
    return route.continue();
  });
  await page.goto(origin + '/sign/translate/');
  const input = page.getByRole('textbox', {name: 'Tiếng Việt'});
  const button = name => page.getByRole('button', {name, exact: true});
  const watch = page.getByRole('button', {name: /Xem video QIPEDC/});
  const pause = button('Tạm dừng');
  const play = button('Phát');
  const speed = page.getByRole('combobox', {name: 'Tốc độ'});
  const video = page.locator('video[src^="https://qipedc.moet.gov.vn/"]');
  const pose = page.locator('pose-viewer');
  const picker = page.locator('input[type=file]');
  const alert = page.getByRole('alert');
  async function submit(text) {
    await input.fill(text);
    await button('Dịch').click();
  }
  async function checkClip(id) {
    await video.waitFor();
    await pause.waitFor();
    await page.waitForFunction(() => document.querySelector('video[src^="https:"]')?.currentTime > 0.05);
    assert.equal(await video.evaluate(v => v.currentSrc), media(id));
    assert.equal(outbound.at(-1), media(id));
    assert.equal(await pose.isVisible(), false);
  }

  async function returnToPausedPose(rate) {
    // Let the viewer finish its scheduled redraw before comparing the paused frames.
    const frame = () => pose.locator('canvas').evaluate(async c => {
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return c.toDataURL();
    });
    await play.waitFor();
    const stopped = await pose.evaluate(v => v.currentTime);
    const before = await frame();
    assert.notEqual(before, 'data:,');
    await watch.click();
    await checkClip('W03990');
    await speed.selectOption(rate);
    await button('Quay lại bản xem thử').click();
    await pose.waitFor();
    assert.deepEqual(await pose.evaluate(v => [v.paused, v.currentTime, v.playbackRate]), [true, stopped, Number(rate)]);
    const after = await frame();
    assert.notEqual(after, 'data:,', 'Khung pose trống khi quay lại từ video');
    assert.ok(after === before, 'Phải hiện đúng khung đã dừng');
    assert.equal(await video.count(), 0);
  }

  await submit(sentence);
  await pause.waitFor();
  await speed.selectOption('0.5');
  await submit('ông bà');
  await watch.first().waitFor();
  assert.equal(await watch.count(), 1, 'Thiếu video từ điển QIPEDC cho ông bà');
  await page.getByRole('heading', {name: 'Từ điển QIPEDC'}).waitFor();
  await page.getByText(/Miền Bắc \(mã B\)/).waitFor();
  await page.getByText(/Là người sinh ra bố mẹ/).waitFor();
  assert.deepEqual(translations, [sentence, 'ông bà']);
  assert.deepEqual(queries, [sentence, 'ông bà']);
  assert.deepEqual(outbound, []);
  assert.equal(await video.count(), 0);
  await watch.press('Enter');
  await checkClip('D0151B');
  await testLoopDelay(video);
  assert.equal(await video.evaluate(v => v.playbackRate), 0.5);
  await pause.click();
  await play.waitFor();
  const time = await video.evaluate(v => v.currentTime);
  await speed.selectOption('0.25');
  assert.deepEqual(await video.evaluate(v => [v.playbackRate, v.paused, v.currentTime]), [0.25, true, time]);
  await play.click();
  await pause.waitFor();
  await speed.selectOption('1.25');
  assert.equal(await video.evaluate(v => v.playbackRate), 1.25);

  const oldVideo = await video.elementHandle();
  await submit('xin lỗi');
  await watch.waitFor();
  assert.deepEqual(await oldVideo.evaluate(v => [v.paused, v.hasAttribute('src')]), [true, false]);
  await pose.waitFor();
  const blob = await pose.getAttribute('src');
  assert.equal(await pose.evaluate(v => v.playbackRate), 1.25);
  await page.getByText(/Không ghi vùng/).waitFor();
  await page.waitForFunction(() => document.querySelector('pose-viewer').currentTime > 0.1);
  await pause.click();
  await returnToPausedPose('0.75');
  assert.equal(await pose.getAttribute('src'), blob);
  await play.click();
  await pause.waitFor();
  await watch.click();
  await checkClip('W03990');
  assert.equal(await pose.evaluate(v => v.paused), true);
  assert.deepEqual(translations, [sentence, 'ông bà', 'xin lỗi']);
  assert.deepEqual(queries, [sentence, 'ông bà', 'xin lỗi']);
  assert.deepEqual([...new Set(outbound)], [media('D0151B'), media('W03990')]);

  await page.setViewportSize({width: 320, height: 700});
  await page.emulateMedia({colorScheme: 'dark', reducedMotion: 'reduce'});
  await submit('xin lỗi');
  await watch.waitFor();
  await returnToPausedPose('0.5');
  await submit('đặc biệt');
  await watch.nth(1).waitFor();
  assert.equal(await watch.count(), 2);
  await watch.first().click();
  await checkClip('W01122B');
  await watch.last().click();
  await checkClip('W01122');
  await submit('thương yêu');
  await watch.nth(1).waitFor();
  await page.getByText('Như yêu thương.').waitFor();
  await watch.last().click();
  await checkClip('W03450B');
  const result = await page.locator('section').innerText();
  assert.match(result, /W03450B.*Như yêu thương\..*W03373B/s, 'Nghĩa của mẫu đang phát phải nằm trước mẫu khác');
  await page.setViewportSize({width: 850, height: 700});
  const inline = await Promise.all([page.getByText('Tốc độ', {exact: true}), speed, pause].map(async control => {
    const box = await control.boundingBox();
    return box.y + box.height / 2;
  }));
  assert.ok(Math.max(...inline) - Math.min(...inline) < 3, 'Giữ tốc độ cạnh nút phát ở kích thước máy tính bảng');
  await page.setViewportSize({width: 320, height: 700});
  await submit('ngày thành lập Quân đội Nhân dân Việt Nam');
  await watch.waitFor();
  await watch.click();
  await pause.waitFor();
  assert.ok(await page.evaluate(() => [...document.querySelectorAll('video, section button, select, section strong')]
    .every(el => el.getBoundingClientRect().left >= 0 && el.getBoundingClientRect().right <= innerWidth)));

  await button('cấp cứu').click();
  await button('Dịch').click();
  await watch.waitFor();
  await page.route(media('W00432'), route => route.abort(), {times: 1});
  await watch.click();
  await page.getByText(/Không phát được video/).waitFor();
  await page.getByText(/Cứu chữa gấp/).waitFor();
  assert.equal(await input.inputValue(), 'cấp cứu');
  assert.equal(await page.getByRole('link', {name: /tại nguồn/}).getAttribute('href'), media('W00432'));
  await button('Thử lại').click();
  await checkClip('W00432');

  // Normalization groups these entries, but the noun and verb have different spellings.
  await submit('lượm');
  await watch.nth(1).waitFor();
  const labels = () => page.locator('section').getByText(/^[Ll]ượm$/).allInnerTexts();
  const choices = await labels();
  await page.route(media('W02084'), route => route.abort(), {times: 1});
  await watch.last().click();
  await button('Thử lại').waitFor();
  assert.deepEqual({choices, failed: await labels()}, {choices: ['Lượm', 'lượm'], failed: ['lượm', 'Lượm']});
  await button('Thử lại').click();
  await checkClip('W02084');
  assert.deepEqual(await labels(), ['lượm', 'Lượm']);

  await submit('mệt không');
  await alert.getByText(/Chưa có mẫu/).waitFor();
  const before = queries.length;
  for (const [status, code] of [[409, 'blocked'], [422, 'invalid_text'], [503, 'unavailable'], [404, 'other']]) {
    await page.route(endpoint, route => route.fulfill({status, json: {code, message: 'Không dịch được.'}}), {times: 1});
    await submit('ông bà');
    await alert.getByText('Không dịch được.').waitFor();
    assert.equal(await watch.count(), 0);
    assert.equal(queries.length, before);
  }
  await page.route(dictionary, route => route.fulfill({status: 503, json: {code: 'unavailable'}}), {times: 2});
  for (const text of ['ông bà', 'xin lỗi']) {
    await submit(text);
    await alert.getByText(/Không tra được QIPEDC/).waitFor();
    assert.equal(await input.inputValue(), text);
  }
  await pose.waitFor();
  await play.waitFor();

  // A second local lookup, even one that follows a decoded pose, belongs to the old input.
  for (const url of [dictionary, media('W03990')]) {
    const intercepted = page.waitForRequest(url), release = Promise.withResolvers();
    await page.route(url, async route => {
      await release.promise;
      await route.abort();
    }, {times: 1});
    await submit('xin lỗi');
    if (url !== dictionary) await watch.click();
    await intercepted;
    await picker.setInputFiles(file);
    await page.locator('section').getByText('Tệp trên máy', {exact: true}).waitFor();
    release.resolve();
    await play.waitFor();
    assert.equal(await video.count(), 0);
    assert.equal(await watch.count(), 0);
    assert.equal(await alert.innerText(), '');
    assert.equal(await input.inputValue(), '');
    assert.equal(await pose.evaluate(v => v.paused), true);
  }
  assert.deepEqual(await page.evaluate(() => window.violations), []);
  assert.deepEqual(errors, []);
  console.log('OK: QIPEDC exact matches, opt-in playback, variants, pose switch, retry, stale responses, 320px');
}

// Seek close to the end, but let the player actually finish and restart on its own.
async function testLoopDelay(player, changeRate = false) {
  const result = await player.evaluate(async (el, change) => {
    const isVideo = el instanceof HTMLVideoElement;
    const once = name => new Promise(resolve => el.addEventListener(name, resolve, {once: true}));
    const end = once(isVideo ? 'ended' : 'ended$');
    el.currentTime = el.duration - 0.08;
    await end;
    const start = performance.now(), time = el.currentTime, speed = el.playbackRate;
    const restart = once(isVideo ? 'play' : 'play$');
    if (change) {
      const select = document.querySelector('#speed');
      select.value = '1.5';
      select.dispatchEvent(new Event('change'));
    }
    await new Promise(resolve => setTimeout(resolve, 250));
    const held = el.paused && el.currentTime === time && Math.abs(time - el.duration) < 0.001;
    await restart;
    return {ms: performance.now() - start, held, speed, from: el.currentTime};
  }, changeRate, {timeout: 4000});
  assert.ok(result.held && result.from < 0.08 && result.ms >= 470 && result.ms < 850, JSON.stringify(result));
  console.log(`  ${await player.evaluate(v => v.tagName)} ${result.speed}×: ${Math.round(result.ms)} ms`);
}

async function testLateMetadata(page) {
  page.setDefaultTimeout(6000);
  await page.clock.install();
  const release = Promise.withResolvers();
  await page.route(`${origin}/api/videos/*.mp4`, async route => {
    await release.promise;
    await route.continue();
  }, {times: 1});
  await page.goto(origin + '/sign/translate/');
  const input = page.getByRole('textbox');
  const button = name => page.getByRole('button', {name, exact: true});
  await input.fill('xin lỗi');
  await input.press('Control+Enter');
  await button('Phát').waitFor();
  await page.locator('pose-viewer').evaluate(v => v.currentTime = 1.25);
  await button('Video').click();
  await page.getByRole('progressbar', {name: 'Đang tải bản quay'}).waitFor();
  await page.clock.fastForward(16000);
  await button('Thử lại').waitFor();
  // The first attempt finishes late while its error is still on screen.
  release.resolve();
  const ready = () => page.waitForFunction(() => document.querySelector('video').readyState >= 2);
  await ready();
  await button('Thử lại').click();
  await ready();
  const [paused, time] = await page.locator('video').evaluate(v => [v.paused, v.currentTime]);
  assert.ok(paused && Math.abs(time - 1.25) <= 1/30, `Sau khi thử lại: paused=${paused}, t=${time}`);
  console.log('OK: paused position survives a timeout and late video metadata');
}

async function testPairedPlayback(page) {
  const errors = [], local = [], outbound = [];
  page.setDefaultTimeout(6000);
  page.on('pageerror', e => errors.push(e.message));
  const paired = `${origin}/api/videos/*.mp4`;
  const release = Promise.withResolvers();
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.protocol.startsWith('http') && url.origin !== origin) {
      outbound.push(url.href);
      return route.abort();
    }
    if (url.pathname.startsWith('/api/videos/')) local.push({url: url.href, range: route.request().headers().range});
    return route.continue();
  });
  await page.route(paired, async route => {
    await release.promise;
    await route.fallback();
  }, {times: 1});
  await page.goto(origin + '/sign/translate/');
  const pose = page.locator('pose-viewer'), video = page.locator('video');
  const input = page.getByRole('textbox');
  const button = name => page.getByRole('button', {name, exact: true});
  const showPose = button('Pose'), showVideo = button('Video');
  const pause = button('Tạm dừng'), play = button('Phát');
  const speed = page.getByRole('combobox', {name: 'Tốc độ'});
  const picker = page.locator('input[type=file]');
  const submit = async text => {
    await input.fill(text);
    const pending = page.waitForResponse(endpoint);
    await input.press('Control+Enter');
    const result = await pending;
    assert.equal(result.request().headers()['x-vsl-playback'], 'compose');
    return JSON.parse(result.headers()['x-vsl-metadata']);
  };
  const sameFrame = async (el, t) => assert.ok(Math.abs(await el.evaluate(v => v.currentTime) - t) <= 1/30);
  const playing = el => el.evaluate(v => !v.paused);
  const nearEnd = el => el.evaluate(v => new Promise(resolve => {
    v.addEventListener(v instanceof HTMLVideoElement ? 'ended' : 'ended$', () => resolve(v.currentTime), {once: true});
    v.currentTime = v.duration - 0.08;
  }));
  const meta = await submit('xin lỗi');
  await pause.waitFor();
  await page.getByText(/Bản xem thử · Thiếu nét mặt/).waitFor();
  assert.equal(await showPose.getAttribute('aria-pressed'), 'true');
  assert.equal(await showVideo.getAttribute('aria-pressed'), 'false');
  assert.equal(await video.getAttribute('preload'), 'auto');
  assert.equal(await video.evaluate(v => v.src), `${origin}/api/videos/${meta.video_id}.mp4`);
  assert.equal(await playing(video), false);
  await page.waitForFunction(() => document.querySelector('pose-viewer').currentTime > 0.15);
  assert.equal(await playing(pose), true);
  const ratio = await pose.locator('canvas').evaluate(c => c.width / c.height);
  assert.ok(Math.abs(ratio - 16/9) < 0.02, `canvas ${ratio}`);
  // S010 stays in the middle of this shot. Drawing the hip-relative 3D layer
  // as image coordinates creates a second red skeleton in the top-left corner.
  const stray = await pose.locator('canvas').evaluate(c => {
    const pixels = c.getContext('2d').getImageData(0, 0, c.width / 4, c.height).data;
    return pixels.some((v, i) => i % 4 === 1 && v < 120);
  });
  assert.equal(stray, false, 'Khung xương ngoài vùng người ký');
  const original = await video.elementHandle();
  await showVideo.press('Enter');
  assert.equal(await playing(pose), false);
  const pendingTime = await pose.evaluate(v => v.currentTime);
  await showPose.press('Space');
  await page.waitForFunction(t => document.querySelector('pose-viewer').currentTime > t, pendingTime);
  await pause.click();
  const t = await pose.evaluate(v => v.currentTime);
  await showVideo.click();
  release.resolve();
  await page.waitForFunction(() => document.querySelector('video')?.readyState >= 2);
  await sameFrame(video, t);
  assert.equal(await playing(video), false);
  await speed.selectOption('0.25');
  await showPose.click();
  await sameFrame(pose, t);
  assert.equal(await playing(pose), false);
  assert.equal(await pose.evaluate(v => v.playbackRate), 0.25);
  await play.click();
  await showVideo.click();
  await page.waitForFunction(() => !document.querySelector('video').paused);
  assert.equal(await playing(pose), false);
  assert.equal(await video.evaluate(v => v.playbackRate), 0.25);
  await pause.click();
  const vTime = await video.evaluate(v => v.currentTime);
  await showPose.click();
  await sameFrame(pose, vTime);
  assert.ok(await original.evaluate(v => v === document.querySelector('video')));
  // Chromium may seek to the MP4 trailer for metadata, then resume at a
  // non-zero offset. Only a second load from the beginning is a duplicate.
  assert.deepEqual([...new Set(local.map(r => r.url))], [`${origin}/api/videos/${meta.video_id}.mp4`]);
  assert.equal(local.filter(r => !r.range || r.range.startsWith('bytes=0-')).length, 1);
  await play.click();
  await testLoopDelay(pose, true);
  await showVideo.click();
  await testLoopDelay(video);
  const last = await nearEnd(video);
  await pause.click();
  await video.evaluate(v => new Promise(resolve => setTimeout(resolve, 600)));
  assert.equal(await playing(video), false);
  await sameFrame(video, last);
  await play.click();
  await page.waitForFunction(() => document.querySelector('video').currentTime < 0.5);
  await nearEnd(video);
  await showPose.click();
  assert.ok(await pose.evaluate(v => !v.paused && v.currentTime < 0.5));
  // A finished pose ends one frame before its MP4 duration. Keep that last
  // frame when paused, but an explicit replay must start at zero immediately.
  const heldPose = await nearEnd(pose);
  await speed.selectOption('0.25');
  await pause.click();
  await showVideo.click();
  await sameFrame(video, heldPose);
  assert.equal(await playing(video), false);
  await play.click();
  const replay = await video.evaluate(v => v.currentTime);
  assert.ok(replay < 0.2, `Phát lại sau khi đổi chế độ bắt đầu tại ${replay}`);
  await showPose.click();
  await speed.selectOption('1.5');
  await nearEnd(pose);
  const old = await pose.elementHandle();
  await picker.setInputFiles(file);
  await pause.waitFor();
  assert.equal(await showVideo.count(), 0);
  await testLoopDelay(pose);
  assert.equal(await playing(old), false);
  await nearEnd(pose);
  const privateFile = await pose.elementHandle();
  await input.fill('sửa');
  await pose.waitFor({state: 'detached'});
  await page.setViewportSize({width: 320, height: 700});
  await page.emulateMedia({reducedMotion: 'reduce', colorScheme: 'dark'});
  await page.route(paired, route => route.abort(), {times: 1});
  await submit('xin lỗi');
  await play.waitFor();
  assert.equal(await playing(pose), false);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await showVideo.click();
  await button('Thử lại').click();
  await page.waitForFunction(() => document.querySelector('video')?.readyState >= 2);
  assert.equal(await playing(video), false);
  await showPose.click();
  await play.click();
  await page.waitForFunction(() => document.querySelector('pose-viewer').currentTime > 0.2);
  assert.equal(await playing(privateFile), false);
  await submit(sentence);
  await play.waitFor();
  assert.equal(await showPose.count(), 0);
  assert.equal(await video.count(), 0);
  await original.evaluate(v => v.dispatchEvent(new Event('error')));
  assert.equal(await button('Thử lại').count(), 0);
  assert.deepEqual(outbound, []);
  assert.deepEqual(errors, []);
  console.log('OK: paired preload, sync, 500 ms hold, cancel, retry, keyboard, 320px, reduced motion');
}

async function testComposition(page) {
  page.setDefaultTimeout(8000);
  const errors = [], outbound = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => { if (/^https?:/.test(r.url()) && !r.url().startsWith(origin)) outbound.push(r.url()); });
  await page.goto(origin + '/sign/translate/');
  const input = page.getByRole('textbox');
  const button = name => page.getByRole('button', {name, exact: true});
  const pose = page.locator('pose-viewer');
  const caption = page.locator('.caption');
  const submit = async text => {
    await input.fill(text);
    const pending = page.waitForResponse(endpoint);
    await button('Dịch').click();
    return pending;
  };
  const composed = await submit('tôi không uống');
  assert.equal(composed.status(), 200, 'Câu mới không ghép được');
  await caption.getByText('TÔI → UỐNG → KHÔNG').waitFor();
  assert.match(await caption.innerText(), /Bản ghép thử · Chưa duyệt nghĩa/);
  assert.equal(await pose.count(), 1);
  await page.waitForFunction(() => document.querySelector('pose-viewer')?.currentTime > 0.1);
  assert.equal(await page.locator('video').count(), 0);
  for (const [text, rule, order] of [
    ['tôi không uống nước', 'negative', 'TÔI → NƯỚC → UỐNG → KHÔNG'],
    ['Tôi không uống sữa.', 'negative', 'TÔI → SỮA → UỐNG → KHÔNG'],
    ['Tôi uống nước.', 'object', 'TÔI → NƯỚC → UỐNG'],
    ['hôm qua tôi uống nước', 'object', 'HÔM QUA → TÔI → NƯỚC → UỐNG'],
    ['Tôi hôm qua uống nước', 'object', 'HÔM QUA → TÔI → NƯỚC → UỐNG'],
    ['Tôi uống nước hôm qua.', 'object', 'HÔM QUA → TÔI → NƯỚC → UỐNG'],
    ['Hôm qua, tôi đã không uống nước.', 'negative', 'HÔM QUA → TÔI → NƯỚC → UỐNG → KHÔNG'],
    ['Hôm qua ai uống nước?', 'question', 'HÔM QUA → NƯỚC → UỐNG → AI'],
    ['Ai uống nước?', 'question', 'NƯỚC → UỐNG → AI'],
    ['Hai quả táo', 'number', 'QUẢ TÁO → 2'],
  ]) {
    const response = await submit(text);
    assert.equal(response.status(), 200, text);
    assert.equal(JSON.parse(response.headers()['x-vsl-metadata']).rule, rule, text);
    await caption.getByText(order, {exact: true}).waitFor();
    assert.match(await caption.innerText(), /Bản ghép thử · Chưa duyệt nghĩa/);
    await page.waitForFunction(() => document.querySelector('pose-viewer')?.currentTime > 0.1);
    assert.equal(await page.locator('video').count(), 0);
  }
  await submit('Tôi không có nước.');
  await caption.getByText('TÔI → KHÔNG CÓ → NƯỚC', {exact: true}).waitFor();
  assert.match(await caption.innerText(), /Theo thứ tự tiếng Việt/);
  await submit('tôi không uống?');
  await caption.getByText(/Theo thứ tự tiếng Việt/).waitFor();
  await submit('tôi uống XYZ');
  await page.getByRole('alert').getByText(/XYZ/).waitFor();
  assert.equal(await pose.count(), 0);
  const meta = JSON.parse((await submit('ông bà')).headers()['x-vsl-metadata']);
  await caption.getByText(/D0151B/).waitFor();
  // Dense triangulation used to paint the entire face solid maroon.
  const faceFill = await pose.locator('canvas').evaluate(c => {
    const pixels = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    let count = 0;
    for (let i = 0; i < pixels.length; i += 4) if (pixels[i] === 128 && pixels[i+1] === 0) count++;
    return count / (c.width * c.height);
  });
  assert.ok(faceFill > 0 && faceFill < .007, `Vùng mặt bị tô đặc: ${faceFill}`);
  assert.equal(await button('Pose').getAttribute('aria-pressed'), 'true');
  assert.equal(await page.locator('video').getAttribute('src'), `/api/videos/${meta.video_id}.mp4`);
  await button('Video').click();
  await page.waitForFunction(() => document.querySelector('video')?.currentTime > 0.05);
  await submit('đặc biệt');
  await caption.getByText(/W01122B/).waitFor();
  const original = await page.locator('video').getAttribute('src');
  await button('Xem bản W01122').click();
  await caption.getByText(/W01122 · Không ghi vùng/).waitFor();
  assert.notEqual(await page.locator('video').getAttribute('src'), original);
  await submit('xin lỗi');
  await button('Xem bản W03990').click();
  await caption.getByText(/W03990/).waitFor();
  await button('Quay lại bản xem thử').click();
  await caption.getByText(/ViSign · S010/).waitFor();
  await page.setViewportSize({width: 320, height: 700});
  await submit('ông bà uống nước');
  await caption.getByText(/D0151B/).waitFor();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  assert.deepEqual(outbound, []);
  assert.deepEqual(errors, []);
  console.log('OK: new sentences, missing terms, local QIPEDC pairs, region and variant selection');
}

async function testCamera(page) {
  const posts = [], errors = [], external = [], models = [];
  page.setDefaultTimeout(12000);
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', request => {
    if (request.method() === 'POST') posts.push([request.url(), request.postDataJSON()]);
    if (request.url().includes('/holistic/')) models.push(request.url());
    if (/^https?:/.test(request.url()) && !request.url().startsWith(origin)) external.push(request.url());
  });
  await page.goto(origin + '/sign/translate/');
  const input = page.getByRole('textbox');
  const button = name => page.getByRole('button', {name, exact: true});
  const swap = button('Đổi chiều');
  await input.fill('Tôi không uống.');
  assert.equal(await swap.count(), 1, 'Thiếu nút đổi chiều webcam');
  assert.deepEqual(models, []);
  await page.evaluate(() => {
    window.tracks = [];
    window.constraints = [];
    window.cameraMode = 'denied';
    navigator.mediaDevices.getUserMedia = async constraints => {
      window.constraints.push(constraints);
      if (window.cameraMode === 'denied') throw new DOMException('Denied', 'NotAllowedError');
      const canvas = document.createElement('canvas');
      canvas.width = 640;
      canvas.height = 360;
      const stream = canvas.captureStream(30);
      if (window.sourceVideo) {
        // A physical webcam keeps producing frames even before the user starts signing.
        const ctx = canvas.getContext('2d');
        const draw = () => {
          if (!stream.active) return;
          ctx.drawImage(window.sourceVideo, 0, 0, 640, 360);
          ctx.fillRect(0, 0, 1, 1); // invalidate the cached video frame while paused
          requestAnimationFrame(draw);
        };
        draw();
      }
      window.tracks.push(stream.getVideoTracks()[0]);
      if (window.cameraMode === 'late') await new Promise(resolve => window.givePermission = resolve);
      return stream;
    };
  });
  await swap.press('Enter');
  const start = button('Bật camera');
  await start.waitFor();
  assert.equal(await page.evaluate(() => window.constraints.length), 0);
  await start.click();
  await page.getByRole('alert').getByText(/quyền/).waitFor();
  await page.evaluate(() => window.cameraMode = 'late');
  await start.click();
  await page.waitForFunction(() => window.givePermission);
  await swap.click();
  await input.waitFor(); // component destroyed before the permission promise resolves
  await page.evaluate(() => window.givePermission());
  await page.waitForFunction(() => window.tracks[0].readyState === 'ended');
  assert.equal(await input.inputValue(), 'Tôi không uống.');
  const response = await page.request.post(endpoint, {data: {text: 'ông bà'}, headers: {'X-VSL-Playback': 'compose'}});
  const meta = JSON.parse(response.headers()['x-vsl-metadata']);
  await page.evaluate(async id => {
    window.cameraMode = 'granted';
    const v = window.sourceVideo = document.createElement('video');
    v.muted = true;
    v.src = `/api/videos/${id}.mp4`;
    await new Promise((resolve, reject) => { v.onloadeddata = resolve; v.onerror = () => reject(Error('Thiếu MP4 D0151B')); });
  }, meta.video_id);
  await swap.click();
  await start.click();
  const record = button('Bắt đầu ký');
  await page.waitForFunction(() => document.querySelector('.camera-input canvas')?.width === 640 ||
    document.querySelector('.camera-input [role=alert]')?.textContent, null, {timeout: 45000});
  assert.equal(await page.locator('.camera-input [role=alert]').textContent(), '', 'Không chạy được MediaPipe');
  assert.ok(models.some(url => url.endsWith('.wasm')));
  assert.deepEqual(posts, []);
  await record.click();
  await page.evaluate(async () => {
    const v = window.sourceVideo;
    v.playbackRate = .8;
    const ended = new Promise(resolve => v.onended = resolve);
    await v.play(); await ended;
  });
  assert.deepEqual(posts, []);
  await button('Kết thúc').click();
  await page.waitForFunction(() => document.querySelector('.suggestion') || document.querySelector('[role=alert]')?.textContent);
  assert.equal(posts.length, 1, await page.locator('main').innerText());
  const [[url, data]] = posts;
  assert.equal(url, origin + '/api/suggest');
  assert.deepEqual(Object.keys(data).sort(), ['frames', 'times']);
  assert.equal(data.frames.length, data.times.length);
  assert.ok(data.frames.length >= 5 && data.frames.every(f => f.length === 44 && f.every(point => point.length === 3)));
  assert.ok(data.times.every((t, i) => !i || t > data.times[i-1]));
  assert.ok(data.frames.some(f => f.slice(2).some(point => point[2] > 0)));
  const results = await page.locator('.suggestion strong').allTextContents();
  console.log('  MediaPipe D0151B:', data.frames.length, 'frames, suggestions:', results);
  assert.ok(results.includes('ông bà') && results.length <= 3, await page.locator('main').innerText());
  assert.equal(new Set(results).size, results.length);
  const row = page.locator('.suggestion').first();
  await row.getByRole('button', {name: /Xem mẫu/}).click();
  await page.waitForFunction(() => document.querySelector('.camera-results video')?.readyState >= 2);
  await row.getByRole('button', {name: /Chọn/}).click();
  await page.locator('output').getByText(results[0], {exact: true}).waitFor();
  await button('Bỏ qua').click();
  await row.waitFor({state: 'detached'});
  await page.setViewportSize({width: 320, height: 700});
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await button('Tắt camera').click();
  await start.waitFor();
  assert.equal(await page.evaluate(() => window.tracks.at(-1).readyState), 'ended');
  await start.click();
  await record.waitFor({timeout: 45000});
  const held = Promise.withResolvers(), release = Promise.withResolvers();
  await page.route(`${origin}/api/suggest`, async route => {
    held.resolve();
    await release.promise;
    await route.fulfill({json: {suggestions: [{id: 'D0151B', word: 'phản hồi cũ'}]}});
  });
  await record.click();
  // Use observed overlay frames instead of assuming a particular device FPS.
  await page.evaluate(async () => {
    const ctx = document.querySelector('.camera-input canvas').getContext('2d');
    const clear = ctx.clearRect.bind(ctx);
    let remaining = 7;
    await new Promise(resolve => {
      ctx.clearRect = (...args) => { clear(...args); if (!--remaining) resolve(); };
    });
  });
  const cancelled = page.waitForEvent('requestfailed', request => request.url() === `${origin}/api/suggest`);
  await button('Kết thúc').click();
  await held.promise;
  await swap.click();
  await input.waitFor();
  release.resolve();
  await cancelled;
  assert.equal(await page.evaluate(() => window.tracks.at(-1).readyState), 'ended');
  assert.equal(posts.length, 2);
  assert.equal(await page.getByText('phản hồi cũ').count(), 0);
  assert.ok(await page.evaluate(() => window.constraints.every(c => c.audio === false && c.video)));
  assert.equal(await input.inputValue(), 'Tôi không uống.');
  assert.deepEqual(errors, []);
  assert.deepEqual(external, []);
  console.log('OK: webcam, delayed/denied permission, local model and landmarks only, suggestions, teardown');
}

(async () => {
  const browser = await chromium.launch();
  try {
    await testCamera(await browser.newPage());
    await testComposition(await browser.newPage());
    await testLateMetadata(await browser.newPage({reducedMotion: 'reduce'}));
    await testPairedPlayback(await browser.newPage({viewport: {width: 1360, height: 840}}));
    await testDictionary(await browser.newPage({viewport: {width: 1360, height: 840}}));
    await testLocalTranslation(await browser.newPage({viewport: {width: 1360, height: 840}}));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
