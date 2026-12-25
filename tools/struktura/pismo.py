"""Písmo technické mapy: Routed Gothic (Darren Embry, SIL OFL 1.1) s doplněnými znaky ď ť △ ▽ ≈ ⌀ … a čitelnější jedničkou → font/vykres.woff2 a tabulka vzdáleností pro popisky.

Jméno „Routed“ je vyhrazené, upravené písmo se proto jmenuje Barrandov Výkres. python3 pismo.py <složka s ttf>
"""
import json
import os
import sys

import cv2
import numpy as np
from fontTools.misc.transform import Transform
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ZDE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ZDE, "..", "..", "font") + "/"
WEB = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data") + "/"
ZNAKY = " !\"%'()*+,-./0123456789:;=?ABCDEFGHIJKLMNOPQRSTUVWXYZ[]_abcdefghijklmnopqrstuvwxyzÁČĎÉĚÍŇÓŘŠŤÚŮÝŽáčďéěíňóřšťúůýžöüäÖÜß–−×·•°²³½±§‰…„“→←↑↓△▽≈⌀"
EM, OKRAJ, SIR = 40, 6, 1024                             # velikost písma v atlasu, přesah vzdáleností, šířka atlasu


def tah(pen, body, w):
    """Lomená čára tloušťky w jako obrysy (čtyřúhelníky a osmiúhelníky ve spojích), jako by ji vedla fréza."""
    for a, b in zip(body[:-1], body[1:]):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.hypot(*(b - a))
        n = np.array([-d[1], d[0]]) * w / 2
        q = [a + n, b + n, b - n, a - n]
        pen.moveTo(tuple(q[0]))
        for p in q[1:]:
            pen.lineTo(tuple(p))
        pen.closePath()
    for a in body:
        k = [(a[0] + w / 2 * np.cos(-t), a[1] + w / 2 * np.sin(-t)) for t in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
        pen.moveTo(k[0])
        for p in k[1:]:
            pen.lineTo(p)
        pen.closePath()


def dopln(f):
    gs, cm, gl, hm = f.getGlyphSet(), f.getBestCmap(), f["glyf"], f["hmtx"]
    w = 82.                                              # tloušťka tahu písma

    def pridej(zn, kresli, sirka):
        pen = TTGlyphPen(None)
        kresli(pen)
        j = "vk%04X" % ord(zn)
        f.setGlyphOrder(f.getGlyphOrder() + [j]) if j not in f.getGlyphOrder() else None
        gl[j] = pen.glyph()
        hm[j] = (int(sirka), int(getattr(gl[j], "xMin", 0) or 0))
        for t in f["cmap"].tables:
            if t.isUnicode():
                t.cmap[ord(zn)] = j

    def pismeno(z, carka_x, nav):
        g, s = cm[ord(z)], hm[cm[ord(z)]][0]

        def k(pen):
            r = DecomposingRecordingPen(gs)
            gs[g].draw(r)
            r.replay(TransformPen(pen, Transform()))
            tah(pen, [(s + carka_x, 736), (s + carka_x - 40, 540)], w)
        return k, s + nav
    k, s = pismeno("d", 60, 120)
    pridej("ď", k, s)
    k, s = pismeno("t", 40, 90)
    pridej("ť", k, s)
    pridej("△", lambda p: tah(p, [(90, 0), (760, 0), (425, 610), (90, 0)], w), 850)
    pridej("▽", lambda p: tah(p, [(90, 640), (760, 640), (425, 30), (90, 640)], w), 850)
    pridej("1", lambda p: tah(p, [(110, 575), (290, 695), (290, 41)], w), 440)       # svislá čárka místo jedničky by se v číslech parcel pletla
    pridej("…", lambda p: [tah(p, [(x, 41), (x + 1, 41)], w * 1.25) for x in (120, 370, 620)], 740)
    vl = lambda y: [(90 + t * 560, y + 75 * np.sin(t * 2 * np.pi)) for t in np.linspace(0, 1, 13)]
    pridej("≈", lambda p: (tah(p, vl(250), w), tah(p, vl(480), w)), 740)
    kr = [(400 + 300 * np.cos(t), 368 + 300 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 25)]
    pridej("⌀", lambda p: (tah(p, kr, w), tah(p, [(110, 30), (690, 706)], w)), 800)
    f["maxp"].numGlyphs = len(f.getGlyphOrder())


def uloz(src, cil, jmeno):
    f = TTFont(src)
    dopln(f)
    for r in f["name"].names:
        if r.nameID in (1, 3, 4, 6, 16):
            r.string = jmeno.replace(" ", "") if r.nameID == 6 else jmeno
    f.save(cil + ".ttf")
    f.flavor = "woff2"
    f.save(cil + ".woff2")
    return cil + ".ttf"


def atlas(ttf):
    """Vzdálenost od obrysu: 128 = obrys, uvnitř víc; 1 bod atlasu = 128 / OKRAJ."""
    N = 8                                                # zvětšení při výpočtu
    F = ImageFont.truetype(ttf, EM * N)
    G, x, y, rada = {}, 0, 0, 0
    L = []
    for z in ZNAKY:
        a, b, c, d = F.getbbox(z, anchor="ls")
        s = F.getlength(z) / (EM * N)
        if c <= a or d <= b:
            G[z] = [0, 0, 0, 0, 0, 0, round(s, 4)]
            continue
        x0, y0 = int(np.floor(a / N)) - OKRAJ, int(np.floor(b / N)) - OKRAJ
        w, h = int(np.ceil(c / N)) + OKRAJ - x0, int(np.ceil(d / N)) + OKRAJ - y0
        im = Image.new("L", (w * N, h * N))
        ImageDraw.Draw(im).text((-x0 * N, -y0 * N), z, 255, font=F, anchor="ls")
        m = (np.asarray(im) > 127).astype(np.uint8)
        v = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
        v = cv2.resize(v.astype(np.float32) / N, (w, h), interpolation=cv2.INTER_AREA)
        q = np.clip(128 + v / OKRAJ * 127, 0, 255).astype(np.uint8)
        if x + w > SIR:
            x, y, rada = 0, y + rada, 0
        L.append((x, y, q))
        G[z] = [x, y, w, h, round(x0 / EM, 4), round(-(y0 + h) / EM, 4), round(s, 4)]
        x, rada = x + w, max(rada, h)
    V = y + rada
    A = np.zeros((V, SIR), np.uint8)
    for x, y, q in L:
        A[y:y + q.shape[0], x:x + q.shape[1]] = q
    return A, G


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/pismo/rg/dist/ttf"
    t = uloz(src + "/routed-gothic.ttf", "/tmp/pismo/vykres", "Barrandov Vykres")
    os.replace("/tmp/pismo/vykres.woff2", FONT + "vykres.woff2")
    A, G = atlas(t)
    cv2.imwrite(WEB + "vykres_pismo.webp", A, [cv2.IMWRITE_WEBP_QUALITY, 101])
    json.dump(dict(em=EM, okraj=OKRAJ, w=A.shape[1], h=A.shape[0], z=G), open(os.path.join(ZDE, "pismo.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("atlas", A.shape, "znaků", len(G), "%d kB, písmo %d kB" % (os.path.getsize(WEB + "vykres_pismo.webp") // 1024, os.path.getsize(FONT + "vykres.woff2") // 1024))
    cv2.imwrite("/tmp/atlas.png", A)


if __name__ == "__main__":
    sys.exit(main())
