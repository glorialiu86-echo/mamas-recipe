(() => {
  const labels = document.currentScript.dataset;
  for (const box of document.querySelectorAll(".question")) {
    const lines = box.querySelectorAll("blockquote");
    const intro = document.querySelector(".interview-intro p");
    const prompt = document.getElementById("interview-text");
    const original = prompt?.defaultValue;
    const picked = /^#question-([1-9])$/.exec(location.hash);
    const links = document.querySelectorAll(".welcome .btn, .holiday .btn, .holiday + .narrow > .btn");
    let current = 0;
    function show(index) {
      lines[current].hidden = true;
      current = index;
      lines[current].hidden = false;
      const question = lines[current].textContent;
      if (intro && original) {
        intro.textContent = question;
        const instruction = document.documentElement.lang.startsWith("zh")
          ? "征得同意后，用我选的这句开场，替代示例问题。按实际称呼调整，不当作事实。"
          : "After consent, use this opener instead of the example. Adapt the relationship and never treat it as fact.";
        prompt.value = original.replace("\n\n", () => "\n\n" + instruction + " " + question + "\n\n");
      }
      for (const link of links) link.hash = "question-" + (current + 1);
    }
    if (box.closest(".welcome")) show(0);
    if (intro && picked && lines[picked[1] - 1]) show(picked[1] - 1);
    box.querySelector(".draw").hidden = false;
    box.querySelector(".draw").onclick = () => {
      show((current + 1) % lines.length);
    };
  }

  async function picture(src) {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.src = src;
    await img.decode();
    return img;
  }

  async function render(root) {
    const {image, photo, qr, kind} = root.dataset;
    const [scene, code] = await Promise.all([picture(image), qr && picture(qr)]);
    const canvas = document.createElement("canvas");
    const c = canvas.getContext("2d");
    const theme = getComputedStyle(document.documentElement);
    const token = key => theme.getPropertyValue("--" + key).trim();
    const rust = token("rust"), brown = token("ink");
    const lines = [];
    const cover = photo === "yes";
    const scale = Math.min(930 / scene.width, 1030 / scene.height);
    const height = cover ? scene.height * scale : 384;
    let y = height + 200;
    // Measure before sizing so even a long handwritten dedication stays intact.
    function paragraph(text, size, color, style = "") {
      if (!text) return;
      const font = style + " " + size + "px " + token("display");
      c.font = font;
      let line = "";
      function push() {
        y += size * 1.4;
        lines.push({line:line.trim(), y, font, color});
        line = "";
      }
      for (const word of text.match(/[\p{Script=Latin}\d’'-]+|./gu) || []) {
        for (const unit of c.measureText(word).width > 890 ? [...word] : [word]) {
          if (line && c.measureText(line + unit).width > 890 && !/^[。！？、，：；.?!]$/u.test(unit)) push();
          line += unit;
        }
      }
      if (line.trim()) push();
      y += 22;
    }
    const value = name => root.querySelector(".card-" + name).textContent.trim().replace(/\s+/g, " ");
    paragraph(value("quote"), 76, brown, "950");
    paragraph(value("heading"), 46, rust, "800");
    paragraph(value("by"), 36, brown);
    // Wrap between honors, keeping each count with its localized unit.
    const stats = [...root.querySelectorAll(".card-stats > span")].map(el => el.textContent);
    c.font = "35px " + token("display");
    let row = "";
    for (const stat of stats) {
      const next = row ? row + "  ·  " + stat : stat;
      if (row && c.measureText(next).width > 890) {
        paragraph(row, 35, rust);
        row = stat;
      } else row = next;
    }
    paragraph(row || value("stats"), 35, rust);
    paragraph(value("invite"), 34, brown);
    if (code) y += 260;
    canvas.width = 1080;
    canvas.height = Math.ceil(y + 150);
    c.fillStyle = token("cream");
    c.fillRect(0, 0, canvas.width, canvas.height);
    c.strokeStyle = brown;
    c.lineWidth = 8;
    c.beginPath();
    if (c.roundRect) c.roundRect(26, 26, 1028, canvas.height - 52, 48);
    else c.rect(26, 26, 1028, canvas.height - 52);
    c.stroke();
    c.textAlign = "center";
    c.fillStyle = rust;
    c.font = "italic 950 62px " + token("display");
    c.fillText("Mama’s Recipe", 540, 120);
    if (cover) {
      const width = scene.width * scale;
      c.drawImage(scene, (1080-width)/2, 164, width, height);
    } else {
      const cell = scene.width / 3;
      const frame = kind === "spring" ? 0 : kind === "family" ? 2 : 1;
      c.drawImage(scene, frame * cell, 0, cell, scene.height, 348, 164, height, height);
    }
    for (const row of lines) {
      c.fillStyle = row.color;
      c.font = row.font;
      c.fillText(row.line, 540, row.y, 914);
    }
    if (code) {
      c.imageSmoothingEnabled = true;
      c.imageSmoothingQuality = "high";
      c.drawImage(code, 420, y - 230, 240, 240);
    }
    c.font = "italic 800 36px " + token("display");
    c.fillStyle = rust;
    c.fillText("Come for the recipes. Stay for the love.", 540, y + 76);
    return new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject()));
  }

  for (const root of document.querySelectorAll(".postcard")) {
    const find = selector => root.querySelector(selector);
    if (find("#party-options")) {
      find("#party-options").hidden = true;
      find(".share").hidden = false;
      find(".share").onclick = () => {
        find(".share").hidden = true;
        find("#party-options").hidden = false;
        find("#party-options a").focus();
      };
      continue;
    }
    const status = find(".card-status");
    async function shareLink(button, native) {
      const url = new URL(root.dataset.public || root.dataset.path, location.origin).href;
      // Language changes, permission checks and subsequent taps replace this
      // node. A late response must not resurrect the previous public link.
      const pending = document.createTextNode("");
      status.replaceChildren(pending);
      const current = () => pending.parentNode === status && !button.disabled;
      const systemShare = native && typeof navigator.share === "function";
      function manual() {
        if (!current()) return;
        const field = document.createElement("input");
        field.type = "text";
        field.readOnly = true;
        field.dir = "ltr";
        field.value = url;
        field.setAttribute("aria-label", labels.hold);
        status.replaceChildren(labels.hold, field);
        if (!document.hidden && [document.body, button].includes(document.activeElement)) {
          field.focus();
          field.select();
        }
      }
      const timer = setTimeout(manual, 2500);
      try {
        if (systemShare) {
          await navigator.share({url});
        } else {
          await navigator.clipboard.writeText(url);
          if (current()) status.textContent = labels.copied;
        }
      } catch (err) {
        if (!systemShare || err?.name !== "AbortError") manual();
      } finally {
        clearTimeout(timer);
      }
    }
    if (root.classList.contains("fan-kit")) {
      find("#copy-link").onclick = e => shareLink(e.currentTarget, false);
      find("#send").onclick = e => shareLink(e.currentTarget, true);
      continue;
    }
    find(".share").onclick = e => shareLink(e.currentTarget, true);
    const make = find(".make-card");
    if (!make) continue;
    make.onclick = async () => {
      make.disabled = true;
      try {
        const blob = await render(root);
        const link = find("a[download]");
        link.href = URL.createObjectURL(blob);
        const reader = new FileReader();
        reader.onload = () => { find("img").src = reader.result; };
        reader.readAsDataURL(blob);
        find(".card-output").hidden = false;
        make.hidden = true;
        const data = {files:[new File([blob], link.download, {type:"image/png"})]};
        if (navigator.canShare?.(data)) {
          const send = find(".send-card");
          send.hidden = false;
          send.onclick = async () => {
            try { await navigator.share(data); }
            catch (err) {
              if (err.name !== "AbortError") status.textContent = labels.save;
            }
          };
        }
      } catch {
        make.disabled = false;
        status.textContent = labels.retry;
      }
    };
  }
})();
