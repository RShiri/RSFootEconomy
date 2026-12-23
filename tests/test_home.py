"""The opening page against the league pages: every sum, both languages, phone and desktop, and its links.   py tests/test_home.py [site address]"""
import pathlib, sys, unicodedata
from playwright.sync_api import sync_playwright
U = sys.argv[1] if len(sys.argv) > 1 else (pathlib.Path(__file__).parents[1] / "site/index.html").resolve().as_uri()
bad, err = [], []
fold = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if c.isalpha())
def ok(c, m):
    if not c: bad.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    def page(w=1300, h=900):
        g = b.new_context(viewport={"width": w, "height": h}).new_page(); g.on("pageerror", lambda e: err.append(str(e))); g.on("response", lambda r: r.status >= 400 and err.append(f"{r.status} {r.url}")); return g
    g = page(); g.goto(U); g.wait_for_timeout(500); A = g.evaluate("({l:FM.all.leagues,c:FM.clubs,k:FM_LEAGUE,f:FM.all.flow})"); ok(A["k"] == "all", "no league named should open the page of all leagues")
    near = lambda x, y: (x is None and y is None) or (x is not None and y is not None and abs(x - y) < .01)
    for l in A["l"]:                                                                      # the same sums as each league's own page
        k = l["key"]; ok(near(sum(x["v"] or 0 for x in A["f"][k].values()), l["o"]["v"]), k + ": buyers' row"); ok(near(sum(r[k]["v"] or 0 for r in A["f"].values()), l["i"]["v"]), k + ": sellers' column")
        q = page(); q.goto(f"{U}?league={k}#/"); q.wait_for_timeout(400)
        J = q.evaluate("()=>{var g=function(f){return {o:[f.out.v,f.out.known,f.out.total],i:[f.inn.v,f.inn.known,f.inn.total]}},r={'':g(X.flows(null,X.season))};X.D.clubs.forEach(function(c){r[c.id]=g(X.flows(c.id,X.season));r[c.id].r=(X.income(c.id)||{f:{}}).f.v});return r}")
        inc = g.evaluate("Object.fromEntries(FM.clubs.map(c=>[c.id,(X.income(c.id)||{f:{}}).f.v]))")
        for i, x in [("", l)] + [(c["id"], c) for c in A["c"] if c["lg"] == k]:
            for s in "oi": ok(near(x[s]["v"], J[i][s][0]) and [x[s]["known"], x[s]["total"]] == J[i][s][1:], f"{k} {i} {s}: {x[s]['v']} / {J[i][s]}")
            if i: ok(inc.get(i) == J[i].get("r"), f"{i}: income")
        ok(q.locator("#league option").count() == 6, "league list")
        z = q.evaluate("""()=>{const A=FM_ASSETS,r=[],F=FM.future;let n=0;FM.clubs.forEach(c=>{const a=A[c.id],l=F.clubs[c.id]||[],b=(F.buyback||{})[c.id]||[];if(!a){if(l.length+b.length)r.push(c.id+' missing');return}n++;
          const s=x=>+x.filter(y=>y.get&&y.get.v>0).reduce((p,y)=>p+y.get.v,0).toFixed(1);if(Math.abs(s(l)-(a.share?a.share.v:0))>.11||Math.abs(s(b)-(a.back?a.back.v:0))>.11||a.ns!==l.length||a.nb!==b.length)r.push(c.id+' sums');
          a.top.forEach(m=>{if(!X.P[m.pid||'x:'+X.fold(m.n)])r.push('no page: '+m.n)})});if(document.querySelectorAll('[data-tb="assets"] tbody tr').length!==n)r.push('rows');return r}"""); ok(not z, f"{k}: rights {z}")
    for lang in ("en", "he"):
        for w in (360, 390, 768, 1280):
            q = page(w); q.goto(f"{U}?lang={lang}"); q.wait_for_timeout(500)
            ok(q.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"), f"{lang} {w}: page wider than the screen")
            o = q.evaluate("()=>{const W=document.documentElement.clientWidth;return [...document.querySelectorAll('.top *,.head *,.bars *,.deal *,.crests a,.tops *,.stack td,.stack th')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&!e.closest('.vh')&&!e.closest('svg')&&!(W>760&&e.closest('.scroll'))&&(r.left<-1||r.right>W+1)}).map(e=>e.className+' '+e.textContent.slice(0,30)).slice(0,4)}"); ok(not o, f"{lang} {w}: outside the screen {o}")
            ok(not q.evaluate(r"/undefined|NaN|\[object|\{[a-z]+\}|aw_|\bas_/.test(document.body.innerText)"), f"{lang} {w}: raw text"); ok(q.locator(".crests a").count() == 96, "96 crests")
            ok(q.locator('[data-tb="assets-all"] tbody tr').count() in (8, 20), "first rows of the owned players"); q.locator(".flowt .fig").first.click(); ok("{" not in q.locator("#slip").inner_text() and q.locator("#slip li a").count() == 1, "slip of a sum"); q.keyboard.press("Escape")
    q = page(); q.goto(U + "#/club/betis"); q.wait_for_timeout(500); ok(q.evaluate("FM_LEAGUE") == "laliga" and "betis" in q.locator("h1").inner_text().lower(), "old La Liga link")
    q.locator(".brand").click(); q.wait_for_timeout(500); ok(q.evaluate("FM_LEAGUE") == "all", "brand goes to the opening page")
    q.locator(".crests a[title=Liverpool]").click(); q.wait_for_timeout(500); ok("liverpool" in q.locator("h1").inner_text().lower(), "crest link")
    q.select_option("#league", "all"); q.wait_for_timeout(500); ok(q.evaluate("FM_LEAGUE") == "all", "All leagues in the list")
    for i in range(3):
        n = q.locator(".deal .nm").nth(i).inner_text(); q.locator(".deal .nm").nth(i).click(); q.wait_for_timeout(500); ok(fold(q.locator("h1").inner_text()) == fold(n), f"player link {n}"); q.go_back(); q.wait_for_timeout(500)
    q.locator(".keys a").click(); q.wait_for_timeout(400); ok(q.locator(".lgl a").count() == 5, "method page"); q.locator("#lang").click(); ok(q.evaluate("document.documentElement.dir") == "rtl", "Hebrew")
print("problems", len(bad), *bad[:20], sep="\n  "); print("errors", err[:5]); sys.exit(1 if bad or err else 0)
