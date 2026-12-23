"""Past seasons' transfers of the 20 clubs, 2020-21 to 2024-25, from Wikipedia's club-season articles (sources/wikipedia, CC BY-SA 4.0).
-> data/src/history.json: per club and season the deals, and what was paid and received where the article gives a fee.
  py tools/history.py [--check]     --check compares the totals with the private dataset (internal check: its numbers are printed, never written)"""
import difflib, collections, json, re, sys
import parse_transfers as P
from league import CLUBS, HAND, KEY, ROOT, SRC, fold
from wikitext import REF, Refs, day, links, plain, tables
SEASONS = ("2020–21", "2021–22", "2022–23", "2023–24", "2024–25")
GBP = {"2020–21": .8897, "2021–22": .8596, "2022–23": .8528, "2023–24": .8698, "2024–25": .8466}      # about the year's average rate; the note says "about"

TAB = {}
def tabs(text):
    if text not in TAB: TAB[text] = list(tables(text))
    return TAB[text]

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
    text = rec["text"]; refs = Refs(text)
    m = re.search(r"^==+\s*Transfers", text, re.M | re.I); text = text[m.start():] if m else text              # an unclosed table higher up would swallow the first one
    return {"src": P.wiki(rec), "deals": parse(fb(text), refs, own, y)}

def parse(text, refs, own, y):
    out = []
    for off, head, rows in tabs(text):
        H = [x.lower().strip() for x in head]; h = plain((re.findall(r"^=+\s*(.*?)\s*=+\s*$", text[:off], re.M) or [""])[-1]).lower()
        pi = next((i for i, x in enumerate(H) if x in ("player", "name")), None)
        ci = next((i for i, x in enumerate(H) if re.fullmatch(r"(transferred |transfer |loaned |moving )?(from|to)( club)?|club", x)), None)
        if pi is None or ci is None or re.search(r"return|ended|squad|players$", h): continue
        both = [i for i, x in enumerate(H) if x in ("moving from", "moving to")]          # one table for the whole window
        inn = H[ci].endswith(("from", "from club")) if H[ci] != "club" else h.endswith("in")
        if re.search(r"\bout\b", h): inn = False
        loan = "loan" in h; fi = [i for i, x in enumerate(H) if x in ("fee", "type", "notes") or (x == "" and i > ci)]; di = next((i for i, x in enumerate(H) if x.endswith("date")), None)
        for r in rows:
            r = r + [""] * (len(H) - len(r)); player = re.sub(r"\s*\(.*?\)", "", plain(r[pi]))
            if not player or len({plain(x) for x in r[:4]}) == 1 or re.match(r"(spending|income|total|summer|winter)", plain(r[0]).lower()): continue
            if len(both) == 2:
                E = [(lambda L, x: P.club(L[0][1], L[0][0]) if L else P.club(plain(x)))(links(REF.sub("", r[i])), REF.sub("", r[i])) for i in both]
                if own not in (E[0]["id"], E[1]["id"]) or E[0]["id"] == E[1]["id"]: continue
                inn = E[1]["id"] == own; ci = both[0] if inn else both[1]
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
    return l

