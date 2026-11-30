/* Port of coastrh.posthoc (frequency_offsets, screen_mask) and of the metrics, for the static page.
 * tests/test_dashboard.py runs it in Node and compares it with the Python code. */
(function (root) {
  "use strict";
  function median(a) {
    var s = a.slice().sort(function (x, y) { return x - y; }), n = s.length;
    return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
  }
  function frequencyOffsets(A) {
    var cal = A.dates.indexOf(A.calibration_day), sums = {}, counts = {};
    for (var i = 0; i < A.t.length; i++) {
      if (A.d[i] !== cal) continue;
      var f = A.f[i];
      sums[f] = (sums[f] || 0) + A.truth[i] + A.rh[i];
      counts[f] = (counts[f] || 0) + 1;
    }
    var out = {};
    Object.keys(sums).forEach(function (f) { out[f] = sums[f] / counts[f]; });
    return out;
  }
  function screenMask(t, p, k, P) {
    var keep = [];
    for (var i = 0; i < t.length; i++) {
      var nb = [];
      for (var j = 0; j < t.length; j++) if (j !== i && Math.abs(t[j] - t[i]) <= P.window) nb.push(p[j]);
      if (nb.length < P.min_neighbours) { keep.push(true); continue; }
      var med = median(nb), mad = 1.4826 * median(nb.map(function (v) { return Math.abs(v - med); }));
      keep.push(Math.abs(p[i] - med) <= k * Math.max(mad, P.floor));
    }
    return keep;
  }
  /* rows of the evaluation days with the chosen offsets and screening; returns indices kept */
  function evaluate(A, opts, P) {
    var cal = A.dates.indexOf(A.calibration_day), offs = opts.perBand ? frequencyOffsets(A) : null;
    var pred = A.pred.map(function (v, i) { return offs ? -A.rh[i] + offs[A.f[i]] : v; });
    var keep = [];
    for (var d = 0; d < A.dates.length; d++) {
      if (d === cal) continue;
      var idx = [];
      for (var i = 0; i < A.t.length; i++) if (A.d[i] === d) idx.push(i);
      if (opts.k == null) { keep = keep.concat(idx); continue; }
      var m = screenMask(idx.map(function (i) { return A.t[i]; }), idx.map(function (i) { return pred[i]; }), opts.k, P);
      idx.forEach(function (i, j) { if (m[j]) keep.push(i); });
    }
    var se = 0, mx = 0, sb = 0;
    keep.forEach(function (i) { var e = pred[i] - A.truth[i]; se += e * e; sb += e; mx = Math.max(mx, Math.abs(e)); });
    return { kept: keep, pred: pred, n: keep.length, rmse: Math.sqrt(se / keep.length), bias: sb / keep.length, max: mx };
  }
  var api = { median: median, frequencyOffsets: frequencyOffsets, screenMask: screenMask, evaluate: evaluate };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.CoastScreen = api;
})(this);
