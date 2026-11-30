/* Coast RH static dashboard. Data: window.DATA, built from results/ by dashboard/build.py.
 * Refinement panel: dashboard/screen.js, checked against src/coastrh/posthoc.py in tests/test_dashboard.py. */
(function () {
  "use strict";
  var D = window.DATA, A = D.arcs, H = D.headline, S = window.CoastScreen;
  var NS = "http://www.w3.org/2000/svg", OFF = 0.5, CAL = A.dates.indexOf(A.calibration_day);
  var BAND = { 1: "L1", 2: "L2", 5: "L5" };

  function $(s) { return document.querySelector(s); }
  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (text != null) n.textContent = text;
    return n;
  }
  function sv(tag, attrs, text) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (text != null) n.textContent = text;
    return n;
  }
  function m3(v) { return Number(v).toFixed(3); }
  function src() {
    var seen = [];
    Array.prototype.forEach.call(arguments, function (it) {
      var s = typeof it === "string" ? it : it.source + " → " + it.path;
      if (seen.indexOf(s) < 0) seen.push(s);
    });
    var d = el("div", { class: "src" });
    d.appendChild(document.createTextNode("Source: "));
    seen.forEach(function (s, i) { if (i) d.appendChild(document.createTextNode("; ")); d.appendChild(el("code", null, s)); });
    return d;
  }
  function svg(box, W, H, label) {
    var s = sv("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": label });
    box.textContent = "";
    box.appendChild(s);
    return s;
  }
  function tipFor(box) {
    var t = el("div", { class: "tip", role: "status" });
    box.appendChild(t);
    return function (x, y, text, W) {
      if (text == null) { t.classList.remove("on"); return; }
      var k = box.querySelector("svg").getBoundingClientRect().width / W;
      t.textContent = text;
      t.style.left = Math.min(Math.max(14 + x * k, 110), box.clientWidth - 110) + "px";
      t.style.top = 14 + y * k + "px";
      t.classList.add("on");
    };
  }
  function ticks(lo, hi, step) { var o = []; for (var v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) o.push(+v.toFixed(6)); return o; }
  function yAxis(s, ys, vals, x0, x1, fmt) {
    vals.forEach(function (v) {
      s.appendChild(sv("line", { x1: x0, x2: x1, y1: ys(v), y2: ys(v), class: "grid" }));
      s.appendChild(sv("text", { x: x0 - 8, y: ys(v) + 4, "text-anchor": "end" }, fmt ? fmt(v) : v + " m"));
    });
  }
  var EV = [];
  for (var i = 0; i < A.t.length; i++) if (A.d[i] !== CAL) EV.push(i);
  function err(i) { return A.pred[i] - A.truth[i]; }

  // per-day stats
  var DAYS = A.dates.map(function (d, k) {
    var idx = []; for (var i = 0; i < A.t.length; i++) if (A.d[i] === k) idx.push(i);
    var se = 0; idx.forEach(function (i) { se += err(i) * err(i); });
    return { date: d, idx: idx, rmse: Math.sqrt(se / idx.length) };
  });
  var EVDAYS = DAYS.filter(function (x, k) { return k !== CAL; });

  // ---------------------------------------------------------------- lede and facts
  var ci = H.ci.value;
  $("#lede").innerHTML = "";
  $("#lede").append(
    "Over " + H.days.value + " days, water levels from " + H.n.value.toLocaleString("en-US") +
    " reflected-signal arcs tracked NOAA's measured tide to ", el("strong", null, m3(H.rmse.value) + " m RMSE"),
    " (95% day-block interval " + m3(ci[0]) + " to " + m3(ci[1]) + " m). One vertical offset was set on a separate day, " +
    A.calibration_day + ", and then left alone.");
  [["RMSE", m3(H.rmse.value) + " m"], ["Bias, GPS minus NOAA", m3(H.bias.value) + " m"],
   ["Correlation", m3(H.corr.value)], ["Every 30 s instead of 15 s", m3(H.rmse30.value) + " m"]].forEach(function (f) {
    var d = el("div"); d.appendChild(el("dt", null, f[0])); d.appendChild(el("dd", null, f[1])); $("#facts").appendChild(d);
  });
  $("#facts-src").appendChild(src(H.rmse, H.ci, H.bias, H.corr, H.rmse30));

  // ---------------------------------------------------------------- hero tide chart (27 days)
  (function hero() {
    var box = $("#tide"), W = 1080, Ht = 330, m = { l: 46, r: 10, t: 12, b: 30 };
    var s = svg(box, W, Ht, "Water level over the 27 evaluation days: NOAA gauge as a filled area, GPS arcs as dots");
    var lo = -2.6, hi = 2.2, n = EVDAYS.length;
    var x = function (d, t) { return m.l + (d + t / 86400) / n * (W - m.l - m.r); };
    var y = function (v) { return m.t + (hi - v) / (hi - lo) * (Ht - m.t - m.b); };
    yAxis(s, y, ticks(lo, hi, 1), m.l, W - m.r);
    var area = "", line = "";
    EVDAYS.forEach(function (day, k) {
      var idx = day.idx.slice().sort(function (a, b) { return A.t[a] - A.t[b]; });
      var pts = idx.map(function (i) { return x(k, A.t[i]).toFixed(1) + " " + y(A.truth[i]).toFixed(1); });
      line += "M" + pts.join("L");
      area += "M" + x(k, A.t[idx[0]]).toFixed(1) + " " + y(lo) + "L" + pts.join("L") + "L" + x(k, A.t[idx[idx.length - 1]]).toFixed(1) + " " + y(lo) + "Z";
    });
    s.appendChild(sv("path", { d: area, fill: "var(--shoal)" }));
    s.appendChild(sv("path", { d: line, fill: "none", stroke: "var(--ink)", "stroke-width": 1 }));
    [0, 7, 14, 21, 26].forEach(function (k) {
      var lab = new Date(EVDAYS[k].date + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
      s.appendChild(sv("text", { x: x(k, 43200), y: Ht - 8, "text-anchor": "middle" }, lab));
    });
    var tip = tipFor(box);
    EVDAYS.forEach(function (day, k) {
      day.idx.forEach(function (i) {
        var off = Math.abs(err(i)) > OFF, cx = x(k, A.t[i]), cy = y(A.pred[i]);
        var c = sv("circle", off ? { cx: cx, cy: cy, r: 3.6, fill: "none", stroke: "var(--magenta)", "stroke-width": 1.8 }
                                 : { cx: cx, cy: cy, r: 1.9, fill: "var(--depth)", "fill-opacity": 0.75 });
        if (off) {
          c.addEventListener("mouseenter", function () { tip(cx, cy, day.date + " " + BAND[A.f[i]] + ": GPS " + m3(A.pred[i]) + " m, NOAA " + m3(A.truth[i]) + " m", W); });
          c.addEventListener("mouseleave", function () { tip(); });
        }
        s.appendChild(c);
      });
    });
  })();

  // ---------------------------------------------------------------- day strip
  var current = EVDAYS.reduce(function (a, b) { return b.rmse > a.rmse ? b : a; });
  (function strip() {
    var lo = Math.min.apply(null, EVDAYS.map(function (d) { return d.rmse; })), hi = Math.max.apply(null, EVDAYS.map(function (d) { return d.rmse; }));
    var shade = function (v) { var u = (v - lo) / (hi - lo); return "color-mix(in srgb, var(--deep) " + Math.round(8 + 92 * u) + "%, #eef4f7)"; };
    EVDAYS.forEach(function (d) {
      var b = el("button", { type: "button", "aria-pressed": d === current ? "true" : "false", title: d.date + ": RMSE " + m3(d.rmse) + " m",
        "aria-label": d.date + ", RMSE " + m3(d.rmse) + " m" });
      b.style.background = shade(d.rmse);
      b.addEventListener("click", function () { current = d; document.querySelectorAll("#strip button").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); }); drawDay(); document.getElementById("day").scrollIntoView(); });
      $("#strip").appendChild(b);
    });
    $("#strip-scale").append(el("span", null, "lightest " + m3(lo) + " m"), el("span", null, "darkest " + m3(hi) + " m"));
  })();

  // ---------------------------------------------------------------- one day
  var band = "all";
  document.querySelectorAll("#bands button").forEach(function (b) {
    b.addEventListener("click", function () {
      band = b.dataset.f;
      document.querySelectorAll("#bands button").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      drawDay();
    });
  });
  function drawDay() {
    var idx = current.idx.filter(function (i) { return band === "all" || A.f[i] === +band; }).sort(function (a, b) { return A.t[a] - A.t[b]; });
    var all = current.idx.slice().sort(function (a, b) { return A.t[a] - A.t[b]; });
    $("#day-label").textContent = new Date(current.date + "T00:00:00Z").toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
    var se = 0, sb = 0; idx.forEach(function (i) { se += err(i) * err(i); sb += err(i); });
    var st = $("#day-stats"); st.textContent = "";
    [["Arcs", idx.length], ["RMSE", idx.length ? m3(Math.sqrt(se / idx.length)) + " m" : "n/a"], ["Bias", idx.length ? m3(sb / idx.length) + " m" : "n/a"]].forEach(function (p) {
      var sp = el("span"); sp.append(p[0] + " "); sp.appendChild(el("b", null, String(p[1]))); st.appendChild(sp);
    });
    var box = $("#daychart"), W = 1080, Ht = 380, m = { l: 46, r: 10, t: 12, b: 34 }, split = 270;
    var s = svg(box, W, Ht, "Water level on " + current.date + ": NOAA and GPS arcs, with residuals below");
    var vals = all.map(function (i) { return A.truth[i]; }).concat(idx.map(function (i) { return A.pred[i]; }));
    var lo = Math.floor(Math.min.apply(null, vals) * 2) / 2 - 0.25, hi = Math.ceil(Math.max.apply(null, vals) * 2) / 2 + 0.25;
    var x = function (t) { return m.l + t / 86400 * (W - m.l - m.r); };
    var y = function (v) { return m.t + (hi - v) / (hi - lo) * (split - m.t - 10); };
    var rlo = -0.8, rhi = 0.8, yr = function (v) { return split + 22 + (rhi - Math.max(rlo, Math.min(rhi, v))) / (rhi - rlo) * (Ht - split - 22 - m.b); };
    yAxis(s, y, ticks(lo, hi, 0.5), m.l, W - m.r);
    [-0.5, 0, 0.5].forEach(function (v) {
      s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: yr(v), y2: yr(v), class: v ? "grid" : "axis" }));
      s.appendChild(sv("text", { x: m.l - 8, y: yr(v) + 4, "text-anchor": "end" }, (v > 0 ? "+" : "") + v));
    });
    s.appendChild(sv("text", { x: m.l, y: split + 14 }, "GPS minus NOAA (m, clipped at ±0.8)"));
    [0, 3, 6, 9, 12, 15, 18, 21, 24].forEach(function (h) { s.appendChild(sv("text", { x: x(h * 3600), y: Ht - 10, "text-anchor": "middle" }, h + ":00")); });
    s.appendChild(sv("path", { d: "M" + all.map(function (i) { return x(A.t[i]).toFixed(1) + " " + y(A.truth[i]).toFixed(1); }).join("L"), fill: "none", stroke: "var(--ink)", "stroke-width": 1.6 }));
    var tip = tipFor(box);
    idx.forEach(function (i) {
      var off = Math.abs(err(i)) > OFF, cx = x(A.t[i]), cy = y(A.pred[i]);
      var g = sv("g", { tabindex: "0", "aria-label": BAND[A.f[i]] + " arc at " + (A.t[i] / 3600).toFixed(2) + " h: GPS " + m3(A.pred[i]) + " m, NOAA " + m3(A.truth[i]) + " m" });
      g.appendChild(sv("circle", { cx: cx, cy: cy, r: 9, fill: "transparent" }));
      g.appendChild(sv("circle", off ? { cx: cx, cy: cy, r: 4.5, fill: "none", stroke: "var(--magenta)", "stroke-width": 2 } : { cx: cx, cy: cy, r: 4, fill: "var(--depth)", "fill-opacity": 0.85, stroke: "#fff", "stroke-width": 1 }));
      g.appendChild(sv("line", { x1: cx, x2: cx, y1: yr(0), y2: yr(err(i)), stroke: off ? "var(--magenta)" : "var(--depth)", "stroke-width": 2 }));
      var show = function () { tip(cx, cy, BAND[A.f[i]] + ", " + Math.floor(A.t[i] / 3600) + ":" + String(Math.round(A.t[i] % 3600 / 60)).padStart(2, "0") + " UTC. GPS " + m3(A.pred[i]) + " m, NOAA " + m3(A.truth[i]) + " m", W); };
      g.addEventListener("mouseenter", show); g.addEventListener("focus", show);
      g.addEventListener("mouseleave", function () { tip(); }); g.addEventListener("blur", function () { tip(); });
      s.appendChild(g);
    });
  }
  drawDay();

  // ---------------------------------------------------------------- accuracy
  (function accuracy() {
    var e = EV.map(err), big = e.filter(function (v) { return Math.abs(v) > OFF; }).length;
    var mx = EV.reduce(function (a, i) { return Math.abs(err(i)) > Math.abs(err(a)) ? i : a; });
    $("#acc-text").textContent = "Half of the arcs are within " + m3(S.median(e.map(Math.abs))) + " m of the gauge. " + big +
      " of " + e.length.toLocaleString("en-US") + " are more than " + OFF + " m off; the worst, on " + A.dates[A.d[mx]] + " (" + BAND[A.f[mx]] + "), is " +
      m3(Math.abs(err(mx))) + " m off and stays in the score, as do all the others.";
    var box = $("#scatter"), W = 520, Ht = 420, m = { l: 50, r: 12, t: 12, b: 44 }, lo = -2.8, hi = 2.6;
    var s = svg(box, W, Ht, "GPS water level against NOAA water level for every evaluation arc");
    var x = function (v) { return m.l + (v - lo) / (hi - lo) * (W - m.l - m.r); }, y = function (v) { return m.t + (hi - v) / (hi - lo) * (Ht - m.t - m.b); };
    ticks(lo, hi, 1).forEach(function (v) {
      s.appendChild(sv("line", { x1: x(v), x2: x(v), y1: m.t, y2: Ht - m.b, class: "grid" }));
      s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: "grid" }));
      s.appendChild(sv("text", { x: x(v), y: Ht - m.b + 16, "text-anchor": "middle" }, v));
      s.appendChild(sv("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, v));
    });
    s.appendChild(sv("line", { x1: x(lo), y1: y(lo), x2: x(hi), y2: y(hi), stroke: "var(--ink)", "stroke-width": 1 }));
    EV.forEach(function (i) {
      var off = Math.abs(err(i)) > OFF, yy = Math.max(lo, Math.min(hi, A.pred[i]));
      s.appendChild(sv("circle", off ? { cx: x(A.truth[i]), cy: y(yy), r: 3.2, fill: "none", stroke: "var(--magenta)", "stroke-width": 1.5 } : { cx: x(A.truth[i]), cy: y(yy), r: 1.8, fill: "var(--depth)", "fill-opacity": 0.45 }));
    });
    s.appendChild(sv("text", { x: (m.l + W - m.r) / 2, y: Ht - 6, "text-anchor": "middle" }, "NOAA water level (m)"));
    s.appendChild(sv("text", { transform: "translate(14 " + (Ht / 2) + ") rotate(-90)", "text-anchor": "middle" }, "GPS water level (m)"));
    // histogram on a log count scale
    box = $("#hist"); W = 520;
    s = svg(box, W, Ht, "Distribution of GPS minus NOAA, counts on a log scale");
    var bw = 0.05, bins = {};
    e.forEach(function (v) { var k = Math.floor(v / bw); bins[k] = (bins[k] || 0) + 1; });
    var keys = Object.keys(bins).map(Number), kmin = Math.min.apply(null, keys), kmax = Math.max.apply(null, keys);
    var xl = kmin * bw, xh = (kmax + 1) * bw, cmax = Math.max.apply(null, keys.map(function (k) { return bins[k]; }));
    var xh_ = function (v) { return m.l + (v - xl) / (xh - xl) * (W - m.l - m.r); };
    var yl = function (c) { return Ht - m.b - Math.log10(c + 1) / Math.log10(cmax + 1) * (Ht - m.t - m.b); };
    [1, 10, 100, 1000].forEach(function (c) { if (c <= cmax) { s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: yl(c), y2: yl(c), class: "grid" })); s.appendChild(sv("text", { x: m.l - 8, y: yl(c) + 4, "text-anchor": "end" }, c)); } });
    keys.forEach(function (k) {
      var x0 = xh_(k * bw), x1 = xh_((k + 1) * bw), off = Math.abs((k + 0.5) * bw) > OFF;
      var r = sv("rect", { x: x0 + 0.5, y: yl(bins[k]), width: Math.max(1, x1 - x0 - 1), height: Ht - m.b - yl(bins[k]), fill: off ? "var(--magenta)" : "var(--depth)" });
      r.appendChild(sv("title", null, (k * bw).toFixed(2) + " to " + ((k + 1) * bw).toFixed(2) + " m: " + bins[k] + " arcs"));
      s.appendChild(r);
    });
    ticks(Math.ceil(xl), Math.floor(xh), 0.5).forEach(function (v) { s.appendChild(sv("text", { x: xh_(v), y: Ht - m.b + 16, "text-anchor": "middle" }, (v > 0 ? "+" : "") + v)); });
    s.appendChild(sv("line", { x1: xh_(0), x2: xh_(0), y1: m.t, y2: Ht - m.b, stroke: "var(--ink)" }));
    s.appendChild(sv("text", { x: (m.l + W - m.r) / 2, y: Ht - 6, "text-anchor": "middle" }, "GPS minus NOAA (m), arcs per 5 cm"));
    // bands
    var t = $("#band-table"), B = H.bands.value;
    t.innerHTML = "<thead><tr><th>Band</th><th>Arcs</th><th>RMSE (m)</th><th>MAE (m)</th><th>Bias (m)</th><th>Correlation</th></tr></thead>";
    var tb = el("tbody");
    Object.keys(B).forEach(function (k) {
      var r = el("tr"), v = B[k];
      [k, v.n, m3(v.rmse_m), m3(v.mae_m), m3(v.bias_m), m3(v.correlation)].forEach(function (c, j) { r.appendChild(el("td", j === 4 && Math.abs(v.bias_m) > 0.05 ? { class: "neg" } : null, String(c))); });
      tb.appendChild(r);
    });
    t.appendChild(tb);
    $("#band-src").appendChild(src(H.bands, D.arcs.source));
  })();

  // ---------------------------------------------------------------- pipeline funnel
  (function funnel() {
    var q = D.qc.value, steps = [], left = q.tracks;
    steps.push(["Satellite track segments, all bands", left]);
    [["too_short", "At least 20 samples inside the sea-facing sector"], ["span", "At least 6 degrees of elevation"], ["duration", "At most one hour long"],
     ["spectral_qc", "Clear spectral peak away from the search edges: accepted"]].forEach(function (s) {
      left -= q[s[0]]; steps.push([s[1], left]);
    });
    steps.forEach(function (s) {
      var li = el("li"); li.appendChild(el("span", null, s[0]));
      var bar = el("div", { class: "bar" }), fill = el("i"); fill.style.width = (100 * s[1] / q.tracks) + "%"; bar.appendChild(fill);
      li.appendChild(bar); li.appendChild(el("b", null, s[1].toLocaleString("en-US"))); $("#funnel").appendChild(li);
    });
    $("#funnel-src").appendChild(src(D.qc));
  })();

  // ---------------------------------------------------------------- checks
  (function checks() {
    var C = D.checks, n = C.native.value, g = C.geometry.value;
    var rows = [["This pipeline, frozen", H.rmse.value, H.n.value], ["Adjacent-day orbits", g.padded.rmse, g.padded.n],
      ["Plus transmit time and Earth rotation", g.padded_lighttime_rotation.rmse, g.padded_lighttime_rotation.n],
      ["gnssrefl " + n.version + ", raw to result", n.rmse, n.n]];
    var box = $("#check-chart"), W = 520, Ht = 260, m = { l: 210, r: 60, t: 10, b: 30 };
    var s = svg(box, W, Ht, "RMSE of four implementations against NOAA");
    var xmax = 0.2, x = function (v) { return m.l + v / xmax * (W - m.l - m.r); }, row = (Ht - m.t - m.b) / rows.length;
    [0, 0.05, 0.1, 0.15, 0.2].forEach(function (v) { s.appendChild(sv("line", { x1: x(v), x2: x(v), y1: m.t, y2: Ht - m.b, class: "grid" })); s.appendChild(sv("text", { x: x(v), y: Ht - 10, "text-anchor": "middle" }, v)); });
    rows.forEach(function (r, i) {
      var yc = m.t + row * (i + 0.5);
      s.appendChild(sv("text", { x: m.l - 10, y: yc + 4, "text-anchor": "end", fill: "var(--ink)" }, r[0]));
      s.appendChild(sv("rect", { x: x(0), y: yc - 9, width: x(r[1]) - x(0), height: 18, rx: 2, fill: i === 3 ? "var(--ink-2)" : "var(--depth)" }));
      s.appendChild(sv("text", { x: x(r[1]) + 6, y: yc + 4 }, m3(r[1]) + " m"));
    });
    var p = C.parser.value, sp = C.spectral.value;
    $("#check-table").innerHTML = "<thead><tr><th>Check</th><th>Result</th></tr></thead>";
    var tb = el("tbody");
    [["RINEX values vs georinex " + p.version, p.fields.toLocaleString("en-US") + " fields, " + (p.max_diff === 0 && p.missing === 0 ? "all identical" : "differences found")],
     ["Spectral peak vs gnssrefl, same " + sp.n + " arcs", "largest difference " + (sp.max * 1000).toFixed(1) + " mm"],
     ["gnssrefl full run, arcs matched", n.matched.toLocaleString("en-US") + " of " + n.n.toLocaleString("en-US")],
     ["Matched reflector heights, median difference", (n.med * 1000).toFixed(0) + " mm (95%: " + (n.p95 * 1000).toFixed(0) + " mm)"],
     ["Accepted arcs, this pipeline vs gnssrefl", H.n.value.toLocaleString("en-US") + " vs " + n.n.toLocaleString("en-US")]].forEach(function (r) {
      var tr = el("tr"); tr.appendChild(el("td", null, r[0])); tr.appendChild(el("td", null, r[1])); tb.appendChild(tr);
    });
    $("#check-table").appendChild(tb);
    $("#check-src").appendChild(src(C.native, C.geometry, C.parser, C.spectral));
  })();

  // ---------------------------------------------------------------- refinements
  (function refine() {
    var P = D.posthoc.params, BK = D.posthoc.by_k.value;
    $("#k").value = P.main_k;
    function run() {
      var k = +$("#k").value, on = $("#screen-on").checked;
      $("#k-val").textContent = k.toFixed(1);
      $("#k").disabled = !on;
      var r = S.evaluate(A, { perBand: $("#perband").checked, k: on ? k : null }, P);
      var ro = $("#readout"); ro.textContent = "";
      [["RMSE", m3(r.rmse) + " m"], ["Arcs kept", r.n.toLocaleString("en-US") + " of " + EV.length.toLocaleString("en-US")], ["Largest error", m3(r.max) + " m"], ["Bias", m3(r.bias) + " m"]].forEach(function (p) {
        var d = el("div"); d.appendChild(el("span", null, p[0])); d.appendChild(el("b", null, p[1])); ro.appendChild(d);
      });
      draw(on ? k : null);
    }
    function draw(cur) {
      var keys = Object.keys(BK).sort(function (a, b) { return +a - +b; }), ks = keys.map(Number);
      var get = function (k) { return BK[keys[ks.indexOf(k)]]; };
      var box = $("#k-chart"), W = 1080, Ht = 240, m = { l: 56, r: 20, t: 14, b: 34 };
      var s = svg(box, W, Ht, "RMSE after robust screening as a function of k, pooled offset");
      var x = function (k) { return m.l + (k - 2) / 3 * (W - m.l - m.r); };
      var vals = ks.map(function (k) { return get(k).rmse_m; }).concat([H.rmse.value]);
      var lo = Math.floor(Math.min.apply(null, vals) * 50) / 50 - 0.01, hi = Math.ceil(Math.max.apply(null, vals) * 50) / 50;
      var y = function (v) { return m.t + (hi - v) / (hi - lo) * (Ht - m.t - m.b); };
      yAxis(s, y, ticks(lo, hi, 0.01), m.l, W - m.r, function (v) { return v.toFixed(2) + " m"; });
      s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: y(H.rmse.value), y2: y(H.rmse.value), stroke: "var(--ink)", "stroke-dasharray": "5 4" }));
      s.appendChild(sv("text", { x: W - m.r, y: y(H.rmse.value) - 6, "text-anchor": "end", fill: "var(--ink)" }, "frozen, no screening"));
      s.appendChild(sv("polyline", { points: ks.map(function (k) { return x(k) + "," + y(get(k).rmse_m); }).join(" "), fill: "none", stroke: "var(--depth)", "stroke-width": 2 }));
      ks.forEach(function (k) {
        var c = sv("circle", { cx: x(k), cy: y(get(k).rmse_m), r: cur === k ? 7 : 4.5, fill: cur === k ? "var(--magenta)" : "var(--depth)", stroke: "#fff", "stroke-width": 2 });
        c.appendChild(sv("title", null, "k = " + k + ": RMSE " + m3(get(k).rmse_m) + " m, " + get(k).n + " arcs, largest error " + m3(get(k).max_abs_error_m) + " m"));
        s.appendChild(c);
        s.appendChild(sv("text", { x: x(k), y: Ht - 10, "text-anchor": "middle" }, "k = " + k));
      });
    }
    ["#k", "#perband", "#screen-on"].forEach(function (id) { $(id).addEventListener("input", run); });
    $("#refine-note").textContent = "Screening drops an arc that departs from the median of the other GPS arcs within " + (P.window / 3600) +
      " hour by more than k scaled median absolute deviations (at least " + (P.floor * 100) + " cm). The curve uses the pooled offset; the numbers above follow the boxes you tick.";
    $("#refine-note").after(src(D.posthoc.by_k, D.posthoc.perfreq, D.posthoc.combined));
    run();
  })();

  // ---------------------------------------------------------------- limits
  D.limits.forEach(function (p) { $("#limits-text").appendChild(el("p", null, p)); });
})();
