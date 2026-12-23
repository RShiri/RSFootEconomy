"""Past seasons' transfers of the 20 clubs, 2020-21 to 2024-25, from Wikipedia's club-season articles (sources/wikipedia, CC BY-SA 4.0).
-> data/src/history.json: per club and season the deals, and what was paid and received where the article gives a fee.
  py tools/history.py [--check]     --check compares the totals with the private dataset (internal check: its numbers are printed, never written)"""
import collections, json, re, sys
import parse_transfers as P
from build import CLUBS, ROOT, fold
from wikitext import REF, Refs, day, links, plain, tables
SEASONS = ("2020–21", "2021–22", "2022–23", "2023–24", "2024–25")
GBP = {"2020–21": .8897, "2021–22": .8596, "2022–23": .8528, "2023–24": .8698, "2024–25": .8466}      # about the year's average rate; the note says "about"

def fb(text):
    """the old {{fb in2 player}} / {{fb out2 player}} templates, rewritten as a table"""
    for k, w, c in (("in", "from", "fcl"), ("out", "to", "tcl")):
        rows = []
        for l in text.split("\n"):
            if not l.lower().startswith("{{fb " + k + "2 player"): continue
            g = lambda n: (re.search(r"\|\s*" + n + r"\s*=(.*?)(?=\|\s*\w+\s*=|\}\}$)", l) or ["", ""])[1].strip()
            rows.append(f"|-\n|{g('p')}\n|{g(c) or g('tcl') or g('fcl')}\n|{g('type')} {g('f')} {' '.join(REF.findall(l) if not REF.groups else [m[0] for m in REF.finditer(l)])}")
        if rows: text += f"\n==={k.title()}===\n{{| class=\"wikitable\"\n|-\n!Player\n!Transferred {w}\n!Fee\n" + "\n".join(rows) + "\n|}\n"
    return text

def read(y, name):
    rec = P.load(f"{y} {name} season"); own = P.SEASON[name]
    if not rec: return None
    text = rec["text"]; refs = Refs(text); out = []
    m = re.search(r"^==+\s*Transfers", text, re.M | re.I); text = text[m.start():] if m else text              # an unclosed table higher up would swallow the first one
    text = fb(text)
    for off, head, rows in tables(text):
        H = [x.lower().strip() for x in head]; h = plain((re.findall(r"^=+\s*(.*?)\s*=+\s*$", text[:off], re.M) or [""])[-1]).lower()
        pi = next((i for i, x in enumerate(H) if x in ("player", "name")), None)
        ci = next((i for i, x in enumerate(H) if re.fullmatch(r"(transferred |transfer |loaned |moving )?(from|to)( club)?|club", x)), None)
        if pi is None or ci is None or re.search(r"return|ended|squad|players$", h): continue
        inn = H[ci].endswith(("from", "from club")) if H[ci] != "club" else h.endswith("in")
        if re.search(r"\bout\b", h): inn = False
        loan = "loan" in h; fi = [i for i, x in enumerate(H) if x in ("fee", "type", "notes") or (x == "" and i > ci)]; di = next((i for i, x in enumerate(H) if x.endswith("date")), None)
        for r in rows:
            r = r + [""] * (len(H) - len(r)); player = re.sub(r"\s*\(.*?\)", "", plain(r[pi]))
            if not player or len({plain(x) for x in r[:4]}) == 1 or re.match(r"(spending|income|total|summer|winter)", plain(r[0]).lower()): continue
            L = links(REF.sub("", r[ci])); other = P.club(L[0][1], L[0][0]) if L else P.club(plain(r[ci]))
            if other["id"] == own: continue                                              # promoted from the B team
            ft = " ".join(plain(r[i]) for i in fi); low = ft.lower(); m = next((x for x in (P.money(r[i]) for i in fi) if x), None)
            if re.search(r"loan return|end of loan|return(ed)? from|loan end|promot|retire", low): continue
            ty = "loan" if loan or re.search(r"\bloan\b", low) and not re.search(r"option|obligation|after loan", low) else "transfer"
            free = re.search(r"\bfree|end of contract|contract|mutual|released|unattached", low + " " + plain(r[ci]).lower())
            if re.search(r"\bloan\b", low) and re.search(r"option|obligation|buy[- ]?out", low) and not re.search(r"exercis|activat|trigger|after loan", low): m, free, ty = None, None, "loan"      # the price is the option's, not money paid
            v = m[0] if m else 0 if free else None; note = None
            if m and m[2] == "£": note = f"{m[3]}, converted at about £{GBP[y]} to the euro"; v = round(v / GBP[y], 1)
            elif m and m[2] == "$": v = None
            out.append({"p": player, "in": inn, "o": other["name"] if other["name"] and not re.search("free agent|unattached|released", other["name"], re.I) else None, "oid": other["id"], "ty": ty, "v": v, "note": note,
                        "ref": [P.source(c["title"], c["publisher"], c["url"], c["date"]) for c in refs.of(" ".join(r))][:2]})
    seen, l = {}, []
    for d in out:                                                                       # the same move listed twice: keep the row with a fee
        k = (fold(d["p"]), d["in"]); q = seen.get(k)
        if q is None or (q["ty"] != d["ty"]): seen[k] = d; l.append(d)
        elif q["v"] is None or (d["v"] or 0) > q["v"]: q.update(v=d["v"], note=d["note"], ref=d["ref"])
    return {"src": P.wiki(rec), "deals": l}

