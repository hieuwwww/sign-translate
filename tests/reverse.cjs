// Real video files, browser landmark worker and Compose API. Optional VSL_EVIDENCE records
// the visible demo locally; do not publish the source video or the recording.
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {chromium} = require('playwright-core');

const origin = 'http://127.0.0.1:8080';
const evidence = process.env.VSL_EVIDENCE;
const media = path.resolve(__dirname, '../.vsl/qipedc/media');
const video = code => fs.readFileSync(path.join(media, code + '.mp4'));
const digest = buffer => createHash('sha256').update(buffer).digest('hex');
const original = process.env.VSL_TEST_MP4 ? fs.readFileSync(process.env.VSL_TEST_MP4) : video('D0140');
assert.equal(digest(original), 'df165e3ec644311721665c3bda084f8463465ee6598fa38b9f80ac25bb23cf5d');

(async () => {
  const browser = await chromium.launch();
  try {
    const size = {width: 1260, height: 840};
    const page = await browser.newPage({viewport: size, recordVideo: evidence ? {dir: evidence, size} : undefined});
    page.setDefaultTimeout(45000);
    const requests = [], outside = [], errors = [], cases = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => {
      if (/^https?:/.test(request.url()) && new URL(request.url()).origin !== origin) outside.push(request.url());
      if (request.method() === 'POST') requests.push(request);
    });
    await page.addInitScript(() => {
      window.urls = new Set();
      const make = URL.createObjectURL, revoke = URL.revokeObjectURL;
      URL.createObjectURL = file => { const url = make(file); if (file instanceof File) window.urls.add(url); return url; };
      URL.revokeObjectURL = url => { window.urls.delete(url); revoke(url); };
      window.cameraRequests = 0;
      // Fragmented MP4 may update its estimated duration after a seek. The
      // sampling grid must remain uniform across the entire file.
      document.addEventListener('loadeddata', e => {
        if (e.target.matches('.camera-frame video')) window.durationAtLoad = e.target.duration;
      }, true);
      navigator.mediaDevices.getUserMedia = async () => { window.cameraRequests++; throw new Error('Unexpected camera'); };
    });
    const button = name => page.getByRole('button', {name, exact: true});
    const mode = name => page.getByRole('radio', {name, exact: true});
    const alert = page.locator('.camera-input [role=alert]');
    const pick = async (buffer, name = 'doan-ky.mp4', mimeType = 'video/mp4') => {
      const chooser = page.waitForEvent('filechooser');
      await button('Mở video').click();
      await (await chooser).setFiles({name, mimeType, buffer});
    };
    const verify = async (code, endpoint, buffer, expected, refs, name, mimeType) => {
      const count = requests.length;
      await pick(buffer, name, mimeType);
      await page.getByRole('progressbar').waitFor();
      await button('Đóng video').or(button('Mở video')).waitFor({timeout: 90000});
      assert.equal(requests.length, count + 1, await page.locator('main').innerText());
      const request = requests.at(-1), data = request.postDataJSON();
      assert.equal(request.url(), origin + '/api/' + endpoint);
      assert.deepEqual(Object.keys(data).sort(), ['frames', 'times']);
      assert.equal(data.frames.length, data.times.length);
      assert.ok(data.frames.every(f => f.length === 44 && f.every(p => p.length === 3 && p.every(Number.isFinite))));
      const duration = await page.locator('.camera-frame video').evaluate(v =>
        Number.isFinite(window.durationAtLoad) ? window.durationAtLoad : v.duration);
      assert.ok(Number.isFinite(duration) && duration > 0);
      assert.equal(data.times.length, Math.ceil(duration * 15));
      assert.ok(data.times.every((t, i) => Math.abs(t - (i + .5) * duration / data.times.length) < 1e-6));
      const {suggestions, signwriting} = await (await request.response()).json();
      assert.ok(signwriting?.fsw.startsWith('M'), 'Thiếu chuỗi SignWriting của lượt vừa ký');
      assert.equal(signwriting.times.length, signwriting.fsw.split(' ').length);
      assert.ok(signwriting.times.every((t, i) => data.times.includes(t) && (!i || t > signwriting.times[i - 1])));
      const draft = page.locator('.signwriting');
      await draft.locator('summary').first().click();
      assert.equal(await draft.locator('svg').count(), signwriting.times.length);
      // A solid glyph has a visible outline but may have no background fill.
      assert.ok(await draft.locator('svg text:not(.fill)').evaluateAll(async nodes => {
        await document.fonts.ready;
        return nodes.length && document.fonts.check('30px SuttonLine') && nodes.every(node => node.getBBox().width > 0);
      }));
      assert.equal(await draft.locator('code').textContent(), signwriting.fsw);
      if (expected) {
        assert.equal(await alert.textContent(), '');
        assert.equal(await page.locator('.suggestion strong').first().innerText(), expected);
        if (refs) {
          assert.deepEqual(suggestions[0].references, refs);
          for (const ref of refs) assert.ok((await page.locator('.camera-results').innerText()).includes(ref));
        }
      } else {
        assert.deepEqual(suggestions, []);
        assert.match(await alert.textContent(), /Chưa nhận ra câu/);
      }
      const item = {code, sha256: digest(buffer), duration, frames: data.frames.length, endpoint, suggestions, events: signwriting.times.length};
      cases.push(item);
      console.log(JSON.stringify(item));
      if (evidence) await page.screenshot({path: path.join(evidence, `${endpoint}-${code}.png`), fullPage: true});
      if (code === 'D0140') {
        await page.locator('.camera-frame video').evaluate(async v => {
          if (!v.controls) throw Error('Thiếu chức năng xem lại');
          const ended = new Promise(resolve => v.onended = resolve);
          await v.play(); await ended;
        });
        if (evidence) await page.screenshot({path: path.join(evidence, 'result.png'), fullPage: true});
      }
      await button('Đóng video').click();
      await button('Mở video').waitFor();
      assert.equal(await page.evaluate(() => window.urls.size), 0);
      assert.equal(await page.locator('.suggestion').count(), 0);
      assert.equal(await draft.count(), 0);
    };
    await page.goto(origin + '/sign/translate/');
    await button('Đổi chiều').click();
    await button('Bật camera').waitFor();
    assert.match(await page.locator('.camera-input input[type=file]').getAttribute('accept'), /video\/\*|\.webm/);
    assert.ok(await mode('Một từ').isChecked());
    // Non-seekable ffmpeg output lacks Duration/Cues, as with some MediaRecorder files.
    const webm = execFileSync('ffmpeg', ['-loglevel', 'error', '-i', path.join(media, 'W02144.mp4'),
      '-vf', 'scale=640:-2', '-an', '-c:v', 'libvpx', '-threads', '2', '-deadline', 'realtime', '-b:v', '1M',
      '-f', 'webm', 'pipe:1'], {maxBuffer: 8e6});
    await verify('cheek-webm', 'suggest', webm, 'má', null, 'đoạn ký.WEBM', 'video/webm');
    const mov = execFileSync('ffmpeg', ['-loglevel', 'error', '-i', path.join(media, 'W00325.mp4'),
      '-an', '-c:v', 'copy', '-movflags', 'frag_keyframe+empty_moov', '-f', 'mov', 'pipe:1'], {maxBuffer: 8e6});
    await verify('father-mov', 'suggest', mov, 'bố', null, 'đoạn ký.mov', 'video/quicktime');
    await mode('Cả câu').check();
    await verify('D0140', 'sentence', original, 'Bạn ấy yêu tôi.', ['D0142', 'D0138']);
    const masked = execFileSync('ffmpeg', ['-loglevel', 'error', '-i', process.env.VSL_TEST_MP4 || path.join(media, 'D0140.mp4'),
      '-vf', 'drawbox=x=iw*0.62:y=0:w=iw*0.38:h=ih*0.19:color=black:t=fill', '-an', '-map_metadata', '-1',
      '-c:v', 'libx264', '-crf', '17', '-threads', '2', '-movflags', 'frag_keyframe+empty_moov', '-f', 'mp4', 'pipe:1'], {maxBuffer: 8e6});
    await verify('masked', 'sentence', masked, 'Bạn ấy yêu tôi.', ['D0142', 'D0138']);
    await verify('D0142', 'sentence', video('D0142'), 'Bạn ấy yêu bạn.', ['D0142']);
    await verify('D0138', 'sentence', video('D0138'), 'Bạn yêu tôi.', ['D0138']);
    await verify('W02110', 'sentence', video('W02110'), null);
    const mother = requests.at(-1).postDataJSON();
    // A separate integration check for segmentation. These are three isolated
    // recordings concatenated locally, not an independent signed sentence.
    const labels = ['TÔI', 'ĐỌC', 'ĐƯỢC'];
    const clips = labels.flatMap(w => ['-i', path.resolve(__dirname,
      `../.vsl/ViSign-v1/${w}/region_03/S010/front/${w}_region_03_S010.mp4`)]);
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'vsl-sequence-'));
    try {
      const file = path.join(tmp, 'joined.mp4');
      execFileSync('ffmpeg', ['-loglevel', 'error', ...clips, '-filter_complex', '[0:v][1:v][2:v]concat=n=3:v=1:a=0',
        '-an', '-c:v', 'libx264', '-threads', '2', file]);
      await verify('joined-201', 'sentence', fs.readFileSync(file), 'Tôi đọc được.', labels.map(w => `S010:${w}`));
      assert.deepEqual(cases.at(-1).suggestions[0].labels, labels);
    } finally { fs.rmSync(tmp, {recursive: true, force: true}); }
    await page.setViewportSize({width: 360, height: 740});
    await mode('Một từ').check();
    await verify('W02110', 'suggest', video('W02110'), 'mẹ');
    // Reopening the same file with a fresh worker must not smooth landmarks
    // according to how long the previous frame took to process.
    const replay = requests.at(-1).postDataJSON();
    assert.deepEqual(replay.times, mother.times);
    const drift = Math.max(...replay.frames.flatMap((frame, i) => frame.map(([x, y], j) =>
      Math.hypot(x - mother.frames[i][j][0], y - mother.frames[i][j][1]))));
    assert.ok(drift < .1, `Same W02110 frames, landmark drift: ${drift} px`);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const reject = async (buffer, name, mimeType, message) => {
      await pick(buffer, name, mimeType);
      // Consecutive failures may have the same alert until Angular renders.
      await page.waitForFunction(() => window.urls.size === 0);
      await alert.getByText(message).waitFor();
      assert.equal(requests.length, cases.length);
    };
    await reject(Buffer.from('corrupt'), 'broken.webm', 'video/webm', /Không đọc được video/);
    const audio = execFileSync('ffmpeg', ['-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc', '-t', '1', '-f', 'webm', 'pipe:1']);
    await reject(audio, 'sound.webm', 'video/webm', /Không đọc được video/);
    for (const seconds of ['0.1', '10']) {
      const clip = execFileSync('ffmpeg', ['-loglevel', 'error', '-f', 'lavfi', '-i', 'color=size=32x32',
        '-t', seconds, '-c:v', 'libvpx', '-threads', '2', '-f', 'webm', 'pipe:1']);
      await reject(clip, 'duration.webm', 'video/webm', /0,3 đến 8 giây/);
    }
    await page.locator('.camera-input input[type=file]').evaluate(input => {
      const files = new DataTransfer();
      files.items.add(new File([new ArrayBuffer(100 * 1024 * 1024 + 1)], 'large.webm', {type: 'video/webm'}));
      input.files = files.files;
      input.dispatchEvent(new Event('change'));
    });
    await alert.getByText(/100 MiB/).waitFor();
    await pick(webm, 'cancel.webm', 'video/webm');
    await page.getByRole('progressbar').waitFor();
    await button('Hủy').click();
    await button('Mở video').waitFor();
    assert.equal(await page.evaluate(() => window.urls.size), 0);
    await pick(original);
    await page.getByRole('progressbar').waitFor();
    await button('Đổi chiều').click();
    await page.getByRole('textbox').waitFor();
    assert.deepEqual(await page.evaluate(() => [window.urls.size, window.cameraRequests]), [0, 0]);
    assert.equal(requests.length, cases.length);
    await page.setViewportSize(size);
    // Use the same public video as the source of an emulated camera. Only the
    // camera hardware is simulated; the worker, capture loop and API are real.
    await page.evaluate(async base64 => {
      const v = window.source = document.createElement('video');
      v.muted = true;
      v.src = 'data:video/mp4;base64,' + base64;
      await new Promise((ok, fail) => { v.onloadeddata = ok; v.onerror = fail; });
      navigator.mediaDevices.getUserMedia = async ({audio}) => {
        if (audio !== false) throw Error('micro');
        const canvas = document.createElement('canvas');
        canvas.width = 640; canvas.height = 360;
        const ctx = canvas.getContext('2d');
        const stream = window.stream = canvas.captureStream(30);
        function draw() {
          if (!stream.active) return;
          ctx.drawImage(v, 0, 0, 640, 360); ctx.fillRect(0, 0, 1, 1);
          requestAnimationFrame(draw);
        }
        draw();
        return stream;
      };
    }, original.toString('base64'));
    await button('Đổi chiều').click();
    await mode('Cả câu').check();
    await button('Bật camera').click();
    await button('Bắt đầu ký').click();
    await page.evaluate(async () => {
      const v = window.source;
      v.playbackRate = .65;
      const ended = new Promise(resolve => v.onended = resolve);
      await v.play(); await ended;
    });
    assert.equal(requests.length, cases.length);
    await button('Kết thúc').click();
    await page.waitForFunction(() => document.querySelector('.suggestion') || document.querySelector('[role=alert]')?.textContent);
    assert.equal(requests.at(-1).url(), origin + '/api/sentence');
    assert.equal(await alert.textContent(), '');
    assert.equal(await page.locator('.suggestion strong').first().innerText(), 'Bạn ấy yêu tôi.');
    const webcam = {frames: requests.at(-1).postDataJSON().frames.length, result: await page.locator('.suggestion strong').first().innerText(),
      events: await page.locator('.signwriting svg').count()};
    assert.ok(webcam.events > 1);
    await button('Tắt camera').click();
    await button('Bật camera').waitFor();
    assert.equal(await page.locator('.signwriting').count(), 0);
    assert.ok(await page.evaluate(() => !window.stream.active));
    assert.deepEqual(outside, []);
    assert.deepEqual(errors, []);
    if (evidence) fs.writeFileSync(path.join(evidence, 'reverse.json'), JSON.stringify({cases, webcam, outside, errors}, null, 2));
    console.log('OK: MP4, WebM, MOV, controls, cleanup, local landmarks, camera replay', webcam);
    const recording = page.video();
    await page.close();
    if (recording) console.log('Recording:', await recording.path());
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
