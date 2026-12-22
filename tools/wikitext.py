"""Small helpers for reading Wikipedia wikitext: references, links, templates."""
import html, re
MON = {m: i + 1 for i, m in enumerate("january february march april may june july august september october november december".split())}
MON.update({m[:3]: i for m, i in list(MON.items())})
MON.update({"sept": 9})
REF = re.compile(r"<ref\b([^>/]*)/>|<ref\b([^>]*)>(.*?)</ref>", re.S | re.I)

def day(s):
    """'7 August 2026' / 'August 7, 2026' / '2026-08-07' / {{dts|2026|8|7}} -> ISO, else None"""
    s = re.sub(r"\[\[|\]\]|'''", "", s or "")
    m = re.search(r"\{\{\s*(?:dts|date table sorting|start date)[^}]*?\|(\d{4})\|(\d{1,2})\|(\d{1,2})", s, re.I) or re.search(r"\b(\d{4})-(\d\d)-(\d\d)\b", s)
    if m: y, mo, d = map(int, m.groups())
    else:
        m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\.? ([A-Za-z]{3,9})\.?,? (\d{4})", s)
        if m and m[2].lower() in MON: y, mo, d = int(m[3]), MON[m[2].lower()], int(m[1])
        else:
            m = re.search(r"\b([A-Za-z]{3,9})\.? (\d{1,2})(?:st|nd|rd|th)?,? (\d{4})", s)
            if not m or m[1].lower() not in MON: return None
            y, mo, d = int(m[3]), MON[m[1].lower()], int(m[2])
    return f"{y:04}-{mo:02}-{d:02}" if 1 <= mo <= 12 and 1 <= d <= 31 else None

def plain(s):
    s = REF.sub("", s or ""); s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\[\[(?:File|Image):[^\]]*\]\]", "", s)
    s = re.sub(r"\[\[([^\]|]*)\|([^\]]*)\]\]", r"\2", s); s = re.sub(r"\[\[([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", s)
    s = re.sub(r"\{\{\s*(?:fbaicon|fbicon|flagicon|flagg|flag icon|#invoke:flag)[^{}]*\}\}", "", s, flags=re.I)
    s = re.sub(r"\{\{\s*sort\s*\|[^|{}]*\|([^{}]*)\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"\{\{\s*sortname\s*\|([^|{}]*)\|([^|{}]*)[^{}]*\}\}", r"\1 \2", s, flags=re.I)
    s = re.sub(r"\{\{\s*(?:nowrap|small|nobr|center)\s*\|([^{}]*)\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"\{\{\s*(?:€|euro|EUR)\s*\|?([^{}]*)\}\}", r"€\1", s, flags=re.I); s = re.sub(r"\{\{\s*£\s*\|?([^{}]*)\}\}", r"£\1", s)
    for _ in range(3): s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"<[^>]+>", " ", s); s = html.unescape(s).replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", s).strip(" |")

def links(s): return [(a.strip(), (b or a).strip()) for a, b in re.findall(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]*))?\]\]", s or "")]

def cite(body):
    """the body of a <ref> -> {title, publisher, url, date} or None without a url"""
    f = {}
    for k, v in re.findall(r"\|\s*([a-z-]+)\s*=\s*((?:\[\[[^\]]*\]\]|\{\{[^{}]*\}\}|[^|{}])*)", body, re.I): f[k.lower()] = v.strip()
    url = f.get("url")
    if not url:
        m = re.search(r"https?://[^\s\]|}<]+", body); url = m and m[0]
        if not url: return None
        m = re.search(r"\[https?://\S+ ([^\]]+)\]", body)
        if m and not f.get("title"): f["title"] = m[1]
    pub = plain(f.get("publisher") or f.get("website") or f.get("work") or f.get("newspaper") or f.get("agency") or "") or re.sub(r"^https?://(?:www\.)?([^/]+).*", r"\1", url)
    return {"title": plain(f.get("title", "")) or pub, "publisher": pub, "url": url.strip(), "date": day(f.get("date", ""))}

class Refs:
    def __init__(self, text):
        self.named = {}
        for m in REF.finditer(text):
            n = self.name(m[2] or "")
            if n and m[3] and m[3].strip(): self.named.setdefault(n, m[3])
    @staticmethod
    def name(attrs):
        if "group" in attrs.lower(): return None
        m = re.search(r"name\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s/>]+)", attrs, re.I)
        return m[1].strip("\"' ") if m else None
    def of(self, s):
        out = []
        for m in REF.finditer(s):
            body = m[3] if m[3] else self.named.get(self.name(m[1] or m[2] or "") or "", "")
            c = body and cite(body)
            if c and c not in out: out.append(c)
        return out

def _split(line, sep):
    """split on `sep` outside [[ ]] , {{ }} and <ref>"""
    out, d, i, cur = [], 0, 0, ""
    while i < len(line):
        two = line[i:i + 2]
        if two in ("[[", "{{"): d += 1; cur += two; i += 2; continue
        if two in ("]]", "}}"): d -= 1; cur += two; i += 2; continue
        if d <= 0 and line.startswith(sep, i): out.append(cur); cur = ""; i += len(sep); continue
        cur += line[i]; i += 1
    return out + [cur]

def tables(text):
    """every wikitable -> (offset, header cells as plain text, rows of raw cells); rowspans are filled in"""
    for m in re.finditer(r"^[ :]*\{\|.*?^[ ]*\|\}", text, re.S | re.M):
        body = re.sub(r"<!--.*?-->", "", m[0], flags=re.S)
        head, rows, hold = [], [], {}
        for chunk in re.split(r"^\s*\|-.*$", body, flags=re.M):
            cells, isH = [], False
            depth = 0
            for ln in chunk.split("\n"):
                s = ln.strip()
                if depth <= 0 and s.startswith(("{|", "|}", "|+")): continue
                if depth <= 0 and s[:1] in "|!" and s:
                    if s[0] == "!": isH = True
                    for a in _split(s[1:], "||"):
                        for c in (_split(a, "!!") if s[0] == "!" else [a]): cells.append(c)
                elif cells: cells[-1] += "\n" + ln
                depth += ln.count("{{") + ln.count("[[") - ln.count("}}") - ln.count("]]")
            if not cells: continue
            row, k = [], 0
            cells = [(lambda p: (p[0], "|".join(p[1:])) if len(p) > 1 and re.search(r"(row|col)span|style|align|scope|class|width|bgcolor|data-sort", p[0]) and "[[" not in p[0] else ("", c))(_split(c, "|")) for c in cells]
            while cells or k in hold:
                if k in hold:
                    v, n = hold[k]; row.append(v)
                    if n <= 1: del hold[k]
                    else: hold[k] = (v, n - 1)
                    k += 1; continue
                at, v = cells.pop(0)
                r = re.search(r"rowspan\s*=\s*\"?\s*(\d+)", at); c = re.search(r"colspan\s*=\s*\"?\s*(\d+)", at)
                for _ in range(int(c[1]) if c else 1):
                    row.append(v)
                    if r and int(r[1]) > 1: hold[k] = (v, int(r[1]) - 1)
                    k += 1
            if not head and isH and len(row) > 2: head = [plain(x) for x in row]
            else: rows.append(row)
        if head: yield m.start(), head, rows
