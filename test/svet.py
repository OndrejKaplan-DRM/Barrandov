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


# vybavení ulic skládá několik kroků do jednoho souboru: samostatně puštěný krok jednou smazal, co přidaly další (hřiště, lavičky a 534 značek chybělo i ve vydané stránce)
VYBAVENI = dict(lampy=1300, lavicky=250, kose=90, prechody=200, semafory=15, busstop=30, znacky=450, vchody=30, tabule=4, mob=30)


def vybaveni():
    with open(os.path.join(os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data"), "objekty.json"), encoding="utf-8") as f:
        O = json.load(f)
    chybi = {k: (len(O.get(k, ())), n) for k, n in VYBAVENI.items() if len(O.get(k, ())) < n}
    print("%s vybavení ulic je celé %s" % ("✗" if chybi else "✓", chybi or ""))
    return bool(chybi)


def strisky():
    """Pod volnou střechou (čerpací stanice, stání, pergola) nesmí stát dům: stěny z modelu města ji dřív vyplnily až k zemi."""
    sys.path.insert(0, os.path.join(R, "tools", "gen2"))
    import numpy as np
    import shapely
    import strisky as st
    from spolecne import vystup
    OB = st.obrysy()
    zle = {}
    for w in vystup("budovy.pkl")["info"]:
        m = np.array(w["ex"]) * (w["u0"] + w["sir"] / 2) + np.array(w["n"]) * w["d"]
        for k, (_, g) in OB.items():
            if abs(m[0] - g.centroid.x) < 40 and abs(m[1] - g.centroid.y) < 40 and g.buffer(.6).contains(shapely.Point(m)):
                zle[k] = zle.get(k, 0) + w["sir"]
    zle = {k: round(float(v)) for k, v in zle.items() if v > .35 * OB[k][1].length}      # přilehlý obchod se střechou sdílí kus obvodu
    print("%s pod volnými střechami nestojí dům %s" % ("✗" if zle else "✓", zle or ""))
    return bool(zle)


def main():
    if "vybaveni" in sys.argv:
        return int(vybaveni())
    if "strisky" in sys.argv:
        return int(strisky())
    zle = subprocess.run([sys.executable, os.path.join(R, "tools", "uzly", "kontrola.py")]).returncode != 0
    zle |= vybaveni()
    zle |= strisky()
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
