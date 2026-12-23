"""Our own market value: what a player would probably be sold for today, as a range.   py tools/value_model.py [--report]

Learns from about 10,000 fees paid since 2016 (a public dataset kept in private/tm, git-ignored: used for this calculation only, its numbers are
never written to the site). Steps:
 1. each valuation source gets a correction (how it sits against the reference scale) and an error size, both measured from the data
 2. a player's sources are averaged with weight 1 / error^2, so a fresher and steadier source counts more
 3. a model trained on fees learns the GAP between valuation and fee from age, position, last fee, club level (the gap, not the fee: hardly anyone is
    sold for 100m+, so a model of the fee itself pulled every star down to about 70m)
 4. the range is widened until it held for 80% of a later year's sales, then checked on sales neither step has seen
Contract length is NOT in it: the dataset has no contract dates at the time of each sale, so its effect cannot be learned here.
Writes data/src/values.json (the estimate only) and docs/research/values.json (test results)."""
import difflib, json, sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as Boost
sys.path.insert(0, str(Path(__file__).resolve().parent)); from league import HAND, L as LG, SRC as DATA, fold; import build
ROOT = Path(__file__).resolve().parent.parent; TM = ROOT / "private" / "tm"
DAY = pd.Timedelta(days=1); FEAT = ["v", "age", "sub", "pf", "pfy", "cl", "lgc", "yf"]
BIG = ["ES1", "GB1", "IT1", "L1", "FR1"]
PAR = dict(max_iter=250, learning_rate=.04, max_leaf_nodes=12, min_samples_leaf=40, l2_regularization=5, random_state=0)
# openly published lists, EUR m, read 2026-12-23
CIES = ("2026-01-09", {"Lamine Yamal": 343.1, "Kylian Mbappe": 201.3, "Jude Bellingham": 153.1, "Arda Guler": 130.3, "Pedri": 130, "Julian Alvarez": 127.5,
        "Dean Huijsen": 108.3, "Franco Mastantuono": 94.3, "Vinicius Junior": 90.3, "Pablo Barrios": 88.1, "Fermin Lopez": 87.7, "Aurelien Tchouameni": 80,
        "Alvaro Carreras": 75.3, "Giuliano Simeone": 74.3, "Rodrygo": 73.7, "Federico Valverde": 70.2, "Eric Garcia": 65.9, "Raphinha": 65.9, "Raul Asencio": 65.2,
        "Eduardo Camavinga": 64.4, "Jules Kounde": 63.7, "Alejandro Balde": 62.8})      # Cubarsi left out: the page gives him two values
FB = ("2026-02-19", {"Lamine Yamal": 286.8, "Kylian Mbappe": 232.2, "Pedri": 138.1, "Vinicius Junior": 133.3, "Jude Bellingham": 177.2, "Pau Cubarsi": 113.8, "Alvaro Carreras": 67.1})
_f = ROOT / "sources/market_lists.json"                                             # the same two pages, every league
if _f.exists(): _l = json.loads(_f.read_text(encoding="utf-8")); CIES, FB = (CIES[0], {**_l["cies"]["players"], **CIES[1]}), (FB[0], {**_l["fb"]["players"], **FB[1]})
SRC = {"v-cies": {"title": "Top 100 most valuable players (CIES Football Observatory model)", "publisher": "ESPN", "url": "https://global.espn.com/football/story/_/id/47558458/298m-lamine-yamal-top-100-most-valuable-players-where-premier-league-stars-rank", "date": "2026-01-09", "kind": "market"},
       "v-fb": {"title": "Player valuation update, February 2026", "publisher": "Football Benchmark", "url": "https://footballbenchmark.com/e/blog/28466/548895", "date": "2026-02-19", "kind": "market"},
       "v-own": {"title": "Our value model", "publisher": "RSFootEconomy", "url": "https://github.com/dcaribou/transfermarkt-datasets", "date": date.today().isoformat(), "kind": "estimate"}}

def load():
    P = pd.read_csv(TM / "players.csv.gz", parse_dates=["date_of_birth"])
    V = pd.read_csv(TM / "player_valuations.csv.gz", parse_dates=["date"]); V["date"] = V.date.astype("datetime64[ns]"); V = V[V.market_value_in_eur > 0].sort_values("date")
    T = pd.read_csv(TM / "transfers.csv.gz", parse_dates=["transfer_date"]).sort_values("transfer_date").reset_index(drop=True)
    T["transfer_date"] = T.transfer_date.astype("datetime64[ns]")
    return P, V, T

