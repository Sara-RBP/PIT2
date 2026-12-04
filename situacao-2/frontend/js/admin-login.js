/* ==========================================================================
   Login do painel administrativo.
   ========================================================================== */
(function () {
  "use strict";

  const S = window.Sara;
  const form = S.qs("#login-form");
  const errorBox = S.qs("#login-error");
  const button = S.qs("#login-button");

  async function checkSession() {
    try {
      const data = await S.api("/admin/session");
      if (data && data.authenticated) window.location.replace("/admin");
    } catch (_error) {
      /* segue para o formulário */
    }
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    errorBox.hidden = true;
    const email = S.qs("#email").value.trim();
    const password = S.qs("#password").value;
    if (!email || !password) {
      errorBox.textContent = "Informe e-mail e senha.";
      errorBox.hidden = false;
      return;
    }
    S.setBusy(button, true, "Entrando...");
    try {
      await S.api("/admin/login", { method: "POST", body: { email: email, password: password } });
      window.location.replace("/admin");
    } catch (error) {
      errorBox.textContent = error.message;
      errorBox.hidden = false;
      S.qs("#password").value = "";
      S.qs("#password").focus();
    } finally {
      S.setBusy(button, false);
    }
  });

  checkSession();
})();
