// A synchronous tab snapshot survives navigation. An encrypted device copy
// allows explicit recovery after closing a tab during the same login.
window.editorDrafts=(()=>{
  const scope=document.body.dataset.editorScope;
  const prefix="mama-editor:"+scope+":";
  const device="mama-recovery:"+scope.slice(0,8)+":";
  const ttl=24*60*60*1000;
  const pending=new Map();
  const encoder=new TextEncoder();
  let secret;
  function encryptionKey(){
    // The login-specific value comes from the server, never from localStorage.
    if(!secret) secret=crypto.subtle.importKey("raw",
      Uint8Array.from(scope.slice(8).match(/../g),part=>parseInt(part,16)),
      "AES-GCM",false,["encrypt","decrypt"]);
    return secret;
  }
  function encode(bytes){
    let binary="";
    for(let i=0;i<bytes.length;i+=8192) binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
    return btoa(binary);
  }
  function decode(value){
    return Uint8Array.from(atob(value),c=>c.charCodeAt(0));
  }
  function remove(id){
    pending.delete(id);
    try {sessionStorage.removeItem(prefix+id);} catch {}
    try {localStorage.removeItem(device+id);} catch {}
  }
  async function backup(id,text){
    const task={};
    pending.set(id,task);
    const iv=crypto.getRandomValues(new Uint8Array(12));
    const cipher=await crypto.subtle.encrypt(
      {name:"AES-GCM",iv,additionalData:encoder.encode(id)},await encryptionKey(),encoder.encode(text));
    if(pending.get(id)!==task) return;
    localStorage.setItem(device+id,JSON.stringify({time:Date.now(),iv:encode(iv),data:encode(new Uint8Array(cipher))}));
    pending.delete(id);
  }
  function write(id,data,unavailable){
    const text=JSON.stringify(data);
    try {sessionStorage.setItem(prefix+id,text);} catch {unavailable();}
    backup(id,text).catch(unavailable);
  }
  function read(id){
    try {return JSON.parse(sessionStorage.getItem(prefix+id));} catch {return null;}
  }
  async function recover(id,entry){
    const plain=await crypto.subtle.decrypt(
      {name:"AES-GCM",iv:decode(entry.iv),additionalData:encoder.encode(id)},
      await encryptionKey(),decode(entry.data));
    return JSON.parse(new TextDecoder().decode(plain));
  }
  function resume(id,data,hash){
    sessionStorage.setItem(prefix+id,JSON.stringify(data));
    const url=new URL(data.path,location.origin);
    url.hash=hash;
    if(!data.preview){
      url.search=data.search;
      location.assign(url);
      return;
    }
    // Rebuild an import preview. Never send a save or publication action.
    const form=document.createElement("form");
    form.method="post";
    form.action=url.href;
    const csrf=document.querySelector("form[action='/language/'] [name=csrfmiddlewaretoken]");
    const raw=document.createElement("textarea");
    raw.name="raw";
    raw.value=data.preview;
    const button=document.createElement("button");
    button.name="import";
    form.hidden=true;
    form.append(csrf.cloneNode(),raw,button);
    document.body.append(form);
    form.requestSubmit(button);
  }
  const list=document.getElementById("resume-drafts");
  const path=location.pathname==="/start/" ? "/record/" : location.pathname;
  const inputId="input:"+path;
  function unavailable(){
    if(!list) return;
    list.hidden=false;
    list.querySelector("small").hidden=false;
  }
  const input=list && document.querySelector(".author-start #raw");
  function show(id,data){
    if(data.path!==path || !list) return;
    const button=document.createElement("button");
    button.type="button";
    button.dataset.resume=id;
    button.className="plain";
    button.textContent=list.dataset.resume+(data.title ? " · "+data.title : "");
    button.onclick=()=>{
      try {resume(id,data,data.page || "family");} catch {unavailable();}
    };
    list.append(button);
    list.hidden=false;
  }
  async function init(){
    try {
      for(const key of Object.keys(sessionStorage)){
        if(key.startsWith("mama-editor:") && (!scope || !key.startsWith(prefix))) sessionStorage.removeItem(key);
      }
    } catch {}
    const historyKey=history.state?.recipeDraft;
    if(scope && list && historyKey?.startsWith(prefix)){
      const id=historyKey.slice(prefix.length), data=read(id);
      if(data?.preview && data.path===path) return resume(id,data,location.hash);
    }
    let edited=false;
    if(scope && input){
      input.addEventListener("input",()=>{
        edited=true;
        if(input.value) write(inputId,{path,raw:input.value},unavailable);
        else remove(inputId);
      });
    }
    const available=new Map();
    try {
      for(const key of Object.keys(sessionStorage)){
        if(key.startsWith(prefix)) available.set(key.slice(prefix.length),read(key.slice(prefix.length)));
      }
    } catch {}
    try {
      for(const key of Object.keys(localStorage)){
        if(!key.startsWith("mama-recovery:")) continue;
        if(!scope || !key.startsWith(device)){localStorage.removeItem(key);continue;}
        const id=key.slice(device.length);
        const entry=JSON.parse(localStorage.getItem(key));
        if(!entry || Date.now()-entry.time>ttl){localStorage.removeItem(key);continue;}
        if(!list || available.has(id)) continue;
        try {available.set(id,await recover(id,entry));} catch { /* Never use an unreadable copy. */ }
      }
    } catch {}
    if(!list || !scope) return;
    for(const [id,data] of available){
      if(!data || data.path!==path) continue;
      if(id===inputId){
        if(input && !edited && !input.value) input.value=data.raw;
      }else show(id,data);
    }
  }
  init().catch(unavailable);
  return {read,write,remove,inputId};
})();
