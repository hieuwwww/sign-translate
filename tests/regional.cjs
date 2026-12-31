// Integration check with the local Compose stack, VnCoreNLP and imported QIPEDC pairs.
const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');

const origin = 'http://127.0.0.1:8080';

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.setDefaultTimeout(12000);
    await page.goto(origin + '/sign/translate/', {waitUntil: 'networkidle'});
    const button = name => page.getByRole('button', {name, exact: true});
    const input = page.getByRole('textbox', {name: 'Tiếng Việt'});
    const region = page.getByRole('combobox', {name: 'Vùng ký hiệu'});
    const caption = page.locator('.caption');
    const viewer = page.locator('pose-viewer');
    const translate = async text => {
      await input.fill(text);
      await button('Dịch').click();
    };
    assert.equal(await region.count(), 1, 'Thiếu bộ chọn vùng ký hiệu');
    assert.equal(await region.inputValue(), 'B');
    await translate('đặc biệt');
    await caption.getByText(/W01122B · Miền Bắc/).waitFor();
    await button('Video').click();
    await page.locator('video:visible').waitFor();

    // Release a real Trung response only after the Nam request has finished.
    const held = Promise.withResolvers(), release = Promise.withResolvers(), sent = Promise.withResolvers();
    await page.route(origin + '/api/translate', async route => {
      const response = await route.fetch();
      held.resolve(JSON.parse(response.headers()['x-vsl-metadata']).entry);
      await release.promise;
      await route.fulfill({response});
      sent.resolve();
    }, {times: 1});
    await region.selectOption('T');
    await page.getByRole('progressbar', {name: 'Đang tải ký hiệu'}).waitFor();
    assert.equal(await held.promise, 'W01122T');
    assert.equal(await page.locator('video').count(), 0);
    await region.selectOption('N');
    await caption.getByText(/W01122N · Miền Nam/).waitFor();
    release.resolve();
    await sent.promise;
    await button('Xem bản W01122').waitFor();
    assert.match(await caption.innerText(), /W01122N/);
    assert.equal(await button('Pose').getAttribute('aria-pressed'), 'true');
    await page.waitForFunction(() => document.querySelector('pose-viewer')?.currentTime > 0);
    await button('Xem bản W01122').click();
    await caption.getByText(/W01122 · Không ghi vùng/).waitFor();
    await region.selectOption('T');
    await caption.getByText(/W01122T · Miền Trung/).waitFor();
    await button('Xem bản W01122').waitFor();
    await translate('Ai nói thế?');
    await caption.getByText('NÓI → AI', {exact: true}).waitFor();
    assert.match(await caption.innerText(), /Theo thứ tự ký hiệu của câu mẫu ViSign/);
    assert.doesNotMatch(await caption.innerText(), /Theo thứ tự tiếng Việt/);
    assert.equal(await button('Video').count(), 0);
    await translate('Chạy!');
    await caption.getByText(/W00501/).waitFor();
    assert.doesNotMatch(await caption.innerText(), /Có thể khác người ký/);
    assert.equal(await button('Pose').getAttribute('aria-pressed'), 'true');
    await page.waitForFunction(() => document.querySelector('video')?.readyState >= 2);
    await button('Video').click();
    await page.locator('video:visible').waitFor();
    await translate('Hôm qua, tôi đi học!');
    await caption.getByText('HÔM QUA → TÔI → ĐI HỌC', {exact: true}).waitFor();
    assert.match(await caption.innerText(), /Theo thứ tự tiếng Việt/);
    await translate('tôi đặc biệt');
    await caption.getByText(/Thái Nguyên.*W01122T.*miền Trung/i).waitFor();
    await translate('viết bằng bút chì');
    await page.getByRole('alert').getByText(/Chưa có mẫu để ghép: bút chì\./).waitFor();
    await page.getByText('viết bút chì', {exact: true}).waitFor();
    await page.getByText(/viết · bằng · bút chì/).waitFor();
    assert.equal(await viewer.count(), 0);
    assert.equal(await page.locator('video').count(), 0);
    await page.setViewportSize({width: 320, height: 700});
    await page.emulateMedia({colorScheme: 'dark'});
    await translate('Tôi đi bằng xe đạp');
    await caption.getByText('TÔI → ĐI → XE ĐẠP', {exact: true}).waitFor();
    assert.equal(await page.getByText('viết bút chì', {exact: true}).count(), 0);
    assert.ok(await region.evaluate(el => el.getBoundingClientRect().right <= innerWidth && document.documentElement.scrollWidth <= innerWidth));
    await button('Đổi chiều').click();
    await page.locator('app-camera').waitFor();
    assert.equal(await region.count(), 0);
    await button('Đổi chiều').click();
    assert.equal(await region.inputValue(), 'T');
    assert.deepEqual(errors, []);
    console.log('OK: regions, stale response, dictionary, fallback, compounds, gloss and mobile');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
