/* The opening page: every league together. Data: data/all.js (tools/build_home.py). Only the page's own words and layout are here; figures, bars and the slip are the shared ones. */
(function () {
"use strict";
if (window.FM_LEAGUE !== "all") return;
var X = window.X, D = X.D, A = (window.FM && FM.all) || { leagues: [] }, t = X.t, th = X.th, esc = X.esc, bdi = X.bdi, fig = X.fig, has = X.has, C = X.C, PG = X.PG, U = X.ui, S = X.season, sea = '<span class="ltr">' + esc(S) + "</span>";
var NM = {}; (window.FM_LEAGUES || []).forEach(function (l) { NM[l.key] = l.name; });
var nm = function (k) { return NM[k] ? NM[k][X.lang] : t("aw_else"); };
/* a sum made elsewhere: it says when, and where its fees and sources are listed */
function sum(s, go, name) { return Object.assign({}, s, { date: D.meta.built, src: [], go: go, goName: name }); }
function net(i, o, go, name) { return sum(X.net(sum(i), sum(o)), go, name); }
var lgo = function (k) { return "?league=" + k + "#/transfers"; };

Object.keys(window.FM_ASSETS || {}).forEach(function (c) { FM_ASSETS[c].top.forEach(function (m) { if (m.pic) D.pics.push(m.pic); }); }); // so that the credits name them too
function leagues() {
  var rows = A.leagues.map(function (l) { return { name: nm(l.key), o: sum(l.o), i: sum(l.i), n: net(l.i, l.o, lgo(l.key), nm(l.key)),
    link: '<a class="lgname" href="?league=' + l.key + '#/">' + esc(nm(l.key)) + X.arrow + "</a>",
    more: '<div class="crests">' + D.clubs.filter(function (c) { return c.lg === l.key; }).sort(function (a, b) { return a.rank - b.rank; }).map(function (c) { return '<a href="' + esc(X.chref(c.id)) + '" title="' + esc(X.cname(c.id)) + '">' + X.crest(c.id) + '<span class="vh">' + bdi(X.cname(c.id)) + "</span></a>"; }).join("") + "</div>" }; });
  return U.sec("leagues", esc(t("aw_lg_h")), esc(t("aw_lg_p")), X.butterfly(rows, { cls: "lgs-b", first: t("league") }));
}
function big() {
  return U.sec("big", esc(t("aw_big_h")), th("aw_big_p", { s: sea }), '<ol class="deals">' + D.transfers.slice(0, 8).map(function (x) { return '<li class="deal">' + X.photo(null, x.player, x.ph) + '<div><a class="nm" href="' + esc(X.phref(x.key, x.lg)) + '">' + bdi(x.player) + '</a><span class="sub">' + esc(t("t_" + x.type)) + (x.date ? ", " + esc(X.date(x.date)) : "") + "</span></div>" + X.route(x) + '<div class="fee">' + X.fee(x) + "</div></li>"; }).join("") + "</ol>");
}
function clubs() {
  var R = D.clubs.map(function (c) { return { id: c.id, sub: nm(c.lg), o: sum(c.o), i: sum(c.i), n: net(c.i, c.o, X.chref(c.id), X.cname(c.id)) }; }).filter(function (r) { return has(r.n); }).sort(function (a, b) { return a.n.v - b.n.v; });
  var a = R.slice(0, 6), b = R.slice(-6).reverse(), mx = Math.max.apply(null, a.concat(b).map(function (r) { return Math.max(r.o.v || 0, r.i.v || 0); }));
  return U.sec("net", esc(t("aw_net_h")), esc(t("aw_net_p")), "<h3>" + esc(t("aw_buy")) + "</h3>" + X.butterfly(a, { max: mx }) + '<h3 class="gap">' + esc(t("aw_sell")) + "</h3>" + X.butterfly(b, { max: mx }));
}
/* Who sold well: received against spent for every club, and whether the missing fees could turn the answer round.
   Test: every missing fee on the side that could turn it is taken as a high one of its kind (about nine in ten paid fees are lower), then as a middle one. */
function sure(c, r) { // -> {k: certain|holds|likely|open, miss, worst}
  var up = r.n.v > 0, s = up ? c.o : c.i, loans = s.loans || 0, moves = s.total - s.known - loans, miss = loans + moves, Q = A.usual, now = up ? (r.n.lo == null ? r.n.v : r.n.lo) : -(r.n.hi == null ? r.n.v : r.n.hi);
  var left = function (p) { return now - loans * Q.loan[p] - moves * Q.move[p]; }, w = left("p90");
  return { k: now <= 0 ? "open" : !miss ? "certain" : w > 0 ? "holds" : left("p50") > 0 ? "likely" : "open", miss: miss, worst: w };
}
var SU = { certain: 4, holds: 3, likely: 2, open: 1 };
function soldRows() { return D.clubs.map(function (c) { var n = net(c.i, c.o, X.chref(c.id), X.cname(c.id)), v = X.income(c.id), r = { c: c, o: sum(c.o), i: sum(c.i), n: n }; if (!has(n)) return r; r.s = sure(c, r);
  if (v && v.f.v > 0) r.r = { v: n.v / v.f.v * 100, kind: "calc", date: D.meta.built, src: v.f.src || [], note: { en: "Net divided by income in " + v.s + ".", he: "המאזן חלקי ההכנסות בעונת " + v.s + "." }, fl: X.flag(c.id, v.s, "revenue") }; return r; }); }
PG.part = PG.part || {};
PG.part.sold = function (q) {
  var lg = NM[q.lg] ? q.lg : "", all = soldRows().filter(function (r) { return !lg || r.c.lg === lg; }), R = all.filter(function (r) { return has(r.n); }), P = R.filter(function (r) { return has(r.o) && has(r.i); });
  var up = R.filter(function (r) { return r.n.v > 0; }).sort(function (a, b) { return b.n.v - a.n.v; }), firm = up.filter(function (r) { return r.s.k === "certain" || r.s.k === "holds"; }).length, off = all.filter(function (r) { return P.indexOf(r) < 0; });
  var tagged = up.slice(0, 4).concat(R.slice().sort(function (a, b) { return a.n.v - b.n.v; }).slice(0, 3)), big = up[0];
  var seg = '<div class="seg wide" role="group" aria-label="' + esc(t("league")) + '">' + [["", t("aw_all")]].concat(A.leagues.map(function (l) { return [l.key, nm(l.key)]; })).map(function (b) { return '<button type="button" data-q="lg=' + b[0] + '" aria-pressed="' + (lg === b[0]) + '">' + esc(b[1]) + "</button>"; }).join("") + "</div>";
  return seg + (big ? '<p class="lead">' + th(firm === up.length ? "sw_lead_all" : "sw_lead", { c: '<a href="' + esc(X.chref(big.c.id)) + '">' + bdi(X.cname(big.c.id)) + "</a>", v: X.eurH(Math.round(big.n.v)), n: up.length, t: R.length, f: firm }) + "</p>" : "") +
    X.scatter({ label: t("sw_chart"), xlog: "root", ylog: "root", xt: t("sw_x"), yt: t("sw_y"), refs: [{ m: 1, label: t("sw_even") }], pts: P.map(function (r) { return { x: r.o.v, y: r.i.v, name: X.cname(r.c.id), img: r.c.crest, href: X.chref(r.c.id), tag: tagged.indexOf(r) >= 0 ? (r === big ? 2 : 1) : 0,
      lines: [esc(nm(r.c.lg)), esc(t("received")) + ": " + X.eurH(r.i.v) + ", " + X.disc(r.i), esc(t("spent")) + ": " + X.eurH(r.o.v) + ", " + X.disc(r.o), "<b class=\"tl\">" + esc(t("net")) + ": " + X.eurH(r.n.v) + "</b>"] }; }) }) +
    '<p class="note plain">' + esc(t("sw_scale")) + (off.length ? " " + esc(t("sc_missing", { c: off.map(function (r) { return X.cname(r.c.id); }).join(", ") })) : "") + "</p>" +
    X.table({ id: "sold" + lg, label: t("sw_h"), rows: R, page: 10, sort: ["n", -1], cols: [
      { k: "c", label: t("club"), cell: function (r) { return X.clubLink(r.c.id, null, nm(r.c.lg)); }, val: function (r) { return X.cname(r.c.id); } },
      { k: "i", label: t("received"), n: 1, desc: 1, cell: function (r) { return fig(r.i, { label: X.cname(r.c.id) + ", " + t("received"), sub: X.disc(r.i), short: 1 }); }, val: function (r) { return r.i.v; } },
      { k: "o", label: t("spent"), n: 1, desc: 1, cell: function (r) { return fig(r.o, { label: X.cname(r.c.id) + ", " + t("spent"), sub: X.disc(r.o), short: 1 }); }, val: function (r) { return r.o.v; } },
      { k: "n", label: t("net"), n: 1, desc: 1, cell: function (r) { return fig(r.n, { label: X.cname(r.c.id) + ", " + t("net"), short: 1 }); }, val: function (r) { return r.n.v; } },
      { k: "r", label: t("sw_share"), n: 1, desc: 1, cell: function (r) { return r.r ? fig(r.r, { label: X.cname(r.c.id) + ", " + t("sw_share"), fmt: "pct" }) + (r.r.fl ? '<span class="sub">' + r.r.fl + "</span>" : "") : '<span class="none">' + esc(t("unknown")) + "</span>"; }, val: function (r) { return r.r ? r.r.v : null; } },
      { k: "s", label: t("sw_sure"), full: 1, desc: 1, cell: function (r) { var s = r.s, m = Math.round(Math.abs(s.worst)); return '<span class="sure s' + SU[s.k] + '"><i aria-hidden="true"></i><b>' + esc(t("su_" + s.k)) + '</b></span><span class="sub">' + (s.k === "certain" ? esc(t("su_certain_p")) : s.k === "holds" ? th((r.n.v > 0 ? "su_holds_up" : "su_holds_dn") + (s.miss === 1 ? "1" : ""), { n: s.miss, m: X.eurH(m) }) : esc(t((s.k === "likely" ? "su_likely_p" : "su_open_p") + (s.miss === 1 ? "1" : ""), { n: s.miss }))) + "</span>"; }, val: function (r) { return SU[r.s.k] * 1e4 + r.s.worst; } }] });
};
function sold(q) { var u = A.usual; return U.sec("sold", esc(t("sw_h")), th("sw_p", { a: X.eurH(u.move.p90), b: X.eurH(u.loan.p90) }), '<div data-part="sold">' + PG.part.sold(q || {}) + "</div>"); }

/* What we could find: every deal of the season in one bar per league, by who gave the fee, and what is missing */
function seen() {
  var K = ["official", "press", "tm"], one = A.seen, row = function (name, s, cls) {
    var f = s.loan[0] + s.move[0], ml = s.loan[1] - s.loan[0], mm = s.move[1] - s.move[0], parts = K.map(function (k) { return [k, s.kinds[k] || 0, t("k_" + k)]; }).concat([["mm", mm, t("cv_miss_move")], ["ml", ml, t("cv_miss_loan")]]).filter(function (p) { return p[1]; });
    return '<li class="' + (cls || "") + '"><span class="nm">' + name + '</span><div class="cov" role="img" aria-label="' + esc(parts.map(function (p) { return p[2] + ": " + p[1]; }).join(", ")) + '">' + parts.map(function (p) { return '<i class="' + p[0] + '" style="flex:' + p[1] + ' 1 0">' + (p[1] / s.total > .055 ? "<b>" + p[1] + "</b>" : "") + "</i>"; }).join("") + '</div><span class="end"><b class="ltr">' + Math.round(f / s.total * 100) + '%</b><span class="sub">' + esc(t("of_short", { n: f, t: s.total })) + "</span></span></li>"; };
  return U.sec("seen", th("cv2_h", { k: one.loan[0] + one.move[0], n: one.total }), th("cv2_p", { a: Math.round(one.move[0] / one.move[1] * 100), b: Math.round(one.loan[0] / one.loan[1] * 100) }),
    '<ul class="covkey">' + K.concat(["mm", "ml"]).map(function (k) { return '<li><i class="sw ' + k + '"></i>' + esc(t(k === "mm" ? "cv_miss_move" : k === "ml" ? "cv_miss_loan" : "k_" + k)) + "</li>"; }).join("") + '</ul><ul class="covs">' + row(esc(t("aw_all")), one, "all") + A.leagues.map(function (l) { return row('<a href="?league=' + l.key + '#/transfers">' + esc(nm(l.key)) + "</a>", l.seen); }).join("") + "</ul>");
}
function flow() { // rows buy, columns sell; every deal is in one cell
  var K = A.leagues.map(function (l) { return l.key; }), all = K.concat("x"), L = {}, mx = 0; A.leagues.forEach(function (l) { L[l.key] = l; });
  all.forEach(function (b) { all.forEach(function (a) { var f = A.flow[b][a]; if (has(f)) mx = Math.max(mx, f.v); }); });
  var cell = function (b, a) { if (a === "x" && b === "x") return '<td class="off"></td>'; var f = A.flow[b][a], lab = t("aw_cell", { b: nm(b), a: nm(a) }); return '<td class="num" style="--h:' + (has(f) ? Math.sqrt(f.v / mx) * 100 : 0).toFixed(0) + '%">' + fig(sum(f, lgo(b === "x" ? a : b), nm(b === "x" ? a : b)), { label: lab, num: 1 }) + "</td>"; };
  return U.sec("flow", esc(t("aw_flow_h")), esc(t("aw_flow_p")), '<div class="scroll" tabindex="0" role="region" aria-label="' + esc(t("aw_flow_h")) + '"><table class="flowt"><thead><tr><th scope="col"><span class="corner">' + esc(t("aw_corner")) + "</span></th>" + all.map(function (a) { return '<th scope="col">' + esc(nm(a)) + "</th>"; }).join("") + '<th scope="col">' + esc(t("aw_spent")) + "</th></tr></thead><tbody>" +
    all.map(function (b) { return '<tr><th scope="row">' + esc(nm(b)) + "</th>" + all.map(function (a) { return cell(b, a); }).join("") + '<td class="num sum">' + (L[b] ? fig(sum(L[b].o, lgo(b), nm(b)), { label: nm(b) + ", " + t("spent"), num: 1 }) : "") + "</td></tr>"; }).join("") +
    '<tr class="tot"><th scope="row">' + esc(t("aw_recv")) + "</th>" + all.map(function (a) { return '<td class="num sum">' + (L[a] ? fig(sum(L[a].i, lgo(a), nm(a)), { label: nm(a) + ", " + t("received"), num: 1 }) : "") + "</td>"; }).join("") + "<td></td></tr></tbody></table></div>");
}
function income() {
  var r = D.clubs.map(function (c) { return { id: c.id, r: X.income(c.id) }; }).filter(function (x) { return x.r; }).sort(function (a, b) { return b.r.f.v - a.r.f.v; });
  return U.sec("income", esc(t("aw_inc_h")), esc(t("aw_inc_p", { n: r.length, t: D.clubs.length })), X.bars(r.slice(0, 12).map(function (x) { return { id: x.id, f: x.r.f, label: t("revenue"), sub: nm(C[x.id].lg), end: '<span class="ltr">' + esc(x.r.s) + "</span> " + X.flag(x.id, x.r.s, "revenue") }; })));
}
PG.home = function (a, q) {
  var o = 0, i = 0, n = A.once, tm = (n.kinds || {}).tm; A.leagues.forEach(function (l) { o += l.o.v || 0; i += l.i.v || 0; });
  var h = th("aw_h", { o: "<bdi>" + esc(X.eur(Math.round(o))) + "</bdi>", i: "<bdi>" + esc(X.eur(Math.round(i))) + "</bdi>" });
  return { title: "", html: U.head(h, "<p>" + esc(t("aw_p", { k: n.known, n: n.total, c: D.clubs.length }) + (tm ? " " + t("h_home_tm", { n: tm }) : "")) + "</p>" + U.asof(), "wide") + U.wrap(U.keys() + leagues() + U.assets(true) + sold(q) + seen() + big() + clubs() + flow() + income()) };
};
var method = PG.method; /* the shared method page without what belongs to one league */
PG.method = function () { return method({ sources: '<p class="prose">' + esc(t("aw_src")) + '</p><ul class="lgl">' + A.leagues.map(function (l) { return '<li><a href="?league=' + l.key + '#/method">' + esc(nm(l.key)) + "</a></li>"; }).join("") + "</ul>" }); };
})();
