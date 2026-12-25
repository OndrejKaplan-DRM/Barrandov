"""Skenované povrchy Poly Haven (CC0) → pole vrstev: barva 1024 px (stránky 2×2) a normály 512 px (šedé dlaždice X a Y)."""
import json
import os
import sys
import urllib.request as u

import cv2
import numpy as np

from spolecne import DATA

W = "/home/claude/barrandov/web/data/"
UA = {"User-Agent": "barrandov-sim/2.0"}
VRSTVY = ["asphalt_02", "asphalt_04", "concrete_pavers", "herringbone_pavement_02", "overgrown_concrete_pavers", "square_cobblestone", "gravel_stones", "gravel_floor_02",
          "leafy_grass", "withered_grass", "forrest_ground_01", "dry_decay_leaves", "concrete_wall_008", "white_plaster_rough_01", "bitumen", "clay_roof_tiles_02",
          "playground_sand", "rubber_tiles", "brick_wall_10", "park_dirt", "box_profile_metal_sheet", "bark_brown_02", "sparse_grass", "concrete_floor_02"]
S, N = 1024, 512


def nacti(url, fn):
    if not os.path.exists(fn):
        with open(fn, "wb") as f:
            f.write(u.urlopen(u.Request(url, headers=UA), timeout=120).read())
    return fn


def mapy(n):
    fn = DATA + "tex/%s.json" % n
    nacti("https://api.polyhaven.com/files/" + n, fn)
    f = json.load(open(fn))
    o = {}
    for k, a in {"diff": ("Diffuse", "diffuse", "col", "Color", "coll1"), "nor": ("nor_gl",), "ao": ("AO", "ao"), "rough": ("Rough", "rough", "Roughness"), "disp": ("Displacement", "Disp", "disp")}.items():
        for x in a:
            if x in f and "1k" in f[x]:
                t = f[x]["1k"]
                t = t.get("jpg") or t.get("png")
                o[k] = nacti(t["url"], "%stex/%s_%s.%s" % (DATA, n, k, t["url"].split(".")[-1]))
                break
    return o


