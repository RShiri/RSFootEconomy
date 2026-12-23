/* The money part of a club page: headline figures, years, donuts, comparison. Used by PG.club in pages.js. */
(function () {
"use strict";
var X = window.X, D = X.D, t = X.t, th = X.th, esc = X.esc, bdi = X.bdi, fig = X.fig, has = X.has, C = X.C, S = X.season, H = (window.FM.history || {}).clubs || {}, FU = (window.FM.future || {}).clubs || {}, W = X.club_ = {};
var est = function (o) { return (o.rs && o.rs.est) || null; }, ltr = function (s) { return '<span class="ltr">' + esc(s) + "</span>"; };
/* the list inside a donut: five largest in colour, the rest in grey */
var HUE = ["#5b8a00", "#2a6fc4", "#d9782d", "#8a3f9e", "#d14d72"], REST = "#8d9584";
X.donut = function (o) { // {items: [{name, v, href, sub, end}], big, small, label}
  var l = o.items.filter(function (x) { return x.v > 0; }).sort(function (a, b) { return b.v - a.v; }), sum = l.reduce(function (a, x) { return a + x.v; }, 0); if (!sum) return "";
  var top = l.length > 6 ? l.slice(0, 5) : l.slice(), rest = l.slice(top.length), a = -Math.PI / 2, R = 100, r = 62, s = "", rows = "";
  if (rest.length) top.push({ name: t("dn_rest", { n: rest.length }), v: rest.reduce(function (q, x) { return q + x.v; }, 0), rest: rest });
  top.forEach(function (x, i) {
    var c = x.rest || i > 4 ? REST : HUE[i], w = x.v / sum * Math.PI * 2, b = a + w, P = function (q, z) { return (z * Math.cos(q)).toFixed(2) + " " + (z * Math.sin(q)).toFixed(2); }, pc = x.v / sum * 100, tip = esc((x.name) + ": " + X.eur(x.v) + ", " + (pc < 1 ? "<1" : Math.round(pc)) + "%");
    s += w > 6.28 ? '<circle r="81" fill="none" stroke="' + c + '" stroke-width="38" data-i="' + i + '"><title>' + tip + "</title></circle>" : '<path data-i="' + i + '" fill="' + c + '" d="M' + P(a, R) + "A100 100 0 " + (w > Math.PI ? 1 : 0) + " 1 " + P(b, R) + "L" + P(b, r) + "A62 62 0 " + (w > Math.PI ? 1 : 0) + " 0 " + P(a, r) + 'z"><title>' + tip + "</title></path>"; a = b;
    rows += '<li data-i="' + i + '"><i class="sw" style="background:' + c + '"></i><span class="nm">' + (x.href ? '<a href="' + esc(x.href) + '">' + bdi(x.name) + "</a>" : esc(x.name)) + (x.sub ? '<span class="sub">' + x.sub + "</span>" : x.rest ? '<span class="sub">' + x.rest.slice(0, 3).map(function (q) { return bdi(q.name); }).join(", ") + (x.rest.length > 3 ? "…" : "") + "</span>" : "") + '</span><b class="pc ltr">' + (pc < 1 ? "&lt;1" : Math.round(pc)) + '%</b><span class="am">' + (x.end || X.eurH(x.v)) + "</span></li>"; });
  return '<div class="donut"><div class="ring"><svg viewBox="-102 -102 204 204" role="img" aria-label="' + esc(o.label + ": " + top.map(function (x) { return x.name + " " + Math.round(x.v / sum * 100) + "%"; }).join(", ")) + '">' + s + '</svg><div class="mid"><b>' + o.big + "</b><span>" + esc(o.small) + '</span></div></div><ul class="dl">' + rows + "</ul></div>";
};
["pointerover", "pointerout"].forEach(function (ev) { document.addEventListener(ev, function (e) { var x = e.target.closest && e.target.closest(".donut [data-i]"), d = (x || e.target).closest && (x || e.target).closest(".donut"); if (!d) return; d.classList.toggle("hov", ev === "pointerover" && !!x); d.querySelectorAll("[data-i]").forEach(function (q) { q.classList.toggle("on", ev === "pointerover" && !!x && q.dataset.i === x.dataset.i); }); }); });

/* one club, one season: what was paid and received */
function deals(id, s) { // -> {a: bought, b: sold}, each [{name, other, v, fee html, href}]
  var h = H[id] && H[id][s];
  if (h) { var f = function (inn) { return h.deals.filter(function (d) { return d["in"] === inn && (d.ty !== "loan" || d.v != null); }).map(function (d) { return { name: d.p, v: d.v, ty: d.ty, sub: d.oid ? bdi(X.cname(d.oid)) : d.o ? bdi(d.o) : "", end: d.v ? fig({ v: d.v, lo: d.lo, hi: d.hi, kind: "press", date: s.slice(0, 4), src: (d.ref || []).concat(d.own ? [] : [h.src]), note: d.note }, { label: d.p + ", " + t("fee") }) : "" }; }); }; return { a: f(true), b: f(false), src: [h.src] }; }
  var q = X.flows(id, s); if (!q.arr.length && !q.dep.length) return null;
  var g = function (l, k) { return l.filter(X.canFee).filter(function (x) { return x.type !== "loan" || has(x.fee); }).map(function (x) { return { name: x.player, v: has(x.fee) ? x.fee.v : null, lo: x.fee && x.fee.lo, hi: x.fee && x.fee.hi, ty: x.type, src: (x.fee && x.fee.src) || [], href: X.phref(x.key), sub: x[k] && x[k].id ? bdi(X.cname(x[k].id)) : x[k] && x[k].name ? bdi(x[k].name) : "", end: has(x.fee) ? fig(x.fee, { label: x.player + ", " + t("fee") }) : "" }; }); };
  return { a: g(q.arr, "from"), b: g(q.dep, "to"), flows: q, src: [] };
}
function total(l, extra) { var k = l.filter(function (x) { return x.v != null; }); if (!l.length) return { v: 0, known: 0, total: 0, kind: "calc", src: extra, date: D.meta.built }; if (!k.length) return { v: null, status: "undisclosed", known: 0, total: l.length, src: extra }; return { v: +k.reduce(function (a, x) { return a + x.v; }, 0).toFixed(2), known: k.length, total: l.length, kind: "calc", date: D.meta.built, src: extra.concat.apply(extra, k.map(function (x) { return x.v ? x.src || [] : []; })) }; }
W.seasons = function (id) { var l = Object.keys(H[id] || {}); ["2025-26", S].forEach(function (s) { if (l.indexOf(s) < 0) l.push(s); }); return l.sort(); };
var ALL = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26", S];
var MEMO = {};
function year(id, s) { var k = id + s; if (MEMO[k] !== undefined) return MEMO[k]; var d = deals(id, s); if (!d) return (MEMO[k] = null); var o = total(d.a, d.src), i = total(d.b, d.src), n = o.total + i.total; return (MEMO[k] = { o: o, i: i, part: n > 0 && (o.known + i.known) / n < .7 || !has(o) || !has(i) }); }

/* headline figures with the club's place among the 20 */
function value(id) { var l = X.people.filter(function (o) { return X.club(o) === id && has(est(o)); }), v = 0, a = 0, b = 0; l.forEach(function (o) { var e = est(o); v += e.v; a += Math.pow(e.v - e.lo, 2); b += Math.pow(e.hi - e.v, 2); }); return l.length ? { v: Math.round(v), lo: Math.round(v - Math.sqrt(a)), hi: Math.round(v + Math.sqrt(b)), kind: "estimate", date: D.meta.rsoccer || D.meta.built, src: ["v-own"], list: l, note: { en: "Our value for " + l.length + " players, added up. The range treats each player's error as independent of the others.", he: "סכום השווי שלנו ל־" + l.length + " שחקנים. הטווח מניח שהטעות בכל שחקן לא תלויה באחרים." } } : null; }
function limit(id) { var y = D.finance[id] && D.finance[id][S]; return (y && y.squad_limit) || null; }
var MET = [
  { k: "revenue", l: "revenue", f: function (id) { var q = X.latest(id, "revenue"); return q && { f: q.f, s: q.s, flag: X.flag(id, q.s, "revenue") }; } },
  { k: "wages", l: "wages", f: function (id) { var q = X.latest(id, "wages", true); return q && { f: q.f, s: q.s }; } },
  { k: "limit", l: "squad_limit", f: function (id) { var q = limit(id); return q && { f: q, s: S }; } },
  { k: "value", l: "kp_value", f: function (id) { var q = value(id); return q && { f: q }; } },
  { k: "spent", l: "spent", f: function (id) { var q = X.flows(id, S).out; return { f: q.total ? q : { v: 0, kind: "calc", src: [], date: D.meta.built }, s: S, sub: X.disc(q) }; } },
  { k: "received", l: "received", f: function (id) { var q = X.flows(id, S).inn; return has(q) ? { f: q, s: S, sub: X.disc(q) } : null; } }];
var RK = {}; function rank(m, id) { var l = RK[m.k] || (RK[m.k] = D.clubs.map(function (c) { var q = m.f(c.id); return q && has(q.f) ? { id: c.id, v: q.f.v } : null; }).filter(Boolean).sort(function (a, b) { return b.v - a.v; })), i = -1; l.forEach(function (x, j) { if (x.id === id) i = l.findIndex(function (y) { return y.v === x.v; }) + 1; }); return { r: i, n: l.length, med: l.length % 2 ? l[(l.length - 1) / 2].v : l.length ? (l[l.length / 2].v + l[l.length / 2 - 1].v) / 2 : 0, max: l.length ? l[0].v : 0 }; }
W.kpis = function (id) {
  var who = X.cname(id), f = X.flows(id, S), v = value(id), fs = future(id), g = function (k) { return MET.filter(function (m) { return m.k === k; })[0]; };
  var r = function (lab, h, sub) { return "<div><dt>" + esc(lab) + "</dt><dd>" + h + (sub ? '<span class="sub">' + sub + "</span>" : "") + "</dd></div>"; }, place = function (k) { var q = rank(g(k), id); return q.r > 0 ? esc(t("kp_rank", { r: q.r, n: q.n })) : ""; };
  var sp = f.out.total ? f.out : { v: 0, kind: "calc", src: [], date: D.meta.built };
  return '<dl class="kpis">' + r(t("spent") + ", " + S, fig(sp, { label: who + ", " + t("spent") }), [place("spent"), X.disc(f.out)].filter(Boolean).join(". ")) + r(t("received") + ", " + S, fig(f.inn, { label: who + ", " + t("received") }), [place("received"), X.disc(f.inn)].filter(Boolean).join(". ")) + r(t("balance") + ", " + S, fig(f.net, { label: who + ", " + t("balance") }), esc(t("kp_net"))) +
    r(t("kp_value"), fig(v, { label: who + ", " + t("kp_value") }), place("value")) + r(t("squad_limit"), fig(limit(id), { label: who + ", " + t("squad_limit") }), place("limit")) + r(t("kp_future"), fs.f ? fig(fs.f, { label: who + ", " + t("kp_future") }) : '<span class="none">' + esc(t(fs.l.length ? "fu_unk_s" : "fu_none_s")) + "</span>", esc(t("kp_future_p"))) + "</dl>";
};

/* spent and received, season by season; a column opens that season's donuts */
W.years = function (id, cur) {
  var who = X.cname(id), Y = {}, mx = 1; ALL.forEach(function (s) { Y[s] = year(id, s); if (Y[s]) mx = Math.max(mx, Y[s].o.v || 0, Y[s].i.v || 0); });
  var bar = function (f, c) { return '<span class="col ' + c + '"><b>' + (has(f) ? (f.v && f.v < 1 ? "&lt;1" : Math.round(f.v)) : "?") + '</b><i style="height:' + (has(f) ? Math.max(f.v ? 2 : 0, f.v / mx * 170) : 0).toFixed(1) + 'px"></i></span>'; };
  var cols = ALL.map(function (s) { var y = Y[s]; if (!y) return '<div class="yr gap"><span class="pair"><em>' + esc(t("yr_gap")) + "</em></span><u>" + ltr(s.slice(2)) + "</u></div>";
    var n = has(y.o) && has(y.i) ? Math.round(y.i.v - y.o.v) : null; return '<button type="button" class="yr' + (y.part ? " part" : "") + '" data-q="season=' + s + '" aria-pressed="' + (s === cur) + '" aria-label="' + esc(s + ": " + t("spent") + " " + (has(y.o) ? X.eur(y.o.v) : t("undisclosed")) + ", " + t("received") + " " + (has(y.i) ? X.eur(y.i.v) : t("undisclosed"))) + '"><span class="pair">' + bar(y.o, "out") + bar(y.i, "in") + "</span><u>" + ltr(s.slice(2)) + '</u><small class="ltr">' + (n == null ? "?" : (n > 0 ? "+" : n < 0 ? "\u2212" : "") + Math.abs(n)) + "</small></button>"; }).join("");
  var ok = ALL.filter(function (s) { return Y[s]; }), sum = function (k) { return ok.reduce(function (a, s) { return a + (Y[s][k].v || 0); }, 0); }, a = sum("o"), b = sum("i");
  return '<p class="lead">' + th(b > a ? "yr_plus" : "yr_minus", { n: ok.length, a: X.eurH(Math.round(a)), b: X.eurH(Math.round(b)), d: X.eurH(Math.abs(Math.round(b - a))) }) + '</p><div class="lg"><span><i class="sw" style="background:var(--out)"></i>' + esc(t("spent")) + '</span><span><i class="sw" style="background:var(--in)"></i>' + esc(t("received")) + '</span><span><i class="sw pt"></i>' + esc(t("yr_part")) + '</span></div><div class="yrs" dir="ltr">' + cols + '</div><p class="muted small">' + esc(t("yr_foot")) + "</p>" +
    "<details><summary>" + esc(t("yr_table")) + '</summary><div class="scroll" tabindex="0" role="region" aria-label="' + esc(t("yr_h")) + '"><table class="limt"><thead><tr><th scope="col">' + esc(t("sl_season")) + '</th><th scope="col" class="n">' + esc(t("spent")) + '</th><th scope="col" class="n">' + esc(t("received")) + '</th></tr></thead><tbody>' + ok.slice().reverse().map(function (s) { var c = function (k, l) { return '<td class="n num">' + fig(Y[s][k], { label: who + ", " + t(l) + ", " + s }) + '<span class="sub">' + X.disc(Y[s][k]) + "</span></td>"; }; return '<tr><th scope="row">' + ltr(s) + "</th>" + c("o", "spent") + c("i", "received") + "</tr>"; }).join("") + "</tbody></table></div></details>";
};
W.pick = function (id, s) { return ALL.indexOf(s) >= 0 && year(id, s) ? s : S; };
W.donuts = function (id, s) {
  var d = deals(id, s) || { a: [], b: [], src: [] }, y = year(id, s), who = X.cname(id);
  var one = function (l, f, k) { var free = l.filter(function (x) { return x.v === 0; }).length, no = l.filter(function (x) { return x.v == null; }), g = X.donut({ items: l, big: f && has(f) ? X.eurH(f.v) : "", small: t(k), label: who + ", " + t("dn_" + k) + ", " + s });
    return '<div class="card"><h3>' + esc(t("dn_" + k)) + ", " + ltr(s) + "</h3>" + (g || '<p class="muted none-box">' + esc(t(no.length ? "dn_unknown" : "dn_none")) + "</p>") + (free || no.length ? '<p class="muted small">' + [free ? esc(t("dn_free", { n: free })) : "", no.length ? esc(t("dn_nofee", { n: no.length })) + " " + no.slice(0, 6).map(function (x) { return bdi(x.name); }).join(", ") + (no.length > 6 ? "…" : ".") : ""].filter(Boolean).join(" ") + "</p>" : "") + "</div>"; };
  return '<div class="cards">' + one(d.a, y && y.o, "bought") + one(d.b, y && y.i, "sold") + "</div>";
};

/* money still to come: shares in players already sold, and what the squad itself could bring */
function future(id) { var l = FU[id] || [], k = l.filter(function (x) { return x.get && x.get.v > 0; }), v = 0, a = 0, b = 0; k.forEach(function (x) { v += x.get.v; a += Math.pow(x.get.v - x.get.lo, 2); b += Math.pow(x.get.hi - x.get.v, 2); });
  return { l: l, k: k, no: l.filter(function (x) { return !x.get; }), f: k.length ? { v: +v.toFixed(1), lo: +Math.max(0, v - Math.sqrt(a)).toFixed(1), hi: +(v + Math.sqrt(b)).toFixed(1), kind: "estimate", date: D.meta.built, src: [].concat.apply([], k.map(function (x) { return x.get.src; })), note: { en: "Its share if every one of these players were sold today at our value. Not a forecast: most will not be sold this season.", he: "החלק שלו אם כל השחקנים האלה יימכרו היום לפי השווי שלנו. זו לא תחזית: רובם לא יימכרו העונה." } } : null }; }
W.future = function (id) {
  var f = future(id), who = X.cname(id), v = value(id), h;
  h = '<div class="card"><h3>' + esc(t("fu_h1")) + '</h3><p class="muted small">' + esc(t("fu_p1")) + "</p>" + (f.k.length ? X.donut({ items: f.k.map(function (x) { var o = X.people.filter(function (p) { return p.cl && p.cl.player === x.player && p.cl.club === x.club; })[0]; return { name: x.player, v: x.get.v, href: o ? X.phref(o.key) : null, sub: esc(t("fu_share", { p: x.pct })) + " " + esc(t("b_" + (x.basis || "unknown"))) + ", " + (C[x.club] ? bdi(X.cname(x.club)) : bdi(x.club)), end: fig(x.get, { label: x.player + ", " + t("kp_future") }) }; }), big: X.eurH(f.f.v), small: t("fu_c1"), label: who + ", " + t("fu_h1") }) : '<p class="muted none-box">' + (f.l.length ? esc(t("fu_unk")) : th("fu_none", { c: bdi(who) })) + "</p>") +
    (f.no.length ? '<p class="muted small">' + esc(t("fu_no")) + " " + f.no.map(function (x) { return bdi(x.player) + (x.pct ? ' <span class="ltr">(' + x.pct + "%)</span>" : ""); }).join(", ") + ".</p>" : "") + "</div>";
  if (v) h += '<div class="card"><h3>' + esc(t("fu_h2")) + '</h3><p class="muted small">' + esc(t("fu_p2")) + "</p>" + X.donut({ items: v.list.map(function (o) { return { name: o.name, v: est(o).v, href: X.phref(o.key), end: fig(est(o), { label: o.name + ", " + t("value") }) }; }), big: X.eurH(v.v), small: t("kp_value"), label: who + ", " + t("fu_h2") }) + "</div>";
  return '<div class="cards">' + h + "</div>";
};

/* side by side with another club and the middle club of the league */
W.versus = function (id, v) { if (v !== id && C[v]) return v; if (id === "barcelona") return "real-madrid"; if (id === "real-madrid") return "barcelona"; var a = limit(id); a = has(a) ? Math.log(a.v) : 0; return D.clubs.filter(function (c) { return c.id !== id && has(limit(c.id)); }).sort(function (x, y) { return Math.abs(Math.log(limit(x.id).v) - a) - Math.abs(Math.log(limit(y.id).v) - a); })[0].id; };
W.compare = function (id, v) {
  var row = function (m) { var p = m.f(id), q = m.f(v), k = rank(m, id), mx = Math.max(p && has(p.f) ? p.f.v : 0, q && has(q.f) ? q.f.v : 0, k.med) || 1;
    var b = function (n, z, c, val, sub) { return '<div class="cb"><span class="cn">' + n + '</span><div class="track" dir="ltr">' + (val != null ? '<i class="' + c + '" style="width:' + (Math.max(0, val) / mx * 100).toFixed(1) + '%"></i>' : "") + '</div><span class="cv2">' + z + (sub ? '<span class="sub">' + sub + "</span>" : "") + "</span></div>"; }, cell = function (z, w) { return z && has(z.f) ? fig(z.f, { label: X.cname(w) + ", " + t(m.l) }) : '<span class="none">' + esc(t("unknown")) + "</span>"; }, sb = function (z) { return z ? [z.s && m.k !== "limit" && m.k !== "spent" && m.k !== "received" ? ltr(z.s) : "", z.flag || "", z.sub || ""].filter(Boolean).join(" ") : ""; };
    return '<div class="card"><h3>' + esc(t(m.l)) + (m.k === "spent" || m.k === "received" ? ", " + ltr(S) : "") + '</h3><p class="muted small">' + (k.r > 0 ? th("cp_rank", { c: bdi(X.cname(id)), r: k.r, n: k.n }) : "&nbsp;") + "</p>" + b(bdi(X.cname(id)), cell(p, id), "me", p && has(p.f) ? p.f.v : null, sb(p)) + b(bdi(X.cname(v)), cell(q, v), "vs", q && has(q.f) ? q.f.v : null, sb(q)) + b(esc(t("cp_med")), X.eurH(k.med), "md", k.med) + "</div>"; };
  return '<form class="vsf" data-filters><label>' + esc(t("cp_with")) + ' <select name="vs">' + D.clubs.filter(function (c) { return c.id !== id; }).sort(function (a, b) { return X.cname(a.id).localeCompare(X.cname(b.id), X.lang); }).map(function (c) { return '<option value="' + esc(c.id) + '"' + (c.id === v ? " selected" : "") + ">" + esc(X.cname(c.id)) + "</option>"; }).join("") + '</select></label></form><div class="cards three">' + MET.map(row).join("") + "</div>";
};
})();
