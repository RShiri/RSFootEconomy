"""Wikipedia's transfer lists and club-season articles (sources/wikipedia/) + fees read by hand (sources/transfer_fees.json)
-> data/src/transfers.json, the clubs of one league (FM_LEAGUE) only.   py tools/parse_transfers.py [--todo]
Order of trust for a fee: the hand-read file (club statement or press article), then the season article / foreign list that
carries a reference, then one without. Every other figure found stays in the note (and in lo/hi when it really differs)."""
import hashlib, json, re, sys
from datetime import date
from league import CLUBS, HAND, KEY, LEAGUES, L as LG, ROOT, SRC, WP, fold
from wikitext import Refs, day, links, plain, tables, REF
# ECB euro reference rates (pounds per euro)
RATE = {"2025-summer": (0.86650, "2025-08-01"), "2026-winter": (0.86740, "2026-01-15"), "2026-summer": (0.85633, "2026-08-03")}
SEASON = {c["wiki"]: c["id"] for c in LG["clubs"]}
EN = {c["id"]: c["en"] for c in LG["clubs"]}
def names(l): return {fold(n): c["id"] for c in l["clubs"] for n in (c["wiki"], c["en"], c["rs"], *c["aliases"])}
IDS, RESERVE = names(LG), {n: c["id"] for c in LG["clubs"] for n in c["reserves"]}
ELSE = {n: (k, i) for k, l in LEAGUES.items() if k != KEY for n, i in names(l).items()}      # clubs of the other covered leagues
ELSE_EN = {c["id"]: (c["en"], l["country"]) for l in LEAGUES.values() for c in l["clubs"]}
COUNTRY = {k: v for v, ks in {
 "ESP": "cordoba|leganes|mirandes|andorra|girona|castellon|almeria|cadiz|eldense|burgos|oviedo|mallorca|granada|sporting de gijon|sporting gijon|valladolid|sabadell|las palmas|zaragoza|ceuta|cultural y deportiva leonesa|cultural leonesa|huesca|pontevedra|teruel|extremadura|talavera de la reina|gimnastic de tarragona|gimnastic|ponferradina|eibar|juventud de torremolinos|cartagena|racing de ferrol|deportivo aragon|barakaldo|hercules|albacete|arenas de getxo|arenas|tarazona|recreativo de huelva|marbella|real aviles industrial|aviles industrial|aviles|lugo|tenerife|antequera|algeciras|murcia|merida|cacereno|unionistas|ourense|ibiza|sant andreu|europa|alcorcon|atletico sanluqueno|linares|villarrobledo|zamora|arenteiro|amorebieta|real union|sestao river|gernika",
 "ENG": "west ham united|tottenham hotspur|tottenham|aston villa|arsenal|manchester city|newcastle united|liverpool|manchester united|hull city|crystal palace|wolverhampton wanderers|brighton and hove albion|brighton hove albion|brighton|leeds united|bournemouth|fulham|burnley|ipswich town|birmingham city|west bromwich albion|everton|chelsea|sunderland|blackburn rovers|nottingham forest|leicester city|middlesbrough|brentford|southampton|watford|sheffield united|coventry city|norwich city|stoke city|wrexham|derby county|swansea city|portsmouth|charlton athletic|preston north end|queens park rangers|oxford united|bristol city|millwall",
 "SCO": "rangers|celtic|aberdeen|hibernian|heart of midlothian",
 "ITA": "fiorentina|udinese calcio|udinese|juventus|roma|venezia|como 1907|como|torino|lazio|napoli|genoa|cagliari calcio|cagliari|sassuolo calcio|sassuolo|cremonese|inter milan|internazionale|milan|ascoli calcio 1898|ascoli|hellas verona|atalanta|bologna|parma|pisa|lecce|empoli|sampdoria|palermo|bari|monza|spezia|frosinone|modena|cesena|catanzaro",
 "FRA": "paris saint germain|lorient|monaco|olympique marseille|olympique de marseille|marseille|pau|olympique lyonnais|lyon|lille|dunkerque|stade brestois 29|brest|stade rennais|rennes|metz|le havre|saint etienne|strasbourg alsace|strasbourg|lens|rodez|paris|toulouse|nice|nantes|angers|montpellier|reims|auxerre|bastia|guingamp|caen|amiens|troyes",
 "GER": "bayer leverkusen|bayer 04 leverkusen|borussia dortmund|bayern munich|bayern munich ii|bochum|wolfsburg|leipzig|stuttgart|werder bremen|darmstadt 98|1 koln|koln|1 union berlin|union berlin|st pauli|eintracht frankfurt|borussia monchengladbach|hoffenheim|mainz 05|1 fsv mainz 05|augsburg|freiburg|hamburger|schalke 04|1 heidenheim|hertha|1 nurnberg|hannover 96|1 kaiserslautern|holstein kiel|1 magdeburg|preussen munster",
 "POR": "sporting lisbon|sporting cp|sporting|benfica|braga|penafiel|academico de viseu|porto|torreense|academica de coimbra|maritimo|estrela da amadora|famalicao|alverca|rio ave|avs futebol|avs|tondela|leixoes|vizela|arouca|vitoria de guimaraes|vitoria guimaraes|estoril praia|estoril|gil vicente|casa pia|moreirense|santa clara|nacional madeira|chaves|farense|boavista|portimonense|felgueiras|feirense|vitoria",
 "NED": "utrecht|ajax|az alkmaar|az|psv eindhoven|psv|de graafschap|feyenoord|excelsior rotterdam|excelsior|almere city|nec nijmegen|nec|twente|go ahead eagles|heerenveen|sparta rotterdam|groningen|zwolle|pec zwolle|fortuna sittard|heracles almelo|volendam|telstar|willem ii",
 "BEL": "anderlecht|club nxt|royal antwerp|antwerp|club brugge|genk|lommel|gent|standard liege|union saint gilloise|charleroi|westerlo|oh leuven|mechelen|cercle brugge|dender|sint truiden|zulte waregem|la louviere|raal la louviere|beveren|eupen",
 "TUR": "eyupspor|fenerbahce|trabzonspor|kasimpasa|galatasaray|besiktas|istanbul basaksehir|goztepe|samsunspor|antalyaspor|caykur rizespor|alanyaspor|konyaspor|fatih karagumruk|gaziantep|kayserispor|genclerbirligi|kocaelispor|amedspor|amed|erzurumspor|corum",
 "GRE": "panathinaikos|aris thessaloniki|aris|volos|aek athens|olympiacos|paok|atromitos|ofi|asteras tripolis|levadiakos|kifisia|panetolikos",
 "KSA": "al hilal|al okhdood|al nassr|al kholood|al ahli saudi|al ahli|al ittihad|al qadsiah|al shabab|al ettifaq|al fateh|al taawoun|neom|al fayha|al riyadh|al najma|al hazem|damac|al khaleej|al diriyah|diriyah",
 "UAE": "al wahda|al ain|al jazira|al wasl|shabab al ahli|sharjah|al nasr|khor fakkan|ajman|baniyas|kalba",
 "QAT": "al gharafa|al wakrah|al duhail|al shamal|al sadd|al arabi|al rayyan|qatar|al ahli doha|umm salal",
 "EGY": "al ahly|zamalek|pyramids", "ISR": "maccabi tel aviv|hapoel be er sheva|maccabi haifa|hapoel tel aviv|beitar jerusalem", "MAS": "johor darul ta zim", "JPN": "tokyo|vissel kobe|kawasaki frontale|urawa red diamonds",
 "USA": "orlando city|chicago fire|san diego|houston dynamo|atlanta united|columbus crew|inter miami|new york city|minnesota united|los angeles|la galaxy|austin|dallas|new york red bulls|seattle sounders|portland timbers|sporting kansas city|real salt lake|philadelphia union|charlotte|nashville|dc united|colorado rapids|san jose earthquakes|new england revolution|st louis city|fc cincinnati|cincinnati|carolina ascent|phoenix rising",
 "CAN": "montreal|toronto|vancouver whitecaps", "MEX": "america|queretaro|monterrey|pumas unam|unam|tigres uanl|toluca|atletico san luis|pachuca|leon|cruz azul|guadalajara|santos laguna|atlas|necaxa|tijuana|puebla|juarez|mazatlan",
 "ARG": "river plate|rosario central|independiente|banfield|aldosivi|defensa y justicia|racing avellaneda|racing club de avellaneda|racing|talleres de cordoba|talleres|velez sarsfield|boca juniors|estudiantes de la plata|estudiantes|lanus|san lorenzo|argentinos juniors|belgrano|huracan|gimnasia la plata|union santa fe|instituto|newell s old boys|tigre|barracas central|platense|central cordoba|independiente rivadavia|sarmiento",
 "BRA": "fortaleza|fortaleza esporte clube|internacional|fluminense|botafogo|flamengo|atletico mineiro|palmeiras|corinthians|sao paulo|santos|gremio|cruzeiro|vasco da gama|bahia|red bull bragantino|vitoria ba|athletico paranaense|coritiba|remo|mirassol|sport recife|ceara|juventude|chapecoense|clube atletico mineiro",
 "URU": "nacional|penarol|liverpool montevideo|defensor sporting|danubio", "COL": "atletico nacional|millonarios|america de cali|deportivo cali|junior|independiente santa fe|independiente medellin", "ECU": "independiente del valle|ldu quito|barcelona guayaquil|emelec", "CHI": "colo colo|universidad de chile|universidad catolica", "PAR": "olimpia|cerro porteno|libertad", "PER": "alianza lima|universitario|sporting cristal",
 "RUS": "spartak moscow|zenit saint petersburg|cska moscow|lokomotiv moscow|dynamo moscow|krasnodar|rubin kazan", "UKR": "dynamo kyiv|shakhtar donetsk", "CRO": "istra 1961|hajduk split|dinamo zagreb|rijeka|osijek", "SRB": "partizan|red star belgrade", "SVK": "slovan bratislava|spartak trnava", "POL": "motor lublin|gornik zabrze|widzew lodz|jagiellonia bialystok|legia warsaw|lech poznan|rakow czestochowa|pogon szczecin|wisla krakow|cracovia",
 "HUN": "kispest honved|debreceni|ferencvaros|debrecen|puskas akademia", "SUI": "grasshopper club zurich|grasshopper|young boys|basel|zurich|lugano|servette|lausanne sport|luzern|sion|st gallen|winterthur|yverdon sport", "AUT": "red bull salzburg|sturm graz|rapid wien|austria wien|lask", "SWE": "gais|goteborg|ifk goteborg|sirius|sirius fotboll|ik sirius fotboll|malmo|aik|hammarby|djurgarden|hacken|elfsborg",
 "DEN": "lyngby|lyngby boldklub|copenhagen|midtjylland|brondby|nordsjaelland|aarhus|agf|silkeborg|randers|viborg", "NOR": "bodo glimt|molde|rosenborg|brann|viking", "CZE": "slavia prague|sparta prague|viktoria plzen", "ROU": "fcsb|cfr cluj|universitatea craiova|rapid bucuresti|farul constanta", "BUL": "ludogorets razgrad|levski sofia|cska sofia", "CYP": "apoel|omonia|pafos|aek larnaca|aris limassol|anorthosis famagusta|apollon limassol", "AND": "", "MAR": "wydad|raja casablanca|as far", "KAZ": "kairat|astana", "AUS": "sydney|melbourne victory|melbourne city|western sydney wanderers|auckland", "IND": "goa|mohun bagan", "CHN": "shanghai port|shanghai shenhua|beijing guoan|shandong taishan", "SVN": "olimpija ljubljana|celje|maribor", "FIN": "hjk", "GEO": "dinamo tbilisi", "THA": "buriram united", "IDN": "persib bandung"}.items() for k in ks.split("|") if k}
