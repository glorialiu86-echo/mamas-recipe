// Each retained photo stays with its original DOM row, even when earlier rows disappear.
(() => {
  const entries = document.getElementById("prior-photos");
  const save = document.getElementById("save");
  if (!entries || !save) return;
  const editor = document.getElementById("recipe-editor");
  const recipe = editor.pages.recipe;
  for (const item of JSON.parse(entries.textContent)) {
    const row = recipe.querySelector('#'+item.slot+'-rows > [data-original-row="'+item.number+'"]');
    const file = row?.querySelector("[data-"+item.slot+"-file]");
    if (!file) continue;
    const picker = file.closest(".step-picker");
    const image = picker.querySelector("img");
    const clear = picker.querySelector("[data-unpick]");
    const cancel = clear.textContent;
    const choice = document.createElement("label");
    choice.className = "photo-check";
    const share = document.createElement("input");
    share.type = "checkbox";
    share.dataset.priorShare = "";
    share.autocomplete = "off";
    const [id, state] = (row.dataset.priorState || "").split(":");
    const restored = id === String(item.id) ? state : "";
    share.checked = restored === "public" || (!restored && item.public);
    choice.append(share, " "+item.label);
    picker.after(choice);

    let retained = restored !== "removed";
    function remember() {
      // A replacement File cannot survive reload. Never silently put the old
      // picture back in its place. Cancelling a selection restores it live.
      if (!retained || file.files.length) row.dataset.priorState = item.id+":removed";
      else if (share.checked !== item.public) row.dataset.priorState = item.id+(share.checked ? ":public" : ":private");
      else delete row.dataset.priorState;
      editor.dispatchEvent(new Event("input", {bubbles:true}));
    }
    function refresh() {
      const show = retained && !file.files.length;
      choice.hidden = !show || !save.querySelector("[name=publish_recipe][value=on]");
      clear.textContent = show ? item.remove : cancel;
      if (show) {
        image.src = item.src;
        image.hidden = clear.hidden = false;
        picker.querySelector("[data-add-photo]").hidden = true;
        picker.querySelector("[data-replace-photo]").hidden = false;
      }
    }
    refresh();
    clear.addEventListener("click", () => {
      if (!file.files.length) retained = false;
    }, true);
    share.addEventListener("change", remember);
    file.addEventListener("change", () => {
      refresh();
      remember();
    });
    save.addEventListener("formdata", event => {
      if (!retained || !recipe.contains(row) || file.files.length) return;
      if (!row.querySelector(item.slot === "step" ? "[data-key=step]" : "[data-key=name]").value.trim()) return;
      const number = file.dataset[item.slot+"File"];
      event.formData.append("prior_photo", [item.id, number, Number(share.checked), item.token].join(":"));
    });
  }
})();