def value_at(who, when, V, tol=500):
    """index-aligned last valuation on or before `when`"""
    q = pd.DataFrame({"player_id": who.values, "when": pd.to_datetime(when).values.astype("datetime64[ns]"), "i": who.index}).sort_values("when")
    return pd.merge_asof(q, V[["player_id", "date", "market_value_in_eur", "player_club_domestic_competition_id"]], left_on="when", right_on="date",
                         by="player_id", tolerance=tol * DAY).set_index("i").reindex(who.index)

def last_fee(who, when, T):
    f = T[T.transfer_fee > 0][["player_id", "transfer_date", "transfer_fee"]].assign(d=lambda x: x.transfer_date)
    q = pd.DataFrame({"player_id": who.values, "transfer_date": pd.to_datetime(when).values.astype("datetime64[ns]"), "i": who.index}).sort_values("transfer_date")
    r = pd.merge_asof(q, f, on="transfer_date", by="player_id", allow_exact_matches=False).set_index("i").reindex(who.index)
    return np.log(r.transfer_fee), (r.transfer_date - r.d).dt.days / 365

def sales(P, V, T):
    k = T[["player_id", "to_club_id", "transfer_date"]].rename(columns={"to_club_id": "from_club_id", "transfer_date": "back"})
    m = T.reset_index().merge(k, on=["player_id", "from_club_id"])
    loans = set(m[(m.back > m.transfer_date) & ((m.back - m.transfer_date).dt.days < 400)]["index"])     # back within 400 days = a loan
    F = T[(T.transfer_fee >= 5e5) & (T.transfer_date >= "2016-06-01") & (T.transfer_date <= "2026-07-11") & ~T.index.isin(loans)]
    F = F.merge(P[["player_id", "date_of_birth", "sub_position"]], on="player_id").dropna(subset=["date_of_birth"]).reset_index(drop=True)
    F["age"] = (F.transfer_date - F.date_of_birth).dt.days / 365.25
    a = value_at(F.player_id, F.transfer_date - 3 * DAY, V); F["v"], F["lg"] = np.log(a.market_value_in_eur), a.player_club_domestic_competition_id
    F["v6"] = np.log(value_at(F.player_id, F.transfer_date - 180 * DAY, V).market_value_in_eur)
    F["pf"], F["pfy"] = last_fee(F.player_id, F.transfer_date, T)
    lv = np.log(V.market_value_in_eur).groupby([V.current_club_id, V.date.dt.year + 1]).mean().rename("cl").rename_axis(["from_club_id", "y"]).reset_index()
    F["y"] = F.transfer_date.dt.year; F = F.merge(lv, on=["from_club_id", "y"], how="left"); F["yf"] = F.y - 2016
    F["fee"] = np.log(F.transfer_fee)
    return F.dropna(subset=["v"]).reset_index(drop=True)

def encode(F):
    top = list(F.lg.value_counts().index[:14]); subs = sorted(F.sub_position.dropna().unique())
    F["lgc"] = F.lg.map({l: i for i, l in enumerate(top)}).fillna(99); F["sub"] = F.sub_position.map({s: i for i, s in enumerate(subs)})
    return top, subs

def fit(tr, cal):
    M = {q: Boost(loss="quantile", quantile=q, **PAR).fit(tr[FEAT], tr.fee - tr.v) for q in (.1, .5, .9)}
    lo, hi = M[.1].predict(cal[FEAT]) + cal.v, M[.9].predict(cal[FEAT]) + cal.v
    return M, float(max(0, np.quantile(np.maximum(lo - cal.fee, cal.fee - hi), .8)))      # how much wider the range must be to hold 80%

def predict(M, w, X):
    lo, mid, hi = (M[q].predict(X[FEAT]) + X.v.values for q in (.1, .5, .9)); return np.minimum(lo - w, mid), mid, np.maximum(hi + w, mid)

def score(p, y): e = np.exp(p - y) - 1; return {"n": len(y), "median_error": round(float(np.median(np.abs(e))), 3), "within_30": round(float((np.abs(e) < .3).mean()), 3), "bias": round(float(np.exp(np.median(p - y)) - 1), 3), "rmse_log": round(float(np.sqrt(np.mean((p - y) ** 2))), 3)}

