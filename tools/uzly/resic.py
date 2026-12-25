"""Vyřeší všechny víceúrovňové uzly a uloží jeden popis, který čtou další kroky (povrch, výšky, stavby, domy, aplikace).

Vstup plochy0.pkl (pohled shora) a podklady ze zdroje.py; výstup
  plochy.pkl            povrch na úrovni země
  uzly/reseni.pkl       mosty, podchody, průchody, schodiště, záplaty výškového pole
  uzly.json             zakázaná místa pro stromy a auta, osy podchodů pro osvětlení
Ruční posudky (co výpočet nepozná) jsou v posudky.json: {id: {vynechat: důvod} nebo přepsané rozměry}.
"""
import json
import os
import pickle
import sys
import time

import numpy as np
import shapely
from shapely import STRtree

import doplnky
import jizdni
import mostni
import podchody
import pruchody
import schodiste
import schody_osm
import uzke
from spolecne import KOD, rucni_fasady, uloz, vystup
from zdroje import OUT, UZLY, ZDE, Zdroje

import ostrovy  # noqa: E402  (tools/gen2, cestu přidal modul zdroje)
import stanice_tvary  # noqa: E402
from dominanty import PRELIV  # noqa: E402
from paluby import DVORY, ZAHRADY  # noqa: E402

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
t0 = time.time()


SCHODY_NEJSOU = ((1044.9, 455.),)                       # technická mapa je má, na snímku tam je chodník a vozovka


def posudky():
    f = os.path.join(ZDE, "posudky.json")
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}


def zprava(*a):
    print("%5.0f s " % (time.time() - t0), *a, flush=True)


# --- záplaty výškového pole ------------------------------------------------------------
def zaplata(g, o, e, body, druh="osa", **k):
    """Rovinný úsek podle osy: výška v bodě = lomená čára y(u), u = (p − o)·e."""
    return dict(g=shapely.set_precision(g, .002), druh=druh, o=np.asarray(o, float), e=np.asarray(e, float), u=np.array([b[0] for b in body], float), y=np.array([b[1] for b in body], float), **k)


def pricka(z, u):
    q = lambda v: z["o"] + z["e"] * u + z["n"] * v
    return shapely.LineString([q(z["v0"]), q(z["v1"])])


def dvory(Z):
    """Dvory na střechách podzemních garáží: obrys z mapy, výška z naměřeného povrchu (je rovný na pár centimetrů)."""
    o = []
    for g, i in [(g, t["id"]) for g, t in zip(Z.osm["plochy"], Z.osm["p_vl"]) if t["id"] in DVORY] + [(shapely.Polygon(c), k) for k, c in ZAHRADY.items()]:
        x0, z0, x1, z1 = g.bounds
        q = np.stack(np.meshgrid(np.arange(x0, x1, 1.), np.arange(z0, z1, 1.)), -1).reshape(-1, 2)
        q = q[shapely.contains_xy(g.buffer(-1.4), q[:, 0], q[:, 1])]
        o.append(dict(id=i, g=g, y=float(np.median(Z.vyska(*q.T, True)))))
    return o