COUNTRY.update({"asante kotoko": "GHA", "sarajevo": "BIH", "qarabag": "AZE", "elfsborg": "SWE", "kyoto sanga": "JPN", "dunkerque": "FRA", "juventus next gen": "ITA", "widzew": "POL",
                "west ham": "ENG", "inter": "ITA", "verona": "ITA", "basconia": "ESP", "tigres": "MEX", "psv": "NED"})
COUNTRY["andorra"] = "ESP"; COUNTRY["swansea city"] = "WAL"; COUNTRY["wrexham"] = "WAL"
DROP = set("fc cf afc sc ud cd rc rcd ca cr sk sl ssc us ss ac as sv vfl vfb rb rsc fk nk hnk gnk bk sd ad ce se sk krc kaa ogc bsc losc osc s c f a l k j d u g cfc ec bc the football club kv 1901 ik ifk vsc sad ussc ff ea acf efc rsc de".split())
DAYS = {"01": 0}

def ckey(name):
    w = fold(name).split()
    k = " ".join(x for x in w if x not in DROP or (x == "de" and w[0] != "de" and w[-1] != "de"))
    return k or fold(name)

def club(name, link=None):
    """-> {name, id, country, reserve}"""
    n = re.sub(r"\s*\((?:football|soccer|association football)\)", "", name or "").strip()
    for x in (link, n):
        if not x: continue
        x = re.sub(r"\s*\((?:football|soccer|association football)\)", "", x); f = fold(x)
        if f in RESERVE: return {"name": n, "id": RESERVE[f], "country": LG["country"], "reserve": True}
        i = IDS.get(f) or IDS.get(ckey(x))
        if i: return {"name": EN[i], "id": i, "country": LG["country"]}
    for x in (link, n):
        if not x: continue
        m = re.fullmatch(r"(.+?) (?:u ?\d\d|under \d\ds?|reserves(?: and academy)?|reserves|academy|youth)", fold(x)); i = m and (IDS.get(m[1]) or IDS.get(ckey(m[1])))
        if i: return {"name": n, "id": i, "country": LG["country"], "reserve": True}
        e = ELSE.get(fold(x)) or ELSE.get(ckey(x))
        if e: return {"name": ELSE_EN[e[1]][0], "id": None, "country": ELSE_EN[e[1]][1], "lg": e[0], "xid": e[1]}
    c = next((COUNTRY[k] for x in (link, n) if x for k in (ckey(x), fold(x), re.sub(r"^(real|usl|gd|if) ", "", ckey(x)), ckey(x).split()[0]) if k in COUNTRY), None)
    return {"name": n, "id": None, "country": c}

