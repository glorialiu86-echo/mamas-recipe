const byId = id => document.getElementById(id);
const manualLabels = byId("manual-labels")?.dataset;
function pairedText(translated,targetLanguage,raw,sourceLanguage) {
  const pair = document.createElement("span");
  pair.className = "paired";
  for (const [name,text,lang] of [["reading",translated,targetLanguage],["source",raw,sourceLanguage]]) {
    const span = document.createElement("span");
    span.className = name;
    span.lang = lang;
    span.dir = "auto";
    span.textContent = text;
    pair.append(span);
  }
  return pair;
}
// Some browsers expose the API but never resolve the language-pack check.
// Waiting for one pair must not prevent other languages from being tried.
function installed(check) {
  let timer;
  const timeout = new Promise(resolve=>{
    timer = setTimeout(()=>resolve("unavailable"), 3500);
  });
  return Promise.race([check,timeout]).finally(()=>clearTimeout(timer));
}
async function translatePride() {
  const button = byId("shelf-switch");
  if (!button) return;
  const label = button.textContent;
  button.hidden = !document.querySelector(".snapshots .reading");
  button.onclick = () => {
    const original = document.body.classList.toggle("original-only");
    button.textContent = original ? button.dataset.switch : label;
  };
  const targetLanguage = button.dataset.target;
  function badge(card) {
    button.hidden = false;
    if (card.querySelector(".device-label")) return;
    const tag = document.createElement("small");
    tag.className = "device-label";
    tag.textContent = button.dataset.device;
    card.querySelector(".caption>div").append(tag);
  }
  // A single request per visible group. Only the server can derive a prompt.
  const pending = new Map();
  let polling = false;
  async function poll() {
    if (polling) return;
    polling = true;
    let delay = 750;
    let failures = 0;
    while (pending.size) {
      for (const [card,until] of pending) {
        if (!card.isConnected || Date.now() >= until) pending.delete(card);
      }
      if (!pending.size) break;
      const cards = [...pending.keys()];
      try {
        const res = await fetch("/cards/translation/?ids="+cards.map(c=>c.dataset.page).join(",")+
          "&target="+encodeURIComponent(targetLanguage),
          {cache:"no-store",signal:window.AbortSignal?.timeout?.(7000)});
        if (!res.ok) {
          if (res.status >= 500 || res.status === 408) throw Error();
          // Respect rate limits and permanent refusals for this group.
          cards.forEach(card=>pending.delete(card));
          continue;
        }
        const data = await res.json();
        failures = 0;
        for (const card of cards) {
          const family = data["family:"+card.dataset.page];
          if (family) {
            for (const [selector,key] of [[".pride","pride"],[".card-title","title"]]) {
              const node = card.querySelector(selector);
              if (!node || node.querySelector(".reading")?.textContent === family[key]) continue;
              const original = node.querySelector(".source") || node;
              node.replaceChildren(pairedText(family[key],targetLanguage,original.textContent,card.dataset.source));
            }
            button.hidden = false;
            if (!family.role || !card.querySelector(".card-role .reading")) {
              card.querySelector(".device-label")?.remove();
            }
          }
          // A custom relationship can still be waiting after the family has
          // supplied its own caption. Only read that separate key from now on.
          const key = family ? family.role : card.dataset.coverKey;
          const waiting = data[key] === null;
          const answer = waiting ? data["partial:" + key] : data[key];
          if (!waiting || Date.now() >= pending.get(card)) pending.delete(card);
          if (!answer || !Object.keys(answer).length) continue;
          for (const [selector,key] of [[".pride","pride"],[".card-title","title"],[".card-role","relation"]]) {
            const node = card.querySelector(selector);
            if (!answer[key] || !node || node.querySelector(".paired")) continue;
            node.replaceChildren(pairedText(answer[key],targetLanguage,node.textContent,card.dataset.source));
          }
          badge(card);
        }
      } catch {
        // A brief mobile handoff must not leave the shelf stuck in the source
        // language. Retry only the public cache lookup, never the provider.
        if (++failures >= 3) {
          cards.forEach(card=>pending.delete(card));
          failures = 0;
        }
      }
      if (pending.size) await new Promise(done=>setTimeout(done,delay));
      delay = Math.min(4000,delay*1.5);
    }
    polling = false;
  }
  const ask = cards => {
    for (const card of cards) pending.set(card,Date.now()+45000);
    if (cards.length) poll();
  };
  const cards = document.querySelectorAll("[data-cover-key]");
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(events=>{
      const visible = events.filter(e=>e.isIntersecting).map(e=>e.target);
      visible.forEach(card=>observer.unobserve(card));
      ask(visible);
    },{rootMargin:"150px"});
    cards.forEach(card=>observer.observe(card));
  } else ask(cards);

}
const countWords = JSON.parse(document.getElementById("count-words")?.textContent || "{}");
function sameNumbers(before,after) {
  // Match kitchen.translations.numbers, including units attached to fraction glyphs.
  const token = /[+−-]?(?:\p{Nd}+(?:[.,\/:⁄／：．，]\p{Nd}+)*|[¼½¾⅐-⅞])(?:[ \t\u00a0\u202f\u3000]*(?:°[ \t\u00a0\u202f\u3000]*[CF]|℃|℉|%|‰|(?:kg|mg|g|ml|l|tsp|tbsp|oz|lb)(?![a-z])))?/giu;
  const clean=value=>value.replace(/[ \t\u00a0\u202f\u3000]/g,"");
  const left=(before.match(token)||[]).map(clean), right=(after.match(token)||[]).map(clean);
  if(left.length===right.length) return left.every((value,i)=>value===right[i]);
  // Mirror kitchen.translations.same_numbers. Written counts are optional,
  // while explicit numeric tokens and their units always have to match.
  const [text,expected]=left.length<right.length ? [before,right] : [after,left];
  const digits="零一二三四五六七八九〇两兩";
  const pattern=new RegExp("([零〇一二两兩三四五六七八九十百千万萬亿億]+|[a-zÀ-ÖØ-öø-ÿ가-힣]+)|"+token.source,token.flags);
  let index=0;
  for(const [raw,word] of text.matchAll(pattern)){
    if(word){
      const spelled=countWords[word.toLowerCase()];
      if(spelled){
        if(spelled===expected[index]) index++;
        continue;
      }
      const count=word.replace(/[零〇一二两兩三四五六七八九]/g,c=>"0123456789022"[digits.indexOf(c)]);
      const tens=count.match(/^([1-9]?)十([1-9]?)$/);
      const value=tens ? (tens[1]||"1")+(tens[2]||"0") : count;
      if((tens || count.length===1) && value===expected[index]) index++;
    }else if(clean(raw)===expected[index]) index++;
    else return false;
  }
  return index===expected.length;
}
const originRule = "This is the family tradition’s location, not a claim of invention or ownership. Leave geographical fields unchanged. Use it to interpret local dish names, never substitute a similar dish from the target culture. Do not infer a place of invention, ingredients or cooking methods. Preserve humor, intensity and exaggeration. Origin: ";
translatePride();
if (byId("lines")) {
  const source = JSON.parse(byId("lines").textContent);
  const origin = JSON.parse(byId("origin").textContent);
  const notes = byId("notes"), raw = byId("raw");
  const save = raw.form.querySelector("button[type=submit]");
  if (origin) {
    document.addEventListener("DOMContentLoaded", () => {
      const page = document.querySelector(".translation-manager");
      const review = page.querySelector(".translation-review");
      const drafts = new Map();
      const rows = setupTranslationRows(page, {
        onCopy(code,button) {
          return recipeTranslationRequest(code,button.dataset.name,notes.dataset.source,source,origin);
        },
        onReply(code, values) {
          const field=rows.get(code).raw;
          if(values.length!==source.length) return showTranslationError("count",field,source.length,values.length);
          if(values.some((line,i)=>!line.trim() || !sameNumbers(source[i],line))) return showTranslationError("complete",field);
          drafts.set(code,values);
          preview();
          return true;
        }
      });
      function preview() {
        raw.value = drafts.size ? JSON.stringify(Object.fromEntries(drafts)) : "";
        review.hidden = save.disabled = !drafts.size;
        raw.oninput();
        for (const [code,row] of rows) {
          translationAdded(row,drafts.has(code) || row.saved);
          row.remove.hidden = !drafts.has(code);
          row.status.hidden = !drafts.has(code) && !row.saved;
        }
      }
      for (const [code,row] of rows) {
        row.saved = Boolean(page.querySelector('[data-saved-language="'+code+'"]'));
        translationAdded(row,row.saved);
        row.status = document.createElement("small");
        row.status.textContent = "✓ "+raw.dataset.added;
        row.status.hidden = !row.saved;
        row.edit.before(row.status);
        row.remove.onclick = () => {
          drafts.delete(code);
          preview();
          row.raw.focus();
        };
      }
      // Restore this submission after a server-side validation error. Never
      // resubmit unchanged saved languages, which another tab may have edited.
      if (raw.value) {
        try {
          for (const [code,lines] of Object.entries(JSON.parse(raw.value))) {
            if (rows.has(code) && Array.isArray(lines)) drafts.set(code,lines);
          }
        } catch { /* The server already displayed the malformed reply error. */ }
        preview();
      }
      raw.form.onsubmit = event => {
        for (const row of rows.values()) {
          if (row.loading || row.raw.value.trim()) {
            event.preventDefault();
            if(row.loading) showTranslationError("loading",row.raw);
            row.raw.focus();
            break;
          }
        }
      };
    });
  } else {
    const choices = document.querySelector(".target-picker");
    const prompt = () => {
      const targets = [...choices.querySelectorAll("input:checked")].map(el=>el.value);
      byId("copy-prompt").cancelCopy?.();
      notes.value = "Translate the following family memory into "+targets.join(", ")+
        ". Read the original language from the text itself. If already written in a target language, return it unchanged for that language. Preserve the narrator's voice and line breaks. Do not invent memories, people, feelings or events"+
        ". Return only one JSON object keyed by lowercase primary language codes, one array of exactly "+source.length+
        " nonempty translated strings per language in the same order. Preserve the family’s words, affection, uncertainty and actions. Do not add advice or invent facts. Keep all numbers, fractions, units and temperatures verbatim.\n"+JSON.stringify(source);
    };
    choices.onchange = prompt;
    prompt();
    byId("copy-prompt").disabled = false;
    setupStoryUpload(raw,save);
  }
  raw.oninput = function(){
    let bundle;
    try { bundle = JSON.parse(this.value.slice(this.value.indexOf("{"),this.value.lastIndexOf("}")+1)); } catch { bundle = {}; }
    byId("review").querySelectorAll("li").forEach((item,i)=>{
      item.textContent = source[i];
      for (const [language,list] of Object.entries(bundle || {}).slice(0,12)) {
        if (!Array.isArray(list)) continue;
        const translation = document.createElement("small");
        const line = typeof list[i] === "string" ? list[i] : "";
        translation.textContent = language+" · "+(line || "—");
        translation.dir = "auto";
        if (!line.trim() || !sameNumbers(source[i],line)) {
          translation.className="mismatch";
          translation.textContent="⚠ "+translation.textContent;
        }
        item.append(translation);
      }
    });
  };
  raw.oninput();
}

