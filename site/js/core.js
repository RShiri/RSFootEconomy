/* Shared helpers: language, escaping, numbers, the figure component and its source slip, sums, tables. Global: window.X */
(function () {
"use strict";
var FM = window.FM || {}, T = window.FM_T;
var D = { meta: FM.meta || {}, clubs: FM.clubs || [], players: FM.players || [], transfers: FM.transfers || [], finance: (FM.finance && FM.finance.clubs) || {}, league: (FM.finance && FM.finance.league) || {}, clauses: FM.clauses || [], pics: FM.pics || [], sources: FM.sources || {} };
var X = window.X = { D: D, lang: document.documentElement.lang === "he" ? "he" : "en" };
X.season = D.meta.season || "2026-27";
/* SHOW_FOTMOB (config.js): off = the site behaves as if FotMob values and photos were never in the data */
X.fotmob = !(window.FM_CONFIG && window.FM_CONFIG.SHOW_FOTMOB === false);
if (!X.fotmob) { D.players = D.players.map(function (p) { return Object.assign({}, p, { mv: null, photo: /fotmob/i.test(p.photo || "") ? null : p.photo }); }); D.sources = Object.keys(D.sources).reduce(function (o, k) { if (D.sources[k].publisher !== "FotMob") o[k] = D.sources[k]; return o; }, {}); }

/* ---- text ---- */
var ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
var esc = X.esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); };
/* t(): plain text, for attributes and textContent after esc(). th(): HTML; the values given are already safe HTML. */
/* {lg}: the league's name inside a sentence, {lgn}: on its own, {nc}: how many clubs it has */
var LG = X.league = D.meta.name || { en: "La Liga", the: "La Liga", he: "לה ליגה" }, G = function (n) { return n === "lg" ? (X.lang === "he" ? LG.he : LG.the) : n === "lgn" ? LG[X.lang] : n === "nc" ? D.clubs.length : null; };
var t = X.t = function (k, v) { var s = T[X.lang][k]; if (s == null) s = T.en[k]; if (s == null) return k; return s.replace(/\{(\w+)\}/g, function (m, n) { return v && v[n] != null ? v[n] : G(n) == null ? m : G(n); }); };
var th = X.th = function (k, v) { return esc(T[X.lang][k] == null ? T.en[k] : T[X.lang][k]).replace(/\{(\w+)\}/g, function (m, n) { return v && v[n] != null ? v[n] : G(n) == null ? m : esc(G(n)); }); };
X.pick = function (o) { return o == null ? "" : typeof o === "string" ? o : o[X.lang] || o.en || o.he || ""; };
X.url = function (u) { return /^https?:\/\/[^\s]+$/i.test(u || "") ? u : null; };
X.img = function (u) { return u && (X.url(u) || (/^assets\/[\w\-./]+$/.test(u) && u.indexOf("..") < 0)) ? u : null; };
X.fold = function (s) { return String(s || "").replace(/[øØ]/g, "o").replace(/[łŁ]/g, "l").replace(/ı/g, "i").replace(/[đĐ]/g, "d").replace(/ß/g, "ss").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9\u0590-\u05ff]+/g, " ").trim(); };
var bdi = X.bdi = function (s) { return "<bdi>" + esc(s) + "</bdi>"; };
var ltr = function (s) { return '<span class="ltr">' + s + "</span>"; };
X.ext = function (u, label, cls) { u = X.url(u); return u ? '<a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer"' + (cls ? ' class="' + cls + '"' : "") + ">" + label + '<span class="vh"> (' + esc(t("new_tab")) + ")</span></a>" : label; };

/* ---- numbers and dates ---- */
var n1 = X.n = function (v, d) { var a = Math.abs(v); if (d == null) d = a >= 100 ? 0 : a >= 1 || a === 0 ? 1 : 2; return (v < 0 && +a.toFixed(d) ? "\u2212" : "") + a.toLocaleString("en-US", { maximumFractionDigits: d }); };
function money(lo, hi) { // plain text; the number is kept left to right by its own markup in moneyH
  var a = n1(lo), b = hi == null ? null : n1(hi); return b == null || a === b ? a : a + "\u2013" + b; }
