/* Oak & Scroll — direct checkout for the hero products (Debt Payoff Tracker, Debt-Free Kit).

   TO TURN CHECKOUT ON: change `enabled:false` to `enabled:true` on the next line, then run
   ./rebuild_site.sh (or python3 site/scripts/sync_catalog.py && ./publish.sh). The build reads this
   line too, so the no-JavaScript button label and the Product JSON-LD availability follow it.

   Endpoint contract: POST {endpoint} with JSON {"slug": "<template slug>", "source": "<page path>"};
   the response is JSON {"url": "https://checkout.stripe.com/..."} and the browser goes there.
*/
window.OS_CHECKOUT = window.OS_CHECKOUT || { enabled:true, endpoint:'https://api.oakandscroll.com/api/checkout' };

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
})();
