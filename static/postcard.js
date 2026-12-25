(() => {
  for (const box of document.querySelectorAll(".question")) {
    const lines = box.querySelectorAll("blockquote");
    let current = 0;
    box.querySelector(".draw").onclick = () => {
      lines[current].hidden = true;
      current = (current + 1) % lines.length;
      lines[current].hidden = false;
    };
  }

  async function picture(src) {
    const img = new Image();
    img.src = src;
    await img.decode();
    return img;
  }

  async function render(root) {
    const {image, seal, qr} = root.dataset;
    const [scene, lantern, code] = await Promise.all([picture(image), picture(seal), qr && picture(qr)]);
    const canvas = document.createElement("canvas");
    const c = canvas.getContext("2d");
    const rust = "#a33121", brown = "#49291d";
    const lines = [];
    let y = 650;
    // Measure before sizing so even a long handwritten dedication stays intact.
    function paragraph(text, size, color, style = "") {
      if (!text) return;
      const font = style + " " + size + "px Georgia, 'Songti SC', serif";
      c.font = font;
      let line = "";
      function push() {
        y += size * 1.4;
        lines.push({line:line.trim(), y, font, color});
        line = "";
      }
      for (const word of text.match(/[\p{Script=Latin}\d’'-]+|./gu) || []) {
        for (const unit of c.measureText(word).width > 890 ? [...word] : [word]) {
          if (line && c.measureText(line + unit).width > 890) push();
          line += unit;
        }
      }
      if (line.trim()) push();
      y += 22;
    }
    const value = name => root.querySelector(".card-" + name).textContent.trim().replace(/\s+/g, " ");
    paragraph(value("heading"), 46, brown, "bold");
    paragraph(value("quote"), 63, rust, "bold");
    paragraph(value("by"), 36, brown);
    paragraph(value("stats"), 35, rust);
    paragraph(value("invite"), 34, brown);
    if (code) y += 260;
    canvas.width = 1080;
    canvas.height = Math.ceil(y + 150);
    c.fillStyle = "#fff6df";
    c.fillRect(0, 0, canvas.width, canvas.height);
    c.strokeStyle = rust;
    c.lineWidth = 4;
    c.strokeRect(25, 25, 1030, canvas.height - 50);
    c.setLineDash([9, 10]);
    c.strokeStyle = "#d49b5c";
    c.lineWidth = 2;
    c.strokeRect(41, 41, 998, canvas.height - 82);
    c.textAlign = "center";
    c.fillStyle = rust;
    c.font = "italic bold 65px Georgia, serif";
    c.fillText("Mama’s Recipe", 540, 136);
    c.drawImage(scene, 220, 173, 640, 480);
    c.drawImage(lantern, 72, 25, 140, 212);
    c.drawImage(lantern, 868, 25, 140, 212);
    for (const row of lines) {
      c.fillStyle = row.color;
      c.font = row.font;
      c.fillText(row.line, 540, row.y);
    }
    if (code) {
      c.imageSmoothingEnabled = false;
      c.drawImage(code, 420, y - 230, 240, 240);
    }
    c.font = "italic 36px Georgia, serif";
    c.fillStyle = rust;
    c.fillText("Come for the recipes. Stay for the love.", 540, y + 76);
    return new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject()));
  }

  for (const root of document.querySelectorAll(".postcard")) {
    const find = selector => root.querySelector(selector);
    const status = find(".card-status");
    const url = new URL(root.dataset.path, location.origin).href;
    find(".share").onclick = async () => {
      try {
        if (navigator.share) return await navigator.share({url});
        await navigator.clipboard.writeText(url);
        status.textContent = local("链接已复制", "Link copied");
      } catch (err) {
        if (err.name !== "AbortError") {
          const field = document.createElement("input");
          field.readOnly = true;
          field.value = url;
          status.replaceChildren(local("长按复制链接","Press and hold to copy"),field);
          field.select();
        }
      }
    };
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
              if (err.name !== "AbortError") status.textContent = local("请先保存图片。", "Save the image first.");
            }
          };
        }
      } catch {
        make.disabled = false;
        status.textContent = local("未能生成图片，请重试或分享链接。", "Try again or share the link.");
      }
    };
  }
})();