function setupStoryUpload(raw,save) {
  const upload = byId("reply-file");
  const choice = byId("reply-choice"), pick = byId("reply-source");
  const loading = byId("reply-loading"), error = byId("file-error");
  const sizeMessage = error.textContent;
  let revision = 0, replies;
  function lockReview(locked) {
    save.disabled = locked;
  }
  function resetFile() {
    revision++;
    upload.value = "";
    loading.hidden = error.hidden = choice.hidden = true;
    replies = null;
    lockReview(false);
  }
  raw.addEventListener("input", () => {
    if (replies && pick.value) replies[pick.value] = raw.value;
    else resetFile();
  });
  pick.onchange = () => {
    if (!replies || !pick.value) return;
    raw.value = replies[pick.value];
    lockReview(false);
    raw.oninput();
  };
  upload.onchange = async () => {
    const file = upload.files[0];
    if (!file) return;
    resetFile();
    const current = revision;
    lockReview(true);
    loading.hidden = false;
    let timer;
    try {
      if (file.size > 500000) throw Error();
      const bytes = await Promise.race([
        file.arrayBuffer(),
        new Promise((_, reject) => { timer = setTimeout(reject, 10000); })
      ]);
      if (current !== revision) return;
      const reply = new TextDecoder("utf-8", {fatal:true}).decode(bytes);
      if (!reply.trim()) throw Error();
      // Only the visible textarea has a form name. Keep both drafts local
      // until the recorder chooses which translation to review and save.
      if (raw.value.trim() && raw.value !== reply) {
        replies = {text:raw.value, file:reply};
        pick.value = "";
        choice.hidden = false;
      } else {
        raw.value = reply;
        raw.dispatchEvent(new Event("input"));
      }
    } catch {
      if (current === revision) {
        error.textContent = file.size > 500000 ? sizeMessage : error.dataset.retry;
        error.hidden = false;
        lockReview(false);
      }
    } finally {
      clearTimeout(timer);
      if (current === revision) loading.hidden = true;
    }
  };
  byId("reply-picker").hidden = false;
}

// Public letters can be in a different language from the recipe. Never
// infer it from the family, the recipe or the place where they cooked.
async function detectLetter(rows) {
  if (!window.LanguageDetector || rows.join("").trim().length < 12 ||
      await installed(LanguageDetector.availability()) !== "available") return "";
  const detector = await LanguageDetector.create();
  try {
    const [best] = await detector.detect(rows.join("\n"));
    return best?.confidence >= .85 && best.detectedLanguage !== "und" ? best.detectedLanguage : "";
  } finally { detector.destroy(); }
}

