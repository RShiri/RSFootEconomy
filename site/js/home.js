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
PG.home = function () {
  var o = 0, i = 0, n = A.once, tm = (n.kinds || {}).tm; A.leagues.forEach(function (l) { o += l.o.v || 0; i += l.i.v || 0; });
  var h = th("aw_h", { o: "<bdi>" + esc(X.eur(Math.round(o))) + "</bdi>", i: "<bdi>" + esc(X.eur(Math.round(i))) + "</bdi>" });
  return { title: "", html: U.head(h, "<p>" + esc(t("aw_p", { k: n.known, n: n.total, c: D.clubs.length }) + (tm ? " " + t("h_home_tm", { n: tm }) : "")) + "</p>" + U.asof(), "wide") + U.wrap(U.keys() + leagues() + U.assets(true) + big() + clubs() + flow() + income()) };
};
var method = PG.method; /* the shared method page without what belongs to one league */
PG.method = function () { return method({ sources: '<p class="prose">' + esc(t("aw_src")) + '</p><ul class="lgl">' + A.leagues.map(function (l) { return '<li><a href="?league=' + l.key + '#/method">' + esc(nm(l.key)) + "</a></li>"; }).join("") + "</ul>" }); };
})();