def test(F):
    big = F[F.lg.isin(BIG) & (F.v >= np.log(1e6))]
    tr, cal, te = F[F.transfer_date < "2024-06-01"], big[(big.transfer_date >= "2024-06-01") & (big.transfer_date < "2025-06-01")], big[big.transfer_date >= "2025-06-01"]
    M, w = fit(tr, cal); out = {}
    for n, s in (("big five leagues, value 1m+", te), (LG["name"]["en"] + " sellers", te[te.lg == LG["tm"]]), ("value 40m+", te[te.v >= np.log(4e7)])):
        lo, mid, hi = predict(M, w, s)
        out[n] = {"ours": score(mid, s.fee.values), "raw valuation": score(s.v.values, s.fee.values), "range_holds": round(float(((s.fee >= lo) & (s.fee <= hi)).mean()), 3), "range_width_times": round(float(np.exp(np.median(hi - lo))), 2)}
    return out

def squad(P, V):
    """RSoccer's players matched to the dataset: birth date (Wikidata) + a shared name word, or the full name when only one active player has it"""
    R = json.loads((DATA / "rsoccer.json").read_text(encoding="utf-8")); f = HAND / "wikidata_births.json"
    born = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    act = P[(P.last_season >= 2024) & P.market_value_in_eur.notna()].copy(); act["f"] = act.name.map(fold); act["b"] = act.date_of_birth.dt.strftime("%Y-%m-%d")
    byn, byb = dict(list(act.groupby("f"))), dict(list(act.groupby("b"))); club = {c["id"]: set(fold(c["rs"]).split()) - {"real", "club", "de", "fc"} for c in R["clubs"]}
    rows = []
    for p in R["players"]:
        n = fold(p["name"]); c = byn.get({"savio": "savinho"}.get(n, n)); b = born.get(p["pid"]); hit = None
        if b and b["match"] == "name+club" and b["born"] in byb:
            g = byb[b["born"]]; g = g[g.f.map(lambda x: bool(set(x.split()) & set(n.split())))]; hit = g.iloc[0] if len(g) == 1 else None
        if hit is None and c is not None:
            g = c[c.current_club_name.fillna("").map(lambda x: bool(set(fold(x).split()) & club[p["club"]]))] if len(c) > 1 else c
            if len(g) != 1 and b: g = c[(c.date_of_birth - pd.Timestamp(b["born"])).abs() <= 3 * DAY]
            hit = g.iloc[0] if len(g) == 1 else None
        if hit is None:                                                             # Vitalii / Vitaliy Mykolenko, Savio / Savinho: at the same club, almost the same surname, one man only
            g = act[act.current_club_name.fillna("").map(lambda x: bool(set(fold(x).split()) & (club[p["club"]] - {"city", "united", "town"})))]; w = n.split()[-1]
            g = g[g.f.map(lambda x: difflib.SequenceMatcher(None, x.split()[-1], w).ratio() >= (.87 if len(n.split()) > 1 else .75) and (len(n.split()) == 1 or x[0] == n[0]))]; hit = g.iloc[0] if len(g) == 1 else None
            if hit is not None: print("near name:", p["name"], "=", hit["name"], p["club"])
        mv = (p.get("mv") or {}).get("v")
        rows.append({"pid": p["pid"], "name": p["name"], "n": n, "club": p["club"], "lg": None, "min": p["min"], "fm": np.log(mv * 1e6) if mv else np.nan,
                     "player_id": -1 if hit is None else int(hit.player_id), "dob": pd.NaT if hit is None else hit.date_of_birth, "sub_position": None if hit is None else hit.sub_position})
    # players now elsewhere on whose next sale one of the 20 clubs has a share: valued from the dataset alone
    have = {r["n"] for r in rows}; ids = {c["id"] for c in R["clubs"]}; lost = []
    for q in (build.load("clauses") or {"players": []})["players"]:
        n = fold(q["player"])
        if q["club"] in ids or n in have or not any(b.get("holder_id") in ids for b in (q.get("sellon") or []) + (q.get("buyback") or [])): continue
        g = act[act.f.map(lambda x: x == n or (len(n.split()) > 1 and set(n.split()) <= set(x.split())))]
        if len(g) != 1: g = g[g.current_club_name.fillna("").map(lambda x: bool(set(fold(x).split()) & set(fold(q["club"]).split())))]
        if len(g) != 1: lost.append(f"{q['player']} ({q['club']}, {len(g)})"); continue
        h = g.iloc[0]; have.add(n); rows.append({"pid": "o:" + n, "name": q["player"], "n": n, "club": "o:" + n, "lg": h.current_club_domestic_competition_id, "min": 0, "fm": np.nan, "player_id": int(h.player_id), "dob": h.date_of_birth, "sub_position": h.sub_position})
    if lost: print("outside, no single match:", "; ".join(lost))
    S = pd.DataFrame(rows); now = pd.Timestamp(R["generated"]); tm = value_at(S.player_id, pd.Series(now, S.index), V, 400)
    S["tm"] = np.log(tm.market_value_in_eur); S["age"] = (now - S.dob).dt.days / 365.25
    for k, (_, L) in (("ci", CIES), ("fb", FB)): S[k] = S.n.map({fold(a): np.log(b * 1e6) for a, b in L.items()})
    # a namesake: the two sources are over 12 times apart
    bad = (S.fm - S.tm).abs() > np.log(12); S.loc[bad, ["tm", "age", "player_id", "sub_position"]] = [np.nan, np.nan, -1, None]
    return S, now, int(bad.sum())