NAMES = {"betis": "Real Betis|Betis", "deportivo": "Deportivo La Coruña|Deportivo A Coruña"}
def lists(c, y):
    """a club's season read from Wikipedia's lists of Spanish transfers, for the seasons its own article does not cover -> (deals, windows found)"""
    a = int(y[:4]); out, got, src = [], [], []
    for w in (f"summer {a}", f"winter {y}"):
        rec = P.load(f"List of {P.LG['nation']} football transfers {w}")
        if not rec: continue
        text, refs = rec["text"], Refs(rec["text"]); W = P.wiki(rec); l = []
        if re.search(r"\{\{\s*fs player", text, re.I):
            P.DEALS.clear(); P.fs_list(f"List of {P.LG['nation']} football transfers {w}", w); seen = any((x["from"].get("id") == c or x["to"].get("id") == c) for x in P.DEALS)
            own = re.search(r"^===\s*(\[\[[^\]]*\|)?(" + NAMES.get(c, re.escape(P.EN[c]) + ("|Athletic Bilbao" if c == "athletic" else "")) + r")(\]\])?\s*===", text, re.M)
            for x in P.DEALS:
                if x["type"] not in ("transfer", "loan", "free", "release", "option"): continue
                inn = x["to"].get("id") == c
                if not inn and x["from"].get("id") != c or x["from"].get("id") == x["to"].get("id"): continue
                o = x["from"] if inn else x["to"]
                l.append({"p": x["player"], "in": inn, "o": o.get("name"), "oid": o.get("id"), "ty": "loan" if x["type"] == "loan" else "transfer", "v": 0 if x["type"] in ("free", "release") else None, "note": None, "ref": [k for k in x["src"] if k != W][:2]})
            P.DEALS.clear(); ok = bool(own)
        elif "Moving from" in text: l = parse(text, refs, c, y); ok = bool(l)
        else:
            m = re.search(r"^(==+)\s*(\[\[[^\]]*\|)?(" + NAMES.get(c, re.escape(P.EN[c]) + ("|Athletic Bilbao" if c == "athletic" else "")) + r")(\]\])?\s*==+\s*$", text, re.M); ok = bool(m)
            if m:
                e = re.search(r"^" + m[1] + r"(?!=)", text[m.end():], re.M); l = parse(text[m.end():m.end() + e.start() if e else None], refs, c, y)
        if ok: got.append(w); src.append(W); out += [dict(d, w=W) for d in l]
    return out, got, src

ALIAS = {"Samu Aghehowa": "Samu Omorodion", "Papu Gómez": "Alejandro Gómez", "Chimy Ávila": "Ezequiel Ávila"}      # the name the club-season article uses
def hand(A):
    """fees read by hand in the press (sources/history_fees_*.json): they fill a gap, correct a row, or add a deal the article leaves out"""
    n = collections.Counter(); W = {}
    for f in sorted(HAND.glob("history_fees_*.json")):
        for x in json.loads(f.read_text(encoding="utf-8")):
            c, y = x["club"], x["season"]; h = A.get(c, {}).get(y); ref = [P.source(s["title"], s["publisher"], s["url"], s.get("date")) for s in x["src"]]
            if h is None:
                if not x.get("v"): n["no page, no fee"] += 1; continue
                W.setdefault((c, y), []).append((x, ref)); continue
            q = next((d for d in h["deals"] if d["in"] == x["in"] and P.same_player(d["p"], ALIAS.get(x["player"], x["player"]))), None)
            if q is None: q = next((d for d in h["deals"] if d["in"] == x["in"] and difflib.SequenceMatcher(None, fold(d["p"]), fold(x["player"])).ratio() > .72 and (P.ckey(d["o"] or "") == P.ckey(x["other"] or "") or fold(d["p"]).split()[-1] == fold(x["player"]).split()[-1])), None)      # Mykhaylo / Mykhailo
            if q is None: q = {"p": x["player"], "in": x["in"], "o": x["other"], "oid": P.club(x["other"])["id"], "ty": "loan" if x.get("loan") else "transfer"}; h["deals"].append(q); n["added"] += 1; print("added", c, y, x["player"])
            else: n["filled"] += 1
            if x.get("loan") is not None: q["ty"] = "loan" if x["loan"] else "transfer"
            q.update(v=x["v"], note=x.get("note"), ref=ref, own=1)
            if x.get("lo") is not None or x.get("hi") is not None: q.update(lo=x.get("lo") if x.get("lo") is not None else x["v"], hi=x.get("hi") if x.get("hi") is not None else x["v"])
    print("hand-read fees:", dict(n), "| club-seasons without an article:", {k: len(v) for k, v in W.items()})