def schody_do_terenu(R, P, dumy, vyska):
    """Ramena a podesty, které stojí samy o sobě (ne předložené schody u vchodů)."""
    t = STRtree(dumy)
    out, pod = [], []
    for r in R:
        dh = abs(r["y1"] - r["y0"])
        s = dh / max(r["L"], .1)
        u_domu = len(t.query(r["obrys"], predicate="dwithin", distance=.5)) > 0
        r["dobre"] = .28 < s < .95 and dh > .28 and not (r["car"] <= 3 and r["teren"] < .3) and not (u_domu and r["L"] < 2.7) and not len(t.query(r["obrys"].buffer(-.15), predicate="intersects"))
        if r["dobre"]:
            if s > .74:                                  # výškopis u krátkých ramen přehání: nejvýš 18 cm na 25 cm
                m, sg = (r["y0"] + r["y1"]) / 2, np.sign(r["y1"] - r["y0"])
                r["y0"], r["y1"] = m - sg * .36 * r["L"], m + sg * .36 * r["L"]
            nej = .192 * schodiste.pocet(r["L"], abs(r["y1"] - r["y0"]))    # výška stupně nejvýš 19 cm
            if abs(r["y1"] - r["y0"]) > nej:
                m, sg = (r["y0"] + r["y1"]) / 2, np.sign(r["y1"] - r["y0"])
                r["y0"], r["y1"] = m - sg * nej / 2, m + sg * nej / 2
            out.append(r)
    A = STRtree([r["obrys"] for r in out]) if out else None
    for g, y in P:
        if A is not None and len(A.query(g, predicate="dwithin", distance=.2)) and not len(t.query(g.buffer(-.15), predicate="intersects")):
            pod.append((g, y))
    return out, pod


def v_urovni(Z, z, C):
    """Chodník, který vede podél zářezu podchodu a u ústí je v jeho úrovni (druhá rampa): tam se výškopis nezaceluje."""
    S, t = Z.plochy
    g, o = podchody.obrys(z, rozsir=3.4), []
    U, Y = [b[0] for b in z["profil"]], [b[1] for b in z["profil"]]
    for j in t.query(g, predicate="intersects"):
        if S[j][0] not in ("chodnik", "zpevnena", "mlat"):
            continue
        for p in shapely.get_parts(shapely.difference(shapely.intersection(S[j][2], g), C.buffer(.05))):
            if p.geom_type != "Polygon" or p.area < 1.5:
                continue
            x0, z0, x1, z1 = p.bounds
            q = np.stack(np.meshgrid(np.arange(x0, x1 + .5, .5), np.arange(z0, z1 + .5, .5)), -1).reshape(-1, 2)
            q = q[shapely.contains_xy(p, *q.T)]
            if len(q) > 3 and np.median(np.abs(Z.vyska(*q.T) - np.interp((q - z["o"]) @ z["e"], U, Y))) < .6:
                o.append(p.buffer(.7))
    return shapely.union_all(o)


def ulomky(N, puvodni):
    """Proužky užší než 12 cm, které zbyly po ořezech, dostanou druh souseda s nejdelší společnou hranicí.

    Jinak z nich síť povrchu udělá obrubník napříč vozovkou (pod mostem přes Štěpařskou)."""
    g = np.array([p for _, _, p in N], object)
    uz = 2 * shapely.area(g) / np.maximum(shapely.length(g), 1e-9) < .12
    P = {p.wkb for _, _, p in puvodni if 2 * p.area / max(p.length, 1e-9) < .12}
    t = STRtree(g)
    n = 0
    for i in np.flatnonzero(uz):
        if N[i][0] == "dum" or g[i].wkb in P:
            continue
        b = g[i].buffer(.04)
        j = np.array([k for k in t.query(b, predicate="intersects") if not uz[k] and N[k][0] not in ("dum", "stavba")], int)
        if not len(j):
            continue
        k = j[np.argmax(shapely.area(shapely.intersection(g[j], b)))]
        N[i] = (N[k][0], N[k][1], g[i])
        n += 1
    return N, n


WEB = "/home/claude/barrandov/web/data/"