SOURCES, UNKNOWN = {}, {}
OFFICIAL = re.compile(LG["official"])
def source(title, publisher, url, d, kind=None):
    k = "w-" + hashlib.sha1(url.encode()).hexdigest()[:8]
    host = re.sub(r"^https?://([^/]+).*", r"\1", url)
    if k not in SOURCES: SOURCES[k] = {"title": title, "publisher": publisher, "url": url, "date": d, "kind": kind or ("official" if OFFICIAL.search(host) else "press")}
    return k
def wiki(rec): return source("Wikipedia: " + rec["title"], "Wikipedia (CC BY-SA 4.0)", rec["url"], rec["timestamp"][:10], "press")
def cites(refs, raw): return [source(c["title"], c["publisher"], c["url"], c["date"]) for c in refs.of(raw)]

def money(s):
    """'€70M + €10M variables' -> (v, max, orig currency text) in millions of the currency; None when there is no amount"""
    t = plain(s).replace("\u00a0", " ")
    m = re.findall(r"([€£$])?\s?~?\s?(\d[\d.,]*)\s*(m\b|million|mill\.?|k\b|M\b|K\b)?", t)
    out, cur = [], None
    for c, n, u in m:
        if not c and not u and len(n) < 6: continue
        n = n.strip(".,"); x = float(n.replace(",", "")) if re.fullmatch(r"\d{1,3}(,\d{3})+|\d+(\.\d+)?", n) else None
        if x is None: continue
        u = u.lower(); x = x / 1000 if u == "k" else x if u else x / 1e6
        cur = cur or c or "€"; out.append(x)
    if not out: return None
    return round(out[0], 3), (round(sum(out[:2]), 3) if len(out) > 1 and "+" in t else None), cur, t

DEALS = []
TK = lambda n: fold(re.sub(r"\(.*?\)", "", n))
NICK = {"savinho": "savio", "ally": "mbwana", "alex": "alejandro", "rodri": "rodrigo", "javi": "javier", "nico": "nicolas", "dani": "daniel", "santi": "santiago", "manu": "manuel", "fran": "francisco", "rafa": "rafael", "yusi": "youssef enriquez"}
def same_player(a, b):
    x, y = (" ".join(NICK.get(q, q) for q in TK(n).split()) for n in (a, b))
    if x == y or x.replace(" ", "") == y.replace(" ", ""): return True
    p, q = set(x.split()), set(y.split())
    return p <= q or q <= p
def side(c): return c["id"] or (ckey(c["name"]) if c["name"] else None)
def find(w, player, frm, to, end):
    """the deal already recorded: same window, same player, and one of the 20 on the same side (a club sells a man once a window)"""
    for t in DEALS:
        if t["window"] != w or (t["type"] == "loan-end") != end or not same_player(t["player"], player): continue
        if any(a["id"] and a["id"] == b["id"] for a, b in ((t["from"], frm), (t["to"], to))):
            x = [(a["name"], b["name"]) for a, b in ((t["from"], frm), (t["to"], to)) if side(a) != side(b) and a["name"] and b["name"]]
            if x: MERGED.add(f"{w} {t['player']}: {x[0][0]} = {x[0][1]}")
            return t
    return None
MERGED = set()
NONE = {"name": None, "id": None, "country": None}

