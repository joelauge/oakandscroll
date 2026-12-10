/* Oak & Scroll — shared behaviour (header, menu, reveal, data, labels, cards, previews, forms). */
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
  OS.url = function (slug) { return "/templates/" + encodeURIComponent(slug) + "/"; };

  /* ---------- human labels for catalog codes (never show raw enums) ---------- */
  OS.LABELS = {
    archetype: {
      budget: "Budget", calculator: "Calculator", event_budget: "Event budget", savings_goal: "Savings goal",
      planner: "Planner", business_side: "Side business", tracker: "Tracker", debt: "Debt payoff",
      investment: "Investments", net_worth: "Net worth"
    },
    region: { ALL: "Works anywhere", CA: "Canada", US: "United States", UK: "United Kingdom", GB: "United Kingdom" }
  };
  OS.label = function (kind, v) {
    var m = OS.LABELS[kind] || {};
    if (m[v]) return m[v];
    return String(v || "").replace(/[_-]+/g, " ").replace(/^\w/, function (c) { return c.toUpperCase(); });
  };
  // Accept legacy/loose region values in URLs (?region=Canada, ?region=usa).
  OS.regionCode = function (v) {
    var k = String(v || "").trim().toLowerCase();
    return { ca: "CA", canada: "CA", us: "US", usa: "US", "united-states": "US", "united states": "US", all: "ALL", anywhere: "ALL", global: "ALL" }[k] || String(v || "").toUpperCase();
  };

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
        return { slug: OS.slugify(c.slug || c.name), name: c.name || c.slug, summary: c.summary || "", question: c.question || "" };
      });
      var bySlug = {};
      cols.forEach(function (c) { c.count = 0; bySlug[c.slug] = c; });
      r[1].forEach(function (it) {
        if (!bySlug[it.collection]) {
          bySlug[it.collection] = { slug: it.collection, name: OS.label("collection", it.collection), summary: "", count: 0 };
          cols.push(bySlug[it.collection]);
        }
        bySlug[it.collection].count++;
      });
      return { list: cols.filter(function (c) { return c.count > 0; }), bySlug: bySlug, items: r[1] };
    });
  };

  /* ---------- previews: real PNG when listed in the manifest, otherwise generated art ---------- */
  OS.previews = function () {
    return getJSON("/previews/manifest.json").then(function (m) {
      var set = {};
      (Array.isArray(m) ? m : m.slugs || []).forEach(function (s) { set[s] = 1; });
      return set;
    }).catch(function () { return {}; });
  };
  OS.art = function (item, opts) {
    return window.OSArt ? window.OSArt.svg(item, opts) : "";
  };
  OS.mountPreview = function (el, item, opts) {
    if (!item) return;
    el.innerHTML = OS.art(item, opts);
    OS.previews().then(function (set) { if (set[item.slug]) loadPNG(el, item, opts); });
  };
  function loadPNG(el, item, opts) {
    var img = new Image();
    img.decoding = "async";
    img.onload = function () {
      img.alt = opts && opts.decorative ? "" : "Dashboard sheet of the " + item.name + " template";
      img.width = 1200; img.height = 900;
      el.innerHTML = "";
      el.appendChild(img);
    };
    img.src = "/previews/" + encodeURIComponent(item.slug) + ".png";
  }

  OS.card = function (it, bySlug) {
    var col = bySlug && bySlug[it.collection] ? bySlug[it.collection].name : OS.label("collection", it.collection);
    var region = it.region === "CA" || it.region === "US" ? '<span class="chip">' + OS.esc(OS.label("region", it.region)) + "</span>" : "";
    return '<a class="card reveal" href="' + OS.url(it.slug) + '">' +
      '<div class="thumb" data-preview="' + OS.esc(it.slug) + '">' + region + "</div>" +
      '<div class="meta"><span>' + OS.esc(col) + "</span><span>" + OS.esc(it.sheets.length) + " sheets</span></div>" +
      '<h3>' + OS.esc(it.name) + ' <span class="arrow" aria-hidden="true">&rarr;</span></h3>' +
      "<p>" + OS.esc(it.summary) + "</p>" +
      '<div class="meta"><span class="price">' + OS.money(it.price_usd) + "</span><span>Excel + Google Sheets</span></div></a>";
  };
  OS.hydrateCards = function (root, items) {
    var map = {};
    items.forEach(function (i) { map[i.slug] = i; });
    root.querySelectorAll("[data-preview]").forEach(function (el) {
      if (el.dataset.done) return;
      el.dataset.done = "1";
      var chip = el.querySelector(".chip");
      OS.mountPreview(el, map[el.dataset.preview], { decorative: true });
      if (chip) el.appendChild(chip);
    });
    OS.observe(root);
  };

  /* Static pages (templates/<slug>/, collections/<slug>/) carry the art inputs in data-art;
     draw each preview when it nears the viewport. */
  OS.hydrateArt = function (root) {
    var els = (root || document).querySelectorAll("[data-art]:not([data-art-done])");
    if (!els.length || !window.OSArt) return;
    var draw = function (el) {
      el.setAttribute("data-art-done", "1");
      try {
        var item = JSON.parse(el.getAttribute("data-art"));
        var label = el.getAttribute("data-art-label");
        el.insertAdjacentHTML("afterbegin", window.OSArt.svg(item, label ? { label: label } : { decorative: true }));
      } catch (e) { /* leave the empty frame */ }
    };
    if (!("IntersectionObserver" in window)) { Array.prototype.forEach.call(els, draw); return; }
    var aio = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { aio.unobserve(e.target); draw(e.target); } });
    }, { rootMargin: "600px 0px" });
    Array.prototype.forEach.call(els, function (el) { aio.observe(el); });
  };

  /* ---------- reveal on scroll ---------- */
  var io = !reduce && "IntersectionObserver" in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 }) : null;
  OS.observe = function (root) {
    (root || document).querySelectorAll(".reveal:not(.is-in)").forEach(function (el) {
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

  /* ---------- newsletter / notify-me forms ----------
     Posts {email, source, consent, slug?} to /api/subscribe (Cloudflare Worker).
     Consent wording shown next to each form is the record of what the person agreed to (CASL). */
  function initForms() {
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
        var consent = f.querySelector("[name=consent]");
        if (consent && !consent.checked) {
          note.textContent = "Please tick the box to confirm you want these emails.";
          consent.focus();
          return;
        }
        f.email.removeAttribute("aria-invalid");
        note.textContent = "Saving…";
        var body = { email: email, source: location.pathname, consent: f.dataset.consent || "newsletter-monthly-v1" };
        if (f.dataset.slug) body.slug = f.dataset.slug;
        fetch("/api/subscribe", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body)
        }).then(function (r) {
          if (!r.ok) throw new Error(r.status);
          note.textContent = f.dataset.done || "Thank you. You will get one email a month, and every email has an unsubscribe link.";
          f.reset();
        }).catch(function () {
          note.textContent = "We could not save that just now. Please try again later, or write to hello@oakandscroll.com.";
        });
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initHeader();
    initForms();
    OS.hydrateArt(document);
    OS.observe(document);
  });
})();
