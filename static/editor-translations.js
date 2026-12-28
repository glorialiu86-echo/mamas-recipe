// Labels bind text to the recipe. Layout is only for human readability.
function recipeTranslationRequest(code,name,language,source,origin,measurements){
  const context=[origin.country,origin.region].filter(Boolean).join(", ");
  return "Translate the "+source.length+" numbered passages from "+language+" into "+name+" ("+code+").\n"+
    "Return only the translated passages. Keep each [language:number] label exactly as printed, once, at the start of a line. Use plain text, actual line breaks and ordinary punctuation. No JSON or escaping.\n"+
    "Keep paragraph breaks inside each passage. Keep the family’s voice, humor and uncertainty. Preserve numbers, fractions, units and temperatures exactly. Do not add facts.\n"+
    (context ? "Family roots: "+context+". Use this only to interpret local dishes, without assuming where they originated.\n" : "")+
    (origin.city ? "Use the local name or transliteration of the same city for "+origin.city+".\n" : "")+
    (measurements ? "Measurements for context only: "+measurements+"\n" : "")+
    "\n"+source.map((text,i)=>"["+code+":"+(i+1)+"] "+text).join("\n");
}

function readTranslationReply(text,code,expected){
  const body=text.trim().replace(/^\x60{3}(?:text|plaintext|json)?\s*\n([\s\S]*?)\n\x60{3}$/i,"$1").trim();
  // Copying rendered chat text can flatten paragraphs and strip Markdown
  // punctuation independently. Use language + item number, never line offsets.
  if(body.startsWith("{")) return readLegacyTranslation(text,code);
  const markers=/(?:^|\s)(?:\[\s*([a-z]{2,3})\s*[:：]\s*(\d+)\s*\]|([a-z]{2,3})\s*[:：]\s*(\d+)(?=\s|$))/gi;
  const marks=[...body.matchAll(markers)];
  if(!marks.length) return readLegacyTranslation(text,code);
  if(marks[0].index!==0) return {error:"format"};
  const values=[];
  for(const [i,mark] of marks.entries()){
    if((mark[1]||mark[3]).toLowerCase()!==code) return {error:"mismatch"};
    const id=Number(mark[2]||mark[4]);
    if(id<1 || id>expected || values[id-1]!==undefined) return {error:"numbered",item:mark[0].trim()};
    values[id-1]=body.slice(mark.index+mark[0].length,marks[i+1]?.index).trim();
  }
  for(let i=0;i<expected;i++){
    if(!values[i]) return {error:"numbered",item:"["+code+":"+(i+1)+"]"};
  }
  return {values};
}