def add(w, player, pos, frm, to, typ, d, src, prev=None, note=None):
    t = find(w, player, frm, to, typ == "loan-end")
    if not t and typ != "loan-end" and prev and frm["id"]: pass
    if not t:
        t = {"id": None, "date": d, "window": w, "player": re.sub(r"\s*\(.*?\)", "", player), "pid": None, "pos": pos, "from": frm, "to": to, "type": typ, "fee": None, "fee_max": None, "src": [], "_f": []}
        DEALS.append(t)
    else:
        if not t["to"]["name"] and to["name"]: t["to"] = to; t["type"] = typ
        if not t["from"]["name"] and frm["name"]: t["from"] = frm
        if t["type"] == "transfer" and typ in ("free", "option", "loan"): t["type"] = typ
        t["date"] = t["date"] or d; t["pos"] = t["pos"] or pos
    if prev: t["previously_on_loan"] = prev
    t["src"] += [s for s in src if s not in t["src"]]
    return t

def load(name):
    f = WP / (name.replace("–", "-").replace(" ", "_") + ".json")
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None

def fs_list(name, w):
    """lists written with {{fs player}}: one heading per club, In and Out"""
    rec = load(name); text = rec["text"]; refs = Refs(text); W = wiki(rec)
    parts = re.split(r"^===\s*(.*?)\s*===\s*$", text, flags=re.M)
    for head, body in zip(parts[1::2], parts[2::2]):
        L = links(head); own = club(L[0][1] if L else plain(head), L[0][0] if L else None)
        for ln in re.split(r"\n(?=\s*\{\{\s*fs )", body, flags=re.I):
            m = re.match(r"\s*\{\{\s*fs player\s*\|(.*)", ln, re.S | re.I)
            if not m: continue
            o = re.search(r"\|\s*other\s*=\s*(.*?)\}\}\s*(?:<ref|\n|$|\{\{)", ln, re.S); nm = re.search(r"name\s*=\s*(\[\[.*?\]\]|[^|}]*)", ln)
            if not o or not nm: continue
            o, player = REF.sub("", o[1]), plain(nm[1]); pos = (re.search(r"pos\s*=\s*(\w+)", ln) or [0, None])[1]
            C = [club(t, l) for l, t in links(o)]; low = plain(o).lower(); cs = cites(refs, ln)
            ds = [SOURCES[c]["date"] for c in cs if SOURCES[c]["date"]]; d = min(ds) if ds else None
            prev = "same club" if re.search(r"previously on loan\s*$", low) else (C[1]["name"] if "previously" in low and len(C) > 1 else None)
            X = C[0] if C and "tbd" not in low.split(",")[0] else dict(NONE)
            if not C and low.startswith(("from ", "to ")) and "tbd" not in low: X = club(re.sub(r"^(from|to) ", "", plain(o)).split(",")[0])
            if low.startswith("loan return"): F, T, ty = (X, own, "loan-end") if "from" in low[:17] else (own, X, "loan-end")
            elif re.match(r"(on |ton )?loan (from|to)|on loan", low): F, T, ty = (X, own, "loan") if "from" in low[:14] else (own, X, "loan")
            elif low.startswith("promoted"): F, T, ty = X, own, "academy"
            elif low.startswith("from"): F, T, ty = X, own, "transfer"
            elif low.startswith("free agent"): F, T, ty = dict(NONE), own, "free"
            elif "retired" in low: F, T, ty = own, dict(NONE), "retired"
            elif low.startswith("to") and X["name"]: F, T, ty = own, X, "transfer"
            else: F, T, ty = own, dict(NONE), "release"
            if F["id"] and F["id"] == T["id"]: ty = "academy" if T is own else ty
            if not (F["id"] or T["id"]): continue
            add(w, player, pos, F, T, ty, d, cs + [W], prev)

def own_list(name, w):
    """the league's own list, in whichever of the two layouts it is written"""
    rec = load(name)
    if not rec: print("!! no page", name); return
    if re.search(r"\{\{\s*fs player", rec["text"], re.I): return fs_list(name, w)
    refs, W = Refs(rec["text"]), wiki(rec)
    for off, head, rows in tables(rec["text"]):
        H = [x.lower() for x in head]
        if "moving from" not in H or "moving to" not in H: continue
        a, b = H.index("moving from"), H.index("moving to"); pi = next(i for i, x in enumerate(H) if x in ("player", "name")); fi = H.index("fee") if "fee" in H else None; loan = fi is None or "end date" in H
        for r in rows:
            r = r + [""] * (len(H) - len(r)); player = plain(r[pi])
            F, T = [(lambda k: club(k[0][1], k[0][0]) if k else club(plain(c)))(links(REF.sub("", c))) for c in (r[a], r[b])]
            for x, c in ((F, r[a]), (T, r[b])):
                if not x["id"] and not x["country"]: x["country"] = (re.search(r"\|\s*([A-Z]{3})\s*\}\}", c) or [0, None])[1] or LG["country"]
                if re.fullmatch(r"(unattached|free agent|released|retired|no club|)", fold(x["name"] or "")): x.update(NONE)
            if not player or not (F["id"] or T["id"]) or F["id"] and F["id"] == T["id"]: continue
            fee = plain(r[fi]).lower() if fi is not None else ""; cs = cites(refs, " ".join(r)); d = day(r[0]) or day(plain(r[0]))
            ty = "loan" if loan or fee.startswith("loan") else "release" if not T["name"] else "free" if fee.startswith(("free", "released", "end of", "contract", "mutual")) or not F["name"] else "transfer"
            t = add(w, player, None, F, T, ty, d, cs + [W])
            t["_l"] = 1
            if fi is not None and ty != "release": fee_note(t, r[fi], ty, cs, W, rec["title"])