X.eur = function (lo, hi) { if (hi != null && lo < 0 && n1(lo) !== n1(hi)) return t("m_to", { a: X.eur(lo), b: X.eur(hi) }); var s = money(lo, hi); return X.lang === "en" && s[0] === "\u2212" ? "\u2212" + t("m", { n: s.slice(1) }) : t("m", { n: s }); };
X.eurH = function (lo, hi) { if (hi != null && lo < 0 && n1(lo) !== n1(hi)) return th("m_to", { a: X.eurH(lo), b: X.eurH(hi) }); return X.lang === "en" ? ltr(esc(X.eur(lo, hi))) : '<span class="nw">' + th("m", { n: ltr(money(lo, hi)) }) + "</span>"; };
X.date = function (s, short) { var m = /^(\d{4})(?:-(\d\d))?(?:-(\d\d))?$/.exec(s || ""); if (!m) return s ? String(s) : ""; if (!m[2]) return m[1];
  var o = { year: "numeric", month: short ? "short" : "long", timeZone: "UTC" }; if (m[3] && !short) o.day = "numeric";
  try { return new Intl.DateTimeFormat(X.lang === "he" ? "he-IL" : "en-GB", o).format(new Date(Date.UTC(+m[1], m[2] - 1, +(m[3] || 1)))); } catch (e) { return s; } };

/* ---- the marks: one shape for each kind of figure ---- */
var MK = {
  official: '<path fill="currentColor" d="M5 0h6l5 5v6l-5 5H5l-5-5V5z"/><path fill="none" stroke="#fff" stroke-width="2.2" d="M4.2 8.3l2.7 2.7 5-5.6"/>',
  press: '<path fill="none" stroke="currentColor" stroke-width="1.8" d="M1 2h14v12H1zM4 6h8M4 10h5"/>',
  market: '<path fill="none" stroke="currentColor" stroke-width="2" d="M8 1l7 7-7 7-7-7z"/><circle cx="8" cy="8" r="2" fill="currentColor"/>',
  estimate: '<circle cx="8" cy="8" r="7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-dasharray="3 2.2"/><path fill="none" stroke="currentColor" stroke-width="1.8" d="M4.3 9c1.3-2.4 2.6-2.2 3.7-1s2.500 1.300 3.700-1"/>',
  tm: '<path fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" d="M8 1.500L15 14H1z"/><path fill="currentColor" d="M7.100 6h1.800v4H7.100zM7.100 11h1.800v1.700H7.100z"/>',
  calc: '<path fill="none" stroke="currentColor" stroke-width="2.200" d="M13 3.500V2H3l5 6-5 6h10v-1.500"/>',
  none: '<path fill="none" stroke="currentColor" stroke-width="1.800" stroke-dasharray="2.500 2.500" d="M1 1h14v14H1z"/>'
};
X.mark = function (k) { k = MK[k] ? k : "none"; return '<svg class="mk ' + k + '" viewBox="0 0 16 16" aria-hidden="true">' + MK[k] + "</svg>"; };
X.arrow = '<svg viewBox="0 0 20 12" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" d="M0 6h17M12 1l5 5-5 5"/></svg>';

/* ---- figure ----
   fig(f, {label, fmt: "m"|"date"|"pct"|"x", only: mark without the value, name: also write the kind, sub: html under it, empty: status key when f is null, num: the likely number alone, in a table that names the unit; short: the likely sum without its range, which is in the slip}) */
