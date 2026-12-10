/* Oak & Scroll — Debt Payoff Tracker page: sheet tabs, full-size lightbox, edition buttons, mobile buy bar.
   The edition switch itself lives in checkout.js (it also drives the buy buttons). */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    // Sheet tabs
    var tabs = Array.prototype.slice.call(document.querySelectorAll(".g-tab"));
    var panels = Array.prototype.slice.call(document.querySelectorAll(".g-panel"));
    function show(key) {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-tab") === key;
        t.classList.toggle("is-on", on);
        t.setAttribute("aria-pressed", on ? "true" : "false");
      });
      panels.forEach(function (p) { p.hidden = p.getAttribute("data-panel") !== key; });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { show(t.getAttribute("data-tab")); });
      t.addEventListener("keydown", function (e) {
        var d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (!d) return;
        e.preventDefault();
        var n = tabs[(i + d + tabs.length) % tabs.length];
        n.focus(); show(n.getAttribute("data-tab"));
      });
    });

    // "Choose the … edition" buttons
    document.querySelectorAll("[data-pick-edition]").forEach(function (b) {
      b.addEventListener("click", function () {
        if (window.OS_setEdition) window.OS_setEdition(b.getAttribute("data-pick-edition"));
        var buy = document.getElementById("buy");
        if (buy) buy.scrollIntoView({ behavior: window.OS && window.OS.reduceMotion ? "auto" : "smooth", block: "center" });
        var btn = buy && buy.querySelector("[data-checkout-buy]");
        if (btn) setTimeout(function () { btn.focus({ preventScroll: true }); }, 400);
      });
    });

    // Lightbox: any rendered sheet at full resolution
    var dlg = document.querySelector("[data-lightbox]");
    var big = dlg && dlg.querySelector("[data-lightbox-img]");
    document.querySelectorAll("[data-zoom]").forEach(function (z) {
      z.addEventListener("click", function () {
        var src = z.querySelector("img");
        if (!dlg || !big || !src || typeof dlg.showModal !== "function") return;
        big.src = src.currentSrc || src.src; big.alt = src.alt;
        dlg.showModal();
      });
    });
    if (dlg) dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });

    // Mobile buy bar: shown once the hero buy block has scrolled away, hidden over the closing band and footer.
    var bar = document.querySelector("[data-buybar]");
    var buy = document.getElementById("buy");
    var close = document.querySelector(".lp-close");
    var foot = document.querySelector(".site-footer");
    if (bar && buy && "IntersectionObserver" in window) {
      var seen = { buy: true, close: false, foot: false };
      var update = function () {
        var on = !seen.buy && !seen.close && !seen.foot;
        bar.classList.toggle("is-on", on);
        if (on) bar.removeAttribute("inert"); else bar.setAttribute("inert", "");
        document.body.classList.toggle("has-buybar", on);
      };
      var watch = function (el, k) {
        if (el) new IntersectionObserver(function (es) { seen[k] = es[0].isIntersecting; update(); }).observe(el);
      };
      watch(buy, "buy"); watch(close, "close"); watch(foot, "foot");
    }
  });
})();
