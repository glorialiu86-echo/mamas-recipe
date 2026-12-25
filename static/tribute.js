(() => {
  const el = id => document.getElementById(id);
  const data = el("actions").dataset;
  const url = new URL(data.url, location.origin).href;
  el("wechat").hidden=!/MicroMessenger/i.test(navigator.userAgent);
  const status = el("message");
  const headline = document.querySelector("h1").textContent;
  const value = query => document.querySelector(query)?.textContent || "";

  // Re-check the current public projection before producing a durable copy.
  async function current() {
    const response = await fetch(url + "?check=1", {cache:"no-store",redirect:"error"});
    if (!response.ok) throw Error();
    const now = await response.json();
    if (now.headline !== headline || now.photo !== (el("cook")?.getAttribute("src") || "")
      || String(now.likes) !== data.likes || String(now.made) !== data.made
      || now.places.join(" · ") !== value("#places span")) throw Error();
  }

  async function load(src) {
    if (!src) return null;
    const image = new Image();
    image.crossOrigin = "anonymous";
    image.referrerPolicy = "no-referrer";
    image.src = src;
    await image.decode();
    return image;
  }

  async function render() {
    await current();
    const [photo,qr,bowl] = await Promise.all([load(el("cook")?.src),load(data.qr),load(document.querySelector(".top img").src)]);
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");
    const theme=getComputedStyle(document.documentElement);
    const token=key=>theme.getPropertyValue("--"+key).trim();
    const rust=token("rust"), ink=token("ink"), subtle=token("faint");
    const draws=[];
    let y=65;
    const segments = (str,kind) => Intl.Segmenter
      ? Array.from(new Intl.Segmenter(undefined,{granularity:kind}).segment(str),s=>s.segment)
      : Array.from(str);
    function write(text,size,color,weight=550,left=false) {
      if (!text) return;
      const font=weight+" "+size+"px system-ui, 'PingFang SC', sans-serif";
      ctx.font=font;
      const width=916;
      const add = line => {
        const baseline=y+size;
        draws.push(()=>{
          ctx.font=font;
          ctx.fillStyle=color;
          ctx.textAlign=left ? "left" : "center";
          ctx.fillText(line,left?82:540,baseline,width);
        });
        y+=size*1.38;
      };
      for (const para of text.split(/\r?\n/)) {
        let row="";
        for (const word of segments(para,"word")) {
          const units=ctx.measureText(word).width>width ? segments(word,"grapheme") : [word];
          for (const unit of units) {
            if (row && ctx.measureText(row+unit).width>width && !/^[。！，、？：！…，.?!]$/u.test(unit)) {
              add(row);
              row="";
            }
            row+=unit;
          }
        }
        add(row);
      }
    }
    function center(image,w,h) {
      const top=y;
      draws.push(()=>ctx.drawImage(image,(1080-w)/2,top,w,h));
      y+=h;
    }
    center(bowl,94,94);
    y+=45;
    write(value("h1 span"),68,rust,700,true);
    write(value("h1 bdi"),86,ink,950,true);
    y+=44;
    if (photo) {
      const scale=Math.min(960/photo.naturalWidth,1200/photo.naturalHeight);
      center(photo,photo.naturalWidth*scale,photo.naturalHeight*scale);
      y+=54;
    }
    write(value(".subtitle"),47,rust);
    write(value("h2"),66,ink,710);
    write(value("#by"),46,subtle);
    if (el("likes") || el("made")) {
      y+=44;
      const rule=y;
      draws.push(()=>{ctx.fillStyle=token("khaki");ctx.fillRect(140,rule,800,3);});
      y+=40;
      write(value("#likes"),54,rust,650);
      write(value("#made"),54,rust,650);
      if (el("places")) {
        y+=22;
        write(el("places").firstChild.textContent,46,subtle);
        write(value("#places span"),48,ink);
      }
    }
    y+=50;
    if (qr) {
      const side=qr.width*Math.max(1,Math.floor(330/qr.width));
      draws.push(()=>{ctx.imageSmoothingEnabled=false;});
      center(qr,side,side);
      y+=16;
    }
    write("Mama’s Recipe",44,subtle,650);
    y+=60;
    // Stay below mobile canvas area and height limits even with many locations.
    const scale=Math.min(1,8190/y);
    canvas.width=Math.ceil(1080*scale);
    canvas.height=Math.ceil(y*scale);
    ctx.scale(scale,scale);
    ctx.fillStyle=token("cream");
    ctx.fillRect(0,0,1080,y);
    ctx.strokeStyle=ink;
    ctx.lineWidth=8;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(24,24,1032,y-48,52);
    else ctx.rect(24,24,1032,y-48);
    ctx.stroke();
    draws.forEach(draw=>draw());
    await current();
    return new Promise((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(),"image/png"));
  }

  el("send").onclick=async ()=>{
    try {
      if (navigator.share) return await navigator.share({url,title:headline});
      await navigator.clipboard.writeText(url);
      status.textContent=data.copy;
    } catch(e) {
      if (e.name==="AbortError") return;
      const field=document.createElement("input");
      field.type="text"; field.readOnly=true; field.value=url;
      status.replaceChildren(field);
      field.select();
    }
  };
  el("save").onclick=async ()=>{
    el("save").disabled=true;
    status.textContent="…";
    try {
      let timer;
      const timeout=new Promise((_,reject)=>{timer=setTimeout(reject,25000);});
      const blob=await Promise.race([render(),timeout]).finally(()=>clearTimeout(timer));
      const link=el("download");
      link.href=URL.createObjectURL(blob);
      // A real inline image gives in-app browsers a long-press target.
      const reader=new FileReader();
      reader.onload=()=>{
        el("poster").src=reader.result;
        el("output").hidden=false;
        el("save").hidden=true;
        status.textContent="";
        el("output").scrollIntoView({block:"start"});
      };
      reader.onerror=()=>{
        status.textContent=data.failed;
        el("save").disabled=false;
      };
      reader.readAsDataURL(blob);
      if (navigator.canShare && window.File) {
        const files=[new File([blob],link.download,{type:blob.type})];
        if (navigator.canShare({files})) {
          el("send-image").hidden=false;
          el("send-image").onclick=async ()=>{
            try { await navigator.share({files}); }
            catch(e) { if(e.name!=="AbortError") el("poster").scrollIntoView(); }
          };
        }
      }
    } catch {
      status.textContent=data.failed;
      el("save").disabled=false;
    }
  };
  addEventListener("pageshow",event=>{if(event.persisted) location.reload();});
})();
