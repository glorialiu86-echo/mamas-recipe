// One short-lived, same-origin worker per selection. Never send image pixels out.
self.onmessage = async ({data}) => {
  try {
    const root = new URL(".", self.location.href).href;
    importScripts(root+"ort.wasm.min.js");
    ort.env.wasm.numThreads=1;
    ort.env.wasm.wasmPaths=root;
    const session=await ort.InferenceSession.create(root+"person.onnx", {executionProviders:["wasm"]});
    const n=192*192;
    const rgb=new Float32Array(n*3);
    for (let i=0;i<n;i++) for (let c=0;c<3;c++) rgb[c*n+i]=data[4*i+c]/127.5-1;
    const result=await session.run({[session.inputNames[0]]:new ort.Tensor("float32",rgb,[1,3,192,192])});
    const out=result[session.outputNames[0]].data;
    if (out.length!==2*n) throw Error();
    const mask=new Uint8ClampedArray(n);
    for (let i=0;i<n;i++) mask[i]=(out[i+n]-out[i])*320+128;
    self.postMessage(mask,[mask.buffer]);
  } catch (error) {
    self.postMessage(null);
  }
};
