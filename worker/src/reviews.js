/* Oak & Scroll — reviews. No outside service: reviews live in the ORDERS KV namespace.

   Every review is tied to a real order (paid, or a 100%-off review copy that still went through Stripe Checkout),
   through a signed link sent in the order email. Nothing is published until the owner approves it.

   Public
     GET  /api/review/context?o=<order>&t=<token>   what the review page needs (product name, already reviewed?)
     POST /api/review                               {o, t, rating, title, body, name, location}
     GET  /api/reviews?product=debt-payoff-tracker  approved reviews for a product family (+ count, average)
   Admin (Authorization: Bearer ADMIN_TOKEN)
     GET  /api/admin/reviews                        every review, newest first, with order facts
     POST /api/admin/reviews/<id>                   {action: approve|reject|verify|unverify|delete, note?}
   Page
     GET  /admin/reviews                            the moderation page (asks for the admin token)
   Cron
     daily: reminder email to review-copy orders 5 days after purchase, once, if no review yet.

   KV keys: review:<id>  rvo:<order>  (review id for an order)  rvidx  (JSON list of ids)  rvremind:<order>
*/
import { productFor } from "./products.js";
import { getOrder, hmac, b64url, randomId, esc, siteOrigin, FOOTER, timingSafeEqual } from "./shop.js";

const ORDER_RE = /^[A-Za-z0-9_-]{32}$/;
const ID_RE = /^[A-Za-z0-9_-]{32}$/;
const REMIND_AFTER_DAYS = 5;
export const FREE_COPY_LABEL = "Received a free copy in exchange for an honest review";

/** Product family: both editions share reviews. */
export function family(slug) {
  const s = String(slug || "");
  if (s.startsWith("debt-payoff-tracker")) return "debt-payoff-tracker";
  if (s.startsWith("debt-free-kit")) return "debt-free-kit";
  return s.replace(/-canada$/, "");
}

export async function reviewToken(orderId, secret) {
  return b64url(await hmac(secret, `rv|${orderId}`));
}

export async function reviewLink(env, order) {
  const t = await reviewToken(order.id, env.DOWNLOAD_SIGNING_KEY);
  return `${siteOrigin(env)}/review/?o=${order.id}&t=${t}`;
}

function json(data, status = 200, extra = {}) {
  return new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra } });
}

function cors(env, request, methods) {
  const origin = request.headers.get("Origin") || "";
  const site = siteOrigin(env);
  const ok = origin === site || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin);
  return ok ? { "Access-Control-Allow-Origin": origin, "Access-Control-Allow-Methods": methods, "Access-Control-Allow-Headers": "Content-Type", Vary: "Origin" } : {};
}

async function orderFromLink(env, o, t) {
  if (!env.ORDERS || !env.DOWNLOAD_SIGNING_KEY || !ORDER_RE.test(o || "") || !/^[A-Za-z0-9_-]{43}$/.test(t || "")) return null;
  const expected = await reviewToken(o, env.DOWNLOAD_SIGNING_KEY);
  if (!timingSafeEqual(expected, t)) return null;
  const order = await getOrder(env, o);
  if (!order || order.status !== "paid") return null; // refunded orders cannot review
  return order;
}

const clean = (v, max) => String(v == null ? "" : v).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "").trim().slice(0, max);

/** "Dana Rivers" -> "Dana R."; a single word stays as typed. */
export function displayName(name) {
  const parts = clean(name, 60).split(/\s+/).filter(Boolean);
  if (!parts.length) return "";
  const first = parts[0].charAt(0).toUpperCase() + parts[0].slice(1);
  return parts.length > 1 ? `${first} ${parts[parts.length - 1].charAt(0).toUpperCase()}.` : first;
}

async function loadIndex(env) { return (await env.ORDERS.get("rvidx", "json").catch(() => null)) || []; }
async function saveIndex(env, ids) { await env.ORDERS.put("rvidx", JSON.stringify(ids)); }

/* ---------------------------------------------------------------- public */

export async function reviewContext(request, env, url) {
  const h = cors(env, request, "GET, OPTIONS");
  const order = await orderFromLink(env, url.searchParams.get("o"), url.searchParams.get("t"));
  if (!order) return json({ error: "invalid_link" }, 404, h);
  const product = productFor(order.slug);
  const existing = await env.ORDERS.get(`rvo:${order.id}`);
  return json({
    product: { slug: order.slug, name: product ? product.name : order.slug, page: product ? product.page : "/" },
    free_copy: order.kind === "review_copy", already: Boolean(existing), label: FREE_COPY_LABEL,
  }, 200, h);
}

