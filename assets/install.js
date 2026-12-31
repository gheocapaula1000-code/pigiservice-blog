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
    // Nel flusso della pagina, subito dopo l'intestazione: così non copre titoli e testi.
    var header = document.querySelector("header");
    if (header && header.parentNode) header.insertAdjacentElement("afterend", bar);
    else document.body.appendChild(bar);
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

/* Pull-to-refresh + Banner «Nuova versione disponibile» (SW update) */
(function () {
  if (window.__blogPwaUx) return;
  window.__blogPwaUx = true;

  var reloading = false;
  var activeReg = null;

  function doReload() {
    if (reloading) return;
    reloading = true;
    window.location.reload();
  }

  function isBlockedTarget(target) {
    var el = target && target.nodeType === 1 ? target : null;
    while (el && el !== document.body && el !== document.documentElement) {
      if (el.matches && el.matches('input, textarea, select, [contenteditable="true"], canvas, [role="dialog"], .modal')) {
        return true;
      }
      var st = window.getComputedStyle(el);
      if ((st.overflowY === "auto" || st.overflowY === "scroll") && el.scrollTop > 0) return true;
      el = el.parentElement;
    }
    return false;
  }

  // 1. Pull-to-refresh
  var ptr = document.createElement("div");
  ptr.id = "blog-ptr";
  ptr.setAttribute("aria-live", "polite");
  ptr.style.cssText = "position:fixed;top:0;left:50%;transform:translate(-50%,-64px);z-index:9999;background:#0F4C81;color:#ffffff;border-radius:999px;padding:8px 16px;font-size:.85rem;font-weight:600;box-shadow:0 8px 24px rgba(15,76,129,.28);transition:transform .2s ease;pointer-events:none;white-space:nowrap;";
  ptr.textContent = "Trascina per aggiornare";
  if (document.body) document.body.appendChild(ptr);
  else document.addEventListener("DOMContentLoaded", function () { document.body.appendChild(ptr); });

  var THRESHOLD = 72, MAX_PULL = 110, startY = null, dist = 0, busy = false;
  window.addEventListener("touchstart", function (e) {
    if (busy || e.touches.length !== 1) return;
    if (window.scrollY > 0 || document.documentElement.scrollTop > 0) return;
    if (isBlockedTarget(e.target)) return;
    startY = e.touches[0].clientY;
    dist = 0;
  }, { passive: true });

  window.addEventListener("touchmove", function (e) {
    if (startY === null || e.touches.length !== 1) return;
    if (window.scrollY > 0 || document.documentElement.scrollTop > 0) {
      startY = null; dist = 0; ptr.style.transform = "translate(-50%,-64px)"; return;
    }
    var delta = e.touches[0].clientY - startY;
    if (delta > 8) {
      dist = Math.min(delta * 0.55, MAX_PULL);
      ptr.style.transition = "none";
      ptr.style.transform = "translate(-50%," + Math.min(dist, 64) + "px)";
      ptr.textContent = dist >= THRESHOLD ? "Rilascia per aggiornare" : "Trascina per aggiornare";
    } else {
      dist = 0;
      ptr.style.transform = "translate(-50%,-64px)";
    }
  }, { passive: true });

  function finishPull() {
    if (startY === null) return;
    var pulled = dist;
    startY = null; dist = 0;
    ptr.style.transition = "transform .2s ease";
    if (pulled >= THRESHOLD) {
      busy = true;
      ptr.textContent = "Aggiornamento…";
      ptr.style.transform = "translate(-50%,16px)";
      if (activeReg) {
        activeReg.update().then(function () {
          if (activeReg.waiting) {
            activeReg.waiting.postMessage({ type: "SKIP_WAITING" });
            window.setTimeout(doReload, 1500);
          } else {
            doReload();
          }
        }).catch(doReload);
        window.setTimeout(doReload, 2500);
      } else {
        doReload();
      }
    } else {
      ptr.style.transform = "translate(-50%,-64px)";
    }
  }
  window.addEventListener("touchend", finishPull, { passive: true });
  window.addEventListener("touchcancel", finishPull, { passive: true });

  // 2. Service Worker Update Banner («Nuova versione disponibile»)
  var banner = null;
  function showUpdateBanner(worker) {
    if (banner || !document.body) return;
    banner = document.createElement("div");
    banner.id = "blog-update-banner";
    banner.setAttribute("role", "status");
    banner.setAttribute("aria-live", "polite");
    banner.style.cssText = "position:fixed;left:50%;bottom:16px;transform:translateX(-50%);width:min(460px,calc(100vw - 24px));z-index:9998;background:#0F4C81;color:#ffffff;border-radius:14px;padding:12px 14px;box-shadow:0 14px 36px rgba(15,76,129,.32);display:flex;align-items:center;justify-content:space-between;gap:12px;";
    banner.innerHTML = '<div style="font-size:.9rem;line-height:1.35;min-width:0;"><strong style="display:block;">Nuova versione disponibile</strong><span>Aggiorna il Blog per avere le ultime novità.</span></div>' +
      '<div style="display:flex;align-items:center;gap:8px;flex-shrink:0;">' +
      '<button type="button" id="blog-upd-go" style="background:#ffffff;color:#0F4C81;border:none;border-radius:8px;padding:8px 14px;font-weight:700;font-size:.875rem;min-height:38px;cursor:pointer;white-space:nowrap;">Aggiorna ora</button>' +
      '<button type="button" id="blog-upd-close" aria-label="Chiudi" style="background:transparent;color:#E2E8F0;border:none;padding:6px;min-width:34px;min-height:34px;font-size:1rem;cursor:pointer;">✕</button>' +
      '</div>';
    document.body.appendChild(banner);
    banner.querySelector("#blog-upd-close").addEventListener("click", function () {
      if (banner) { banner.remove(); banner = null; }
    });
    banner.querySelector("#blog-upd-go").addEventListener("click", function () {
      var w = worker || (activeReg && activeReg.waiting);
      if (w) {
        try { w.postMessage({ type: "SKIP_WAITING" }); } catch (e) { doReload(); }
        window.setTimeout(doReload, 2500);
      } else {
        doReload();
      }
    });
  }

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.addEventListener("controllerchange", doReload);
    function watch(reg) {
      if (!reg) return;
      activeReg = reg;
      if (reg.waiting && navigator.serviceWorker.controller) showUpdateBanner(reg.waiting);
      reg.addEventListener("updatefound", function () {
        var inst = reg.installing;
        if (!inst) return;
        inst.addEventListener("statechange", function () {
          if (inst.state === "installed" && navigator.serviceWorker.controller) {
            showUpdateBanner(reg.waiting || inst);
          }
        });
      });
    }
    navigator.serviceWorker.register("/sw.js", { updateViaCache: "none" }).then(watch).catch(function () {});
    function check() { if (activeReg) activeReg.update().catch(function () {}); }
    document.addEventListener("visibilitychange", function () { if (!document.hidden) check(); });
    window.addEventListener("focus", check);
  }
})();
