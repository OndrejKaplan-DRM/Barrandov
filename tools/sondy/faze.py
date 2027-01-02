"""Měřidlo fází (docs/SPEC.md): pevná místa, kde existuje uliční fotka, a model z téhož místa, téhož dne, hodiny a počasí; k tomu pohledy z dronu.

python3 tools/sondy/faze.py jméno [kvalita, výchozí vysoka] [jen=01,05]
→ docs/faze/jméno.jpg (dvojice), docs/faze/jméno.json (počty kreslení, trojúhelníky, jas, sytost, podíl černé a vypálené) a rozdíl proti předchozímu měření.
Fotky: Panoramax, CC BY-SA 4.0 (autoři v CREDITS.md). Stažené leží v $BARRANDOV_DATA/panoramax/sd.
"""
import json
import math
import os
import pickle
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import cv2
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
PX = os.environ.get("BARRANDOV_DATA", "/home/claude/barrandov/data") + "/panoramax/"
# číslo: začátek jména snímku, počasí, oprava směru ve stupních, sklon pohledu, osa, ke které se kamera přichytí (poloha snímku má chybu až 8 m), oprava polohy (dx, dz), co se na něm hodnotí
MISTA = {
    "01": ("a87ed2e2", "zatazeno", 0, .05, "pesi", (0, 0), "parter s obchody, zámková dlažba, alej"),
    "02": ("7184c036", "zatazeno", 0, .05, "auto", (0, 0), "ulice podél trati, záplaty asfaltu, obrubník"),
    "03": ("5e819c13", "zatazeno", 180, .06, "trat", (0, 0), "zastávka, koleje, panel přejezdu"),
    "04": ("10864d2b", "zatazeno", 180, .05, "trat", (0, 0), "zatravněná trať, novostavby"),
    "05": ("104ded5c", "zatazeno", 0, .02, "", (0, 0), "chodník se štěrkem po zimě, plot, živý plot"),
    "06": ("6fdc62df", "jasno", 180, .08, "auto", (0, 0), "třída mezi paneláky v poledne"),
    "07": ("6a0ecd5d", "zatazeno", 180, .06, "auto", (0, 0), "zatáčka, dlouhý panelák, jehličnany"),
    "08": ("e6e36208", "zatazeno", 0, .06, "auto", (0, 0), "ulice se stromy a auty na podzim"),
    "09": ("ae38d1c1", "zatazeno", 180, .04, "trat", (0, 0), "trať v zářezu, protihluková stěna"),
    "10": ("3874901f", "zatazeno", 180, .02, "auto", (0, 0), "opotřebovaný asfalt, přechod"),
    "11": ("4685d05a", "zatazeno", 0, .04, "", (2.2, -2.1), "chodník ze zámkové dlažby, holé stromy"),
    "12": ("a6838ca4", "zatazeno", 0, .04, "auto", (0, 0), "nová zástavba"),
    "13": ("c6737f78", "zatazeno", 180, .05, "trat", (0, 0), "portály a troleje, zídka"),
    "14": ("3c2862e9", "polojasno", 180, .04, "trat", (0, 0), "trať na estakádě: betonové zídky, červená roura, pojistné úhelníky"),
    "15": ("40bdd6ae", "polojasno", 180, .04, "trat", (0, 0), "trať v zářezu: štěrk, pražce, betonový pás, borovice"),
    "16": ("c745310a", "polojasno", 180, .06, "trat", (0, 0), "zastávka s dřevěnou střechou a pylonem"),
    "17": ("f8a8ac1c", "polojasno", 180, .05, "trat", (0, 0), "zadlážděná trať, domek, poklop"),
    "18": ("6bf0a321", "polojasno", 180, .05, "trat", (0, 0), "Hlubočepy: kostky, troleje, dům s věžičkou"),
    "19": ("3bf19e7b", "zatazeno", 180, .05, "", (-6, 9.4), "Hlubočepy: staré domy s omítkou a taškami, prach u obrubníku"),
    "20": ("d0a6bdc0", "zatazeno", 191, .03, "", (2.2, .9), "údolí: asfalt zblízka, obrubník, holý les"),
    "21": ("c7c9f439", "zatazeno", 175, .06, "", (-5.1, -2.1), "silnice pod estakádou: beton, tráva u obrubníku"),
}
# pohledy bez fotky: poloha (x, metrů nad zemí, z), kam se dívá, čas, počasí, co se hodnotí
DRON = {
    "D1": ((420, 95, 330), (-60, 12, -120), (2026, 5, 17, 18.2), "polojasno", "celé sídliště k večeru"),
    "D2": ((1250, 120, -250), (700, 0, -520), (2026, 5, 17, 9.5), "polojasno", "estakáda a zářez Prokopského údolí"),
    "D3": ((1900, 60, 420), (1400, 20, 700), (2026, 5, 17, 16.), "jasno", "barrandovské skály od Vltavy"),
    "D4": ((-250, 1.7, 30), (-160, 3, 60), (2026, 9, 20, 18.6), "dest", "náměstí po dešti za soumraku"),
}


def fotka(zac, P):
    for p in P:
        if p[0].startswith(zac):
            for v in ("hd", "sd"):
                f = PX + v + "/" + p[0] + ".jpg"
                if os.path.exists(f):
                    return p, f
            return p, None
    raise SystemExit("snímek %s není v seznamu" % zac)


