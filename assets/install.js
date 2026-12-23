/* Banner «Installa» del Blog: Android nativo (beforeinstallprompt) + istruzioni iOS Safari */
(function () {
  var standalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
  if (standalone) return;
  var KEY = "blogInstallDismissed";
  try { if (sessionStorage.getItem(KEY)) return; } catch (e) {}
  var ua = navigator.userAgent || "";
  var isIOS = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  var isSafari = isIOS && !/CriOS|FxiOS|EdgiOS|GSA/.test(ua);
  var bar = null;
  function hide(remember) {
    if (bar) { bar.remove(); bar = null; }
    document.documentElement.classList.remove("has-install-bar");
    if (remember) { try { sessionStorage.setItem(KEY, "1"); } catch (e) {} }
  }
  function show(text, withButton) {
    if (bar) return;
    bar = document.createElement("div");
    bar.className = "install-bar";
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", "Installa il Blog");
    bar.innerHTML = '<img src="/icons/icon-192.png?v=1" alt="" width="40" height="40">' +
      '<p class="install-text">' + text + '</p>' +
      (withButton ? '<button type="button" class="install-go">Installa</button>' : '') +
      '<button type="button" class="install-close">Non ora</button>';
    document.body.appendChild(bar);
    document.documentElement.classList.add("has-install-bar");
    bar.querySelector(".install-close").addEventListener("click", function () { hide(true); });
    var go = bar.querySelector(".install-go");
    if (go) go.addEventListener("click", function () {
      var p = window.__blogDeferredPrompt;
      if (!p) return hide(false);
      p.prompt();
      p.userChoice.finally(function () { window.__blogDeferredPrompt = null; hide(true); });
    });
  }
  function android() { show("<strong>Installa il Blog</strong> sul telefono: si apre come un'app.", true); }
  if (window.__blogDeferredPrompt) android();
  window.addEventListener("blog:installable", android);
  window.addEventListener("appinstalled", function () { hide(true); });
  if (isSafari) show("<strong>Installa il Blog su iPhone:</strong> tocca Condividi → <span class=\"nw\">Aggiungi alla schermata Home</span>", false);
})();
