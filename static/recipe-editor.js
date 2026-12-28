(() => {
  const pages=Object.fromEntries([...document.querySelectorAll("#edit-page > form")].map(page=>[page.dataset.page,page]));
  const all=selector=>Object.values(pages).flatMap(page=>[...page.querySelectorAll(selector)]);
  const get=id=>document.getElementById(id) || all("#"+id)[0];
  const editor=get("recipe-editor"), save=get("save"), error=get("editor-error");
  try {sessionStorage.removeItem("interview:"+location.pathname);} catch {}
  const initial=JSON.parse(get("initial-recipe").textContent);
  editor.pages=pages;
  const links=[...editor.querySelectorAll(".edit-pages a")];
  const positions=new Map(), outlet=get("edit-page");
  const sharingPage=get("translation-page"), fields=get("recipe-fields");
  let current;
  let checkpoint=()=>{};
  if(sharingPage) get("translation-back").onclick=()=>show("notes",true);
  const previous=get("previous-page"), next=get("next-page");
  const order=links.map(link=>link.hash.slice(1));
  previous.onclick=()=>show(order[order.indexOf(current)-1],true);
  next.onclick=()=>show(order[order.indexOf(current)+1],true);
  const picture=get("id_image"), pride=get("id_pride");
  const keepCover=()=>!!picture?.files.length || (!!get("id_remove") && !get("id_remove").checked);
  const requirements={
    family:()=>[...pages.family.querySelectorAll("[data-doc]")].find(el=>!["city","region"].includes(el.dataset.doc) && !el.value.trim()),
    memories:()=>pride && !pride.value.trim() ? pride : null,
    recipe:()=>{
      if(!get("id_missing_title").value.trim()) return get("id_missing_title");
      if(picture && !keepCover()) return picture;
      for(const kind of ["ingredient","step"]){
        const fields=rows(kind).map(row=>row.querySelector("[data-key]"));
        if(!fields.some(el=>el.value.trim())) return fields[0] || get("new-"+kind);
      }
    }
  };
  function mark(){
    for(const link of links){
      const name=link.hash.slice(1);
      link.toggleAttribute("data-missing",!!requirements[name]?.());
      if(name===current) link.setAttribute("aria-current","page");
      else link.removeAttribute("aria-current");
    }
  }
  function show(name,push=false){
    const sharing=sharingPage && name==="translate";
    if(!sharing && !Object.hasOwn(pages,name)) name="family";
    if(current!==name){
      if(current) positions.set(current,scrollY);
      if(push) history.pushState(history.state,"","#"+name);
      current=name;
      checkpoint();
      if(sharingPage){
        fields.hidden=!!sharing;
        sharingPage.hidden=!sharing;
        for(const extra of document.querySelectorAll(".author-review > .credit,.author-review > .revision-diff")) extra.hidden=!!sharing;
        if(sharing){
          translations.refresh();
          save.hidden=false;
          get("share-world").focus({preventScroll:true});
          window.scrollTo(0,0);
          return;
        }
      }
      outlet.replaceChildren(pages[name]);
      previous.hidden=name===order[0];
      next.hidden=name===order.at(-1);
      if(save) save.hidden=!next.hidden;
      mark();
      window.scrollTo(0,positions.get(name)||0);
    }
  }
  function reveal(field){
    if(!sharingPage?.contains(field)) show(field.closest("[data-page]").dataset.page,true);
    for(let node=field.parentElement;node;node=node.parentElement) if(node.tagName==="DETAILS") node.open=true;
    field.focus({preventScroll:true});
    (field.closest("#cover-field") || field).scrollIntoView({block:"center"});
  }
  picture?.addEventListener("change",mark);
  function firstMissing(){
    for(const name of order){
      const field=requirements[name]?.();
      if(field){reveal(field);return true;}
    }
    return false;
  }
  for(const link of links) link.onclick=e=>{
    e.preventDefault();
    const name=link.hash.slice(1);
    show(name,true);
    const missing=requirements[name]?.();
    if(missing && e.target.closest(".jump-required")) reveal(missing);
  };
  for(const link of links) {
    const star=document.createElement("span");
    star.className="jump-required";
    star.textContent="*";
    link.append(star);
  }
  addEventListener("popstate",()=>show(location.hash.slice(1)));
  editor.addEventListener("input",mark);
  editor.addEventListener("change",mark);
  const rows=kind=>[...get(kind+"-rows").children];
  const numbering=()=>rows("step").forEach((row,i)=>row.querySelector(".step-number").textContent=i+1);
  const signal=()=>editor.dispatchEvent(new Event("input",{bubbles:true}));
  // Keep the single-line data format while allowing long family wording to wrap.
  const ingredients=get("ingredient-rows");
  ingredients.addEventListener("beforeinput",event=>{
    if(event.target.matches("textarea") && event.inputType==="insertLineBreak") event.preventDefault();
  });
  ingredients.addEventListener("input",({target})=>{
    if(target.matches("textarea") && target.value.includes("\n")){
      const cursor=target.selectionStart;
      target.value=target.value.replaceAll("\n"," ");
      target.setSelectionRange(cursor,cursor);
    }
  });
  // Older mobile WebKit lacks field-sizing:content.
  function fit(field){
    field.style.height="auto";
    field.style.height=field.scrollHeight+"px";
  }
  const wrapping=CSS.supports("field-sizing","content") ? null : new ResizeObserver(entries=>{
    for(const {target} of entries) fit(target);
  });
  function append(kind,values={},focus=false){
    const group=get(kind+"-rows"), row=get(kind+"-row").content.firstElementChild.cloneNode(true);
    for(const field of row.querySelectorAll("[data-key]")) field.value=values[field.dataset.key] || "";
    if(kind==="step" && values.step) row.querySelector("textarea").rows=Math.min(7,Math.max(2,Math.ceil(values.step.length/18)));
    const file=row.querySelector("input[type=file]");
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
        row.querySelector("[data-add-photo]").hidden=!!selected;
        row.querySelector("[data-replace-photo]").hidden=!selected;
        if(!selected) return;
        try{
          const blob=await window.mamaPhotoSource(selected);
          if(file.files[0]===selected){
            image.src=URL.createObjectURL(blob);
            image.hidden=false;
          }
        } catch { /* The selected file can still be cleared or replaced. */ }
      };
    }
    const add=get("new-"+kind);
    row.querySelector(".erase").onclick=()=>{
      if(file?.files.length) row.querySelector("[data-unpick]").click();
      if(wrapping) row.querySelectorAll("textarea").forEach(field=>wrapping.unobserve(field));
      row.remove();
      add.hidden=false;
      numbering();
      signal();
    };
    if(values.originalRow) row.dataset.originalRow=values.originalRow;
    if(values.priorState) row.dataset.priorState=values.priorState;
    group.append(row);
    if(wrapping) row.querySelectorAll("textarea").forEach(field=>{
      wrapping.observe(field);
      field.addEventListener("input",()=>fit(field));
    });
    add.hidden=group.children.length>=200;
    if(focus){
      numbering();
      row.querySelector("[data-key]").focus();
      signal();
    }
  }
  initial.ingredients.forEach((item,i)=>append("ingredient",{...item,originalRow:i+1}));
  initial.steps.forEach((step,i)=>append("step",{step,originalRow:i+1}));
  const familyPhotos=pages.memories.querySelector("[name=photos]");
  const stored=all("[data-memory]");
  for(const item of stored){
    const remove=item.querySelector("[data-remove-photo]");
    if(!remove) continue;
    const restore=item.querySelector("[data-restore-photo]");
    function togglePhoto(removed){
      item.toggleAttribute("data-removed",removed);
      remove.hidden=removed;
      restore.hidden=!removed;
      (removed ? restore : remove).focus({preventScroll:true});
      signal();
    }
    remove.onclick=()=>togglePhoto(true);
    restore.onclick=()=>togglePhoto(false);
  }
  const story=pages.memories.querySelector("[data-key=text]");
  const originals=[...(initial.memories||[])];
  if(initial.story) originals.unshift({kind:"story",text:initial.story});
  const existingStory=pages.memories.querySelector("[data-story]");
  if(existingStory && originals.length){
    const incoming=originals.map(item=>item.text).join("\n\n");
    if(incoming && existingStory.value!==incoming && !existingStory.value.endsWith("\n\n"+incoming))
      existingStory.value+="\n\n"+incoming;
  }
  if(story){
    story.defaultValue=originals.map(item=>item.text).join("\n\n");
    story.maxLength=Math.max(80000,story.defaultValue.length);
  }
  if(wrapping) pages.memories.querySelectorAll("#edit-memories textarea").forEach(field=>{
    wrapping.observe(field);
    field.addEventListener("input",()=>fit(field));
  });
  if(!rows("ingredient").length) append("ingredient");
  if(!rows("step").length) append("step");
  numbering();
  for(const kind of ["ingredient","step"]) get("new-"+kind).onclick=()=>append(kind,{},true);
  const read=row=>Object.fromEntries([...row.querySelectorAll("[data-key]")].map(el=>[el.dataset.key,el.value.trim()]));
  function issue(field,why){
    reveal(field);
    error.textContent=error.dataset[why];
    error.hidden=false;
    for(let node=field.parentElement;node;node=node.parentElement) if(node.tagName==="DETAILS") node.open=true;
    const group=field.closest(".edit-row") || field.closest("label") || field.parentElement;
    group.prepend(error);
    field.setAttribute("aria-invalid","true");
    field.setAttribute("aria-describedby",error.id);
    field.focus();
    error.scrollIntoView({block:"center"});
    throw error;
  }
  function collect(check){
    const doc={};
    for(const el of all("[data-doc]")){
      const value=el.type==="checkbox"?el.checked:el.value.trim();
      if(value) doc[el.dataset.doc]=value;
    }
    if(initial.no_region && !doc.region && doc.country===initial.country) doc.no_region=true;
    if(get("edit-tags")){
      const tags=get("edit-tags").value.split(/[,，;；、]/).map(s=>s.trim()).filter(Boolean);
      if(tags.length) doc.festivals=tags;
    }
    const facts=[doc.conditions,doc.cues,doc.yield_text].filter(Boolean).flatMap(v=>v.split(/\r?\n/).map(s=>s.trim()));
    doc.ingredients=[];
    for(const row of rows("ingredient")){
      const item=read(row), photo=row.querySelector("[data-ingredient-file]");
      if(!Object.values(item).some(Boolean) && !photo?.files.length) continue;
      if(check && !item.name) issue(row.querySelector("[data-key=name]"),"missing");
      if(check && (item.basis && (!item.amount || !item.unit) ||
        item.original && (item.amount || item.unit) && !item.basis)) issue(row.querySelector("select"),"amount");
      if(!item.original) delete item.original;
      if(!item.basis) delete item.basis;
      if(!item.original && item.basis!=="estimated") facts.push([item.name,item.amount,item.unit].filter(Boolean).join(" "));
      doc.ingredients.push(item);
      if(photo) photo.dataset.ingredientFile=doc.ingredients.length;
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
    if(story?.value.trim()){
      if(story.value===story.defaultValue){
        if(initial.story) doc.story=initial.story;
        if(initial.memories?.length) doc.memories=initial.memories;
      }else{
        const kind=originals.length===1 ? originals[0].kind : "story";
        doc.memories=[{kind,text:story.value.trim()}];
      }
    }
    const highlights=[];
    for(const el of all("input[data-highlight]")){
      const value=el.value.trim();
      if(!value || (value===el.defaultValue && !facts.includes(value))) continue;
      if(check && (!facts.includes(value) || highlights.includes(value))) issue(el,"highlight");
      highlights.push(value);
    }
    if(highlights.length) doc.highlights=highlights;
    if(!doc.steps.length) delete doc.steps;
    if(!doc.ingredients.length) delete doc.ingredients;
    if(check && !stored.length && !familyPhotos?.files.length && !Object.keys(doc).some(k=>!["language","no_region"].includes(k)) && !keepCover() && !pride?.value.trim() && !get("id_festivals")?.value.trim())
      issue(get("id_missing_cook"),"empty");
    return doc;
  }
  const sharing = save?.querySelector(".memory-sharing");
  if (sharing) {
    const label = sharing.querySelector("label");
    const target=get("edit-memories").querySelector(".memory-sharing");
    target.append(label);
    sharing.remove();
  }
  const share=get("edit-memories").querySelector("[name=publish_memories]");
  const translations=save && setupEditorTranslations(sharingPage,()=>({
    ...collect(false),pride:pride.value.trim(),
    festivals:[...new Set((get("id_festivals")?.value || "").split(/[,，;；、\n]/).map(s=>s.trim()).filter(Boolean))],
    storyIdentity:get("memory-rows").dataset.memory,
    sharedStory:share?.checked && (!existingStory || get("memory-rows").hasAttribute("data-public"))
      ? (existingStory || story)?.value.trim() : ""
  }),reveal,error);
  editor.onsubmit=e=>e.preventDefault();
  document.addEventListener("invalid",({target})=>{
    if(target.form!==editor && target.form!==save) return;
    for(let node=target.parentElement;node;node=node.parentElement) if(node.tagName==="DETAILS") node.open=true;
  },true);
  const status=save?.querySelector(":scope > [role=status]");
  if(status) new MutationObserver(()=>{
    if(status.textContent && status.dataset.photo && !document.querySelector("#resume-login:not([hidden])")) status.scrollIntoView({block:"nearest"});
  }).observe(status,{childList:true});
  editor.addEventListener("input",e=>{
    if(!error.hidden){
      error.hidden=true;
      const invalid=editor.querySelector('[aria-describedby="editor-error"]');
      invalid?.removeAttribute("aria-invalid");
      invalid?.removeAttribute("aria-describedby");
    }
  });
  document.addEventListener("submit",e=>{
    const form=e.target;
    if(form!==save && !form.elements.guest_token) return;
    try{
      if(e.submitter?.value==="on" && firstMissing()) throw error;
      for(const field of all("input,select,textarea")){
        if(!field.validity.valid){reveal(field);field.reportValidity();throw error;}
      }
      const doc=collect(true);
      if(form===save && e.submitter?.value==="on" && current!=="translate"){
        // Keep all files and edits in this tab. Only the final submit can upload or publish.
        e.preventDefault();
        e.stopImmediatePropagation();
        show("translate",true);
        return;
      }
      form.querySelectorAll("[data-revision-input]").forEach(input=>input.remove());
      function hidden(name,value){
        const input=document.createElement("input");
        input.type="hidden";input.name=name;input.value=value;input.dataset.revisionInput="";
        form.append(input);
      }
      if(form===save){
        const translation=translations.serialize(e.submitter?.value==="on");
        if(translation) hidden("editor_translations",JSON.stringify(translation));
        for(const item of stored){
          const text=item.querySelector("textarea");
          const photoRemoved=item.hasAttribute("data-removed");
          // The default share choice applies to new memories. Existing private
          // items keep their own visibility, including after a withdrawal.
          const wasPublic=item.hasAttribute("data-public");
          const selected=wasPublic && (!share || share.checked);
          if(!photoRemoved && text?.value===text?.defaultValue && selected===wasPublic) continue;
          const remove=photoRemoved || (text && !text.value.trim());
          const action=remove ? "delete" : selected ? "public" : "private";
          hidden("memory_change",item.dataset.memory+":"+action+":"+(remove ? "" : text?.value || ""));
        }
        for(const el of all("[name]")){
          if(!["pride","festivals","warm","remove","publish_memories"].includes(el.name) || el.disabled || el.form===save) continue;
          if(el.type!=="checkbox" || el.checked) hidden(el.name,el.value);
        }
      }
      hidden("edited_recipe",JSON.stringify({format:"mama/1",recipe:doc}));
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
  let restored=false;
  const scope=document.body.dataset.editorScope;
  if(save && scope && editor.dataset.draft && window.editorDrafts){
    const id=editor.dataset.draft, cache=window.editorDrafts;
    const key="mama-editor:"+scope+":"+id;
    const path=new URL(save.action).pathname;
    if(document.querySelector("form[data-preview]")) cache.remove(cache.inputId);
    const textFields=()=>all("[data-doc], [data-highlight], #id_pride, #id_festivals, #memory-rows textarea");
    const memoryIds=stored.map(item=>item.dataset.memory).join(",");
    const preview=document.querySelector("form[data-preview]") ?
      JSON.stringify({format:"mama/1",recipe:initial}) : null;
    const rawRows=kind=>rows(kind).map(row=>({
      ...Object.fromEntries([...row.querySelectorAll("[data-key]")].map(el=>[el.dataset.key,el.value])),
      originalRow:row.dataset.originalRow,priorState:row.dataset.priorState
    }));
    let dirty=false,done=false;
    const notice=get("draft-status");
    function report(state){
      notice.textContent=notice.dataset[state];
      notice.hidden=false;
    }
    try {
      const data=cache.read(id);
      const fields=textFields();
      if(data && data.memoryIds===memoryIds && data.fields.length===fields.length){
        fields.forEach((field,i)=>field.value=data.fields[i]);
        if(share && typeof data.share==="boolean") share.checked=data.share;
        for(const kind of ["ingredient","step"]){
          get(kind+"-rows").replaceChildren();
          for(const item of data[kind]) append(kind,item);
          get("new-"+kind).hidden=data[kind].length>=200;
        }
        numbering();
        for(const item of stored){
          if(!data.removed?.includes(item.dataset.memory)) continue;
          item.toggleAttribute("data-removed",true);
          item.querySelector("[data-remove-photo]").hidden=true;
          item.querySelector("[data-restore-photo]").hidden=false;
        }
        if(data.removeCover && get("id_remove")){
          get("id_remove").checked=true;
          picture.dispatchEvent(new Event("change"));
        }
        for(const el of all("[name=alignment]")) el.checked=el.value===data.alignment;
        translations.restore(data.translations);
        restored=dirty=true;
        report(data.photos ? "photos" : "local");
      }
    } catch { /* No readable draft. Leave the server preview available. */ }
    checkpoint=()=>{
      if(done || !dirty) return;
      try {
        const data={
          path,preview,memoryIds,page:current,search:location.search,
          title:get("id_missing_title").value,
          fields:textFields().map(el=>el.value),
          removed:stored.filter(item=>item.hasAttribute("data-removed")).map(item=>item.dataset.memory),
          removeCover:get("id_remove")?.checked,
          ingredient:rawRows("ingredient"),step:rawRows("step"),
          share:share?.checked,alignment:all("[name=alignment]:checked")[0]?.value,
          photos:all('input[type="file"]').some(input=>input.files.length>0),
          translations:translations.capture()
        };
        cache.write(id,data,()=>report("unavailable"));
        if(history.state?.recipeDraft!==key) history.replaceState({...history.state,recipeDraft:key},"");
      } catch { report("unavailable"); }
    };
    for(const type of ["input","change","draft-change"]){
      editor.addEventListener(type,()=>{dirty=true;checkpoint();});
    }
    // Snapshot before upload, independently of validation and network success.
    save.addEventListener("submit",checkpoint,true);
    save.addEventListener("recipe-saved",()=>{
      done=true;
      cache.remove(id);
    });
  }
  get("readback").hidden=true;
  editor.hidden=false;
  const publish=location.hash==="#publish";
  show(location.hash==="#translate" && !restored ? "notes" : location.hash.slice(1));
  if(publish && !firstMissing()) show("notes",true);
})();
