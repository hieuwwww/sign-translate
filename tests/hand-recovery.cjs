// Run the classic worker with deterministic detector outputs, including occlusion.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {test} = require('node:test');

const source = fs.readFileSync(require.resolve('../local-ui/src/assets/holistic/worker.js'), 'utf8');
const point = (x, visibility = 1) => ({x, y: .4, visibility});
const hand = x => Array.from({length: 21}, () => point(x));

async function detect({leftWrist, rightWrist, left, right, candidates}) {
  const pose = Array.from({length: 33}, () => point(.5));
  pose[11] = point(.3);
  pose[12] = point(.7);
  pose[15] = leftWrist;
  pose[16] = rightWrist;
  let output, modelTime;
  const context = {
    importScripts() {}, setTimeout, clearTimeout,
    Holistic: class {
      h = {K: {}, send: async (input, time) => {
        modelTime = time;
        this.callback({poseLandmarks: pose, leftHandLandmarks: left, rightHandLandmarks: right});
      }};
      setOptions() {}
      async initialize() {}
      onResults(callback) { this.callback = callback; }
      async send(input) { return this.h.send(input); }
    },
    Worker: class {
      constructor() { queueMicrotask(() => this.onmessage({data: 'ready'})); }
      postMessage() { this.onmessage({data: candidates}); }
    },
    postMessage(result) { output = result; },
  };
  vm.runInNewContext(source, context);
  await context.onmessage({data: {bitmap: {width: 640, height: 360, close() {}}, time: 100}});
  assert.equal(output.capturedAt, 100);
  assert.equal(modelTime, output.capturedAt, 'Use the frame clock in milliseconds for landmark smoothing');
  return output;
}

test('do not copy a visible hand to the opposite side when its body and hand wrists disagree', async () => {
  const left = hand(.59);
  const frame = await detect({leftWrist: point(.5), rightWrist: point(.62), left, candidates: [hand(.5)]});
  assert.equal(frame.left, left);
  assert.equal(frame.right, undefined);
});

test('abstain on crossing wrists even if one wrist is just outside the near-face area', async () => {
  const frame = await detect({leftWrist: point(.82), rightWrist: point(.92), candidates: [hand(.86)]});
  assert.equal(frame.left, undefined);
  assert.equal(frame.right, undefined);
});

test('ignore a duplicate, keep a valid hand and accept the other unique wrist', async () => {
  const left = hand(.26), right = hand(.55);
  const frame = await detect({leftWrist: point(.25), rightWrist: point(.55), left, candidates: [hand(.26), right]});
  assert.equal(frame.left, left);
  assert.equal(frame.right, right);
});

test('a low-confidence wrist cannot block a good match or receive a hand', async () => {
  const left = hand(.53);
  const frame = await detect({leftWrist: point(.52), rightWrist: point(.54, .1), candidates: [left]});
  assert.equal(frame.left, left);
  assert.equal(frame.right, undefined);
});