var REG = X.REG = [];
X.has = function (f) { return !!f && f.v != null; };
function band(f, o) { return (f.kind === "estimate" || o.fmt === "x") && o.fmt !== "date" && f.lo != null && f.hi != null && money(f.lo, f.hi).indexOf("\u2013") > 0 && f.lo >= 0; } // likely value first, then low to high
function plain(f, o) { // text of the value
  if (!X.has(f) && f && f.text) return X.pick(f.text);
  if (!X.has(f)) return t(f && f.status === "undisclosed" ? (o.fmt && o.fmt !== "m" ? "unknown" : "undisclosed") : f && f.status && T.en[f.status] ? f.status : o.empty || "unknown");
  if (o.fmt === "date") return X.date(f.v, true);
  if (o.fmt === "pct") return (f.lo != null || f.hi != null ? money(f.lo == null ? f.v : f.lo, f.hi == null ? f.v : f.hi) : n1(f.v)) + "%";
  if (band(f, o)) return (o.fmt === "x" ? t("x_times", { n: n1(f.v) }) : o.fmt === "pct" ? n1(f.v) + "%" : X.eur(f.v)) + ", " + money(f.lo, f.hi);
  if (o.fmt === "x") return t("x_times", { n: n1(f.v) });
  return X.eur(f.lo == null ? f.v : f.lo, f.hi == null ? f.v : f.hi);
}
function html(f, o) { var p = plain(f, o); if (!X.has(f)) return '<span class="none">' + esc(p) + "</span>";
  if (band(f, o)) return (o.fmt === "x" ? ltr(esc(t("x_times", { n: n1(f.v) }))) : o.fmt === "pct" ? ltr(n1(f.v) + "%") : X.eurH(f.v)) + ' <span class="rg ltr">' + money(f.lo, f.hi) + "</span>";
  if (o.fmt === "date") return '<bdi class="nw">' + esc(p) + "</bdi>"; if (o.fmt === "pct" || o.fmt === "x") return ltr(esc(p)); return X.eurH(f.lo == null ? f.v : f.lo, f.hi == null ? f.v : f.hi); }
X.plain = plain;
X.fig = function (f, o) {
  o = o || {}; var i = REG.push({ f: f, o: o }) - 1, k = X.has(f) ? f.kind : null, kn = k ? t("k_" + k) : "";
  return '<button type="button" class="fig' + (o.only ? " only" : "") + '" data-f="' + i + '" aria-haspopup="dialog" aria-expanded="false" aria-label="' + esc((o.label ? o.label + ": " : "") + plain(f, o) + (kn ? ", " + kn : "") + ", " + t("show_source")) + '">' +
    (o.only ? "" : '<span class="v">' + (o.num && X.has(f) ? ltr(n1(f.v)) : o.short && X.has(f) ? X.eurH(f.v) : html(f, o)) + "</span>") + (k ? X.mark(k) : "") + (o.name && kn ? '<span class="k-name">' + esc(kn) + "</span>" : "") + "</button>" + (o.sub ? '<span class="sub">' + o.sub + "</span>" : "");
};

/* ---- the source slip ---- */
var slip = document.getElementById("slip"), opener = null;
function srcList(ids) { ids = (ids || []).filter(function (x, i, a) { return a.indexOf(x) === i; }); var s = ids.map(function (id) { return D.sources[id]; }).filter(Boolean); if (!s.length) return "<p>" + esc(t("no_source")) + "</p>";
  return "<b>" + esc(t("sources")) + "</b><ul>" + s.slice(0, 8).map(function (x) { return "<li>" + X.ext(x.url, bdi(x.title) + "<small>" + bdi(x.publisher || "") + (x.date ? ", " + esc(X.date(x.date)) : "") + "</small>") + "</li>"; }).join("") + "</ul>" + (s.length > 8 ? '<a href="#/method" style="color:inherit">' + esc(t("src_more", { n: s.length - 8 })) + "</a>" : ""); }