def fee_note(t, raw, typ, ref, W, where):
    """remember what one page says about the fee"""
    p = plain(raw); low = p.lower(); m = money(raw); before = re.split(r"[€£$]|\d", low, maxsplit=1)[0]
    if m and (before.strip().startswith("+") or (typ == "loan" and re.search(r"\b(option|obligation|clause)\b|to buy", before))): return   # the add-ons, or the price of a later purchase: not another figure for this fee
    if m: t["_f"].append({"v": m[0], "max": m[1], "cur": m[2], "orig": m[3], "ref": ref, "wiki": W, "where": where})
    elif re.search(r"free|end of contract|contract expir|contract terminat|mutual|released", low): t["_f"].append({"v": 0, "max": None, "cur": "€", "orig": p, "ref": ref, "wiki": W, "where": where})

def season(y, name):
    rec = load(f"{y} {name} season")
    if not rec: return
    own = {"name": EN[SEASON[name]], "id": SEASON[name], "country": LG["country"]}; text = rec["text"]; refs = Refs(text); W = wiki(rec)
    for off, head, rows in tables(text):
        hs = re.findall(r"^=+\s*(.*?)\s*=+\s*$", text[:off], re.M); h = plain(hs[-1]).lower() if hs else ""
        H = [x.lower() for x in head]
        if not re.fullmatch(r"(transfers |loans |loaned |loan |players )?(in|out)", h) or not set(H) & {"player", "name"}: continue
        inn, loan = h.endswith("in"), h.startswith("loan"); col = lambda *n: next((i for i, x in enumerate(H) if x in n), None)
        pi = col("player", "name"); di = col("date"); fi = [i for i, x in enumerate(H) if x in ("fee", "type", "notes")]
        ci = col("from", "to", "club", "transferred from", "transferred to", "transfer from", "transfer to", "loaned from", "loaned to")
        if "club" in H: ci = col("club")
        po = col("pos.", "", "position"); part = None
        for r in rows:
            r = r + [""] * (len(H) - len(r)); a = plain(r[0]).lower()
            if a in ("summer", "winter"): part = a; continue
            if re.match(r"spending|income|total", a) or len(set(map(plain, r[:3]))) == 1: continue
            player = plain(r[pi]) or next((t for _, t in links(r[pi])), "")
            if not player or di is None or ci is None: continue
            d = day(r[di]) or day(plain(r[di])); m = int(d[5:7]) if d else None
            half = part or ("summer" if m is None or 4 <= m <= 10 else "winter")
            w = f"{y[:4]}-summer" if half == "summer" else f"{int(y[:4]) + 1}-winter"
            L = links(REF.sub("", r[ci])); txt = plain(r[ci]); X = club(L[0][1], L[0][0]) if L else club(txt) if txt and not re.search(r"free agent|unattached|retired|released|free transfer|^[-–—]$|n/a|end of", txt, re.I) else dict(NONE)
            ft = " ".join(plain(r[i]) for i in fi).lower() + (" retired" if "retired" in txt.lower() else "")
            ty = ("loan-end" if re.search(r"loan return|end of loan|return from loan|loan end", ft) else "loan" if loan or re.search(r"\bloan\b", ft) and "option" not in ft.replace("loan with buy option", "") else "retired" if "retired" in ft else
                  "academy" if "promot" in ft else "option" if re.search(r"option (to buy )?exercised|purchase option", ft) else "free" if re.search(r"free|end of contract|contract|mutual", ft) else "transfer")
            if not X["name"] and ty in ("transfer", "free") and not inn: ty = "release"
            F, T = (X, own) if inn else (own, X)
            if F["id"] and F["id"] == T["id"]: ty = "academy"
            cs = cites(refs, " ".join(r)); pos = {"G": "GK", "D": "DF", "M": "MF", "F": "FW"}.get(None) if po is None else plain(r[po])
            old = find(w, player, F, T, ty == "loan-end")
            if not old and ty == "loan-end": continue
            if not old: UNKNOWN.setdefault("added from season articles", []).append(f"{w} {player}: {F['name']} > {T['name']} ({ty}, {own['name']})")
            t = add(w, player, pos or None, F, T, ty, d, cs + [W])
            if d and not old: t["date"] = d
            if d: t["_d"] = d
            if ty not in ("loan-end", "retired", "academy"):
                for i in fi: fee_note(t, r[i], ty, cs, W, rec["title"])

def foreign(name, w):
    """the English and Italian lists: one table with a fee column. Only used for fees of deals already known."""
    rec = load(name)
    if not rec: return
    text = rec["text"]; refs = Refs(text); W = wiki(rec)
    for off, head, rows in tables(text):
        H = [x.lower() for x in head]
        if "fee" not in H: continue
        hs = " ".join(re.findall(r"^=+\s*(.*?)\s*=+\s*$", text[:off], re.M)[-1:]).lower()
        for r in rows:
            if len(r) < 5: continue
            fi = H.index("fee"); F, T = [(club(links(c)[0][1], links(c)[0][0]) if links(c) else club(plain(c))) for c in (r[2], r[3])]
            if not (F["id"] or T["id"]): continue
            t = find(w, plain(r[1]), F, T, False)
            if not t: UNKNOWN.setdefault("foreign list only", []).append(f"{w} {plain(r[1])}: {F['name']} > {T['name']} {plain(r[fi])}"); continue
            cs = cites(refs, r[fi] + "".join(r[fi + 1:])); t["src"] += [c for c in cs + [W] if c not in t["src"]]
            if "loan" not in plain(r[fi]).lower() or money(r[fi]): fee_note(t, r[fi], t["type"], cs, W, rec["title"])

def euros(c, w):
    if c["cur"] == "€": return c["v"], c["max"], None
    if c["cur"] != "£": return None, None, None
    q, on = RATE.get(w, RATE["2026-summer"])
    return round(c["v"] / q, 1), (round(c["max"] / q, 1) if c["max"] else None), (q, on)

