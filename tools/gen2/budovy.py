"""Domy pro aplikaci: čistá geometrie stěn a střech + tabulky fasád (okna, lodžie, barvy).

A = domy sídliště s rozvržením ze snímků (fasady3, barvy), B = ostatní domy z 3D modelu, C = nové domy jen podle půdorysu.
Výstup: web/data/domy.bin, domy.json; budovy.pkl pro další kroky (vchody, balkony, stíny).
"""
import glob
import os
import pickle
import sys
import time
from collections import defaultdict

import cv2
import numpy as np
import shapely
from shapely import STRtree

sys.path.insert(0, "/home/claude/barrandov/gen")
import walls  # noqa: E402

import rady  # noqa: E402
from budovy_data import Sit, Tab, vyvoz  # noqa: E402
from budovy0 import dle_pudorysu, nacti_vse, orientuj, pudorys  # noqa: E402
import devonska  # noqa: E402
import domy_fotky  # noqa: E402
import hmoty  # noqa: E402
import klin  # noqa: E402
import strechy_barvy  # noqa: E402
import fasady_rucne
import natery
from barvy import MOZAIKA, omitka  # noqa: E402
import vlny  # noqa: E402
import vlozky  # noqa: E402
import zastavba  # noqa: E402
import strisky
from dominanty import bez_komina  # noqa: E402
from druh_stavby import Druhy  # noqa: E402
from opora import chybejici, na_zdi, odlehle, ustupy  # noqa: E402
from pasy import je_pas  # noqa: E402
from slouceni import slouc  # noqa: E402
from sousede import Sousede  # noqa: E402
from strechy import barva_strechy, kresli, kusy_strech  # noqa: E402
from rozvrh import Otvory, bez_oken, nad_zemi, novy, obecny, posun_masky, pricky, raz_noveho, zem  # noqa: E402
from volne_prizemi import steny_uzlu  # noqa: E402
from spolecne import BUNKA, DATA, O, OUT, X0, X1, Z0, Z1, rucni_fasady, uloz, vystup  # noqa: E402

W_ = "/home/claude/barrandov/web/data/"
STARA = 9                                                    # vápenná omítka domu z doby před rokem 1950: opadaná místa, vzlínající vlhkost, šambrány, kamenný sokl
NOVY = .3                                                    # omítka novostavby: bez větracích otvorů pod atikou
STYL = {"omitka": 0, "panel": 1, "cihla": 2, "plech": 3, "drevo": 4, "dvere": 5, "vrata": 6, "vyloha": 7}
DRUH = {"stena": 0, "plocha": 1, "taska": 2, "plech": 3, "atika": 4, "hladka": 5, "zelen": 6}


RUCNI = dict(pasy=(.30, .30, .285), zebra=(.20, .13, .10), ramy=(.58, .575, .55))   # základní barva (lineární) staveb s ruční fasádou
NASTAVBY = dict(technika=(.40, .42, .43), sklo=(.15, .20, .22), solar=(.030, .036, .060))      # barvy stěn na střeše (nastavby.py)
KOTELNY = {**dict.fromkeys((171393, 172524, 172534, 165945, 160332, 164114, 162661), (.17, .045, .040)), 170635: (.30, .42, .36)}      # plechový plášť podle uliční fotky a lemů střech
TMAVE = {332675}                                         # novostavby, které jsou tmavé doopravdy (ověřeno na uličních snímcích)


OMITKY = np.array([[.74, .72, .66], [.70, .62, .46], [.62, .60, .55], [.66, .52, .38], [.58, .62, .50], [.70, .55, .46], [.78, .76, .72], [.72, .68, .52], [.50, .47, .43], [.55, .60, .62], [.74, .70, .60], [.66, .64, .60]])


DIL = 10000                                              # číslo stěny + DIL · m = m-tý vodorovný díl téže stěny odshora (fasady5.py)


def rez_vodorovne(t, y):
    """Trojúhelníky svislé stěny rozdělené ve výšce y: (nad řezem, pod řezem)."""
    out = ([], [])
    for q in t:
        for strana, zn in ((0, 1.), (1, -1.)):
            d, p = (q[:, 1] - y) * zn, []
            for i in range(3):
                a, b = i, (i + 1) % 3
                if d[a] >= 0:
                    p.append(q[a])
                if d[a] * d[b] < 0:
                    p.append(q[a] + (q[b] - q[a]) * d[a] / (d[a] - d[b]))
            out[strana].extend([p[0], p[i], p[i + 1]] for i in range(1, len(p) - 1))
    return tuple(np.array(o, float).reshape(-1, 3, 3) for o in out)


STENY = []                                               # stěny v souřadnicích fasády pro vývoz do Unrealu (tools/unreal/export_svet2.py)


