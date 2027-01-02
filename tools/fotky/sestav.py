"""Zásobník fotek skutečného Barrandova pro větev `fotky`: uliční snímky, obrazy fasád, popis a přehledové listy.

python3 -P tools/fotky/sestav.py [cíl, výchozí /home/claude/fotky_vetev]
Vstup: $BARRANDOV_DATA/panoramax (p.pkl, polozky.json, sd, hd) a data modelu (ulice, zastávky, domy). Použití: docs/FOTKY.md.
"""
import csv
import json
import math
import os
import pickle
import re
import shutil
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import cv2
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
sys.path[:0] = [REPO + "/tools/gen", REPO + "/tools/sondy"]
import foto  # noqa: E402  (při načtení opraví směry podle pohybu)

WEB = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data") + "/"
POLE = ["id", "soubor", "x", "z", "azimut", "zorny_uhel", "datum", "cas", "mesic", "ulice", "ulice_m", "zastavka", "zastavka_m", "domy_v_zaberu", "misto_mereni",
        "pocasi", "jas", "sytost", "ostrost", "expozice_s", "clona", "iso", "ohnisko_mm", "autor", "licence", "odkaz"]


def ulice():
    """Úseky pojmenovaných ulic (x, z, x, z, jméno)."""
    s = json.load(open(WEB + "site.json"))
    u = []
    for e in s["edges"]:
        jm = s["names"][e[6]].replace("\xa0", " ")
        b = e[7]
        if jm:
            u += [(*p[:2], *q[:2], jm) for p, q in zip(b, b[1:])]
    return np.array([a[:4] for a in u], float), [a[4] for a in u]


def nejblizsi(u, jm, x, z):
    d = u[:, 2:] - u[:, :2]
    t = np.clip(((x - u[:, 0]) * d[:, 0] + (z - u[:, 1]) * d[:, 1]) / np.maximum((d ** 2).sum(1), 1e-6), 0, 1)
    r = np.hypot(u[:, 0] + t * d[:, 0] - x, u[:, 1] + t * d[:, 1] - z)
    i = int(r.argmin())
    return jm[i], float(r[i])