from loan_check import fix as not_loan
def main():
    sys.stdout.reconfigure(encoding="utf-8"); A = {}
    for y in SEASONS:
        for n, c in P.SEASON.items():
            r = read(y, n)
            if r and len(r["deals"]) >= 5: A.setdefault(c, {})[y.replace("–", "-")] = r
    for c in CLUBS:
        for y in SEASONS:
            k = y.replace("–", "-"); l, got, src = lists(c, y); h = A.get(c, {}).get(k)
            if h is None:
                if l and got and got[0].startswith("summer"): A.setdefault(c, {})[k] = {"src": src[0], "deals": l, "list": 1}
                print("from the lists:" if l else "nothing:", c, k, len(l), got); continue
            for d in l:                                                                 # the club's own article wins; the lists only fill a missing fee
                q = next((x for x in h["deals"] if x["in"] == d["in"] and P.same_player(x["p"], d["p"])), None)
                if q is None and KEY != "laliga": h["deals"].append({k: v for k, v in d.items() if k != "w"} | {"ref": d["ref"] + [d["w"]]}); continue      # these lists are complete tables, with a reference on every row
                if q and q["v"] is None and d["v"] and q["ty"] == d["ty"]: q.update(v=d["v"], note=d["note"], ref=d["ref"] + [d["w"]]); print("  filled", c, k, d["p"], d["v"])
    f = HAND / "history_lists.json"                                             # lists gathered by hand from the press
    for c, ys in (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).items():
        for y, r in ys.items():
            if not r["deals"]: continue
            S = lambda l: [P.source(s["title"], s["publisher"], s["url"], s.get("date")) for s in l]
            h = A.setdefault(c, {}).setdefault(y, {"src": S(r["src"])[0] if r["src"] else S(r["deals"][0]["src"])[0], "deals": [], "list": 1})
            if r.get("complete"): h.pop("list", None)
            for x in r["deals"]:
                o = P.club(x["other"] or ""); own = S(x["src"]); d = {"p": x["player"], "in": x["in"], "o": o["name"] or None, "oid": o["id"], "ty": x["type"], "v": x["v"], "note": x.get("note"), "ref": own or S(r["src"])[:2], "own": 1}
                if o["id"] == c: continue
                if x.get("lo") is not None or x.get("hi") is not None: d.update(lo=x["lo"] if x.get("lo") is not None else x["v"], hi=x["hi"] if x.get("hi") is not None else x["v"])
                q = next((q for q in h["deals"] if q["in"] == x["in"] and P.same_player(q["p"], x["player"])), None)
                if q is None: h["deals"].append(d)
                elif q["v"] is None and d["v"] is not None: q.update(d)
    for c, ys in A.items():                                                             # a deal between two of the 20: one article's fee fills the other's gap
        for y, r in ys.items():
            for d in r["deals"]:
                if d["v"] is None and d["oid"] and y in A.get(d["oid"], {}):
                    q = next((x for x in A[d["oid"]][y]["deals"] if x["in"] != d["in"] and x["oid"] == c and P.same_player(x["p"], d["p"]) and x["v"] is not None), None)
                    if q: d["v"], d["note"], d["ref"] = q["v"], q["note"], q["ref"] + [A[d["oid"]][y]["src"]]
    for c, ys in A.items():                                                             # one man under two spellings (Illia / Illya, Thomas / Tom): same clubs, same surname, same initial
        for y, r in ys.items():
            for d in list(r["deals"]):
                q = next((x for x in r["deals"] if x is not d and x["in"] == d["in"] and x["ty"] == d["ty"] and x["o"] == d["o"] and d["o"] and fold(x["p"]).split()[-1:] == fold(d["p"]).split()[-1:] and fold(x["p"])[:1] == fold(d["p"])[:1] and len(fold(d["p"]).split()) > 1), None)
                if q and r["deals"].index(q) < r["deals"].index(d):
                    if q["v"] is None: q.update(v=d["v"], note=d["note"], ref=d["ref"])
                    r["deals"].remove(d); print("one man, two spellings:", c, y, q["p"], "/", d["p"])
    for c, y, p in (("betis", "2020-21", "Giovani Lo Celso"),):                         # bought in January 2020 (Tottenham's own statement), printed in the next season's article
        if c in A: A[c][y]["deals"] = [d for d in A[c][y]["deals"] if d["p"] != p]
    hand(A)
    for c, ys in A.items():                                                             # one deal, one fee: what was read by hand on one side holds for the other club of the league too
        for y, r in ys.items():
            for d in r["deals"]:
                q = d.get("own") and d["oid"] and next((x for x in A.get(d["oid"], {}).get(y, {"deals": []})["deals"] if x["in"] != d["in"] and x["oid"] == c and P.same_player(x["p"], d["p"])), None)
                if q and not q.get("own") and q["v"] != d["v"]: print("same fee on both sides:", c, y, d["p"], q["v"], "->", d["v"]); q.update({k: d[k] for k in ("v", "lo", "hi", "note", "ref") if k in d})
    T = json.loads((SRC / "transfers.json").read_text(encoding="utf-8"))["transfers"]
    for c, ys in A.items():                                                             # agreed in one season, done in the next: count it once, in the later one
        late = {y: [(d["p"], d["in"], d["v"]) for d in r["deals"] if d["v"]] for y, r in ys.items()}
        late["2025-26"] = [(t["player"], t["to"].get("id") == c, t["fee"]["v"]) for t in T if t["window"] in ("2025-summer", "2026-winter") and c in (t["from"].get("id"), t["to"].get("id")) and (t.get("fee") or {}).get("v")]
        for y, r in ys.items():
            z = late.get(f"{int(y[:4]) + 1}-{int(y[:4]) + 2 - 2000}", [])
            twice = [d for d in r["deals"] if d["v"] and any(q[1] == d["in"] and abs(q[2] - d["v"]) <= .15 * d["v"] and P.same_player(q[0], d["p"]) for q in z)]
            for d in twice: r["deals"].remove(d); print("counted a season later:", c, y, d["p"], d["v"])
    for ys in A.values():
        for y, r in ys.items():
            for d in list(r["deals"]):
                z = d["ty"] == "loan" and d["v"] and not d.get("own") and not_loan(y, d["p"])
                if not z: continue
                twin = next((x for x in r["deals"] if x is not d and x["ty"] == "transfer" and x["in"] == d["in"] and P.same_player(x["p"], d["p"])), None)
                if z == "bought" and not twin: d["ty"] = "transfer"
                else: d["v"] = None; d.pop("lo", None); d.pop("hi", None); d["note"] = None
    for ys in A.values():                                                               # a fee whose only sources are pages we do not show figures from is unknown
        for r in ys.values():
            for d in r["deals"]:
                k = [s for s in d.get("ref") or [] if not re.search("transfermarkt|sofifa|capology|spotrac", (P.SOURCES[s]["url"] + P.SOURCES[s]["publisher"]).lower())]
                if d["v"] and d.get("ref") and not [s for s in k if "wikipedia" not in P.SOURCES[s]["url"]] and len(k) < len(d["ref"]): print("fee dropped, source not usable:", d["p"], d["v"]); d["v"] = None
                if d.get("ref"): d["ref"] = k
    if "--check" in sys.argv: check(A)
    used = {s for ys in A.values() for r in ys.values() for s in [r["src"]] + [x for d in r["deals"] for x in d.get("ref") or []]}
    (SRC / "history.json").write_text(json.dumps({"sources": {k: v for k, v in P.SOURCES.items() if k in used}, "clubs": A}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("club-seasons", sum(map(len, A.values())), "of", len(CLUBS) * len(SEASONS), "; sources", len(used))

def check(A):
    import pandas as pd
    N = {c["id"]: c["tm"] for c in P.LG["clubs"]}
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