def main():
    t0 = time.time()
    OT = Otvory()
    T = Tab()
    for c in ([.62, .62, .60], [.20, .12, .07], [.10, .10, .105], [.42, .42, .42], [.30, .30, .29], [.55, .56, .57], [.24, .10, .06], [.72, .72, .70]):
        T.barva(c)                                      # 0 bílý rám, 1 hnědé dřevo, 2 antracit, 3 pozink, 4 betonový sokl, 5 hliník, 6 kabřinec, 7 bílý plech
    S = vystup("plochy0.pkl")
    dumy = np.array([s[2] for s in S if s[0] == "dum"], object)
    td = STRtree(dumy)
    B, A = nacti_vse()
    for k in KOTELNY:                                    # hranatou krabici komína nahradí čtveřice rour (dominanty.py)
        if k in B:
            B[k] = bez_komina(B[k])
            if not len(B[k]):
                del B[k]
    fas, bar = vystup("fasady3.pkl"), vystup("barvy.pkl")
    barvy_s, omitky = {**vystup("strechy_barvy.pkl"), **domy_fotky.STRECHY}, vystup("omitky.pkl")      # omítky malých domů ze snímků stěn (fasady_novostavby.py)
    dvere = {}
    for jm in ("dvere.pkl", "vrata.pkl"):                # z předchozího běhu (vchody2.py, drobne.py): kde jsou dveře a vrata, není okno
        if os.path.exists(OUT + jm):
            for kl, v in vystup(jm).items():
                dvere[kl] = dvere.get(kl, []) + v
    typ_b, vl_ = defaultdict(dict), vystup("vlozky.pkl")
    for (b, i), r in fas.items():
        typ_b[b][i] = vlozky.uprav(r, vl_.get((b, i)), b in MOZAIKA)
    # domy, jejichž stěny určují snímky; malý dům, ze kterého se čte jen barva omítky, má čistší stěny z půdorysu
    ids_a = {int(f.split("/")[-1][:-4]) for f in glob.glob(DATA + "fas/*.pkl")} - {k for k in omitky if k not in typ_b} - set(KOTELNY)
    # půdorysy všech 3D domů
    D = {}
    for k, q in B.items():
        t = klin.uprav(k, np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1))
        p = pudorys(t)
        c = t.reshape(-1, 3)
        if p.is_empty or p.area < 3 or c[:, 0].min() < X0 + 2 or c[:, 0].max() > X1 - 2 or c[:, 2].min() < Z0 + 2 or c[:, 2].max() > Z1 - 2:
            continue
        a = A.get(k)
        D[k] = dict(p=p, ymax=float(c[:, 1].max()), ymin=float(c[:, 1].min()), at=(a[0][0] if a else {}), t=t)
    print("3D domů", len(D), "%.0f s" % (time.time() - t0), flush=True)
    ids = list(D)
    P3 = np.array([D[k]["p"] for k in ids], object)
    t3 = STRtree(P3)
    # zbourané: na půdorysu, který technická mapa nezná, dnes nic nestojí (sama mapa nestačí: chybí v ní 180 stojících hal, kůlen a novostaveb)
    pryc, mimo = set(), 0
    Hp, Tp = hmoty.povrch()
    for n, k in enumerate(ids):
        j = td.query(P3[n], predicate="intersects")
        s = shapely.area(shapely.intersection(dumy[j], P3[n])).sum() if len(j) else 0
        if s < .35 * P3[n].area and k not in typ_b and not 800000 <= k < 900000:   # díly z měření už ověřené jsou
            if hmoty.vyska_nad_zemi(P3[n], Hp, Tp) < 1.8:
                pryc.add(k)
            else:
                mimo += 1
    del Hp, Tp
    print("zbourané", len(pryc), "stojí, i když je mapa nezná", mimo)
    # velké stavby podle uličních snímků: barva bez oken, zbytek dodá velke.py; garáže s parkovištěm na střeše jsou součást terénu
    rucni, strecha_g = {}, []
    for _, druh_f, g in rucni_fasady():
        for n in t3.query(g, predicate="intersects"):
            if shapely.intersection(g, P3[n]).area > .5 * P3[n].area:
                if druh_f == "strecha":
                    pryc.add(ids[n])
                else:
                    rucni[ids[n]] = RUCNI[druh_f]
        if druh_f == "strecha":
            strecha_g.append(g)
    strecha_g = shapely.union_all(strecha_g).buffer(.5)
    print("zbourané nebo změněné", len(pryc), "ruční fasády", len(rucni), flush=True)
    Y, Yd = np.array([D[k]["ymax"] for k in ids]), np.array([D[k]["ymin"] for k in ids])

    SO = Sousede(ids, P3, [D[k].pop("t") for k in ids], Y)
    SO.pryc = pryc
    soused = SO.soused

    def do_souseda(O_, yp, P, y1, m, ex, n3, sir, k0):
        """Vyřadí po patrech okna a lodžie, před kterými stojí nižší sousední hmota (podnož u věže)."""
        for o in O_:
            c = m + ex * ((o[0] + o[1] - sir) / 2) + np.array([n3[0], n3[2]]) * .7
            v = [h for _, h in SO.vysky(c[0], c[1], k0)]
            for kk in range(31) if v else ():
                if o[8] >> kk & 1 and y1 - (yp + o[7] + kk * P - o[2]) < max(v) + (.1 if o[4] != 1 else -.3):
                    o[8] &= ~(1 << kk)
    cell = defaultdict(Sit)
    info, info_n, lodz = [], [], []                     # info_n: stěny nástaveb, ve kterých se nehledají vchody
    strechy = []                                        # ploché střechy ke spojení mezi sekcemi


    def stena(si, b, w, n3, ex, u0, sv, pid, styl_druh=0):
        t = w                                           # (n,3,3) scéna
        q = t.reshape(-1, 3)
        x = q[:, 0] * ex[0] + q[:, 2] * ex[1] - u0
        uv = np.c_[x, sv - q[:, 1]]
        # sjednotit vrcholy a orientaci
        a = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ np.array(n3)
        I = np.arange(len(q)).reshape(-1, 3)
        I[a < 0] = I[a < 0][:, ::-1]
        kl = np.round(np.c_[q, uv], 3)
        u, inv = np.unique(kl, axis=0, return_inverse=True)
        si.pridej(u[:, :3], u[:, 3:5], n3, DRUH["stena"], pid, inv.reshape(-1)[I])
        STENY.append((pid, int(b), np.float32(ex), np.float32([n3[0], n3[2]]), float(u0), float(sv), float(np.mean(q[:, 0] * n3[0] + q[:, 2] * n3[2])), np.float32(uv).reshape(-1, 3, 2)))

    # stěny, které v předchozím běhu ležely v téže rovině s větší stěnou jiného domu: po 4 cm zpátky, jinak spolu problikávají
    zpet = ustupy(vystup("budovy.pkl")["info"]) if os.path.exists(OUT + "budovy.pkl") else {}
    celky = {}                                           # barva domu složeného z hmot podle jeho největší přečtené části: {dům: (plocha, barva)}
    for k in ids:
        h_, b_ = D[k]["at"].get("DUM"), omitka(*bar[k]) if k in typ_b and k in bar else omitky.get(k)
        if h_ is not None and b_ is not None and D[k]["p"].area > celky.get(h_, (0,))[0]:
            celky[h_] = D[k]["p"].area, b_
    ruc = fasady_rucne.rucni_barvy()
    cteni = {k: pal for k, (_, pal) in bar.items()}
    bar = {k: (J, natery.syte(pal, ruc.get(k, ()))) for k, (J, pal) in bar.items()}
    omitky = {k: natery.syte(np.array(v)[None])[0] for k, v in omitky.items() if v is not None}
    celky = {k: (a_, natery.syte(np.array(v)[None])[0]) for k, (a_, v) in celky.items()}
    trnu, slito, obraceno = 0, 0, []
    ndum, vzhled, druhy_fasad = 0, {}, {}                                 # vzhled domu pro stěny volného přízemí (volne_prizemi.py)
    DR = Druhy()
    roky = {**vystup("ruian_rok.pkl"), **zastavba.domy()[2]}                       # {dům: (rok dokončení, podlaží, bytů)} z RÚIAN
    holy = natery.holy_panel({k: (D[k]["p"], D[k]["ymax"] - D[k]["ymin"], *bar[k]) for k in ids if k in typ_b and k in bar and k not in pryc
                              and k < 700000 and ((roky.get(k) or (None,))[0] or 1980) < 1994})
    if os.path.exists(OUT + "spary.pkl"):                    # štíty, na kterých snímek ukázal přetmelené spáry (spary.py)
        nove = {k for k in vystup("spary.pkl") if k in bar and k in typ_b} - holy - fasady_rucne.ZATEPLENE
        holy = (holy | nove | fasady_rucne.SYROVE) - fasady_rucne.ZATEPLENE
        print("nezateplené podle spár na štítu navíc:", sorted(nove))
    bar.update({k: (bar[k][0], natery.syrovy(cteni[k], ruc.get(k, ()), bar[k][0])) for k in holy})
    novych = 0
    for n, k in enumerate(ids):
        if k in pryc:
            continue
        d = D[k]
        p = d["p"]
        c = p.centroid
        ci = (int(c.x // BUNKA), int(c.y // BUNKA))
        si = cell[ci]
        # část domu složeného z hmot (domy_dnes.py) má vzhled a druh podle celého domu, nástavba (nastavby.py) podle domu pod ní
        dum_, nas = d["at"].get("DUM"), d["at"].get("NASTAVBA")
        if nas == "pas":                                 # předsazené průčelí (pasy.py) má vlastní snímky a stojí na zemi: kreslí se jako dům
            dum_, nas = d["at"]["NAD"], None
        dz_ = d["at"].get("NAD", k) if dum_ is None else dum_      # dům, ke kterému díl patří
        r = np.random.RandomState((k if dum_ is None else 7000 + abs(dum_)) % 2**31)
        kod = d["at"].get("KOD_label") or ""
        q = B[k] if k in ids_a else dle_pudorysu(orientuj(B[k])[0], p)    # stěny modelu mimo sídliště míří většinou dovnitř
        # roviny skládat blízko počátku: v souřadnicích UTM (5,5 milionu m) dá odchylka normály 0,0001 rozdíl vzdálenosti půl kilometru
        # a jedna stěna se rozpadne na trojúhelníky (vlastní okna, trhlina u země)
        po = np.array([*q.reshape(-1, 3)[:, :2].mean(0), 0.])
        zd, stT, stN = walls.planes(q - po)
        zd = [z for w in zd for z in walls.split_runs(w)]
        for z in zd:
            z["tri"] = z["tri"] + po
        stT = stT + po
        T3 = lambda t: np.stack([t[..., 0] - O[0], t[..., 2] - 300, O[1] - t[..., 1]], -1)
        vyska_d = d["at"].get("VYSKA_DOMU") or float(q[..., 2].max() - q[..., 2].min())
        je_a = k in typ_b and k in bar
        if k in ids_a:
            zs = pickle.load(open(DATA + "fas/%d.pkl" % k, "rb"))["walls"]
            c_ = np.concatenate([w["tri"].reshape(-1, 3) for w in zs] or [q.reshape(-1, 3)])
            if (c_.min(0) < q.reshape(-1, 3).min(0) - 1.5).any() or (c_.max(0) > q.reshape(-1, 3).max(0) + 1.5).any():
                print("snímky stěn patří jinému tvaru, nepoužity:", k)
            else:
                zd = zs + chybejici(q, zs, po, p) + odlehle(zs, po)
        slito += slouc(zd, typ_b[k] if je_a else None)
        if je_a:
            J, pal = bar[k]
            if k in domy_fotky.DOMY:
                pal = np.tile(domy_fotky.DOMY[k], (len(pal), 1))
            hlavni = omitka(J, pal)
            if dum_ in bar and hlavni.max() < .15 and omitka(*bar[dum_]).min() > .3:      # předsazená část přečtená jen v hlubokém stínu dvora: omítka celého domu
                h_ = omitka(*bar[dum_])
                pal = np.where((np.abs(pal - hlavni).max(1) < 1e-6)[:, None], h_, pal)
                hlavni = h_
            pi = np.array([T.barva(x_) for x_ in pal])
            styl = STYL["panel"] if k in holy and vyska_d > 13 else NOVY if natery.mladsi(typ_b[k], (roky.get(dz_) or (None,))[0]) else natery.zatepleny(dz_)
        else:
            hlavni = OMITKY[r.randint(len(OMITKY))] * r.uniform(.9, 1.05)
            styl = STYL["omitka"]
        druh = DR(kod, d["at"].get("OBRYS", p), vyska_d, None if 800000 <= k < 900000 else d["at"].get("POCET_PODLAZI"))[0]        # u domů z měření je počet podlaží jen odhad z výšky
        rk = roky.get(dz_) or (None, None, None)
        if druh in ("hala", "bouda") and 0 < (rk[0] or 0) < 1950 and (rk[2] or 0) > 0 and p.area > 60 and dum_ is None and not nas:      # starý statek s byty není průmyslová hala bez oken
            druh = "rd" if p.area < 220 else "bytovy"
        if druh == "bouda" and je_a and any(f_["okna"] for f_ in typ_b[k].values()):       # domek s okny přečtenými ze snímku (u trati pod Prokopským údolím) není bouda bez oken
            druh = "rd"
        if druh == "market":
            hlavni, styl = np.array([[.68, .69, .70], [.60, .60, .58], [.52, .54, .56]][r.randint(3)]) * r.uniform(.95, 1.05), STYL["plech"]
        elif druh in ("hala", "bouda"):
            hlavni = np.array([[.55, .56, .57], [.42, .45, .47], [.60, .58, .52], [.35, .30, .24]][r.randint(4)]) * r.uniform(.85, 1.1)
            styl = STYL["plech"] if druh == "hala" and p.area > 200 else STYL["omitka"]
        patra = d["at"].get("POCET_PODLAZI")
        rok = (roky.get(k) or (None,))[0]
        je_novy = druh in ("bytovy", "cinzovni") and vyska_d > 9 and (rok is not None and (rok >= 2012 or rok >= 1998 and not je_a) or rok is None and not je_a and vyska_d > 14)
        if je_novy and je_a:                             # nový dům, jehož průčelí snímek z větší části přečetl, se nevymýšlí
            pl_ = np.array([w["area"] for w in zd])
            ct = np.array([bool((f_ := typ_b[k].get(i)) and (f_["okna"] or f_["lod"] or f_.get("rucni"))) for i in range(len(zd))])
            je_novy = pl_[ct].sum() < .35 * pl_.sum()
        mer = omitky.get(k)
        mer = celky.get(dum_, (0, None))[1] if mer is None else mer
        if mer is not None and not je_a:                 # skutečná barva má přednost před odhadem podle typu
            hlavni = np.clip(mer, .03, .76)
        if je_novy:
            novych += 1
            if mer is not None and not je_a:
                pass
            elif not je_a:
                hlavni = np.array([[.70, .68, .63], [.62, .56, .46], [.72, .71, .69], [.66, .62, .48], [.58, .57, .55]][r.randint(5)]) * r.uniform(.94, 1.04)
            else:
                # tmavý odečet zesvětlit jen tehdy, když je tmavá celá paleta (podexponovaný snímek), ne skutečně tmavý dům
                dole = .05 if k in TMAVE or (pal @ [.2126, .7152, .0722]).max() > .4 else .46
                hlavni = np.clip(hlavni / max(hlavni.max(), 1e-3) * np.clip(hlavni.max(), dole, .72), .05, .74)
            STD = raz_noveho(r, T, hlavni, np.hypot(c.x + 1100, c.y - 330) < 95)
            styl = NOVY
        if k in domy_fotky.KANCELARE:
            druh, je_novy = "kancelar", False
        if k in KOTELNY:
            hlavni, styl = np.array(KOTELNY[k]), STYL["plech"]
        if k in rucni:
            druh, hlavni, styl, je_a, je_novy = "rucni", np.array(rucni[k]), STYL["omitka"], False, False
        if nas:
            je_a = False
            hlavni, styl, STD = vzhled.get(d["at"]["NAD"], (hlavni, STYL["omitka"], None))
            je_novy = nas == "patro" and STD is not None
            druh = "bytovy" if nas == "patro" else "nastavba"
            if nas in NASTAVBY:
                hlavni, styl = np.array(NASTAVBY[nas]), STYL["plech"]
            elif not je_novy:
                hlavni, styl = np.clip(np.array(hlavni) * .5 + .24, .1, .7), STYL["omitka"]
        if styl < .2 and not je_novy and druh in ("rd", "bytovy", "kancelar", "cinzovni", "skola", "bouda") and 0 < ((roky.get(dz_) or (0,))[0] or 0) < 1950 and abs(dz_) * 7919 % 100 < 62:
            styl = STARA
        ndum += 1
        druhy_fasad[k] = (druh, bool(je_a or druh == "rucni"), p)
        mx = T.barva(hlavni)
        vzhled[k] = (hlavni, styl, STD if je_novy else None)
        # stropy v jedné rovině kolem celého domu: řadu udává největší stěna, u domu složeného z hmot společná podlaha přízemí
        rada = (d["at"]["VYSKA_PATRA"], d["at"]["PODLAHA"]) if "VYSKA_PATRA" in d["at"] else None
        if rada is None and not nas and (je_novy or druh in ("rd", "chata", "cinzovni", "bytovy", "skola", "kancelar")):
            H_ = [(np.ptp(q_[..., 0] * w["ex"][0] - q_[..., 2] * w["ex"][1]) * np.ptp(q_[..., 1]), float(q_[..., 1].max()), q_) for w in zd for q_ in (T3(w["tri"]),)]
            if H_:
                _, y1, q_ = max(H_, key=lambda a: a[0])
                V_ = y1 - float(np.min(zem(q_[..., 0].ravel(), q_[..., 2].ravel())))
                P, yp = (novy(9., V_, np.random.RandomState(k % 2**31), None, STD) if je_novy else obecny(9., V_, druh, np.random.RandomState(k % 2**31), patra))[:2]
                rada = (P, y1 - yp) if P > 2.2 else None      # stěna pod dnešním terénem patra neurčuje
        OD_ = {i: typ_b[k][i] for i in range(len(zd)) if i in typ_b[k]} if je_a else {}
        spol = rady.podlaha(OD_, {i: float(T3(zd[i]["tri"])[..., 1].max()) for i in OD_}) if OD_ else None
        for iw, w in enumerate(zd):
            if w.get("slita"):
                continue
            n3 = np.array([w["n"][0], 0., -w["n"][1]])
            ex = np.array([w["ex"][0], -w["ex"][1]])
            t = klin.uprav(k, T3(w["tri"]))
            f = typ_b[k].get(iw) if je_a else None
            if f is None and 800000 <= k < 880000 and SO.trn(n, t, n3, ex, p):
                trnu += 1
                continue
            if not (f and f.get("rucni")) and SO.natoceni(n, t, n3, ex) < 0:
                n3, ex, f = -n3, -ex, None               # snímek obrácené stěny je pořízený zevnitř domu, čtení neplatí
                obraceno.append((k, iw, float(w["area"])))
            elif w.get("odlehla"):
                continue
            t = t - n3 * zpet.get((k, iw), 0)
            u = t[..., 0] * ex[0] + t[..., 2] * ex[1]
            u0, u1 = float(u.min()), float(u.max())
            y0, y1 = float(t[..., 1].min()), float(t[..., 1].max())
            sir, vys = u1 - u0, y1 - y0
            if sir < .05 or vys < .05:
                continue
            m = ex * (u0 + u1) / 2 + np.array([n3[0], n3[2]]) * float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
            if k == vlny.DUM and vlny.na_vlne(m, ex, sir):
                continue                                # kraj vlnitých balkonů: desky a zábradlí kreslí stavby.py, stěnu za nimi pásy
            if f is not None and spol and not f.get("rucni"):
                f = rady.srovnej(f, y1, spol)           # řady oken a stropy sousedních stěn v jedné rovině
            if f is None and not nas and (SO.spolecna(m, n3, ex, sir, y1, k) or SO.dvojita(m, n3, ex, sir, y0, y1, k, Yd)):
                continue                                # společná zeď se sousedem
            # spodek protáhnout pod terén
            g = y0 if nas else float(np.min(zem(m[0] + ex[0] * np.linspace(-.5, .5, 5) * sir, m[1] + ex[1] * np.linspace(-.5, .5, 5) * sir)))
            if not nas and y0 > g - .6 and y0 < g + 3 and sir > .4:
                t = t.copy()
                t[..., 1] = np.where(t[..., 1] < y0 + .05, g - .8, t[..., 1])
                y0 = g - .8
            elif sir > .4 and (nas or y0 > g + .6):
                dolu = SO.pata(n, t, n3, ex, y0, k)
                t = t.copy()
                t[..., 1] = np.where(t[..., 1] < y0 + .05, y0 - dolu, t[..., 1])
                y0 -= dolu
            dd = float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
            dvr = dvere.get((k, round(u0, 1), round(dd, 1)), ())
            if je_novy and not (f is not None and f.get("rucni")):      # průčelí odečtené okem má přednost před rázem nových domů
                balk = {}
                if k in devonska.DOMY and sir > 12:
                    P, yp, nk, O_, pole, balk = devonska.fasada(sir, y1 - g, ex, T)
                    balk = {id(O_[q_]): v_ for q_, v_ in balk.items()}
                else:
                    P, yp, nk, O_, pole = novy(sir, y1 - g, np.random.RandomState((k * 31 + iw) % 2**31), None, STD, rada and (rada[0], y1 - rada[1]))
                ds = float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
                O_ = [o for o in O_ if not soused(*(ex * (u0 + (o[0] + o[1]) / 2) + np.array([n3[0], n3[2]]) * (ds + .9)), y1 - 1.5, k)]
                if not nas:
                    do_souseda(O_, yp, P, y1, m, ex, n3, sir, k)
                drzi = na_zdi(t, ex, u0, y1)
                for o in [o for o in O_ if o[4] == 1]:
                    for kk in range(nk):
                        fl = yp + kk * P
                        if fl > y1 - g - 1.6 or fl < 2.3 or not drzi(o[0], o[1], fl):
                            o[8] &= ~(1 << kk)
                        if o[8] >> kk & 1:
                            b2 = ex * (u0 + (o[0] + o[1]) / 2) + np.array([n3[0], n3[2]]) * ds
                            pr_, br_, zd_ = balk.get(id(o)) or (.75 if (iw + int(o[0])) % 3 == 0 else 0., None, 0)
                            lodz.append([b2[0], y1 - fl, b2[1], float(np.arctan2(n3[0], n3[2])), o[1] - o[0], pr_, br_[kk] if br_ else o[10], zd_ or (k * 7 + iw) % 97])
                nad_zemi(O_, yp, P, y1, m, ex, sir)
                O_ = [o for o in O_ if o[8]]
                bez_oken(O_, dvr, yp, P)
                O_.sort(key=lambda o: o[0])
                pid = T.panel(sir, y1 - y0, P, yp, nk, styl, O_, pole)
                (info_n if nas else info).append(dict(b=k, w=iw, pid=pid, u0=u0, ex=ex.tolist(), n=[n3[0], n3[2]], d=ds, y1=y1, y0=y0, g=g, sir=sir, P=P, yp=yp, nk=nk, A=int(je_a), okna=[o[:9] for o in O_]))
            elif f is not None and iw in J and (f["okna"] or f["lod"] or sir > 3):
                dily = [(f, iw, t)]
                while DIL * len(dily) + iw in typ_b[k]:     # díl s jinými okny (výkladce v přízemí, ustoupené patro) je samostatný panel pod vodorovným řezem
                    q_, j_, t_ = dily[-1]
                    fp = typ_b[k][DIL * len(dily) + iw]
                    nad_, pod_ = rez_vodorovne(t_, y1 - fp["od"])
                    dily[-1:] = [(q_, j_, nad_), (fp, DIL * len(dily) + iw, pod_)]
                dily = [q_ for q_ in dily if len(q_[2])]
                for f, ij, t in dily:
                    P, yp, nk, par = f["P"], f["yp"], f["nk"], f["par"]
                    pole = pi[J[ij]]
                    O_ = []
                    zeme = y1 - g                           # hloubka terénu pod horní hranou
                    # patra, kde okna většinou chybějí, jsou opravdu bez oken; jinak doplnit
                    for o in f["okna"]:
                        mk = 0
                        vid = [q_ for q_, v_ in zip(o["m"], o["vid"]) if v_ > .55 and q_ >= 0]
                        vet = np.mean([q_ > 1.5 for q_ in vid]) if vid else 1.
                        for kk in range(nk):
                            s = yp + kk * P - par + o["r"]
                            if s - o["h"] < .05 or s > zeme - .35:
                                continue
                            jist = o["vid"][kk] > .7 and o["m"][kk] < 1.12 and o["m"][kk] >= 0
                            if jist and vet < .45 and f["sila"] < 12 or not o.get("patra", -1) >> kk & 1:
                                continue
                            mk |= 1 << kk
                        if mk:
                            O_.append([max(.05, o["x0"]), min(sir - .05, o["x1"]), par - o["r"], o["h"], 3 if abs(o["r"]) > .5 and not f.get("rucni") else 0, .16, pricky(o["x1"] - o["x0"], o["h"]), 0., mk, f.get("ram", 0), 0])
                            if "vlozka" in o:            # barevná výplň mezi okny
                                O_[-1][4:7], O_[-1][10] = (6, .04, 0), T.barva(o["vlozka"])
                            if O_[-1][2] < 0 or O_[-1][2] + o["h"] > P:     # okno přes hranici patra: posunout počítání pater
                                s = O_[-1][2]
                                O_[-1][7] = -s + .9 if s < 0 else -(s - .9)
                                O_[-1][2] = .9
                                O_[-1][8] = posun_masky(O_[-1], yp, P, nk, par, o, zeme)
                    drzi = na_zdi(t, ex, u0, y1)
                    for l in f["lod"]:
                        mk = 0
                        for kk in range(nk):
                            fl = yp + kk * P
                            if fl < 2.2 or fl > zeme + .3 or not l.get("patra", -1) >> kk & 1 or not drzi(max(0, l["x0"]), min(sir, l["x1"]), fl):
                                continue
                            mk |= 1 << kk
                        if mk:
                            zb = l.get("zab")
                            zed_ = l.get("zed") or dz_ in fasady_rucne.ZDENE      # plné zděné zábradlí v barvě domu
                            if zed_ and dz_ in fasady_rucne.ZDENE:
                                zb = fasady_rucne.ZDENE[dz_]
                            vic = np.ndim(zb) == 2       # každé patro má jinou barvu zábradlí (Kaskády)
                            zi = T.barva(np.clip(np.mean(zb, 0) if vic else zb, .05, .8)) if zb is not None else 5
                            pr = float(np.clip(l["hi"], 0, .9)) if l["hi"] > .2 else 0.
                            O_.append([max(.02, l["x0"]), min(sir - .02, l["x1"]), 0., 2.52, 1, 1.25, 0, 0., mk, f.get("ram", 0), zi])
                            for kk in range(nk):
                                if mk >> kk & 1:
                                    xl = (l["x0"] + l["x1"]) / 2
                                    b2 = ex * (u0 + xl) + np.array([n3[0], n3[2]]) * float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
                                    lodz.append([b2[0], y1 - yp - kk * P, b2[1], float(np.arctan2(n3[0], n3[2])), min(sir, l["x1"]) - max(0, l["x0"]), pr,
                                                 T.barva(np.clip(zb[min(max(kk - l["prvni"], 0), len(zb) - 1)], .05, .8)) if vic else zi, 200 if zed_ else (k * 7 + iw) % 97])
                    nad_zemi(O_, yp, P, y1, m, ex, sir)
                    bez_oken(O_, dvr, yp, P)
                    O_.sort(key=lambda o: o[0])
                    sp = [(a_[1] + b_[0]) / 2 for a_, b_ in zip(O_[:-1], O_[1:]) if b_[0] - a_[1] > .5] if styl == 1 else []
                    if styl == 1 and not O_:
                        sp = list(np.arange(3.6, sir - 1, 3.6))
                    st_ = styl
                    if k in MOZAIKA and np.divide(*T.stred(pole)[[0, 2]]) > 1.45:      # skvrnitý plášť, i na stěně čtené ve stínu
                        st_, pole = (8, np.full_like(pole, T.barva(vlozky.PLAST))) if sir > 13.5 else (STYL["plech"], np.full_like(pole, T.barva(vlozky.RAMPA)))
                    pid = T.panel(sir, y1 - y0, P, yp, nk, st_, O_, pole, spary=sp)
                    if ij == iw:
                        info.append(dict(b=k, w=iw, pid=pid, u0=u0, ex=ex.tolist(), n=[n3[0], n3[2]], d=float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2])), y1=y1, y0=y0, g=g, sir=sir, P=P, yp=yp, nk=nk, A=1, okna=[o[:9] for o in O_]))
                    if ij != dily[-1][1]:                # spodní díl nakreslí společný konec smyčky i s průchody
                        stena(si, k, t, n3, ex, u0, y1, pid)
            else:
                dr = druh if not je_a else "slepa"
                P, yp, nk, O_ = obecny(sir, y1 - g, dr, r, patra, rada and (rada[0], y1 - rada[1]))
                hl = [o for o in O_ if not soused(*(ex * (u0 + (o[0] + o[1]) / 2) + np.array([n3[0], n3[2]]) * (float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2])) + .9)), y1 - 1.5, k)]
                if not nas:
                    do_souseda(hl, yp, P, y1, m, ex, n3, sir, k)
                hl = [o for o in hl if o[8]]
                nad_zemi(hl, yp, P, y1, m, ex, sir)
                bez_oken(hl, dvr, yp, P)
                fo = domy_fotky.STENY.get((k, iw))
                fo = fo and fo(sir)
                if fo and fo["okna"] is not None:
                    hl = fo["okna"]
                pid = T.panel(sir, y1 - y0, P, yp, nk, styl, hl, domy_fotky.pole(fo["barvy"], sir, P, yp, nk, T.barva) if fo else None, zakl=hlavni)
                (info_n if nas else info).append(dict(b=k, w=iw, pid=pid, u0=u0, ex=ex.tolist(), n=[n3[0], n3[2]], d=float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2])), y1=y1, y0=y0, g=g, sir=sir, P=P, yp=yp, nk=nk, A=int(je_a), okna=[o[:9] for o in hl]))
            U = OT.useky(ex, np.array([n3[0], n3[2]]), u0, u1, float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2])), True) if sir > .6 and y0 < g + 2 and not nas else ()
            if U:
                t = OT.vyrizni(t, ex, np.array([n3[0], n3[2]]), U)
                if not len(t):
                    continue
            stena(si, k, t, n3, ex, u0, y1, pid)
        # střechy
        if len(stT):
            t = klin.uprav(k, T3(stT))
            nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            l = np.linalg.norm(nn, axis=1)
            t, nn = t[l > 1e-6], (nn / np.maximum(l, 1e-9)[:, None])[l > 1e-6]
            nn[nn[:, 1] < 0] *= -1
            rov = nn[:, 1] > .985
            if rov.any():
                yy = np.full(len(t), -1)
                yy[rov] = kusy_strech(t[rov])
                atika = not je_pas(k) and (je_a or druh != "nastavba" and p.area > 220 or druh in ("bytovy", "hala", "market", "skola", "kancelar"))
                for h in np.unique(yy[rov]):
                    q_ = t[yy == h]
                    pl_ = np.linalg.norm(np.cross(q_[:, 1] - q_[:, 0], q_[:, 2] - q_[:, 0]), axis=1)
                    tr = np.array([shapely.Polygon(x_[:, [0, 2]]).buffer(0) for x_ in q_], object)
                    pp = [g_ for g_ in shapely.get_parts(shapely.union_all(tr, grid_size=.005)) if g_.geom_type == "Polygon" and g_.area > .05]
                    ym = float((q_[..., 1].mean(1) * pl_).sum() / pl_.sum())
                    if np.ptp(q_[..., 1]) > .8 and pp:   # skutečně šikmá plocha: každý trojúhelník má svou rovinu, atika, barva a obrys jsou společné
                        U_ = max(pp, key=lambda g_: g_.area)
                        for g_, x_, nv in zip(tr, q_, nn[yy == h]):
                            if g_.area > .05:
                                strechy.append(dict(p=g_, y=ym, b=k, c=ci, a=atika, hl=mx, f=(-nv[0] / nv[1], -nv[2] / nv[1], float(x_[0] @ nv) / nv[1]), kus=(k, int(h)), U=U_))
                        continue
                    for g_ in pp:
                        strechy.append(dict(p=g_, y=ym, b=k, c=ci, a=atika, hl=mx))
            if (~rov).any():
                cele = d["at"].get("BARVA")
                cele = barva_strechy(p) if cele is None else np.array(cele)
                if cele is None:
                    cele = np.array([.22, .11, .08]) * r.uniform(.8, 1.1)
                cele = cele * .82                        # medián je z osluněné strany střechy
                for _, q_ in strechy_barvy.strme(t[~rov]):
                    bs = barvy_s.get(strechy_barvy.klic(k, q_), cele)      # jehlan na věži má svou barvu
                    cerv = bs[0] > 1.25 * bs[2]
                    ci_ = T.barva(np.clip(bs, .03, .6))
                    for x_ in q_:
                        nv = np.cross(x_[1] - x_[0], x_[2] - x_[0])
                        nv = nv / np.linalg.norm(nv) * np.sign(nv[1])
                        e = np.array([nv[2], 0, -nv[0]])     # podél okapu
                        e = e / max(np.linalg.norm(e), 1e-9)
                        s = np.cross(nv, e)
                        uv = np.c_[x_ @ e, x_ @ s]
                        uv -= np.floor(uv.min(0))
                        o = np.dot(np.cross(x_[1] - x_[0], x_[2] - x_[0]), nv) < 0
                        si.pridej(x_, uv, nv, DRUH["taska"] if cerv and nv[1] < .97 else DRUH["plech"], ci_, [[0, 2, 1]] if o else [[0, 1, 2]])
    print("klínů sloučeno se sousední stěnou", slito)
    print("domy", ndum, "panelů", T.npan, "%.0f s" % (time.time() - t0), flush=True)
    # C: nové domy bez 3D modelu
    dmp = np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")
    nov, novostavby = 0, []
    volne = shapely.union_all([g for _, g in strisky.obrysy().values()]).buffer(.3)
    for p in dumy:
        if shapely.intersection(p, volne).area > .6 * p.area:
            continue                                     # volná střecha na sloupech, ne dům (strisky.py)
        if p.area < 9 or strecha_g.contains(p.centroid) or not (X0 + 3 < p.bounds[0] and p.bounds[2] < X1 - 3 and Z0 + 3 < p.bounds[1] and p.bounds[3] < Z1 - 3):
            continue
        j = t3.query(p, predicate="intersects")
        j = [q for q in j if ids[q] not in pryc]
        if j and shapely.area(shapely.intersection(P3[j], p)).sum() > .3 * p.area:
            continue
        x0, z0, x1, z1 = p.bounds
        i0, i1, j0, j1 = int((x0 + 2304) * 2), int((x1 + 2304) * 2) + 1, int((z0 + 1792) * 2), int((z1 + 1792) * 2) + 1
        v = np.asarray(dmp[j0:j1, i0:i1]) - 300
        m = np.zeros(v.shape, np.uint8)
        cv2.fillPoly(m, [np.round((np.asarray(p.buffer(-.5).exterior.coords if p.buffer(-.5).geom_type == "Polygon" and not p.buffer(-.5).is_empty else p.exterior.coords) + (2304, 1792)) * 2 - (i0, j0)).astype(np.int32)], 1)
        if not m.any():
            continue
        c = p.centroid
        g = float(np.min(zem(np.asarray(p.exterior.coords)[:, 0], np.asarray(p.exterior.coords)[:, 1])))
        h = float(np.percentile(v[m > 0], 80))
        if h - g < 2.2:
            h = g + (2.7 if p.area < 60 else 3.6)       # postaveno po snímkování: aspoň přízemí
        r = np.random.RandomState(int(abs(c.x * 13 + c.y * 7)) % 2**31)
        velky = p.area > 240 and h - g > 7
        druh = "bytovy" if velky else "rd" if p.area > 55 and h - g > 3.2 else "garaz"
        hlavni = (np.array([[.78, .77, .74], [.62, .61, .58], [.72, .66, .55]][r.randint(3)]) if velky else OMITKY[r.randint(len(OMITKY))]) * r.uniform(.92, 1.04)
        STD = raz_noveho(r, T, hlavni, np.hypot(c.x + 1100, c.y - 330) < 95) if velky else None
        vzhled[950000 + nov] = (hlavni, STYL["omitka"], STD)
        novostavby.append((950000 + nov, p))
        ci = (int(c.x // BUNKA), int(c.y // BUNKA))
        si = cell[ci]
        q = p.simplify(.05)
        k = 950000 + nov
        nov += 1
        for rr in [q.exterior, *q.interiors]:
            cc = np.asarray(rr.coords)
            if (rr is q.exterior) != (shapely.Polygon(rr).exterior.is_ccw):
                cc = cc[::-1]                            # v souřadnicích x, z (z dolů) ven doprava
            for a, b in zip(cc[:-1], cc[1:]):
                e = b - a
                L = float(np.hypot(*e))
                if L < .08:
                    continue
                e = e / L
                nv = np.array([e[1], -e[0]])
                mm = (a + b) / 2 + nv * .3
                if shapely.contains_xy(q, mm[0], mm[1]):
                    nv = -nv
                ex = np.array([nv[1], -nv[0]])            # doprava při pohledu zvenku (x, z)
                pa, pb = (a, b) if (b - a) @ ex > 0 else (b, a)
                u0 = float(pa @ ex)
                if velky:
                    P, yp, nk, O_, pole = novy(L, h - g, r, None, STD)
                    for o in [o for o in O_ if o[4] == 1]:
                        for kk in range(nk):
                            if o[8] >> kk & 1:
                                b2 = ex * (u0 + (o[0] + o[1]) / 2) + nv * float(pa @ nv)
                                lodz.append([b2[0], h - yp - kk * P, b2[1], float(np.arctan2(nv[0], nv[1])), o[1] - o[0], .8 if int(o[0]) % 3 == 0 else 0., o[10], (k * 7 + int(L)) % 97])
                    O_.sort(key=lambda o: o[0])
                    pid = T.panel(L, h - g + .8, P, yp, nk, NOVY, O_, pole)
                else:
                    P, yp, nk, O_ = obecny(L, h - g, druh, r)
                    nad_zemi(O_, yp, P, h, (a + b) / 2, ex, L)
                    pid = T.panel(L, h - g + .8, P, yp, nk, 0, O_, None, zakl=hlavni)
                xyz = np.array([[pa[0], h, pa[1]], [pb[0], h, pb[1]], [pb[0], g - .8, pb[1]], [pa[0], g - .8, pa[1]]])
                U = OT.useky(ex, nv, u0, u0 + L, float(pa @ nv), True) if L > .6 else ()
                if U:
                    t = OT.vyrizni(xyz[[[0, 2, 1], [0, 3, 2]]], ex, nv, U)
                    if len(t):
                        stena(si, k, t, [nv[0], 0, nv[1]], ex, u0, h, pid)
                else:
                    r4 = np.array([[0, 0], [L, 0], [L, h - g + .8], [0, h - g + .8]])
                    si.pridej(xyz, r4, [nv[0], 0, nv[1]], DRUH["stena"], pid, [[0, 2, 1], [0, 3, 2]])
                    STENY.append((pid, int(k), np.float32(ex), np.float32(nv), u0, float(h), float(pa @ nv), np.float32(r4[[[0, 2, 1], [0, 3, 2]]])))
                info.append(dict(b=k, w=0, pid=pid, u0=u0, ex=ex.tolist(), n=nv.tolist(), d=float(pa @ nv), y1=h, g=g, sir=L, P=P, yp=yp, nk=nk, A=0, okna=[o[:9] for o in O_]))
        strechy.append(dict(p=q, y=h, b=k, c=ci, a=p.area > 60, hl=T.barva(hlavni)))
    print("stěn s otvorem v přízemí", OT.n)
    ids_v = ids + [k for k, _ in novostavby]
    P_v = np.array(list(P3) + [p for _, p in novostavby], object)
    hotove = steny_uzlu(OT, T, cell, STENY, vzhled, DRUH, NOVY, BUNKA, (ids_v, P_v, STRtree(P_v)))
    print("volná přízemí se stěnami domu", len(hotove), "z", len(OT.V))
    uloz("otvory.pkl", dict(otvory=OT.Z, steny=hotove))
    pred = len(lodz)
    lz = np.array(lodz)
    nad = lz[:, 1] > zem(lz[:, 0] + np.sin(lz[:, 3]) * 1.2, lz[:, 2] + np.cos(lz[:, 3]) * 1.2) - .3
    lodz = [l for l, q in zip(lodz, nad) if q and not OT.v_otvoru(l[0], l[2], l[1])]
    print("lodžií v otvorech a pod zemí", pred - len(lodz))
    print("trnů v obrysu", trnu, "stěn otočených k nižší střeše", len(obraceno), "%.0f m2" % sum(a for _, _, a in obraceno))
    print("nové domy", nov, "panelů", T.npan, flush=True)
    # ploché střechy: atika jen po obvodu celku, ne mezi sekcemi
    natik = kresli(strechy, cell, T, DRUH, zem)
    print("střechy", len(strechy), "s atikou", natik, "%.0f s" % (time.time() - t0), flush=True)
    uloz("druhy_fasad.pkl", druhy_fasad)                 # druh stavby pro vrata hal a vchody obchodů (drobne.py)
    ven, sikme, poradi = [], {}, {}                      # šikmá střecha je v seznamu jednou, roviny jejích dílů jsou zvlášť
    for s in strechy:
        kus = s.get("kus")
        if kus is None or kus not in poradi:
            poradi[kus] = len(ven)
            ven.append((s.get("U", s["p"]), s["y"], s["b"], s["a"]))
        if kus is not None:
            sikme.setdefault(poradi[kus], []).append((s["p"], s["f"]))
    for w in info:
        w["d0"] = w["d"] + zpet.get((w["b"], w["w"]), 0)
    uloz("budovy.pkl", dict(info=info, nastavby=info_n, lodz=np.array(lodz, np.float32), pal=np.array(T.pal), strechy=ven, sikme=sikme))
    vyvoz(T, cell, lodz, STENY)
    print("hotovo %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