export async function submitReview(request, env) {
  const h = cors(env, request, "POST, OPTIONS");
  const body = await request.json().catch(() => null);
  if (!body) return json({ error: "bad_request" }, 400, h);
  const order = await orderFromLink(env, body.o, body.t);
  if (!order) return json({ error: "invalid_link" }, 404, h);
  if (await env.ORDERS.get(`rvo:${order.id}`)) return json({ error: "already_reviewed" }, 409, h);

  const rating = Number(body.rating);
  const title = clean(body.title, 90);
  const text = clean(body.body, 2000);
  const name = displayName(body.name);
  const location = clean(body.location, 40);
  if (!Number.isInteger(rating) || rating < 1 || rating > 5) return json({ error: "rating" }, 400, h);
  if (text.length < 20) return json({ error: "too_short" }, 400, h);
  if (!name) return json({ error: "name" }, 400, h);

  const id = randomId();
  const review = {
    id, order: order.id, slug: order.slug, product: family(order.slug), rating, title, body: text, name, location,
    free_copy: order.kind === "review_copy", verified: true, status: "pending", created_at: new Date().toISOString(),
  };
  await env.ORDERS.put(`review:${id}`, JSON.stringify(review));
  await env.ORDERS.put(`rvo:${order.id}`, id);
  const ids = await loadIndex(env);
  ids.unshift(id);
  await saveIndex(env, ids);
  return json({ ok: true, status: "pending" }, 200, h);
}

export async function listReviews(request, env, url) {
  const h = { ...cors(env, request, "GET, OPTIONS"), "cache-control": "public, max-age=120" };
  const product = family(url.searchParams.get("product") || "");
  if (!product) return json({ error: "product" }, 400, h);
  const ids = await loadIndex(env);
  const out = [];
  for (const id of ids) {
    const r = await env.ORDERS.get(`review:${id}`, "json").catch(() => null);
    if (!r || r.status !== "approved" || r.product !== product) continue;
    out.push({
      rating: r.rating, title: r.title, body: r.body, name: r.name, location: r.location, date: r.created_at.slice(0, 10),
      verified: Boolean(r.verified), free_copy: Boolean(r.free_copy), label: r.free_copy ? FREE_COPY_LABEL : "",
      edition: r.slug.endsWith("-canada") ? "Canada edition" : "General edition",
    });
  }
  const avg = out.length ? Math.round((out.reduce((a, r) => a + r.rating, 0) / out.length) * 10) / 10 : null;
  return json({ product, count: out.length, average: avg, reviews: out }, 200, h);
}

/* ---------------------------------------------------------------- admin */

function adminOk(request, env) {
  const given = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  return Boolean(env.ADMIN_TOKEN && given && timingSafeEqual(given, env.ADMIN_TOKEN));
}

export async function adminList(request, env) {
  if (!adminOk(request, env)) return json({ error: "unauthorized" }, 401);
  const ids = await loadIndex(env);
  const out = [];
  for (const id of ids) {
    const r = await env.ORDERS.get(`review:${id}`, "json").catch(() => null);
    if (!r) continue;
    const order = await getOrder(env, r.order);
    out.push({ ...r, order_status: order ? order.status : "missing", order_email: order ? order.email : null,
      order_paid_at: order ? order.paid_at : null, order_total: order ? order.amount_total : null, order_currency: order ? order.session_currency : null,
      promo_code: order ? order.promo_code || null : null });
  }
  return json({ reviews: out });
}

export async function adminAction(request, env, id) {
  if (!adminOk(request, env)) return json({ error: "unauthorized" }, 401);
  if (!ID_RE.test(id || "")) return json({ error: "not_found" }, 404);
  const r = await env.ORDERS.get(`review:${id}`, "json").catch(() => null);
  if (!r) return json({ error: "not_found" }, 404);
  const body = await request.json().catch(() => ({}));
  const now = new Date().toISOString();
  switch (body.action) {
    case "approve": r.status = "approved"; r.moderated_at = now; break;
    case "reject":
      r.status = "rejected"; r.moderated_at = now; r.reject_reason = clean(body.note, 200);
      break;
    case "verify": r.verified = true; break;
    case "unverify": r.verified = false; break;
    case "delete": {
      await env.ORDERS.delete(`review:${id}`);
      await env.ORDERS.delete(`rvo:${r.order}`);
      await saveIndex(env, (await loadIndex(env)).filter((x) => x !== id));
      return json({ ok: true, deleted: true });
    }
    default: return json({ error: "action" }, 400);
  }
  await env.ORDERS.put(`review:${id}`, JSON.stringify(r));
  return json({ ok: true, review: r });
}

/* ---------------------------------------------------------------- reminder (cron) */