def stropy_podle_pater(V):
    """Strop volného přízemí: u vchodu pod stříškou, jinak u podlahy prvního patra nad ním, ne uprostřed oken.

    Bere patra z tabulky fasád a prahy z vchodů předchozího výpočtu domů; sousedící plochy mají strop společný."""
    if not os.path.exists(OUT + "budovy.pkl"):
        return 0
    I = [w for w in vystup("budovy.pkl")["info"] if w["nk"] > 1 and 2.5 < w["P"] < 3.7 and w["sir"] > 2]
    a = np.array([np.array(w["ex"]) * w["u0"] + np.array(w["n"]) * w["d"] for w in I])
    b = a + np.array([w["ex"] for w in I]) * np.array([w["sir"] for w in I])[:, None]
    t = STRtree(shapely.linestrings(np.stack([a, b], 1)))
    with open(WEB + "vchody.json") as f:
        E = [e for e in json.load(f)["v"] if e[4] in (0, 3)]
    te = STRtree(shapely.points([[e[0], e[1]] for e in E]))
    n = 0
    for v in V:
        h = shapely.union_all([shapely.LineString(q) for q in v["hrany"]])
        e = te.query(h, predicate="dwithin", distance=.8)
        if len(e) and v["plocha"].area < 14:             # panelový vchod: výklenek končí pod stříškou
            v["strop"] = max(E[e[0]][2] + 2.57, v["ymax"] + 2.2)
            n += 1
            continue
        C = []
        for j in t.query(h, predicate="dwithin", distance=.6):
            w = I[j]
            fl = w["y1"] - w["yp"] - np.arange(w["nk"]) * w["P"]      # podlahy pater odshora
            fl = fl[fl > v["ymax"] + (3.6 if v["druh"] == "prujezd" else 2.2)]
            if len(fl):
                C += [float(fl.min())] * max(1, int(shapely.intersection(shapely.LineString([a[j], b[j]]).buffer(.6), h).length))
        if C and -1.5 < np.median(C) - .13 - v["strop"] < .6:
            v["strop"] = float(np.median(C)) - .13
            n += 1
    P = np.array([v["plocha"] for v in V], object)
    tp = STRtree(P)
    for i, v in enumerate(V):                            # dvě plochy vedle sebe pod jedním domem: jeden strop
        for j in tp.query(P[i], predicate="dwithin", distance=.35):
            if j != i and abs(V[j]["strop"] - v["strop"]) < 1.2:
                v["strop"] = V[j]["strop"] = max(min(v["strop"], V[j]["strop"]), v["ymax"] + 2.15, V[j]["ymax"] + 2.15)
    return n