function prepareReader(letter=null) {
  const control = name => byId(name + (letter?.dataset.letter || ""));
  const reader = control("reader");
  const info = reader.dataset;
  let sourceLanguage = info.source?.split("-")[0].toLowerCase();
  const targetLanguage = info.target;
  const status = control("translation"), toggle = control("original");
  const label = toggle.textContent;
  const tools = control("reader-tools");
  const scopes = letter ? [letter] : [byId("story"),byId("recipe"),...document.querySelectorAll("[data-family-reading]")];
  let personal = false;
  function activate(message, familyLink=null) {
    status.textContent = message;
    scopes.forEach(el => el.classList.remove("original-only"));
    toggle.hidden = false;
    toggle.textContent = label;
    toggle.onclick = function(){
      const original = !scopes[0].classList.contains("original-only");
      scopes.forEach(el => el.classList.toggle("original-only",original));
      status.textContent = original ? "" : message;
      this.textContent = original ? toggle.dataset.switch + (familyLink ? " · " + familyLink.dataset.language : "") : label;
      if (familyLink) {
        const url = new URL(location.href);
        url.searchParams.set("read", original ? "original" : familyLink.dataset.code);
        history.replaceState(history.state, "", url);
        for(const link of document.querySelectorAll(".family-memories a.entry")){
          const dest=new URL(link.href);
          dest.searchParams.set("read",url.searchParams.get("read"));
          link.href=dest.href;
        }
      }
    };
  }
  if (info.prepared === "yes") {
    const link = control("family-reading-link");
    activate("", link);
    if (info.chosen !== "yes") toggle.click();
    link.hidden = true;
  }
  let context = "";
  if (!letter) {
    const doc = JSON.parse(byId("doc").textContent);
    context = originRule+JSON.stringify({country:doc.country,region:doc.region})+". ";
  }
  if (sourceLanguage === targetLanguage) return;
  // The recipe and each letter have separate, explicit lists of public text.
  // Never use the whole page, surrounding metadata or a family album.
  const nodes = letter ? [...letter.querySelectorAll("[data-letter-line]")] : [
    ...document.querySelectorAll("#story .dish-title"),
    ...document.querySelectorAll("#story .pride,#recipe .ingredient>span,#recipe [data-original],#steps li,#recipe p:not([translate=no])")
  ];
  const rows = nodes.map(el => (el.querySelector(".source") || el).textContent);
  // Original and actual values may be written in different languages. A
  // detector for the author's prose cannot select a model for both.
  const comparison = nodes.map(el => el.dataset.letterLine === "comparison");
  if (comparison.includes(true)) {
    context = "The original and actual amounts may use different languages. Translate each line from its own language. Preserve ingredient identities, household measures and uncertainty. ";
  }
  const ref = Array.from(crypto.getRandomValues(new Uint32Array(2))).join("-");
  const subject = letter ? "public cooking letter" : "public family recipe from "+sourceLanguage;
  control("reader-prompt").value =
    "Translate each line of this "+subject+" to "+targetLanguage+
    ". "+context+"Preserve the family's exact meaning, affectionate tone, uncertainty and order. Never add advice, names, facts, quantities or missing instructions. Do not convert measurements. Keep all numbers, signs, units and temperatures verbatim. Return only one JSON object with the SAME ref and an array named lines of exactly "+rows.length+
    " translated strings, one per original. No other fields.\n"+JSON.stringify({ref,lines:rows});
  tools.hidden = false;
  function render(lines, message) {
    if (!Array.isArray(lines) || lines.length !== rows.length ||
        lines.some((text,i) => typeof text !== "string" || !text.trim() ||
        text.length > 40000 || !sameNumbers(rows[i],text))) throw Error();
    nodes.forEach((el,i) => {
      if (comparison[i] && lines[i] === rows[i]) {
        el.textContent = rows[i];
        return;
      }
      const lang = comparison[i] ? "und" : info.source || sourceLanguage || "und";
      el.replaceChildren(pairedText(lines[i],targetLanguage,rows[i],lang));
    });
    // A personal side-by-side comparison stays in this tab.
    scopes.forEach(el => el.classList.remove("family-reading"));
    activate(message);
  }
  control("reader-apply").onclick = () => {
    const field = control("reader-answer");
    const error = control("reader-error");
    try {
      const text = field.value;
      const result = JSON.parse(text.slice(text.indexOf("{"),text.lastIndexOf("}")+1));
      if (result.ref !== ref) throw Error();
      render(result.lines,info.personal);
      personal = true;
      tools.open = false;
      field.value = "";
      error.textContent = "";
      scopes[0].scrollIntoView();
    } catch { error.textContent = info.error; }
  };
  if (!letter) return;
  return async function onDevice() {
    if (info.prepared === "yes" || !window.Translator) return;
    if (letter) {
      sourceLanguage = await detectLetter(rows.filter((_, i) => !comparison[i]));
      if (!sourceLanguage || sourceLanguage.split("-")[0] === targetLanguage || personal) return;
    }
    const opts = {sourceLanguage,targetLanguage};
    const availability = await installed(Translator.availability(opts));
    if (personal || availability === "unavailable") return;
    async function start() {
      const engine = await Translator.create(opts);
      try {
        const lines = [];
        for (const [i, raw] of rows.entries()) {
          if (personal) return;
          lines.push(comparison[i] ? raw : await engine.translate(raw));
        }
        if (!personal && lines.some((s,i)=>s!==rows[i])) render(lines,info.device);
      } finally { engine.destroy(); }
    }
    if (availability === "available") return start();
    const download = document.createElement("button");
    download.type = "button";
    download.className = "plain";
    download.textContent = info.download;
    download.onclick = () => {
      download.disabled = true;
      start().catch(()=>{}).finally(()=>download.remove());
    };
    status.replaceChildren(download);
  };
}
if (byId("reader")) {
  prepareReader();
}
// Keep long threads light. At most one visible letter loads a model at a time.
const publicLetters = document.querySelectorAll("[data-letter]");
if (publicLetters.length) {
  let queue = Promise.resolve();
  const prepare = letter => {
    const tools = byId("letter-controls").content.firstElementChild.cloneNode(true);
    for (const el of [tools, ...tools.querySelectorAll("[id]")]) el.id += letter.dataset.letter;
    const copy = tools.querySelector("[data-copy-prompt]");
    copy.dataset.copyPrompt += letter.dataset.letter;
    copy.onclick = copyPrompt;
    letter.append(tools);
    // Set up manual translation immediately, even if another model stalls.
    const onDevice = prepareReader(letter);
    queue = queue.then(onDevice).catch(()=>{});
  };
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries=>{
      for (const entry of entries) if (entry.isIntersecting) {
        observer.unobserve(entry.target);
        prepare(entry.target);
      }
    },{rootMargin:"180px"});
    publicLetters.forEach(letter=>observer.observe(letter));
  } else publicLetters.forEach(prepare);
}
// Reloading a POST preview loses its body. Leave edited forms and file
// inputs in the live document, including uploads awaiting confirmation.
const localePicker=document.querySelector(".locale");
if (localePicker) {
  const form=localePicker.form, status=byId("language-status");
  let keepPage=form.hasAttribute("data-preview"), previous=localePicker.value;
  const markEdit=event=>{
    const field=event.target;
    if (field.form!==form && !field.readOnly &&
        (field.form?.method==="post" || field.matches("textarea"))) keepPage=true;
  };
  document.addEventListener("input",markEdit);
  document.addEventListener("change",markEdit);
  // Keep an unsent letter or a personal comparison open when consulting
  // another family version. Original/translation toggling stays in place.
  document.querySelector(".reading-language")?.addEventListener("click", event=>{
    const link=event.target.closest("a");
    if (link && keepPage) {
      link.target="_blank";
      link.rel="noopener";
    }
  });
  localePicker.onchange=()=>form.requestSubmit();
  form.addEventListener("submit",async event=>{
    // Keep the active search, page and section, then resolve the recipe
    // version again for the new language.
    const next=new URL(location.href);
    if (byId("reader") || document.querySelector(".family-memory")) next.searchParams.delete("read");
    form.elements.next.value=next.pathname+next.search+next.hash;
    // A paste or file selection can precede this deferred script.
    const earlyEdit=field=>!field.readOnly &&
      (field.form?.method==="post" || field.matches("textarea")) &&
      (field.type==="file" ? field.files.length : field.value!==field.defaultValue);
    const cooking=document.querySelector("#recipe .ingredient input:checked, #steps.single-step");
    if (!keepPage && !cooking && !Array.from(document.querySelectorAll(
      'textarea,input[type="file"],input[type="text"],input[type="password"],input[type="email"],input:not([type])'
    )).some(earlyEdit)) return;
    event.preventDefault();
    if (localePicker.disabled) return;
    const option=localePicker.selectedOptions[0];
    localePicker.disabled=true;
    let timer;
    try {
      const controller=new AbortController();
      timer=setTimeout(()=>controller.abort(),10000);
      // Omit next and request a 204 from Django's language view.
      const body=new URLSearchParams({
        language:option.value, csrfmiddlewaretoken:form.elements.csrfmiddlewaretoken.value
      });
      const response=await fetch(form.action,{
        method:"POST",body,headers:{Accept:"application/json"},credentials:"same-origin",
        signal:controller.signal,redirect:"error"
      });
      if (response.status!==204) throw Error();
      previous=option.value;
      status.lang=previous;
      status.textContent=option.dataset.next;
    } catch {
      localePicker.value=previous;
      status.lang=document.documentElement.lang;
      status.textContent=form.dataset.failed;
    } finally {
      clearTimeout(timer);
      status.hidden=false;
      localePicker.disabled=false;
    }
  });
}

