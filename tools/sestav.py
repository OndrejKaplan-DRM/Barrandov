"""Sestaví stránku pro zveřejnění, program pro Windows i náhled: jen soubory, které aplikace za běhu čte.

python3 tools/sestav.py [--data složka] [--cil dist]
Data jsou mimo větev main (větev „data“); bez --data se bere pracovní složka.
"""
import argparse
import glob
import os
import re
import shutil
import sys

ZDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# první verze světa a surové binární soubory (aplikace čte jejich textovou podobu .txt)
STARE = re.compile(r"^(b_-?\d.*|[cmf]_-?\d.*|budovy.*|teren.*|zemA.*|zem\.json|fasA.*|detail\.webp|povrch\.bin.*|auta_nahled.*|.*\.bin)$")
# názvy, které se skládají až za běhu
SKLADANE = re.compile(r"^(s_|p_|pov|ring|lide|silueta|impostor|listi|mapa|zvuk|hrube)")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--data", default="/home/claude/barrandov/web/data")
    a.add_argument("--cil", default=os.path.join(ZDE, "dist"))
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
    kod = ""
    for f in glob.glob(os.path.join(a.cil, "js", "*.js")):
        s = open(f, encoding="utf-8").read()
        kod += s
        open(f, "w", encoding="utf-8").write(s.replace("from 'three'", "from '../lib/three.module.min.js'"))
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
    F = [(os.path.relpath(os.path.join(r, x), a.cil), os.path.getsize(os.path.join(r, x))) for r, _, q in os.walk(a.cil) for x in q]
    print("souborů", len(F), "z toho dat", n, "celkem %.1f MB" % (sum(s for _, s in F) / 1e6), "největší %s %.1f MB" % max(((f, s / 1e6) for f, s in F), key=lambda x: x[1]))


if __name__ == "__main__":
    sys.exit(main())
