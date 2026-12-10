/* Oak & Scroll — shared behaviour (header, menu, reveal, data, placeholders). */
(function () {
  "use strict";
  document.documentElement.classList.add("js");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var OS = (window.OS = window.OS || {});
  OS.reduceMotion = reduce;

  /* ---------- helpers ---------- */
  OS.esc = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  };
  OS.slugify = function (s) { return String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); };
  OS.money = function (n) {
    if (n == null || n === "" || isNaN(n)) return "";
    n = Number(n);
    return n === 0 ? "Free" : "$" + (n % 1 ? n.toFixed(2) : String(n));
  };
  OS.fmt = function (n) { return Number(n).toLocaleString("en-US"); };

  /* ---------- data ---------- */
  var cache = {};
  function getJSON(url) {
    if (!cache[url]) cache[url] = fetch(url, { credentials: "same-origin" }).then(function (r) {
      if (!r.ok) throw new Error(url + " " + r.status);
      return r.json();
    });
    return cache[url];
  }
  OS.catalog = function () {
    return getJSON("/data/catalog.json").then(function (d) {
      var items = Array.isArray(d) ? d : d.items || [];
      items.forEach(function (it) {
        it.collection = OS.slugify(it.collection);
        it.sheets = Array.isArray(it.sheets) ? it.sheets : [];
      });
      return items.sort(function (a, b) { return (a.rank || 0) - (b.rank || 0); });
    });
  };
  OS.collections = function () {
    return Promise.all([getJSON("/data/collections.json").catch(function () { return []; }), OS.catalog()]).then(function (r) {
      var cols = (Array.isArray(r[0]) ? r[0] : r[0].collections || []).map(function (c) {
        return { slug: OS.slugify(c.slug || c.name), name: c.name || c.slug, summary: c.summary || "" };
      });
      var bySlug = {};
      cols.forEach(function (c) { c.count = 0; bySlug[c.slug] = c; });
      r[1].forEach(function (it) {
        if (!bySlug[it.collection]) {
          bySlug[it.collection] = { slug: it.collection, name: it.collection.replace(/-/g, " ").replace(/\b\w/g, function (m) { return m.toUpperCase(); }), summary: "", count: 0 };
          cols.push(bySlug[it.collection]);
        }
        bySlug[it.collection].count++;
      });
      return { list: cols.filter(function (c) { return c.count > 0; }), bySlug: bySlug, items: r[1] };
    });
  };

  /* ---------- generated placeholder preview ---------- */
  var TONES = {
    budgeting: "#6B4E2E", debt: "#A8502F", saving: "#3F5B45", "net-worth": "#14130F", household: "#7A6A4F"
  };
  var FALLBACK_TONES = ["#6B4E2E", "#3F5B45", "#A8502F", "#14130F", "#7A6A4F", "#4F5A61"];
  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rng(seed) { return function () { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }; }
  OS.tone = function (col) { return TONES[col] || FALLBACK_TONES[hash(col || "x") % FALLBACK_TONES.length]; };

  OS.placeholder = function (item, opts) {
    opts = opts || {};
    var r = rng(hash(item.slug || item.name || "x"));
    var tone = OS.tone(item.collection);
    var W = 800, H = 600, sheets = (item.sheets || []).slice(0, 5);
    var title = OS.esc(item.name || "Template");
    var rows = "", y = 236, i;
    for (i = 0; i < 8; i++) {
      var shaded = i % 3 === 1;
      rows += '<rect x="64" y="' + y + '" width="672" height="34" fill="' + (shaded ? "#EDE7DA" : "#FBF9F4") + '"/>';
      rows += '<rect x="84" y="' + (y + 13) + '" width="' + Math.round(70 + r() * 110) + '" height="8" rx="4" fill="#CFC7B7"/>';
      var bw = Math.round(40 + r() * 220);
      rows += '<rect x="330" y="' + (y + 12) + '" width="' + bw + '" height="10" rx="5" fill="' + tone + '" fill-opacity="' + (0.25 + r() * 0.5).toFixed(2) + '"/>';
      rows += '<rect x="' + (716 - Math.round(40 + r() * 30)) + '" y="' + (y + 13) + '" width="' + Math.round(40 + r() * 30) + '" height="8" rx="4" fill="#14130F" fill-opacity=".55"/>';
      y += 34;
    }
    var tabs = "", tx = 64;
    sheets.forEach(function (s, k) {
      var w = Math.min(150, 22 + s.length * 7.2);
      tabs += '<g><rect x="' + tx + '" y="520" width="' + w + '" height="26" rx="4" fill="' + (k === 0 ? "#FBF9F4" : "transparent") + '" stroke="#DCD5C7"/>' +
        '<text x="' + (tx + 11) + '" y="537" font-family="Inter Tight, system-ui, sans-serif" font-size="12" fill="#5E584D">' + OS.esc(s.length > 18 ? s.slice(0, 17) + "…" : s) + "</text></g>";
      tx += w + 6;
    });
    return '<svg viewBox="0 0 ' + W + " " + H + '" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="' + (opts.label ? OS.esc(opts.label) : "Illustrated preview of " + title) + '" preserveAspectRatio="xMidYMid slice">' +
      '<rect width="800" height="600" fill="#F1ECE2"/>' +
      '<rect x="40" y="40" width="720" height="520" rx="10" fill="#FBF9F4" stroke="#DCD5C7"/>' +
      '<rect x="40" y="40" width="720" height="12" rx="6" fill="' + tone + '"/>' +
      '<text x="64" y="118" font-family="Instrument Serif, Georgia, serif" font-size="40" fill="#14130F">' + (title.length > 34 ? title.slice(0, 33) + "…" : title) + "</text>" +
      '<text x="64" y="152" font-family="Inter Tight, system-ui, sans-serif" font-size="13" letter-spacing="1.6" fill="#5E584D">' + OS.esc((item.archetype || "Template").toUpperCase()) + "  ·  " + OS.esc((item.region || "Global").toUpperCase()) + "</text>" +
      '<line x1="64" y1="190" x2="736" y2="190" stroke="#14130F"/>' +
      '<text x="84" y="216" font-family="Inter Tight, system-ui, sans-serif" font-size="11" letter-spacing="1.4" fill="#5E584D">CATEGORY</text>' +
      '<text x="330" y="216" font-family="Inter Tight, system-ui, sans-serif" font-size="11" letter-spacing="1.4" fill="#5E584D">PROGRESS</text>' +
      '<text x="716" y="216" text-anchor="end" font-family="Inter Tight, system-ui, sans-serif" font-size="11" letter-spacing="1.4" fill="#5E584D">AMOUNT</text>' +
      rows + tabs + "</svg>";
  };

  /* Preview: use /previews/<slug>.png when listed in /previews/manifest.json
     (written by scripts/sync_catalog.py); otherwise keep the generated SVG. */
  OS.previews = function () {
    return getJSON("/previews/manifest.json").then(function (m) {
      var set = {};
      (Array.isArray(m) ? m : m.slugs || []).forEach(function (s) { set[s] = 1; });
      return set;
    }).catch(function () { return {}; });
  };
  OS.mountPreview = function (el, item, opts) {
    el.innerHTML = OS.placeholder(item, opts);
    OS.previews().then(function (set) { if (set[item.slug]) loadPreview(el, item); });
  };
  function loadPreview(el, item) {
    var img = new Image();
    img.decoding = "async";
    img.onload = function () {
      img.alt = "Screenshot of the " + item.name + " template";
      img.width = 800; img.height = 600;
      el.innerHTML = "";
      el.appendChild(img);
    };
    img.src = "/previews/" + encodeURIComponent(item.slug) + ".png";
  }

  OS.card = function (it, bySlug) {
    var col = bySlug && bySlug[it.collection] ? bySlug[it.collection].name : it.collection;
    return '<a class="card reveal" href="/template.html?slug=' + encodeURIComponent(it.slug) + '">' +
      '<div class="thumb" data-preview="' + OS.esc(it.slug) + '"></div>' +
      '<div class="meta"><span>' + OS.esc(col) + "</span><span>" + OS.esc(it.sheets.length) + " sheets · " + OS.esc(it.region) + "</span></div>" +
      "<h3>" + OS.esc(it.name) + "</h3>" +
      "<p>" + OS.esc(it.summary) + "</p>" +
      '<div class="meta"><span class="price">' + OS.money(it.price_usd) + "</span><span>Excel + Google Sheets</span></div></a>";
  };
  OS.hydrateCards = function (root, items) {
    var map = {};
    items.forEach(function (i) { map[i.slug] = i; });
    root.querySelectorAll("[data-preview]").forEach(function (el) {
      if (el.dataset.done) return;
      el.dataset.done = "1";
      OS.mountPreview(el, map[el.dataset.preview]);
    });
    OS.observe(root);
  };

  /* ---------- reveal on scroll ---------- */
  var io = !reduce && "IntersectionObserver" in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 }) : null;
  OS.observe = function (root) {
    (root || document).querySelectorAll(".reveal:not(.is-in), .rings-art:not(.is-in)").forEach(function (el) {
      if (io) io.observe(el); else el.classList.add("is-in");
    });
  };

  /* ---------- header + menu ---------- */
  function initHeader() {
    var h = document.querySelector("[data-header]");
    if (h) {
      var on = function () { h.classList.toggle("is-scrolled", window.scrollY > 8); };
      on(); window.addEventListener("scroll", on, { passive: true });
    }
    var btn = document.querySelector("[data-menu]"), nav = document.getElementById("site-nav");
    if (btn && nav) {
      btn.addEventListener("click", function () {
        var open = btn.getAttribute("aria-expanded") !== "true";
        btn.setAttribute("aria-expanded", String(open));
        btn.textContent = open ? "Close" : "Menu";
        nav.classList.toggle("is-open", open);
        document.body.style.overflow = open ? "hidden" : "";
      });
      document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && nav.classList.contains("is-open")) { btn.click(); btn.focus(); }
      });
    }
    document.querySelectorAll("[data-year]").forEach(function (el) { el.textContent = new Date().getFullYear(); });
  }

  /* ---------- rings: compute circumference for draw-in ---------- */
  function initRings() {
    document.querySelectorAll(".rings-art circle").forEach(function (c, i) {
      var len = 2 * Math.PI * parseFloat(c.getAttribute("r"));
      c.style.setProperty("--len", len.toFixed(1));
      c.style.setProperty("--i", i);
    });
  }

  /* ---------- newsletter ---------- */
  function initNewsletter() {
    document.querySelectorAll("form[data-newsletter]").forEach(function (f) {
      var note = f.querySelector(".form-note");
      f.addEventListener("submit", function (e) {
        e.preventDefault();
        var email = f.email.value.trim();
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
          note.textContent = "Please enter a valid email address.";
          f.email.setAttribute("aria-invalid", "true");
          f.email.focus();
          return;
        }
        f.email.removeAttribute("aria-invalid");
        note.textContent = "Saving…";
        // TODO(newsletter): /api/subscribe is served by the Cloudflare Worker (worker/src/index.js),
        // which stores the address in the SUBSCRIBERS KV namespace. Wire to an email provider later.
        fetch("/api/subscribe", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email: email, source: location.pathname })
        }).then(function (r) {
          if (!r.ok) throw new Error(r.status);
          note.textContent = "Thank you. One letter a month, and you can leave with one click.";
          f.reset();
        }).catch(function () {
          note.textContent = "We could not save that just now. Please try again later.";
        });
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initHeader();
    initRings();
    initNewsletter();
    OS.observe(document);
  });
})();
