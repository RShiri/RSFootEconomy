"""Puts a version (a hash of the content) on every script and style address in site/index.html, so a browser does not keep an old one.   py tools/stamp.py   Run it after any change under site/."""
import hashlib, re
from league import ROOT
def main():
    S = ROOT / "site"; f = S / "index.html"; h = f.read_text(encoding="utf-8"); v = lambda p: hashlib.sha256((S / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]
    h = re.sub(r'((?:src|href)=")((?:js|css|data)/[\w.-]+\.(?:js|css))(?:\?v=\w+)?"', lambda m: f'{m[1]}{m[2]}?v={v(m[2])}"', h)
    d = hashlib.sha256("".join(v(p.relative_to(S).as_posix()) for p in sorted((S / "data").glob("*.js"))).encode()).hexdigest()[:8]
    h = re.sub(r"'\.js(?:\?v=\w+)?\"", f"'.js?v={d}\"", h); f.write_text(h, encoding="utf-8", newline="\n"); print("index.html stamped,", h.count("?v="), "addresses")
if __name__ == "__main__": main()