X.srcIds = function (f) { return (f && f.src) || []; };
function build(f, o) {
  var k = X.has(f) ? f.kind : null, st = f && f.status && T.en["kd_" + f.status] ? f.status : o.empty && T.en["kd_" + o.empty] ? o.empty : "unknown", rows = [];
  var row = function (a, b) { rows.push("<dt>" + esc(t(a)) + "</dt><dd>" + b + "</dd>"); };
  if (k) {
    if (band(f, o)) row("spread", o.fmt === "x" ? ltr(money(f.lo, f.hi)) : o.fmt === "pct" ? ltr(money(f.lo, f.hi) + "%") : X.eurH(f.lo, f.hi)); else if (o.fmt !== "date" && (f.lo != null || f.hi != null) && f.lo !== f.hi) { row("best", o.fmt === "pct" ? ltr(n1(f.v) + "%") : X.eurH(f.v)); }
    if (f.orig) row("quoted", bdi(f.orig));
  }
  if (f && f.total != null) row("covers", esc(t("of_disclosed", { n: f.known, t: f.total })) + (f.loans ? "<br>" + esc(t("loans_missing", { n: f.loans })) : ""));
  if (f && f.tm && f.parts) row("k_tm", esc(t("of_disclosed_tm", { n: f.tm, t: f.known })));
  if (f && X.url(f.cited_url)) row("cited", X.ext(f.cited_url, ltr(esc(X.url(f.cited_url).replace(/^https?:\/\/(www\.)?/i, "").split("/")[0]))));
  if (f && f.parts) row("made_of", f.parts.map(function (p) { return esc(p[0]) + ": " + X.eurH(p[1]); }).join("<br>"));
  if (f && f.kinds) row("made_of", Object.keys(f.kinds).map(function (x) { return esc(t("k_" + x)) + ": " + f.kinds[x]; }).join("<br>"));
  if (f && f.date) row("date", esc(X.date(f.date)));
  var note = X.pick(f && f.note); if (note) row("note", bdi(note));
  return '<button type="button" class="x" data-close aria-label="' + esc(t("close")) + '"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path stroke="currentColor" stroke-width="2.500" d="M2 2l12 12M14 2L2 14"/></svg></button>' +
    '<h3 id="slip-t" tabindex="-1">' + bdi(o.label || t("sources")) + '</h3><div class="big">' + html(f, o) + '</div><div class="what">' + X.mark(k || "none") + "<div><b>" + esc(t(k ? "k_" + k : st)) + "</b><br>" + esc(t("kd_" + (k || st))) + "</div></div>" +
    (rows.length ? "<dl>" + rows.join("") + "</dl>" : "<p></p>") + (f && f.go ? "<b>" + esc(t("sources")) + '</b><ul><li><a href="' + esc(f.go) + '">' + esc(t("aw_go", { l: f.goName })) + "</a></li></ul>" : srcList(X.srcIds(f)));
}
X.openSlip = function (btn) {
  var r = REG[+btn.dataset.f]; if (!r) return; if (opener === btn && !slip.hidden) return X.closeSlip(true); X.closeSlip(); opener = btn; btn.setAttribute("aria-expanded", "true");
  slip.innerHTML = build(r.f, r.o); slip.hidden = false; slip.scrollTop = 0; slip.style.inset = "";
  if (innerWidth > 760) { var b = btn.getBoundingClientRect(), w = slip.offsetWidth, h = slip.offsetHeight, x = X.lang === "he" ? b.right - w : b.left, y = b.bottom + 10; if (y + h > innerHeight - 8) y = b.top - h - 10; if (y < 8) y = Math.max(8, innerHeight - h - 8);
    slip.style.inset = y + "px auto auto " + Math.max(8, Math.min(x, document.documentElement.clientWidth - w - 8)) + "px"; }
  slip.querySelector("h3").focus({ preventScroll: true });
};
X.closeSlip = function (back) { if (slip.hidden) return; slip.hidden = true; if (opener) { opener.setAttribute("aria-expanded", "false"); if (back && opener.isConnected) opener.focus({ preventScroll: true }); } opener = null; };
document.addEventListener("click", function (e) { var b = e.target.closest && e.target.closest("[data-f]"); if (b) { X.openSlip(b); return; } if (e.target.closest("[data-close]")) return X.closeSlip(true); if (!slip.contains(e.target)) X.closeSlip(); else if (e.target.closest('a[href^="#"]')) X.closeSlip(); });
document.addEventListener("keydown", function (e) { if (slip.hidden) return; if (e.key === "Escape") { e.preventDefault(); X.closeSlip(true); }
  if (e.key === "Tab" && slip.contains(document.activeElement)) { var l = slip.querySelectorAll("a[href],button"), a = document.activeElement; if (!e.shiftKey && a === l[l.length - 1]) { e.preventDefault(); X.closeSlip(true); } else if (e.shiftKey && (a === l[0] || a.id === "slip-t")) { e.preventDefault(); X.closeSlip(true); } } });
