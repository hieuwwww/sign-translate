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
    const jump = page.getByRole('combobox', {name: 'Chọn trang'});
    const titles = await jump.locator('option').allTextContents();
    for (const topic of [/mục tiêu/i, /kiến trúc/i, /dữ liệu/i, /duyệt/i, /MP4/, /SignWriting/, /D0140/, /giới hạn/i]) {
      assert.ok(titles.some(t => topic.test(t)), `Thiếu mục trong điều hướng báo cáo dự án: ${topic}`);
    }
    await jump.selectOption({index: titles.findIndex(t => t.includes('D0140'))});
    assert.match(await active.innerText(), /Bạn ấy yêu tôi\./);
    assert.equal(await active.getByRole('link', {name: /D0140/}).getAttribute('href'),
      'https://qipedc.moet.gov.vn/videos/D0140.mp4');
    await jump.selectOption({index: 0});
    await jump.blur();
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
    if (await page.evaluate(() => document.fullscreenEnabled)) {
      await page.getByRole('button', {name: 'Toàn màn hình'}).click();
      await page.getByRole('button', {name: 'Thu nhỏ'}).click();
      await page.waitForFunction(() => !document.fullscreenElement);
    }
    await page.keyboard.press('End');
    assert.ok(await next.isDisabled());
    const links = await active.getByRole('link').evaluateAll(anchors => anchors.map(a => a.href));
    assert.ok(links.some(url => url.startsWith('https://github.com/sign/translate/')));
    assert.ok(links.some(url => url.includes('sutton-signwriting')));
    for (const code of ['D0140', 'D0138', 'D0142']) {
      assert.ok(links.includes(`https://qipedc.moet.gov.vn/videos/${code}.mp4`), `Thiếu nguồn: ${code}`);
    }
    await page.keyboard.press('PageUp');
    assert.ok(await slides.nth(count - 2).isVisible());
    await page.reload();
    assert.ok(await slides.nth(count - 2).isVisible(), 'Phải giữ trang khi tải lại');
    const pages = [], notes = [];
    for (const [width, height] of [[1920, 1080], [1366, 768], [1024, 768], [768, 1024], [390, 844], [320, 568]]) {
      await page.setViewportSize({width, height});
      await page.keyboard.press('Home');
      for (let i = 0; i < count; i++) {
        assert.equal(await active.count(), 1);
        assert.ok(await slides.nth(i).isVisible());
        if (width === 1366) {
          pages.push(await active.innerText());
          await page.keyboard.press('n');
          const note = (await page.getByRole('dialog').locator('#script').innerText()).trim();
          assert.ok(note, `Trang ${i+1} thiếu ghi chú`);
          notes.push(note);
          await page.keyboard.press('Escape');
        }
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
    const content = pages.join(' ');
    for (const fact of ['Thái Nguyên', 'VnCoreNLP', 'W02110', 'phản chiếu', 'sự kiện', 'FSW', 'nháp',
      'Một từ', 'Cả câu', 'webcam', 'lọc', 'pose', 'giả lập', 'che chữ', 'D0142', 'D0138']) {
      assert.ok(content.includes(fact), `Thiếu bằng chứng trên màn hình: ${fact}`);
    }
    assert.doesNotMatch([...pages, ...notes].join(' '),
      /\d\.\d{3}|\d+\/\d+\b|\b\d+([,.]\d+)?\s*(?:ms|giây|khung|clip|mẫu|nhãn|cặp|MiB|bước|chuỗi|nhóm|đầu vào|sự kiện|câu khớp)|(?:dòng|ngưỡng) \d+/i,
      'Đưa số đo chi tiết vào ghi chép kỹ thuật, kể cả trong ghi chú');
    assert.doesNotMatch(content, /Dịch câu ký liên tục: chưa triển khai|Chưa có bộ giải mã câu/i);
    assert.match(content, /dự kiến[\s\S]*CTC/i);
    await page.emulateMedia({media: 'print'});
    assert.equal(await active.count(), count);
    const pdf = await page.pdf({path: process.env.VSL_SLIDES_PDF, preferCSSPageSize: true, printBackground: true});
    assert.equal(pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)?.length, count, 'Mỗi slide phải in trọn một trang');
    assert.deepEqual(errors, []);
    assert.deepEqual([...new Set(requests)], [file], 'Tệp trình chiếu phải tự chứa mọi tài nguyên');
    console.log(`OK: file:// ngoại tuyến, bàn phím, ghi chú, nguồn, PDF ${count} trang`);
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
