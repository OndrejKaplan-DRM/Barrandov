"""Výběr zvuků měřením a sítí CLAP (shoda zvuku s větou): rozstříhá nahrávky na jednotlivé zvuky, vyřadí přebuzené, zašuměné a nepodobné.

python3 vyber.py rozbor     → $ZVUK/rozbor.pkl (dá se přerušit a navázat)
python3 vyber.py vyber      → $ZVUK/vyber.json a výpis, co se vybralo a s jakou jistotou
Nikdo to neposlouchal: výběr stojí na měření. Pražské nahrávky (škola Panská) mají při stejné shodě přednost.
"""
import json
import os
import pickle
import sys
import time

import numpy as np
import onnxruntime as ort
import scipy.signal as ss
import soundfile as sf
from tokenizers import Tokenizer

from skupiny import RUCNE, SKUPINY, ZAKAZ, Z

PREDNOST = set()                                              # čísla nahrávek, které mají vyhrát i se slabší shodou
SR, H = 48000, 240                                            # obálka po 5 ms


def nacti(p, mx=80):
    with sf.SoundFile(p) as s:
        x = []
        for _ in range(0, int(mx), 5):
            try:
                y = s.read(s.samplerate * 5, dtype="float32", always_2d=True)
            except (RuntimeError, sf.LibsndfileError):         # stažený je jen začátek souboru
                break
            if not len(y):
                break
            x.append(y)
        sr = s.samplerate
    x = np.concatenate(x)[:, :2]
    if sr != SR:
        g = np.gcd(sr, SR)
        x = ss.resample_poly(x, SR // g, sr // g, axis=0).astype(np.float32)
    return x - x.mean(0)


def obalka(m, h=H):
    n = len(m) // h
    return 10 * np.log10((m[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12)


def udalosti(m, a, b, mez):
    """Jednotlivé zvuky podle obálky: (začátek, konec, vrchol dB); mez = nejkratší ticho mezi nimi [s]."""
    e = obalka(m)
    mx, fl = e.max(), np.percentile(e, 8)
    on = e > max(mx - 30, fl + 8)
    o, i, n, g = [], 0, len(e), max(1, int(mez * SR / H))
    while i < n:
        if not on[i]:
            i += 1
            continue
        j = last = i
        while j < n and j - last <= g:
            if on[j]:
                last = j
            j += 1
        s, z = max(0, i - 2), min(n, last + 2)
        k = z
        while k < n and e[k] > max(mx - 48, fl + 3) and k - z < int(min(.45, b * .4) * SR / H) and not (k > last + 6 and on[k]):
            k += 1
        d, p = (k - s) * H / SR, e[s:z].max()
        if d >= a * .8 and p > mx - 13:
            o.append((s * H, min(k * H, s * H + int(b * SR)), float(p)))
        i = max(last + 1, z)
    return o, float(mx), float(fl)


def smycka(m, a, b):
    """Nejklidnější úsek na smyčku: malé výkyvy hlasitosti, žádné rány."""
    e = obalka(m, 2400)
    w = int(b * SR / 2400)
    if len(e) < int(a * SR / 2400):
        return None
    w = min(w, len(e))
    n = None
    for s in range(0, max(1, len(e) - w + 1), 4):
        q = e[s:s + w]
        v = q.std() + max(0, q.max() - np.median(q) - 7) * .7 - .04 * np.median(q)
        if n is None or v < n[0]:
            n = (v, s * 2400)
    return n[1], n[1] + w * 2400, float(n[0])


def mereni(x):
    m = x.mean(1)
    n = min(len(m), SR * 8)
    sp = np.abs(np.fft.rfft(m[:n] * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    cs = np.cumsum(sp) / (sp.sum() + 1e-20)
    pk = float(np.abs(x).max() + 1e-9)
    return dict(d=round(len(x) / SR, 3), pk=round(20 * np.log10(pk), 1), r10=int(f[np.searchsorted(cs, .1)]), r50=int(f[np.searchsorted(cs, .5)]), r99=int(f[min(len(f) - 1, np.searchsorted(cs, .99))]), clip=round(float((np.abs(m) >= np.abs(m).max() * .995).mean()), 4))


# --- síť CLAP (Xenova/larger_clap_general, ONNX)
def _banka():
    hz = lambda m: np.where(m >= 15, 1000 * np.exp(np.log(6.4) / 27 * (m - 15)), 200 / 3 * m)
    mel = lambda f: f / (200 / 3) if f < 1000 else 15 + np.log(f / 1000) / (np.log(6.4) / 27)
    p = hz(np.linspace(mel(50.), mel(14000.), 66))
    d, s = np.diff(p), p[:, None] - np.linspace(0, SR / 2, 513)[None]
    w = np.maximum(0, np.minimum(-s[:-2] / d[:-1, None], s[2:] / d[1:, None]))
    return (w * (2 / (p[2:] - p[:-2]))[:, None]).astype(np.float32)


BA, OK = _banka(), (.5 - .5 * np.cos(2 * np.pi * np.arange(1024) / 1024)).astype(np.float32)


def _mel(x):
    n = 480000
    x = x[:n] if len(x) >= n else np.pad(np.tile(x, max(1, n // max(1, len(x)))), (0, n - len(x) * max(1, n // max(1, len(x)))))
    x = np.pad(x.astype(np.float32), 512, mode="reflect")
    fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[np.arange(0, len(x) - 1023, 480)] * OK
    return 10 * np.log10(np.maximum(1e-10, (np.abs(np.fft.rfft(fr, axis=1)).astype(np.float32) ** 2) @ BA.T))


class Ucho:
    def __init__(self):
        o = ort.SessionOptions()
        o.intra_op_num_threads = 2
        self.a = ort.InferenceSession(Z + "clap/audio_model.onnx", o, providers=["CPUExecutionProvider"])

    def zvuk(self, X):
        e = self.a.run(None, {"input_features": np.stack([_mel(x) for x in X])[:, None].astype(np.float32)})[0]
        return e / np.linalg.norm(e, axis=1, keepdims=True)

    @staticmethod
    def vety(L):
        t, tk, o = ort.InferenceSession(Z + "clap/text_model.onnx", providers=["CPUExecutionProvider"]), Tokenizer.from_file(Z + "clap/tokenizer.json"), []
        tk = tk.compile() if hasattr(tk, "compile") else tk          # knihovna od verze 1.0
        for v in L:
            i = np.array([tk.encode("the sound of " + v).ids], np.int64)
            f = {"input_ids": i}
            if len(t.get_inputs()) > 1:
                f["attention_mask"] = np.ones_like(i)
            o.append(t.run(None, f)[0][0])
        e = np.array(o)
        return e / np.linalg.norm(e, axis=1, keepdims=True)


def rozbor():
    K = json.load(open(Z + "kandidati.json", encoding="utf-8"))
    f = Z + "rozbor.pkl"
    DB = pickle.load(open(f, "rb")) if os.path.exists(f) else {}
    u, t0, B = Ucho(), time.time(), []

    def vyplach():
        for (kl, _, z), e in zip(B, u.zvuk([q[1] for q in B]) if B else []):
            DB[kl] = dict(z, emb=e.astype(np.float16))
        B.clear()
    n = 0
    for jm, (_, _, _, (a, b), sm, _) in SKUPINY.items():
        for c in K.get(jm, []):
            p, kl = Z + "fs/%d.flac" % c["id"], (jm, c["id"])
            if any((*kl, j) in DB for j in range(2)) or (*kl, -1) in DB or not os.path.exists(p):
                continue
            try:
                x = nacti(p)
            except (RuntimeError, ValueError, sf.LibsndfileError) as e:
                print("chyba", c["id"], str(e)[:60])
                continue
            m = x.mean(1)
            if len(m) < SR * .05 or np.abs(m).max() < 1e-3:
                continue
            zak = dict(nazev=c["nazev"], autor=c["autor"], id=c["id"], skup=jm)
            if sm:
                q = smycka(m, a, b)
                if q:
                    y = x[q[0]:q[1]]
                    B.append(((*kl, 0), y.mean(1), dict(zak, s=q[0], e=q[1], klid=round(q[2], 1), snr=99, **mereni(y))))
            else:
                krok = jm.startswith("krok") or jm == "mic"
                ev, mx, fl = udalosti(m, a, b, .07 if krok else .18 if jm.startswith("stekot") else .35)
                ev.sort(key=lambda q: -q[2])
                if krok and ev:                                # kroky jedné nahrávky se posuzují najednou: patří k sobě
                    ev = ev[:14]
                    y = np.concatenate([x[s:e] for s, e, _ in ev])
                    B.append(((*kl, 0), y.mean(1), dict(zak, kusy=[(int(s), int(e), round(p, 1)) for s, e, p in ev], s=int(ev[0][0]), e=int(ev[0][1]), snr=round(mx - fl, 1), **mereni(y))))
                else:
                    for j, (s, e, _) in enumerate(ev[:3]):
                        y = x[s:e]
                        B.append(((*kl, j), y.mean(1), dict(zak, s=int(s), e=int(e), snr=round(mx - fl, 1), **mereni(y))))
                if not ev:
                    DB[(*kl, -1)] = None
            n += 1
            if len(B) >= 12:
                vyplach()
            if n % 100 == 0:
                pickle.dump(DB, open(f + ".t", "wb"))
                os.replace(f + ".t", f)
                print(n, "%.0f s" % (time.time() - t0), flush=True)
    vyplach()
    pickle.dump(DB, open(f, "wb"))
    print("HOTOVO", n, len(DB), "%.0f s" % (time.time() - t0))


def vyber():
    DB = {k: v for k, v in pickle.load(open(Z + "rozbor.pkl", "rb")).items() if v}
    J = list(SKUPINY)
    T = Ucho.vety([SKUPINY[j][5] for j in J] + list(ZAKAZ))
    kl = list(DB)
    S = np.stack([DB[k]["emb"].astype(np.float32) for k in kl]) @ T.T
    S = (S - S.mean(0)) / S.std(0)                             # odchylka od průměru sady: různé věty mají jinou základní shodu
    O = {}
    for gi, jm in enumerate(J):
        n, (a, b), sm = SKUPINY[jm][2], SKUPINY[jm][3], SKUPINY[jm][4]
        R = []
        for i, k in enumerate(kl):
            q = DB[k]
            if k[0] != jm or q["clip"] > .015 or q["r99"] < 2200 and jm not in ("hrom", "ruch_noc") or q["snr"] < 15:
                continue
            zak = max(0, S[i, len(J):].max() - 1.2)
            v = S[i, gi] - .55 * zak + (.45 if "panska" in q["autor"].lower() or "prague" in q["nazev"].lower() else 0) + min(.5, (q["snr"] - 25) * .02 if q["snr"] < 90 else 0) - (.12 * max(0, q["klid"] - 1.5) if sm else 0) - 2 * max(0, q["pk"] > -.05 and q["clip"] > .002)
            if "kusy" in q:                                     # kroky: víc došlapů z jedné nahrávky zní jako jeden člověk
                v += .22 * min(6, len(q["kusy"])) - 1.3
            v += 1.2 if q["id"] in PREDNOST else 0
            R.append((float(v), k, float(S[i, gi]), float(zak)))
        R.sort(key=lambda r: -r[0])
        V, au, id_ = [], {}, set()
        for i in RUCNE.get(jm, ()):                                 # z každé určené nahrávky nejsilnější úsek
            i, od = i if isinstance(i, tuple) else (i, None)
            k = max((k for k in kl if k[1] == i), key=lambda k: S[kl.index(k), gi])
            if od is not None:                                      # úsek od dané vteřiny
                DB[k] = dict(DB[k], s=int(od * SR), e=int(od * SR) + DB[k]["e"] - DB[k]["s"])
            V.append((9., k, float(S[kl.index(k), gi]), 0.))
        R = [] if V else R
        krok = jm.startswith("krok") or jm == "mic"
        for v, k, s, zk in R:
            q = DB[k]
            if k[1] in id_ and not krok or au.get(q["autor"], 0) >= max(1, n // 2):
                continue
            e = q["emb"].astype(np.float32)
            if any(e @ DB[w[1]]["emb"].astype(np.float32) > .93 for w in V):
                continue
            V.append((v, k, s, zk))
            au[q["autor"]] = au.get(q["autor"], 0) + 1
            id_.add(k[1])
            if len(V) >= (max(1, round(n / 4)) if krok else n):
                break
        O[jm] = []
        for v, k, s, zk in V:
            q = DB[k]
            O[jm].append({x: q[x] for x in ("nazev", "autor", "id", "s", "e", "snr", "d", "r50") if x in q} | dict(shoda=round(s, 2), skore=round(v, 2)) | (dict(kusy=q["kusy"]) if krok else {}))
        print("%-13s" % jm, " | ".join("%s~%s %.1f/%.1f %s" % (DB[k]["nazev"][:30], DB[k]["autor"][:10], s, v, "%d×" % len(DB[k]["kusy"]) if "kusy" in DB[k] else "%ds" % DB[k]["d"]) for v, k, s, _ in V))
    json.dump(O, open(Z + "vyber.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    {"rozbor": rozbor, "vyber": vyber}[sys.argv[1]]()
