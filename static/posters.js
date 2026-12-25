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
    y=quoteTop+(photo?26:64);
    if(info.show_role) { text(info.role,45,flare);y+=8; }
    if(info.prefix) { text(info.prefix,53,flare);y+=8; }
    text(info.quote,81,paper);
    const quoteEnd=y+72;
    // Give the dish and every confirmed detail the full width of the poster.
    const facts=info.highlights;
    const titleStart=rows.length;
    y=quoteEnd-53;
    text(info.title,90,token("hair"),886,88);
    const titleEnd=rows.length;
    const sparks=[];
    y+=29;
    if(facts.length){
      for(let i=0;i<facts.length;){
        // Pack two short facts by their actual printed widths, not character count.
        c.font=font(41,800);
        const a=Math.ceil(c.measureText(facts[i]).width);
        const b=i+1<facts.length ? Math.ceil(c.measureText(facts[i+1]).width) : Infinity;
        const pair=a+b<=810;
        const from=y;
        const start=rows.length;
        if(pair){
          const gap=Math.min(160,905-a-b);
          const left=(1080-a-b-gap)/2+26;
          sparks.push([left-39,y+25],[left+a+gap-39,y+25]);
          text(facts[i++],41,ink,a+1,left,800);
          y=from;
          text(facts[i++],41,ink,b+1,left+a+gap,800);
        }else{
          const left=Math.max(139,(1080-a)/2+26);
          sparks.push([left-39,y+25]);
          text(facts[i++],41,ink,855,left,800);
        }
        for(let k=start;k<rows.length;k++) rows[k].fact=true;
        y+=16;
      }
    }
    if(info.machine_highlights || (info.show_role && info.translated)) text(data.auto,29,rust,895,88,650);
    if(info.honors) {y+=8;text(info.honors,36,rust,895,88,750);}
    const foot=y+18;
    const qrY=foot+3;
    const signature=[info.family,info.location].filter(Boolean).join("  ·  ");
    rows.push({line:signature,face:font(37,750),left:84,width:code?630:915,color:token("faint"),top:foot+214});
    canvas.width=1080;
    canvas.height=Math.ceil(foot+277);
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
    c.drawImage(logo,76,foot+29,520,125);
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
    function slash(x,top,length,tone){
      c.save();c.translate(x,top);c.rotate(-.045);
      c.beginPath();c.moveTo(-9,5);c.lineTo(length,0);c.lineTo(length-19,14);
      c.lineTo(0,18);c.fillStyle=tone;c.fill();c.restore();
    }
    stick(79,scene-11,108,-.27);
    stick(166,scene-41,53,.28);
    stick(1001,scene-16,82,.22);
    sparks.forEach(([x,top],i)=>stick(x,top,47,.24-i*.4));
    for(const [i,row] of rows.entries()){
      c.save();c.font=row.face;c.fillStyle=row.color;c.textAlign="left";
      if(i>=titleStart && i<titleEnd){
        const size=Math.min(row.width,c.measureText(row.line).width);
        c.translate((1080-size)/2,row.top+size*.021);c.rotate(-.042);c.transform(1,0,-.09,1,0,0);
        c.lineJoin="round";
        const length=Math.min(row.width,c.measureText(row.line).width);
        if(i===titleEnd-1) slash(0,0,length+8,flare);
        for(const [dy,width,tone] of [[7,23,ink],[0,20,paper]]){
          c.lineWidth=width;c.strokeStyle=tone;c.strokeText(row.line,0,dy,row.width);
        }
        c.fillText(row.line,0,0,row.width);
        if(i===titleEnd-1 && length<row.width-95){
          for(const side of [-1,1]){
            c.save();c.translate(side===1?length+35:-35,-32);c.scale(side,1);
            for(const a of [-.58,0,.58]){
              c.save();c.rotate(a);slash(7,-9,a?52:83,token("hair"));c.restore();
            }
            c.restore();
          }
        }
      }else{
        if(row.fact){
          // Underline a measured quantity; never infer one or edit the original wording.
          const measure=row.line.match(/[0-9]+(?:[.:/][0-9]+)*(?:[%°℃℉]|[a-zA-Z]+|克|分钟|小时|遍|次)?/u);
          if(measure && c.measureText(row.line).width<=row.width){
            slash(row.left+c.measureText(row.line.slice(0,measure.index)).width,row.top-8,c.measureText(measure[0]).width+13,flare);
          }
        }
        c.fillText(row.line,row.left,row.top,row.width);
      }
      c.restore();
    }
    if(code){
      const modules=code.naturalWidth/12;
      const n=Math.max(1,Math.floor(260/modules))*modules;
      c.imageSmoothingEnabled=true;
      c.imageSmoothingQuality="high";
      c.drawImage(code,Math.round(879-n/2),Math.round(qrY+130-n/2),n,n);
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