def settle(t, manual):
    """choose the fee figure"""
    w, dt = t["window"], t["date"] or t.get("_d")
    c = [dict(x, eur=euros(x, w)) for x in t.pop("_f")]; c = [x for x in c if x["eur"][0] is not None]
    if t["type"] in ("loan-end", "retired", "academy", "release"): return
    uniq = sorted({x["eur"][0] for x in c})
    if manual:
        src = [source(s["title"], s["publisher"], s["url"], s.get("date")) for s in manual.get("src", [])]
        t["src"] += [s for s in src if s not in t["src"]]
        if manual.get("type"): t["type"] = manual["type"]
        if manual.get("deal_date"): t["date"] = manual["deal_date"]
        f = {"v": manual.get("v"), "lo": manual.get("lo"), "hi": manual.get("hi"), "kind": manual.get("kind", "press") if manual.get("v") is not None else None,
             "date": manual.get("date") or dt or (w[:4] + ("-09-01" if "summer" in w else "-02-02")), "src": src}
        if f["v"] is None: f["status"] = manual.get("status", "undisclosed")
        if manual.get("orig"): f["orig"] = manual["orig"]
        if manual.get("note"): f["note"] = manual["note"]
        t["fee"] = f
        if manual.get("max") is not None: t["fee_max"] = {"v": manual["max"], "lo": None, "hi": None, "kind": manual.get("kind_max", f["kind"] or "press"), "date": f["date"], "src": src}
        far = [x for x in c if f["v"] is not None and abs(x["eur"][0] - f["v"]) > max(0.6, 0.04 * f["v"])]
        if far:
            t["_dis"] = f"{f['v']} (read by hand) v " + ", ".join(f"{x['orig']} [{x['where']}]" for x in far)
            if not manual.get("closed"):
                e = [x["eur"][0] for x in far if x["eur"][0] or not f["v"]]
                if e: f["lo"] = min([f["v"], *e] + ([f["lo"]] if f["lo"] is not None else [])); f["hi"] = max([f["v"], *e] + ([f["hi"]] if f["hi"] is not None else []))
                n = f.setdefault("note", {"en": "", "he": ""})
                n["en"] = (n["en"] + " Wikipedia also gives " + "; ".join(f"{x['orig']} ({x['where']})" for x in far) + ".").strip()
                n["he"] = (n["he"] + " בוויקיפדיה מופיע גם " + "; ".join(x["orig"] for x in far) + ".").strip()
                f["src"] = f["src"] + [x["wiki"] for x in far if x["wiki"] not in f["src"]]
        return
    if not c:
        t["fee"] = {"v": None, "lo": None, "hi": None, "kind": None, "date": dt, "src": [], "status": "undisclosed"}; return
    c.sort(key=lambda x: (not x["ref"], x["eur"][0] == 0 and len(uniq) > 1, x["cur"] != "€", x["max"] is None))
    b = c[0]; v, mx, rate = b["eur"]; far = [x for x in c[1:] if abs(x["eur"][0] - v) > max(0.6, 0.04 * v)]
    src = [b["wiki"]] + b["ref"][:3]
    en = f"Read in Wikipedia ({b['where']})" + ("; the reference it gives is listed" if b["ref"] else "; it gives no reference") + "."
    hb = "נקרא בוויקיפדיה" + ("; ההפניה שהיא נותנת מופיעה במקורות" if b["ref"] else "; ללא הפניה") + "."
    if v == 0: en += f' It says "{b["orig"]}".'; hb += " לפי הערך: ללא דמי העברה."
    if rate: en += f" Converted at the ECB rate of {rate[1]} (€1 = £{rate[0]})."; hb += f" הומר לפי השער היציג של הבנק המרכזי האירופי מ-{rate[1]}."
    if far:
        en += " Another page gives " + "; ".join(f"{x['orig']} ({x['where']})" for x in far) + "."; hb += " מקור אחר נותן " + "; ".join(x["orig"] for x in far) + "."
        src += [x["wiki"] for x in far if x["wiki"] not in src]; t["_dis"] = f"{b['orig']} [{b['where']}] v " + ", ".join(f"{x['orig']} [{x['where']}]" for x in far)
    nums = [v] + [x["eur"][0] for x in far]
    t["fee"] = {"v": v, "lo": min(nums) if far else None, "hi": max(nums) if far else None, "kind": "press", "date": dt, "src": src, "note": {"en": en, "he": hb}}
    if b["cur"] != "€": t["fee"]["orig"] = b["orig"]
    if mx: t["fee_max"] = {"v": mx, "lo": None, "hi": None, "kind": "press", "date": dt, "src": src, "note": {"en": "With add-ons: " + b["orig"], "he": "כולל בונוסים"}}

# names the matching cannot settle on its own, checked by hand: (folded Wikipedia name, club id) -> name in RSoccer
PID = {("javi morcillo", "elche"): "Javier Morcillo", ("facundo gonzalez", "racing"): "Facu Gonzalez"}
def pids():
    R = json.loads((SRC / "rsoccer.json").read_text(encoding="utf-8")); miss = []
    P = {}
    for p in R["players"]: P.setdefault(p["club"], []).append(p)
    seen = {}
    for t in DEALS:
        n = TK(t["player"]); hit = []
        for loose in (False, True):
            for c in [x for x in (t["to"]["id"], t["from"]["id"]) if x]:
                want = fold(PID.get((n, c), "")) or n
                hit = [p for p in P[c] if fold(p["name"]) == want] if not loose else [p for p in P[c] if len(want) > 3 and (set(want.split()) <= set(fold(p["name"]).split()) or set(fold(p["name"]).split()) <= set(want.split()))]
                if len(hit) == 1: break
            if len(hit) == 1: break
        if len(hit) == 1:
            t["pid"] = hit[0]["pid"]; seen[n] = hit[0]["pid"]
            if loose: UNKNOWN.setdefault("pid by the word rule", []).append(f"{t['player']} = {hit[0]['name']} ({hit[0]['club']})")
    # the same man's other moves (sold on, loan ended...) take the pid found for him; and a man who left one of the 20 for another
    allp = {}
    for p in R["players"]: allp.setdefault(fold(p["name"]), []).append(p)
    for t in DEALS:
        n = TK(t["player"])
        if not t["pid"] and n in seen: t["pid"] = seen[n]
        if not t["pid"] and t["window"] == "2026-summer" and t["to"]["id"] and t["type"] not in ("loan-end",) and not t["to"].get("reserve"): miss.append(f"{t['player']} ({t['to']['name']}, {t['type']})")
    return miss

