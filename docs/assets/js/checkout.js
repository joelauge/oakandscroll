/* Oak & Scroll — direct checkout for the hero products (Debt Payoff Tracker, Debt-Free Kit).

   TO TURN CHECKOUT ON: change `enabled:false` to `enabled:true` on the next line, then run
   ./rebuild_site.sh (or python3 site/scripts/sync_catalog.py && ./publish.sh). The build reads this
   line too, so the no-JavaScript button label and the Product JSON-LD availability follow it.

   Endpoint contract: POST {endpoint} with JSON {"slug": "<template slug>", "source": "<page path>"};
   the response is JSON {"url": "https://checkout.stripe.com/..."} and the browser goes there.
*/
window.OS_CHECKOUT = window.OS_CHECKOUT || { enabled:true, endpoint:'https://api.oakandscroll.com/api/checkout' };
// New-store review offer (tracker and kit). The Worker checks the code too; turn both on together.
window.OS_REVIEW_OFFER = window.OS_REVIEW_OFFER || { on:true, code:'FIRST50', cap:50 };

(function () {
  "use strict";
  var CFG = window.OS_CHECKOUT;
  var WAIT_LABEL = "Available this week — get notified";

  // Ad attribution without trackers: keep the utm_* tags from the landing URL for this tab only,
  // and send them with the checkout request so the order record shows which ad or post it came from.
  var UTM = "";
  try {
    var q = new URLSearchParams(location.search), parts = [];
    ["utm_source", "utm_medium", "utm_campaign", "utm_content"].forEach(function (k) {
      var v = q.get(k); if (v) parts.push(k + "=" + encodeURIComponent(v.slice(0, 40)));
    });
    if (parts.length) sessionStorage.setItem("os_utm", parts.join("&"));
    UTM = sessionStorage.getItem("os_utm") || "";
  } catch (e) { UTM = ""; }

  // Price for ad events, read from the button label ("Buy — $6.99").
  function priceOf(b) { if (b.hasAttribute("data-usd")) return parseFloat(b.getAttribute("data-usd")); var m = /\$([0-9][0-9,]*(?:\.[0-9]+)?)/.exec(b.getAttribute("data-label-live") || ""); return m ? parseFloat(m[1].replace(/,/g, "")) : 0; }
  function label(btn) { return CFG.enabled ? btn.getAttribute("data-label-live") : WAIT_LABEL; }

  function setup(box) {
    var btn = box.querySelector("[data-checkout-buy]");
    var panel = box.querySelector("[data-checkout-notify]");
    var note = box.querySelector("[data-checkout-note]");
    if (!btn) return;
    btn.querySelector("[data-checkout-label]").textContent = label(btn);
    btn.classList.toggle("is-waiting", !CFG.enabled);
    if (panel) {
      btn.setAttribute("aria-controls", panel.id);
      btn.setAttribute("aria-expanded", CFG.enabled ? "false" : String(!panel.hidden));
      if (CFG.enabled) { panel.hidden = true; btn.removeAttribute("aria-expanded"); btn.removeAttribute("aria-controls"); }
    }
    btn.addEventListener("click", function () {
      var slug = btn.getAttribute("data-slug");
      if (!CFG.enabled) {
        // Pre-launch: open the notify form (its own behaviour decides whether sign-ups are open yet).
        if (!panel) return;
        panel.hidden = !panel.hidden;
        btn.setAttribute("aria-expanded", String(!panel.hidden));
        if (!panel.hidden) {
          var input = panel.querySelector("input[type=email]");
          if (input && !input.disabled) input.focus(); else panel.scrollIntoView({ block: "nearest", behavior: "smooth" });
        }
        return;
      }
      btn.disabled = true;
      if (note) note.textContent = "Opening secure checkout…";
      var payload = { slug: slug, source: location.pathname + (UTM ? "?" + UTM : "") };
      // Advertising measurement only with the visitor's consent (see privacy policy, Cookies and advertising).
      var AD = window.OS_AD;
      if (AD && AD.consented()) {
        var ids = AD.ids();
        payload.ad_consent = "yes";
        payload.fbp = ids.fbp; payload.fbc = ids.fbc;
        AD.track("InitiateCheckout", { content_ids: [slug], content_type: "product", value: priceOf(btn), currency: "USD" });
      }
      fetch(CFG.endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      }).then(function (d) {
        if (!d || !d.url) throw new Error("no url");
        location.href = d.url;
      }).catch(function () {
        btn.disabled = false;
        if (note) note.textContent = "Checkout could not open just now. Please try again, or write to hello@oakandscroll.com.";
      });
    });
  }

  // Edition switch (General / Canada) on the tracker page: one control drives every buy button,
  // the notify forms' slug, and every [data-edition] block.
  function initEditions() {
    var sw = document.querySelectorAll("[data-edition-switch] input");
    if (!sw.length) return;
    var slugs = { us: "debt-payoff-tracker", ca: "debt-payoff-tracker-canada" };
    function apply(ed, push) {
      sw.forEach(function (i) { i.checked = i.value === ed; });
      document.querySelectorAll("[data-edition]").forEach(function (el) { el.hidden = el.getAttribute("data-edition") !== ed; });
      document.querySelectorAll("[data-edition-buy]").forEach(function (b) { b.setAttribute("data-slug", slugs[ed]); });
      document.querySelectorAll("[data-edition-slug]").forEach(function (f) {
        f.setAttribute("data-slug", slugs[ed]);
        var h = f.querySelector("input[name=slug]");
        if (h) h.value = slugs[ed];
      });
      document.querySelectorAll("[data-edition-name]").forEach(function (el) { el.textContent = ed === "ca" ? "Canada edition" : "General edition (US)"; });
      document.dispatchEvent(new CustomEvent("os:edition", { detail: ed }));
      if (push) {
        var u = new URL(location.href);
        if (ed === "ca") u.searchParams.set("edition", "canada"); else u.searchParams.delete("edition");
        history.replaceState(null, "", u.pathname + (u.search ? u.search : "") + u.hash);
      }
    }
    sw.forEach(function (i) { i.addEventListener("change", function () { if (i.checked) apply(i.value, true); }); });
    var p = new URLSearchParams(location.search).get("edition") || (location.hash === "#canada" ? "canada" : "");
    apply(/^(ca|canada)$/i.test(p) ? "ca" : "us", false);
    window.OS_setEdition = function (ed) { apply(ed, true); };
  }

  document.addEventListener("DOMContentLoaded", function () {
    initEditions();
    document.querySelectorAll("[data-checkout]").forEach(setup);
  });

  // Canadian visitors: the tracker and kit have fixed CAD prices in Stripe, so show those here too.
  // Only spans marked data-local change; every other template keeps its USD price (Stripe converts it at checkout).
  var LOCAL = { tracker: "CA$26", kit: "CA$46" };
  function localKey(slug) { return /^debt-free-kit/.test(slug) ? "kit" : /^debt-payoff-tracker/.test(slug) ? "tracker" : ""; }
  function localize() {
    var api = (CFG.endpoint || "").replace(/\/api\/checkout$/, "/api/locale");
    if (!api || !document.querySelector("[data-local], [data-checkout-buy]")) return;
    fetch(api).then(function (r) { return r.ok ? r.json() : {}; }).then(function (d) {
      if (!d || d.country !== "CA") return;
      document.querySelectorAll("[data-local]").forEach(function (el) {
        var v = LOCAL[el.getAttribute("data-local")]; if (v) el.textContent = v;
      });
      document.querySelectorAll("[data-local-cur]").forEach(function (el) {
        var box = el.closest(".price-line, .lp-price");
        if (box && box.querySelector("[data-local]")) el.textContent = "CAD";
      });
      document.querySelectorAll("[data-checkout-buy]").forEach(function (b) {
        var v = LOCAL[localKey(b.getAttribute("data-slug") || "")]; if (!v) return;
        if (!b.hasAttribute("data-usd")) b.setAttribute("data-usd", String(priceOf(b)));
        b.setAttribute("data-label-live", "Buy — " + v);
        var l = b.querySelector("[data-checkout-label]"); if (l && CFG.enabled) l.textContent = "Buy — " + v;
      });
      document.documentElement.classList.add("is-ca");
      // Start Canadian visitors on the Canada edition unless the link already chose one.
      var q = new URLSearchParams(location.search).get("edition");
      if (!q && location.hash !== "#general" && window.OS_setEdition && document.querySelector("[data-edition-switch]")) window.OS_setEdition("ca");
    }).catch(function () {});
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", localize); else localize();

  /* ---------------- New-store review offer + reviews ---------------- */
  var OFFER = window.OS_REVIEW_OFFER || {};
  var API = (CFG.endpoint || "").replace(/\/api\/checkout$/, "");
  function esc(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function fromAd() {
    try {
      var q = new URLSearchParams(location.search);
      if (q.get("offer") || (q.get("code") || "").toUpperCase() === String(OFFER.code)) return true;
      return /utm_source=(meta|facebook|instagram|fb|ig)/i.test(sessionStorage.getItem("os_utm") || "");
    } catch (e) { return false; }
  }
  function offerBox() {
    if (!OFFER.on || !CFG.enabled || !fromAd()) return;
    var buy = document.querySelector("[data-checkout-buy]");
    if (!buy || !localKey(buy.getAttribute("data-slug") || "")) return;
    var anchor = document.getElementById("buy") || buy.closest(".buy, .buy-block, div");
    if (!anchor || document.querySelector(".review-offer")) return;
    var box = document.createElement("section");
    box.className = "review-offer";
    box.setAttribute("aria-labelledby", "ro-title");
    box.innerHTML =
      '<p class="ro-kicker">New store offer · first ' + esc(OFFER.cap) + ' copies</p>' +
      '<h2 id="ro-title" class="ro-title">We\u2019re new and need reviews. Get it FREE with code <span class="ro-code">' + esc(OFFER.code) + '</span></h2>' +
      '<p>Try the file, then leave an honest review on this site, good or bad. Checkout still runs through Stripe; the code takes the price to $0. Your review will be shown with the note \u201CReceived a free copy in exchange for an honest review.\u201D</p>' +
      '<label class="ro-agree"><input type="checkbox" data-ro-agree> I\u2019ll try it and leave an honest review.</label>' +
      '<p class="ro-go-row"><button type="button" class="btn" data-ro-go disabled>Get it FREE with ' + esc(OFFER.code) + '</button><span class="ro-wave" aria-hidden="true">\uD83D\uDC4B</span> <span class="fine" data-ro-note role="status"></span></p>' +
      '<p class="fine">One per person, while the ' + esc(OFFER.cap) + ' copies last. Debt Payoff Tracker and Debt-Free Kit only.</p>';
    anchor.insertAdjacentElement("afterend", box);
    var agree = box.querySelector("[data-ro-agree]"), go = box.querySelector("[data-ro-go]"), note = box.querySelector("[data-ro-note]");
    agree.addEventListener("change", function () { go.disabled = !agree.checked; });
    go.addEventListener("click", function () {
      var slug = buy.getAttribute("data-slug");
      go.disabled = true; note.textContent = "Opening secure checkout\u2026";
      var payload = { slug: slug, source: location.pathname + (UTM ? "?" + UTM : ""), code: OFFER.code };
      var AD = window.OS_AD;
      if (AD && AD.consented()) { var ids = AD.ids(); payload.ad_consent = "yes"; payload.fbp = ids.fbp; payload.fbc = ids.fbc;
        AD.track("InitiateCheckout", { content_ids: [slug], content_type: "product", value: 0, currency: "USD" }); }
      fetch(CFG.endpoint, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) })
        .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
        .then(function (x) {
          if (x.ok && x.d.url) { location.href = x.d.url; return; }
          go.disabled = false;
          note.textContent = x.d.error === "offer_ended" || x.d.error === "invalid_code" ? "Sorry, the free copies are all claimed. The regular price still applies." : "Checkout could not open just now. Please try again.";
        }).catch(function () { go.disabled = false; note.textContent = "Checkout could not open just now. Please try again."; });
    });
  }

  function stars(n) { var s = ""; for (var i = 1; i <= 5; i++) s += i <= Math.round(n) ? "\u2605" : "\u2606"; return s; }
  function reviewsSection() {
    var buy = document.querySelector("[data-checkout-buy]");
    var key = buy && localKey(buy.getAttribute("data-slug") || "");
    if (!key || !API) return;
    var product = key === "kit" ? "debt-free-kit" : "debt-payoff-tracker";
    fetch(API + "/api/reviews?product=" + product).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || !d.count) return;
      var sec = document.createElement("section");
      sec.className = "reviews-block"; sec.id = "reviews"; sec.setAttribute("aria-labelledby", "rv-h");
      sec.innerHTML = '<div class="wrap"><h2 id="rv-h" class="display-m">Reviews <em>' + esc(d.average) + ' out of 5 \u00B7 ' + d.count + (d.count === 1 ? " review" : " reviews") + '</em></h2>' +
        '<p class="fine">Every review comes from a real order. We publish honest reviews, good or bad.</p><ul class="rv-list">' +
        d.reviews.map(function (r) {
          return '<li class="rv-item"><p class="rv-stars" aria-label="' + r.rating + ' out of 5">' + stars(r.rating) + '</p>' +
            (r.title ? '<p class="rv-title">' + esc(r.title) + '</p>' : "") + '<p>' + esc(r.body) + '</p>' +
            '<p class="fine">' + esc(r.name) + (r.location ? ", " + esc(r.location) : "") + ' \u00B7 ' + esc(r.date) + ' \u00B7 ' + esc(r.edition) +
            (r.verified ? ' \u00B7 Verified ' + (r.free_copy ? "owner" : "buyer") : "") + '</p>' +
            (r.free_copy ? '<p class="fine rv-disclose">' + esc(r.label) + '</p>' : "") + '</li>';
        }).join("") + '</ul></div>';
      var after = document.getElementById("walkthrough") || document.querySelector(".lp-hero") || (buy.closest("section") || buy.parentNode);
      after.insertAdjacentElement("afterend", sec);
      var price = document.querySelector(".lp-price, .price-line");
      if (price) price.insertAdjacentHTML("afterend", '<p class="rv-summary fine"><a href="#reviews">' + stars(d.average) + ' ' + esc(d.average) + ' \u00B7 ' + d.count + (d.count === 1 ? " review" : " reviews") + '</a></p>');
    }).catch(function () {});
  }
  function boot() { offerBox(); reviewsSection(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
