// One deterministic print layout for both voices. No model runs on a poster page.
(() => {
  const $ = id=>document.getElementById(id);
  const root=$("actions"), data=root.dataset, status=$("message"), button=$("save");
  const info=JSON.parse($("poster-info").textContent);
  const url=new URL(info.path,location.origin);
  const check=new URL(url);
  check.searchParams.set("art","1");
  $("wechat").hidden=!/MicroMessenger/i.test(navigator.userAgent);
  $("poster-lang").onchange=function(){
    const dest=new URL(url);
    dest.searchParams.set("lang",this.value);
    location.assign(dest);
  };
  async function verify(){
    const response=await fetch(check,{cache:"no-store",redirect:"error"});
    if(!response.ok) throw Error();
    const latest=await response.json();
    if(JSON.stringify(latest.content)!==JSON.stringify(info)) throw Error();
    return latest.qr;
  }
  function stale(){
    status.textContent=data.failed;
    $("output").hidden=true;
    $("poster").removeAttribute("src");
    $("download").removeAttribute("href");
    button.disabled=false;
  }
  async function copy(){
    try { await navigator.clipboard.writeText(url.href);status.textContent=data.copy; }
    catch {
      const field=document.createElement("input");
      field.readOnly=true; field.value=url.href;
      field.setAttribute("aria-label",$("copy-link").textContent);
      status.replaceChildren(field);field.focus();field.select();
    }
  }
  $("copy-link").onclick=copy;
  $("send").onclick=async ()=>{
    if(!navigator.share) return copy();
    try { await navigator.share({url:url.href,title:info.prefix+info.quote}); }
    catch(e){ if(e.name!=="AbortError") await copy(); }
  };
  async function picture(src){
    if(!src) return null;
    const img=new Image();
    img.crossOrigin="anonymous";img.referrerPolicy="no-referrer";
    img.src=src;
    await img.decode();
    return img;
  }
  function pieces(text,granularity){
    return Intl.Segmenter ? Array.from(new Intl.Segmenter(undefined,{granularity}).segment(text),p=>p.segment)
      : granularity==="word"?text.match(/[A-Za-z0-9’'-]+|./gu)||[]:Array.from(text);
  }
  function layer(photo,mask,w,h){
    if(!mask || mask.width!==192 || mask.height!==192 || !window.MamaMatte) return null;
    const matte=window.MamaMatte(mask);
    if(!matte) return null;
    return picture(matte.url).then(alpha=>{
      const plane=document.createElement("canvas");
      plane.width=w;plane.height=h;
      const c=plane.getContext("2d");
      c.drawImage(photo,0,0,w,h);
      c.globalCompositeOperation="destination-in";
      c.drawImage(alpha,0,0,w,h);
      const fade=c.createLinearGradient(0,0,0,h);
      fade.addColorStop(.14,"black");fade.addColorStop(.21,"transparent");
      c.fillStyle=fade;c.fillRect(0,0,w,h);
      return plane;
    });
  }
  async function render(){
    const qr=await verify();
    const [photo,mask,logo,star,code]=await Promise.all([picture(info.photo),picture(info.mask).catch(()=>null),picture(data.logo),picture(data.star),picture(qr)]);
    const canvas=document.createElement("canvas"), c=canvas.getContext("2d");
    const css=getComputedStyle(document.documentElement);
    const token=k=>css.getPropertyValue("--"+k).trim();
    const ink=token("ink"), paper=token("paper"),rust=token("rust"),flare=token("flare"),cream=token("cream");
    const font=(size,weight=900)=>weight+" "+size+"px "+token("display");
    const rows=[];
    let y=0;
    function text(value,size,color,width=904,left=88,weight=900){
      if(!value) return;
      const face=font(size,weight);
      c.font=face;
      function add(line){
        rows.push({line,face,left,width,color,top:y+size});
        y+=Math.ceil(size*1.29);
      }
      for(const paragraph of value.split(/\r?\n/)){
        let line="";
        for(const part of pieces(paragraph,"word")){
          for(const unit of c.measureText(part).width>width ? pieces(part,"grapheme"):[part]){
            if(line && c.measureText(line+unit).width>width && !/^[。！？，、：；.?!,]$/u.test(unit)){
              add(line);line="";
            }
            line+=unit;
          }
        }
        add(line);
      }
    }
    const scale=photo?Math.min(984/photo.naturalWidth,1120/photo.naturalHeight):0;
    const w=photo?Math.round(photo.naturalWidth*scale):0,h=photo?Math.round(photo.naturalHeight*scale):0;
    let lift;
    if(mask && photo) try {lift=await layer(photo,mask,w,h);}catch{}
    // Both layers share exactly the same scale and coordinates. Lift the frame
    // boundary only, so even a soft mask can never duplicate a face.
    const rise=lift?Math.min(80,Math.round(h*.115)):0;
    const scene=lift?152:82, top=scene-rise, quoteTop=top+h;
    // Each speaker has a different headline. Keep the cook’s attribution and
    // every word of the recorder’s quote at the same display size.
    const cook=info.kind==="cook";
    const voiceSize=cook?88:62;
    y=quoteTop+(photo?(cook?-21:-38):48);
    if(cook){
      text(info.prefix,voiceSize,token("hair"),890,95);
    }else{
      c.font=font(144);
      const width=c.measureText(info.title).width;
      const size=Math.max(94,Math.min(144,Math.floor(144*888/Math.max(1,width))));
      text(info.title,size,token("hair"),890,95);
    }
    const stickerEnd=rows.length;
    y+=12;
    if(info.show_role) { text(info.role,40,flare,896,92,700);y+=8; }
    // Balance short quotes within their existing line count. Never change the words.
    const quoteStart=rows.length, baseline=y;
    const quote=width=>text(info.quote,voiceSize,paper,width,97,cook?900:750);
    quote(886);
    const count=rows.length-quoteStart;
    if(count>1 && count<=4 && !/[\r\n]/.test(info.quote)){
      let width=886;
      const ideal=Math.ceil(c.measureText(info.quote).width/count);
      for(let trial=ideal;trial<886;trial+=24){
        rows.length=quoteStart;y=baseline;quote(trial);
        if(rows.length-quoteStart===count){width=trial;break;}
      }
      rows.length=quoteStart;y=baseline;quote(width);
      // Prefer a natural pause in the opening line when it costs no extra line.
      const pause=rows[quoteStart].line.match(/^(.+[，。！？、,!?])[ ]*/u)?.[0];
      if(pause && c.measureText(pause).width>=ideal*.65){
        const saved=rows.splice(quoteStart), end=y;
        y=baseline;
        text(pause,voiceSize,paper,886,97,cook?900:750);
        text(info.quote.slice(pause.length),voiceSize,paper,width,97,cook?900:750);
        if(rows.length-quoteStart!==count){
          rows.length=quoteStart;rows.push(...saved);y=end;
        }
      }
      for(let k=quoteStart;k<rows.length;k++) rows[k].width=886;
    }
    const quoteEnd=y+50;
    const panelEnd=rows.length;
    const bullets=[];
    y=quoteEnd+40;
    if(cook){text(info.title,58,rust,896,92,800);y+=18;}
    for(const line of info.highlights){
      bullets.push(y+26);
      text(line,cook?41:43,cook?token("faint"):ink,848,132,600);
      y+=15;
    }
    if(info.machine_highlights || (info.show_role && info.translated)) text(data.auto,29,rust,895,88,600);
    if(info.honors) {y+=8;text(info.honors,34,rust,895,88,650);}
    const foot=y+4;
    const qrY=foot+4;
    const signature=[info.family,info.location].filter(Boolean).join("  ·  ");
    rows.push({line:signature,face:font(cook?30:32,550),left:92,width:code?650:895,color:token("faint"),top:foot+172});
    canvas.width=1080;
    canvas.height=Math.ceil(foot+251);
    function box(x,top,width,height,r,fill,stroke){
      c.beginPath();
      if(c.roundRect) c.roundRect(x,top,width,height,r);else c.rect(x,top,width,height);
      c.fillStyle=fill;c.fill();
      if(stroke){c.lineWidth=8;c.strokeStyle=ink;c.stroke();}
    }
    box(0,0,1080,canvas.height,0,paper);
    box(0,0,1080,scene+66,0,token("hair"));
    c.fillStyle="rgba(65,35,28,.21)";
    for(let i=0;i<1080;i+=17)for(let j=0;j<scene+40;j+=17){
      c.beginPath();c.arc(i+(j%2)*8,j,2.6,0,Math.PI*2);c.fill();
    }
    c.drawImage(logo,86,foot+43,cook?268:310,cook?65:75);
    function stick(x,top,size,angle){
      c.save();c.translate(x,top);c.rotate(angle);
      c.drawImage(star,-size/2,-size/2,size,size);c.restore();
    }

    box(44,scene-4,992,quoteEnd-scene+4,40,ink,true);
    if(photo){
      c.save();c.beginPath();
      if(c.roundRect)c.roundRect(48,scene,984,h-rise,[36,36,0,0]);else c.rect(48,scene,984,h-rise);
      c.clip();
      // Keep the entire frame including the food. Only lift the upper silhouette.
      c.drawImage(photo,(1080-w)/2,top,w,h);
      c.restore();
      if(lift){
        c.save();c.beginPath();c.rect(0,0,1080,scene+13);c.clip();
        c.save();c.shadowColor=cream;c.shadowBlur=3;
        for(const [dx,dy] of [[-8,0],[8,0],[0,-9]]){
          c.shadowOffsetX=dx;c.shadowOffsetY=dy;
          c.drawImage(lift,(1080-w)/2,top,w,h);
        }
        c.restore();c.restore();
      }
      const shadow=c.createLinearGradient(0,quoteTop-Math.min(h*.075,55),0,quoteTop);
      shadow.addColorStop(0,"rgba(65,35,28,0)");shadow.addColorStop(1,ink);
      box(48,quoteTop-Math.min(h*.075,55),984,Math.min(h*.075,55),0,shadow);
    }
    if(photo) stick(84,scene-11,87,-.24);
    for(const cy of bullets){
      c.beginPath();c.arc(102,cy,8,0,Math.PI*2);c.fillStyle=token("hair");c.fill();
    }
    for(const [i,row] of rows.entries()){
      c.save();c.font=row.face;c.fillStyle=row.color;
      if(i<stickerEnd){
        c.translate(540,row.top);c.rotate(-.034);c.transform(1,0,-.07,1,0,0);
        c.textAlign="center";c.lineJoin="round";
        for(const [dy,width,tone] of [[7,24,ink],[0,18,paper]]){
          c.lineWidth=width;c.strokeStyle=tone;c.strokeText(row.line,0,dy,row.width);
        }
        c.fillText(row.line,0,0,row.width);
      }else if(i<panelEnd){
        c.textAlign="center";c.fillText(row.line,540,row.top,row.width);
      }else{
        c.textAlign="left";c.fillText(row.line,row.left,row.top,row.width);
      }
      c.restore();
    }
    if(code){
      const modules=code.naturalWidth/12;
      const n=Math.max(1,Math.floor(252/modules))*modules;
      c.imageSmoothingEnabled=true;
      c.imageSmoothingQuality="high";
      c.drawImage(code,Math.round(891-n/2),Math.round(qrY+112-n/2),n,n);
    }
    await verify();
    return new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(),"image/png"));
  }
  let blobURL;
  button.onclick=async ()=>{
    button.disabled=true;status.textContent="…";
    try {
      let timer;
      const deadline=new Promise((_,reject)=>{timer=setTimeout(reject,25000);});
      const blob=await Promise.race([render(),deadline]).finally(()=>clearTimeout(timer));
      if(blobURL) URL.revokeObjectURL(blobURL);
      blobURL=URL.createObjectURL(blob);
      const download=$("download");
      download.href=blobURL;
      const reader=new FileReader();
      reader.onload=()=>{
        $("poster").src=reader.result;
        $("output").hidden=false;
        status.textContent="";
        $("output").scrollIntoView({block:"start"});
        button.disabled=false;
      };
      reader.onerror=stale;
      reader.readAsDataURL(blob);
      if(navigator.canShare && window.File){
        const files=[new File([blob],download.download,{type:blob.type})];
        if(navigator.canShare({files})){
          $("send-image").hidden=false;
          $("send-image").onclick=async()=>{
            try {await navigator.share({files});}
            catch(e){if(e.name!=="AbortError") $("poster").scrollIntoView();}
          };
        }
      }
    }catch{stale();}
  };
  addEventListener("pageshow",e=>{if(e.persisted)location.reload();});
})();
