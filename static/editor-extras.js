(() => {
  const cover=document.getElementById("cover-field");
  if (!cover) return;
  const file=cover.querySelector("[name=image]");
  const old=cover.querySelector(".previous-cover");
  const remove=cover.querySelector("[name=remove]");
  const undo=cover.querySelector("[data-undo]");
  const trash=cover.querySelector("[data-trash]");
  const clear=cover.querySelector(".clear-selection") || document.createElement("button");
  clear.type="button";
  clear.dataset.remove="";
  clear.title=trash.dataset.label;
  clear.setAttribute("aria-label",clear.title);
  clear.replaceChildren(trash.content);
  undo.before(clear);
  let removed=null;
  function update() {
    const selected=!!file.files.length;
    if(selected && remove) remove.checked=false;
    const keeping=old && !selected && !remove.checked;
    const filled=!!(selected || keeping);
    if(old) old.hidden=!keeping;
    if(filled) removed=null;
    cover.toggleAttribute("data-filled",filled);
    cover.querySelector("[data-pick]").hidden=filled;
    cover.querySelector("[data-replace]").hidden=!filled;
    clear.hidden=!filled;
    undo.hidden=!removed;
  }
  file.addEventListener("change",update);
  clear.onclick=()=>{
    if(file.disabled) return;
    removed={file:file.files[0],style:cover.querySelector("[name=cover]:checked")?.value};
    if(remove) remove.checked=true;
    file.value="";
    file.dispatchEvent(new Event("change",{bubbles:true}));
    undo.focus({preventScroll:true});
  };
  undo.onclick=()=>{
    const last=removed;
    if(!last || file.disabled) return;
    if(last.file){
      const transfer=new DataTransfer();
      transfer.items.add(last.file);
      file.files=transfer.files;
    }
    if(remove) remove.checked=false;
    file.dispatchEvent(new Event("change",{bubbles:true}));
    if(last.style==="plain") cover.querySelector("[value=plain]").checked=true;
    file.focus({preventScroll:true});
  };
  update();
})();
