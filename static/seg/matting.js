// One same-origin worker per selection. Photo pixels stay on this device.
self.onmessage = async ({data:{pixels,width,height}}) => {
  try {
    const root = new URL(".", self.location.href).href;
    importScripts(root+"ort.wasm.min.js");
    ort.env.wasm.numThreads=1;
    ort.env.wasm.wasmPaths=root;
    const session=await ort.InferenceSession.create(root+"modnet.onnx", {executionProviders:["wasm"]});
    const n=width*height, rgb=new Float32Array(n*3);
    for(let i=0;i<n;i++) for(let c=0;c<3;c++) rgb[c*n+i]=pixels[4*i+c]/127.5-1;
    const result=await session.run({[session.inputNames[0]]:new ort.Tensor("float32",rgb,[1,3,height,width])});
    const mask=result[session.outputNames[0]].data;
    if(mask.length!==n) throw Error();
    // Average coverage into the existing 192px storage format, after inference.
    const side=192, matte=new Uint8ClampedArray(side*side);
    for(let y=0;y<side;y++){
      const top=Math.round(y*height/side), bottom=Math.round((y+1)*height/side);
      for(let x=0;x<side;x++){
        const left=Math.round(x*width/side), right=Math.round((x+1)*width/side);
        let sum=0;
        for(let row=top;row<bottom;row++)
          for(let col=left;col<right;col++) sum+=mask[row*width+col];
        matte[y*side+x]=255*sum/((right-left)*(bottom-top));
      }
    }
    self.postMessage(matte,[matte.buffer]);
  } catch { self.postMessage(null); }
};
