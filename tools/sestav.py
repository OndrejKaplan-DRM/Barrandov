"""Sestaví stránku pro zveřejnění, program pro Windows i náhled: jen soubory, které aplikace za běhu čte.

python3 tools/sestav.py [--data složka] [--cil dist]
Data jsou mimo větev main (větev „data“); bez --data se bere pracovní složka.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ZDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# první verze světa a surové binární soubory (aplikace čte jejich textovou podobu .txt)
STARE = re.compile(r"^(b_-?\d.*|[cmf]_-?\d.*|budovy.*|teren.*|zemA.*|zem\.json|fasA.*|detail\.webp|povrch\.bin.*|auta_nahled.*|.*\.bin)$")
# názvy, které se skládají až za běhu
SKLADANE = re.compile(r"^(s_|p_|pov|ring|lide|silueta|impostor|listi|mapa|zvuk|hrube|rozcesti)")


def udaje(cil):
    """Verze, čas a revize do okna o aplikaci (src/sestaveni.js → BUILD_INFO)."""
    j = json.load(open(os.path.join(ZDE, "project.json"), encoding="utf-8"))
    r = subprocess.run(["git", "-C", ZDE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip() or "neznámá"
    d = dict(verze=j["version"], cas="{0.day}. {0.month}. {0.year} {0:%H:%M}".format(datetime.datetime.now()), revize=r)
    open(os.path.join(cil, "js", "sestaveni.js"), "w", encoding="utf-8").write("export const BUILD_INFO = %s;\n" % json.dumps(d, ensure_ascii=False))
    return d


def balit(cil):
    """Drobné soubory dlaždic (stavby po 4×4, povrch po 2×2) spojí do balíků: méně požadavků při načítání a méně souborů k nahrání. Rejstřík jde do sestaveni.js."""
    D, B, R = os.path.join(cil, "data"), {}, {}
    for f in sorted(os.listdir(D)):
        m = re.match(r"^([sp])_(-?\d+)_(-?\d+)\.txt$", f)
        if m:
            q = 4 if m[1] == "s" else 2
            B.setdefault("%s%d_%d.txt" % (m[1].upper(), int(m[2]) // q, int(m[3]) // q), []).append(f)
    for b, F in B.items():
        o = b""
        for f in F:
            t = open(os.path.join(D, f), "rb").read()
            R[f] = [b, len(o), len(t)]
            o += t
            os.remove(os.path.join(D, f))
        open(os.path.join(D, b), "wb").write(o)
    open(os.path.join(cil, "js", "sestaveni.js"), "a", encoding="utf-8").write("export const BALIKY = %s;\n" % json.dumps(R, separators=(",", ":")))
    print("dlaždic", len(R), "v balících", len(B))
    return len(R) - len(B)


def otisky(cil, d):
    """BUILD.json: SHA-256 všech souborů, aby šlo poznat pozměněnou nebo neúplnou kopii."""
    F = {}
    for r, _, q in os.walk(cil):
        for x in sorted(q):
            p = os.path.join(r, x)
            F[os.path.relpath(p, cil).replace(os.sep, "/")] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    json.dump(dict(d, soubory=F), open(os.path.join(cil, "BUILD.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--data", default="/home/claude/barrandov/web/data")
    a.add_argument("--cil", default=os.path.join(ZDE, "dist"))
    a.add_argument("--nebalit", action="store_true", help="dlaždice nechat po jedné (pro větev data, ze které si program balíky skládá sám)")
    a = a.parse_args()
    if os.path.exists(a.cil):
        shutil.rmtree(a.cil)
    os.makedirs(os.path.join(a.cil, "data"))
    shutil.copytree(os.path.join(ZDE, "src"), os.path.join(a.cil, "js"), ignore=shutil.ignore_patterns("*.md"))
    shutil.copytree(os.path.join(ZDE, "font"), os.path.join(a.cil, "font"))
    os.makedirs(os.path.join(a.cil, "lib"))
    shutil.copy(os.path.join(ZDE, "lib", "three.module.min.js"), os.path.join(a.cil, "lib"))
    shutil.copy(os.path.join(ZDE, "web", "styl.css"), a.cil)
    h = open(os.path.join(ZDE, "web", "index.html"), encoding="utf-8").read()
    h = re.sub(r'<script type="importmap">.*?</script>\n', "", h)      # adresa knihovny rovnou v modulech
    open(os.path.join(a.cil, "index.html"), "w", encoding="utf-8").write(h)
    d = udaje(a.cil)
    kod = ""
    for f in glob.glob(os.path.join(a.cil, "js", "**", "*.js"), recursive=True):
        s = open(f, encoding="utf-8").read()
        kod += s
        hl = os.path.relpath(f, os.path.join(a.cil, "js")).count(os.sep) + 1
        open(f, "w", encoding="utf-8").write(s.replace("from 'three'", "from '%slib/three.module.min.js'" % ("../" * hl)))
    for f in ("zvuky.json",):                                      # tabulky, které samy jmenují další soubory
        q = os.path.join(a.data, f)
        kod += open(q, encoding="utf-8").read() if os.path.exists(q) else ""
    n = 0
    for f in sorted(os.listdir(a.data)):
        if STARE.match(f):
            continue
        j = re.sub(r"\.txt$", "", f) if f.endswith(".bin.txt") else f
        if j not in kod and not SKLADANE.match(f):
            print("  nepoužito:", f)
            continue
        shutil.copy(os.path.join(a.data, f), os.path.join(a.cil, "data"))
        n += 1
    if a.nebalit:
        open(os.path.join(a.cil, "js", "sestaveni.js"), "a", encoding="utf-8").write("export const BALIKY = {};\n")
    else:
        n -= balit(a.cil)
    otisky(a.cil, d)
    F = [(os.path.relpath(os.path.join(r, x), a.cil), os.path.getsize(os.path.join(r, x))) for r, _, q in os.walk(a.cil) for x in q]
    print("souborů", len(F), "z toho dat", n, "celkem %.1f MB" % (sum(s for _, s in F) / 1e6), "největší %s %.1f MB" % max(((f, s / 1e6) for f, s in F), key=lambda x: x[1]))


if __name__ == "__main__":
    sys.exit(main())
