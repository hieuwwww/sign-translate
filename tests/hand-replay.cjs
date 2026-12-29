// Replay a local reference through the actual webcam worker. Run against Compose.
// VSL_HANDS points to an optional local @mediapipe/hands distribution for comparison.
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright-core');
const origin = 'http://127.0.0.1:8080';

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const outside = [];
    await page.context().route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== origin) {
        outside.push(url.href);
        return route.abort();
      }
      if (process.env.VSL_HANDS && url.pathname.startsWith('/bench-hands/')) {
        return route.fulfill({path: path.join(process.env.VSL_HANDS, path.basename(url.pathname))});
      }
      return route.continue();
    });
    await page.goto(origin + '/sign/translate/');
    const source = await page.request.post(origin + '/api/translate', {
      data: {text: 'má (giống: mẹ)'}, headers: {'X-VSL-Playback': 'compose'},
    });
    const {entry, video_id, fps} = JSON.parse(source.headers()['x-vsl-metadata']);
    assert.equal(entry, 'W02110');
    if (process.env.VSL_HANDS) await page.addScriptTag({url: origin + '/bench-hands/hands.js'});
    const rows = await page.evaluate(async ({video_id, fps}) => {
      const video = document.createElement('video');
      video.muted = true;
      video.src = `/api/videos/${video_id}.mp4`;
      await new Promise((ok, fail) => { video.onloadeddata = ok; video.onerror = () => fail(Error('MP4')); });
      const results = [];
      for (const scene of ['normal', 'small', 'soft', 'mirror', 'soft-mirror']) {
        const worker = new Worker('assets/holistic/worker.js');
        const detect = (bitmap, time) => new Promise((resolve, reject) => {
          worker.onerror = e => reject(Error(e.message));
          worker.onmessage = ({data}) => data.failed ? reject(Error('worker failed')) : resolve(data);
          worker.postMessage({bitmap, time}, [bitmap]);
        });
        const canvas = document.createElement('canvas');
        const w = canvas.width = 640, h = canvas.height = 360;
        const ctx = canvas.getContext('2d');
        const frames = [], times = [], hits = [], extra = [], latencies = [], contactMs = [];
        const mirror = scene.endsWith('mirror');
        let separate, hands;
        if (window.Hands) {
          separate = new Hands({locateFile: name => location.origin + '/bench-hands/' + name});
          separate.setOptions({maxNumHands: 2, modelComplexity: 1, selfieMode: false});
          separate.onResults(r => { hands = r.multiHandLandmarks || []; r.image?.close?.(); });
        }
        for (let i = 0; i < 81; i += 2) {
          video.currentTime = (i + .25) / fps;
          await new Promise(resolve => video.onseeked = resolve);
          ctx.fillStyle = '#236e84';
          ctx.fillRect(0, 0, w, h);
          ctx.save();
          if (scene.startsWith('soft')) ctx.filter = 'blur(1.35px)';
          if (mirror) { ctx.translate(w, 0); ctx.scale(-1, 1); }
          if (scene === 'small') ctx.drawImage(video, 120, 67, 400, 225);
          else ctx.drawImage(video, 0, 0, w, h);
          ctx.restore();
          const start = performance.now();
          const result = await detect(await createImageBitmap(canvas), i * 1000 / fps);
          if (i) latencies.push(performance.now() - start);
          const point = p => p ? [p.x * w, p.y * h, p.visibility ?? 1] : [0, 0, 0];
          const hand = arr => Array.from({length: 21}, (_, j) => point(arr?.[j]));
          const {pose, left, right} = result;
          const expected = mirror ? left : right;
          const other = mirror ? right : left;
          if (i >= 42 && i < 60) {
            contactMs.push(latencies.at(-1));
            if (expected?.length === 21 && Math.abs(expected[0].x - .5) < .10 &&
                Math.abs(expected[0].y - .47) < .12) hits.push(i);
            if (other?.length) extra.push(i);
          }
          times.push(i / fps);
          frames.push([point(pose?.[11]), point(pose?.[12]), ...hand(left), ...hand(right)]);
          if (separate) {
            await separate.send({image: canvas});
            if (i >= 42 && i < 60 && hands.some(h => h.length === 21)) {
              results.push({scene, independentFrame: i});
            }
          }
        }
        worker.terminate();
        if (separate) await separate.close();
        const response = await fetch('/api/suggest', {method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({frames, times})});
        const body = await response.json();
        results.push({scene, hits, extra, contactFrames: contactMs.length,
          idleHands: frames.slice(0, 10).filter(row => row.slice(2).some(p => p[2])).length,
          contactMedianMs: Math.round(contactMs.sort((a,b) => a-b)[4]),
          slowestMs: Math.round(Math.max(...latencies)),
          medianMs: Math.round(latencies.sort((a,b) => a-b)[20]),
          suggestions: body.suggestions?.map(s => `${s.word}:${s.id}`) ?? body.message});
      }
      return results;
    }, {video_id, fps});
    const counts = rows.filter(r => r.hits);
    if (process.env.VSL_HANDS) for (const row of counts) {
      row.independentHits = rows.filter(r => r.scene === row.scene && r.independentFrame).length;
    }
    console.log(JSON.stringify(counts, null, 2));
    assert.deepEqual(outside, []);
    assert.ok(counts[0].hits.length >= 7, 'Mất tay ở đoạn chạm má');
    assert.ok(counts[0].suggestions.includes('mẹ:W02110'), 'Thiếu mẹ trong ba gợi ý');
    for (const row of counts) {
      assert.equal(row.idleHands, 0, `Tay giả khi chưa bắt đầu: ${row.scene}`);
      if (row.scene.startsWith('soft')) {
        assert.ok(row.hits.length >= 7, `Mất tay sát má khi mờ: ${row.scene}`);
        assert.deepEqual(row.extra, [], 'Báo sai bên khi dò bù');
      }
    }
    assert.ok(counts[2].suggestions.includes('mẹ:W02110'), 'Không nhận ra mẹ khi mờ');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