// The plain text area remains the portable no-script editor.
function ingredientRows(field) {
  const initial = field.value.split(/\r?\n/).filter(s=>s.trim());
  if (initial.some(line=>line.split("|").length>5)) return;
  const box=document.createElement("fieldset");
  box.className="ingredients";
  const heading=document.createElement("legend");
  heading.textContent=manualLabels.heading;
  const rows=document.createElement("div");
  const add=document.createElement("button");
  add.type="button";
  add.className="plain";
  add.textContent=manualLabels.add;
  function sync(){
    const entries=[];
    for (const row of rows.children) {
      const inputs=Array.from(row.querySelectorAll("input,select"));
      const values=inputs.map(input=>input.value.trim());
      inputs[0].required=values.slice(1).some(Boolean);
      if (values.some(Boolean)) entries.push(values.join("|").replace(/\|+$/,""));
    }
    field.value=entries.join("\n");
    add.disabled=rows.children.length>=200;
    rows.firstChild.firstChild.setCustomValidity(field.value.length>5000 ? manualLabels.limit : "");
  }
  function append(line=""){
    const values=line.split("|").map(s=>s.trim());
    const row=document.createElement("div");
    const prompts=[manualLabels.ingredient,manualLabels.amount,manualLabels.unit];
    for (const [i,prompt] of prompts.entries()) {
      const input=document.createElement("input");
      input.setAttribute("aria-label",prompt);
      input.placeholder=prompt;
      input.value=values[i] || "";
      input.maxLength=500;
      input.pattern="[^|]*";
      input.title=manualLabels.invalid;
      input.oninput=sync;
      row.append(input);
    }
    const remove=document.createElement("button");
    remove.type="button";
    remove.className="plain";
    remove.textContent="×";
    remove.setAttribute("aria-label",manualLabels.remove);
    remove.onclick=()=>{
      row.remove();
      if (!rows.children.length) append();
      sync();
    };
    row.append(remove);
    const extra=document.createElement("details");
    const title=document.createElement("summary");
    title.textContent=manualLabels.reference;
    const original=document.createElement("input");
    original.placeholder=manualLabels.original;
    original.setAttribute("aria-label",original.placeholder);
    original.maxLength=500;
    original.pattern="[^|]*";
    original.value=values[3] || "";
    const basis=document.createElement("select");
    basis.setAttribute("aria-label",manualLabels.basis);
    basis.add(new Option(manualLabels.none,""));
    basis.add(new Option(manualLabels.measured,"measured"));
    basis.add(new Option(manualLabels.estimated,"estimated"));
    basis.value=values[4] || "";
    original.oninput=basis.onchange=sync;
    extra.open=Boolean(original.value || basis.value);
    extra.append(title,original,basis);
    row.append(extra);
    rows.append(row);
    return row.firstChild;
  }
  for (const line of initial.length ? initial : [""]) append(line);
  add.onclick=()=>{append().focus();sync();};
  box.append(heading,rows,add);
  const label=field.parentElement.querySelector("label");
  field.hidden=true;
  label.hidden=true;
  field.parentElement.after(box);
  sync();
}
if (byId("id_ingredients")) ingredientRows(byId("id_ingredients"));

function languagePicker(field) {
  if (!Intl.DisplayNames) return;
  const names = new Intl.DisplayNames([document.documentElement.lang],{type:"language"});
  const select=document.createElement("select");
  select.setAttribute("aria-label",manualLabels.language);
  const codes = ["zh","zh-hans","zh-hant","en","es","it","fr","de","pt","ja","ko","ar","hi","ru","vi","th","id","tr","nl","pl","uk"];
  const original=field.value;
  for (const code of codes) select.add(new Option(names.of(code),code));
  select.add(new Option(manualLabels.other,""));
  select.value=codes.includes(original)?original:"";
  const label=field.parentElement.querySelector("label");
  label.textContent=manualLabels.question;
  label.htmlFor=select.id="language-picker";
  field.before(select);
  field.placeholder=manualLabels.code;
  field.hidden=Boolean(select.value);
  select.onchange=()=>{
    field.hidden=Boolean(select.value);
    field.value=select.value;
    if (!select.value) field.focus();
  };
}
if (byId("id_language")) languagePicker(byId("id_language"));
// Keep both inputs on this page until the recorder chooses one. Do not
// persist family material or send the other source as part of the preview.
const intakeForm = byId("import-source")?.form;
if (intakeForm) {
  const raw = intakeForm.elements.raw, upload = intakeForm.elements.document;
  const choice = byId("import-choice"), source = byId("import-source"), note = byId("import-note");
  // A character limit would silently truncate long pastes before we can
  // explain the byte limit. Keep the native cap when scripts are unavailable.
  const maxBytes = raw.maxLength;
  raw.removeAttribute("maxlength");
  const mixed = () => upload.files.length && raw.value.trim().length;
  function resetSource() {
    source.value = "";
    choice.hidden = !mixed();
    note.hidden = true;
  }
  raw.addEventListener("input", resetSource);
  upload.addEventListener("change", resetSource);
  source.addEventListener("change", () => { note.hidden = true; });
  window.addEventListener("pageshow", resetSource);
  resetSource();
  intakeForm.addEventListener("submit", event => {
    const file = upload.files[0], text = raw.value.trim();
    const both = file && text;
    choice.hidden = !both;
    const useFile = both ? source.value === "file" : !!file;
    function stop(reason, field) {
      event.preventDefault();
      note.textContent = note.dataset[reason];
      note.hidden = false;
      field?.focus();
      note.scrollIntoView({block:"nearest"});
    }
    if (both && !source.value) return stop("choice", source);
    if (!file && !text) return stop("choice", raw);
    // Native multipart submission normalizes line endings to CRLF.
    const bytes = useFile ? file.size : new Blob([text.replace(/\n/g,"\r\n")]).size;
    if (bytes > maxBytes) return stop("size", useFile ? upload : raw);
    if (navigator.onLine === false) return stop("offline");
    note.hidden = true;
    const unused = useFile ? raw : upload;
    unused.disabled = true;
    // Restore after native serialization, including cancelled navigations.
    setTimeout(() => { unused.disabled = false; }, 0);
  });
}