def obraz(f):
    """Jas, sytost a ostrost snímku a počasí odhadnuté z horní pětiny (modrá = jasno, šedá = zataženo)."""
    a = cv2.imread(f)
    m = cv2.resize(a, (640, 640 * a.shape[0] // a.shape[1]), interpolation=cv2.INTER_AREA)
    h = cv2.cvtColor(m, cv2.COLOR_BGR2HSV).astype(float)
    n = h[: len(h) // 5]
    svetle = n[..., 2] > 110
    modra = svetle & (n[..., 0] > 95) & (n[..., 0] < 125) & (n[..., 1] > 60)
    podil = modra.sum() / max(svetle.sum(), 1)
    poc = "?" if svetle.mean() < .15 else "jasno" if podil > .55 else "polojasno" if podil > .15 else "zatazeno"
    ostrost = cv2.Laplacian(cv2.cvtColor(m, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    return m, poc, h[..., 2].mean() / 255, h[..., 1].mean() / 255, ostrost


def uloz(f, a, volby):
    """Zápis obrázku, který při neúspěchu spadne (cv2.imwrite jen vrátí False)."""
    if not cv2.imwrite(f, a, volby):
        raise OSError("nejde zapsat " + f)


def zlomek(t):
    """EXIF zapisuje čísla jako zlomek („460/100“); chybějící nebo 0/0 je None."""
    m = re.fullmatch(r"(\d+)/(\d*[1-9]\d*)", t or "")
    return round(int(m[1]) / int(m[2]), 2) if m else None


def popis(p, polozka, kontext):
    (u, jm), zast, domy, mista = kontext
    x, z, az, fov = p[1], -p[2], p[3], p[4] or 70
    r = dict(id=p[0], x=round(x, 1), z=round(z, 1), azimut=None if az is None else round(az, 1), zorny_uhel=fov, autor=p[10], licence="CC BY-SA 4.0",
             odkaz="https://api.panoramax.xyz/#focus=pic&pic=" + p[0])
    t = datetime.fromisoformat(p[5]).astimezone(ZoneInfo("Europe/Prague"))
    r.update(datum=t.strftime("%Y-%m-%d"), cas=t.strftime("%H:%M"), mesic=t.month)
    a, d = nejblizsi(u, jm, x, z)
    r.update(ulice=a if d < 60 else "", ulice_m=round(d))
    s = min(zast, key=lambda s: math.hypot(s[0] - x, s[1] - z))
    d = math.hypot(s[0] - x, s[1] - z)
    r.update(zastavka=s[2] if d < 90 else "", zastavka_m=round(d) if d < 90 else "")
    v = []
    for i, dx, dz in domy:
        q = math.hypot(dx - x, dz - z)
        if az is not None and 6 < q < 140 and abs((math.degrees(math.atan2(dx - x, z - dz)) - az + 180) % 360 - 180) < fov / 2 + 8:     # střed dlouhého domu bývá mimo záběr
            v.append((q, i))
    r["domy_v_zaberu"] = " ".join(str(i) for _, i in sorted(v)[:5])
    r["misto_mereni"] = next((k for k, zac in mista.items() if p[0].startswith(zac)), "")
    e = polozka["properties"].get("exif") or {}
    r.update(expozice_s=e.get("Exif.Photo.ExposureTime", ""), clona=zlomek(e.get("Exif.Photo.FNumber")), iso=e.get("Exif.Photo.ISOSpeedRatings", ""),
             ohnisko_mm=zlomek(e.get("Exif.Photo.FocalLength")))
    return r


def zastavky():
    """Polohy zastávek na obou kolejích (trať je v datech po 2 m)."""
    v = []
    for p in json.load(open(WEB + "tram.json"))["paths"].values():
        n = len(p["x"]) - 1
        krok = (p["stops"][-1] if p["stops"] else 0) / n or 2
        for d, jm in zip(p["stops"], p["names"]):
            i = min(max(round(d / max(krok, 1.9)), 0), n)
            v.append((p["x"][i], -p["n"][i], jm))
    return v


def listy(radky, cil, sl=6, ra=5, w=320, h=240):
    """Přehledové listy: 30 snímků s popisem, seřazené po ulicích; číslo nad snímkem = začátek id."""
    os.makedirs(cil + "/prehled", exist_ok=True)
    n = 0
    for k in range(0, len(radky), sl * ra):
        o = np.zeros((ra * h, sl * w, 3), np.uint8)
        for j, r in enumerate(radky[k:k + sl * ra]):
            m = r["_m"]
            s = max(w / m.shape[1], h / m.shape[0])
            m = cv2.resize(m, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)[:h, :w]
            y, x = (j // sl) * h, (j % sl) * w
            o[y:y + m.shape[0], x:x + m.shape[1]] = m
            t = "%s %s x%.0f z%.0f az%.0f" % (r["id"][:8], r["datum"], r["x"], r["z"], r["azimut"] or 0)
            cv2.rectangle(o, (x, y), (x + w, y + 15), (0, 0, 0), -1)
            cv2.putText(o, t, (x + 3, y + 11), 0, .36, (255, 255, 255), 1, cv2.LINE_AA)
        uloz("%s/prehled/list_%02d.jpg" % (cil, n), o, [1, 82])
        n += 1
    return n


def fasady(cil, zdroj, mez=60):
    """Kolmé obrazy stěn z fotogrammetrické sítě IPR (8 cm na bod): jeden soubor na dům, stěny vedle sebe, popis v fasady.json."""
    os.makedirs(cil + "/fasady", exist_ok=True)
    meta = {}
    for f in sorted(os.listdir(zdroj)):
        o = pickle.load(open(zdroj + f, "rb"))
        L = []
        for w in o["walls"]:
            if w["area"] < mez or w.get("im") is None:
                continue
            a = cv2.imdecode(np.asarray(w["im"], np.uint8), 1)
            if a is not None:
                L.append((a, w))
        if not L:
            continue
        H = max(a.shape[0] for a, _ in L)
        W = sum(a.shape[1] + 8 for a, _ in L)
        if W > 16000:
            L = sorted(L, key=lambda t: -t[1]["area"])
            while sum(a.shape[1] + 8 for a, _ in L) > 16000:
                L.pop()
            W = sum(a.shape[1] + 8 for a, _ in L)
        out, x, st = np.zeros((H, W, 3), np.uint8), 0, []
        for a, w in L:
            out[H - a.shape[0]:, x:x + a.shape[1]] = a
            az = math.degrees(math.atan2(w["n"][0], w["n"][1])) % 360
            st.append([x, H - a.shape[0], a.shape[1], a.shape[0], round(az, 1), round(w["z0"] - 300, 2), round(w["z1"] - 300, 2)])
            x += a.shape[1] + 8
        uloz("%s/fasady/%s.webp" % (cil, o["id"]), out, [cv2.IMWRITE_WEBP_QUALITY, 82])
        meta[str(o["id"])] = st
    json.dump({"popis": "id domu (technická mapa / domy_info.json): [x, y, šířka, výška v bodech, azimut normály stěny, spodek m, vršek m ve výšce scény]; 1 bod = 8 cm",
               "domy": meta}, open(cil + "/fasady/fasady.json", "w"), ensure_ascii=False, separators=(",", ":"))
    return len(meta)


def main():
    cil = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/fotky_vetev"
    import faze
    px = foto.D
    os.makedirs(cil + "/ulice", exist_ok=True)
    pol = {i["id"]: i for i in json.load(open(px + "polozky.json"))}
    domy = [(d[0], d[1], d[2]) for d in json.load(open(WEB + "domy_info.json"))]
    kontext = (ulice(), zastavky(), domy, {k: v[0] for k, v in faze.MISTA.items()})
    vse, ulozene = [], []
    for p in foto.P:
        r = popis(p, pol[p[0]], kontext)
        f = next((c for v in ("hd", "sd") if os.path.exists(c := px + v + "/" + p[0] + ".jpg") and cv2.haveImageReader(c)), None)     # poškozené stažení přeskočit
        if f:
            r["soubor"] = "ulice/" + p[0] + ".jpg"
            shutil.copyfile(f, cil + "/" + r["soubor"])
            r["_m"], r["pocasi"], jas, syt, ost = obraz(f)
            r.update(jas=round(jas, 3), sytost=round(syt, 3), ostrost=round(ost))
            ulozene.append(r)
        vse.append(r)
    with open(cil + "/ulice.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, POLE, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(vse, key=lambda r: (not r.get("soubor"), r["ulice"], r["x"])))
    shutil.copyfile(px + "p.pkl", cil + "/p.pkl")
    n = listy(sorted(ulozene, key=lambda r: (r["ulice"], r["x"])), cil)
    print("snímků v popisu", len(vse), "uložených", len(ulozene), "listů", n)
    print("domů s obrazy stěn", fasady(cil, os.path.dirname(os.path.dirname(px)) + "/fas/"))


if __name__ == "__main__":
    main()