export async function sendReviewReminders(env) {
  if (env.REVIEWS_ON !== "true" || !env.ORDERS || !env.RESEND_API_KEY || !env.DOWNLOAD_SIGNING_KEY) return { skipped: true };
  const due = Date.now() - REMIND_AFTER_DAYS * 86400000;
  let sent = 0, cursor;
  do {
    const page = await env.ORDERS.list({ prefix: "rvcopy:", cursor });
    for (const k of page.keys) {
      const orderId = k.name.slice(7);
      if (await env.ORDERS.get(`rvremind:${orderId}`)) continue;
      const order = await getOrder(env, orderId);
      if (!order || order.status !== "paid" || !order.email || !order.paid_at) continue;
      if (Date.parse(order.paid_at) > due) continue;
      if (await env.ORDERS.get(`rvo:${orderId}`)) { await env.ORDERS.put(`rvremind:${orderId}`, "reviewed"); continue; }
      const ok = await reminderEmail(env, order);
      if (ok) { await env.ORDERS.put(`rvremind:${orderId}`, new Date().toISOString()); sent++; }
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  return { sent };
}

async function reminderEmail(env, order) {
  const product = productFor(order.slug);
  const name = product ? product.name : "your template";
  const link = await reviewLink(env, order);
  const text = [
    `Hi, it's Oak & Scroll. You picked up the ${name} with our new-store review code a few days ago.`, "",
    "If you've had a chance to try it, we'd be grateful for your honest review, good or bad. It takes two minutes:", link, "",
    `Your review will be shown with the note "${FREE_COPY_LABEL}".`, "",
    "If something in the file looks wrong, reply to this email and we will fix it.", "", FOOTER,
  ].join("\n");
  const html = `<div style="font-family:Georgia,serif;color:#14130F;max-width:560px">
<p>Hi, it's Oak &amp; Scroll. You picked up the <strong>${esc(name)}</strong> with our new-store review code a few days ago.</p>
<p>If you've had a chance to try it, we'd be grateful for your honest review, good or bad. It takes two minutes.</p>
<p><a href="${esc(link)}" style="display:inline-block;background:#14130F;color:#F6F2EA;padding:12px 20px;border-radius:999px;text-decoration:none;font-family:Arial,sans-serif">Write my review</a></p>
<p style="font-family:Arial,sans-serif;font-size:13px;color:#5d574c">Your review will be shown with the note "${esc(FREE_COPY_LABEL)}". If something in the file looks wrong, reply to this email and we will fix it.</p>
<p style="font-family:Arial,sans-serif;font-size:12px;color:#8a8273">${esc(FOOTER)}</p></div>`;
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json", "Idempotency-Key": `review-reminder/${order.id}` },
    body: JSON.stringify({ from: env.ORDERS_FROM || "Oak & Scroll <orders@oakandscroll.com>", to: [order.email], reply_to: "hello@oakandscroll.com",
      subject: `Quick favour: your review of the ${name}`, html, text, tags: [{ name: "type", value: "review_reminder" }] }),
  });
  if (!res.ok) console.error("review reminder failed", res.status, await res.text().catch(() => ""));
  return res.ok;
}

/* ---------------------------------------------------------------- admin page */

export function adminPage() {
  return new Response(ADMIN_HTML, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store",
    "x-robots-tag": "noindex", "content-security-policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" } });
}

