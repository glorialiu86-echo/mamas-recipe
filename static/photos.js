// Upload only canvas-encoded JPEGs. Never send the source File in direct mode.
(() => {
  const message = (zh,en) => document.documentElement.lang.startsWith("zh") ? zh : en;
  const retry = message("照片没有保存，请重试或先移除照片。","Could not save this photo. Retry or remove it.");
  // WebKit adds APP1 and APP13 even for a fresh canvas.
  async function cleanJPEG(blob) {
    const data=new DataView(await blob.arrayBuffer());
    const chunks=[];
    let i=2, start=0;
    while (i+4<=data.byteLength && data.getUint8(i)===255) {
      const marker=data.getUint8(i+1);
      if (marker===218) break;
      const next=i+2+data.getUint16(i+2);
      if (next>data.byteLength || next<=i+2) throw Error(retry);
      if ([225,237,254].includes(marker)) {
        chunks.push(blob.slice(start,i));
        start=next;
      }
      i=next;
    }
    chunks.push(blob.slice(start));
    return new Blob(chunks,{type:"image/jpeg"});
  }
  async function render(image, side, limit, warm=false) {
    const canvas=document.createElement("canvas");
    const scale=Math.min(1,side/Math.max(image.naturalWidth,image.naturalHeight));
    canvas.width=Math.max(1,Math.round(image.naturalWidth*scale));
    canvas.height=Math.max(1,Math.round(image.naturalHeight*scale));
    const ctx=canvas.getContext("2d",{alpha:false});
    ctx.fillStyle="#fff";
    ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(image,0,0,canvas.width,canvas.height);
    if (warm) {
      const pixels=ctx.getImageData(0,0,canvas.width,canvas.height);
      const a=pixels.data;
      for (let i=0;i<a.length;i+=4) {
        const grain=((i/4*37)%11-5)*0.45;
        a[i]=a[i]*0.93+13+grain;
        a[i+1]=a[i+1]*0.93+9+grain;
        a[i+2]=a[i+2]*0.93+5+grain;
      }
      ctx.putImageData(pixels,0,0);
    }
    for (const q of [0.83,0.73,0.61,0.48,0.35]) {
      const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",q));
      if (blob && blob.size<=limit) {
        canvas.width=canvas.height=1;
        return cleanJPEG(blob);
      }
    }
    throw Error(retry);
  }

  async function send(form,file,warm) {
    const image=new Image(), src=URL.createObjectURL(file);
    const parts={};
    try {
      if (!["image/jpeg","image/webp","image/png"].includes(file.type)) throw Error(retry);
      image.src=src;
      await image.decode();
      if (image.naturalWidth*image.naturalHeight>24000000) throw Error(retry);
      parts.base=await render(image,1440,600000);
      parts.thumb=await render(image,480,100000);
      if (warm) parts.warm=await render(image,1440,600000,true);
    } finally {
      URL.revokeObjectURL(src);
    }

    async function post(values) {
      const data=new FormData();
      data.append("permission","on");
      for (const [name,value] of Object.entries(values)) data.append(name,value);
      const response=await fetch("/photos/upload/",{
        method:"POST",body:data,credentials:"same-origin",redirect:"error",
        headers:{"X-CSRFToken":form.elements.csrfmiddlewaretoken.value}
      });
      const result=await response.json();
      if (!response.ok) throw Error(result.error || retry);
      return result;
    }
    const sizes={};
    for (const name in parts) sizes[name]=parts[name].size;
    const {key,urls}=await post({sizes:JSON.stringify(sizes)});
    const direct=Object.keys(urls).length>0;
    for (const [name,url] of Object.entries(urls)) {
      const response=await fetch(url,{method:"PUT",body:parts[name],credentials:"omit",
        redirect:"error",referrerPolicy:"no-referrer",headers:{"Content-Type":"image/jpeg"}});
      if (!response.ok) throw Error(retry);
    }
    await post(direct ? {key} : {key,...parts});
    return key;
  }

  for (const input of document.querySelectorAll('input[type=file][name=image],input[type=file][name=photos]')) {
    const form=input.form, status=document.createElement("p");
    status.setAttribute("role","status");
    input.after(status);
    let busy=false,prepared=false;
    form.addEventListener("submit",async event=>{
      if (prepared) return;
      if (busy) {event.preventDefault();return;}
      const files=Array.from(input.files);
      if (!files.length) return;
      event.preventDefault();
      if (!form.elements.permission.checked) {
        status.textContent=message("请先确认照片授权。","Confirm photo permission first.");
        form.elements.permission.focus();
        return;
      }
      if (files.length>10 || files.reduce((n,f)=>n+f.size,0)>10000000) {
        status.textContent=message("一次最多 10 张，共 10 MB。","Up to 10 photos, 10 MB total.");
        return;
      }
      busy=true;
      const warm=!!form.elements.warm?.checked;
      try {
        const keys=[];
        input.disabled=true;
        for (const file of files) {
          status.textContent=message("正在压缩并保存照片","Preparing photos")+" "+(keys.length+1)+"/"+files.length;
          keys.push(await send(form,file,warm));
        }
        if (!form.elements.permission.checked || warm!==!!form.elements.warm?.checked) throw Error(retry);
        for (const key of keys) {
          const hidden=document.createElement("input");
          hidden.type="hidden";hidden.name="photo_key";hidden.value=key;
          form.append(hidden);
        }
        prepared=true;
        form.requestSubmit(event.submitter || undefined);
      } catch(error) {
        status.textContent=error instanceof TypeError ? retry : error.message || retry;
      } finally {
        form.querySelectorAll('input[name=photo_key]').forEach(el=>el.remove());
        input.disabled=prepared=busy=false;
      }
    });
  }
})();
