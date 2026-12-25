"""Z vybraných nahrávek (vyber.json) soubory pro stránku: krátké zvuky v jednom MP3 s tabulkou výřezů, smyčky beze švu zvlášť, a seznam autorů.

python3 sestav.py   → web/data/zvuky.json, zvuky.mp3, smy_*.mp3 a docs/zvuky_autori.csv
"""
import csv
import json
import os
import subprocess

import numpy as np
import scipy.signal as ss
import soundfile as sf

from skupiny import REPO, SKUPINY, Z
from vyber import SR, mereni, nacti, obalka

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
STEREO = {"ruch_den", "ruch_noc", "dest", "listi", "cvrcci"}
KROKU = {"krok_beton": 10, "krok_podpatek": 6, "krok_sterk": 7, "krok_trava": 7, "krok_snih": 7, "krok_drevo": 5, "mic": 6}
VRCHOL = {"auto_jede", "auto_mokro", "autobus", "tram_jede", "tram_oblouk", "tram_odjezd"}                          # u průjezdů se ukládá, kdy je vůz nejblíž
SAMI = VRCHOL | {"hrom", "sirena", "zvon", "tram_dvere", "smich"}                     # delší zvuky mají vlastní soubor a načtou se, až když jsou potřeba
# hlasitost proti ostatním [dB] po srovnání nejsilnějších 50 ms (smyčky podle střední hodnoty)
HL = {"pes_dech": -4, "znamka": -4, "kos": -3, "rorys": -3}
# spodní hranice [Hz]: hukot větru a silnice pod zvukem pryč
DOLE = dict({k: 110 for k in KROKU}, stekot_maly=160, stekot_velky=110, znamka=400, kos=600, sykora=1200, penkava=900, vrabci=900, rorys=1200, holub=180, vrana=250, auto_mokro=80, auto_jede=55, zvon=90, sirena=120)


def propust(x, jm):
    b, a = ss.butter(3, DOLE.get(jm, 45) / (SR / 2), "high")
    return ss.lfilter(b, a, x, axis=0).astype(np.float32)




def okraje(x, d0=.004, d1=None):
    n = max(1, int(d0 * SR))
    x[:n] *= np.linspace(0, 1, n)[:, None]
    k = int(min(len(x) * .35, (d1 or (.10 if len(x) < SR else .4)) * SR))
    x[-k:] *= (np.cos(np.linspace(0, np.pi, k))[:, None] * .5 + .5)
    return x


def srovnej(x, db=-11):
    m = x.mean(1)
    w = int(.05 * SR)
    q = np.sqrt(np.convolve(m ** 2, np.ones(w) / w, "same").max() + 1e-12) if len(m) > w else np.sqrt((m ** 2).mean() + 1e-12)
    g = min(10 ** (db / 20) / q, .89 / (np.abs(x).max() + 1e-9) * 1.7)
    y, t = x * g, .7
    h = np.abs(y)
    return np.where(h > t, np.sign(y) * (t + (.89 - t) * np.tanh((h - t) / (.89 - t))), y).astype(np.float32)


def kolem_vrcholu(p, s, e, d):
    """Průjezd: výřez dlouhý d s vrcholem hlasitosti uprostřed (co nejblíž, jak to nahrávka dovolí)."""
    m = np.convolve(10 ** (obalka(p.mean(1), 2400) / 10), np.ones(15) / 15, "same")
    i, j = s // 2400, max(s // 2400 + 1, min(len(m), e // 2400))
    v = (i + int(np.argmax(m[i:j]))) * 2400
    z = max(0, min(len(p) - int(d * SR), v - int(d * SR / 2)))
    return z, min(len(p), z + int(d * SR))


def kratky(p, s, e, jm):
    if jm in VRCHOL - {"tram_odjezd", "tram_oblouk"}:
        s, e = kolem_vrcholu(p, s, e, SKUPINY[jm][3][1])
    if jm in KROKU:
        e = max(e, s + int(.26 * SR))
    x = propust(p[max(0, s - 480):e], jm).mean(1, keepdims=True)
    m = obalka(x[:, 0])
    k = max(0, int(np.argmax(m > m.max() - (17 if jm in KROKU else 34))) - (3 if jm in KROKU else 1)) * 240 if jm not in VRCHOL else 0                    # ticho před zvukem pryč
    return srovnej(okraje(x[k:].copy(), .6 if jm in VRCHOL else .003, 1.0 if jm in VRCHOL else None), -11 + HL.get(jm, 0))