const ADMIN_HTML = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reviews · Oak &amp; Scroll admin</title><meta name="robots" content="noindex">
<style>
body{font:15px/1.5 -apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#F6F2EA;color:#14130F;margin:0;padding:24px}
main{max-width:920px;margin:auto}h1{font:400 28px Georgia,serif;margin:0 0 4px}.muted{color:#6b6458}
.rule{background:#fff;border:1px solid #d9d1c2;border-radius:8px;padding:12px 14px;margin:14px 0;font-size:14px}
.tabs button,.act button{font:inherit;border:1px solid #14130F;background:#fff;border-radius:999px;padding:5px 12px;cursor:pointer;margin:0 6px 6px 0}
.tabs button[aria-pressed=true]{background:#14130F;color:#F6F2EA}
.card{background:#fff;border:1px solid #d9d1c2;border-radius:8px;padding:14px 16px;margin:12px 0}
.stars{color:#9a6b2f;letter-spacing:2px}.tag{display:inline-block;font-size:12px;border-radius:999px;padding:1px 8px;margin-right:6px;border:1px solid #d9d1c2}
.tag.free{background:#f3ead8}.tag.ver{background:#e4ecdf}.tag.bad{background:#f6dcd6}.meta{font-size:13px;color:#6b6458}
.act .approve{background:#3f5d3a;color:#fff;border-color:#3f5d3a}.act .reject{border-color:#8a2f22;color:#8a2f22}
input{font:inherit;padding:8px;border:1px solid #bfb6a5;border-radius:6px;width:min(420px,100%)}
</style></head><body><main>
<h1>Reviews</h1><p class="muted">Approve reviews before they appear on the site. Every review here came from a signed link in an order email.</p>
<div class="rule"><strong>Moderation rule.</strong> Reject only for content: spam, offensive language, personal information, or nothing about the product. Do not reject a review because it is negative or low-rated; hiding honest negative reviews is unlawful review suppression (US FTC rule; Canada's Competition Act). Free-copy reviews always show their disclosure on the site.</div>
<div id="login"><p><label>Admin token<br><input id="tok" type="password" autocomplete="current-password"></label> <button id="go" class="tabs">Open</button></p></div>
<div id="app" hidden>
<div class="tabs"><button data-f="pending" aria-pressed="true">Pending</button><button data-f="approved">Approved</button><button data-f="rejected">Rejected</button><button data-f="all">All</button> <span id="sum" class="muted"></span></div>
<div id="list"></div></div>
<script>
(function(){var T="",F="pending",ALL=[];
var $=function(s){return document.querySelector(s)};
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})}
function api(p,o){o=o||{};o.headers=Object.assign({"Authorization":"Bearer "+T,"Content-Type":"application/json"},o.headers||{});return fetch(p,o).then(function(r){if(r.status===401)throw new Error("auth");return r.json()})}
function load(){api("/api/admin/reviews").then(function(d){ALL=d.reviews||[];$("#login").hidden=true;$("#app").hidden=false;render()}).catch(function(){alertBox("That token did not work.")})}
function alertBox(m){$("#login").insertAdjacentHTML("beforeend","<p class=muted>"+esc(m)+"</p>")}
function money(v,c){return v==null?"":(v/100).toFixed(2)+" "+String(c||"").toUpperCase()}
function render(){var rows=ALL.filter(function(r){return F==="all"||r.status===F});
$("#sum").textContent=ALL.filter(function(r){return r.status==="pending"}).length+" pending · "+ALL.length+" total";
$("#list").innerHTML=rows.length?rows.map(function(r){
 var tags=(r.verified?'<span class="tag ver">Verified '+(r.free_copy?"owner":"buyer")+"</span>":'<span class="tag">Not verified</span>')+(r.free_copy?'<span class="tag free">Free review copy</span>':"")+(r.order_status!=="paid"?'<span class="tag bad">Order '+esc(r.order_status)+"</span>":"");
 return '<div class="card"><div><span class="stars">'+"★★★★★".slice(0,r.rating)+"☆☆☆☆☆".slice(0,5-r.rating)+"</span> <strong>"+esc(r.title||"(no title)")+"</strong></div>"+
 "<p>"+esc(r.body).replace(/\\n/g,"<br>")+"</p>"+
 '<div class="meta">'+tags+" "+esc(r.name)+(r.location?", "+esc(r.location):"")+" · "+esc(r.product)+(r.slug.endsWith("-canada")?" (Canada)":"")+" · "+esc(r.created_at.slice(0,16).replace("T"," "))+"</div>"+
 '<div class="meta">Order: '+esc(r.order_email||"no email")+" · paid "+esc((r.order_paid_at||"").slice(0,10))+" · "+esc(money(r.order_total,r.order_currency))+(r.promo_code?" · code "+esc(r.promo_code):"")+" · status <strong>"+esc(r.status)+"</strong>"+(r.reject_reason?" ("+esc(r.reject_reason)+")":"")+"</div>"+
 '<div class="act" style="margin-top:8px">'+(r.status!=="approved"?'<button class="approve" data-a="approve" data-id="'+r.id+'">Approve</button>':"")+(r.status!=="rejected"?'<button class="reject" data-a="reject" data-id="'+r.id+'">Reject…</button>':"")+
 (r.verified?'<button data-a="unverify" data-id="'+r.id+'">Remove verified</button>':'<button data-a="verify" data-id="'+r.id+'">Mark verified</button>')+'<button data-a="delete" data-id="'+r.id+'">Delete</button></div></div>'}).join(""):'<p class="muted">Nothing here.</p>'}
document.addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;
 if(b.id==="go"){T=$("#tok").value.trim();if(T)load();return}
 if(b.dataset.f){F=b.dataset.f;document.querySelectorAll("[data-f]").forEach(function(x){x.setAttribute("aria-pressed",x===b)});render();return}
 if(b.dataset.a){var a=b.dataset.a,note="";
  if(a==="reject"){note=prompt("Reason (content only: spam, offensive, personal info, not about the product):");if(note===null)return}
  if(a==="delete"&&!confirm("Delete this review for good?"))return;
  api("/api/admin/reviews/"+b.dataset.id,{method:"POST",body:JSON.stringify({action:a,note:note})}).then(load)}});
$("#tok").addEventListener("keydown",function(e){if(e.key==="Enter"){T=e.target.value.trim();if(T)load()}});
})();
</script></main></body></html>`;
