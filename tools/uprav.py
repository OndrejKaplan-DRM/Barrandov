"""Bezpečná náhrada textu v souboru: uprav(cesta, [(starý, nový[, počet])]) spadne, když starý text nenajde přesně tolikrát; soubor přepíše až nakonec."""
import os


def uprav(p, zmeny):
    s = open(p, encoding="utf-8").read()
    for stary, novy, *n in zmeny:
        n = n[0] if n else 1
        assert s.count(stary) == n, (p, stary[:100], s.count(stary))
        s = s.replace(stary, novy)
    with open(p + ".novy", "w", encoding="utf-8") as f:
        f.write(s)
    os.replace(p + ".novy", p)
