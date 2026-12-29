// Isolate the two legacy MediaPipe runtimes: they both own self.Module.
importScripts('hands.js');
const model = new Hands({locateFile: name => new URL(name, self.location.href).href});
model.setOptions({modelComplexity: 1, maxNumHands: 2, selfieMode: false, useCpuInference: true});
// 0.4.1675469240 tries to importScripts even the .tflite in a classic worker.
// Only import JS; modelComplexity loads the weights via fetch. As in Holistic,
// wire the OffscreenCanvas GL context to the texture uploader in worker mode.
const runtime = model.h;
const files = runtime.h.files;
runtime.h.files = options => files(options).filter(file => !file.data);
model.onResults(result => {
  result.image?.close?.();
  postMessage(result.multiHandLandmarks || []);
});
model.initialize().then(() => {
  runtime.K ??= runtime.i.GL.currentContext.GLctx;
  onmessage = async ({data: bitmap}) => {
    try {
      await model.send({image: bitmap});
    } catch {
      postMessage(null);
    } finally {
      bitmap.close();
    }
  };
  postMessage('ready');
}).catch(() => postMessage(null));