addEventListener("scroll", function () { if (!slip.hidden && innerWidth > 760 && opener) { var b = opener.getBoundingClientRect(); if (b.bottom < 0 || b.top > innerHeight) X.closeSlip(); } }, { passive: true });
document.addEventListener("error", function (e) { if (e.target.tagName === "IMG") e.target.remove(); }, true); document.addEventListener("load", function (e) { if (e.target.tagName === "IMG") e.target.parentNode.classList.add("ok"); }, true); // initials show until the picture is there; a broken picture leaves the initials

/* ---- clubs and players ---- */
var C = X.C = {}; D.clubs.forEach(function (c) { C[c.id] = c; });
X.cname = function (id, name) { return C[id] ? X.pick(C[id].name) : name || ""; };
var ini = function (n) { var p = String(n || "").trim().split(/\s+/); return ((p[0] || "?")[0] + (p.length > 1 ? p[p.length - 1][0] : "")).toUpperCase(); };
X.crestOf = function (u) { u = X.img(u); return u ? '<span class="crest"><img src="' + esc(u) + '" alt="" width="96" height="96" loading="lazy" decoding="async"></span>' : ""; };
/* a club of another league on this site: its own page, in its own league */
X.xhref = function (o) { return o && o.xid && (window.FM_LEAGUES || []).some(function (l) { return l.key === o.lg; }) ? "?league=" + o.lg + "#/club/" + o.xid : null; };
X.chref = function (id) { var c = C[id]; return (c && c.lg ? "?league=" + c.lg : "") + "#/club/" + encodeURIComponent(id); }; // the opening page has clubs of every league
X.crest = function (id) { var c = C[id], u = c && X.img(c.crest); return u ? '<span class="crest"><img src="' + esc(u) + '" alt="" width="96" height="96" loading="lazy" decoding="async"></span>' : ""; };
X.photo = function (p, name, id) { id = id || (p && p.ph); var w = /^c/.test(id) && D.pics[+id.slice(1)], u = X.img(p && p.photo) || (w ? X.img(w[0]) : X.fotmob && id && X.img("https://images.fotmob.com/image_resources/playerimages/" + id + ".png")); return '<span class="ph" aria-hidden="true">' + esc(ini(name || (p && p.name))) + (u ? '<img' + (w ? ' class="cm"' : "") + ' src="' + esc(u) + '" alt="" width="150" height="150" loading="lazy" decoding="async" referrerpolicy="no-referrer">' : "") + "</span>"; };
X.clubLink = function (id, name, sub) { return C[id] ? '<a class="who" href="' + esc(X.chref(id)) + '">' + X.crest(id) + "<span>" + bdi(X.cname(id)) + (sub ? '<span class="sub">' + esc(sub) + "</span>" : "") + "</span></a>" : '<span class="who">' + (name ? bdi(name) : '<span class="none">' + esc(t("unknown_club")) + "</span>") + "</span>"; };
/* one record per person, joined from squads, clauses and transfers */
var P = X.P = Object.create(null);
function person(pid, name) { var k = pid ? String(pid) : null; if (k && P[k]) return P[k]; var f = X.fold(name); if (!k) k = "x:" + f; /* tools/build.py already matched names within a club; the same name elsewhere may be someone else */ if (P[k]) return P[k]; return (P[k] = { key: k, name: name, rs: null, cl: null, tr: [] }); }
D.players.forEach(function (p) { person(p.pid, p.name).rs = p; });
D.clauses.forEach(function (c) { var o = person(c.pid, c.player); o.cl = c; c.key = o.key; if (c.ph) o.ph = c.ph; });
D.transfers.forEach(function (x) { var o = person(x.pid, x.player); o.tr.push(x); x.key = o.key; if (x.ph) o.ph = x.ph; });
Object.keys(P).forEach(function (k) { var o = P[k]; if (o.rs && o.rs.left && o.cl && o.cl.club === o.rs.club) o.cl = null; }); // the old club's clause and contract ended with the sale
X.people = Object.keys(P).map(function (k) { return P[k]; });
X.club = function (o) { return o.rs ? (o.rs.left ? null : o.rs.club) : o.cl ? o.cl.club : null; };
X.phref = function (k, lg) { return (lg ? "?league=" + lg : "") + "#/player/" + encodeURIComponent(k); };
X.who = function (o, sub, name) { return '<a class="who" href="' + esc(X.phref(o.key)) + '">' + X.photo(o.rs, name || o.name, o.ph) + "<span>" + bdi(name || o.name) + (sub ? '<span class="sub">' + sub + "</span>" : "") + "</span></a>"; };
X.pos = function (p) { if (!p) return ""; p = String(p); var g = p === "GK" ? "GK" : /^Sub$/i.test(p) ? "sub" : /^D(C|L|R|F|EF)?$/.test(p) ? "D" : /^(FW|ST|CF|LW|RW|SS|F)/.test(p) ? "F" : /^(M|DM|AM|CM|CDM|CAM)/.test(p) ? "M" : /B$|^DF/.test(p) ? "D" : null; return g ? t("p_" + g) : p; };

