// The pinned Holistic runtime loads its WASM, graph and weights relative to
// this classic worker. Only one bitmap is in flight; no frame queue or storage.
importScripts('holistic.js');
const model = new Holistic({locateFile: name => new URL(name, self.location.href).href});
model.setOptions({modelComplexity: 0, smoothLandmarks: true, selfieMode: false, useCpuInference: true});
const ready = model.initialize().then(() => {
  // @mediapipe/holistic 0.5.1675471629 creates an OffscreenCanvas in a worker
  // but only assigns the texture uploader's GL context on the window path.
  const runtime = model.h;
  runtime.K ??= runtime.i.GL.currentContext.GLctx;
});
let detection;
model.onResults(result => {
  result.image?.close?.();
  detection = {pose: result.poseLandmarks, face: result.faceLandmarks,
    left: result.leftHandLandmarks, right: result.rightHandLandmarks};
});

// Warm the optional detector during camera start, not during a short sign.
// One bitmap at a time. An unsupported nested worker or a missing model must
// never prevent Holistic from returning its own measurements.
let hands, available = false, pending;
function disableHands() {
  available = false;
  hands?.terminate();
  pending?.([]);
}
try {
  hands = new Worker('../hands/worker.js');
  hands.onerror = event => { event.preventDefault(); disableHands(); };
  hands.onmessage = ({data}) => {
    if (data === 'ready') available = true;
    else if (Array.isArray(data)) pending?.(data);
    else disableHands();
  };
} catch { disableHands(); }

async function recover(frame, bitmap) {
  const {pose} = frame;
  if (!available || !pose || ![0, 11, 12].every(i => pose[i]?.visibility >= .4)) return;
  const {width, height} = bitmap;
  const distance = (a, b) => Math.hypot((a.x - b.x) * width, (a.y - b.y) * height);
  const scale = distance(pose[11], pose[12]);
  const sides = [['left', 15], ['right', 16]];
  const reliable = sides.filter(([, i]) => pose[i]?.visibility >= .4);
  const missingNearFace = ([side, i]) => !frame[side]?.length && distance(pose[i], pose[0]) < scale;
  if (!reliable.some(missingNearFace)) return;
  const found = await new Promise(resolve => {
    const timeout = setTimeout(disableHands, 600);
    pending = result => { clearTimeout(timeout); pending = undefined; resolve(result); };
    try { hands.postMessage(bitmap, [bitmap]); } catch { disableHands(); }
  });
  // Handedness labels assume a mirrored feed. Match physical wrists instead,
  // abstaining on overlapping wrists or duplicate detections of the same hand.
  for (const hand of found) {
    if (hand.length !== 21 || sides.some(([s]) => frame[s]?.length && distance(frame[s][0], hand[0]) < .2 * scale)) continue;
    const close = reliable.filter(([, i]) => distance(pose[i], hand[0]) < .35 * scale);
    if (close.length === 1 && missingNearFace(close[0])) frame[close[0][0]] = hand;
  }
}

onmessage = async ({data: {bitmap, time}}) => {
  try {
    await ready;
    detection = undefined;
    // The pinned Holistic.send wrapper drops the timestamp. Its runtime takes
    // milliseconds; smooth by frame time, not by how fast this device decodes.
    await model.h.send({image: bitmap}, time);
    if (!detection) throw new Error('Missing Holistic result');
    await recover(detection, bitmap);
    postMessage({capturedAt: time, ...detection});
  } catch (error) {
    console.error(error);
    postMessage({failed: true});
  } finally {
    bitmap.close();
  }
};
