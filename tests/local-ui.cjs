// Run against the Compose stack with playwright-core and its Chromium browser.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {chromium} = require('playwright-core');

const origin = 'http://127.0.0.1:8080';
const endpoint = `${origin}/api/translate`;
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
    if (request.method() === 'POST') posts.push([request.url(), request.postDataJSON()]);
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

  const file = process.env.VSL_POSE || '.vsl/poses/mat-toi-bi-dau.pose';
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

(async () => {
  const browser = await chromium.launch();
  try {
    await testLocalTranslation(await browser.newPage({viewport: {width: 1360, height: 840}}));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