// Keep accepting earlier requests. Never unescape valid JSON twice.
function readLegacyTranslation(text,code){
  const body=text.slice(text.indexOf("{"),text.lastIndexOf("}")+1);
  const match=body.match(/^\{\s*(?:"([a-z]{2,3})"|“([a-z]{2,3})”)\s*:\s*([\s\S]+)\}$/);
  if(!match) return {error:"format"};
  if((match[1]||match[2])!==code) return {error:"mismatch"};
  const content=match[3].trim();
  const list=content.startsWith('"') ? "["+content+"]" : content;
  try {
    let values;
    try { values=JSON.parse(list); }
    catch {
      // Some clipboard exports double every escape in the entire list.
      if(!list.includes('\\\\"')) return {error:"format"};
      values=JSON.parse(list.replace(/\\\\(?=["\\nrt])/g,"\\"));
    }
    if(Array.isArray(values) && values.every(value=>typeof value==="string")) return {values};
  } catch { /* Never guess unfinished strings or choose between replies. */ }
  return {error:"format"};
}

function showTranslationError(key,field,expected,actual){
  const block=field.closest(".translation-block");
  const message=block.querySelector(".translation-feedback");
  const raw=block.querySelector("[data-reply-language]");
  const labels=document.getElementById("translation-messages").dataset;
  message.textContent=(labels[key] || "").replace("{expected}",expected).replace("{actual}",actual);
  if(key && key!=="loading" && block.closest("#editor-translation")){
    if(block.hasAttribute("data-added")) message.textContent+=" "+labels.kept;
    else if(block.dataset.language!=="en") message.textContent+=" "+labels.skipped;
  }
  message.hidden=!key;
  block.toggleAttribute("data-problem",!!key && key!=="loading");
  raw.setAttribute("aria-invalid",String(block.hasAttribute("data-problem")));
}
function translationAdded(row,added){
  row.block.toggleAttribute("data-added",added);
  row.raw.placeholder=added ? "✓ "+document.getElementById("translation-messages").dataset.added : row.empty;
  row.raw.setAttribute("aria-label",added ? row.label+" · "+row.raw.placeholder : row.label);
}
function setupTranslationRows(page,{onCopy,onReply,expected=()=>JSON.parse(document.getElementById("lines").textContent).length,onError=showTranslationError}){
  const rows=new Map();
  for(const block of page.querySelectorAll(".translation-block")){
    const code=block.dataset.language;
    const copy=block.querySelector("[data-copy-language]"), raw=block.querySelector("[data-reply-language]");
    const file=block.querySelector("[data-file-language]"), edit=block.querySelector("[data-edit-language]");
    const list=block.querySelector("[data-lines]"), remove=block.querySelector("[data-remove-language]");
    const row={block,copy,raw,file,edit,list,remove,loading:false,empty:raw.placeholder,label:raw.getAttribute("aria-label")};
    rows.set(code,row);
    let revision=0;
    // album.js handles clipboard permission failures and manual selection.
    copy.addEventListener("click",event=>{
      const request=onCopy(code,copy);
      if(!request) event.stopImmediatePropagation();
      else document.getElementById(copy.dataset.copyPrompt).value=request;
    },true);
    function accept(){
      onError("",raw);
      if(!raw.value.trim()) return;
      if(raw.value.length>500000) return onError("size",raw);
      const {values,error,item}=readTranslationReply(raw.value,code,expected(code));
      if(error) return onError(error,raw,item);
      if(onReply(code,values)){
        copy.cancelCopy?.();
        raw.value="";
      }
    }
    // A second complete paste replaces a failed attempt, even on mobile
    // where the caret is usually still at the end of the previous reply.
    raw.addEventListener("paste",event=>{
      if(!raw.value.trim() || !event.clipboardData) return;
      const text=event.clipboardData.getData("text/plain");
      if(!text.trim() || text.length>500000 || !readTranslationReply(text,code,expected(code)).values) return;
      event.preventDefault();
      raw.value=text;
      raw.dispatchEvent(new Event("input",{bubbles:true}));
    });
    raw.oninput=()=>{
      revision++;
      row.loading=false;
      accept();
    };
    file.onchange=async()=>{
      const selected=file.files[0];
      if(!selected) return;
      file.value="";
      const version=++revision;
      row.loading=false;
      if(selected.size>500000) return onError("size",raw);
      row.loading=true;
      onError("loading",raw);
      let timer;
      try {
        const bytes=await Promise.race([selected.arrayBuffer(),new Promise((_,reject)=>{timer=setTimeout(reject,10000);})]);
        if(version!==revision) return;
        const text=new TextDecoder("utf-8",{fatal:true}).decode(bytes);
        if(!text.trim()) throw Error();
        raw.value=text;
      }catch{
        if(version===revision) onError("file",raw);
        return;
      }finally{
        clearTimeout(timer);
        if(version===revision) row.loading=false;
      }
      accept();
      page.dispatchEvent(new Event("draft-change",{bubbles:true}));
    };
  }
  return rows;
}

// Associate translations with exact source text, never with a new row index.
function setupEditorTranslations(page,readDoc,reveal,stop){
  const initial=JSON.parse(document.getElementById("initial-translations").textContent);
  const drafts=new Map(), copied=new Map();
  const fields=JSON.parse(document.getElementById("translation-fields").textContent);
  const rows=setupTranslationRows(page,{
    onCopy,onReply,expected:code=>(copied.get(code) || current).source.length
  });
  const prompt=page.querySelector("#editor-prompt");
  let current;
  // The order and deduplication here match kitchen.translations.lines.
  function snapshot(){
    const doc=readDoc(), ingredients=doc.ingredients || [];
    const source=[...fields.map(key=>doc[key]),...ingredients.map(item=>item.name),
      ...(doc.steps||[]),...(doc.highlights||[]),...ingredients.map(item=>item.original),
      doc.yield_text,doc.relation,...doc.festivals,doc.city];
    const recipeSource=[...new Set(source.filter(Boolean))];
    if(doc.sharedStory) source.push(doc.sharedStory);
    const language=doc.language || "";
    return {doc,recipeSource,source:[...new Set(source.filter(Boolean))],language,original:language.split("-")[0].toLowerCase()};
  }
  function block(key,field){
    showTranslationError(key,field);
    reveal(field);
    throw stop;
  }
  function merge(bundle,source){
    for(const [code,values] of Object.entries(bundle)){
      const lines=drafts.get(code) || new Map();
      source.forEach((text,i)=>{
        if(!lines.get(text)?.edited) lines.set(text,{value:values[i]});
      });
      drafts.set(code,lines);
    }
  }
  function valid(text,value){
    return value.trim() && !value.includes("\0") && [...value].length<=40000 && sameNumbers(text,value);
  }
  function incomplete(lines){
    return current.source.some(text=>!valid(text,lines.get(text)?.value || ""));
  }
  const progress=page.querySelector("#draft-translations");
  function updateProgress(){
    if(!progress) return;
    const count=[...drafts].filter(([code,lines])=>code!==current.original && !incomplete(lines)).length;
    progress.hidden=!drafts.size && ![...rows.values()].some(row=>row.raw.value.trim());
    const text=progress.dataset.label.replace("{count}",count);
    if(progress.textContent!==text) progress.textContent=text;
  }
  page.addEventListener("input",event=>{if(event.target.matches("[data-reply-language]")) updateProgress();});
  function mark(code){
    const {copy,edit}=rows.get(code);
    translationAdded(rows.get(code),drafts.has(code) && !incomplete(drafts.get(code)));
    const lines=drafts.get(code);
    edit.hidden=!lines;
    if(lines && !incomplete(lines)){
      copy.dataset.added="";
      edit.dataset.status="✓";
    }else{
      delete copy.dataset.added;
      edit.dataset.status="⚠";
    }
  }
  function render(code,open=false){
    mark(code);
    const {edit,list,remove}=rows.get(code);
    edit.setAttribute("aria-expanded",String(open));
    list.hidden=remove.hidden=!open;
    list.replaceChildren();
    if(!open) return;
    const lines=drafts.get(code);
    for(const text of current.source){
      const item=document.createElement("li");
      const label=document.createElement("label"), field=document.createElement("textarea");
      label.dir="auto";
      label.lang=current.language;
      label.textContent=text;
      field.lang=code;
      field.dir="auto";
      field.rows=2;
      field.value=lines.get(text)?.value || "";
      function check(){
        if(valid(text,field.value)) field.removeAttribute("aria-invalid");
        else field.setAttribute("aria-invalid","true");
      }
      field.oninput=()=>{
        lines.set(text,{value:field.value,edited:true});
        check();
        mark(code);
        updateProgress();
        if(!incomplete(lines) && !rows.get(code).raw.value) showTranslationError("",field);
      };
      check();
      label.append(field);
      item.append(label);
      list.append(item);
    }
  }
  for(const [code,row] of rows){
    row.edit.onclick=()=>render(code,row.list.hidden);
    row.remove.onclick=()=>{
      drafts.delete(code);
      copied.delete(code);
      updateProgress();
      render(code);
      showTranslationError("",row.raw);
      row.raw.focus();
      page.dispatchEvent(new Event("draft-change",{bubbles:true}));
    };
  }
  // Reuse only unambiguous formatting changes. Keep the actual source
  // (and its line breaks) untouched for saving and future requests.
  function carryFormatting(before,after){
    const removed=before.filter(text=>!after.includes(text));
    const added=after.filter(text=>!before.includes(text));
    if(!removed.length || !added.length) return;
    const equivalent=(a,b)=>[""," "].some(space=>{
      const join=t=>t.replace(/[ \t]*[\r\n]+[ \t]*/g,space);
      return join(a)===join(b);
    });
    for(const text of added){
      const matches=removed.filter(old=>equivalent(old,text));
      if(matches.length!==1 || added.filter(t=>equivalent(matches[0],t)).length!==1) continue;
      for(const lines of drafts.values()){
        const saved=lines.get(matches[0]);
        if(saved && !lines.get(text)?.edited) lines.set(text,saved);
      }
    }
  }
  function refresh(){
    const next=snapshot();
    const changed=!current || current.language!==next.language || JSON.stringify(current.source)!==JSON.stringify(next.source);
    if(changed && current?.language===next.language) carryFormatting(current.source,next.source);
    current=next;
    if(changed){
      updateProgress();
      for(const [code,row] of rows){
        if(!row.raw.value) showTranslationError("",row.raw);
        row.block.hidden=code===next.original;
        render(code,!row.list.hidden);
        if(!row.block.hidden && drafts.has(code) && incomplete(drafts.get(code))) showTranslationError("changed",row.raw);
      }
    }
    prompt.hidden=true;
    prompt.value="";
  }
  function onCopy(code,button){
    refresh();
    const {doc,language,source,original}=current;
    if(!language || !source.length || code===original) return showTranslationError("source",button);
    copied.set(code,{source,language});
    page.dispatchEvent(new Event("draft-change",{bubbles:true}));
    const measurements=(doc.ingredients||[]).filter(item=>item.amount || item.unit)
      .map(item=>[item.name,item.amount,item.unit].filter(Boolean).join(" "));

    return recipeTranslationRequest(code,button.dataset.name,language,source,doc,measurements.join(" · "));
  }
  function onReply(code,values){
    refresh();
    const row=rows.get(code);
    const {source,language}=copied.get(code) || current;
    if(!current.language || !current.source.length) return showTranslationError("source",row.raw);
    if(language!==current.language || code===current.original) return showTranslationError("changed",row.raw);
    if(values.length!==source.length) return showTranslationError("count",row.raw,source.length,values.length);
    // Validate replacements before touching the accepted draft. A failed
    // paste must not erase a previously usable version of this language.
    const previous=drafts.get(code);
    if(previous && !incomplete(previous)){
      const bad=source.findIndex((text,i)=>!valid(text,values[i]));
      if(bad!==-1) return showTranslationError("quantity",row.raw,"["+code+":"+(bad+1)+"]");
      if(source.some((text,i)=>text!==current.source[i]) || source.length!==current.source.length)
        return showTranslationError("changed",row.raw);
    }
    merge({[code]:values},source);
    if(source!==current.source) carryFormatting(source,current.source);
    copied.delete(code);
    updateProgress();
    render(code);
    if(incomplete(drafts.get(code))){
      const changed=JSON.stringify(source)!==JSON.stringify(current.source);
      showTranslationError(changed ? "changed" : "complete",row.raw);
    }
    return true;
  }
  function serialize(publish){
    refresh();
    const {source,language,original}=current;
    if(!source.length || !language) return null;
    const bundle={},storyBundle={};
    const {recipeSource,doc}=current;
    for(const [code,lines] of drafts){
      if(code===original || recipeSource.some(text=>!valid(text,lines.get(text)?.value || ""))) continue;
      const storyValue=lines.get(doc.sharedStory)?.value || "";
      const hasStory=doc.sharedStory && valid(doc.sharedStory,storyValue);
      // Private saves retain the recipe even while the story is being translated.
      if(publish && doc.sharedStory && !hasStory) continue;
      bundle[code]=recipeSource.map(text=>lines.get(text).value);
      if(hasStory) storyBundle[code]=[storyValue];
    }
    // A pending or rejected replacement never joins that set.
    if(publish && original!=="en" && !bundle.en){
      const row=rows.get("en");
      if(row.loading) block("loading",row.raw);
      if(row.raw.value.trim() && row.block.hasAttribute("data-problem")){
        reveal(row.raw);
        throw stop;
      }
      if(drafts.has("en")) block("complete",row.edit);
      block("english",row.raw);
    }
    const story=Object.keys(storyBundle).length ? {
      text:doc.sharedStory,bundle:storyBundle,memory:doc.storyIdentity
    } : undefined;
    return Object.keys(bundle).length ? {source:recipeSource,language,bundle,story} : null;
  }
  const priorStory=document.getElementById("story-translations");
  if(priorStory) merge(JSON.parse(priorStory.textContent),[document.querySelector("#memory-rows textarea").defaultValue.trim()]);
  if(initial) merge(initial.bundle,initial.source.map(text=>text.replace(/\r\n?/g,"\n")));
  refresh();
  function capture(){
    return {
      fields,
      drafts:[...drafts].map(([code,lines])=>[code,[...lines]]),
      copied:[...copied],
      pending:[...rows].filter(([,row])=>row.raw.value).map(([code,row])=>[code,row.raw.value]),
      expanded:page.querySelector("#optional-translations").open
    };
  }
  function restore(data){
    drafts.clear();
    for(const [code,lines] of data.drafts) drafts.set(code,new Map(lines));
    // Earlier snapshots did not ask for the tool line. Preserve their
    // accepted text exactly as the server does for already-open editors.
    const {doc}=snapshot();
    if(!data.fields && doc.tools){
      for(const lines of drafts.values()){
        if(!lines.has(doc.tools)) lines.set(doc.tools,{value:doc.tools});
      }
    }
    for(const [code,request] of data.copied) copied.set(code,request);
    current=null;
    refresh();
    page.querySelector("#optional-translations").open=data.expanded;
    for(const [code,text] of data.pending){
      const row=rows.get(code);
      if(!row) continue;
      row.raw.value=text;
      // Recompute errors without treating restored text as a new submission.
      const expected=(copied.get(code)||current).source.length;
      const {error,item,values}=readTranslationReply(text,code,expected);
      if(error) showTranslationError(error,row.raw,item);
      else if(values.length!==expected) showTranslationError("count",row.raw,expected,values.length);
      else showTranslationError("complete",row.raw);
    }
    updateProgress();
  }
  return {refresh,serialize,capture,restore};

}