def smery(P):
    """Azimut z metadat bývá posunutý; u jedoucího auta i chodce ho nahradí směr pohybu mezi sousedními snímky (stejně jako tools/gen/foto.py)."""
    T = sorted((datetime.fromisoformat(p[5]).timestamp(), i) for i, p in enumerate(P) if p[5])
    for k, (t, i) in enumerate(T):
        q = []
        for d in range(-6, 7):
            if d and 0 <= k + d < len(T) and abs(T[k + d][0] - t) < 9:
                b = P[T[k + d][1]]
                dx, dn = ((b[j] - P[i][j]) * (1 if d > 0 else -1) for j in (1, 2))
                v = math.hypot(dx, dn)
                if 2 < v < 60:
                    q.append((dx / v, dn / v))
        if len(q) > 1:
            x, y = (sum(a[j] for a in q) / len(q) for j in (0, 1))
            if math.hypot(x, y) > .9:
                P[i] = list(P[i])
                P[i][3] = math.degrees(math.atan2(x, y)) % 360


def mira(a):
    """Jas, sytost, podíl skoro černých a vypálených bodů; horní pětina (obloha) se nepočítá."""
    a = a[a.shape[0] // 5:]
    h = cv2.cvtColor(a, cv2.COLOR_BGR2HSV)
    j = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    return dict(jas=round(float(j.mean()), 1), sytost=round(float(h[..., 1].mean()), 1), cerna=round(float((j < 14).mean() * 100), 1), bila=round(float((j > 250).mean() * 100), 1),
                kontrast=round(float(np.percentile(j, 90) - np.percentile(j, 10)), 1))


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        raise SystemExit("použití: python3 -P tools/sondy/faze.py jméno [usporna|stredni|vysoka] [jen=02,03]; jméno s podtržítkem se ukládá jen do /tmp")
    jm, kv = sys.argv[1], next((a for a in sys.argv[2:] if "=" not in a), "vysoka")
    jen = next((a[4:].split(",") for a in sys.argv[2:] if a.startswith("jen=")), None)
    P = pickle.load(open(PX + "p.pkl", "rb"))
    smery(P)
    L, F = [], []
    for k, (zac, w, da, sk, osa, d, _) in MISTA.items():
        if jen and k not in jen:
            continue
        p, f = fotka(zac, P)
        t = datetime.fromisoformat(p[5]).astimezone(ZoneInfo("Europe/Prague"))
        a = math.radians(p[3] + da)
        x, z = p[1] + d[0], -p[2] + d[1]
        L.append(dict(k=k, osa=osa, pos=[x, {"trat": 1.5, "auto": 1.35}.get(osa, 1.6), z], smer=[math.sin(a), math.tan(sk), -math.cos(a)], fov=52, time=[t.year, t.month - 1, t.day, t.hour + t.minute / 60], w=w))
        F.append(f)
    for k, (o, c, t, w, _) in DRON.items():
        if not jen or k in jen:
            L.append(dict(k=k, pos=list(o), cil=list(c), fov=52, time=list(t), w=w))
            F.append(None)
    M = None
    for i in range(0, len(L), 8):                        # po osmi: celé měřidlo v jedné stránce se v sandboxu nevejde do paměti
        r = subprocess.run(["node", REPO + "/test/faze.mjs", kv, json.dumps(L[i:i + 8])], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout[-1500:] + r.stderr[-1500:])
        m = json.loads(r.stdout.strip().split("\n")[-1])
        M = m if M is None else dict(kvalita=kv, chyby=M["chyby"] + m["chyby"], cpu=max(M["cpu"], m["cpu"]), mista=M["mista"] + m["mista"])
    R = []
    for l, f, m in zip(L, F, M["mista"]):
        b = cv2.imread("/tmp/faze_%s.jpg" % l["k"])
        m["model"] = mira(b)
        c = None
        if f:
            c = cv2.resize(cv2.imread(f), (b.shape[1], b.shape[0]), interpolation=cv2.INTER_AREA)
            m["fotka"] = mira(c)
            cv2.putText(c, "foto Panoramax CC BY-SA 4.0", (8, c.shape[0] - 10), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(b, l["k"] + " model", (8, 24), 0, .7, (255, 255, 255), 2, cv2.LINE_AA)
        R += [b] if c is None else [c, b]
    while len(R) % 4:
        R.append(np.zeros_like(R[0]))
    cv2.imwrite((("/tmp/%s.jpg" if jm[0] == "_" else REPO + "/docs/faze/%s.jpg") % jm), cv2.resize(np.vstack([np.hstack(R[i:i + 4]) for i in range(0, len(R), 4)]), None, fx=.62, fy=.62, interpolation=cv2.INTER_AREA), [1, 82])
    json.dump(M, open((("/tmp/%s.json" if jm[0] == "_" else REPO + "/docs/faze/%s.json") % jm), "w"), indent=0, ensure_ascii=False)
    print("chyby konzole", M["chyby"], "| kreslení nejvýš", max(m["volani"] for m in M["mista"]), "| trojúhelníků nejvýš %.1f mil." % (max(m["troj"] for m in M["mista"]) / 1e6), "| procesor na snímek %.1f ms" % M["cpu"])
    for m in M["mista"]:
        print(m["k"], "posun", m.get("posun"), m["volani"], "%.1f mil." % (m["troj"] / 1e6), "model", m["model"], "fotka" if "fotka" in m else "", m.get("fotka", ""))


if __name__ == "__main__":
    main()
