/* Oak & Scroll — product detail (template.html?slug=…). */
(function () {
  "use strict";
  var ORIGIN = "https://oakandscroll.com";
  var NOTES = [
    [/^start here$/i, "Instructions, conventions and a worked example"],
    [/^settings$/i, "Currency, start month and your category names"],
    [/summary|dashboard|overview|at a glance|comparison|trend/i, "Calculated for you; no typing needed"],
    [/review/i, "Planned versus actual, with differences highlighted"],
    [/schedule/i, "Month-by-month balances, generated from your inputs"],
    [/log|activity|transactions|deposits|withdrawals|contributions|actuals/i, "One row per entry; dates and amounts in shaded cells"]
  ];
  function note(name) {
    for (var i = 0; i < NOTES.length; i++) if (NOTES[i][0].test(name)) return NOTES[i][1];
    return "";
  }
  function setMeta(sel, attr, val) { var el = document.querySelector(sel); if (el) el.setAttribute(attr, val); }

  document.addEventListener("DOMContentLoaded", function () {
    var OS = window.OS;
    var slug = new URLSearchParams(location.search).get("slug") || "";
    var $ = function (s) { return document.querySelector(s); };

    OS.collections().then(function (c) {
      var it = c.items.filter(function (x) { return x.slug === slug; })[0];
      if (!it) {
        $("[data-missing]").hidden = false;
        document.querySelector(".product").hidden = true;
        $("[data-crumb-name]").textContent = "Not found";
        document.title = "Template not found: Oak & Scroll";
        setMeta('meta[name="description"]', "content", "This template could not be found.");
        var m = document.createElement("meta"); m.name = "robots"; m.content = "noindex"; document.head.appendChild(m);
        return;
      }
      var col = c.bySlug[it.collection] || { name: it.collection, slug: it.collection };
      var url = ORIGIN + "/template.html?slug=" + encodeURIComponent(it.slug);
      var dl = "/api/download/" + encodeURIComponent(it.slug);

      document.title = it.name + ": Oak & Scroll";
      setMeta('meta[name="description"]', "content", it.summary);
      setMeta("[data-canonical]", "href", url);
      setMeta("[data-og-title]", "content", it.name + ": Oak & Scroll");
      setMeta("[data-og-desc]", "content", it.summary);
      setMeta("[data-og-url]", "content", url);

      $("[data-crumb-col]").textContent = col.name;
      $("[data-crumb-col]").href = "/templates.html?collection=" + encodeURIComponent(col.slug);
      $("[data-crumb-name]").textContent = it.name;
      $("[data-p-col]").textContent = col.name;
      $("[data-p-arch]").textContent = it.archetype;
      $("[data-p-region]").textContent = it.region;
      $("[data-p-name]").textContent = it.name;
      $("[data-p-summary]").textContent = it.summary;
      $("[data-p-price]").textContent = OS.money(it.price_usd);
      $("[data-dl-excel]").href = dl;
      $("[data-dl-excel]").setAttribute("download", it.slug + ".xlsx");
      var sh = $("[data-dl-sheets]");
      if (it.gsheet_copy_url) {
        sh.href = it.gsheet_copy_url; sh.target = "_blank"; sh.rel = "noopener";
        $("[data-sheets-note]").textContent = "Opens Google Sheets and asks to make your own copy.";
      } else {
        sh.href = dl + "?for=sheets";
        sh.setAttribute("download", it.slug + ".xlsx");
      }
      if (it.etsy_url) $("[data-etsy]").href = it.etsy_url;

      $("[data-sheet-count]").textContent = it.sheets.length;
      $("[data-sheets]").innerHTML = it.sheets.map(function (s) {
        return '<li><span class="s-name">' + OS.esc(s) + '</span><span class="s-note">' + OS.esc(note(s)) + "</span></li>";
      }).join("");

      var pv = $("[data-preview-main]");
      OS.mountPreview(pv, it);
      pv.removeAttribute("aria-busy");

      // JSON-LD Product + BreadcrumbList
      var ld = {
        "@context": "https://schema.org",
        "@graph": [
          {
            "@type": "Product",
            "name": it.name,
            "description": it.summary,
            "sku": it.slug,
            "url": url,
            "image": ORIGIN + "/previews/" + it.slug + ".png",
            "category": col.name,
            "brand": { "@type": "Brand", "name": "Oak & Scroll" },
            "offers": {
              "@type": "Offer",
              "price": String(it.price_usd != null ? it.price_usd : 0),
              "priceCurrency": "USD",
              "availability": "https://schema.org/InStock",
              "url": url
            }
          },
          {
            "@type": "BreadcrumbList",
            "itemListElement": [
              { "@type": "ListItem", "position": 1, "name": "Templates", "item": ORIGIN + "/templates.html" },
              { "@type": "ListItem", "position": 2, "name": col.name, "item": ORIGIN + "/templates.html?collection=" + col.slug },
              { "@type": "ListItem", "position": 3, "name": it.name, "item": url }
            ]
          }
        ]
      };
      var s = document.createElement("script");
      s.type = "application/ld+json";
      s.textContent = JSON.stringify(ld);
      document.head.appendChild(s);

      var rel = c.items.filter(function (x) { return x.collection === it.collection && x.slug !== it.slug; }).slice(0, 3);
      if (rel.length) {
        $("[data-related-wrap]").hidden = false;
        var r = $("[data-related]");
        r.innerHTML = rel.map(function (x) { return OS.card(x, c.bySlug); }).join("");
        OS.hydrateCards(r, rel);
      }
    });
  });
})();
