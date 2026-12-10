/* Oak & Scroll — template library: client-side search, filters, sort, paging.
   State is mirrored in the URL (?q=&collection=&archetype=&region=&max=&sort=) so filtered views can be linked. */
(function () {
  "use strict";
  var PAGE = 24;

  document.addEventListener("DOMContentLoaded", function () {
    var OS = window.OS;
    var form = document.querySelector("[data-filters]");
    var results = document.querySelector("[data-results]");
    var empty = document.querySelector("[data-empty]");
    var moreWrap = document.querySelector("[data-more-wrap]");
    var moreBtn = document.querySelector("[data-more]");
    var countEl = document.querySelector("[data-count]");
    var countLbl = document.querySelector("[data-count-label]");
    var sortEl = document.querySelector("[data-sort]");
    var priceEl = form.querySelector("#price");
    var priceOut = form.querySelector("[data-price-out]");
    var qEl = form.querySelector("#q");
    var all = [], bySlug = {}, shown = PAGE, priceMax = 50;

    var toggle = document.querySelector("[data-filters-toggle]");
    toggle.addEventListener("click", function () {
      var open = toggle.getAttribute("aria-expanded") !== "true";
      toggle.setAttribute("aria-expanded", String(open));
      form.classList.toggle("is-open", open);
    });

    function norm(s) { return String(s || "").toLowerCase().normalize("NFKD").replace(/[̀-ͯ]/g, ""); }

    function group(name, values, labels) {
      var el = form.querySelector('[data-group="' + name + '"]');
      el.innerHTML = values.map(function (v) {
        var id = "f-" + name + "-" + OS.slugify(v[0]);
        return '<label for="' + id + '"><input type="checkbox" id="' + id + '" name="' + name + '" value="' + OS.esc(v[0]) + '"> ' +
          OS.esc(labels ? labels(v[0]) : v[0]) + '<span class="c">' + OS.fmt(v[1]) + "</span></label>";
      }).join("");
    }
    function tally(key) {
      var m = {};
      all.forEach(function (it) { m[it[key]] = (m[it[key]] || 0) + 1; });
      return Object.keys(m).map(function (k) { return [k, m[k]]; }).sort(function (a, b) { return b[1] - a[1] || a[0].localeCompare(b[0]); });
    }
    function checked(name) {
      return Array.prototype.map.call(form.querySelectorAll('input[name="' + name + '"]:checked'), function (i) { return i.value; });
    }

    function readURL() {
      var p = new URLSearchParams(location.search);
      qEl.value = p.get("q") || "";
      ["collection", "archetype", "region"].forEach(function (n) {
        var vals = (p.get(n) || "").split(",").filter(Boolean).map(norm);
        form.querySelectorAll('input[name="' + n + '"]').forEach(function (i) { i.checked = vals.indexOf(norm(i.value)) > -1; });
      });
      if (p.get("max")) priceEl.value = p.get("max");
      if (p.get("sort")) sortEl.value = p.get("sort");
    }
    function writeURL() {
      var p = new URLSearchParams();
      if (qEl.value.trim()) p.set("q", qEl.value.trim());
      ["collection", "archetype", "region"].forEach(function (n) { var v = checked(n); if (v.length) p.set(n, v.join(",")); });
      if (+priceEl.value < priceMax) p.set("max", priceEl.value);
      if (sortEl.value !== "rank") p.set("sort", sortEl.value);
      var qs = p.toString();
      history.replaceState(null, "", location.pathname + (qs ? "?" + qs : ""));
    }

    function apply(resetPage) {
      if (resetPage) shown = PAGE;
      var terms = norm(qEl.value).split(/\s+/).filter(Boolean);
      var cols = checked("collection"), arcs = checked("archetype"), regs = checked("region");
      var max = +priceEl.value;
      priceOut.textContent = max >= priceMax ? "Any" : "$" + max;
      var list = all.filter(function (it) {
        if (cols.length && cols.indexOf(it.collection) < 0) return false;
        if (arcs.length && arcs.indexOf(it.archetype) < 0) return false;
        if (regs.length && regs.indexOf(it.region) < 0) return false;
        if (max < priceMax && it.price_usd != null && +it.price_usd > max) return false;
        if (terms.length) {
          var hay = it._hay;
          for (var i = 0; i < terms.length; i++) if (hay.indexOf(terms[i]) < 0) return false;
        }
        return true;
      });
      var s = sortEl.value;
      list.sort(function (a, b) {
        if (s === "price-asc") return (a.price_usd || 0) - (b.price_usd || 0) || a.rank - b.rank;
        if (s === "price-desc") return (b.price_usd || 0) - (a.price_usd || 0) || a.rank - b.rank;
        if (s === "name") return a.name.localeCompare(b.name);
        return a.rank - b.rank;
      });
      countEl.textContent = OS.fmt(list.length);
      countLbl.textContent = list.length === 1 ? "template" : "templates";
      var page = list.slice(0, shown);
      results.innerHTML = page.map(function (it) { return OS.card(it, bySlug); }).join("");
      OS.hydrateCards(results, page);
      empty.hidden = list.length > 0;
      moreWrap.hidden = list.length <= shown;
      writeURL();
    }

    OS.collections().then(function (c) {
      all = c.items; bySlug = c.bySlug;
      all.forEach(function (it) {
        it._hay = norm([it.name, it.summary, it.archetype, it.region, (c.bySlug[it.collection] || {}).name, it.sheets.join(" ")].join(" "));
      });
      document.querySelectorAll("[data-total]").forEach(function (el) { el.textContent = OS.fmt(all.length); });
      priceMax = Math.max(10, Math.ceil(Math.max.apply(null, all.map(function (i) { return +i.price_usd || 0; })) / 5) * 5);
      priceEl.max = priceMax; priceEl.value = priceMax;
      group("collection", c.list.map(function (x) { return [x.slug, x.count]; }), function (s) { return c.bySlug[s] ? c.bySlug[s].name : s; });
      group("archetype", tally("archetype"));
      group("region", tally("region"));
      readURL();
      apply(true);
    }).catch(function () {
      results.innerHTML = "";
      empty.hidden = false;
      empty.querySelector("h2").textContent = "The library could not be loaded.";
      empty.querySelector("p").textContent = "Please refresh the page.";
    });

    var t;
    qEl.addEventListener("input", function () { clearTimeout(t); t = setTimeout(function () { apply(true); }, 120); });
    form.addEventListener("change", function () { apply(true); });
    priceEl.addEventListener("input", function () { apply(true); });
    sortEl.addEventListener("change", function () { apply(true); });
    form.addEventListener("submit", function (e) { e.preventDefault(); });
    form.addEventListener("reset", function () { setTimeout(function () { priceEl.value = priceMax; apply(true); }, 0); });
    moreBtn.addEventListener("click", function () { shown += PAGE; apply(false); });
  });
})();