// A sign-in in another tab rotates the CSRF cookie. Only a guest's first
// preview is account-neutral. Keep signed saves and edits bound to their owner.
const guestCSRF = () => document.cookie.match(/(?:^|;\s*)csrftoken=([a-zA-Z0-9]{32})(?:;|$)/)?.[1];
const guestImport = document.querySelector('.import-card form[action="/start/"]');
guestImport?.addEventListener("submit", () => {
  if (guestImport.action !== location.origin + "/start/") return;
  const token = guestCSRF();
  if (token) guestImport.elements.csrfmiddlewaretoken.value = token;
});

const draftCopy = byId("device-copy");
if (draftCopy) {
  // This document stays in the current preview until a deliberate copy or download.
  const text = byId("draft-text"), link = byId("draft-download");
  text.hidden = true;
  byId("draft-copy").hidden = false;
  if ("download" in link && window.URL?.createObjectURL && window.Blob) {
    draftCopy.addEventListener("toggle", () => {
      if (draftCopy.open && !link.href) {
        link.href = URL.createObjectURL(new Blob([text.value], {type:"text/plain;charset=utf-8"}));
        link.hidden = false;
      }
    });
  }
}

// A guest already looking at a preview can sign in elsewhere. Never replay
// a password or transfer the document until they choose the named album.
const keepGuest = byId("guest-continue");
if (keepGuest) {
  const access=byId("guest-access"), retry=byId("guest-retry"), expired=byId("guest-expired");
  let seen=guestCSRF(), checking=false;
  async function checkAlbum() {
    const csrf=guestCSRF();
    if (csrf===seen || checking) return;
    checking=true;
    access.hidden=keepGuest.hidden=expired.hidden=true;
    for (const password of access.querySelectorAll('[type=password]')) password.value="";
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),10000);
    try {
      const response=await fetch("/start/keep/",{
        cache:"no-store",redirect:"error",signal:controller.signal
      });
      if (!response.ok) throw Error();
      const info=await response.json();
      if (csrf!==guestCSRF()) throw Error();
      seen=csrf;
      retry.hidden=true;
      if (!csrf || !info.album) {
        expired.hidden=false;
        return;
      }
      keepGuest.querySelector("bdi").textContent=info.name;
      keepGuest.elements.album.value=info.album;
      keepGuest.elements.guest_token.value=access.querySelector("[name=guest_token]").value;
      keepGuest.elements.csrfmiddlewaretoken.value=csrf;
      keepGuest.hidden=false;
    } catch {
      retry.hidden=false;
    } finally {
      clearTimeout(timer);
      checking=false;
    }
  }
  retry.onclick=checkAlbum;
  for (const event of ["focus","pageshow","online","hashchange"]) window.addEventListener(event,checkAlbum);
  document.addEventListener("visibilitychange",()=>{if (!document.hidden) checkAlbum();});
  access.addEventListener("focusin",checkAlbum);
  byId("keep").addEventListener("submit",event=>{
    if (guestCSRF()!==seen) {
      event.preventDefault();
      checkAlbum();
    }
  });
}

