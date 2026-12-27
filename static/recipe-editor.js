(() => {
  const get=id=>document.getElementById(id);
  const editor=get("recipe-editor"), save=get("save"), error=get("editor-error");
  try {sessionStorage.removeItem("interview:"+location.pathname);} catch {}
  const initial=JSON.parse(get("initial-recipe").textContent);
  const rows=kind=>[...get(kind+"-rows").children];
  const numbering=()=>rows("step").forEach((row,i)=>row.querySelector(".step-number").textContent=i+1);
  const signal=()=>editor.dispatchEvent(new Event("input",{bubbles:true}));
  function append(kind,values={},focus=false){
    const group=get(kind+"-rows"), row=get(kind+"-row").content.firstElementChild.cloneNode(true);
    for(const field of row.querySelectorAll("[data-key]")) field.value=values[field.dataset.key] || "";
    if(values.original || values.basis) row.querySelector("details").open=true;
    if(kind==="step" && values.step) row.querySelector("textarea").rows=Math.min(7,Math.max(2,Math.ceil(values.step.length/18)));
    const file=row.querySelector("[data-step-file]");
    if(file){
      const image=row.querySelector("img"), clear=row.querySelector("[data-unpick]");
      clear.onclick=()=>{file.value="";file.dispatchEvent(new Event("change",{bubbles:true}));};
      file.onchange=async()=>{
        file.receipts=[];
        if(image.src) URL.revokeObjectURL(image.src);
        image.removeAttribute("src");
        image.hidden=true;
        const selected=file.files[0];
        clear.hidden=!selected;
        if(!selected) return;
        try{
          const blob=await window.mamaPhotoSource(selected);
          if(file.files[0]===selected){
            image.src=URL.createObjectURL(blob);
            image.hidden=false;
          }
        } catch { clear.hidden=false; }
      };
    }
    const add=get("new-"+kind);
    row.querySelector(".erase").onclick=()=>{
      if(file?.files.length) row.querySelector("[data-unpick]").click();
      row.remove();
      add.hidden=false;
      numbering();
      signal();
    };
    group.append(row);
    add.hidden=group.children.length>=(kind==="memory"?20:200);
    if(focus){
      numbering();
      row.querySelector("[data-key]").focus();
      signal();
    }
  }
  for(const item of initial.ingredients) append("ingredient",item);
  for(const text of initial.steps) append("step",{step:text});
  for(const item of initial.memories || []) append("memory",item);
  if(!initial.ingredients.length) append("ingredient");
  if(!initial.steps.length) append("step");
  numbering();
  for(const kind of ["ingredient","step","memory"]) get("new-"+kind).onclick=()=>append(kind,{},true);
  const read=row=>Object.fromEntries([...row.querySelectorAll("[data-key]")].map(el=>[el.dataset.key,el.value.trim()]));
  function issue(field,why){
    error.textContent=error.dataset[why];
    error.hidden=false;
    for(let node=field.parentElement;node;node=node.parentElement) if(node.tagName==="DETAILS") node.open=true;
    const group=field.closest(".edit-row") || field.closest("label");
    group.prepend(error);
    field.setAttribute("aria-invalid","true");
    field.setAttribute("aria-describedby",error.id);
    field.focus();
    error.scrollIntoView({block:"center"});
    throw error;
  }
  function collect(check){
    const doc={};
    for(const el of editor.querySelectorAll("[data-doc]")){
      const value=el.type==="checkbox"?el.checked:el.value.trim();
      if(value) doc[el.dataset.doc]=value;
    }
    if(get("edit-tags")){
      const tags=get("edit-tags").value.split(/[,，;；、]/).map(s=>s.trim()).filter(Boolean);
      if(tags.length) doc.festivals=tags;
    }
    const facts=[doc.conditions,doc.cues,doc.yield_text].filter(Boolean).flatMap(v=>v.split(/\r?\n/).map(s=>s.trim()));
    doc.ingredients=[];
    for(const row of rows("ingredient")){
      const item=read(row);
      if(!Object.values(item).some(Boolean)) continue;
      if(check && !item.name) issue(row.querySelector("input"),"missing");
      if(check && (item.basis && (!item.amount || !item.unit) ||
        item.original && (item.amount || item.unit) && !item.basis)) issue(row.querySelector("select"),"amount");
      if(!item.original) delete item.original;
      if(!item.basis) delete item.basis;
      if(!item.original && item.basis!=="estimated") facts.push([item.name,item.amount,item.unit].filter(Boolean).join(" "));
      doc.ingredients.push(item);
    }
    doc.steps=[];
    for(const row of rows("step")){
      const text=read(row).step, photo=row.querySelector("[data-step-file]");
      if(!text && check && photo?.files.length) issue(row.querySelector("textarea"),"missing");
      if(!text) continue;
      if(check && /[\r\n]/.test(text)) issue(row.querySelector("textarea"),"single");
      doc.steps.push(text);
      if(photo) photo.dataset.stepFile=doc.steps.length;
    }
    facts.push(...doc.steps);
    const memories=rows("memory").map(read).filter(item=>item.text);
    if(memories.length) doc.memories=memories;
    const highlights=[];
    for(const el of editor.querySelectorAll("input[data-highlight]")){
      if(save && !el.closest("label").querySelector("[data-approve]").checked) continue;
      const value=el.value.trim();
      if(!value) continue;
      if(check && (!facts.includes(value) || highlights.includes(value))) issue(el,"highlight");
      highlights.push(value);
    }
    if(highlights.length) doc.highlights=highlights;
    if(!doc.steps.length) delete doc.steps;
    if(!doc.ingredients.length) delete doc.ingredients;
    if(check && !["title","cook","steps","ingredients","cues","conditions","unknown","memories","story"].some(k=>doc[k]))
      issue(editor.querySelector("[data-doc=title]"),"missing");
    return doc;
  }
  editor.onsubmit=e=>e.preventDefault();
  editor.addEventListener("input",e=>{
    if(!error.hidden){
      error.hidden=true;
      const invalid=editor.querySelector('[aria-describedby="editor-error"]');
      invalid?.removeAttribute("aria-invalid");
      invalid?.removeAttribute("aria-describedby");
    }
    if(e.target.hasAttribute("data-highlight")){
      const approve=e.target.closest("label").querySelector("[data-approve]");
      if(approve) approve.checked=false;
    }
  });
  document.addEventListener("submit",e=>{
    const form=e.target;
    if(form!==save && !form.elements.guest_token) return;
    try{
      if(!editor.reportValidity()) throw error;
      const doc=collect(true);
      form.querySelectorAll("[data-revision-input]").forEach(input=>input.remove());
      function hidden(name,value){
        const input=document.createElement("input");
        input.type="hidden";input.name=name;input.value=value;input.dataset.revisionInput="";
        form.append(input);
      }
      hidden("edited_recipe",JSON.stringify({format:"mama/1",recipe:doc}));
      if(save) (doc.highlights||[]).forEach((_,index)=>hidden("confirmed_highlights",index));
    }catch(problem){
      e.preventDefault();e.stopImmediatePropagation();
      if(problem!==error) throw problem;
    }
  },true);
  const draft=get("draft-text"), download=get("draft-download");
  if(draft){
    function refresh(){
      draft.value=JSON.stringify({format:"mama/1",recipe:collect(false)});
      if(download.href){
        URL.revokeObjectURL(download.href);
        download.href=URL.createObjectURL(new Blob([draft.value],{type:"text/plain;charset=utf-8"}));
      }
    }
    editor.addEventListener("input",refresh);
    editor.addEventListener("change",refresh);
  }
  get("readback").hidden=true;
  editor.hidden=false;
})();