def main():
    Z, J = Zdroje(), posudky()
    S, _ = Z.plochy
    U = json.load(open(UZLY + "uzly.json", encoding="utf-8"))
    dumy = np.array([s[2] for s in S if s[0] == "dum"], object)
    dv = dvory(Z)

    def vys(x, z):
        y = np.array(Z.vyska(x, z), float)
        for d in dv:
            y = np.where(shapely.contains_xy(d["g"], x, z), d["y"], y)
        return y
    L = [l for k in schodiste.DRUHY for l in Z.linie[k]]
    R = schodiste.ramena(L)
    P = schodiste.soustavy(R, schodiste.uzavrene(L), vys)
    ramena, podesty = schody_do_terenu(R, P, dumy, vys)
    nejsou = shapely.MultiPoint(SCHODY_NEJSOU).buffer(3.5)
    ramena, podesty = [q for q in ramena if not q["obrys"].intersects(nejsou)], [q for q in podesty if not q[0].intersects(nejsou)]
    zprava("schodiště: ramen", len(R), "samostatných", len(ramena), "podest", len(podesty))
    r, p, st = schody_osm.najdi(Z, S, Z.plochy[1], ramena, dumy, vys, povrch=lambda x, z: Z.vyska(x, z, True))
    ramena, podesty = ramena + r, podesty + p
    zprava("schodiště z OSM, která technická mapa nemá:", st, "ramen", len(r), "podest", len(p))
    from koleje import tvary                             # zastávky tramvaje mají schody, rampu a nástupiště zadané přesně
    TV = tvary()
    import namesti
    obl = shapely.union_all([*(TV.oblast(q) for q in (stanice_tvary.CH, stanice_tvary.KB)), namesti.pudorys()])      # i kruhové stupně Trnkova náměstí
    n0 = len(ramena)
    ramena, podesty = [q for q in ramena if not q["obrys"].centroid.within(obl)], [q for q in podesty if not q[0].centroid.within(obl)]
    zprava("schodů na zastávkách podle technické mapy", len(stanice_tvary.SCHODY), "místo ramen", n0 - len(ramena))
    zap, vypln, bez, cary, prekr, zakaz = [], [], [], [], [], []
    c = shapely.Point(PRELIV[:2])                        # hráz pod šachtovým přelivem u nádrže: výškopis má na jeho místě korunu betonu
    vypln.append((c.buffer(PRELIV[2] + 1.6), c.buffer(.01)))

    # --- mosty ---
    tR = STRtree([r["obrys"] for r in R])
    mosty = []
    for k, m in Z.mosty.items():
        if J.get("most:%d" % k, {}).get("vynechat"):
            continue
        r = mostni.res(Z, m, [R[i] for i in tR.query(m["obrys"].buffer(4), predicate="intersects")])
        r["id"], r["obrys"] = k, m["obrys"]
        mosty.append(r)
    zprava("mosty", len(mosty), "plocha pod nimi %.0f m2" % sum(r["oblast"].area for r in mosty), "pilířů", sum(len(r["pilire"]) for r in mosty))
    volne = shapely.union_all([r["oblast"] for r in mosty])
    nast = shapely.union_all([TV.nastupiste(st, k, .03) for st in stanice_tvary.ROZSAH for k in (1, -1)]).buffer(-.2)
    for r in mosty:
        for z in r.get("prubeh", ()):
            if not z["g"].intersects(nast):              # nástupiště pod lávkou má výšku od kolejí a okolí k němu doběhne (teren.napoj)
                zap.append(zaplata(z["g"], z["o"], z["e"], z["body"], id="pod mostem"))
    zprava("srovnaných cest pod mosty", len(zap))

    # --- průchody v domech ---
    V = pruchody.najdi(Z)
    zprava("průchody a podloubí", len(V))
    for v in V:                                          # strop: spodek prvního patra nad nejvyšším místem otevřené hrany
        c = shapely.get_coordinates(shapely.segmentize(shapely.union_all([shapely.LineString(h) for h in v["hrany"]]), 2.))
        y = vys(*c.T) + .12
        v["pata"] = float(np.median(y))
        v["ymax"] = float(y.max())
        v["strop"] = max(v["pata"] + v["vyska"], v["ymax"] + 2.25)
    zprava("stropů srovnaných podle pater", stropy_podle_pater(V))

    # --- podchody ---
    pod = []
    for u in U:
        if u["druh"] != "podchod":
            continue
        g = shapely.from_wkt(u["obrys"])
        j = J.get(u["id"], {})
        if j.get("vynechat") or g.intersection(volne).area > .5 * g.area or shapely.intersection(g, shapely.union_all(dumy[STRtree(dumy).query(g)])).area > .4 * g.area:
            continue
        r = podchody.res(Z, u, [R[i] for i in tR.query(g.buffer(60), predicate="intersects")])
        r.update({a: b for a, b in j.items() if a in ("w", "h")})
        pod.append(r)
        for k in r["konce"]:
            if k["typ"] == "naspu":
                continue
            for z in k["zarezy"]:
                C = podchody.obrys(z)
                b = []
                for n, (a, y, d) in enumerate(z["profil"]):
                    if d == "schody" or n and z["profil"][n - 1][2] == "schody":
                        dy = -.05
                    else:
                        dy = 0.
                    b.append((a, y + dy))
                    cary.append(pricka(z, a))
                zap.append(zaplata(C, z["o"], z["e"], b, id=u["id"]))
                q = lambda a, v, z=z: z["o"] + z["e"] * a + z["n"] * v
                N = shapely.Polygon([q(z["u1"], z["v0"]), q(z["u1"] + 2.2, z["v0"]), q(z["u1"] + 2.2, z["v1"]), q(z["u1"], z["v1"])])
                zap.append(zaplata(N, z["o"] + z["e"] * z["u1"], z["e"], [(0, z["y1"]), (2.2, z["y1"])], "navaz"))
                vypln.append((shapely.difference(podchody.obrys(z, rozsir=3.4), v_urovni(Z, z, C)), podchody.obrys(z, z["u1"] - .5, z["u1"] + 8, 0.)))
                o = C.exterior
                bez.append(shapely.difference(o.buffer(.12), shapely.LineString([q(z["u1"], z["v0"]), q(z["u1"], z["v1"])]).buffer(.2)))
                prekr.append(("chodnik", C))
                zakaz.append(podchody.obrys(z, rozsir=.5))
    zprava("podchody", len(pod), "zářezů", sum(len(k.get("zarezy", ())) for r in pod for k in r["konce"]))
    zar = shapely.union_all([podchody.obrys(z, rozsir=.3) for r in pod for k in r["konce"] for z in k.get("zarezy", ())])

    # --- schodiště: rovina těsně pod stupni ---
    ramena = [r for r in ramena if not r["obrys"].intersects(zar)]
    podesty = [p for p in podesty if not p[0].intersects(zar)]
    pod_stavbou = schodiste.mezipodesty(ramena, podesty, np.array([s[2] for s in S if s[0] == "stavba"], object), dumy)
    zprava("podest pod střechou nebo pergolou", len(pod_stavbou))
    podesty += [p for p in pod_stavbou if not p[0].centroid.within(obl)]
    for r in ramena:
        g = r["obrys"]
        zap.append(zaplata(g, r["a"], r["d"], [(0, r["y0"] - .05), (r["L"], r["y1"] - .05)], id="schody"))
        prekr.append(("zpevnena", g))
        zakaz.append(g.buffer(.3))
        for p, s, y in ((r["a"], -1, r["y0"]), (r["b"], 1, r["y1"])):    # plynulé napojení na okolí, když za ramenem není podesta
            q = lambda u, v, p=p, s=s: p + r["d"] * s * u + r["e"] * v
            N = shapely.Polygon([q(0, -r["w"] / 2), q(1.6, -r["w"] / 2), q(1.6, r["w"] / 2), q(0, r["w"] / 2)])
            if not any(N.intersection(h).area > .15 * N.area for h, _ in podesty) and not any(N.intersection(x["obrys"]).area > .1 * N.area for x in ramena if x is not r):
                zap.append(zaplata(N, p, r["d"] * s, [(0, y), (1.6, y)], "navaz"))
    for g, y in podesty:
        c = shapely.get_coordinates(g.centroid)[0]
        zap.append(zaplata(g, c, (1, 0), [(-1, y), (1, y)], id="podesta"))
        prekr.append(("zpevnena", g))
        zakaz.append(g.buffer(.2))
    presne = TV.zaplaty() + TV.rampa([p for k, _, p in S if k != "dum"])
    for jm, g, B, y in presne:                           # zastávky a zářezy tramvaje
        zap.append(uzke.zaplata(g, B, y, id=jm))
        if jm in ("schody", "nástupiště"):
            prekr.append(("zpevnena", g))
        if jm == "záhon":
            prekr.append(("trava", g))
        if jm == "schody":
            zakaz.append(g.buffer(.2))
    zprava("přesných ploch zastávek a zářezů", len(presne))
    for d in dv:                                         # dvůr na střeše podzemní garáže: rovina, na kraji opěrná zeď
        zap.append(zaplata(d["g"], shapely.get_coordinates(d["g"].centroid)[0], (1, 0), [(-1, d["y"]), (1, d["y"])], id="dvur"))
    zprava("dvory na garážích:", [(d["id"], round(d["y"], 2)) for d in dv])
    # --- parkoviště na střeše garáže: sjízdná plocha ve výšce střechy ---
    strechy = []
    for i, druh, g in rucni_fasady():
        if druh != "strecha":
            continue
        x0, z0, x1, z1 = g.bounds
        q = np.stack(np.meshgrid(np.arange(x0, x1, 1.), np.arange(z0, z1, 1.)), -1).reshape(-1, 2)
        q = q[shapely.contains_xy(g.buffer(-1.5), q[:, 0], q[:, 1])]
        y = float(np.percentile(Z.vyska(*q.T, True), 25))    # nižší kvartil: na střeše stojí auta
        zap.append(zaplata(g, shapely.get_coordinates(g.centroid)[0], (1, 0), [(-1, y), (1, y)], id=i))
        prekr.append(("parkoviste", g))
        strechy.append(dict(id=i, g=g, y=y))
    zprava("střecha garáže:", [(s["id"], round(s["y"], 2)) for s in strechy])
    zprava("záplat výšek", len(zap))

    # --- povrch na zemi ---
    N = mostni.zasyp(S, mosty)
    prekr += [(v["povrch"], v["plocha"]) for v in V]
    zakaz += [v["plocha"] for v in V if v["druh"] != "prujezd"]
    nove, m = doplnky.najdi(Z, N)
    zprava("nové plochy podle OSM a ortofota", len(nove), m)
    N = preloz(N, nove + prekr)
    N, n = ulomky(N, S)
    zprava("úzkých zbytků po ořezech připojeno k sousedům", n)
    N = jizdni.pridej(ostrovy.prouzky(N))                # kde se jezdí, tam je zpevněný povrch
    zprava(jizdni.pridej.zprava)
    b = shapely.Point(TV.xz([stanice_tvary.RAMPA["bod"]])[0])      # rampa zastávky je pro pěší, technická mapa ji vede jako vozovku
    N = [("chodnik", c, p) if k == "vozovka" and p.contains(b) else (k, c, p) for k, c, p in N]
    uloz("plochy.pkl", N)
    cary += [z["g"].boundary for z in zap]
    pickle.dump(dict(mosty=mosty, podchody=pod, pruchody=V, ramena=ramena, podesty=podesty, vsechna_ramena=R, zaplaty=zap, dvory=dv, vypln=vypln, bez_steny=bez, cary=cary, strechy=strechy), open(UZLY + "reseni.pkl", "wb"))
    json.dump(dict(zakaz=[[round(float(c), 2) for c in shapely.get_coordinates(p.exterior).ravel()] for g in zakaz for p in shapely.get_parts(g) if p.geom_type == "Polygon"],
                   mosty=[[round(float(c), 1) for c in shapely.get_coordinates(p.exterior.simplify(.3)).ravel()] for r in mosty for p in shapely.get_parts(r["mostovka"]) if p.geom_type == "Polygon"]),
              open(W + "uzly.json", "w"), separators=(",", ":"))
    zprava("ploch", len(S), "→", len(N))


def preloz(S, P):
    """Položí plochy P přes mozaiku S (pozdější přes dřívější)."""
    kod = {}
    for k, v in KOD.items():
        kod.setdefault(v, k)
    G = []
    for d, g in P[::-1]:
        if G:
            t = [x for _, x in G if x.intersects(g)]
            g = mostni.jen_plochy(shapely.difference(g, shapely.union_all(t), grid_size=.002)) if t else g
        if not g.is_empty:
            G.append((d, g))
    t = STRtree([g for _, g in G])
    out = []
    for typ, k, p in S:
        j = t.query(p, predicate="intersects")
        if len(j):
            p = mostni.jen_plochy(shapely.difference(p, shapely.union_all([G[q][1] for q in j]), grid_size=.002))
        out += [(typ, k, g) for g in shapely.get_parts(p) if g.geom_type == "Polygon" and g.area > .004]
    return out + [(d, kod.get(d, 0), q) for d, g in G for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > .004]


if __name__ == "__main__":
    sys.exit(main())