for (const button of document.querySelectorAll("[data-copy-prompt]")) button.onclick=copyPrompt;
const manualCopy = byId("manual-copy");
if (manualCopy) {
  byId("coach").hidden = byId("copy-recipe").hidden = false;
  manualCopy.textContent = manualCopy.dataset.ready;
}
const coachReturn = byId("coach-return");
coachReturn?.addEventListener("click", event => {
  const raw = document.querySelector("#write .practice-import textarea[name=raw]:not([hidden])");
  if (!raw || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  // Keep any unsent letter, file selection and translation in this tab.
  for (let el = raw.parentElement; el; el = el.parentElement) {
    if (el.tagName === "DETAILS") el.open = true;
  }
  raw.focus({preventScroll:true});
  raw.scrollIntoView({block:"center"});
});
// Keep only a progress flag in this tab, never the interview or its reply.
const importFile=document.querySelector(".import-file input");
if(importFile){
  const text=importFile.previousElementSibling, original=text.textContent;
  importFile.addEventListener("change",()=>text.textContent=importFile.files[0]?.name || original);
}
const firstPrompt=byId("interview-copy"), secondPrompt=byId("export-copy");
function advanceInterview(id){
  if(!firstPrompt || !["interview-text","follow-text","export-text"].includes(id)) return;
  const done=id==="export-text" || secondPrompt.classList.contains("copied-step");
  if(id!=="export-text") firstPrompt.classList.add("copied-step");
  if(done){
    secondPrompt.classList.add("copied-step");
    const link=byId("bring");
    if(link.dataset.ready) link.textContent=link.dataset.ready+" →";
    link.classList.add("ready");
  }
  try {sessionStorage.setItem("interview:"+location.pathname,done?"2":"1");} catch {}
}
if(firstPrompt){
  for(const id of ["interview-text","follow-text","export-text"]){
    byId(id)?.addEventListener("copy",()=>advanceInterview(id));
  }
  try {
    const progress=sessionStorage.getItem("interview:"+location.pathname);
    if(progress) advanceInterview(progress==="2"?"export-text":"interview-text");
  }catch{}
  if(location.hash==="#raw") location.replace("?import=1#raw");
}

// Some embedded browsers never settle a clipboard request. Fall back to
// manual selection only while the user is still waiting on this action.
async function copyPrompt(){
  const prompt = byId(this.dataset.copyPrompt);
  const original = [...this.childNodes];
  let timer;
  const stopWaiting = () => {
    clearTimeout(timer);
    document.removeEventListener("pointerdown", reset, true);
    document.removeEventListener("focusin", reset, true);
    document.removeEventListener("visibilitychange", reset);
  };
  const reset = () => {
    stopWaiting();
    this.replaceChildren(...original);
    this.disabled = false;
    delete this.cancelCopy;
  };
  this.cancelCopy = reset;
  this.disabled = true;
  document.addEventListener("pointerdown", reset, true);
  document.addEventListener("focusin", reset, true);
  document.addEventListener("visibilitychange", reset);
  let copied = false;
  try {
    await Promise.race([
      navigator.clipboard.writeText(prompt.value),
      new Promise((_, reject) => { timer = setTimeout(reject, 2500); })
    ]);
    copied = true;
  } catch { /* manual selection below */ }
  if(copied) advanceInterview(prompt.id);
  if (this.cancelCopy !== reset) return;
  stopWaiting();
  if (copied) {
    const sameChat = ["export-text","repair-text"].includes(prompt.id);
    this.textContent = this.dataset.success || (sameChat ? document.body.dataset.sameChat :
      document.body.dataset.copied);
  } else {
    const details = prompt.closest("details");
    if (details) details.open = true;
    prompt.hidden = false;
    prompt.focus();
    prompt.select();
    this.textContent = document.body.dataset.selected;
  }
  if (prompt.id === "coach-prompt" && coachReturn) coachReturn.hidden = false;
  timer = setTimeout(reset, 1800);
}

for (const input of document.querySelectorAll('input[type=file][name=image]')) {
  const preview = document.createElement("img");
  const tip = document.createElement("small");
  tip.setAttribute("role","status");
  preview.alt = input.dataset.preview;
  preview.hidden = true;
  preview.className = "upload-preview";
  input.after(tip,preview);
  input.onchange = async () => {
    input.setCustomValidity("");
    if (preview.src) URL.revokeObjectURL(preview.src);
    preview.removeAttribute("src");
    preview.hidden = true;
    tip.textContent = "";
    const file = input.files[0];
    preview.sourceFile = file;
    if (!file) return;
    function reject() {
      // Keep the selection until the recorder replaces or explicitly clears it.
      preview.onerror = null;
      if (preview.src) URL.revokeObjectURL(preview.src);
      preview.removeAttribute("src");
      input.setCustomValidity(input.dataset.invalid);
      tip.textContent = input.dataset.invalid;
    }
    if (file.size > 10000000) return reject();
    if (!window.mamaPhotoSource && !["image/jpeg","image/png","image/webp"].includes(file.type)) return reject();
    preview.onerror = () => { if (input.files.length) reject(); };
    preview.onload = () => {
      if (preview.naturalWidth*preview.naturalHeight>Number(document.body.dataset.photoPixels)) return reject();
      preview.hidden = false;
    };
    try {
      const blob = await (window.mamaPhotoSource?.(file) ?? file);
      if (preview.sourceFile === file) preview.src = URL.createObjectURL(blob);
    } catch {
      if (preview.sourceFile === file) reject();
    }
  };
  input.form.addEventListener("reset",()=>queueMicrotask(()=>input.onchange()));
  // A photo may have been selected while this deferred script was loading.
  if (input.files.length) input.onchange();
}

// Keep common Chinese words together without changing the family's text.
if (typeof Intl.Segmenter === "function") {
  const words = new Intl.Segmenter("zh", {granularity:"word"});
  window.layoutPride = el => {
    const walker = document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      if (!/[\u3400-\u9fff]/.test(node.data) || node.parentElement.matches(":lang(ja),:lang(ko)")) continue;
      const fragment = document.createDocumentFragment();
      // Prefer a break after punctuation. Long clauses still wrap at word boundaries.
      const clauses = node.data.match(/[^，、。！？：；,!?;:]+[，、。！？：；,!?;:]*|[，、。！？：；,!?;:]+/g);
      for (const clause of clauses) {
        if (fragment.hasChildNodes()) fragment.append(document.createElement("wbr"));
        if (clauses.length > 1 && /^[\u3400-\u9fff]{1,10}[，、。！？：；,!?;:]*$/.test(clause)) {
          const phrase = document.createElement("span");
          phrase.style.wordBreak = "keep-all";
          phrase.textContent = clause;
          fragment.append(phrase);
          continue;
        }
        for (const {segment} of words.segment(clause)) {
          if (/^[\u3400-\u9fff]{2,6}$/.test(segment)) {
            const word = document.createElement("span");
            word.style.whiteSpace = "nowrap";
            word.textContent = segment;
            fragment.append(word);
          } else fragment.append(segment);
        }
      }
      node.replaceWith(fragment);
    }
  };
  document.querySelectorAll(".moment .pride,.family-story .pride").forEach(window.layoutPride);
}

