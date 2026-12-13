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
  // Hero products are pinned first; catalog ranks 1-3 are shared with the regular top ranks.
  OS.byRank = function (a, b) { return (b.hero ? 1 : 0) - (a.hero ? 1 : 0) || (a.rank || 0) - (b.rank || 0); };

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
      return items.sort(OS.byRank);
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

  /* ---------- previews: every template has a real render of its main sheet ---------- */
  OS.nbh = function (s) { return String(s || "").replace(/-/g, "\u2011"); };
  OS.card = function (it, bySlug) {
    var col = bySlug && bySlug[it.collection] ? bySlug[it.collection].name : OS.label("collection", it.collection);
    var region = it.region === "CA" || it.region === "US" ? '<span class="chip">' + OS.esc(OS.label("region", it.region)) + "</span>" : "";
    var chip = it.hero ? '<span class="chip chip-new">New</span>' : region;
    return '<a class="card reveal' + (it.hero ? " card-hero" : "") + '" href="' + OS.esc(it.url || OS.url(it.slug)) + '">' +
      '<div class="thumb"><img src="/previews/cards/' + encodeURIComponent(it.slug) + '.webp" alt="" width="720" height="540" loading="lazy" decoding="async">' + chip + "</div>" +
      '<div class="meta"><span>' + OS.esc(col) + "</span><span>" + OS.esc(it.nsheets || it.sheets.length) + " sheets</span></div>" +
      '<h3>' + OS.esc(OS.nbh(it.name)) + ' <span class="arrow" aria-hidden="true">&rarr;</span></h3>' +
      "<p>" + OS.esc(it.card || "") + "</p>" +
      '<div class="meta"><span class="price">' + OS.money(it.price_usd) + '</span><span class="out">' + OS.esc(it.out || "") + "</span></div></a>";
  };
  OS.hydrateCards = function (root) { OS.observe(root); };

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
  // Sign-ups stay closed until the privacy policy names the email provider (Resend).
  var NEWSLETTER_OPEN = true;
  var SUBSCRIBE_URL = "https://api.oakandscroll.com/api/subscribe";
  function initForms() {
    document.querySelectorAll("form[data-newsletter]").forEach(function (f) {
      var note = f.querySelector(".form-note");
      if (!NEWSLETTER_OPEN) {
        f.setAttribute("action", "#");
        f.querySelectorAll("input, button").forEach(function (el) { el.disabled = true; });
        if (note) note.textContent = f.getAttribute("data-closed-note") || "Email sign-up opens shortly. Meanwhile, every template is listed on our Etsy shop.";
        f.addEventListener("submit", function (e) { e.preventDefault(); });
        return;
      }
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
        fetch(SUBSCRIBE_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body)
        }).then(function (r) {
          if (!r.ok) throw new Error(r.status);
          note.textContent = "Check your inbox: we sent a link to confirm your subscription.";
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
    OS.observe(document);
  });
})();

