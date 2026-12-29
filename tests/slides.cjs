// Run directly with playwright-core, without Docker, models or source media.
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const {chromium} = require('playwright-core');

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({offline: true, reducedMotion: 'reduce'});
    const errors = [], requests = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => requests.push(r.url()));
    const file = pathToFileURL(path.resolve(__dirname, '../docs/vsl-slides.html')).href;
    await page.goto(file);
    const slides = page.locator('main > section');
    const active = page.locator('main > section:visible');
    const count = await slides.count();
    assert.ok(count > 1);
    const content = (await slides.allInnerTexts()).join(' ');
    for (const fact of ['2.606', '2.793', '10.000', 'W02110', 'W02144', '0/9', '9/9', 'phản chiếu']) {
      assert.ok(content.includes(fact), `Thiếu bằng chứng: ${fact}`);
    }
    assert.match(content, /ký liên tục[\s\S]{0,100}chưa triển khai/i);
    assert.match(content, /dự kiến[\s\S]*CTC/i);
    const next = page.getByRole('button', {name: 'Trang sau'});
    const prev = page.getByRole('button', {name: 'Trang trước'});
    assert.ok(await prev.isDisabled());
    await next.click();
    assert.ok(await slides.nth(1).isVisible());
    await page.keyboard.press('n');
    assert.ok(await page.getByRole('dialog').isVisible());
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('Escape');
    assert.ok(await slides.nth(1).isVisible());
    await page.keyboard.press('End');
    assert.ok(await next.isDisabled());
    assert.ok(await active.getByRole('link').count() >= 7);
    await page.keyboard.press('PageUp');
    assert.ok(await slides.nth(count - 2).isVisible());
    await page.reload();
    assert.ok(await slides.nth(count - 2).isVisible(), 'Phải giữ trang khi tải lại');
    for (const [width, height] of [[1920, 1080], [1366, 768], [1024, 768], [768, 1024], [390, 844], [320, 568]]) {
      await page.setViewportSize({width, height});
      await page.keyboard.press('Home');
      for (let i = 0; i < count; i++) {
        assert.equal(await active.count(), 1);
        assert.ok(await slides.nth(i).isVisible());
        const fit = await active.evaluate(s => {
          const nav = document.querySelector('nav').getBoundingClientRect();
          const area = document.querySelector('main');
          const last = Math.max(...[...s.querySelectorAll('*')].map(el => el.getBoundingClientRect().bottom));
          return [document.documentElement.scrollWidth <= innerWidth && area.scrollWidth <= area.clientWidth + 1,
            nav.bottom <= innerHeight + 1 && nav.top >= 0,
            last <= nav.top + 1 && area.scrollHeight <= area.clientHeight + 1];
        });
        assert.ok(fit[0] && fit[1] && (width < 1000 || fit[2]), `${width}×${height} trang ${i + 1}: ${fit}`);
        await page.keyboard.press('ArrowRight');
      }
      console.log(`OK: ${width}×${height}, ${count} trang`);
    }
    await page.emulateMedia({media: 'print'});
    assert.equal(await active.count(), count);
    const pdf = await page.pdf({preferCSSPageSize: true, printBackground: true});
    assert.equal(pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)?.length, count, 'Mỗi slide phải in trọn một trang');
    assert.deepEqual(errors, []);
    assert.deepEqual([...new Set(requests)], [file], 'Tệp trình chiếu phải tự chứa mọi tài nguyên');
    console.log(`OK: file:// ngoại tuyến, bàn phím, ghi chú, nguồn, PDF ${count} trang`);
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