ALIAS = {"Samu Aghehowa": "Samu Omorodion", "Papu Gómez": "Alejandro Gómez", "Chimy Ávila": "Ezequiel Ávila"}      # the name the club-season article uses
def hand(A):
    """fees read by hand in the press (sources/history_fees_*.json): they fill a gap, correct a row, or add a deal the article leaves out"""
    n = collections.Counter(); W = {}
    for f in sorted((ROOT / "sources").glob("history_fees_*.json")):
        for x in json.loads(f.read_text(encoding="utf-8")):
            c, y = x["club"], x["season"]; h = A.get(c, {}).get(y); ref = [P.source(s["title"], s["publisher"], s["url"], s.get("date")) for s in x["src"]]
            if h is None:
                if not x.get("v"): n["no page, no fee"] += 1; continue
                W.setdefault((c, y), []).append((x, ref)); continue
            q = next((d for d in h["deals"] if d["in"] == x["in"] and P.same_player(d["p"], ALIAS.get(x["player"], x["player"]))), None)
            if q is None: q = {"p": x["player"], "in": x["in"], "o": x["other"], "oid": P.club(x["other"])["id"], "ty": "transfer"}; h["deals"].append(q); n["added"] += 1; print("added", c, y, x["player"])
            else: n["filled"] += 1
            q.update(v=x["v"], note=x.get("note"), ref=ref, own=1)
            if x.get("lo") is not None or x.get("hi") is not None: q.update(lo=x.get("lo") if x.get("lo") is not None else x["v"], hi=x.get("hi") if x.get("hi") is not None else x["v"])
    print("hand-read fees:", dict(n), "| club-seasons without an article:", {k: len(v) for k, v in W.items()})

def main():
    sys.stdout.reconfigure(encoding="utf-8"); A = {}
    for y in SEASONS:
        for n, c in P.SEASON.items():
            r = read(y, n)
            if r and len(r["deals"]) >= 5: A.setdefault(c, {})[y.replace("–", "-")] = r
    for c, ys in A.items():                                                             # a deal between two of the 20: one article's fee fills the other's gap
        for y, r in ys.items():
            for d in r["deals"]:
                if d["v"] is None and d["oid"] and y in A.get(d["oid"], {}):
                    q = next((x for x in A[d["oid"]][y]["deals"] if x["in"] != d["in"] and x["oid"] == c and P.same_player(x["p"], d["p"]) and x["v"] is not None), None)
                    if q: d["v"], d["note"], d["ref"] = q["v"], q["note"], q["ref"] + [A[d["oid"]][y]["src"]]
    hand(A)
    if "--check" in sys.argv: check(A)
    used = {s for ys in A.values() for r in ys.values() for s in [r["src"]] + [x for d in r["deals"] if d["v"] for x in d["ref"]]}
    (ROOT / "data/src/history.json").write_text(json.dumps({"sources": {k: v for k, v in P.SOURCES.items() if k in used}, "clubs": A}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("club-seasons", sum(map(len, A.values())), "of 100; sources", len(used))

def check(A):
    import pandas as pd
    N = dict(alaves=1108, athletic=621, atletico=13, barcelona=131, betis=150, celta=940, deportivo=897, elche=1531, espanyol=714, getafe=3709, levante=3368, malaga=1084, osasuna=331, racing=630, rayo=367, sevilla=368, valencia=1049, villarreal=1050); N["real-madrid"] = 418; N["real-sociedad"] = 681
    T = pd.read_csv(ROOT / "private/tm/transfers.csv.gz"); T = T[T.transfer_fee > 0]
    for c in CLUBS:
        o = []
        for y in SEASONS:
            k = y.replace("–", "-"); r = A.get(c, {}).get(k); s = f"{y[2:4]}/{y[5:]}"
            for inn, col in ((True, "to_club_id"), (False, "from_club_id")):
                t = T[(T[col] == N[c]) & (T.transfer_season == s)].transfer_fee.sum() / 1e6; d = [x for x in r["deals"] if x["in"] == inn] if r else []
                o.append(f"{sum(x['v'] or 0 for x in d):.0f}|{t:.0f}[{sum(x['v'] is not None for x in d)}/{len(d)}]" if r else f"-|{t:.0f}")
            o.append("·")
        print(f"{c:13}", " ".join(o))
if __name__ == "__main__": main()
