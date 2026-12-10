/* Oak & Scroll — legacy product URL handler (template.html?slug=…).
   Product pages are static files at /templates/<slug>/ (written by scripts/sync_catalog.py).
   Known slug: redirect there. Unknown or missing slug: show a not-found state with search and
   the three most-used templates. Also used by 404.html for /templates/<bad-slug>/ paths. */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var OS = window.OS;
    var params = new URLSearchParams(location.search);
    var slug = params.get("slug") || "";
    var m = location.pathname.match(/^\/templates\/([^/]+)\/?$/);
    if (!slug && m) slug = decodeURIComponent(m[1]);
    var missing = document.querySelector("[data-missing]");
    var redirecting = document.querySelector("[data-redirecting]");

    OS.catalog().then(function (items) {
      var hit = items.filter(function (x) { return x.slug === slug; })[0];
      if (hit && !m) { location.replace(OS.url(hit.slug)); return; }
      if (redirecting) redirecting.hidden = true;
      if (!missing) return;
      missing.hidden = false;
      document.title = "Template not found: Oak & Scroll";
      var q = document.querySelector("[data-missing-q]");
      if (q && slug) q.value = slug.replace(/[-_]+/g, " ").replace(/[^a-z0-9 ]/gi, "").trim();
      var pop = document.querySelector("[data-popular]");
      if (pop) {
        var top = items.slice(0, 3);
        pop.innerHTML = top.map(function (it) { return OS.card(it); }).join("");
        OS.hydrateCards(pop, top);
      }
    }).catch(function () {
      if (redirecting) redirecting.hidden = true;
      if (missing) missing.hidden = false;
    });
  });
})();
