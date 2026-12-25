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
    return route.continue();
  });
  await page.goto(origin + '/sign/translate/');
  const input = page.getByRole('textbox', {name: 'Tiếng Việt'});
  const button = name => page.getByRole('button', {name, exact: true});
  const watch = page.getByRole('button', {name: /Xem video QIPEDC/});
  const pause = button('Tạm dừng');
  const play = button('Phát');
  const speed = page.getByRole('combobox', {name: 'Tốc độ'});
  const video = page.locator('video');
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
    await page.waitForFunction(() => document.querySelector('video')?.currentTime > 0.05);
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
  assert.deepEqual(queries, ['ông bà']);
  assert.deepEqual(outbound, []);
  assert.equal(await video.count(), 0);
  await watch.press('Enter');
  await checkClip('D0151B');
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
  assert.deepEqual(queries, ['ông bà', 'xin lỗi']);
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

(async () => {
  const browser = await chromium.launch();
  try {
    await testDictionary(await browser.newPage({viewport: {width: 1360, height: 840}}));
    await testLocalTranslation(await browser.newPage({viewport: {width: 1360, height: 840}}));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
