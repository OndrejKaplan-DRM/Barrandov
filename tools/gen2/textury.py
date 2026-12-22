"""Skenované povrchy Poly Haven (CC0) → pole vrstev: barva 1024 px (stránky 2×2) a normály 512 px (šedé dlaždice X a Y)."""
import json
import os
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
    for k, a in {"diff": ("Diffuse", "diffuse", "col", "Color", "coll1"), "nor": ("nor_gl",), "ao": ("AO", "ao")}.items():
        for x in a:
            if x in f and "1k" in f[x]:
                t = f[x]["1k"]
                t = t.get("jpg") or t.get("png")
                o[k] = nacti(t["url"], "%stex/%s_%s.%s" % (DATA, n, k, t["url"].split(".")[-1]))
                break
    return o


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
    main()
