/* Oak & Scroll — product page: worksheet gallery, full-size lightbox, mobile buy bar. */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var main = document.querySelector("[data-gallery-main]");
    var img = main && main.querySelector("img");
    var cap = main && main.querySelector("[data-gallery-cap]");
    var thumbs = Array.prototype.slice.call(document.querySelectorAll(".g-thumb"));

    function show(i, focusMain) {
      var b = thumbs[i];
      if (!b || !img) return;
      img.src = b.dataset.src; img.width = +b.dataset.w; img.height = +b.dataset.h;
      img.alt = "The " + b.dataset.label + " sheet, rendered from the file with its example figures";
      if (cap) cap.textContent = b.dataset.label + ": rendered from the template file with its example figures. Select to enlarge.";
      thumbs.forEach(function (t, k) { t.classList.toggle("is-on", k === i); t.setAttribute("aria-pressed", k === i ? "true" : "false"); });
      if (focusMain) main.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    thumbs.forEach(function (b, i) { b.addEventListener("click", function () { show(i, false); }); });
    document.querySelectorAll("[data-show]").forEach(function (b) {
      b.addEventListener("click", function () { show(+b.dataset.show, true); });
    });

    // Lightbox: the sheet at full resolution so the numbers can be read.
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

    // Mobile buy bar: hidden while the in-page buy block or the footer is on screen.
    var bar = document.querySelector("[data-buybar]");
    var buy = document.getElementById("buy");
    var foot = document.querySelector(".site-footer");
    if (bar && buy && "IntersectionObserver" in window) {
      var seen = { buy: true, foot: false };
      var update = function () {
        var on = !seen.buy && !seen.foot;
        bar.classList.toggle("is-on", on);
        if (on) bar.removeAttribute("inert"); else bar.setAttribute("inert", "");
        document.body.classList.toggle("has-buybar", on);
      };
      new IntersectionObserver(function (es) {
        es.forEach(function (e) { seen[e.target === buy ? "buy" : "foot"] = e.isIntersecting; });
        update();
      }).observe(buy);
      if (foot) new IntersectionObserver(function (es) { seen.foot = es[0].isIntersecting; update(); }).observe(foot);
    }
  });
})();
