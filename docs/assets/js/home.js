/* Oak & Scroll — home page: ledger animation, counts, collections, featured, closing art. */
(function () {
  "use strict";
  var S = 'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"';
  var GLYPHS = {
    foundations: '<path ' + S + ' d="M4 34h48M8 34V20M18 34V12M28 34V24M38 34V8M48 34V18"/>',
    "debt-freedom": '<path ' + S + ' d="M4 6c10 2 20 10 28 18s12 10 20 10M4 34h48"/><circle cx="52" cy="34" r="2.5" fill="currentColor"/>',
    "savings-goals": '<path ' + S + ' d="M4 8h48M4 20h48M4 32h48"/><path stroke="currentColor" stroke-width="5" stroke-linecap="round" d="M4 8h36M4 20h22M4 32h44"/>',
    "wealth-investing": '<path ' + S + ' d="M4 34L16 26L26 28L38 14L52 6M4 34h48"/><path d="M4 34L16 26L26 28L38 14L52 6V34Z" fill="currentColor" fill-opacity=".15"/>',
    "pay-and-tax": '<path ' + S + ' d="M4 6h48M14 14h38M22 22h30M30 30h22M4 6v28"/>',
    "life-events": '<rect x="6" y="8" width="44" height="28" rx="3" ' + S + '/><path ' + S + ' d="M6 16h44M16 4v8M40 4v8"/><circle cx="28" cy="26" r="3" fill="currentColor"/>',
    "side-income": '<path ' + S + ' d="M4 34h48M10 34V22M14 34V16M24 34V14M28 34V8M38 34V18M42 34V10"/>',
    households: '<path ' + S + ' d="M8 34V18L28 4l20 14v16zM22 34V24h12v10"/>',
    retirement: '<path ' + S + ' d="M4 34h48M8 34a20 20 0 0 1 40 0"/><path ' + S + ' d="M28 6v4M12 12l3 3M44 12l-3 3"/>',
    bundles: '<rect x="14" y="4" width="34" height="24" rx="3" ' + S + '/><rect x="9" y="9" width="34" height="24" rx="3" ' + S + ' fill="#F6F2EA"/><rect x="4" y="14" width="34" height="24" rx="3" ' + S + ' fill="#F6F2EA"/>'
  };

  document.addEventListener("DOMContentLoaded", function () {
    var OS = window.OS;

    // Hero ledger fills in (about 1.2s) while "Left to assign" counts down from the income to $0.
    var ledger = document.querySelector("[data-ledger]");
    var zero = ledger && ledger.querySelector("[data-zero]");
    if (ledger && !OS.reduceMotion) {
      var steps = [5200, 3350, 2710, 2390, 2160, 1560, 660, 400, 0];
      if (zero) zero.textContent = "$5,200";
      requestAnimationFrame(function () { ledger.classList.add("is-play"); });
      steps.forEach(function (v, i) {
        setTimeout(function () {
          if (!zero) return;
          zero.textContent = "$" + v.toLocaleString("en-US");
          zero.classList.toggle("is-zero", v === 0);
        }, 140 + i * 125);
      });
    } else if (ledger) {
      ledger.querySelectorAll(".fill").forEach(function (el) { el.style.opacity = 1; });
      if (zero) zero.classList.add("is-zero");
    }

    OS.collections().then(function (c) {
      var items = c.items;
      document.querySelectorAll("[data-stat=templates]").forEach(function (el) { el.textContent = OS.fmt(items.length); });
      var prices = items.map(function (i) { return +i.price_usd; }).filter(function (p) { return p > 0; });
      if (prices.length) document.querySelectorAll("[data-min-price]").forEach(function (el) { el.textContent = OS.money(Math.min.apply(null, prices)); });

      var grid = document.querySelector("[data-collections]");
      if (grid) {
        grid.innerHTML = c.list.map(function (col, i) {
          return '<a class="collection-card reveal" href="/collections/' + encodeURIComponent(col.slug) + '/">' +
            '<span class="idx">' + String(i + 1).padStart(2, "0") + "</span>" +
            (GLYPHS[col.slug] ? '<svg class="glyph" viewBox="0 0 56 40" aria-hidden="true">' + GLYPHS[col.slug] + "</svg>" : "") +
            "<h3>" + OS.esc(OS.nbh(col.name)) + "</h3>" +
            (col.question ? '<p class="q">' + OS.esc(col.question) + "</p>" : "") +
            "<p>" + OS.esc(col.summary) + "</p>" +
            '<span class="count"><span>' + OS.fmt(col.count) + (col.count === 1 ? " template" : " templates") + '</span><span class="arrow" aria-hidden="true">&rarr;</span></span></a>';
        }).join("") +
          '<a class="collection-card all reveal" href="/templates.html"><span class="idx">All</span><h3>The full library</h3><p>Search by name, filter by type, region and price.</p><span class="count"><span>' + OS.fmt(items.length) + ' templates</span><span class="arrow" aria-hidden="true">&rarr;</span></span></a>';
        OS.observe(grid);
      }

      // One starting template per collection, so six cards show six different kinds of sheet.
      var feat = document.querySelector("[data-featured]");
      if (feat) {
        var want = ["foundations", "debt-freedom", "savings-goals", "wealth-investing", "life-events", "bundles"];
        var top = want.map(function (cs) { return items.filter(function (i) { return i.collection === cs; })[0]; }).filter(Boolean);
        feat.innerHTML = top.map(function (it) { return OS.card(it, c.bySlug); }).join("");
        OS.hydrateCards(feat);
      }

      var close = document.querySelector("[data-closing-art]");
      if (close) {
        var pick = items.filter(function (i) { return i.slug === "debt-snowball-avalanche-planner"; })[0] || items[0];
        close.innerHTML = '<img src="/previews/' + encodeURIComponent(pick.slug) + '.webp" alt="The Dashboard sheet of the ' + OS.esc(pick.name) + ', rendered from the file with its example figures" loading="lazy" decoding="async">';
      }
    }).catch(function (e) { console.warn("catalog unavailable", e); });
  });
})();
