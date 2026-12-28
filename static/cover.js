// The photograph is always the bottom layer. Only the upper edge is lifted.
// Live layering is for the editor. Reading uses prepared images.
(() => {
  const edge=192, count=edge*edge;
  function square(){
    const canvas=document.createElement("canvas");
    canvas.width=canvas.height=edge;
    return canvas;
  }
  function matte(image){
    const canvas=square(), ctx=canvas.getContext("2d");
    ctx.drawImage(image,0,0,edge,edge);
    const pixels=ctx.getImageData(0,0,edge,edge), bytes=pixels.data;
    let area=0, crown=0, base=0, seed=0;
    const corners=[0,0,0];
    for(let i=0;i<count;i++){
      const tone=bytes[4*i], y=Math.floor(i/edge);
      if(tone>150){
        area++;
        if(y<32) {
          crown++;
          const x=i%edge;
          if (x>=96) corners[Math.floor((x-96)/32)]++;
        }
        if(y>=173) base++;
        seed+=i;
      }
    }
    // Reject empty, near-solid and disconnected tabletop-like results.
    if(area<count*.10 || area>count*.90 || crown<260 || base<580) return null;
    // Interpolate the stored coverage before sharpening its transition.
    const alpha=document.createElement("canvas");
    alpha.width=alpha.height=edge*3;
    const out=alpha.getContext("2d");
    out.drawImage(canvas,0,0,alpha.width,alpha.height);
    const mask=out.getImageData(0,0,alpha.width,alpha.height);
    for(let i=0;i<mask.data.length;i+=4){
      mask.data[i+3]=(mask.data[i]-72)*2.3;
      mask.data[i]=mask.data[i+1]=mask.data[i+2]=255;
    }
    out.putImageData(mask,0,0);
    const room=Math.min(...corners);
    const sticker=room<80 ? ["love","spark","rays"][Math.floor(seed/127)%3] : "";
    return {url:alpha.toDataURL(),sticker,slot:corners.lastIndexOf(room)};
  }

  window.MamaMatte = matte;
  function layer(photo,mask){
    const card=photo.closest(".moment");
    const plane=document.createElement("span"), front=document.createElement("span");
    plane.className="plane";
    front.className="lift";
    front.setAttribute("aria-hidden","true");
    card.style.setProperty("--scene",'url("'+photo.src+'")');
    plane.style.setProperty("--slot",mask.slot);
    plane.style.setProperty("--alpha","url("+mask.url+")");
    photo.replaceWith(plane);
    const rim=document.createElement("span");
    rim.className="rim";
    rim.append(front);
    plane.append(photo,rim);
    card.dataset.sticker=mask.sticker;
    card.classList.add("layered");
    return ()=>{plane.replaceWith(photo);card.classList.remove("layered");card.style.removeProperty("--scene");delete card.dataset.sticker;};
  }
  if (!window.CSS || !(CSS.supports("mask-image","none") || CSS.supports("-webkit-mask-image","none"))) return;
  const panel=document.getElementById("cover-options");
  if(!panel) return;
  const input=document.getElementById("id_image"),form=input.form;
  const pride=document.getElementById("id_pride") || document.getElementById("recipe-editor")?.pages?.memories.querySelector("#id_pride");
  const comic=panel.querySelector("[value=comic]");
  const original=document.querySelector("#cover-field .upload-preview");
  const preview=panel.querySelector("img"),quote=panel.querySelector("blockquote");
  if(!original || !window.Worker || !window.WebAssembly) return;
  const tip=original.previousElementSibling;
  const offer=document.getElementById("cover-on-demand");
  const activate=document.getElementById("try-cover");
  let job,revision=0,removeLayer,prepared;
  const radios=panel.querySelectorAll("input");
  const controls=activate ? [...radios,activate] : radios;
  function stop(){
    revision++;
    if(job){
      clearTimeout(job.timer);
      job.worker.terminate();
      job=null;
      tip.textContent="";
    }
  }
  function reset(){
    stop();
    prepared=input.coverMask=null;
    if(removeLayer) removeLayer();
    removeLayer=null;
    panel.hidden=true;
    if(offer) offer.hidden=true;
    preview.removeAttribute("src");
    comic.checked=true;
  }
  function lettering(){
    quote.textContent=pride.value;
    window.layoutPride?.(quote);
    quote.hidden=!quote.textContent.trim();
  }
  function show(){
    if(removeLayer) removeLayer();
    removeLayer=comic.checked ? layer(preview,prepared) : null;
    lettering();
  }
  pride.addEventListener("input",lettering);
  radios.forEach(r=>r.onchange=show);
  input.addEventListener("change",reset);
  form.addEventListener("reset",reset);
  form.addEventListener("cover-freeze",()=>{stop();controls.forEach(r=>r.disabled=true);});
  form.addEventListener("cover-release",()=>controls.forEach(r=>r.disabled=false));
  // Read only the browser's data preference and broad connection class, per
  // selection. Never download a test asset or send network details to the server.
  function selected(){
    const connection=navigator.connection;
    const defer=offer?.hasAttribute("data-saver") || connection?.saveData ||
      ["slow-2g","2g","3g"].includes(connection?.effectiveType);
    prepareCover(defer);
  }
  if(activate) activate.onclick=()=>{
    if(!offer.hidden) prepareCover(false);
  };
  function prepareCover(defer){
    const w=original.naturalWidth,h=original.naturalHeight;
    if(!input.files.length || input.disabled || w*h>Number(document.body.dataset.photoPixels) || Math.min(w,h)<192 || w/h<.54 || w/h>2.2) return;
    if(offer) offer.hidden=!defer;
    if(defer) return;
    const current=revision;
    try{
      const canvas=square(),ctx=canvas.getContext("2d");
      // MODNet expects multiples of 32. Preserve aspect ratio and bound memory.
      const scale=Math.min(512/Math.min(w,h),768/Math.max(w,h));
      const width=canvas.width=32*Math.round(w*scale/32);
      const height=canvas.height=32*Math.round(h*scale/32);
      ctx.drawImage(original,0,0,width,height);
      const pixels=ctx.getImageData(0,0,width,height).data;
      canvas.width=canvas.height=edge;
      const worker=new Worker("/static/seg/matting.js");
      job={worker,timer:setTimeout(stop,12000)};
      tip.textContent=panel.dataset.working;
      worker.onerror=()=>{if(current===revision) stop();};
      worker.onmessage=async ({data})=>{
        if(current!==revision) return;
        clearTimeout(job.timer);
        worker.terminate();
        job=null;
        tip.textContent="";
        if(!data || data.length!==count) return;
        try{
          const pixels=ctx.createImageData(edge,edge);
          for(let i=0;i<count;i++){
            pixels.data.fill(data[i],4*i,4*i+3);
            pixels.data[4*i+3]=255;
          }
          ctx.putImageData(pixels,0,0);
          const blob=await new Promise(r=>canvas.toBlob(r,"image/jpeg",.9));
          if(!blob || blob.size>24000 || current!==revision) return;
          const image=new Image();
          image.src=URL.createObjectURL(blob);
          try{await image.decode();}finally{URL.revokeObjectURL(image.src);}
          if(current!==revision) return;
          prepared=matte(image);
          if(!prepared) return;
          input.coverMask=blob;
          preview.src=original.src;
          show();
          original.hidden=true;
          panel.hidden=false;
        }catch{if(current===revision) reset();}
      };
      worker.postMessage({pixels,width,height},[pixels.buffer]);
    }catch{stop();}
  }
  original.addEventListener("load",selected);
  // album.js unhides the original only after its load event passes validation.
  // A slow deferred script can arrive after that event has already fired.
  if(!original.hidden) selected();
})();
