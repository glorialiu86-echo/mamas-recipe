(() => {
  const button = document.getElementById("send-code");
  if (!button) return;
  const form = button.form;
  const email = form.elements.username;
  const password = form.elements.password1;
  const rules = form.querySelector("#id_password1_helptext");
  if (rules && password && !form.querySelector(".errorlist") && document.activeElement !== password) {
    rules.hidden = true;
    password.addEventListener("focus", () => { rules.hidden = false; }, { once: true });
  }
  const status = document.getElementById("code-status");
  button.addEventListener("click", async () => {
    if (!email.reportValidity()) return;
    const address = email.value;
    button.disabled = true;
    status.textContent = "…";
    try {
      const response = await fetch("/signup/code/", {
        method: "POST",
        body: new URLSearchParams({
          username: address,
          csrfmiddlewaretoken: form.elements.csrfmiddlewaretoken.value,
        }),
      });
      const result = await response.json();
      if (address !== email.value) return;
      status.textContent = result.message;
      if (response.ok) {
        button.dataset.sent = "yes";
        form.elements.code.focus();
        const label = button.textContent;
        let seconds = 60;
        const timer = setInterval(() => {
          seconds--;
          button.textContent = label + " (" + seconds + ")";
          if (!seconds || email.value !== address) {
            clearInterval(timer);
            button.textContent = label;
            button.disabled = false;
          }
        }, 1000);
        return;
      }
    } catch {
      status.textContent = button.dataset.failed;
    }
    button.disabled = false;
  });
  email.addEventListener("input", () => {
    delete button.dataset.sent;
    status.textContent = "";
    form.elements.code.value = "";
  });
})();