/* ---- transfer sums ---- */
X.winSeason = function (w) { var m = /(\d{4})(-\d\d)?/.exec(w || ""); if (!m) return ""; var y = +m[1], s = /summer/.test(w) || m[2] ? y : y - 1; return s + "-" + String(s + 1).slice(2); };
X.winName = function (w) { var m = /(\d{4}(?:-\d\d)?)/.exec(w || ""); return m ? t(/summer/.test(w) ? "w_summer" : "w_winter", { y: m[1] }) : w || t("unknown"); };
var FEE = { transfer: 1, loan: 1, option: 1 };
X.canFee = function (x) { return !!FEE[x.type] || (X.has(x.fee) && x.fee.v > 0); };
X.sum = function (list) {
  var c = list.filter(X.canFee), k = c.filter(function (x) { return X.has(x.fee); });
  if (!c.length) return { v: null, status: "none_listed", total: 0, known: 0, src: [] };
  var s = { kind: "calc", known: k.length, total: c.length, loans: c.filter(function (x) { return !X.has(x.fee) && x.type === "loan"; }).length, kinds: {}, src: [], date: D.meta.built };
  if (!k.length) { s.v = null; s.status = "undisclosed"; return s; }
  var v = 0, lo = 0, hi = 0; k.forEach(function (x) { var f = x.fee; v += f.v; lo += f.lo == null ? f.v : f.lo; hi += f.hi == null ? f.v : f.hi; s.kinds[f.kind] = (s.kinds[f.kind] || 0) + 1; s.src = s.src.concat(f.src || []); });
  if (!hi && k.length < c.length) { s.v = null; s.status = "too_few"; return s; } s.v = v; if (hi - lo > .05) { s.lo = lo; s.hi = hi; } return s;
};
X.net = function (i, o) { // received minus spent; a side with no fee at all counts as nothing known
  if (!X.has(i) && !X.has(o)) return { v: null, status: i.known + o.known ? "too_few" : i.total + o.total ? "undisclosed" : "none_listed", total: i.total + o.total, known: i.known + o.known, src: [] };
  var a = X.has(i) ? i.v : 0, b = X.has(o) ? o.v : 0, parts = []; if (X.has(i)) parts.push([t("received"), a]); if (X.has(o)) parts.push([t("spent"), b]);
  var r = { v: a - b, kind: "calc", known: i.known + o.known, total: i.total + o.total, loans: (i.loans || 0) + (o.loans || 0), tm: ((i.kinds || {}).tm || 0) + ((o.kinds || {}).tm || 0), parts: parts, src: [].concat(i.src, o.src), date: D.meta.built };
  var lo = (i.lo == null ? a : i.lo) - (o.hi == null ? b : o.hi), hi = (i.hi == null ? a : i.hi) - (o.lo == null ? b : o.lo); if (hi - lo > .05) { r.lo = lo; r.hi = hi; } return r;
};
X.flows = function (id, season) { var l = D.transfers.filter(function (x) { return X.winSeason(x.window) === season; }), a = l.filter(function (x) { var c = x.to && x.to.id; return id ? c === id : !!c; }), b = l.filter(function (x) { var c = x.from && x.from.id; return id ? c === id : !!c; }); var o = X.sum(a), i = X.sum(b); return { out: o, inn: i, net: X.net(i, o), arr: a, dep: b }; };
X.disc = function (s) { var m = s.tm || (s.kinds || {}).tm; return s.total ? esc(t("of_short", { n: s.known, t: s.total }) + (m && X.has(s) ? ", " + t("of_tm", { n: m }) : "")) : ""; };
X.fee = function (x, o) { // fee cell of a transfer; every row can show its source
  o = o || {}; var f = x.fee, l = x.player + ", " + t("fee");
  if (!X.has(f) || f.v === 0) { var st = f && f.status, e = X.has(f) ? "nofee" : X.canFee(x) ? st || "undisclosed" : "nofee"; f = { v: null, status: e, src: (f && f.src && f.src.length ? f.src : x.src) || [], date: (f && f.date) || x.date, note: f && f.note }; return X.fig(f, { label: l }); }
  if (!(f.src || []).length) f = Object.assign({}, f, { src: x.src || [] });
  return X.fig(f, { label: l, name: o.name }) + (X.has(x.fee_max) ? '<span class="sub">' + esc(t("upto")) + " " + X.fig(x.fee_max, { label: l + ", " + t("upto") }) + "</span>" : "");
};
X.route = function (x) { var s = function (o) { o = o || {}; return o.id && C[o.id] ? '<a href="' + esc(X.chref(o.id)) + '">' + X.crest(o.id) + bdi(X.cname(o.id)) + "</a>" : X.xhref(o) ? '<a href="' + esc(X.xhref(o)) + '">' + X.crestOf("assets/crests/" + o.xid + ".png") + bdi(o.name) + "</a>" : "<span>" + (o.name ? bdi(o.name) : '<span class="none">' + esc(t("noclub")) + "</span>") + "</span>"; }; return '<span class="route">' + s(x.from) + "<span>" + X.arrow + "</span>" + s(x.to) + "</span>"; };