WOMEN = re.compile(r"women|ladies|W\.F\.C|gotham", re.I)
def seniors():
    """names of men known as first-team players: RSoccer's lists, and the private dataset's players valued at 1m or more (used to sort the rows only)"""
    out = set()
    for f in (ROOT.parent / "RSoccer").glob("*/data/players_all.js"): out |= {fold(n) for n in re.findall(r'\[\d+,"([^"]+)","', f.read_text(encoding="utf-8"))}
    f = ROOT / "private/tm/players.csv.gz"
    if f.exists():
        import csv, gzip
        with gzip.open(f, "rt", encoding="utf-8") as h: out |= {fold(x["name"]) for x in csv.DictReader(h) if float(x["market_value_in_eur"] or 0) >= 1e6 or float(x["highest_market_value_in_eur"] or 0) >= 3e6}
    return out

def tidy():
    """a man released by one of the 20 and signed by another from nowhere is one free move; and one false row"""
    for t in list(DEALS):                                                               # a September move abroad printed in the winter list belongs to the summer window
        y, m = (t["date"] or "0000-00")[:4], (t["date"] or "0000-00")[5:7]
        if t["window"].endswith("winter") and m in ("08", "09", "10"):
            q = next((x for x in DEALS if x["window"] == y + "-summer" and x["type"] == t["type"] and same_player(x["player"], t["player"]) and side(x["from"]) == side(t["from"]) and side(x["to"]) == side(t["to"])), None)
            if q: q["src"] += [s for s in t["src"] if s not in q["src"]]; q["_f"] += t["_f"]; DEALS.remove(t)
            else: t["window"] = y + "-summer"
    for t in list(DEALS):
        if t["type"] in ("transfer", "free") and not t["from"]["name"] and t["to"]["id"]:
            r = next((x for x in DEALS if x["window"] == t["window"] and x["type"] == "release" and TK(x["player"]) == TK(t["player"])), None)
            if r: t["from"], t["type"] = r["from"], "free"; t["src"] += [s for s in r["src"] if s not in t["src"]]; DEALS.remove(r)
        # Celta's 2025-26 article lists Dotor's return from the loan at Málaga among the loans in
        if t["window"] == "2025-summer" and TK(t["player"]) == "carlos dotor" and t["from"]["id"] == "malaga" and t["type"] == "loan":
            if find("2025-summer", t["player"], t["from"], t["to"], True): DEALS.remove(t)
            else: t["type"] = "loan-end"

def made_permanent(man):
    """a loan bought at its end is often in no list of its own: added when a page read by hand gives the price and we have the loan (this file, or the season before in history.json)"""
    f = SRC / "history.json"; H = json.loads(f.read_text(encoding="utf-8"))["clubs"] if f.exists() else {}; EN2 = {c["id"]: c["rs"] for c in LG["clubs"]}
    for m in man:
        a, b = m.get("from"), m.get("to")
        if m.get("v") is None or not (a or b) or any(t["window"] == m["window"] and t["type"] != "loan-end" and same_player(t["player"], m["player"]) and (not a or t["from"]["id"] == a) and (not b or t["to"]["id"] == b) for t in DEALS): continue
        q = [] if m.get("loan") else [(t["from"], t["to"], t["pos"]) for t in DEALS if t["type"] == "loan" and t["window"] < m["window"] and same_player(t["player"], m["player"]) and (t["to"]["id"] == b if b else t["from"]["id"] == a)]
        for c, inn in ((b, True), (a, False)):
            if not q and c and not m.get("loan"): q = [((club(d["o"]), club(EN2[c])) if inn else (club(EN2[c]), club(d["o"]))) + (None,) for d in H.get(c, {}).get("2024-25", {}).get("deals", []) if d["ty"] == "loan" and d["in"] == inn and d["o"] and same_player(d["p"], m["player"])]
        if m.get("other") and q and ckey((q[-1][0] if b else q[-1][1])["name"] or "") != ckey(club(m["other"])["name"]) and not set(fold(m["other"]).split()) & set(fold((q[-1][0] if b else q[-1][1])["name"] or "").split()): q = []      # the loan was at a third club
        if not q and (a and b or m.get("other")):                               # in none of the lists: both clubs are named on the page itself
            fr, to = club(EN2[a]) if a else club(m["other"]), club(EN2[b]) if b else club(m["other"])
            add(m["window"], m["player"], None, fr, to, m.get("type") or ("loan" if m.get("loan") else "transfer"), m.get("date"), []); print("added:", m["window"], m["player"], fr["name"], ">", to["name"]); continue
        if q: add(m["window"], m["player"], q[-1][2], dict(q[-1][0]), dict(q[-1][1]), "option", m.get("date"), []); print("bought after a loan:", m["window"], m["player"], q[-1][0]["name"], ">", q[-1][1]["name"])