def combine(S, V, F):
    """correction and error of every source, on the scale of a fresh reference valuation"""
    band = lambda a: pd.cut(a, [0, 21, 24, 27, 30, 60], labels=False).fillna(2)
    # what half a year does to a valuation, by age AND by its level before (an 18-year-old at 1m may triple, one at 80m does not): players of the big five leagues, last two years.
    # Chosen by the old value: choosing by the new one keeps the risers and drops the fallers
    lev = lambda v: pd.cut(np.exp(v) / 1e6, [0, 1, 5, 15, 40, 1e4], labels=False).fillna(1)
    h = V[(V.date >= "2024-06-01") & V.player_club_domestic_competition_id.isin(BIG)].reset_index(drop=True)
    old = np.log(value_at(h.player_id, h.date - 180 * DAY, V).market_value_in_eur); drift = np.log(h.market_value_in_eur) - old
    h["age"] = (h.date - h.player_id.map(BORN)).dt.days / 365.25; ok = old.notna(); ab = (band(h.age) * 10 + lev(old))[ok]; dm = drift[ok].groupby(ab).median(); dv = drift[ok].groupby(ab).var()
    b = band(S.age) * 10 + lev(S.tm); b = b.where(b.isin(dm.index), 21); W, X = {}, {}
    X["tm"] = S.tm + b.map(dm); W["tm"] = 1 / b.map(dv)
    both = S.dropna(subset=["fm", "tm"]); info = {"reference": {"n": int(S.tm.notna().sum()), "error_log": round(float(b.map(dv).mean()) ** .5, 2)}}
    if len(both) > 30:                                                              # a league for which RSoccer has FotMob's values
        sl, ic = np.polyfit(both.fm, X["tm"][both.index], 1); X["fm"] = sl * S.fm + ic
        res = (X["fm"] - X["tm"])[both.index]; ev = max(float(res.var() - b[both.index].map(dv).mean()), .04)    # its own noise = the gap minus the reference's ageing
        W["fm"] = pd.Series(1 / ev, S.index); info |= {"fotmob": {"n": len(both), "slope": round(sl, 2), "median_gap": round(float(np.exp((both.fm - X["tm"][both.index]).median()) - 1), 3), "error_log": round(ev ** .5, 2)}, "reference": {"n": int(S.tm.notna().sum()), "error_log": round(float(b.map(dv).mean()) ** .5, 2)}}
    else: X["fm"], W["fm"] = S.fm, pd.Series(np.nan, S.index)
    for k in ("ci", "fb"):      # year-old lists of stars: corrected against the reference of the same month, then aged
        when = pd.Timestamp({"ci": CIES, "fb": FB}[k][0]); then = np.log(value_at(S.player_id, pd.Series(when, S.index), V, 400).market_value_in_eur); g = (S[k] - then).dropna()
        if len(g) < 6: X[k], W[k] = pd.Series(np.nan, S.index), pd.Series(np.nan, S.index); info[k] = {"n": len(g), "not_used": True}; continue        # too few to correct the list
        c, e = float(g.median()), float(g.var()); X[k] = S[k] - c + 2 * b.map(dm); W[k] = 1 / (e + 2 * b.map(dv)); info[k] = {"n": len(g), "median_gap": round(float(np.exp(c) - 1), 3), "error_log": round(e ** .5, 2)}
    X, W = pd.DataFrame(X), pd.DataFrame(W).where(pd.DataFrame(X).notna())
    S["v"] = (X * W).sum(axis=1, min_count=1) / W.sum(axis=1); S["used"] = X.notna().sum(axis=1); S["sd"] = W.sum(axis=1) ** -.5
    return S, X, info