/* ---- finance ---- */
/* figures on another basis than the rest (docs/research/finance.md); the mark is written next to the figure wherever it is shown */
var FLAG = { "athletic 2025-26 wages": "fl_squad", "sevilla 2025-26 wages": "fl_squad", "barcelona 2024-25 wages": "fl_sport", "atletico 2025-26 revenue": "fl_base", "athletic 2025-26 revenue": "fl_total", "osasuna 2026-27 budget_income": "fl_prop" };
X.flag = function (id, s, m) { var k = FLAG[id + " " + s + " " + m] || (((D.finance[id] || {})[s] || {})[m] || {}).flag; return k ? '<b class="flag">' + esc(t(k)) + "</b>" : ""; };
/* latest season with the figure; same: skip seasons on another basis */
X.latest = function (id, m, same) { var y = D.finance[id] || {}, k = Object.keys(y).sort().reverse(); for (var i = 0; i < k.length; i++) if (X.has(y[k[i]][m]) && !(same && FLAG[id + " " + k[i] + " " + m])) return { f: y[k[i]][m], s: k[i] }; return null; };

/* income to compare clubs by: the latest season without player sales in it, or the latest at all (then marked) */
X.income = function (id) { var y = D.finance[id] || {}, k = Object.keys(y).sort().reverse().filter(function (s) { return X.has(y[s].revenue) && !y[s].revenue.flag; }); return k.length ? { f: y[k[0]].revenue, s: k[0] } : X.latest(id, "revenue"); };

/* ---- table: sortable, unknown always last, cards on a phone ----
   cols: {k, label, cell(row) html, val(row) sort value, n: number column, full: whole width on a phone card, desc: first click sorts high to low} */
