"""Letní koruny: šířka stromů a stromy, které jarní výškový model bez listí nevidí.

Jarní model povrchu zná listnáče bez listí. Fotogrammetrie města je z léta: koruny jsou v ní celé a jejich barva odliší strom od stavby.
Před opravou kryly kreslené koruny v lese 62 % plochy, ve skutečnosti 86 %: shora byla mezi stromy všude vidět zem.
"""
import cv2
import numpy as np

from spolecne import DATA, X0, Z0

MX, MZ = -2160., -1440.                                  # počátek fotogrammetrie shora (0,5 m)


def fotogrammetrie(h, w):
    """Letní povrch (výška − 300 m, mimo pokrytí −999) a barva shora v mřížce celé oblasti po půl metru."""
    M = np.load(DATA + "mesh_dsm_05.npy", mmap_mode="r")
    B = cv2.imread(DATA + "mesh_top_05.jpg")
    S, C = np.full((h, w), -999, np.float32), np.zeros((h, w, 3), np.uint8)
    i0, j0 = int((X0 - MX) * 2), int((Z0 - MZ) * 2)
    a, b = max(0, -j0), max(0, -i0)                      # kde fotogrammetrie začíná
    n, k = min(h - a, M.shape[0] - max(0, j0)), min(w - b, M.shape[1] - max(0, i0))
    s = np.s_[max(0, j0):max(0, j0) + n, max(0, i0):max(0, i0) + k]
    S[a:a + n, b:b + k] = np.nan_to_num(np.asarray(M[s], np.float32), nan=-699., posinf=-699., neginf=-699.) - 300
    C[a:a + n, b:b + k] = B[s]
    return S, C


def zelene(C):
    """Vegetace podle barvy letního povrchu."""
    q = cv2.GaussianBlur(C, (0, 0), 1.2).astype(np.int16)
    return (2 * q[..., 1] - q[..., 0] - q[..., 2] > 7) & (q[..., 1] >= q[..., 2] - 2) & (q.max(-1) < 190)


def leto(C, m, zem05, voz):
    """Výška korun nad zemí v létě: jen kde je povrch zelený, mimo domy, mosty a auta."""
    S, B = fotogrammetrie(*C.shape)
    L = S - zem05
    L[(S < -900) | (L > 42) | ~zelene(B) | (m > 0)] = 0
    del S, B
    L[voz & (L < 4.2)] = 0
    L[cv2.dilate(C, np.ones((5, 5), np.uint8)) < 1.] = 0     # jarní model je novější: co v něm má pod metr, je pokácené nebo zastavěné
    return cv2.morphologyEx(np.clip(L, 0, None), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))


def znacky(x, z, h, w):
    return np.clip(((x - X0) * 2).astype(int), 0, w - 1), np.clip(((z - Z0) * 2).astype(int), 0, h - 1)


def kresli(x, z, r, h, w, f=1.):
    P = np.zeros((h, w), np.uint8)
    for a, b, c in zip(np.round((x - X0) * 32 - 8).astype(int).tolist(), np.round((z - Z0) * 32 - 8).astype(int).tolist(), np.round(r * f * 32).astype(int).tolist()):
        cv2.circle(P, (a, b), c, 1, -1, 8, 4)
    return P > 0


def polomery(x, z, v, r, H, K, nejbl):
    """Poloměr z plochy, která na strom připadá: průměr stejně velkého kruhu a skutečného rozpětí, v zapojeném porostu o kus větší."""
    h, w = H.shape
    i, j = znacky(x, z, h, w)
    zn = np.zeros((h, w), bool)
    zn[j, i] = True
    d, l, k = nejbl(zn)
    q = np.zeros(h * w, np.int32)
    q[j * w + i] = np.arange(1, len(i) + 1)
    kdo = q[k][l]
    del l, q, zn
    ok = K & (H > .35 * np.r_[0, v].astype(np.float32)[kdo]) & (d < 19)
    A = np.bincount(kdo[ok], minlength=len(i) + 1)[1:] * .25
    S = np.bincount(kdo[ok], weights=(d[ok] / 2.) ** 2, minlength=len(i) + 1)[1:] * .25
    rr = np.sqrt(np.maximum(A, .1) / np.pi)
    rs = np.minimum(np.sqrt(2 * S / np.maximum(A, .1)), 1.35 * rr)
    zap = cv2.blur(K.astype(np.float32), (27, 27))[j, i]     # podíl porostu v okolí 13 m
    zap = np.clip((zap - .55) / .4, 0, 1)
    n = np.maximum(r, (rr + rs) / 2 * (1 + .22 * zap))
    return np.clip(np.where(A > 1.2, n, r), .7, np.maximum(1.2, np.minimum(8.5, .72 * v)))


def dopln(x, z, r, H, K, zak, mez=1.15):
    """Stromy do děr v porostu: body nejdál od kreslených korun."""
    h, w = H.shape
    U = (K & ~kresli(x, z, r, h, w, .94)).astype(np.uint8)
    d = cv2.distanceTransform(cv2.copyMakeBorder(U, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)[1:-1, 1:-1] / 2
    g = cv2.GaussianBlur(d, (0, 0), .8)
    V = (g >= cv2.dilate(g, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) - 1e-6) & (d > mez) & ~zak
    n, _, _, c = cv2.connectedComponentsWithStats(V.astype(np.uint8), connectivity=8)
    j, i = c[1:, 1].round().astype(int), c[1:, 0].round().astype(int)
    v = cv2.dilate(H, np.ones((5, 5), np.uint8))[j, i]
    s = v > 2.4
    i, j, v = i[s], j[s], v[s]
    return X0 + (i + .5) / 2, Z0 + (j + .5) / 2, v, np.clip(d[j, i] * 1.3, .8, 6.)


def mira(jm, x, z, r, K, les, mimo):
    P = kresli(x, z, r, *K.shape)
    t = []
    for n, m in (("les", les), ("mimo les", mimo)):
        t.append("%s: porost %.1f %%, z něj zakryto %.1f %%, korun mimo porost %.1f %%" % (n, 100 * (K & m).sum() / m.sum(), 100 * (K & P & m).sum() / max((K & m).sum(), 1), 100 * (P & ~K & m).sum() / max((P & m).sum(), 1)))
    print(jm, len(x), "stromů;", "; ".join(t), flush=True)
