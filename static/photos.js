// Upload only canvas-encoded JPEGs. Never send the source File in direct mode.
(() => {
  const maxPixels=Number(document.body.dataset.photoPixels);
  const words=JSON.parse(document.getElementById("save-messages")?.textContent || "{}");
  const message = (zh,en) => document.documentElement.lang.startsWith("zh") ? zh : words[en] || en;
  const retry = message("照片没有保存，请重试或先移除照片。","Could not save this photo. Retry or remove it.");

  // WebKit applies WebP orientation; Chromium can ignore it. Read only IFD0's
  // orientation and neutralize it in a temporary Blob before drawing once.
  function webpTag(data) {
    if(data.byteLength<30 || data.getUint32(0)!==0x52494646 ||
       data.getUint32(8)!==0x57454250 || data.getUint32(12)!==0x56503858 ||
       !(data.getUint8(20)&8)) return;
    for(let at=12;at+8<=data.byteLength;){
      const size=data.getUint32(at+4,true), end=at+8+size;
      if(end>data.byteLength) return;
      if(data.getUint32(at)===0x45584946){
        let base=at+8;
        if(size>=6 && data.getUint32(base)===0x45786966) base+=6;
        if(base+8>end) return;
        const little=data.getUint16(base)===0x4949;
        if((!little && data.getUint16(base)!==0x4d4d) || data.getUint16(base+2,little)!==42) return;
        const dir=base+data.getUint32(base+4,little);
        if(dir<base+8 || dir+2>end) return;
        const count=data.getUint16(dir,little);
        for(let i=0;i<count;i++){
          const entry=dir+2+i*12;
          if(entry+12>end) return;
          if(data.getUint16(entry,little)!==274) continue;
          if(data.getUint16(entry+2,little)!==3 || data.getUint32(entry+4,little)!==1) return;
          const turn=data.getUint16(entry+8,little);
          if(turn<2 || turn>8) return;
          data.setUint16(entry+8,1,little);
          return turn;
        }
        return;
      }
      at=end+(size%2);
    }
  }
  async function upright(file){
    const bytes=await file.arrayBuffer();
    const turn=webpTag(new DataView(bytes));
    if(!turn) return file;
    const raw=new Image(), url=URL.createObjectURL(new Blob([bytes],{type:file.type}));
    try{
      raw.src=url;
      await raw.decode();
      const width=raw.naturalWidth,height=raw.naturalHeight;
      if(width*height>maxPixels) throw Error(retry);
      const scale=Math.min(1,1440/Math.max(width,height));
      const w=Math.max(1,Math.round(width*scale)),h=Math.max(1,Math.round(height*scale));
      const canvas=document.createElement("canvas");
      canvas.width=turn>=5?h:w;
      canvas.height=turn>=5?w:h;
      const ctx=canvas.getContext("2d");
      ctx.setTransform(...[null,null,[-1,0,0,1,w,0],[-1,0,0,-1,w,h],[1,0,0,-1,0,h],
        [0,1,1,0,0,0],[0,1,-1,0,h,0],[0,-1,-1,0,h,w],[0,-1,1,0,0,w]][turn]);
      ctx.drawImage(raw,0,0,w,h);
      const result=await new Promise(resolve=>canvas.toBlob(resolve,"image/png"));
      canvas.width=canvas.height=1;
      if(!result) throw Error(retry);
      return result;
    } finally { URL.revokeObjectURL(url); }
  }
  const oriented=new WeakMap();
  let pending=Promise.resolve();
  const formats=new Set(["image/jpeg","image/png","image/webp","image/heic","image/heif"]);
  function source(file){
    if(!formats.has(file.type)) throw Error(retry);
    if(file.type!=="image/webp") return file;
    // Album batches can contain ten large files. Decode rotated originals serially.
    if(!oriented.has(file)){
      const result=pending.then(()=>upright(file));
      oriented.set(file,result);
      pending=result.then(()=>{},()=>oriented.delete(file));
    }
    return oriented.get(file);
  }
  window.mamaPhotoSource=source;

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

  // Files and upload receipts stay in this page, outside the text draft.

  async function transfer(url,options) {
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),60000);
    try {
      return await fetch(url,{...options,signal:controller.signal});
    } finally { clearTimeout(timer); }
  }
  const sessionExpired=new Error(message("请重新登录。","Please sign in again."));
  const needsLogin=response=>response.type==="opaqueredirect" || response.status===403;
  async function prepare(form,file,warm,cut) {
    // Reuse the exact selected photo where available. Never match by file name.
    const shown=form.querySelector(".upload-preview");
    const reuse=shown?.sourceFile===file && shown.complete && shown.naturalWidth;
    const image=reuse ? shown : new Image();
    const src=reuse ? null : URL.createObjectURL(await source(file));
    const parts={};
    try {
      if(src) image.src=src;
      await image.decode();
      if (image.naturalWidth*image.naturalHeight>maxPixels) throw Error(retry);
      parts.base=await render(image,1440,600000);
      parts.thumb=await render(image,480,100000);
      if (cut) parts.mask=await cleanJPEG(cut);
      if (warm) parts.warm=await render(image,1440,600000,true);
      return parts;
    } finally {
      if(src){
        image.removeAttribute("src");
        URL.revokeObjectURL(src);
        oriented.delete(file);
      }
    }
  }

  async function send(form,file,warm,receipts,index,preparedParts,rowPhoto=false) {
    let receipt=receipts[index];
    const recipe=document.getElementById("recipe-editor")?.pages?.recipe;
    const cut = !rowPhoto && form.id==="save" && recipe?.querySelector("[value=comic]")?.checked && recipe.querySelector("[name=image]").coverMask;
    if (!receipt || receipt.warm!==warm || receipt.cut!==cut) {
      const id=Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,"0")).join("");
      receipt={id,warm,cut};
      receipts[index]=receipt;
    }
    if (receipt.key) return receipt.key;
    const parts=preparedParts || await prepare(form,file,warm,cut);
    async function post(values) {
      const data=new FormData();
      for (const [name,value] of Object.entries(values)) data.append(name,value);
      const response=await transfer("/photos/upload/",{
        method:"POST",body:data,credentials:"same-origin",redirect:"manual",
        headers:{"X-CSRFToken":form.elements.csrfmiddlewaretoken.value}
      });
      if (needsLogin(response)) throw sessionExpired;
      const result=await response.json();
      if (!response.ok) throw Error(result.error || retry);
      return result;
    }
    const sizes={};
    for (const name in parts) sizes[name]=parts[name].size;
    const {key,urls,ready}=await post({sizes:JSON.stringify(sizes),upload_id:receipt.id});
    if (ready) {
      receipt.key=key;
      return key;
    }
    const direct=Object.keys(urls).length>0;
    for (const [name,url] of Object.entries(urls)) {
      const response=await transfer(url,{method:"PUT",body:parts[name],credentials:"omit",
        redirect:"error",referrerPolicy:"no-referrer",headers:{"Content-Type":"image/jpeg"}});
      if (!response.ok) throw Error(retry);
    }
    await post(direct ? {key} : {key,...parts});
    receipt.key=key;
    return key;
  }

  const pickers=document.querySelectorAll('input[type=file][name=image],input[type=file][name=photos]');
  // Synthetic 64×32 two-tone HEIC. Keep the original picker on devices that
  // rely on OS conversion. Actual photos must still decode and pass size limits.
  if(pickers.length && Image.prototype.decode){
    const probe=new Image();
    probe.src="data:image/heic;base64,AAAAJGZ0eXBoZWljAAAAAG1pZjFNaVBybWlhZk1pSEJoZWljAAABhm1ldGEAAAAAAAAAIWhkbHIAAAAAAAAAAHBpY3QAAAAAAAAAAAAAAAAAAAAAJGRpbmYAAAAcZHJlZgAAAAAAAAABAAAADHVybCAAAAABAAAADnBpdG0AAAAAAAEAAAAjaWluZgAAAAAAAQAAABVpbmZlAgAAAAABAABodmMxAAAAAOZpcHJwAAAAxWlwY28AAAATY29scm5jbHgAAgACAAaAAAAADGNsbGkAywBAAAAAFGlzcGUAAAAAAAAAQAAAACAAAAAJaXJvdAAAAAAQcGl4aQAAAAADCAgIAAAAcWh2Y0MBA3AAAACwAAAAAAAe8AD8/fj4AAALA6AAAQAXQAEMAf//A3AAAAMAsAAAAwAAAwAecCShAAEAI0IBAQNwAAADALAAAAMAAAMAHqAUIEHBjCOIe5FlU3AgIGAIogABAAlEAcBhcshEU2QAAAAZaXBtYQAAAAAAAAABAAEGgQIDBYaEAAAAHmlsb2MAAAAARAAAAQABAAAAAQAAAboAAAAvAAAAAW1kYXQAAAAAAAAAPwAAACsoAa+i1kft2//+JRW3Lon8ZvWMf//w5EZn9/QiOkw//h5gf+HplfwVWB82";
    probe.decode().then(()=>{
      if(probe.naturalWidth===64 && probe.naturalHeight===32){
        for(const input of pickers) input.accept+=",image/heic,image/heif";
      }
    }).catch(()=>{});
  }
  for (const input of pickers) {
    const form=input.form, status=document.createElement("p");
    status.setAttribute("role","status");
    // WebKit may recreate File wrappers between submits. Associate a retry
    // with the input change and slot, not JavaScript object identity.
    let receipts=[];
    const reset=()=>{receipts=[];};
    input.addEventListener("change",reset);
    form.addEventListener("reset",reset);
    const clear=document.createElement("button");
    clear.type="button";
    clear.className="plain clear-selection";
    clear.textContent=input.dataset.clear;
    const slot=document.createElement("span");
    slot.append(clear);
    (input.closest("label") || input).after(slot);
    const tools=input.closest(".pick-tools");
    const syncChoice=()=>{
      clear.hidden=!input.files.length;
      if(tools) tools.querySelector("[data-picked]").textContent=input.files.length;
    };
    input.addEventListener("change",()=>{
      syncChoice();
      if (status.dataset.photo) {
        status.replaceChildren();
        delete status.dataset.photo;
      }
    });
    syncChoice();
    clear.onclick=()=>{
      if (input.disabled) return;
      input.value="";
      input.dispatchEvent(new Event("change",{bubbles:true}));
      input.focus();
    };
    const grid=form.querySelector(".reel.picks");
    const unreadable=message("照片打不开或超过 2500 万像素","Unreadable photo or over 25 MP");
    // Keep only the two bounded JPEGs per slot. Never decode the whole reel at once.
    let queue=Promise.resolve(), batch=[], retained=null;
    function showBatch(){
      if (!grid) return;
      grid.querySelectorAll("img[src]").forEach(img=>URL.revokeObjectURL(img.src));
      input.setCustomValidity("");
      batch=[];
      grid.removeAttribute("aria-busy");
      grid.replaceChildren();
      const files=Array.from(input.files);
      if (files.length>10 || files.reduce((n,f)=>n+f.size,0)>10000000) {
        grid.textContent=message("一次最多 10 张，共 10 MB。","Up to 10 photos, 10 MB total.");
        input.setCustomValidity(grid.textContent);
        return;
      }
      const selected=retained || files.map(()=>({}));
      retained=null;
      batch=selected;
      if(files.length) grid.setAttribute("aria-busy","true");
      files.forEach((file,index)=>{
        const slot=selected[index];
        const tile=document.createElement("div"), img=new Image();
        img.alt=file.name;
        const warning=document.createElement("small");
        warning.setAttribute("role","status");
        function invalid(){
          tile.classList.add("invalid");
          img.hidden=true;
          warning.textContent=unreadable;
        }
        img.onerror=invalid;
        tile.setAttribute("aria-busy","true");
        queue=queue.then(async ()=>{
          if(!grid.contains(tile)) return;
          if(!slot.parts) slot.parts=await prepare(form,file,false,false);
          if(grid.contains(tile)) img.src=URL.createObjectURL(slot.parts.thumb);
        }).catch(invalid).finally(()=>tile.removeAttribute("aria-busy"));
        tile.append(img,warning);
        if (files.length>1 && typeof DataTransfer==="function") {
          const remove=document.createElement("button");
          remove.type="button";
          remove.className="plain";
          remove.textContent="×";
          remove.setAttribute("aria-label",grid.dataset.remove+" "+(index+1)+" · "+file.name);
          remove.onclick=()=>{
            if(input.disabled) return;
            try {
              const next=new DataTransfer();
              files.forEach((other,i)=>{if(i!==index) next.items.add(other);});
              if(next.files.length!==files.length-1) throw Error();
              input.files=next.files;
              if(input.files.length!==next.files.length) throw Error();
            } catch {
              status.textContent=grid.dataset.reselect;
              status.dataset.photo="1";
              return;
            }
            // Only a known removal can retain receipts. Native reselection resets them.
            const previous=receipts;
            previous.splice(index,1);
            retained=selected.filter((_,i)=>i!==index);
            input.dispatchEvent(new Event("change",{bubbles:true}));
            receipts=previous;
            const buttons=grid.querySelectorAll("button");
            (buttons[Math.min(index,buttons.length-1)] || clear).focus();
          };
          tile.append(remove);
        }
        grid.append(tile);
      });
      queue.then(()=>{if(selected===batch) grid.removeAttribute("aria-busy");});
    }
    if(grid){
      form.addEventListener("reset",()=>queueMicrotask(()=>{
        syncChoice();
        showBatch();
      }));
      if(tools){
        tools.querySelector(".pick-label").hidden=false;
        tools.querySelector(".pick-limit").hidden=true;
        tools.classList.add("ready");
      }
      input.addEventListener("change",showBatch);
      showBatch();
    }
    if (form.dataset.page==="memories") {
      // The editor keeps each page in memory. Only the final save uploads the selected files.
      input.resetReceipts=reset;
      input.uploadFamilyPhoto=async (save,file,i)=>{
        await queue;
        if (!batch[i]?.parts) throw Error(unreadable);
        return send(save,file,false,receipts,i,batch[i].parts,true);
      };
      continue;
    }
    const preview=form.id==="save" && form.elements.preview;
    if (preview) form.lastElementChild.before(status);
    else (tools || input.closest("label") || input).after(status);
    const uncertain=message("还没收到保存结果。请留在本页，再点一次保存，不会重复建菜谱。","Save not confirmed. Stay here and save again. Your recipe won’t be duplicated.");
    const resume=preview && document.getElementById("resume-login");
    function showLogin() {
      status.textContent=sessionExpired.message;
      if (!resume) return;
      resume.hidden=false;
      resume.scrollIntoView({block:"center"});
    }
    if (resume) resume.onsubmit=async event=>{
      event.preventDefault();
      const button=resume.querySelector("button"), note=resume.querySelector("[role=status]");
      button.disabled=true;
      note.textContent="";
      try {
        const options={credentials:"same-origin",redirect:"error",cache:"no-store"};
        const csrf=await (await transfer(resume.action,options)).json();
        const data=new FormData(resume);
        data.append("preview",preview.value);
        const response=await transfer(resume.action,{...options,method:"POST",body:data,headers:{"X-CSRFToken":csrf.csrf}});
        if (response.status===429) {
          note.textContent=message("尝试太多次，请稍后再试。","Too many attempts. Try again later.");
          return;
        }
        const result=await response.json();
        if (response.ok && result.csrf) {
          form.elements.csrfmiddlewaretoken.value=result.csrf;
          resume.hidden=true;
          status.textContent=message("登录好了。请再点一次保存。","Signed in. Please save again.");
          status.scrollIntoView({block:"center"});
        } else if (result.expired) {
          note.textContent=message("这份预览已过期，请重新导入。","Preview expired. Please import again.");
        } else if (result.different) {
          note.textContent=message("当前打开的是另一本相册。请先退出那个账号。","Another album is open. Sign out of that account first.");
        } else {
          note.textContent=message("请核对原账号和密码。","Check the original username and password.");
        }
      } catch { note.textContent=message("未能确认登录，请重试。","Could not confirm sign-in. Try again."); }
      finally { resume.elements.password.value=""; button.disabled=false; }
    };
    async function saveDraft(submitter) {
      status.textContent=message("正在保存…","Saving…");
      // The original file input is disabled. Submit only prepared photo keys.
      const body=new FormData(form);
      if (submitter?.name) body.set(submitter.name,submitter.value);
      const controls=Array.from(form.elements).filter(el=>!el.disabled);
      for (const el of controls) el.disabled=true;
      const unlock=()=>{for (const el of controls) el.disabled=false;};
      let navigating=false;
      try {
        const response=await transfer(form.action,{
          method:"POST",body,credentials:"same-origin",redirect:"manual",
          headers:{"X-Album-Save":"preview"}
        });
        if (needsLogin(response)) return showLogin();
        if (response.status===429) {
          status.textContent=message("操作太快了，请稍后再保存。","Please wait and save again.");
          return;
        }
        const result=response.headers.get("content-type")?.includes("application/json") ? await response.json() : {};
        if (response.ok && result.saved) {
          window.addEventListener("pageshow",unlock,{once:true});
          form.dispatchEvent(new Event("recipe-saved"));
          location.assign(result.saved);
          navigating=true;
          return;
        }
        if (response.status===409) {
          status.textContent=message("这份记录已经保存或有了新版。本次改动没有覆盖它。","Already saved or updated. Your latest changes haven’t overwritten it.");
          if (result.existing) {
            const link=document.createElement("a");
            link.href=result.existing;
            link.textContent=" "+message("查看已保存的版本","Open saved version");
            status.append(link);
          }
        } else if (result.expired) {
          status.textContent=message("预览已过期。请复制手写的话，再重新导入。","Preview expired. Copy your words and import the reply again.");
        } else {
          if (result.reselect) {
            reset();
            const pages=document.getElementById("recipe-editor").pages;
            pages.recipe.querySelectorAll("[data-step-file],[data-ingredient-file]").forEach(slot=>slot.receipts=[]);
            pages.memories.querySelector("[name=photos]")?.resetReceipts();
          }
          status.textContent=result.error || uncertain;
        }
      } catch { status.textContent=uncertain; }
      finally {
        if (!navigating) unlock();
      }
    }
    let busy=false,prepared=false;
    form.addEventListener("submit",async event=>{
      if (prepared) return;
      if (busy) {event.preventDefault();return;}
      const files=Array.from(input.files);
      const editor=preview ? document.getElementById("recipe-editor") : null;
      const slots=editor ? [...editor.pages.recipe.querySelectorAll("[data-step-file],[data-ingredient-file]")].filter(el=>el.files.length) : [];
      const family=editor?.pages.memories.querySelector("[name=photos]");
      const familyFiles=Array.from(family?.files || []);
      const allFiles=[...files,...slots.map(el=>el.files[0]),...familyFiles];
      if (!files.length && !preview) return;
      event.preventDefault();
      status.dataset.photo="1";
      if (allFiles.length>10 || allFiles.reduce((n,f)=>n+f.size,0)>10000000) {
        status.textContent=message("一次最多 10 张，共 10 MB。","Up to 10 photos, 10 MB total.");
        return;
      }
      if(grid){
        const selected=batch;
        busy=true;
        status.textContent=message("正在处理照片","Preparing photos");
        try { await queue; } finally { busy=false; }
        // A deletion, replacement or cancellation invalidates this save attempt.
        if(selected!==batch) return;
      }
      const tiles=Array.from(grid?.children || []);
      const invalid=tiles.findIndex(tile=>tile.classList.contains("invalid"));
      if(invalid>=0){
        status.textContent=(invalid+1)+"/"+files.length+" · "+unreadable;
        tiles[invalid].scrollIntoView({block:"center"});
        return;
      }
      tiles.forEach(tile=>tile.classList.remove("failed"));
      let current=0;
      busy=true;
      // Do not wait for segmentation. Freeze the displayed choice while saving.
      if (preview) form.dispatchEvent(new Event("cover-freeze"));
      const warm=!!(editor?.pages.recipe.querySelector("[name=warm]") || form.elements.warm)?.checked;
      try {
        const keys=[];
        if(editor) editor.inert=true;
        input.disabled=clear.disabled=true;
        for (const file of files) {
          current=keys.length;
          status.textContent=message("正在压缩并保存照片","Preparing photos")+" "+(keys.length+1)+"/"+allFiles.length;
          keys.push(await send(form,file,warm,receipts,current,batch[current]?.parts));
        }
        current=files.length;
        for(const [i,slot] of slots.entries()){
          status.textContent=message("正在压缩并保存照片","Preparing photos")+" "+(files.length+i+1)+"/"+allFiles.length;
          const key=await send(form,slot.files[0],false,slot.receipts ||= [],0,null,true);
          const field=document.createElement("input");
          field.type="hidden";
          field.name=slot.hasAttribute("data-ingredient-file")?"ingredient_photo":"step_photo";
          field.value=(slot.dataset.ingredientFile ?? slot.dataset.stepFile)+":"+key;
          form.append(field);
        }
        for(const [i,file] of familyFiles.entries()){
          status.textContent=message("正在压缩并保存照片","Preparing photos")+" "+(files.length+slots.length+i+1)+"/"+allFiles.length;
          const field=document.createElement("input");
          field.type="hidden";
          field.name="family_photo";
          field.value=await family.uploadFamilyPhoto(form,file,i);
          form.append(field);
        }
        if (allFiles.length && warm!==!!(editor?.pages.recipe.querySelector("[name=warm]") || form.elements.warm)?.checked) throw Error(retry);
        for (const key of keys) {
          const hidden=document.createElement("input");
          hidden.type="hidden";hidden.name="photo_key";hidden.value=key;
          form.append(hidden);
        }
        delete status.dataset.photo;
        if (preview) return await saveDraft(event.submitter);
        prepared=true;
        form.requestSubmit(event.submitter || undefined);
      } catch(error) {
        if (error===sessionExpired) return showLogin();
        const detail=error instanceof TypeError || error instanceof DOMException || error instanceof SyntaxError ? retry : error.message || retry;
        tiles[current]?.classList.add("failed");
        status.textContent=tiles[current] ? (current+1)+"/"+files.length+" · "+detail : detail;
      } finally {
        if(editor) editor.inert=false;
        form.querySelectorAll('input[name=photo_key],input[name=step_photo],input[name=ingredient_photo],input[name=family_photo]').forEach(el=>el.remove());
        input.disabled=clear.disabled=prepared=busy=false;
        if (preview) form.dispatchEvent(new Event("cover-release"));
      }
    });
  }
})();