from loan_check import fix as not_loan
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    own_list(f"List of {LG['nation']} football transfers summer 2026", "2026-summer")
    if KEY != "laliga": own_list(f"List of {LG['nation']} football transfers winter 2025–26", "2026-winter")
    own_list(f"List of {LG['nation']} football transfers summer 2025", "2025-summer")
    for n in LG["second_lists"]: own_list(n, "2025-summer")
    for y in ("2026–27", "2025–26"):
        for n in SEASON: season(y, n)
    for n in LG["foreign"]:
        for w, k in (("summer 2026", "2026-summer"), ("winter 2025–26", "2026-winter"), ("summer 2025", "2025-summer")): foreign(f"List of {n} football transfers {w}", k)
    SENIOR = seniors() if any(t.get("_l") for t in DEALS) else set()
    if SENIOR:         # the list is a full table of senior moves: what only a club article has, without a fee, is academy and women's players
        out = [t for t in DEALS if not t.get("_l") and not any(f["v"] for f in t["_f"]) and not (t["window"] == "2027-winter" and t["type"] in ("transfer", "free")) and (fold(t["player"]) not in SENIOR or WOMEN.search(str(t["from"]["name"]) + str(t["to"]["name"])))]
        out += [t for t in DEALS if t not in out and WOMEN.search(str(t["from"]["name"]) + str(t["to"]["name"]))]
        for t in out: DEALS.remove(t)
        print("left out, only in a club article and without a fee:", len(out)); UNKNOWN["left out"] = [f"{t['window']} {t['player']}: {t['from']['name']} > {t['to']['name']} ({t['type']})" for t in out]
    for t in DEALS: t.pop("_l", None)
    tidy()
    mf = HAND / "transfer_fees.json"; man = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else []; used = set()
    for g in sorted(HAND.glob("transfer_fees_*.json")):                      # later searches: only deals the first file does not have
        for m in json.loads(g.read_text(encoding="utf-8")):
            if not any(q["window"] == m["window"] and TK(q["player"]) == TK(m["player"]) for q in man): man.append(m)
    made_permanent(man)
    for t in DEALS:
        k = next((i for i, m in enumerate(man) if m["window"] == t["window"] and (TK(m["player"]) == TK(t["player"]) or (m.get("from") or m.get("to")) and same_player(m["player"], t["player"])) and t["type"] != "loan-end" and not (m.get("not_loan") and t["type"] == "loan") and m.get("from", t["from"]["id"]) == t["from"]["id"] and m.get("to", t["to"]["id"]) == t["to"]["id"]), None)
        if k is not None: used.add(k)
        settle(t, man[k] if k is not None else None)
        if k is None and t["type"] == "loan" and t["fee"]["v"]:                 # the sum in the table is the option's price, or the deal was a purchase after all
            y = int(t["window"][:4]) - ("winter" in t["window"]); z = not_loan(f"{y}-{str(y + 1)[2:]}", t["player"])
            if z == "bought": t["type"] = "option"
            elif z: t["fee"] = {"v": None, "lo": None, "hi": None, "kind": None, "date": t["fee"]["date"], "src": [], "status": "undisclosed"}; t["fee_max"] = None
    for i, m in enumerate(man):
        if i not in used: print("!! hand-read fee with no deal:", m["window"], m["player"])
    miss = pids(); dis = [(t["window"], t["player"], t.pop("_dis")) for t in DEALS if "_dis" in t]
    DEALS.sort(key=lambda t: (t["window"], t["date"] or t.get("_d") or "", t["player"]), reverse=True)
    ids = set(); nocountry = set()
    for t in DEALS:
        t["date"] = t["date"] or t.pop("_d", None); t.pop("_d", None)
        if t["date"] and t["date"] < (t["window"][:4] + "-03" if "summer" in t["window"] else f"{int(t['window'][:4]) - 1}-10"): t["date"] = None      # the day of the loan, not of the purchase
        base = "-".join([t["window"], fold(t["player"]).replace(" ", "-"), t["to"]["id"] or ("out" if t["to"]["name"] else "none")]); k = base; n = 2
        while k in ids: k = f"{base}-{n}"; n += 1
        ids.add(k); t["id"] = k
        for s in ("from", "to"):
            if t[s]["name"] and not t[s]["country"]: nocountry.add(t[s]["name"])
            if t[s]["name"] is None: t[s] = {"name": None, "id": None, "country": None}
    use = {s for t in DEALS for f in (t["src"], (t["fee"] or {}).get("src", []), (t["fee_max"] or {}).get("src", [])) for s in f}
    out = {"generated": date.today().isoformat(), "sources": {k: v for k, v in sorted(SOURCES.items()) if k in use}, "transfers": DEALS}
    (SRC / "transfers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    paid = ("transfer", "option", "loan", "free")
    for w in sorted({t["window"] for t in DEALS}):
        q = [t for t in DEALS if t["window"] == w]; p = [t for t in q if t["type"] in paid]
        print(f"{w}: {len(q)} records; {len(p)} deals (loans {sum(t['type'] == 'loan' for t in p)}); fee known {sum(t['fee']['v'] is not None for t in p)} (above 0: {sum((t['fee']['v'] or 0) > 0 for t in p)}), undisclosed {sum(t['fee']['v'] is None for t in p)}")
    print("\nsummer 2026 by club: spent (no fee: transfers+loans) | received (no fee)")
    for c in CLUBS:
        z = []
        for s in ("to", "from"):
            q = [t for t in DEALS if t["window"] == "2026-summer" and t[s]["id"] == c and t["type"] in paid]
            z += [round(sum(t["fee"]["v"] or 0 for t in q), 2), sum(t["fee"]["v"] is None and t["type"] != "loan" for t in q), sum(t["fee"]["v"] is None and t["type"] == "loan" for t in q), len(q)]
        print(f"  {c:14} {z[0]:7} ({z[1]}+{z[2]} of {z[3]}) | {z[4]:7} ({z[5]}+{z[6]} of {z[7]})")
    print("\nsources disagree:"); [print("  ", *x) for x in dis]
    print("\nno country:", sorted(nocountry)); print("\nin, no pid:", "; ".join(miss))
    for k, v in UNKNOWN.items(): print(f"\n{k} ({len(v)}):"); print("\n".join("  " + x for x in v))
    print("\nmerged, the other club written differently:"); print("\n".join("  " + x for x in sorted(MERGED)))
    if "--todo" in sys.argv:
        print("\nTODO, transfers without a fee:"); 
        for t in DEALS:
            if t["type"] in ("transfer", "option") and t["fee"]["v"] is None and t["window"] == "2026-summer": print("  ", t["date"], t["player"], ":", t["from"]["name"], ">", t["to"]["name"])
if __name__ == "__main__": main()
