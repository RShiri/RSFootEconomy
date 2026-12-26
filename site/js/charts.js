/* Charts. Bars are HTML, scatters are SVG drawn at the width they are shown at. Axes stay left to right in Hebrew. */
(function () {
"use strict";
var X = window.X, esc = X.esc, t = X.t;
/* bars from a middle line: spent to the left, received to the right, one scale */
X.butterfly = function (rows, op) { // op: {max: one scale for two lists, cls, first: heading of the names}; a row may bring its own link and a line under it (more)
  op = op || {}; var mx = op.max || Math.max.apply(null, rows.map(function (r) { return Math.max(r.o.v || 0, r.i.v || 0); }).concat(1));
  var bar = function (f, c) { return '<div class="bar">' + (X.has(f) ? '<i class="' + c + '" style="width:calc((100% - 56px) * ' + (f.v / mx).toFixed(4) + ')"></i><b>' + X.n(f.v) + "</b>" : "") + "</div>"; };
  return '<ul class="bars ' + (op.cls || "") + '"><li class="hd"><span>' + esc(op.first || t("club")) + '</span><div class="two key plotc" dir="ltr"><span><bdi>' + esc(t("spent")) + '</bdi><i class="sw" style="background:var(--out)"></i></span><span><i class="sw" style="background:var(--in)"></i><bdi>' + esc(t("received")) + '</bdi></span></div><span class="end">' + esc(t("net")) + "</span></li>" +
    rows.map(function (r) { return "<li>" + (r.link || X.clubLink(r.id, null, r.sub)) + '<div class="two plotc" dir="ltr">' + bar(r.o, "out") + bar(r.i, "in") + '</div><div class="end">' + X.fig(r.n, { label: (r.name || X.cname(r.id)) + ", " + t("net"), sub: X.disc(r.n) }) + "</div>" + (r.more || "") + "</li>"; }).join("") + "</ul>";
};
X.bars = function (rows) { // {id, f, label, sub: under the name, end: html under the figure}
  var mx = Math.max.apply(null, rows.map(function (r) { return r.f.v || 0; }));
  return '<ul class="bars one">' + rows.map(function (r) { return "<li>" + X.clubLink(r.id, null, r.sub) + '<div class="bar plotc" dir="ltr">' + (X.has(r.f) ? '<i style="width:' + (r.f.v / mx * 100).toFixed(2) + '%"></i>' : "") + '</div><div class="end">' + X.fig(r.f, { label: X.cname(r.id) + ", " + r.label, sub: r.end }) + "</div></li>"; }).join("") + "</ul>";
};
/* scatter: {pts: [{x, y, name, lines: [text], href, img, tag: draw the name}], xlog, ylog: true = ratio scale, "root" = square root scale, which can start at 0, xt, yt, refs: [{m, label}], label, h} */
var SC = [];
X.scatterReset = function () { SC = []; };
X.scatter = function (o) { SC.push(o); return '<div class="chart" data-sc="' + (SC.length - 1) + '" tabindex="0" role="group" aria-roledescription="chart" aria-label="' + esc(o.label + ". " + t("sc_keys")) + '"><div class="cv"></div><div class="tip" aria-live="polite" hidden></div></div>'; };
function ticks(lo, hi, log, max) {
  var r = [], i; if (log === "root") return [0, 5, 20, 50, 100, 200, 300, 400, 600, 800, 1000].filter(function (v) { return v <= hi && !(max < 9 && (v === 5 || v === 300)); }); if (log) { [[1, 2, 5], [1, 3], [1]].some(function (st) { r = []; for (i = -3; i < 5; i++) st.forEach(function (s) { var v = s * Math.pow(10, i); if (v >= lo * .999 && v <= hi * 1.001) r.push(+v.toPrecision(2)); }); return r.length <= max; }); return r; }
  var st = [1, 2, 5, 10, 20, 50, 100].filter(function (s) { return (hi - lo) / s <= max; })[0] || 200; for (i = Math.ceil(lo / st) * st; i <= hi; i += st) r.push(i); return r;
}
function dom(v, log) { var a = Math.min.apply(null, v), b = Math.max.apply(null, v); if (log === "root") return [0, b * 1.12]; if (log) return [a / 1.6, b * 1.5]; return [Math.max(0, a - 3), b + 3]; }
function draw(el) {
  var o = SC[+el.dataset.sc], W = Math.round(el.clientWidth); if (!o || !W || o.w === W) return; o.w = W;
  var H = o.h || (W < 600 ? 380 : 500), L = 48, R = 14, T = 40, B = 50, sm = W < 600, dx = dom(o.pts.map(function (p) { return p.x; }), o.xlog), dy = dom(o.pts.map(function (p) { return p.y; }), o.ylog);
  var f = function (d, log, a, b) { var g = log === "root" ? Math.sqrt : log ? Math.log : Number; return function (v) { return a + (g(v) - g(d[0])) / (g(d[1]) - g(d[0]) || 1) * (b - a); }; }, sx = f(dx, o.xlog, L, W - R), sy = f(dy, o.ylog, H - B, T);
  var s = "<title>" + esc(o.label) + "</title>";
  ticks(dx[0], dx[1], o.xlog, sm ? 6 : 11).forEach(function (v) { s += '<path class="gr" d="M' + sx(v) + " " + T + "V" + (H - B) + '"/><text class="ax" x="' + sx(v) + '" y="' + (H - B + 19) + '" text-anchor="middle">' + v.toLocaleString("en-US") + "</text>"; });
  ticks(dy[0], dy[1], o.ylog, 9).forEach(function (v) { s += '<path class="gr" d="M' + L + " " + sy(v) + "H" + (W - R) + '"/><text class="ax" x="' + (L - 7) + '" y="' + (sy(v) + 4) + '" text-anchor="end">' + v.toLocaleString("en-US") + "</text>"; });
  s += '<text class="at" x="' + (W - R) + '" y="' + (H - 8) + '" text-anchor="end" direction="ltr">' + esc(o.xt) + '</text><text class="at" x="4" y="15" text-anchor="start" direction="ltr">' + esc(o.yt) + "</text>";
  (o.refs || []).forEach(function (r) { // y = m * x, cut to the plot
    var a = Math.max(dx[0], dy[0] / r.m), b = Math.min(dx[1], dy[1] / r.m); if (a >= b) return; var ex = sx(b), ey = sy(b * r.m), top = ey <= T + 1;
    s += '<path class="rf" d="M' + sx(a) + " " + sy(a * r.m) + "L" + ex + " " + ey + '"/>'; o.late = (o.late || "") + '<text class="lb" direction="ltr" x="' + (top ? ex + 8 : W - R - 4) + '" y="' + (top ? T - 5 : ey - 8) + '" text-anchor="end">' + esc(r.label) + "</text>"; });
  o.pts.forEach(function (p) { p.sx = sx(p.x); p.sy = sy(p.y); if (p.lo != null && p.hi != null) { p.x0 = Math.max(L, sx(p.lo)); p.x1 = Math.min(W - R, sx(p.hi)); } var z = sm ? 24 : 32; s += p.img ? '<image href="' + esc(p.img) + '" x="' + (p.sx - z / 2) + '" y="' + (p.sy - z / 2) + '" width="' + z + '" height="' + z + '"/>' : '<circle class="pt" cx="' + p.sx + '" cy="' + p.sy + '" r="5.500"/>'; });
  s += o.late || ""; o.late = ""; var boxes = [];
  o.pts.filter(function (p) { return sm ? p.tag > 1 : p.tag; }).forEach(function (p) { var w = p.name.length * 7.4, a = p.sx + w + 14 > W - R, x0 = a ? p.sx - 10 - w : p.sx + 10, b = [x0, p.sy - 9, x0 + w, p.sy + 9]; if (x0 < L || boxes.some(function (q) { return b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1]; })) return; boxes.push(b); s += '<text class="lb" direction="ltr" x="' + (a ? p.sx - 10 : p.sx + 10) + '" y="' + (p.sy + 4) + '" text-anchor="' + (a ? "end" : "start") + '">' + esc(p.name) + "</text>"; });
  s += '<path class="whisk" pointer-events="none"/><circle class="ring" r="0" fill-opacity=".45" pointer-events="none"/>';
  el.querySelector(".cv").innerHTML = '<svg class="plot" viewBox="0 0 ' + W + " " + H + '" height="' + H + '" aria-hidden="true">' + s + "</svg>"; o.H = H; el.querySelector(".tip").hidden = true;
}
X.drawCharts = function () { document.querySelectorAll("[data-sc]").forEach(draw); };
function show(el, p, stay) {
  var o = SC[+el.dataset.sc], tip = el.querySelector(".tip"), ring = el.querySelector(".ring"); if (!p) { tip.hidden = true; if (ring) { ring.setAttribute("r", 0); el.querySelector(".whisk").setAttribute("d", ""); } o.cur = null; return; }
  o.cur = p; el.querySelector(".whisk").setAttribute("d", p.x0 == null ? "" : "M" + p.x0 + " " + p.sy + "H" + p.x1 + "M" + p.x0 + " " + (p.sy - 6) + "v12M" + p.x1 + " " + (p.sy - 6) + "v12"); ring.setAttribute("cx", p.sx); ring.setAttribute("cy", p.sy); ring.setAttribute("r", p.img ? (o.w < 600 ? 17 : 21) : 9);
  tip.className = "tip" + (stay ? " stay" : ""); tip.innerHTML = "<b>" + X.bdi(p.name) + "</b>" + p.lines.map(function (l) { return "<div>" + l + "</div>"; }).join("") + (stay && p.href ? '<a href="' + esc(p.href) + '">' + esc(t("open")) + "</a>" : ""); tip.hidden = false;
  var w = tip.offsetWidth, h = tip.offsetHeight; tip.style.left = Math.max(0, Math.min(p.sx - w / 2, o.w - w)) + "px"; tip.style.top = (p.sy - h - 16 < 0 ? p.sy + 20 : p.sy - h - 16) + "px";
}
function near(el, e, max) { var o = SC[+el.dataset.sc], b = el.querySelector("svg.plot").getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top, best = null, d = max * max; o.pts.forEach(function (p) { var q = (p.sx - x) * (p.sx - x) + (p.sy - y) * (p.sy - y); if (q < d) { d = q; best = p; } }); return best; }
document.addEventListener("pointermove", function (e) { if (e.pointerType === "touch") return; var el = e.target.closest && e.target.closest("[data-sc]"); if (!el || e.target.closest(".tip")) return; var o = SC[+el.dataset.sc]; if (o.pin) return; show(el, near(el, e, 40)); });
document.addEventListener("pointerout", function (e) { var el = e.target.closest && e.target.closest("[data-sc]"); if (el && !el.contains(e.relatedTarget) && e.pointerType !== "touch") { var o = SC[+el.dataset.sc]; if (o && !o.pin) show(el, null); } });
document.addEventListener("click", function (e) { var el = e.target.closest && e.target.closest("[data-sc]"); document.querySelectorAll("[data-sc]").forEach(function (x) { if (x !== el) { var q = SC[+x.dataset.sc]; if (q && q.pin) { q.pin = false; show(x, null); } } }); if (!el || e.target.closest(".tip")) return; var p = near(el, e, 40); SC[+el.dataset.sc].pin = !!p; show(el, p, true); });
document.addEventListener("keydown", function (e) {
  var el = e.target; if (!el.matches || !el.matches("[data-sc]")) return; var o = SC[+el.dataset.sc], l = o.pts.slice().sort(function (a, b) { return a.x - b.x || a.y - b.y; }), i = l.indexOf(o.cur), st = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
  if (st) { e.preventDefault(); o.pin = true; show(el, l[(i < 0 ? (st > 0 ? 0 : l.length - 1) : (i + st + l.length) % l.length)], true); } else if (e.key === "Enter" && o.cur && o.cur.href) location.hash = o.cur.href.slice(1); else if (e.key === "Escape") { o.pin = false; show(el, null); }
});
var rt; addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(X.drawCharts, 120); });
/* one player: our range, the clause and FotMob's value on one ratio scale */
X.valueBar = function (e, r, m) {
  var lo = e.lo > 0 ? e.lo : e.v, hi = e.hi || e.v, all = [lo, hi, e.v]; if (X.has(r) && r.v > 0) all.push(r.v); if (X.has(m) && m.v > 0) all.push(m.v);
  var g = Math.log, a = g(Math.min.apply(null, all)), b = g(Math.max.apply(null, all)), pad = Math.max(.25, (b - a) * .2), P = function (v) { return ((g(v) - a + pad) / (b - a + 2 * pad) * 100).toFixed(2); }, tk = ticks(Math.exp(a - pad), Math.exp(b + pad), true, 5);
  var row = function (k, h, c) { return '<div class="vb-l">' + esc(t(k)) + '</div><div class="vb-r ' + (c || "") + '" dir="ltr">' + tk.map(function (v) { return '<s style="left:' + P(v) + '%"></s>'; }).join("") + h + "</div>"; };
  var pin = function (f, c) { return '<i class="' + c + '" style="left:' + P(f.v) + '%"></i><b style="left:' + P(f.v) + '%;margin-left:12px">' + X.n(f.v) + "</b>"; };
  return '<div class="vb" aria-hidden="true">' + row("value", '<i class="vb-b" style="left:' + P(lo) + "%;right:" + (100 - P(hi)).toFixed(2) + '%"></i><i class="vb-v" style="left:' + P(e.v) + '%"></i>' + (lo < e.v ? '<b class="vb-lo" style="right:' + (100 - P(lo)).toFixed(2) + '%">' + X.n(lo) + "</b>" : "") + '<b class="vb-mid" style="left:' + P(e.v) + '%">' + X.n(e.v) + "</b>" + (hi > e.v ? '<b class="vb-hi" style="left:' + P(hi) + '%">' + X.n(hi) + "</b>" : ""), "tall") + (X.has(r) && r.v > 0 ? row("clause", pin(r, "vb-c")) : "") + (X.has(m) && m.v > 0 ? row("value_fm", pin(m, "vb-m")) : "") +
    '<div class="vb-l"></div><div class="vb-r vb-x" dir="ltr">' + tk.map(function (v) { return '<b style="left:' + P(v) + '%">' + v.toLocaleString("en-US") + "</b>"; }).join("") + "</div></div>";
};
/* one income bar split into its parts */
var PARTS = ["matchday", "broadcast", "commercial", "other"];
X.splitLegend = function (keys) { return '<div class="lg">' + PARTS.filter(function (k) { return keys[k]; }).map(function (k) { return '<span><i class="sw" style="background:var(--s-' + k + ')"></i>' + esc(t(k)) + "</span>"; }).join("") + "</div>"; };
X.split = function (y) { // shares of the listed parts, never of the total: sources group their lines differently
  var p = PARTS.filter(function (k) { return X.has(y[k]); }), sum = p.reduce(function (a, k) { return a + y[k].v; }, 0), ids = []; if (p.length < 2 || !X.has(y.matchday)) return null;
  p.forEach(function (k) { (y[k].src || []).forEach(function (s) { if (ids.indexOf(s) < 0) ids.push(s); }); });
  return { keys: p, html: '<div class="split" role="img" aria-label="' + esc(p.map(function (k) { return t(k) + " " + Math.round(y[k].v / sum * 100) + "%"; }).join(", ")) + '">' + p.map(function (k) { var w = y[k].v / sum * 100; return '<i title="' + esc(t(k) + ": " + X.eur(y[k].v)) + '" style="width:' + w.toFixed(2) + "%;background:var(--s-" + k + ")" + (k === "other" ? ";color:var(--ink)" : "") + '">' + (w > 13 ? Math.round(w) + "%" : "") + "</i>"; }).join("") + "</div>",
    foot: '<span class="sub">' + esc(t("split_src")) + ": " + ids.map(function (s) { s = X.D.sources[s]; return s ? X.ext(s.url, X.bdi(s.title)) + (s.title.indexOf(s.publisher) < 0 ? " (" + X.bdi(s.publisher) + ")" : "") : ""; }).filter(Boolean).join(", ") + ". " + (X.has(y.revenue) && Math.abs(y.revenue.v - sum) > y.revenue.v * .01 ? X.th("split_sum", { a: X.eurH(sum), b: X.eurH(y.revenue.v) }) : "") + "</span>" };
};
})();