def smycka(p, s, e, jm):
    x = propust(p[s:e], jm)
    x = x if jm in STEREO and x.shape[1] > 1 else x.mean(1, keepdims=True)
    f = int(min(1.5 * SR, len(x) * .18))
    n = len(x) - f
    y, t = x[:n].copy(), np.linspace(0, np.pi / 2, f)[:, None]
    y[:f] = x[:f] * np.sin(t) + x[n:n + f] * np.cos(t)                                    # konec přechází do začátku
    y *= min(10 ** (-23 / 20) / np.sqrt((y.mean(1) ** 2).mean() + 1e-12), .85 / (np.abs(y).max() + 1e-9))
    o = int(.2 * SR)
    return np.concatenate([y[-o:], y, y[:o]]), .2, .2 + n / SR


def mp3(x, soub, q):
    t = Z + "t.wav"
    sf.write(t, x, SR, subtype="PCM_16")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", t, "-ar", "44100", "-codec:a", "libmp3lame", "-q:a", str(q), "-map_metadata", "-1", W + soub], check=True)
    return os.path.getsize(W + soub)


def main():
    V = json.load(open(Z + "vyber.json", encoding="utf-8"))
    T, D, poz, au = dict(soubor="zvuky.mp3", k={}, s={}, v={}, f={}), [], 0., []
    for jm, (_, _, n, (a, b), sm, _) in SKUPINY.items():
        if not V.get(jm):
            print("bez zvuku:", jm)
            continue
        for q in V[jm]:
            au.append([jm, q["nazev"].strip(), q["autor"], "https://freesound.org/s/%d/" % q["id"], "CC0 1.0"])
        if sm:
            q = V[jm][0]
            x, o, z = smycka(nacti(Z + "fs/%d.flac" % q["id"]), q["s"], q["e"], jm)
            v = mp3(x, "smy_%s.mp3" % jm, 5)
            T["s"][jm] = ["smy_%s.mp3" % jm, round(o, 3), round(z, 3)]
            print("%-13s smyčka %.0f s, %d kB: %s" % (jm, z - o, v / 1024, q["nazev"]))
            continue
        L = []
        if jm in KROKU:                                                              # kroky: z každé nahrávky ty, které se od sebe moc neliší
            for q in V[jm]:
                x, P = nacti(Z + "fs/%d.flac" % q["id"]), q["kusy"]
                med = np.median([p for _, _, p in P])
                P = [(s, e) for s, e, p in P if abs(p - med) < 6]
                L += [kratky(x, s, e, jm) for s, e in P[:-(-KROKU[jm] // len(V[jm]))]]
            L = L[:KROKU[jm]]
        else:
            L = [kratky(nacti(Z + "fs/%d.flac" % q["id"]), q["s"], q["e"], jm) for q in V[jm]]
        if jm in VRCHOL - {"tram_odjezd", "tram_oblouk"}:                # průjezd bez příjezdu nebo odjezdu se nehodí
            L = [y for y in L if 1.5 < np.argmax(np.convolve(10 ** (obalka(y[:, 0], 2400) / 10), np.ones(9) / 9, "same")) * .05 < len(y) / SR - 1.5]
        T["k"][jm], D0, poz0 = [], D, poz
        if jm in SAMI:
            D, poz = [], 0.
        for y in L:
            y = y[:int((b + .3) * SR)]
            T["k"][jm].append([round(poz, 3), round(len(y) / SR, 3)])
            if jm in VRCHOL:
                e = np.convolve(10 ** (obalka(y[:, 0], 2400) / 10), np.ones(9) / 9, "same")
                T["v"].setdefault(jm, []).append(round(float(np.argmax(e)) * .05, 2))
            D += [y, np.zeros((int(.08 * SR), 1), np.float32)]
            poz += len(y) / SR + int(.08 * SR) / SR
        if jm in SAMI:
            T["f"][jm] = "dl_%s.mp3" % jm
            mp3(np.concatenate(D), T["f"][jm], 5)
            D, poz = D0, poz0
        print("%-13s %2d kusů, %.1f s" % (jm, len(L), sum(len(y) for y in L) / SR), mereni(np.repeat(L[0], 2, 1))["r50"], "Hz")
    v = mp3(np.concatenate(D), "zvuky.mp3", 4)
    json.dump(T, open(W + "zvuky.json", "w", encoding="utf-8"), separators=(",", ":"))
    with open(REPO + "docs/zvuky_autori.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["zvuk", "nahrávka", "autor", "odkaz", "licence"])
        w.writerows(au)
    vse = sum(os.path.getsize(W + f) for f in [T["soubor"], *T["f"].values(), *(q[0] for q in T["s"].values())])
    print("krátké zvuky %.0f s, %.1f MB; smyček %d; celkem %.1f MB" % (poz, v / 1e6, len(T["s"]), vse / 1e6))


if __name__ == "__main__":
    main()
