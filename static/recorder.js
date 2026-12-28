(() => {
  for (const button of document.querySelectorAll("[data-random-nickname]")) {
    const field = document.getElementById(button.getAttribute("aria-controls"));
    const names = JSON.parse(field.dataset.names);
    button.hidden = false;
    button.addEventListener("click", () => {
      const choices = names.filter(name => name !== field.value);
      field.value = choices[Math.floor(Math.random() * choices.length)];
      field.dispatchEvent(new Event("input", { bubbles: true }));
      button.nextElementSibling.textContent = field.value;
    });
  }
})();

(() => {
  const tips = document.querySelectorAll(".recorder-help");
  for (const tip of tips) {
    tip.addEventListener("toggle", () => {
      if (!tip.open) return;
      const box = tip.parentElement.getBoundingClientRect();
      const height = tip.querySelector(".helptext").offsetHeight;
      const viewport = window.visualViewport;
      const top = box.top - (viewport?.offsetTop || 0);
      const bottom = (viewport?.height || innerHeight) - top - box.height;
      tip.classList.toggle("above", bottom < height && top > bottom);
    });
    tip.addEventListener("pointerenter", event => {
      if (event.pointerType === "mouse") tip.open = true;
    });
    tip.addEventListener("pointerleave", event => {
      if (event.pointerType === "mouse") tip.open = false;
    });
    tip.addEventListener("focusout", () => { tip.open = false; });
  }
  document.addEventListener("pointerdown", event => {
    for (const tip of tips) {
      if (!tip.contains(event.target)) tip.open = false;
    }
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      for (const tip of tips) tip.open = false;
    }
  });
})();
