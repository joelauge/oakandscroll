/* Oak & Scroll — home page: ledger animation, proof counts, collections, featured. */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var OS = window.OS;

    // Hero ledger fills in once (final state is already in the markup for reduced motion / no JS).
    var ledger = document.querySelector("[data-ledger]");
    if (ledger && !OS.reduceMotion) {
      requestAnimationFrame(function () { ledger.classList.add("is-play"); });
    } else if (ledger) {
      ledger.querySelectorAll(".fill").forEach(function (el) { el.style.opacity = 1; });
    }

    OS.collections().then(function (c) {
      var items = c.items;
      var sheets = items.reduce(function (n, it) { return n + it.sheets.length; }, 0);
      var stats = { templates: items.length, collections: c.list.length, sheets: sheets };
      document.querySelectorAll("[data-stat]").forEach(function (el) {
        var v = stats[el.dataset.stat];
        if (v != null) el.textContent = OS.fmt(v);
      });

      var grid = document.querySelector("[data-collections]");
      if (grid) {
        grid.innerHTML = c.list.map(function (col, i) {
          return '<a class="collection-card reveal' + (i === 0 ? " lead" : "") + '" href="/templates.html?collection=' + encodeURIComponent(col.slug) + '">' +
            '<span class="idx">' + String(i + 1).padStart(2, "0") + "</span>" +
            "<h3>" + OS.esc(col.name) + "</h3>" +
            "<p>" + OS.esc(col.summary) + "</p>" +
            '<span class="count"><span>' + OS.fmt(col.count) + (col.count === 1 ? " template" : " templates") + '</span><span class="arrow" aria-hidden="true">&rarr;</span></span></a>';
        }).join("") +
          '<a class="collection-card reveal" href="/templates.html"><span class="idx">All</span><h3>The full library</h3><p>Search by name, filter by region, format and price.</p><span class="count"><span>' + OS.fmt(items.length) + ' templates</span><span class="arrow" aria-hidden="true">&rarr;</span></span></a>';
        OS.observe(grid);
      }

      var feat = document.querySelector("[data-featured]");
      if (feat) {
        var top = items.slice(0, 6);
        feat.innerHTML = top.map(function (it) { return OS.card(it, c.bySlug); }).join("");
        OS.hydrateCards(feat, top);
      }
    }).catch(function (e) { console.warn("catalog unavailable", e); });
  });
})();
