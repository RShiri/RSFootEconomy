/* Router, language switch, filters. */
(function () {
"use strict";
var X = window.X, t = X.t, esc = X.esc, main = document.getElementById("main"), NAV = [["", "nav_home"], ["clubs", "nav_clubs"], ["transfers", "nav_transfers"], ["clauses", "nav_clauses"], ["method", "nav_method"]], first = true;
function parse() { var h = location.hash.replace(/^#\/?/, ""), i = h.indexOf("?"), q = {}, p = (i < 0 ? h : h.slice(0, i)).split("/"), d = function (s) { try { return decodeURIComponent(s); } catch (e) { return s; } }; if (i >= 0) h.slice(i + 1).split("&").forEach(function (s) { var j = s.indexOf("="); if (j > 0) q[d(s.slice(0, j))] = d(s.slice(j + 1).replace(/\+/g, " ")); }); return { p: p[0] || "home", a: d(p.slice(1).join("/")), q: q }; }
var ALL = window.FM_LEAGUE === "all", HOME = location.pathname;
function leagues() { var L = window.FM_LEAGUES || []; return ALL || L.length < 2 ? "" : '<label class="lgs"><span class="vh">' + esc(t("league")) + '</span><select id="league">' + [{ key: "all", name: { en: t("aw_all"), he: t("aw_all") } }].concat(L).map(function (l) { return '<option value="' + esc(l.key) + '"' + (l.key === window.FM_LEAGUE ? " selected" : "") + ">" + esc(l.name[X.lang]) + "</option>"; }).join("") + "</select></label>"; }
function toLeague(k) { if (k === "all") { location.href = HOME; return; } var r = parse(), p = NAV.some(function (n) { return n[0] === r.p; }) ? r.p : r.p === "club" ? "clubs" : ""; location.href = "?league=" + k + "#/" + p; }
document.addEventListener("change", function (e) { if (e.target.id === "league") toLeague(e.target.value); });
function shell(r) {
  document.documentElement.lang = X.lang; document.documentElement.dir = X.lang === "he" ? "rtl" : "ltr"; document.getElementById("skip").textContent = t("skip");
  var cur = r.p === "home" ? "" : r.p === "club" ? "clubs" : r.p;
  document.getElementById("top").innerHTML = '<div class="wrap"><a class="brand" href="' + (ALL ? "#/" : esc(HOME)) + '" translate="no"><bdi>RSFoot<b>Economy</b></bdi></a><nav class="nav" aria-label="' + esc(t("nav_label")) + '"' + (ALL ? ' data-all' : "") + ">" + (ALL ? (window.FM_LEAGUES || []).map(function (l) { return '<a href="?league=' + l.key + '#/"><span>' + esc(l.name[X.lang]) + "</span></a>"; }).join("") : NAV.map(function (n) { return '<a href="#/' + n[0] + '"' + (n[0] === cur ? ' aria-current="page"' : "") + "><span>" + esc(t(n[1])) + "</span></a>"; }).join("")) + '</nav>' + leagues() + '<button type="button" class="lang" id="lang" lang="' + (X.lang === "he" ? "en" : "he") + '" aria-label="' + esc(t("lang") + ", " + t("lang_label")) + '">' + esc(t("lang")) + "</button></div>";
  document.getElementById("foot").innerHTML = '<div class="wrap"><p>' + esc(t("foot")) + "</p><p>" + '<a href="#/method">' + esc(t("me_credit")) + ": Wikipedia CC BY-SA 4.0, RSoccer" + (X.psr ? ", PSRwatch" : "") + (X.fotmob ? ", FotMob" : "") + "</a></p><p class=\"by\"><a href=\"https://rshiri.github.io/\">" + esc(t("foot_by")) + '</a><a href="https://github.com/RShiri/RSFootEconomy">' + esc(t("foot_code")) + "</a></p></div>";
}
function render(keep) {
  var r = parse(), y = scrollY; if (ALL && r.p !== "home" && r.p !== "method") { location.replace("?league=laliga" + location.hash); return; } X.closeSlip(); X.REG.length = 0; X.scatterReset(); shell(r);
  var f = !X.D.clubs.length ? X.PG.nodata : r.p !== "part" && Object.prototype.hasOwnProperty.call(X.PG, r.p) ? X.PG[r.p] : X.PG.nf, o = f(r.a, r.q);
  main.innerHTML = o.html; document.title = (o.title ? o.title + " | " + X.t("lgn_only") + " | " : "") + "RSFootEconomy"; X.drawCharts();
  if (keep) scrollTo(0, y); else if (!first) { scrollTo(0, 0); var h = main.querySelector("h1"); if (h) h.focus({ preventScroll: true }); } first = false;
}
function setQ(ch) { var r = parse(); Object.keys(ch).forEach(function (k) { if (ch[k]) r.q[k] = ch[k]; else delete r.q[k]; }); var s = Object.keys(r.q).map(function (k) { return encodeURIComponent(k) + "=" + encodeURIComponent(r.q[k]); }).join("&"); history.replaceState(null, "", "#/" + r.p + (r.a ? "/" + encodeURIComponent(r.a) : "") + (s ? "?" + s : "")); return parse(); }
function part(r) { var b = main.querySelector("[data-part]"); if (!b) return render(true); X.closeSlip(); X.scatterReset(); b.innerHTML = X.PG.part[b.dataset.part](r.q); X.drawCharts(); }
var timer; function apply(form) { var o = {}; Array.prototype.forEach.call(form.elements, function (e) { if (e.name) o[e.name] = e.value.trim(); }); part(setQ(o)); }
document.addEventListener("input", function (e) { var f = e.target.closest("[data-filters]"); if (f && e.target.tagName === "INPUT") { clearTimeout(timer); timer = setTimeout(function () { if (f.isConnected) apply(f); }, 180); } });
document.addEventListener("change", function (e) { var f = e.target.closest("[data-filters]"); if (f && e.target.tagName === "SELECT") { var n = e.target.name; apply(f); var g = main.querySelector('[data-filters] select[name="' + n + '"]'); if (g && document.activeElement !== g) g.focus({ preventScroll: true }); } });
document.addEventListener("submit", function (e) { e.preventDefault(); });
document.addEventListener("reset", function (e) { e.preventDefault(); Array.prototype.forEach.call(e.target.elements, function (x) { if (x.name) { x.value = ""; if (x.name === "w") Array.prototype.forEach.call(x.options, function (p) { if (p.defaultSelected) p.selected = true; }); } }); part(setQ({ q: "", w: "", club: "", type: "", min: "", show: "", year: "" })); });
document.addEventListener("click", function (e) {
  if (e.target.closest("#lang")) { X.lang = X.lang === "he" ? "en" : "he"; try { localStorage.setItem("fm-lang", X.lang); } catch (x) {} if (/[?&]lang=/.test(location.search)) try { history.replaceState(null, "", HOME + (ALL ? "" : "?league=" + window.FM_LEAGUE) + location.hash); } catch (x) {} render(true); document.getElementById("lang").focus({ preventScroll: true }); return; }
  if (e.target.closest("#skip")) { e.preventDefault(); main.focus(); return; }
  var g = e.target.closest("[data-go]"), q = e.target.closest("[data-q]");
  if (g) { var s = document.getElementById(g.dataset.go); s.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); s.focus({ preventScroll: true }); }
  if (q) { var kv = q.dataset.q.split("="), o = {}; o[kv[0]] = kv[1]; var r = setQ(o); part(r); var b = document.querySelector('[data-q^="' + kv[0] + "=" + '"][aria-pressed="true"]') || document.querySelector('[data-q="' + kv[0] + "=" + kv[1] + '"]'); if (b) b.focus({ preventScroll: true }); }
});
addEventListener("hashchange", function () { render(); });
render();
})();
