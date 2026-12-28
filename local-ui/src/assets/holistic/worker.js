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
let capturedAt;
model.onResults(result => {
  result.image?.close?.();
  postMessage({capturedAt, pose: result.poseLandmarks, face: result.faceLandmarks,
    left: result.leftHandLandmarks, right: result.rightHandLandmarks});
});
onmessage = async ({data: {bitmap, time}}) => {
  capturedAt = time;
  try {
    await ready;
    await model.send({image: bitmap});
  } catch (error) {
    console.error(error);
    postMessage({failed: true});
  } finally {
    bitmap.close();
  }
};
