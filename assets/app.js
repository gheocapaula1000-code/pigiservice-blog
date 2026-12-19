/* Modulo Domande e Commenti dei Lettori — invio scritto via sendm8 + fallback mailto */
(function () {
  var forms = document.querySelectorAll("form.js-reader-form");
  forms.forEach(function (form) {
    var statusEl = form.querySelector(".js-form-status");
    var submitBtn = form.querySelector('button[type="submit"]');

    function showStatus(kind, html) {
      if (!statusEl) return;
      statusEl.hidden = false;
      statusEl.className = "form-status " + kind;
      statusEl.innerHTML = html;
    }

    function buildMailto() {
      var nome = (form.querySelector('[name="Nome"]') || {}).value || "";
      var email = (form.querySelector('[name="Email"]') || {}).value || "";
      var tema = (form.querySelector('[name="Argomento"]') || {}).value || "";
      var msg = (form.querySelector('[name="Domanda"]') || {}).value || "";
      var subject = "Domanda dal blog - " + (tema || "Guide Pi.Gi Service");
      var body = "Nome: " + nome.trim() + "\nEmail: " + email.trim() + "\nArgomento: " + tema.trim() + "\n\nDomanda o commento:\n" + msg.trim();
      return "mailto:info@pigiservice.com?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var hp = form.querySelector('[name="website_hp"]');
      if (hp && hp.value.trim() !== "") return;

      var required = form.querySelectorAll("[required]");
      var firstInvalid = null;
      required.forEach(function (el) {
        var ok = el.type === "checkbox" ? el.checked : el.checkValidity();
        var errEl = form.querySelector('[data-err-for="' + el.id + '"]');
        if (errEl) errEl.hidden = ok;
        if (!ok) {
          el.setAttribute("aria-invalid", "true");
          if (!firstInvalid) firstInvalid = el;
        } else {
          el.removeAttribute("aria-invalid");
        }
      });
      if (firstInvalid) {
        firstInvalid.focus();
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Invio in corso...";
      }

      var data = new FormData(form);
      data.delete("website_hp");

      fetch(form.action, {
        method: "POST",
        body: data,
        headers: { Accept: "application/json" }
      })
        .then(function (res) {
          if (!res.ok) throw new Error("HTTP " + res.status);
          form.reset();
          showStatus("ok", "Domanda inviata con successo. La redazione la leggerà e pubblicherà le risposte più utili direttamente nelle guide.");
        })
        .catch(function () {
          var link = buildMailto();
          showStatus(
            "err",
            'Invio automatico non riuscito al momento. Puoi inviarla subito via email a <a href="' +
              link +
              '">info@pigiservice.com</a> con il testo già compilato.'
          );
        })
        .finally(function () {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = "Invia domanda o commento";
          }
        });
    });
  });

  document.querySelectorAll("[data-copy-url]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var url = btn.getAttribute("data-copy-url") || window.location.href;
      var orig = btn.textContent;
      function done() {
        btn.setAttribute("data-copied", "true");
        btn.textContent = "Link copiato!";
        setTimeout(function () {
          btn.removeAttribute("data-copied");
          btn.textContent = orig;
        }, 2500);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(done).catch(done);
      } else {
        var ta = document.createElement("textarea");
        ta.value = url;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand("copy"); } catch (e) {}
        document.body.removeChild(ta);
        done();
      }
    });
  });

})();