/* ------------------------------------------------------------------ */
/* Advertising consent + Meta Pixel (consent first, for every visitor). */
/* Approved wording: see privacy.html "Cookies and advertising".        */
/* No choice or Decline: the Pixel never loads. Accept: it loads now    */
/* and on later visits. Footer "Cookie settings" reopens the banner.    */
/* ------------------------------------------------------------------ */
(function () {
  "use strict";
  var PIXEL_ID = "1519750626714659";
  var KEY = "os_ad_consent";            // "yes" | "no"
  var loaded = false;

  function get() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function set(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }

  function cookie(name) {
    var m = document.cookie.match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
    return m ? decodeURIComponent(m[1]) : "";
  }
  function clearMetaCookies() {
    var host = location.hostname, parts = host.split("."), doms = ["", host];
    if (parts.length >= 2) doms.push("." + parts.slice(-2).join("."));
    ["_fbp", "_fbc"].forEach(function (n) {
      doms.forEach(function (d) {
        document.cookie = n + "=; Max-Age=0; path=/" + (d ? "; domain=" + d : "");
      });
    });
  }

  function loadPixel() {
    if (loaded) return;
    loaded = true;
    /* Meta's standard base code. */
    !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?
    n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;
    n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;
    t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,
    document,'script','https://connect.facebook.net/en_US/fbevents.js');
    // Only the events named in the privacy policy: no automatic button/form events.
    window.fbq("set", "autoConfig", false, PIXEL_ID);
    window.fbq("init", PIXEL_ID);
    window.fbq("track", "PageView");
    var buy = document.querySelector("[data-checkout-buy][data-slug]");
    if (buy) {
      window.fbq("track", "ViewContent", {
        content_ids: [buy.getAttribute("data-slug")], content_type: "product",
        value: (function (m) { return m ? parseFloat(m[1].replace(/,/g, "")) : 0; })(/\$([0-9][0-9,]*(?:\.[0-9]+)?)/.exec(buy.getAttribute("data-label-live") || "")), currency: "USD"
      });
    }
    document.dispatchEvent(new CustomEvent("os:pixel"));
  }

  /* Public helpers for checkout.js and the thanks page. */
  window.OS_AD = {
    consented: function () { return get() === "yes"; },
    track: function (name, params, eventId) {
      if (get() !== "yes" || !window.fbq) return;
      window.fbq("track", name, params || {}, eventId ? { eventID: eventId } : undefined);
    },
    ids: function () { return { fbp: cookie("_fbp"), fbc: cookie("_fbc") }; },
    open: function () { show(true); }
  };

  var banner;
  function show(focus) {
    if (!banner) {
      banner = document.createElement("section");
      banner.className = "ad-consent";
      banner.setAttribute("role", "region");
      banner.setAttribute("aria-label", "Cookie choice");
      banner.innerHTML =
        '<div class="container ad-consent-inner">' +
        '<p class="ad-consent-text"><strong>Cookies for ads?</strong> We’d like to use the Meta Pixel to see which of our Facebook and Instagram ads lead to purchases. It sets cookies and tells Meta the pages you view and what you buy (not your name or email). The spreadsheets themselves never track anything. <a href="/privacy.html#cookies">Privacy policy</a></p>' +
        '<div class="ad-consent-actions">' +
        '<button type="button" class="btn btn-sm btn-ghost" data-consent="yes">Accept</button>' +
        '<button type="button" class="btn btn-sm btn-ghost" data-consent="no">Decline</button>' +
        "</div></div>";
      banner.addEventListener("click", function (e) {
        var b = e.target.closest("[data-consent]");
        if (!b) return;
        var v = b.getAttribute("data-consent");
        set(v);
        banner.hidden = true;
        if (v === "yes") loadPixel();
        else { clearMetaCookies(); if (loaded) location.reload(); }
      });
      document.body.appendChild(banner);
    }
    banner.hidden = false;
    if (focus) { var f = banner.querySelector("[data-consent]"); if (f) f.focus(); }
  }

  function footerLink() {
    document.querySelectorAll("[data-cookie-settings]").forEach(function (a) {
      a.addEventListener("click", function (e) { e.preventDefault(); show(true); });
    });
    if (!document.querySelector("[data-cookie-settings]")) {
      var legal = document.querySelector('.site-footer a[href="/refunds.html"]');
      if (legal && legal.parentNode && legal.parentNode.parentNode) {
        var li = document.createElement("li");
        li.innerHTML = '<a href="/privacy.html#cookies" data-cookie-settings>Cookie settings</a>';
        legal.parentNode.parentNode.appendChild(li);
        li.firstChild.addEventListener("click", function (e) { e.preventDefault(); show(true); });
      }
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    footerLink();
    var c = get();
    if (c === "yes") loadPixel();
    else if (c !== "no") show(false);
  });
})();