def parketa():
    """Vlastní dlažba 20 × 10 cm kladená na parketu po dvojicích (tak je na Barrandově): barva a sklon hran, 2,4 m."""
    n = 1024
    g = (np.arange(n) + .5) / n * 2.4
    x, y = np.meshgrid(g, g)
    i, j = (x // .2).astype(int), (y // .2).astype(int)
    u, v = x % .2, y % .2
    o = (i + j) % 2 == 0
    a, b = np.where(o, u, v), np.where(o, v, u)          # a podél kostky, b napříč dvojicí
    k = (b // .1).astype(int)
    b = b % .1
    r = np.random.RandomState(3).rand(12, 12, 2, 3)[j, i, k]
    d = np.minimum(np.minimum(a, .2 - a), np.minimum(b, .1 - b))
    h = np.clip((d - .0015) / .005, 0, 1)
    h = h * h * (3 - 2 * h) * .004 + (r[..., 0] - .5) * .0016
    s = cv2.resize(cv2.imread(mapy("concrete_floor_02")["diff"], 0), (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    s = s - cv2.GaussianBlur(s, (0, 0), 24)
    al = (.86 + .28 * r[..., 1]) * (1 + s * 1.6)
    sp = np.clip((.0035 - d) / .002, 0, 1)
    al = al * (1 - sp * .62)
    lin = np.stack([al * (1 + .05 * (r[..., 2] - .5)), al, al * (1 - .05 * (r[..., 2] - .5))], -1)
    h = h + s * .0008
    dx = np.roll(h, -1, 1) - np.roll(h, 1, 1)
    dy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    q = 2 * 2.4 / n
    N_ = np.stack([-dx / q, dy / q, np.ones_like(h)], -1)
    return lin, N_ / np.linalg.norm(N_, axis=-1, keepdims=True)


def drsnost():
    """povR.webp: odchylka drsnosti od průměru vrstvy (0,5 = průměr), dlaždice 512 px po osmi; průměrnou drsnost drží tabulka materiálů."""
    R = []
    for n in VRSTVY:
        m = mapy(n)
        if "rough" not in m:
            print("bez mapy drsnosti:", n)
            R.append(np.full((N, N), 128, np.uint8))
            continue
        q = cv2.resize(cv2.imread(m["rough"], 0), (N, N), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        if n == "herringbone_pavement_02":               # vlastní parketa má jiné rozměry: drsnost z jejího odstínu (tmavá spára je hrubá)
            a = cv2.resize(parketa()[0].astype(np.float32).mean(-1), (N, N), interpolation=cv2.INTER_AREA)
            q = .75 - .25 * (a / a.mean() - 1)
        z = float(np.clip(.06 / max(q.std(), 1e-3), 1, 5))          # skoro stejnoměrné mapy zesílit, ať je rozdíl zrn a spár znát
        R.append(np.clip(((q - q.mean()) * z + .5) * 255, 0, 255).astype(np.uint8))
        print(n, "drsnost %.2f ± %.2f" % (q.mean(), q.std()), flush=True)
    while len(R) % 8:
        R.append(np.full((N, N), 128, np.uint8))
    fn = W + "povR.webp"
    cv2.imwrite(fn, np.vstack([np.hstack(R[i:i + 8]) for i in range(0, len(R), 8)]), [cv2.IMWRITE_WEBP_QUALITY, 80])
    print("povR.webp %.2f MB" % (os.path.getsize(fn) / 1e6))


def vyska():
    """povH.webp: výška reliéfu (1 = vršek, 0 = nejhlubší spára), dlaždice 512 px po osmi; rozpětí v metrech, které odpovídá mapě sklonu, vypíše do povrchy.json."""
    j = json.load(open(W + "povrchy.json"))
    H = []
    for k, n in enumerate(VRSTVY):
        m = mapy(n)
        rozmer = j["vrstvy"][k]["m"]
        if n == "herringbone_pavement_02":
            nn, rozmer = parketa()[1].astype(np.float32), 2.4
            h = None
        else:
            nn = cv2.imread(m["nor"]).astype(np.float32)[..., ::-1] / 127.5 - 1
            h = cv2.imread(m["disp"], cv2.IMREAD_UNCHANGED) if "disp" in m else None
        z = np.maximum(nn[..., 2], .2)
        gx, gy = -nn[..., 0] / z, nn[..., 1] / z            # sklon plochy ve směru sloupců a řádků (nor_gl má osu Y nahoru)
        if h is None:                                       # bez mapy výšek: složí se ze sklonů (Frankot a Chellappa 1988)
            u, v = np.meshgrid(np.fft.fftfreq(gx.shape[1]) * 2 * np.pi, np.fft.fftfreq(gx.shape[0]) * 2 * np.pi)
            q = u * u + v * v
            q[0, 0] = 1
            h = np.real(np.fft.ifft2((-1j * u * np.fft.fft2(gx) - 1j * v * np.fft.fft2(gy)) / q))
        h = (h if h.ndim == 2 else h[..., 0]).astype(np.float32)
        a, b = np.percentile(h, [1, 99.5])
        h = np.clip((h - a) / max(b - a, 1e-6), 0, 1)
        h5 = cv2.resize(h, gx.shape[::-1], interpolation=cv2.INTER_AREA)
        krok = rozmer / gx.shape[1]
        dx, dy = (np.roll(h5, -1, 1) - np.roll(h5, 1, 1)) / (2 * krok), (np.roll(h5, -1, 0) - np.roll(h5, 1, 0)) / (2 * krok)
        A = float((dx * gx + dy * gy).sum() / max((dx * dx + dy * dy).sum(), 1e-9))      # rozpětí v metrech metodou nejmenších čtverců
        r = float(np.corrcoef(np.r_[dx.ravel(), dy.ravel()], np.r_[gx.ravel(), gy.ravel()])[0, 1])
        print("%-28s rozpětí %5.1f mm, shoda se sklonem %.2f, střední výška %.2f" % (n, A * 1000, r, h.mean()), flush=True)
        j["vrstvy"][k]["h"] = round(max(0., A), 4)
        H.append(np.round(cv2.resize(h, (N, N), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8))
    while len(H) % 8:
        H.append(np.full((N, N), 255, np.uint8))
    fn = W + "povH.webp"
    cv2.imwrite(fn, np.vstack([np.hstack(H[i:i + 8]) for i in range(0, len(H), 8)]), [cv2.IMWRITE_WEBP_QUALITY, 80])
    json.dump(j, open(W + "povrchy.json", "w"))
    print("povH.webp %.2f MB" % (os.path.getsize(fn) / 1e6))


def main():
    info = json.load(u.urlopen(u.Request("https://api.polyhaven.com/assets?t=textures", headers=UA), timeout=60))
    B, NX, T = [], [], []
    for n in VRSTVY:
        m = mapy(n)
        d = cv2.resize(cv2.imread(m["diff"]), (S, S), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        lin = np.where(d <= .04045, d / 12.92, ((d + .055) / 1.055) ** 2.4)
        if "ao" in m:
            ao = cv2.resize(cv2.imread(m["ao"], 0), (S, S), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
            lin = lin * (.45 + .55 * ao)
        vl = parketa() if n == "herringbone_pavement_02" else None
        if vl:
            lin = vl[0].astype(np.float32)
        # velké skvrny pryč, aby se opakování dlaždice neprozradilo
        if n not in ("bitumen", "clay_roof_tiles_02", "brick_wall_10", "box_profile_metal_sheet"):
            p = np.pad(lin, ((S // 2, S // 2), (S // 2, S // 2), (0, 0)), mode="wrap")
            b = cv2.GaussianBlur(p, (0, 0), 90)[S // 2:-S // 2, S // 2:-S // 2]
            lin = lin * (lin.mean((0, 1)) / np.maximum(b, 1e-3)) ** .8
        # průměr na 0,18, ať se vejdou světlá i tmavá zrna
        k = .18 / lin.mean((0, 1)).clip(1e-3)
        lin = np.clip(lin * k, 0, 1)
        st = lin.mean((0, 1))
        s = np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
        B.append(np.round(s * 255).astype(np.uint8))
        nn = cv2.resize(cv2.imread(m["nor"]), (N, N), interpolation=cv2.INTER_AREA)
        if vl:
            nn = cv2.resize(np.round((vl[1][..., [2, 1, 0]] * .5 + .5) * 255).astype(np.uint8), (N, N), interpolation=cv2.INTER_AREA)
        NX += [nn[:, :, 2], nn[:, :, 1]]
        T.append(dict(n=n, m=round(info[n]["dimensions"][0] / 1000, 3), prumer=[round(float(x), 4) for x in st[::-1]]))
        print(n, T[-1]["m"], T[-1]["prumer"], flush=True)
    v = 0
    for k in range(0, len(B), 4):
        q = B[k:k + 4] + [np.zeros_like(B[0])] * (4 - len(B[k:k + 4]))
        fn = W + "povB_%d.webp" % (k // 4)
        cv2.imwrite(fn, np.vstack([np.hstack(q[:2]), np.hstack(q[2:])]), [cv2.IMWRITE_WEBP_QUALITY, 82])
        v += os.path.getsize(fn)
    while len(NX) % 8:
        NX.append(np.full((N, N), 128, np.uint8))
    r = [np.hstack(NX[i:i + 8]) for i in range(0, len(NX), 8)]
    fn = W + "povN.webp"
    cv2.imwrite(fn, np.vstack(r), [cv2.IMWRITE_WEBP_QUALITY, 84])
    v += os.path.getsize(fn)
    json.dump(dict(S=S, N=N, vrstvy=T), open(W + "povrchy.json", "w"))
    print("celkem %.1f MB" % (v / 1e6))


if __name__ == "__main__":
    drsnost() if "drsnost" in sys.argv else vyska() if "vyska" in sys.argv else (main(), drsnost(), vyska())