def main():
    global BORN
    sys.stdout.reconfigure(encoding="utf-8"); P, V, T = load(); BORN = P.set_index("player_id").date_of_birth
    F = sales(P, V, T); top, subs = encode(F); rep = {"sales": len(F), "test": test(F)}
    big = F[F.lg.isin(BIG) & (F.v >= np.log(1e6))]; M, w = fit(F[F.transfer_date < "2025-06-01"], big[big.transfer_date >= "2025-06-01"])
    S, now, bad = squad(P, V); S, X, rep["sources"] = combine(S, V, F); S["pf"], S["pfy"] = last_fee(S.player_id, pd.Series(now, S.index), T)
    S["cl"] = S.groupby("club").v.transform("mean"); S["lgc"] = S.lg.map({l: i for i, l in enumerate(top)}).where(S.lg.notna(), top.index(LG["tm"])).fillna(99); S["yf"] = now.year - 2016; S["sub"] = S.sub_position.map({s: i for i, s in enumerate(subs)})
    G = S[S.v.notna()].copy(); lo, mid, hi = predict(M, w, G); extra = np.sqrt(((hi - lo) / 2.56) ** 2 + G.sd ** 2) * 1.28 - (hi - lo) / 2   # add the doubt about today's value itself
    G["lo"], G["mid"], G["hi"] = np.exp(lo - extra) / 1e6, np.exp(mid) / 1e6, np.exp(hi + extra) / 1e6
    rnd = lambda x: float(f"{x:.2g}") if x < 100 else round(x / 5) * 5.0
    names = {"tm": ("a public dataset (June 2026)", "מאגר ציבורי (יוני 2026)"), "fm": ("FotMob (December 2026)", "FotMob (דצמבר 2026)"), "ci": ("CIES (January 2026)", "CIES (ינואר 2026)"), "fb": ("Football Benchmark (February 2026)", "Football Benchmark (פברואר 2026)")}
    out = {}
    for i, r in G.iterrows():
        k = [c for c in names if pd.notna(X.at[i, c])]
        out[r.pid] = {"v": rnd(r.mid), "lo": min(rnd(r.lo), rnd(r.mid)), "hi": max(rnd(r.hi), rnd(r.mid)), "kind": "estimate", "date": now.strftime("%Y-%m-%d"), "src": ["v-own"] + [s for c, s in (("ci", "v-cies"), ("fb", "v-fb")) if c in k],
                      "used": k, "note": {"en": "Likely sale price today, our model trained on fees really paid. Valuations used: " + ", ".join(names[c][0] for c in k) + ". Contract length is not included.",
                                          "he": "מחיר מכירה סביר היום, לפי מודל שלנו שלמד ממחירים ששולמו בפועל. ההערכות שנכללו: " + ", ".join(names[c][1] for c in k) + ". אורך החוזה לא נכלל."}}
    away = {k: out.pop(k) for k in list(out) if k.startswith("o:")}; S = S[~S.pid.str.startswith("o:")]; G = G[~G.pid.str.startswith("o:")]
    rep["players"] = {"squad": len(S), "valued": len(out), "elsewhere": len(away), "two_or_more_sources": int((G.used > 1).sum()), "namesakes_dropped": bad, "no_value_500min": S[S.v.isna() & (S["min"] > 500)].name.tolist()}
    (DATA / "values.json").write_text(json.dumps({"sources": SRC, "values": out, "elsewhere": {k[2:]: v for k, v in away.items()}}, ensure_ascii=False, indent=0), encoding="utf-8")
    (ROOT / ("docs/research/values.json" if LG["key"] == "laliga" else f"docs/research/values_{LG['key']}.json")).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(rep, ensure_ascii=False, indent=1))
    if "--report" in sys.argv:
        G["fmv"] = np.exp(G.fm) / 1e6; G["tmv"] = np.exp(G.tm) / 1e6
        print(G.sort_values("mid", ascending=False)[["name", "club", "age", "fmv", "tmv", "lo", "mid", "hi", "used"]].iloc[list(range(25)) + list(range(60, len(G), 45))].round(1).to_string())
if __name__ == "__main__": main()
