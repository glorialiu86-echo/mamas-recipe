const byId = id => document.getElementById(id);
const local = (zh,en) => document.documentElement.lang.startsWith("zh") ? zh : en;
document.querySelectorAll(".share").forEach(button => button.onclick = async () => {
  const text = document.querySelector(".honor p")?.innerText || document.title;
  try {
    if (navigator.share) await navigator.share({text,url:location.href});
    else {
      await navigator.clipboard.writeText(text+" "+location.href);
      button.textContent = local("链接已复制","Link copied");
    }
  } catch { button.textContent = local("可复制地址栏链接","Copy the address bar link"); }
});
if (byId("organize")) byId("organize").onclick = async function() {
  const status = byId("status");
  const key = byId("key").value.trim();
  const notes = byId("notes").value.trim(), model = byId("model").value.trim();
  this.disabled = true;
  try {
    const url = new URL(byId("endpoint").value);
    if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash ||
        url.origin === location.origin || !key || !notes || !model) throw Error();
    if (!confirm(local("将密钥和笔记直接发给以下地址，可能收费。继续？","Send key and notes directly here? Charges may apply.")+"\n"+url.href)) return;
    byId("key").value = "";
    status.textContent = local("整理中…","Organizing…");
    const prompt = await (await fetch("/static/SKILL.md")).text();
    const response = await fetch(url,{method:"POST",credentials:"omit",redirect:"error",referrerPolicy:"no-referrer",
      signal:AbortSignal.timeout(90000),headers:{"Content-Type":"application/json",Authorization:"Bearer "+key},
      body:JSON.stringify({model,messages:[{role:"system",content:prompt+"\nReturn the document now, with follow-up questions in unknown."},{role:"user",content:notes}]})});
    if (!response.ok) throw Error();
    const doc = JSON.parse((await response.json()).choices[0].message.content);
    byId("raw").value = JSON.stringify(doc,null,2);
    status.textContent = local("逐行比对原话，尤其是数字、单位和遗漏。","Check against the interview, especially quantities, units and omissions.");
  } catch { status.textContent = local("请核对 HTTPS 地址、跨域支持、密钥及 JSON 输出，也可用外部 Skill。","Check HTTPS endpoint, CORS, credentials and JSON output, or use the external skill."); }
  finally { this.disabled = false; }
};
async function translateRecipe() {
  const status = byId("translation");
  if (!status) return;
  const sourceLanguage = status.dataset.source.split("-")[0].toLowerCase();
  const targetLanguage = document.documentElement.lang.split("-")[0];
  const original = byId("recipe");
  const translated = original.cloneNode(true);
  translated.id = "translated";
  byId("copy").onclick = async function(){
    await navigator.clipboard.writeText(JSON.stringify(JSON.parse(byId("doc").textContent),null,2));
    this.textContent = local("已复制","Copied");
  };
  if (sourceLanguage === targetLanguage || !window.Translator || status.dataset.public !== "yes") return;
  const opts = {sourceLanguage,targetLanguage};
  if (await Translator.availability(opts) !== "available") return;
  const engine = await Translator.create(opts);
  try {
    for (const el of translated.querySelectorAll("li,span,p:not([translate=no])")) {
      const raw = el.innerText;
      const result = await engine.translate(raw);
      const numbers = s => JSON.stringify(s.match(/\d+(?:[.,]\d+)?/g));
      if (numbers(raw) !== numbers(result)) continue;
      el.textContent = result;
      if (raw !== result) {
        const gloss = document.createElement("small");
        gloss.textContent = raw;
        el.append(gloss);
      }
    }
    original.after(translated);
    original.hidden = true;
    status.textContent = local("设备机翻，原话附在下方。用量以原文为准。","On-device translation with original lines. Check the source.");
    byId("original").onclick = function(){
      original.hidden = !original.hidden;
      translated.hidden = !original.hidden;
      this.textContent = original.hidden ? local("原文","Original") : local("机翻","Translation");
    };
  } finally { engine.destroy(); }
}
translateRecipe().catch(()=>{});
