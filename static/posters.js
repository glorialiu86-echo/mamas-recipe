// Two print layouts share only authorized images and drawing primitives. No model runs on a poster page.
(() => {
  const $ = id=>document.getElementById(id);
  const root=$("actions"), data=root.dataset, status=$("message"), button=$("save");
  const info=JSON.parse($("poster-info").textContent);
  const url=new URL(info.path,location.origin);
  const picker=$("poster-lang");
  const dialog=$("share-view"), output=$("output"), track=root.querySelector(".share-track");
  const images=[$("poster"),$("poster-next")];
  const standalone=picker ? null : root.closest("main");
  const initial=JSON.parse(JSON.stringify(info)), originalTitle=document.title;
  let selected=picker?.value, generation=0, editions=[], pending;

  async function projection(dest,signal){
    const check=new URL(dest);
    check.searchParams.set("art","1");
    const response=await fetch(check,{cache:"no-store",redirect:"error",signal});
    if(!response.ok) throw Error();
    return response.json();
  }
  if(picker) picker.onchange=async function(){
    const status=$("language-message");
    const dest=new URL(url);
    dest.searchParams.set("lang",this.value);
    const controls=[picker,button];
    controls.forEach(el=>el.disabled=true);
    clearPoster();
    status.textContent="…";
    let timer;
    try {
      const controller=new AbortController();
      timer=setTimeout(()=>controller.abort(),10000);
      const {content}=await projection(dest,controller.signal);
      const lines=document.querySelectorAll("#postcard .poster-picks div");
      if(content.path!==dest.pathname+dest.search || content.quote!==info.quote ||
        content.kind!=="recorder" || content.highlights.length!==lines.length) throw Error();
      url.href=dest.href;
      selected=this.value;
      Object.assign(info,content);
      data.public=info.path;

      $("poster-title").textContent=info.title;
      lines.forEach((line,i)=>line.textContent=info.highlights[i]);
      $("poster-auto").hidden=!info.machine_title;
      $("poster-source").hidden=!info.fallback;
      status.textContent="";
    } catch {
      this.value=selected;
      status.textContent=picker.dataset.retry;
    } finally {
      clearTimeout(timer);
      controls.forEach(el=>el.disabled=false);
    }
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
  async function render({content:info,qr}){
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
    const voiceSize=cook?88:72;
    y=quoteTop+(photo?(cook?-27:-38):48);
    if(cook){
      text(info.prefix,voiceSize,token("hair"),890,95);
    }else{
      c.font=font(144);
      const width=c.measureText(info.title).width;
      const size=Math.max(94,Math.min(122,Math.floor(144*888/Math.max(1,width))));
      text(info.title,size,token("hair"),890,95);
    }
    const stickerEnd=rows.length;
    y+=12;
    if(info.show_role) { text(info.role,40,flare,896,92,700);y+=8; }
    // Balance short quotes within their existing line count. Never change the words.
    const quoteStart=rows.length, baseline=y;
    const quote=width=>text(info.quote,voiceSize,cook?ink:paper,width,97,cook?900:750);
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
        text(pause,voiceSize,cook?ink:paper,886,97,cook?900:750);
        text(info.quote.slice(pause.length),voiceSize,cook?ink:paper,width,97,cook?900:750);
        if(rows.length-quoteStart!==count){
          rows.length=quoteStart;rows.push(...saved);y=end;
        }
      }
      for(let k=quoteStart;k<rows.length;k++) rows[k].width=886;
    }
    const quoteEnd=y+50;
    const panelEnd=rows.length;
    const bullets=[];
    let foot,qrY,logoY,height;
    if(cook){
      // The quote leads straight to the invitation when there are no honors.
      y=quoteEnd;
      if(info.awards.length){
        const band=y;
        let end=y;
        const span=920/info.awards.length;
        info.awards.forEach(({count,unit,label},i)=>{
          const center=80+span*(i+.5);
          const digits=new Intl.NumberFormat(/^[a-z]{2,3}$/.test(info.lang)?info.lang:"en").format(count);
          const east=["zh","ja","ko"].includes(info.lang);
          const numberFace=font(82), unitFace=font(east?46:39,800);
          c.font=unitFace;
          const unitWidth=c.measureText(unit).width, gap=east?8:14;
          c.font=numberFace;
          const numberWidth=Math.min(c.measureText(digits).width,span-32-gap-unitWidth);
          const left=center-(numberWidth+gap+unitWidth)/2;
          rows.push({line:digits,face:numberFace,left,width:numberWidth,color:rust,top:band+78});
          rows.push({line:unit,face:unitFace,left:left+numberWidth+gap,width:unitWidth+1,color:rust,top:band+(east?68:73)});
          y=band+92;
          const start=rows.length;
          text(label,39,ink,span-30,center,700);
          for(let k=start;k<rows.length;k++) rows[k].center=true;
          end=Math.max(end,y);
        });
        y=end+44;
      }
      if(info.reach){
        const first=rows.length;
        text(info.reach.heading,41,ink,890,540,700);
        y+=9;
        // Keep a multi-word place together whenever it fits.
        c.font=font(58);
        let line="";
        for(const [index,place] of info.reach.names.entries()){
          const name=place+(info.reach.more && index===info.reach.names.length-1?"…":"");
          const candidate=line?line+" · "+name:name;
          if(line && c.measureText(candidate).width>890){
            text(line,58,rust,890,540);line=name;
          }else line=candidate;
        }
        text(line,58,rust,890,540);
        for(let k=first;k<rows.length;k++) rows[k].center=true;
        y+=37;
      }
      foot=y;
      y+=27;
      const max=code?645:895, inviteStart=rows.length;
      {
        // Balance short translated calls to action without shrinking the type.
        const start=rows.length, top=y;
        const wrap=w=>{rows.length=start;y=top;text(info.invite,46,ink,w,89,800);};
        wrap(max);
        const lines=rows.length-start;
        if(lines>1){
          const width=Math.ceil(c.measureText(info.invite).width/lines);
          let chosen=max;
          for(let trial=width;trial<max;trial+=16){
            wrap(trial);
            if(rows.length-start===lines){chosen=trial;break;}
          }
          wrap(chosen);
          for(let k=start;k<rows.length;k++) rows[k].width=max;
        }
      }
      if(!code) for(let k=inviteStart;k<rows.length;k++){
        rows[k].center=true;
        rows[k].left=540;
      }
      logoY=y+25;
      height=Math.max(logoY+90,foot+(code?265:0));
      qrY=foot+(height-foot)/2-112;
    }else{
      y=quoteEnd+40;
      for(const line of info.highlights){
        bullets.push(y+30);
        text(line,51,ink,848,132,700);
        y+=15;
      }
      if(info.machine_title || (info.show_role && info.translated)) text(data.auto,29,rust,895,88,600);
      if(info.honors) {y+=8;text(info.honors,34,rust,895,88,650);}
      foot=y+4;qrY=foot+4;logoY=foot+43;
      const signature=info.family;
      rows.push({line:signature,face:font(32,550),left:92,width:code?650:895,color:token("faint"),top:foot+146});
      height=foot+(code?251:192);
    }
    canvas.width=1080;
    canvas.height=cook?Math.ceil(height/3)*3:Math.ceil(height);
    function box(x,top,width,height,r,fill,stroke){
      c.beginPath();
      if(c.roundRect) c.roundRect(x,top,width,height,r);else c.rect(x,top,width,height);
      c.fillStyle=fill;c.fill();
      if(stroke){c.lineWidth=8;c.strokeStyle=ink;c.stroke();}
    }
    box(0,0,1080,canvas.height,0,paper);
    if(cook){
      if(photo){
        c.save();c.beginPath();c.rect(0,0,1080,quoteTop);c.clip();
        c.translate(540,scene+h*.48);
        c.fillStyle=cream;c.fillRect(-1500,-1500,3000,3000);
        for(let i=0;i<34;i++){
          c.rotate(Math.PI/17);
          c.beginPath();c.moveTo(0,0);c.lineTo(1500,-58);c.lineTo(1500,58);
          c.fillStyle="#f8d5ab";c.fill();
        }
        c.restore();
        box(44,scene-4,992,h-rise,40,ink,true);
      }
      box(88,foot,904,4,2,"#eab789");
      c.drawImage(logo,code?86:448,logoY,184,44);
    }else{
      box(0,0,1080,scene+66,0,token("hair"));
      c.fillStyle="rgba(65,35,28,.21)";
      for(let i=0;i<1080;i+=17)for(let j=0;j<scene+40;j+=17){
        c.beginPath();c.arc(i+(j%2)*8,j,2.6,0,Math.PI*2);c.fill();
      }
      c.drawImage(logo,86,logoY,208,50);
      box(44,scene-4,992,quoteEnd-scene+4,40,ink,true);
    }
    function stick(x,top,size,angle){
      c.save();c.translate(x,top);c.rotate(angle);
      c.drawImage(star,-size/2,-size/2,size,size);c.restore();
    }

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
      shadow.addColorStop(0,"rgba(65,35,28,0)");shadow.addColorStop(1,cook?paper:ink);
      box(cook?0:48,quoteTop-Math.min(h*.075,55),cook?1080:984,Math.min(h*.075,55),0,shadow);
    }
    if(photo) stick(84,scene-11,87,-.24);
    if(cook && photo){stick(987,scene-16,100,.2);stick(916,scene-54,52,-.28);}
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
        c.textAlign=row.center?"center":"left";c.fillText(row.line,row.left,row.top,row.width);
      }
      c.restore();
    }
    if(code){
      const modules=code.naturalWidth/12;
      const n=Math.max(1,Math.floor(252/modules))*modules;
      c.imageSmoothingEnabled=true;
      c.imageSmoothingQuality="high";
      c.drawImage(code,Math.round(891-n/2),cook?Math.round((qrY+112-n/2)/3)*3:Math.round(qrY+112-n/2),n,n);
    }
    return new Promise((resolve,reject)=>canvas.toBlob(blob=>{
      if(!blob) return reject();
      const reader=new FileReader();
      reader.onload=()=>resolve(reader.result);
      reader.onerror=reject;
      reader.readAsDataURL(blob);
    },"image/png"));
  }

  function clearPoster(){
    generation++;
    pending?.abort();
    editions=[];
    output.hidden=true;
    images.forEach(img=>img.removeAttribute("src"));
    data.public=info.path;
    status.textContent="";
    $("send").disabled=true;
  }
  function updatePage(){
    const index=track.scrollLeft>track.clientWidth/2 ? 1 : 0;
    const path=editions[index]?.path || info.path;
    if(!path || path===data.public) return;
    data.public=path;
    status.textContent="";
  }
  track.onscroll=()=>{
    root.classList.toggle("second",track.scrollLeft>track.clientWidth/2);
    updatePage();
  };
  dialog.onkeydown=e=>{
    if(e.target.tagName!=="INPUT" && ["ArrowLeft","ArrowRight"].includes(e.key)){
      e.preventDefault();
      track.scrollLeft=e.key==="ArrowLeft" ? 0 : track.clientWidth;
    }
  };
  root.querySelectorAll(".share-dots i").forEach((dot,i)=>{
    dot.onclick=()=>track.scrollLeft=i*track.clientWidth;
  });

  // A second design never publishes a cook page or assumes a family relationship.
  async function designs(signal){
    const first=await projection(url,signal);
    const current=first.content;
    if(info.kind==="recorder") info.honors=current.honors;
    else {info.awards=current.awards;info.reach=current.reach;}
    if(JSON.stringify(current)!==JSON.stringify(info)) throw Error();
    let second;
    if(info.kind==="cook" || data.tribute==="1"){
      const path=data.path+(info.kind==="cook"?"card/":"thanks/")+info.suffix;
      second=await projection(new URL(path,location.origin),signal);
      if(second.content.path!==path || second.content.quote!==info.quote) throw Error();
    }else{
      second={qr:first.qr,content:{...current,kind:"cook",show_role:false,
        prefix:"",awards:[],invite:current.family}};
    }
    return [first,second];
  }
  async function verify(contents,signal){
    await Promise.all(contents.map(async content=>{
      const latest=await projection(new URL(content.path,location.origin),signal);
      if(JSON.stringify(latest.content)!==JSON.stringify(content)){
        if(standalone && !standalone.querySelector("textarea")?.value) location.reload();
        throw Error();
      }
    }));
  }
  function lock(locked){
    if(picker) picker.disabled=locked;
    button.disabled=locked;
    $("send").disabled=locked;
  }
  async function openShare(){
    if(dialog.open || button.disabled) return;
    clearPoster();
    const attempt=generation;
    dialog.showModal();
    status.textContent="…";
    lock(true);
    const controller=new AbortController();
    pending=controller;
    const deadline=new Promise((_,reject)=>{
      controller.signal.addEventListener("abort",()=>reject(Error()),{once:true});
    });
    const timer=setTimeout(()=>controller.abort(),25000);
    try{
      const pair=await Promise.race([designs(controller.signal),deadline]);
      const contents=pair.map(item=>item.content);
      if(contents[0].path===contents[1].path) contents.pop();
      const png=await Promise.race([Promise.all(pair.map(render)),deadline]);
      await verify(contents,controller.signal);
      if(attempt!==generation || !dialog.open || document.hidden) return;
      editions=contents;
      images.forEach((image,i)=>{
        const item=pair[i].content;
        image.alt=(item.title || item.prefix || "")+" "+item.quote;
        image.src=png[i];
      });
      output.hidden=false;
      track.scrollLeft=0;
      root.classList.remove("second");
      status.textContent="";
      lock(false);
    }catch{
      if(attempt!==generation) return;
      clearPoster();
      lock(false);
      $("send").disabled=true;
      status.textContent=data.failed;
    }finally{clearTimeout(timer);}
  }
  button.onclick=openShare;
  document.querySelector(".quick-share")?.addEventListener("click",e=>{
    e.preventDefault();
    openShare();
  });
  $("share-close").onclick=()=>dialog.close();
  dialog.onclose=()=>{
    if(standalone?.classList.contains("checking-share")) return;
    clearPoster();
    lock(false);
    if(location.hash==="#share") history.replaceState(null,"",location.pathname+location.search);
  };

  document.addEventListener("visibilitychange",async()=>{
    if(!standalone && !dialog.open) return;
    pending?.abort();
    const attempt=++generation;
    if(standalone){
      document.title="Mama’s Recipe";
      standalone.classList.add("checking-share");
    }
    output.hidden=true;
    lock(true);
    status.textContent="…";
    if(document.hidden) return;
    const controller=new AbortController();
    pending=controller;
    const timer=setTimeout(()=>controller.abort(),10000);
    try{
      await verify(standalone?[initial,...editions.slice(1)]:editions,controller.signal);
      if(attempt!==generation || document.hidden) return;
      if(standalone){
        document.title=originalTitle;
        standalone.classList.remove("checking-share","share-unavailable");
      }
      $("refresh-share")?.remove();
      output.hidden=!editions.length;
      status.textContent="";
      lock(false);
      if(dialog.open && !editions.length) dialog.close();
    }catch{
      if(attempt!==generation || document.hidden) return;
      clearPoster();
      status.textContent=data.failed;
      if(!standalone){
        button.disabled=picker.disabled=false;
        return;
      }
      if(dialog.open) dialog.close();
      standalone.classList.add("share-unavailable");
      if(!$("refresh-share")){
        const refresh=document.createElement("a");
        refresh.id="refresh-share";
        refresh.href=url.href;
        refresh.textContent=data.failed;
        standalone.prepend(refresh);
      }
    }finally{clearTimeout(timer);}
  });
  addEventListener("pageshow",e=>{if(e.persisted)location.reload();});
  if(standalone && location.hash==="#share") openShare();
})();
