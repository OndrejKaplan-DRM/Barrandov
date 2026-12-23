"""Zkouška vyrobeného světa jedním příkazem: pravidla uzlů, sondy a meze, které se nesmějí zhoršit.

python3 test/svet.py          (potřebuje mezivýsledky světa v $BARRANDOV_OUT a dráhy vozidel z `node test/provoz.mjs`)
Každá chyba z deníku, která jde změřit, má tady svou mez; vrací 1, když některá neplatí.
"""
import json
import os
import subprocess
import sys

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SONDY = ("auto", "tram", "chodec", "dron", "architekt")
# (sonda, míra nebo druh nálezu, největší povolená hodnota, chyba, kterou hlídá)
MEZE = [
    ("auto", "jízdní dráhy s kolem mimo vozovku", 3., "ulice vedly po chodníku a po trávě"),
    ("auto", "čáry široké 0.500 m", 1.5, "čáry na vozovce dvakrát až čtyřikrát širší než ve skutečnosti (km)"),
    ("auto", "strom ve vozovce", 12, "stromy ve vozovce"),
    ("auto", "lampy ve vozovce", 4, "náměstí označené jako vozovka"),
    ("dron", "dům z mapy v modelu chybí", 14, "domy mladší než podklady v modelu nebyly; zbytek jsou na snímku terasy, dvory a zbourané domy"),
]


def main():
    zle = subprocess.run([sys.executable, os.path.join(R, "tools", "uzly", "kontrola.py")]).returncode != 0
    for s in SONDY:
        subprocess.run([sys.executable, s + ".py"], cwd=os.path.join(R, "tools", "sondy"), check=True, stdout=subprocess.DEVNULL)
    for s, co, mez, proc in MEZE:
        with open(os.path.join(R, "docs", "sondy", s + ".json"), encoding="utf-8") as f:
            J = json.load(f)
        v = J["miry"][co]["hodnota"] if co in J["miry"] else J["nalezy"].get(co, [0])[0]
        ok = v <= mez if mez >= 0 else v >= -mez         # záporná mez: hodnota musí být aspoň taková
        zle |= not ok
        print("%s %-9s %-48s %9.2f (%s %g) · %s" % ("✓" if ok else "✗", s, co, v, "nejvýš" if mez >= 0 else "aspoň", abs(mez), proc))
    return 1 if zle else 0


if __name__ == "__main__":
    sys.exit(main())