// Only this history entry remembers the public version and list positions.
const kitchen = document.querySelector("#recipe[data-kitchen]");
if (kitchen) {
  const version = kitchen.dataset.kitchen;
  const steps = Array.from(kitchen.querySelectorAll("#steps li"));
  const linkedStep = () => steps.findIndex(step=>location.hash==="#"+step.id);
  const checks = [];
  let saved;
  try {
    const previous = history.state?.cooking;
    if (version && previous?.version === version) saved = previous;
  } catch {} // Restricted webviews can still use the live checklist.
  let index = Number.isInteger(saved?.index) && steps[saved.index] ? saved.index : 0;
  let single = steps.length > 1 && saved?.single === true;
  let atStep = saved?.atStep;
  function remember(syncLink=false) {
    const bounds = single && steps[index].getBoundingClientRect();
    atStep = single && bounds.top < innerHeight && bounds.bottom > 0;
    const checked = checks.flatMap((box,i)=>box.checked ? [i] : []);
    try {
      const state = {...history.state, cooking:{version, checked, index, single, atStep}};
      if (syncLink === true && single && linkedStep()>=0) {
        history.replaceState(state, "", "#"+steps[index].id);
      } else history.replaceState(state, "");
    } catch {} // History can be unavailable or rate limited.
  }
  for (const item of kitchen.querySelectorAll(".ingredient")) {
    const checkbox=document.createElement("input");
    checkbox.checked=Array.isArray(saved?.checked) && saved.checked.includes(checks.length);
    checks.push(checkbox);
    checkbox.addEventListener("change",remember);
    checkbox.type="checkbox";
    checkbox.autocomplete="off";
    const name = item.querySelector("span");
    const amount = item.querySelector("strong");
    amount.id = name.id + "-amount";
    checkbox.setAttribute("aria-labelledby",name.id + " " + amount.id);
    item.prepend(checkbox);
    item.addEventListener("click",event=>{
      if (event.target.closest("a")) return;
      if (event.target!==checkbox && !window.getSelection()?.toString()) checkbox.click();
    });
  }
  if (steps.length>1) {
    const toggle=byId("one-step"), next=byId("forward-step"), back=byId("back-step");
    const counter=byId("step-count"), after=byId("after-steps");
    const startLabel=toggle.textContent;
    function draw(active, restore=false) {
      single=active;
      toggle.setAttribute("aria-pressed",String(single));
      toggle.textContent=single ? toggle.dataset.all : startLabel;
      byId("steps").classList.toggle("single-step",single);
      byId("move-step").hidden=counter.hidden=!single;
      steps.forEach((step,i)=>{step.hidden=single && i!==index;});
      counter.textContent=(index+1)+" / "+steps.length;
      back.disabled=index===0;
      next.hidden=index===steps.length-1;
      if (after) after.hidden=!next.hidden;
      if (single) {
        const step=steps[index];
        step.setAttribute("tabindex","-1");
        step.setAttribute("aria-describedby","step-count");
        if (!restore) step.focus({preventScroll:true});
      } else {
        for(const step of steps) step.removeAttribute("aria-describedby");
      }
      if (restore) return; // Leave scroll and focus to the browser.
      byId("directions").scrollIntoView({block:"start"});
      remember(true);
    }
    // The JSON-LD links can target a hidden step in this same tab.
    window.addEventListener("hashchange", ()=>{
      const target=linkedStep();
      if (target<0) return;
      index=target;
      if (single) draw(true);
    });
    toggle.hidden=false;
    if (linkedStep()>=0) index=linkedStep();
    if (single) {
      draw(true,true);
      // WebKit may return to the ingredients anchor instead of the visible step.
      if (saved.atStep) window.addEventListener("pageshow", event=>{
        if (event.persisted || !single) return;
        if (linkedStep()<0 && !["","#recipe","#directions"].includes(location.hash)) return;
        // Let the first paint apply the browser's fragment scroll. Never
        // pull the cook back if they already started interacting.
        const hash=location.hash, inputs=["pointerdown","keydown","wheel","touchstart"];
        let touched=false;
        const cancel=()=>{touched=true;};
        for (const type of inputs) window.addEventListener(type,cancel,{passive:true});
        requestAnimationFrame(()=>requestAnimationFrame(()=>{
          for (const type of inputs) window.removeEventListener(type,cancel);
          if (touched || !single || location.hash!==hash) return;
          const bounds = steps[index].getBoundingClientRect();
          if (bounds.top >= innerHeight || bounds.bottom <= 0) {
            byId("directions").scrollIntoView({block:"start"});
          }
        }));
      },{once:true});
    }
    // Some engines stop accepting history writes before pagehide.
    // Observe only the list boundary, never record individual scroll positions.
    if ("IntersectionObserver" in window) {
      const observer = new IntersectionObserver(([entry])=>{
        if (single && entry.isIntersecting !== atStep) remember();
      });
      observer.observe(byId("steps"));
    }
    toggle.onclick=()=>draw(!single);
    back.onclick=()=>{if(index>0){index--;draw(true);}};
    next.onclick=()=>{if(index<steps.length-1){index++;draw(true);}};
    if (after) after.onclick=()=>{
      const details=document.querySelector("#write>details");
      if (details) details.open=true;
    };
  }
}

for (const field of document.querySelectorAll("input[data-roles]")) {
  const pick = document.createElement("select");
  pick.id = "cook-role";
  const label = field.labels[0];
  if (label) label.htmlFor = pick.id;
  field.setAttribute("aria-label",field.dataset.custom);
  const roles = JSON.parse(field.dataset.roles);
  pick.add(new Option(field.dataset.blank,""));
  for (const role of roles) pick.add(new Option(role,role));
  pick.add(new Option(field.dataset.custom,"custom"));
  field.before(pick);
  let custom = field.value && !roles.includes(field.value) ? field.value : "";
  pick.value = custom ? "custom" : field.value;
  field.hidden = pick.value !== "custom";
  pick.onchange = () => {
    if (!field.hidden) custom = field.value;
    field.hidden = pick.value !== "custom";
    field.value = field.hidden ? pick.value : custom;
    field.dispatchEvent(new Event("input",{bubbles:true}));
    if (!field.hidden) field.focus();
  };
}
const party = document.querySelector(".party");
if (party) {
  window.addEventListener("pageshow",e=>{if(e.persisted) location.replace(party.dataset.back);});
  if (party.animate && matchMedia("(prefers-reduced-motion:no-preference)").matches) {
    const reach = Math.min(innerWidth*.41,355);
    for (let n=0;n<32;n++) {
      const bit = document.createElement("i");
      bit.className="party-flake";
      bit.setAttribute("aria-hidden","true");
      bit.style.background=["#cf4b32","#fa9858","#bc9a77","#41231c"][n%4];
      party.append(bit);
      const x = (n%2?1:-1)*reach*(.4+(n*17%19)/32);
      const y = 55+n*29%117;
      const move = bit.animate([
        {transform:"translate(-50%,0)",opacity:0},
        {transform:`translate(${x*.85}px,-${y}px) rotate(${n*39}deg)`,opacity:1,offset:.3},
        {transform:`translate(${x}px,${130+y}px) rotate(${n*39+340}deg)`,opacity:0}
      ],{duration:1250+n%5*160,delay:n%8*35,easing:"ease-out"});
      move.onfinish=()=>bit.remove();
    }
  }
}

// Keep the server's validated text input as a fallback when scripts or the
// region list are unavailable. Search remains a partial-keyword query.
for(const form of document.querySelectorAll('form')){
  const source=form.elements.namedItem("country"), input=form.elements.namedItem("region");
  if(!source || !input) continue;
  const search=form.id==="explore";
  const list=document.createElement("datalist");
  list.id="regions-"+Array.from(document.forms).indexOf(form);
  form.append(list);
  input.setAttribute("list",list.id);
  let version=0;
  async function load(reset){
    const ticket=++version;
    list.replaceChildren();
    if(reset && !search) input.value="";
    const selected=source.value.trim();
    const code=search ? [...source.list.options].find(o=>o.value===selected)?.dataset.code || selected.toUpperCase() : selected;
    const exception=form.querySelector("[data-no-region]");
    if(exception){
      exception.hidden=!code || code==="CN";
      if(reset) form.elements.no_region.checked=false;
    }
    if(!/^[A-Z]{2}$/.test(code)) return;
    try{
      const res=await fetch("/regions/?country="+code);
      if(!res.ok) return;
      const {items}=await res.json();
      if(ticket!==version) return;
      for(const [id,name] of items){
        const option=document.createElement("option");
        option.value=name;
        list.append(option);
        if(!search && input.value===id) input.value=name;
      }
    }catch{ /* Validation and label aliases also work without suggestions. */ }
  }
  source.addEventListener("change",()=>load(true));
  load(false);
}