var TB = {}, SORT = '<svg viewBox="0 0 9 12" aria-hidden="true"><path class="u" fill="currentColor" d="M4.500 0L9 5H0z"/><path class="d" fill="currentColor" d="M4.500 12L0 7h9z"/></svg>';
X.table = function (o) { var s = TB[o.id] || {}; o.sort = s.sort && o.cols.some(function (c) { return c.k === s.sort[0]; }) ? s.sort : o.sort; o.page = o.page || 40; o.limit = innerWidth <= 760 ? Math.min(8, o.page) : o.page; /* a phone starts with eight cards */ TB[o.id] = o; return '<div data-tb="' + o.id + '">' + tb(o) + "</div>"; };
function tb(o) {
  var c = o.cols.filter(function (x) { return x.k === o.sort[0]; })[0] || o.cols[0], d = o.sort[1], rows = o.rows.map(function (r) { return [c.val(r), r]; });
  rows.sort(function (a, b) { var x = a[0], y = b[0], u = x == null || x === "", w = y == null || y === ""; if (u || w) return u - w; return (typeof x === "string" ? x.localeCompare(y, X.lang) : x - y) * d; });
  var n = rows.length; if (n <= Math.min(o.limit, o.page) * 1.4) o.limit = n; var sh = rows.slice(0, o.limit), sortable = o.cols.filter(function (x) { return x.val; });
  return '<label class="sortsel">' + esc(t("sort_by")) + '<select data-ts="' + o.id + '">' + sortable.map(function (x) { return [1, -1].map(function (q) { return '<option value="' + x.k + "|" + q + '"' + (x.k === c.k && q === d ? " selected" : "") + ">" + esc(x.label + (typeof x.val(o.rows[0]) === "string" && !x.n ? (q > 0 ? " A–Z" : " Z–A") : ", " + t(q > 0 ? "asc" : "desc"))) + "</option>"; }).join(""); }).join("") + "</select></label>" +
    '<div class="scroll" tabindex="0" role="region" aria-label="' + esc(o.label) + '"><table class="stack" role="table"><thead role="rowgroup"><tr role="row">' + o.cols.map(function (x) { return '<th role="columnheader" scope="col" class="' + (x.n ? "n" : "") + '"' + (x === c && x.val ? ' aria-sort="' + (d > 0 ? "ascending" : "descending") + '"' : "") + ">" + (x.val ? '<button type="button" data-th="' + o.id + "|" + x.k + '">' + esc(x.label) + SORT + "</button>" : esc(x.label)) + "</th>"; }).join("") + '</tr></thead><tbody role="rowgroup">' +
    sh.map(function (r) { return '<tr role="row">' + o.cols.map(function (x, i) { return i ? '<td role="cell" class="' + (x.n ? "n num" : "") + (x.full ? " full" : "") + (x.bare ? " bare" : "") + (x.wide ? " wide" : "") + (x.s ? " third" : "") + '" data-l="' + esc(x.label) + '">' + x.cell(r[1]) + "</td>" : '<th role="rowheader" scope="row">' + x.cell(r[1]) + "</th>"; }).join("") + "</tr>"; }).join("") + "</tbody></table></div>" +
    (n > sh.length ? '<p class="count">' + esc(t("shown", { a: sh.length, b: n })) + '</p><button type="button" class="btn quiet" data-tm="' + o.id + '">' + esc(t("more", { n: Math.min(o.page, n - sh.length) })) + "</button>" : "");
}
function redraw(id, sel) { var b = document.querySelector('[data-tb="' + id + '"]'); b.innerHTML = tb(TB[id]); var f = sel && b.querySelector(sel); if (f) f.focus({ preventScroll: true }); }
document.addEventListener("click", function (e) {
  var h = e.target.closest("[data-th]"), m = e.target.closest("[data-tm]"), o;
  if (h) { var q = h.dataset.th.split("|"); o = TB[q[0]]; var c = o.cols.filter(function (x) { return x.k === q[1]; })[0]; o.sort = [q[1], o.sort[0] === q[1] ? -o.sort[1] : c.desc ? -1 : 1]; redraw(q[0], '[data-th="' + h.dataset.th + '"]'); }
  if (m) { o = TB[m.dataset.tm]; var at = o.limit; o.limit += o.page; redraw(m.dataset.tm); var r = document.querySelectorAll('[data-tb="' + m.dataset.tm + '"] tbody tr')[at], a = r && r.querySelector("a,button"); if (a) a.focus({ preventScroll: true }); }
});
document.addEventListener("change", function (e) { if (e.target.matches && e.target.matches("[data-ts]")) { var id = e.target.dataset.ts, v = e.target.value.split("|"); TB[id].sort = [v[0], +v[1]]; redraw(id, "[data-ts]"); } });
})();
