/* Oak & Scroll — generated preview art.
   Draws an archetype-specific spreadsheet dashboard as SVG, seeded by slug so every
   template gets its own example numbers. Runs in the browser (window.OSArt) and in
   Node (require) so scripts/sync_catalog.py can inline the same art into static pages.
   All numbers are illustrative example data and are labelled as such. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.OSArt = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var C = {
    ink: "#14130F", paper: "#F6F2EA", paper2: "#EDE7DA", sheet: "#FBF9F4", oak: "#6B4E2E",
    oakL: "#C9A57A", moss: "#3F5B45", clay: "#A8502F", muted: "#5E584D", line: "#DCD5C7", grid: "#ECE6DA"
  };
  var SANS = "Inter Tight, Inter, system-ui, sans-serif";
  var SERIF = "Instrument Serif, Iowan Old Style, Georgia, serif";

  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rng(seed) { return function () { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function comma(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function money(n) { return (n < 0 ? "−$" : "$") + comma(Math.abs(n)); }
  function kmoney(n) { if (n >= 1e6) return "$" + (n / 1e6).toFixed(2).replace(/0$/, "") + "M"; return n >= 10000 ? "$" + (n / 1000).toFixed(n >= 100000 ? 0 : 1).replace(/\.0$/, "") + "k" : money(n); }
  function round(n, step) { return Math.round(n / step) * step; }
  function clip(s, n) { s = String(s); return s.length > n ? s.slice(0, n - 1) + "…" : s; }
  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  function t(x, y, s, o) {
    o = o || {};
    return '<text x="' + x + '" y="' + y + '"' + (o.anchor ? ' text-anchor="' + o.anchor + '"' : "") +
      ' font-family="' + (o.serif ? SERIF : SANS) + '" font-size="' + (o.size || 13) + '"' +
      (o.weight ? ' font-weight="' + o.weight + '"' : "") + (o.ls ? ' letter-spacing="' + o.ls + '"' : "") +
      ' fill="' + (o.fill || C.ink) + '"' + (o.op ? ' fill-opacity="' + o.op + '"' : "") + ">" + esc(s) + "</text>";
  }
  function r(x, y, w, h, fill, o) {
    o = o || {};
    return '<rect x="' + x + '" y="' + y + '" width="' + Math.max(0, w) + '" height="' + Math.max(0, h) + '"' +
      (o.rx != null ? ' rx="' + o.rx + '"' : "") + ' fill="' + fill + '"' + (o.op != null ? ' fill-opacity="' + o.op + '"' : "") +
      (o.stroke ? ' stroke="' + o.stroke + '"' : "") + "/>";
  }
  function ln(x1, y1, x2, y2, stroke, o) {
    o = o || {};
    return '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + stroke + '"' +
      (o.w ? ' stroke-width="' + o.w + '"' : "") + (o.dash ? ' stroke-dasharray="' + o.dash + '"' : "") + "/>";
  }
  function head(x, y, s, o) { o = o || {}; o.size = o.size || 10.5; o.ls = 1.3; o.fill = o.fill || C.muted; o.weight = 600; return t(x, y, s.toUpperCase(), o); }

  /* ---------- default label sets per archetype (overridden by item.cats) ---------- */
  var LABELS = {
    budget: ["Housing", "Groceries", "Transport", "Utilities", "Debt payments", "Savings", "Dining out", "Personal"],
    tracker: ["Groceries", "Fuel", "Dining out", "Utilities", "Pharmacy", "Subscriptions", "Household", "Gifts"],
    savings_goal: ["Emergency fund", "Car repairs", "Vacation", "Holidays", "Home maintenance", "Annual fees"],
    event_budget: ["Venue", "Catering", "Photography", "Attire", "Flowers", "Music", "Decor", "Transport"],
    investment: ["Canadian equity", "US equity", "International", "Bonds", "Cash"],
    net_worth: ["Cash", "Investments", "Retirement", "Home equity"],
    business_side: ["Sales", "Fees", "Materials", "Shipping"]
  };
  var PAYEES = ["Grocer", "Hydro", "Transit pass", "Pharmacy", "Hardware", "Café", "Streaming", "Bookshop", "Fuel", "Market", "Insurance", "Phone"];

  /* ---------- frame ---------- */
  function frame(item, kpis, body, R, opts) {
    var name = clip(item.name || "Template", 40);
    var region = item.region === "CA" ? "CAD" : item.region === "US" ? "USD" : "";
    var sheets = (item.sheets || []).slice(0, 6);
    if (!sheets.length) sheets = ["Start Here", "Setup", "Dashboard"];
    var active = sheets.indexOf("Dashboard");
    if (active < 0) active = Math.min(sheets.length - 1, opts.activeTab != null ? opts.activeTab : 2);
    var s = "";
    s += r(0, 0, 800, 600, C.paper2);
    s += r(28, 26, 744, 548, C.sheet, { rx: 12, stroke: C.line });
    // column letters + faint grid: reads as a spreadsheet
    var cols = "ABCDEFGHIJKL", cx = 28, cw = 62;
    s += r(29, 27, 742, 22, "#F3EEE4", { rx: 11 });
    s += ln(29, 49, 771, 49, C.line);
    for (var i = 0; i < 12; i++) {
      s += t(cx + cw / 2 + 4, 42, cols[i], { size: 10, fill: "#9A9385", anchor: "middle" });
      if (i) s += ln(cx, 27, cx, 49, C.line);
      cx += cw;
    }
    // title row
    s += t(56, 92, name, { serif: true, size: 30 });
    s += head(56, 114, opts.subtitle || "Dashboard · example figures");
    if (region) s += r(702, 74, 46, 22, C.paper, { rx: 11, stroke: C.line }) + t(725, 89, region, { size: 11, weight: 600, fill: C.muted, anchor: "middle" });
    s += ln(56, 128, 744, 128, C.ink);
    // KPI tiles
    var kw = (688 - 2 * 16) / 3;
    kpis.forEach(function (k, j) {
      var x = 56 + j * (kw + 16);
      s += r(x, 140, kw, 74, k.shade ? C.paper2 : "#F7F3EB", { rx: 8 });
      s += head(x + 14, 162, k.label, { size: 10 });
      s += t(x + 14, 199, k.value, { serif: true, size: 32, fill: k.color || C.ink });
      if (k.note) s += t(x + kw - 14, 199, k.note, { size: 11, fill: k.noteColor || C.muted, anchor: "end", weight: 500 });
    });
    s += body;
    // sheet tabs
    var tx = 56;
    s += ln(28, 536, 772, 536, C.line);
    sheets.forEach(function (sh, k) {
      var label = clip(sh, 16), w = Math.round(24 + label.length * 6.6);
      if (tx + w > 744) return;
      var on = k === active;
      s += r(tx, 536, w, 24, on ? "#FFFFFF" : "transparent", { rx: 0, stroke: on ? C.line : null });
      if (on) s += r(tx, 557, w, 3, C.oak);
      s += t(tx + w / 2, 552, label, { size: 11, fill: on ? C.ink : C.muted, anchor: "middle", weight: on ? 600 : 400 });
      tx += w + 4;
    });
    return s;
  }

  /* ---------- 1. budget bars ---------- */
  function budget(item, R) {
    var cats = pickLabels(item, "budget", 7, R);
    var income = round(3800 + R() * 5200, 50);
    var weights = cats.map(function (c, i) { return (i === 0 ? 3.2 : 0.6 + R() * 1.4); });
    var sum = weights.reduce(function (a, b) { return a + b; }, 0);
    var planned = weights.map(function (w) { return round(income * w / sum, 10); });
    planned[0] += income - planned.reduce(function (a, b) { return a + b; }, 0);
    var actual = planned.map(function (p) { return round(p * (0.78 + R() * 0.32), 5); });
    var spent = actual.reduce(function (a, b) { return a + b; }, 0);
    var b = "";
    b += head(56, 248, "Category") + head(250, 248, "Planned vs actual") + head(612, 248, "Planned", { anchor: "end" }) + head(744, 248, "Actual", { anchor: "end" });
    b += ln(56, 258, 744, 258, C.line);
    var max = Math.max.apply(null, planned.concat(actual));
    cats.forEach(function (c, i) {
      var y = 270 + i * 37, over = actual[i] > planned[i];
      if (i % 2 === 1) b += r(48, y - 4, 704, 37, "#F6F1E7");
      b += t(56, y + 18, clip(c, 20), { size: 14, fill: C.ink });
      var pw = 300 * planned[i] / max, aw = 300 * actual[i] / max;
      b += r(250, y + 6, pw, 14, C.oakL, { rx: 7, op: 0.45 });
      b += r(250, y + 9, aw, 8, over ? C.clay : C.oak, { rx: 4 });
      b += t(612, y + 18, money(planned[i]), { size: 14, anchor: "end", fill: C.muted });
      b += t(744, y + 18, money(actual[i]), { size: 14, anchor: "end", weight: 500, fill: over ? C.clay : C.ink });
    });
    return frame(item, [
      { label: "Income", value: money(income), shade: true },
      { label: "Spent so far", value: money(spent), note: Math.round(100 * spent / income) + "%" },
      { label: "Left to assign", value: "$0", color: C.moss, note: "balanced", noteColor: C.moss }
    ], b, R, {});
  }

  /* ---------- 2. debt payoff curve ---------- */
  function debt(item, R) {
    var total = round(6000 + R() * 34000, 100);
    var budgetM = round(total / (18 + R() * 30), 25);
    var X0 = 96, X1 = 740, Y0 = 250, Y1 = 500;
    function curve(rate, bend) {
      var pts = [], months = 0, bal = total;
      while (bal > 0 && months < 120) { bal = bal * (1 + rate / 12) - budgetM; months++; pts.push(Math.max(0, bal)); }
      return { pts: pts, months: months, bend: bend };
    }
    var aval = curve(0.12 + R() * 0.05), snow = curve(0.15 + R() * 0.05);
    var M = Math.max(aval.months, snow.months);
    function path(c) {
      var d = "M" + X0 + " " + Y0;
      c.pts.forEach(function (v, i) { d += " L" + (X0 + (X1 - X0) * (i + 1) / M).toFixed(1) + " " + (Y0 + (Y1 - Y0) * (1 - v / total)).toFixed(1); });
      return d;
    }
    var b = "";
    for (var g = 0; g <= 4; g++) {
      var y = Y0 + (Y1 - Y0) * g / 4;
      b += ln(X0, y, X1, y, C.grid);
      b += t(X0 - 10, y + 4, kmoney(total * (1 - g / 4)), { size: 11, anchor: "end", fill: C.muted });
    }
    b += ln(X0, Y1, X1, Y1, C.ink);
    for (var m = 0; m <= M; m += Math.max(6, Math.ceil(M / 6 / 6) * 6)) b += t(X0 + (X1 - X0) * m / M, Y1 + 20, "M" + m, { size: 11, anchor: "middle", fill: C.muted });
    var ap = path(aval);
    b += '<path d="' + ap + " L" + (X0 + (X1 - X0) * aval.months / M).toFixed(1) + " " + Y1 + " L" + X0 + " " + Y1 + ' Z" fill="' + C.oakL + '" fill-opacity=".22"/>';
    b += '<path d="' + path(snow) + '" fill="none" stroke="' + C.muted + '" stroke-width="2" stroke-dasharray="6 5"/>';
    b += '<path d="' + ap + '" fill="none" stroke="' + C.oak + '" stroke-width="3"/>';
    var ax = X0 + (X1 - X0) * aval.months / M;
    b += '<circle cx="' + ax.toFixed(1) + '" cy="' + Y1 + '" r="6" fill="' + C.moss + '"/>';
    b += t(ax - 10, Y1 - 14, "Debt-free · month " + aval.months, { size: 12, anchor: "end", weight: 600, fill: C.moss });
    b += r(470, 244, 14, 4, C.oak) + t(490, 250, "Avalanche", { size: 12, fill: C.ink });
    b += ln(574, 246, 590, 246, C.muted, { w: 2, dash: "4 3" }) + t(596, 250, "Snowball", { size: 12, fill: C.muted });
    var saved = Math.round((snow.months - aval.months) * budgetM * 0.35 + total * 0.03);
    var now = 2027 * 12 + Math.floor(R() * 12) + aval.months, date = MONTHS[now % 12] + " " + Math.floor(now / 12);
    return frame(item, [
      { label: "Total owed", value: money(total), shade: true },
      { label: "Debt-free by", value: date, color: C.moss },
      { label: "Interest saved", value: money(saved), note: "avalanche", noteColor: C.oak }
    ], b, R, {});
  }

  /* ---------- 3. net worth stacked area ---------- */
  function netWorth(item, R) {
    var cls = pickLabels(item, "net_worth", 4, R);
    var tones = [C.oak, C.oakL, C.moss, "#8C7A5B"];
    var N = 12, X0 = 96, X1 = 740, Y0 = 252, Y1 = 496;
    var base = cls.map(function (c, i) { return (i === 0 ? 8000 : 20000) + R() * 60000; });
    var series = cls.map(function (c, i) {
      var v = base[i], g = 0.004 + R() * 0.018, out = [];
      for (var k = 0; k < N; k++) { v *= 1 + g + (R() - 0.45) * 0.02; out.push(v); }
      return out;
    });
    var tops = [], max = 0;
    for (var k = 0; k < N; k++) { var acc = 0; series.forEach(function (sr) { acc += sr[k]; }); max = Math.max(max, acc); }
    max *= 1.08;
    var debtS = []; var dv = max * (0.22 + R() * 0.12);
    for (k = 0; k < N; k++) { dv *= 0.985; debtS.push(dv); }
    var b = "";
    for (var g = 0; g <= 4; g++) {
      var y = Y0 + (Y1 - Y0) * g / 4;
      b += ln(X0, y, X1, y, C.grid) + t(X0 - 10, y + 4, kmoney(max * (1 - g / 4)), { size: 11, anchor: "end", fill: C.muted });
    }
    var X = function (k) { return (X0 + (X1 - X0) * k / (N - 1)).toFixed(1); };
    var Y = function (v) { return (Y1 - (Y1 - Y0) * v / max).toFixed(1); };
    var lower = new Array(N).fill(0);
    series.forEach(function (sr, i) {
      var upper = lower.map(function (l, k) { return l + sr[k]; });
      var d = "M" + X(0) + " " + Y(upper[0]);
      for (k = 1; k < N; k++) d += " L" + X(k) + " " + Y(upper[k]);
      for (k = N - 1; k >= 0; k--) d += " L" + X(k) + " " + Y(lower[k]);
      b += '<path d="' + d + ' Z" fill="' + tones[i % 4] + '" fill-opacity="' + (0.85 - i * 0.12).toFixed(2) + '"/>';
      lower = upper;
    });
    var d2 = "M" + X(0) + " " + Y(debtS[0]);
    for (k = 1; k < N; k++) d2 += " L" + X(k) + " " + Y(debtS[k]);
    b += '<path d="' + d2 + '" fill="none" stroke="' + C.clay + '" stroke-width="2.5" stroke-dasharray="7 5"/>';
    b += ln(X0, Y1, X1, Y1, C.ink);
    for (k = 0; k < N; k += 2) b += t(+X(k), Y1 + 20, MONTHS[k], { size: 11, anchor: "middle", fill: C.muted });
    var lx = 300;
    cls.forEach(function (c, i) { b += r(lx, 240, 10, 10, tones[i % 4], { rx: 2 }) + t(lx + 16, 249, clip(c, 14), { size: 11.5, fill: C.muted }); lx += 30 + Math.min(14, c.length) * 6.4; });
    b += ln(lx, 245, lx + 16, 245, C.clay, { w: 2.5 }) + t(lx + 22, 249, "Debts", { size: 11.5, fill: C.clay });
    var assets = lower[N - 1], liab = debtS[N - 1];
    return frame(item, [
      { label: "Assets", value: kmoney(assets), shade: true },
      { label: "Liabilities", value: kmoney(liab), color: C.clay },
      { label: "Net worth", value: kmoney(assets - liab), color: C.moss, note: "+" + (2 + Math.floor(R() * 9)) + "% YTD", noteColor: C.moss }
    ], b, R, {});
  }

  /* ---------- 4. sinking-fund progress bars ---------- */
  function savings(item, R) {
    var goals = pickLabels(item, "savings_goal", 6, R);
    var targets = goals.map(function () { return round(400 + R() * 5600, 50); });
    var pct = goals.map(function () { return 0.15 + R() * 0.85; });
    var saved = targets.map(function (tg, i) { return round(tg * pct[i], 5); });
    var b = head(56, 248, "Fund") + head(300, 248, "Progress") + head(744, 248, "Saved / target", { anchor: "end" });
    b += ln(56, 258, 744, 258, C.line);
    goals.forEach(function (g, i) {
      var y = 270 + i * 43, done = pct[i] > 0.97;
      b += t(56, y + 19, clip(g, 22), { size: 14.5 });
      b += t(56, y + 35, "Due " + MONTHS[Math.floor(R() * 12)], { size: 10.5, fill: C.muted });
      b += r(300, y + 10, 300, 14, C.paper2, { rx: 7 });
      b += r(300, y + 10, 300 * Math.min(1, pct[i]), 14, done ? C.moss : C.oak, { rx: 7, op: done ? 1 : 0.85 });
      b += t(300 + Math.max(36, 300 * Math.min(1, pct[i])) - 8, y + 21, Math.round(pct[i] * 100) + "%", { size: 10.5, anchor: "end", fill: "#FBF9F4", weight: 600 });
      b += t(744, y + 22, money(saved[i]) + " / " + money(targets[i]), { size: 13.5, anchor: "end", fill: done ? C.moss : C.ink, weight: 500 });
    });
    var S = saved.reduce(function (a, b2) { return a + b2; }, 0), T = targets.reduce(function (a, b2) { return a + b2; }, 0);
    return frame(item, [
      { label: "Saved", value: money(S), color: C.moss, shade: true },
      { label: "Target", value: money(T), note: Math.round(100 * S / T) + "%" },
      { label: "Set aside monthly", value: money(round(T / 12, 5)) }
    ], b, R, {});
  }

  /* ---------- 5. amortization table + curve ---------- */
  function amort(item, R) {
    var P = round(15000 + R() * 485000, 1000), rate = 0.035 + R() * 0.045, years = [5, 10, 15, 20, 25, 30][Math.floor(R() * 6)];
    if (P > 150000 && years < 15) years = 25;
    var n = years * 12, i = rate / 12, pay = P * i / (1 - Math.pow(1 + i, -n));
    var b = "", X0 = 96, X1 = 384, Y0 = 256, Y1 = 496;
    b += head(56, 244, "Balance over " + years + " years");
    for (var g = 0; g <= 4; g++) { var y = Y0 + (Y1 - Y0) * g / 4; b += ln(X0, y, X1, y, C.grid) + t(X0 - 8, y + 4, kmoney(P * (1 - g / 4)), { size: 10.5, anchor: "end", fill: C.muted }); }
    var d = "M" + X0 + " " + Y0, bal = P, rows = [], totI = 0;
    for (var k = 1; k <= n; k++) {
      var intr = bal * i, prin = pay - intr; bal -= prin; totI += intr;
      if (k <= 5) rows.push([k, pay, intr, prin, bal]);
      if (k % 6 === 0 || k === n) d += " L" + (X0 + (X1 - X0) * k / n).toFixed(1) + " " + (Y1 - (Y1 - Y0) * Math.max(0, bal) / P).toFixed(1);
    }
    b += '<path d="' + d + " L" + X1 + " " + Y1 + " L" + X0 + " " + Y1 + ' Z" fill="' + C.oakL + '" fill-opacity=".25"/>';
    b += '<path d="' + d + '" fill="none" stroke="' + C.oak + '" stroke-width="3"/>';
    b += ln(X0, Y1, X1, Y1, C.ink) + t(X0, Y1 + 20, "Year 0", { size: 10.5, fill: C.muted }) + t(X1, Y1 + 20, "Year " + years, { size: 10.5, fill: C.muted, anchor: "end" });
    // table
    var tx = [420, 508, 590, 668, 744];
    ["#", "Payment", "Interest", "Principal", "Balance"].forEach(function (h, j) { b += head(tx[j], 244, h, { anchor: j ? "end" : "start", size: 10 }); });
    b += ln(420, 254, 744, 254, C.ink);
    rows.forEach(function (rw, j) {
      var y = 278 + j * 40;
      if (j % 2 === 0) b += r(414, y - 18, 336, 40, "#F6F1E7");
      b += t(420, y + 6, String(rw[0]), { size: 13, fill: C.muted });
      b += t(508, y + 6, money(rw[1]), { size: 13, anchor: "end" });
      b += t(590, y + 6, money(rw[2]), { size: 13, anchor: "end", fill: C.clay });
      b += t(668, y + 6, money(rw[3]), { size: 13, anchor: "end", fill: C.moss });
      b += t(744, y + 6, money(rw[4]), { size: 13, anchor: "end", weight: 500 });
    });
    b += t(744, 488, "… " + n + " payments", { size: 11, anchor: "end", fill: C.muted });
    return frame(item, [
      { label: "Monthly payment", value: money(pay), shade: true },
      { label: "Rate", value: (rate * 100).toFixed(2) + "%", note: years + " yrs" },
      { label: "Total interest", value: kmoney(totI), color: C.clay }
    ], b, R, { subtitle: "Schedule · example figures" });
  }

  /* ---------- 5b. take-home pay waterfall ---------- */
  function paycheck(item, R) {
    var gross = round(3200 + R() * 6800, 10), ca = item.region === "CA";
    var parts = ca ? [["Federal tax", 0.11 + R() * 0.05], ["Provincial tax", 0.05 + R() * 0.04], ["CPP", 0.0595], ["EI", 0.0164], ["Pension / benefits", 0.02 + R() * 0.04]]
                   : [["Federal tax", 0.10 + R() * 0.06], ["State tax", 0.03 + R() * 0.04], ["Social Security", 0.062], ["Medicare", 0.0145], ["401(k) / benefits", 0.03 + R() * 0.05]];
    var b = head(56, 248, "From gross to take-home, per pay"), X0 = 220, W = 400, y = 266, left = gross;
    b += t(56, y + 18, "Gross pay", { size: 14, weight: 500 }) + r(X0, y + 4, W, 20, C.ink, { rx: 4 }) + t(744, y + 18, money(gross), { size: 14, anchor: "end", weight: 500 });
    parts.forEach(function (p, j) {
      var amt = round(gross * p[1], 1), yy = y + 36 * (j + 1);
      var x = X0 + W * (left - amt) / gross;
      b += t(56, yy + 18, p[0], { size: 14, fill: C.muted });
      b += r(x, yy + 6, W * amt / gross, 16, C.clay, { rx: 3, op: 0.8 });
      b += ln(x, yy - 12, x, yy + 22, C.line, { dash: "2 3" });
      b += t(744, yy + 18, "−" + money(amt), { size: 14, anchor: "end", fill: C.clay });
      left -= amt;
    });
    var yN = y + 36 * (parts.length + 1);
    b += ln(56, yN - 2, 744, yN - 2, C.ink);
    b += t(56, yN + 20, "Take-home", { size: 14, weight: 600, fill: C.moss }) + r(X0, yN + 6, W * left / gross, 20, C.moss, { rx: 4 }) + t(744, yN + 20, money(left), { size: 15, anchor: "end", weight: 600, fill: C.moss });
    return frame(item, [
      { label: "Gross per pay", value: money(gross), shade: true },
      { label: "Deductions", value: money(gross - left), color: C.clay, note: Math.round(100 * (gross - left) / gross) + "%" },
      { label: "Take-home", value: money(left), color: C.moss }
    ], b, R, { subtitle: "Calculator · example figures" });
  }

  /* ---------- 5c. growth projection (compound / FIRE / drawdown / room) ---------- */
  function growth(item, R) {
    var start = round(5000 + R() * 95000, 500), add = round(150 + R() * 1350, 25), rate = 0.04 + R() * 0.04, years = 20 + Math.floor(R() * 16);
    var X0 = 96, X1 = 744, Y0 = 256, Y1 = 492, vals = [], contrib = [], v = start, c = start;
    for (var y = 0; y <= years; y++) { vals.push(v); contrib.push(c); v = v * (1 + rate) + add * 12; c += add * 12; }
    var max = vals[years] * 1.05, b = "";
    for (var g = 0; g <= 4; g++) { var yy = Y0 + (Y1 - Y0) * g / 4; b += ln(X0, yy, X1, yy, C.grid) + t(X0 - 10, yy + 4, kmoney(max * (1 - g / 4)), { size: 11, anchor: "end", fill: C.muted }); }
    var bw = (X1 - X0) / (years + 1) - 3;
    for (y = 0; y <= years; y++) {
      var x = X0 + (X1 - X0) * y / (years + 1) + 1.5;
      var hV = (Y1 - Y0) * vals[y] / max, hC = (Y1 - Y0) * contrib[y] / max;
      b += r(x, Y1 - hV, bw, hV - hC, C.oak, { op: 0.9 });
      b += r(x, Y1 - hC, bw, hC, C.oakL, { op: 0.55 });
    }
    b += ln(X0, Y1, X1, Y1, C.ink);
    for (y = 0; y <= years; y += 5) b += t(X0 + (X1 - X0) * (y + 0.5) / (years + 1), Y1 + 20, "Yr " + y, { size: 11, anchor: "middle", fill: C.muted });
    b += r(96, 240, 10, 10, C.oakL, { rx: 2, op: 0.55 }) + t(112, 249, "Contributions", { size: 11.5, fill: C.muted });
    b += r(214, 240, 10, 10, C.oak, { rx: 2 }) + t(230, 249, "Growth", { size: 11.5, fill: C.muted });
    return frame(item, [
      { label: "Starting balance", value: kmoney(start), shade: true },
      { label: "Monthly", value: money(add), note: (rate * 100).toFixed(1) + "% / yr" },
      { label: "In " + years + " years", value: kmoney(vals[years]), color: C.moss }
    ], b, R, { subtitle: "Projection · example figures" });
  }

  /* ---------- 6. tracker ledger ---------- */
  function tracker(item, R) {
    var cats = pickLabels(item, "tracker", 8, R);
    var b = "", cols = [56, 128, 300, 560, 650, 744];
    ["Date", "Payee", "Category", "Amount", "", "Balance"].forEach(function (h, j) { if (h) b += head(cols[j], 248, h, { anchor: j >= 3 ? "end" : "start" }); });
    b += ln(56, 258, 744, 258, C.ink);
    var bal = round(1800 + R() * 4200, 1), mon = Math.floor(R() * 12), day = 1, tot = 0, counts = {};
    for (var i = 0; i < 7; i++) {
      var y = 264 + i * 36, amt = round(8 + R() * 240, 0.01), cat = cats[Math.floor(R() * cats.length)];
      day += 1 + Math.floor(R() * 4); bal -= amt; tot += amt; counts[cat] = (counts[cat] || 0) + amt;
      if (i % 2 === 0) b += r(48, y, 704, 36, "#F6F1E7");
      b += t(56, y + 23, MONTHS[mon] + " " + day, { size: 13.5, fill: C.muted });
      b += t(128, y + 23, PAYEES[Math.floor(R() * PAYEES.length)], { size: 13.5 });
      var cw = 22 + Math.min(20, cat.length) * 6.6;
      b += r(300, y + 8, cw, 20, C.paper2, { rx: 10 }) + t(300 + cw / 2, y + 22, clip(cat, 20), { size: 11.5, anchor: "middle", fill: C.oak, weight: 500 });
      b += t(560, y + 23, "−" + "$" + amt.toFixed(2), { size: 13.5, anchor: "end", fill: C.clay });
      b += t(744, y + 23, "$" + comma(Math.floor(bal)) + "." + String(Math.round((bal % 1) * 100)).padStart(2, "0"), { size: 13.5, anchor: "end", weight: 500 });
    }
    b += ln(56, 518, 744, 518, C.line);
    var top = Object.keys(counts).sort(function (a, c) { return counts[c] - counts[a]; })[0];
    return frame(item, [
      { label: "Spent this month", value: money(tot * 4.3), shade: true },
      { label: "Entries", value: String(18 + Math.floor(R() * 40)) },
      { label: "Top category", value: clip(top, 13), color: C.oak }
    ], b, R, { subtitle: "Log · example entries" });
  }

  /* ---------- 7. event budget ---------- */
  function event(item, R) {
    var items = pickLabels(item, "event_budget", 8, R);
    var budgetT = round(2500 + R() * 37500, 100), b = "", spentT = 0;
    var ws = items.map(function (x, i) { return i === 0 ? 3 : 0.5 + R(); }), sw = ws.reduce(function (a, c) { return a + c; }, 0);
    items.forEach(function (it, i) {
      var col = i % 2, row = Math.floor(i / 2), x = 56 + col * 352, y = 236 + row * 72;
      var bud = round(budgetT * ws[i] / sw, 10), p = R() < 0.25 ? 1.05 + R() * 0.1 : R() * 1, sp = round(bud * p, 5); spentT += sp;
      var st = p >= 1 ? (p > 1.02 ? "Over" : "Paid") : p > 0.3 ? "Deposit" : "Quote";
      var stc = st === "Over" ? C.clay : st === "Paid" ? C.moss : C.oak;
      b += r(x, y, 336, 62, "#F7F3EB", { rx: 8 });
      b += t(x + 14, y + 24, clip(it, 22), { size: 14.5 });
      b += r(x + 336 - 14 - 64, y + 10, 64, 20, "#FBF9F4", { rx: 10, stroke: C.line }) + t(x + 336 - 14 - 32, y + 24, st, { size: 11, anchor: "middle", fill: stc, weight: 600 });
      b += r(x + 14, y + 38, 200, 8, C.paper2, { rx: 4 }) + r(x + 14, y + 38, 200 * Math.min(1, p), 8, stc, { rx: 4 });
      b += t(x + 322, y + 47, money(sp) + " of " + money(bud), { size: 12, anchor: "end", fill: C.muted });
    });
    return frame(item, [
      { label: "Budget", value: money(budgetT), shade: true },
      { label: "Committed", value: money(spentT), note: Math.round(100 * spentT / budgetT) + "%" },
      { label: "Days to go", value: String(20 + Math.floor(R() * 200)), color: C.oak }
    ], b, R, { subtitle: "Event plan · example figures" });
  }

  /* ---------- 8. investment allocation donut ---------- */
  function invest(item, R) {
    var cls = pickLabels(item, "investment", 5, R);
    var tones = [C.oak, C.moss, C.oakL, "#8C7A5B", C.ink];
    var w = cls.map(function () { return 0.4 + R(); }), s = w.reduce(function (a, c) { return a + c; }, 0);
    var pct = w.map(function (x) { return x / s; });
    var total = round(25000 + R() * 475000, 100);
    var cx = 190, cy = 384, rad = 100, circ = 2 * Math.PI * rad, off = 0, b = "";
    b += '<circle cx="' + cx + '" cy="' + cy + '" r="' + rad + '" fill="none" stroke="' + C.paper2 + '" stroke-width="36"/>';
    pct.forEach(function (p, i) {
      var len = p * circ;
      b += '<circle cx="' + cx + '" cy="' + cy + '" r="' + rad + '" fill="none" stroke="' + tones[i] + '" stroke-width="36" stroke-dasharray="' + (len - 2).toFixed(1) + " " + (circ - len + 2).toFixed(1) + '" stroke-dashoffset="' + (-off + circ / 4).toFixed(1) + '"/>';
      off += len;
    });
    b += t(cx, cy - 2, kmoney(total), { serif: true, size: 30, anchor: "middle" }) + t(cx, cy + 20, "PORTFOLIO", { size: 10, anchor: "middle", fill: C.muted, ls: 1.3, weight: 600 });
    var X = 340;
    b += head(X, 252, "Holding") + head(560, 252, "Target", { anchor: "end" }) + head(650, 252, "Actual", { anchor: "end" }) + head(744, 252, "Drift", { anchor: "end" });
    b += ln(X, 262, 744, 262, C.ink);
    pct.forEach(function (p, i) {
      var y = 274 + i * 44, tgt = Math.round(p * 20 + (R() - 0.5) * 2) * 5, act = Math.round(p * 1000) / 10, dr = act - tgt;
      b += r(X, y + 10, 12, 12, tones[i], { rx: 3 }) + t(X + 22, y + 21, clip(cls[i], 20), { size: 14 });
      b += t(560, y + 21, tgt + "%", { size: 14, anchor: "end", fill: C.muted });
      b += t(650, y + 21, act.toFixed(1) + "%", { size: 14, anchor: "end", weight: 500 });
      b += t(744, y + 21, (dr > 0 ? "+" : dr < 0 ? "−" : "") + Math.abs(dr).toFixed(1), { size: 14, anchor: "end", fill: Math.abs(dr) > 3 ? C.clay : C.moss });
      b += ln(X, y + 34, 744, y + 34, C.grid);
    });
    return frame(item, [
      { label: "Market value", value: kmoney(total), shade: true },
      { label: "Annual income", value: money(total * (0.018 + R() * 0.025)), color: C.moss },
      { label: "Holdings", value: String(6 + Math.floor(R() * 24)) }
    ], b, R, { subtitle: "Allocation · example figures" });
  }

  /* ---------- 9. planner calendar ---------- */
  function planner(item, R) {
    var mon = Math.floor(R() * 12), first = Math.floor(R() * 7), days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mon];
    var b = t(56, 252, MONTHS[mon] + " " + (2027), { serif: true, size: 22 });
    var X0 = 56, cw = 688 / 7, Y0 = 262, ch = 50;
    ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].forEach(function (d, j) { b += head(X0 + j * cw + 8, Y0 + 14, d, { size: 9.5 }); });
    var bills = {}, nb = 5 + Math.floor(R() * 4), tot = 0, paid = 0;
    var names = ["Rent", "Hydro", "Phone", "Car loan", "Insurance", "Internet", "Card", "Gym", "Water", "Daycare"];
    for (var k = 0; k < nb; k++) { var dd = 1 + Math.floor(R() * Math.min(days, 33 - first)); bills[dd] = [names[k % names.length], round(30 + R() * (k === 0 ? 2200 : 380), 5)]; }
    var today = 8 + Math.floor(R() * 12);
    for (var c = 0; c < 35; c++) {
      var day = c - first + 1, col = c % 7, row = Math.floor(c / 7), x = X0 + col * cw, y = Y0 + 22 + row * ch;
      b += r(x + 1, y + 1, cw - 2, ch - 2, day === today ? "#FFFFFF" : (col === 0 || col === 6) ? "#F3EEE4" : "#F8F4EC", { rx: 4, stroke: day === today ? C.oak : null });
      if (day >= 1 && day <= days) {
        b += t(x + 8, y + 16, String(day), { size: 11, fill: day === today ? C.oak : C.muted, weight: day === today ? 600 : 400 });
        if (bills[day]) {
          var isPaid = day < today; tot += bills[day][1]; if (isPaid) paid += bills[day][1];
          b += r(x + 5, y + 24, cw - 10, 20, isPaid ? C.moss : C.oak, { rx: 4, op: isPaid ? 0.9 : 0.85 });
          b += t(x + 10, y + 38, clip(bills[day][0], 9) + " " + money(bills[day][1]), { size: 9.5, fill: "#FBF9F4", weight: 500 });
        }
      }
    }
    return frame(item, [
      { label: "Due this month", value: money(tot), shade: true },
      { label: "Paid", value: money(paid), color: C.moss, note: Math.round(100 * paid / Math.max(1, tot)) + "%" },
      { label: "Still to pay", value: money(tot - paid), color: C.oak }
    ], b, R, { subtitle: "Calendar · example figures" });
  }

  /* ---------- 10. side business: revenue vs expenses ---------- */
  function business(item, R) {
    var X0 = 96, X1 = 744, Y0 = 258, Y1 = 494, rev = [], exp = [], max = 0, b = "";
    var base = 800 + R() * 5200;
    for (var k = 0; k < 12; k++) { var v = base * (0.7 + R() * 0.7) * (1 + k * 0.03); rev.push(v); exp.push(v * (0.35 + R() * 0.25)); max = Math.max(max, v); }
    max *= 1.1;
    for (var g = 0; g <= 4; g++) { var y = Y0 + (Y1 - Y0) * g / 4; b += ln(X0, y, X1, y, C.grid) + t(X0 - 10, y + 4, kmoney(max * (1 - g / 4)), { size: 11, anchor: "end", fill: C.muted }); }
    var gw = (X1 - X0) / 12, pts = "";
    for (k = 0; k < 12; k++) {
      var x = X0 + k * gw + 8, bw = (gw - 20) / 2;
      var hr = (Y1 - Y0) * rev[k] / max, he = (Y1 - Y0) * exp[k] / max;
      b += r(x, Y1 - hr, bw, hr, C.oak, { rx: 2 }) + r(x + bw + 3, Y1 - he, bw, he, C.oakL, { rx: 2, op: 0.7 });
      pts += (k ? " L" : "M") + (x + bw).toFixed(1) + " " + (Y1 - (Y1 - Y0) * (rev[k] - exp[k]) / max).toFixed(1);
      b += t(x + bw, Y1 + 20, MONTHS[k].charAt(0), { size: 11, anchor: "middle", fill: C.muted });
    }
    b += '<path d="' + pts + '" fill="none" stroke="' + C.moss + '" stroke-width="2.5"/>';
    b += ln(X0, Y1, X1, Y1, C.ink);
    b += r(96, 240, 10, 10, C.oak, { rx: 2 }) + t(112, 249, "Revenue", { size: 11.5, fill: C.muted }) + r(186, 240, 10, 10, C.oakL, { rx: 2, op: 0.7 }) + t(202, 249, "Expenses", { size: 11.5, fill: C.muted }) +
      ln(276, 245, 292, 245, C.moss, { w: 2.5 }) + t(298, 249, "Profit", { size: 11.5, fill: C.muted });
    var R0 = rev.reduce(function (a, c) { return a + c; }, 0), E0 = exp.reduce(function (a, c) { return a + c; }, 0), taxRate = 0.2 + R() * 0.1;
    return frame(item, [
      { label: "Revenue, year", value: kmoney(R0), shade: true },
      { label: "Profit", value: kmoney(R0 - E0), color: C.moss },
      { label: "Set aside for tax", value: kmoney((R0 - E0) * taxRate), color: C.oak, note: Math.round(taxRate * 100) + "%" }
    ], b, R, {});
  }

  function pickLabels(item, key, n, R) {
    var src = (item.cats && item.cats.length ? item.cats : LABELS[key] || LABELS.budget).slice();
    if (src.length > n) {
      // keep the first (usually the biggest line), then a seeded selection in original order
      var keep = [0], idx = src.map(function (_, i) { return i; }).slice(1);
      while (keep.length < n && idx.length) keep.push(idx.splice(Math.floor(R() * idx.length), 1)[0]);
      keep.sort(function (a, b) { return a - b; });
      src = keep.map(function (i) { return src[i]; });
    }
    return src;
  }

  var CALC = { paycheck: paycheck, compound_growth: growth, fire: growth, retirement_drawdown: growth, tax_room: growth, savings_rate: growth,
               amortization: amort, loan_compare: amort, rent_vs_buy: amort };
  var BY_ARCH = { budget: budget, debt: debt, net_worth: netWorth, savings_goal: savings, calculator: amort, tracker: tracker,
                  event_budget: event, investment: invest, planner: planner, business_side: business };

  function layoutFor(item) {
    if (item.archetype === "calculator" && item.v && CALC[item.v]) return CALC[item.v];
    return BY_ARCH[item.archetype] || budget;
  }

  function svg(item, opts) {
    opts = opts || {};
    var R = rng(hash(item.slug || item.name || "x"));
    var body = layoutFor(item)(item, R);
    var label = opts.label || ("Illustrated dashboard for " + (item.name || "this template") + ", with example figures");
    var a11y = opts.decorative ? ' aria-hidden="true" focusable="false"' : ' role="img" aria-label="' + esc(label) + '"';
    return '<svg viewBox="0 0 800 600" xmlns="http://www.w3.org/2000/svg"' + a11y + ' preserveAspectRatio="xMidYMid slice">' + body + "</svg>";
  }

  return { svg: svg, layouts: Object.keys(BY_ARCH).concat(Object.keys(CALC)) };
});
