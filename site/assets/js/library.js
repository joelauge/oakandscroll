/* Oak & Scroll — template library: client-side search, filters, region switch, sort, paging.
   State is mirrored in the URL (?q=&collection=&archetype=&region=&max=&sort=) so filtered views can be linked.
   Search normalises punctuation and spelling (401(k) = 401k, paycheque = paycheck) and ignores
   app words (excel, sheets, template) that every item matches. */
(function () {
  "use strict";
  var PAGE = 24;

  // Each query term expands to alternatives; an item matches a term if any alternative is in its text.
  var SYNONYMS = [
    ["paycheque", "paycheck", "pay cheque", "pay check"],
    ["cheque", "check"],
    ["organise", "organize"], ["organiser", "organizer"],
    ["savings", "saving", "save"],
    ["debts", "debt", "loan", "loans"],
    ["mortgage", "home loan"],
    ["holiday", "holidays", "christmas", "vacation"],
    ["canada", "canadian", "cad", "tfsa", "rrsp"],
    ["us", "usa", "american", "united states"],
    ["side hustle", "side income", "side business", "freelance"],
    ["retire", "retirement", "retiree"]
  ];
  // Words every template satisfies: dropping them keeps "budget excel" from returning nothing.
  var IGNORE = { excel: 1, xlsx: 1, sheets: 1, sheet: 1, google: 1, spreadsheet: 1, spreadsheets: 1, template: 1, templates: 1, microsoft: 1, free: 0 };

  function norm(s) {
    return String(s || "").toLowerCase().normalize("NFKD").replace(/[̀-ͯ]/g, "")
      .replace(/(\d)\s*\(\s*([a-z])\s*\)/g, "$1$2")   // 401(k) -> 401k, 403 (b) -> 403b
      .replace(/[’'`.]/g, "")                          // o'clock, u.s. -> us
      .replace(/[^a-z0-9&]+/g, " ").trim();
  }
  function expand(term) {
    for (var i = 0; i < SYNONYMS.length; i++) if (SYNONYMS[i].indexOf(term) > -1) return SYNONYMS[i];
    return [term];
  }

  document.addEventListener("DOMContentLoaded", function () {
    var OS = window.OS;
    var form = document.querySelector("[data-filters]");
    var results = document.querySelector("[data-results]");
    var empty = document.querySelector("[data-empty]");
    var suggest = document.querySelector("[data-suggest]");
    var moreWrap = document.querySelector("[data-more-wrap]");
    var moreBtn = document.querySelector("[data-more]");
    var countEl = document.querySelector("[data-count]");
    var countLbl = document.querySelector("[data-count-label]");
    var sortEl = document.querySelector("[data-sort]");
    var priceEl = form.querySelector("#price");
    var qEl = form.querySelector("#q");
    var regionSw = document.querySelector("[data-region-switch]");
    var notice = document.querySelector("[data-notice]");
    var noticeText = document.querySelector("[data-notice-text]");
    var all = [], cols = [], bySlug = {}, shown = PAGE, unknown = [];

    var toggle = document.querySelector("[data-filters-toggle]");
    // Below 900px the filters open as a bottom sheet with a sticky "Show N templates" button.
    function setSheet(open) {
      toggle.setAttribute("aria-expanded", String(open));
      form.classList.toggle("is-open", open);
      document.body.classList.toggle("sheet-open", open);
      if (open) { var first = form.querySelector("input"); if (first) first.focus(); } else toggle.focus();
    }
    toggle.addEventListener("click", function () { setSheet(toggle.getAttribute("aria-expanded") !== "true"); });
    var done = form.querySelector("[data-filters-done]");
    if (done) done.addEventListener("click", function () { setSheet(false); results.scrollIntoView({ block: "start" }); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && form.classList.contains("is-open")) setSheet(false); });

    function group(name, values, labels) {
      var el = form.querySelector('[data-group="' + name + '"]');
      el.innerHTML = values.map(function (v) {
        var id = "f-" + name + "-" + OS.slugify(v[0]);
        return '<label for="' + id + '"><input type="checkbox" id="' + id + '" name="' + name + '" value="' + OS.esc(v[0]) + '"> ' +
          OS.esc(labels(v[0])) + '<span class="c">' + OS.fmt(v[1]) + "</span></label>";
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
    function region() { var r = regionSw.querySelector("input:checked"); return r ? r.value : ""; }
    function setRegion(v) { regionSw.querySelectorAll("input").forEach(function (i) { i.checked = i.value === v; }); }

    function readURL() {
      var p = new URLSearchParams(location.search);
      unknown = [];
      qEl.value = p.get("q") || "";
      var colVals = (p.get("collection") || "").split(",").filter(Boolean).map(OS.slugify);
      var reg = p.get("region") ? OS.regionCode(p.get("region")) : "";
      // Old links filed countries as collections; they are a region now.
      colVals = colVals.filter(function (v) {
        if (v === "canada") { reg = "CA"; return false; }
        if (v === "usa" || v === "united-states") { reg = "US"; return false; }
        return true;
      });
      ["collection", "archetype"].forEach(function (n) {
        var vals = n === "collection" ? colVals : (p.get(n) || "").split(",").filter(Boolean);
        var boxes = form.querySelectorAll('input[name="' + n + '"]');
        vals.forEach(function (v) {
          var hit = false;
          boxes.forEach(function (i) { if (i.value.toLowerCase() === String(v).toLowerCase()) { i.checked = true; hit = true; } });
          if (!hit) unknown.push({ kind: n === "collection" ? "collection" : "type", value: v });
        });
      });
      if (reg && ["CA", "US", "ALL"].indexOf(reg) < 0) { unknown.push({ kind: "region", value: reg }); reg = "__none__"; }
      setRegion(reg === "__none__" ? "" : reg);
      if (reg === "__none__") regionSw.dataset.none = "1"; else delete regionSw.dataset.none;
      if (p.get("max")) { priceEl.value = p.get("max"); if (priceEl.value !== p.get("max")) priceEl.value = ""; }
      if (p.get("sort")) sortEl.value = p.get("sort");
    }
    function writeURL() {
      var p = new URLSearchParams();
      if (qEl.value.trim()) p.set("q", qEl.value.trim());
      ["collection", "archetype"].forEach(function (n) { var v = checked(n); if (v.length) p.set(n, v.join(",")); });
      if (region()) p.set("region", region());
      if (priceEl.value) p.set("max", priceEl.value);
      if (sortEl.value !== "rank") p.set("sort", sortEl.value);
      var qs = p.toString();
      history.replaceState(null, "", location.pathname + (qs ? "?" + qs : ""));
    }

    function showNotice() {
      if (!unknown.length) { notice.hidden = true; return; }
      var u = unknown[0];
      var label = u.kind === "region" ? OS.label("region", u.value) : u.value;
      noticeText.textContent = u.kind === "region"
        ? "We have no templates for " + label + " yet. Templates marked “Works anywhere” use any currency."
        : "We could not find the " + u.kind + " “" + label + "”.";
      notice.hidden = false;
    }

    function apply(resetPage) {
      if (resetPage) shown = PAGE;
      var terms = norm(qEl.value).split(/\s+/).filter(function (t) { return t && !IGNORE[t]; });
      var cs = checked("collection"), arcs = checked("archetype"), reg = region();
      var none = regionSw.dataset.none === "1";
      var max = priceEl.value ? +priceEl.value : Infinity;
      var list = none ? [] : all.filter(function (it) {
        if (cs.length && cs.indexOf(it.collection) < 0) return false;
        if (arcs.length && arcs.indexOf(it.archetype) < 0) return false;
        if (reg && it.region !== reg) return false;
        if (it.price_usd != null && +it.price_usd > max + 0.001) return false;
        for (var i = 0; i < terms.length; i++) {
          var alts = expand(terms[i]), ok = false;
          for (var j = 0; j < alts.length && !ok; j++) ok = alts[j].length <= 3 ? it._hay.indexOf(" " + alts[j] + " ") > -1 : it._hay.indexOf(alts[j]) > -1;
          if (!ok) return false;
        }
        return true;
      });
      var s = sortEl.value;
      list.sort(function (a, b) {
        if (s === "price-asc") return (a.price_usd || 0) - (b.price_usd || 0) || a.rank - b.rank;
        if (s === "price-desc") return (b.price_usd || 0) - (a.price_usd || 0) || a.rank - b.rank;
        if (s === "name") return a.name.localeCompare(b.name);
        return OS.byRank(a, b);
      });
      countEl.textContent = OS.fmt(list.length);
      var cs2 = form.querySelector("[data-count-sheet]");
      if (cs2) cs2.textContent = OS.fmt(list.length);
      countLbl.textContent = list.length === 1 ? "template" : "templates";
      var page = list.slice(0, shown);
      results.innerHTML = page.map(function (it) { return OS.card(it, bySlug); }).join("");
      OS.hydrateCards(results);
      empty.hidden = list.length > 0;
      if (!list.length) {
        var picks = cols.slice().sort(function (a, b) {
          var t = terms.join(" ");
          var sa = t && norm(a.name + " " + a.summary).indexOf(terms[0]) > -1 ? 1 : 0;
          var sb = t && norm(b.name + " " + b.summary).indexOf(terms[0]) > -1 ? 1 : 0;
          return sb - sa || b.count - a.count;
        }).slice(0, 4);
        suggest.innerHTML = picks.map(function (c) { return '<a href="/collections/' + encodeURIComponent(c.slug) + '/">' + OS.esc(c.name) + "</a>"; }).join("");
      }
      moreWrap.hidden = list.length <= shown;
      showNotice();
      writeURL();
    }

    function clearAll() {
      form.reset();
      setRegion("");
      delete regionSw.dataset.none;
      unknown = [];
      setTimeout(function () { priceEl.value = ""; apply(true); }, 0);
    }

    OS.collections().then(function (c) {
      all = c.items; bySlug = c.bySlug; cols = c.list;
      all.forEach(function (it) {
        it._hay = " " + norm([it.name, it.summary, OS.label("archetype", it.archetype), OS.label("region", it.region),
          (c.bySlug[it.collection] || {}).name, it.sheets.join(" "), it.card || "", it.out || "", it.kw || ""].join(" ")) + " ";
      });
      document.querySelectorAll("[data-total]").forEach(function (el) { el.textContent = OS.fmt(all.length); });
      group("collection", c.list.map(function (x) { return [x.slug, x.count]; }), function (s) { return c.bySlug[s] ? c.bySlug[s].name : s; });
      group("archetype", tally("archetype"), function (v) { return OS.label("archetype", v); });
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
    regionSw.addEventListener("change", function () { delete regionSw.dataset.none; unknown = unknown.filter(function (u) { return u.kind !== "region"; }); apply(true); });
    sortEl.addEventListener("change", function () { apply(true); });
    form.addEventListener("submit", function (e) { e.preventDefault(); });
    form.addEventListener("reset", function () { unknown = []; setTimeout(function () { priceEl.value = ""; apply(true); }, 0); });
    document.querySelector("[data-clear-all]").addEventListener("click", clearAll);
    document.querySelector("[data-notice-clear]").addEventListener("click", clearAll);
    moreBtn.addEventListener("click", function () { shown += PAGE; apply(false); });
    // Infinite scroll: load the next 24 as the list end comes near, until the list runs out.
    // The Show more button stays as the fallback (keyboard, older browsers).
    if ("IntersectionObserver" in window) {
      var busy = false;
      var more = function () {
        if (busy || moreWrap.hidden) return;
        busy = true; shown += PAGE; apply(false);
        requestAnimationFrame(function () {
          busy = false;
          if (!moreWrap.hidden && moreWrap.getBoundingClientRect().top < window.innerHeight + 600) more();
        });
      };
      new IntersectionObserver(function (es) {
        if (es.some(function (e) { return e.isIntersecting; })) more();
      }, { rootMargin: "0px 0px 600px 0px" }).observe(moreWrap);
    }
  });
})();