// A sparse list: unmentioned rows are unknown.
if (byId("diff-editor")) {
  const count=byId("id_diff-TOTAL_FORMS"), add=byId("diff-add"), rows=byId("diff-rows");
  const setup=row=>{
    const action=row.querySelector('[name$="-action"]');
    const clear=row.querySelector("[data-clear]");
    const editor=row.querySelector("details"), brief=row.querySelector("summary");
    const field=key=>row.querySelector('[name$="-'+key+'"]');
    const describe=()=>{
      const mode=action.value;
      const before=field("ref").selectedOptions[0]?.textContent;
      const after=["name","amount","unit"].map(field).filter(el=>!el.disabled).map(el=>el.value).filter(Boolean).join(" ");
      const icon={swap:"↔",remove:"−",add:"+",amount:"→"}[mode];
      brief.textContent=[mode!=="add" && before,icon,after].filter(Boolean).join(" ")+(field("reason").value?" · "+field("reason").value:"");
      brief.hidden=!mode;
    };
    const update=()=>{
      const mode=action.value;
      for(const [field,show] of Object.entries({
        original:mode && mode!=="add",actual:["swap","add"].includes(mode),
        amount:mode && mode!=="remove",reason:mode
      })){
        const box=row.querySelector("[data-"+field+"]");
        box.hidden=!show;
        for(const input of box.querySelectorAll("input,select,textarea")) input.disabled=!show;
      }
      clear.hidden=!mode;
      describe();
    };
    row.oninput=describe;
    action.onchange=update;
    clear.onclick=()=>{
      for(const el of row.querySelectorAll("input,select,textarea")) {
        if(el.type==="checkbox") el.checked=false; else el.value="";
      }
      update();
      editor.open=true;
      action.focus();
    };
    update();
    if(editor.hasAttribute("data-imported")) editor.open=false;
    editor.ontoggle=()=>{if(!editor.open && brief.hidden) editor.open=true;};
  };
  for(const row of rows.children) setup(row);
  add.hidden=Number(count.value)>=30;
  add.onclick=()=>{
    if(Number(count.value)>=30) return;
    const fragment=byId("diff-template").content.cloneNode(true);
    for(const el of fragment.querySelectorAll("[id],[name]")){
      el.id=el.id.replace("__prefix__",count.value);
      el.name=el.name.replace("__prefix__",count.value);
    }
    rows.append(fragment);
    count.value=String(Number(count.value)+1);
    add.hidden=Number(count.value)>=30;
    setup(rows.lastElementChild);
    rows.lastElementChild.querySelector("select").focus();
  };
}

for(const form of document.forms){
  const choices=form.querySelectorAll("[data-photo-choice]");
  if(!choices.length) continue;
  const input=form.querySelector('input[type=file][name=image], input[type=file][name=photos]');
  if(!input) continue;
  const update=()=>choices.forEach(choice=>{
    choice.hidden=!input.files.length && !choice.querySelector(".errorlist");
  });
  input.addEventListener("change",update);
  update();
}

// A separate, unnamed control keeps the hint out of FormData and cover previews.
if (byId("pride-mark")) {
  const input=byId("id_pride"), mark=byId("pride-mark");
  const lang=document.documentElement.lang.split("-")[0];
  let dismissed=false, composing=false;
  function suffix(){
    const value=input.value;
    if(lang==="fr" && !/\s$/u.test(value)) return "\u202f!";
    return mark.value;
  }
  function update(){
    const words=input.value.trim();
    const paired=lang==="es" && !words.startsWith("¡");
    mark.hidden=dismissed || /[\p{P}‼⁉❗❕]$/u.test(words) ||
      input.value.length+suffix().length+Number(paired)>input.maxLength;
    mark.parentElement.classList.toggle("has-mark",!mark.hidden);
    mark.parentElement.dataset.example=input.value?"":input.placeholder;
    mark.setAttribute("aria-label",words?mark.dataset.add:mark.dataset.hide);
    mark.title=mark.getAttribute("aria-label");
  }
  function dismiss(){
    if(!composing && !input.value) {dismissed=true;update();}
  }
  input.addEventListener("compositionstart",()=>{composing=true;});
  input.addEventListener("compositionend",()=>{composing=false;update();});
  input.addEventListener("input",()=>{if(!composing) update();});
  input.addEventListener("keydown",event=>{
    if(!event.isComposing && ["Backspace","Delete"].includes(event.key)) dismiss();
  });
  input.addEventListener("beforeinput",event=>{
    if(!event.isComposing && event.inputType?.startsWith("delete")){
      if(mark.hidden && input.selectionEnd===input.value.length) dismissed=true;
      dismiss();
    }
  });
  mark.onclick=()=>{
    if(composing || mark.hidden) return;
    input.focus();
    dismissed=true;
    if(input.value.trim()){
      const end=input.value.length;
      input.setRangeText(suffix(),end,end,"end");
      if(lang==="es" && !input.value.trimStart().startsWith("¡")){
        input.setRangeText("¡",0,0,"preserve");
      }
      input.dispatchEvent(new Event("input",{bubbles:true}));
    }
    update();
  };
  update();
}

// Keep the reading position and any unsent letter intact. No animation until
// the server confirms that this tap actually created a like.
if (byId("star-thanks") && window.fetch && window.SubmitEvent && "submitter" in SubmitEvent.prototype) {
  const form=byId("star"), button=form.querySelector("button");
  const toast=byId("star-thanks");
  const status=document.querySelector("#story .share-result");
  let pending=false, timer=0, last=0;
  document.body.append(toast);
  function hide(){
    clearTimeout(timer);
    toast.classList.remove("arrived");
    toast.querySelector("strong").textContent="";

  }
  function cheer(feedback){
    const now=Date.now();
    try { last=Number(sessionStorage.getItem("last-star-cheer")) || last; } catch {}
    if(document.hidden || now-last<15000) return;
    last=now;
    try { sessionStorage.setItem("last-star-cheer",String(now)); } catch {}
    const text=toast.querySelector("strong");
    text.textContent=feedback.title;
    if(feedback.punch && feedback.title.endsWith(feedback.punch)){
      const second=document.createElement("b");
      second.textContent=feedback.punch;
      text.replaceChildren(feedback.title.slice(0,-feedback.punch.length),second);
    }
    if(feedback.number){
      const [lead,tail]=feedback.title.split(feedback.number);
      const amount=document.createElement("b");
      const approx=lead.endsWith("约")?"约":"";
      amount.textContent=approx+feedback.number+tail;
      text.replaceChildren(approx?lead.slice(0,-1):lead,amount);
    }
    toast.classList.add("arrived");
    timer=setTimeout(hide,3200);
  }
  async function react(event){
    if(!event.submitter) return;
    event.preventDefault();
    if(pending) return;
    const target=event.target, body=new FormData(target);
    body.set("action",event.submitter.value);
    pending=true;
    form.setAttribute("aria-busy","true");
    status.textContent="";
    try {
      const result=await fetch(target.getAttribute("action"),{method:"POST",body,redirect:"error",headers:{"X-Album-Reaction":"1"}});
      if(!result.ok) throw Error();
      const data=await result.json();
      button.value=data.liked?"unstar":"star";
      button.setAttribute("aria-pressed",String(data.liked));
      button.setAttribute("aria-label",(data.liked?form.dataset.on:form.dataset.off)+" · "+data.display_stars);
      button.querySelector("span").textContent=data.display_stars;
      button.querySelector("path").setAttribute("fill",data.liked?"var(--caramel)":"none");

      byId("recipe-honors").innerHTML=data.honors;
      const stats=document.querySelector("#actions .card-stats");
      if(stats) stats.textContent=data.star_label;
      if(!data.liked) hide();
      if(data.feedback) cheer(data.feedback);
    } catch {
      status.textContent=form.dataset.failed;
    } finally {
      pending=false;
      form.removeAttribute("aria-busy");
    }
  }
  form.addEventListener("submit",react);

  window.addEventListener("pagehide",hide);
}
