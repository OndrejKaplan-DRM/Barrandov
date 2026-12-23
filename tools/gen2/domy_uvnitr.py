"""Co je uvnitř domů: zatřídění, sekce, byty na patře, dispozice, sklepy a garáže → web/data/uvnitr.json.

Doložené údaje (RÚIAN: byty, podlaží, výtah, konstrukce, rok; OSM: obchody, služby, garáže) a údaje dopočítané z půdorysu se drží zvlášť:
klíč „d“ = doložené, „o“ = odhad. Velikosti bytů podle nabídek z Barrandova (docs/ARCHITEKT.md).
"""
import collections
import itertools
import json
import os
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Point, Polygon

sys.path.insert(0, os.environ.get("BARRANDOV_GEN", "/home/claude/barrandov/gen"))
import hustota  # noqa: E402
from spolecne import X0, X1, Z0, Z1, vystup  # noqa: E402
from zastavba import pudorysy3d, ruian  # noqa: E402

W = "/home/claude/barrandov/web/data/"
# typické podlahové plochy bytů (m²) podle období; obytná plocha bez lodžie a sklepa
TYPY = dict(panel={"1+kk": 29, "1+1": 39, "2+kk": 44, "2+1": 57, "3+1": 75, "4+1": 88},
            cihla={"1+1": 37, "2+1": 54, "3+1": 68, "4+1": 84},
            novy={"1+kk": 33, "2+kk": 52, "3+kk": 74, "4+kk": 95, "5+kk": 122})
KCE = {4: "panel", 10: "cihla", 11: "železobeton", 7: "železobeton a zdivo", 41: "železobeton a zdivo", 1: "cihla", 3: "kámen a cihla", 9: "smíšená"}
UZITI = {1: "Průmyslový objekt", 2: "Zemědělská usedlost", 3: "Objekt k bydlení", 6: "Bytový dům", 7: "Rodinný dům", 8: "Rekreační chata", 9: "Shromažďovací stavba", 10: "Obchod", 11: "Ubytovací zařízení",
         12: "Výroba a sklady", 13: "Zemědělská stavba", 14: "Kanceláře", 15: "Občanská vybavenost", 16: "Technická stavba", 17: "Stavba pro dopravu", 18: "Garáž", 19: "", 20: "Víceúčelová stavba", 21: "Skleník"}
SLUZBY = dict(shop="", amenity="", healthcare="", office="kancelář", leisure="", craft="")
CESKY = dict(supermarket="supermarket", convenience="potraviny", bakery="pekařství", butcher="řeznictví", greengrocer="zelenina", florist="květinářství", hairdresser="kadeřnictví", beauty="kosmetika", pharmacy="lékárna",
             restaurant="restaurace", pub="hospoda", bar="bar", cafe="kavárna", fast_food="občerstvení", bank="banka", atm="bankomat", post_office="pošta", school="škola", kindergarten="mateřská škola", clinic="poliklinika",
             doctors="lékař", dentist="zubař", veterinary="veterina", library="knihovna", community_centre="komunitní centrum", place_of_worship="kostel", fuel="čerpací stanice", pet="chovatelské potřeby", clothes="oděvy",
             tobacco="trafika", newsagent="tisk", kiosk="trafika", chemist="drogerie", laundry="čistírna", dry_cleaning="čistírna", fitness_centre="posilovna", sports_centre="sportoviště", car_repair="autoservis",
             optician="optika", stationery="papírnictví", hardware="železářství", social_facility="sociální služby", car_wash="myčka", tailor="krejčí", shoe_repair="opravna obuvi", mall="obchodní centrum", ice_cream="zmrzlina",
             massage="masáže", physiotherapist="fyzioterapie", bicycle="jízdní kola", computer="počítače", electronics="elektro", furniture="nábytek", tattoo="tetování", arts_centre="kulturní centrum", theatre="divadlo",
             police="policie", townhall="úřad", swimming_pool="bazén", bowling_alley="bowling", estate_agent="realitní kancelář", insurance="pojišťovna", company="firma", yes="provozovna", parking="garáže")
SKOLY = {"school": "Škola", "kindergarten": "Mateřská škola", "church": "Kostel", "chapel": "Kaple", "hospital": "Zdravotnické zařízení", "supermarket": "Supermarket", "retail": "Obchod", "office": "Kanceláře",
         "industrial": "Výrobní hala", "warehouse": "Sklad", "garage": "Garáž", "garages": "Garáže", "shed": "Kůlna", "greenhouse": "Skleník", "transformer_tower": "Trafostanice", "service": "Technická stavba",
         "parking": "Parkovací dům", "hotel": "Hotel", "dormitory": "Ubytovna", "sports_centre": "Sportovní hala", "train_station": "Nádraží", "roof": "Přístřešek", "hut": "Chata", "cabin": "Chata", "farm_auxiliary": "Hospodářská stavba"}


def rok(a):
    return int(1970 + a["dokonceni"] / 1000 / 31556952) if a.get("dokonceni") else None


def obdobi(r, kce):
    return "panel" if kce == 4 and (r or 1985) < 1996 else "cihla" if (r or 1960) < 1996 else "novy"


PODIL = {"1+kk": .10, "1+1": .16, "2+kk": .30, "2+1": .22, "3+kk": .26, "3+1": .30, "4+kk": .10, "4+1": .14, "5+kk": .015}     # běžný podíl typů, jen pro výběr mezi podobně dobrými sestavami


def sestava(k, plocha, typy):
    """Kombinace k bytů na patře jedné sekce: vyplní plochu na 6 %, skládá se z běžných typů, velké byty po stranách a malý naproti schodišti."""
    if k > 8:                                            # chodbový dům: dva sousední typy v poměru podle průměrné plochy bytu
        t = sorted(typy, key=typy.get)
        v = np.array([typy[q] for q in t], float)
        i = int(np.clip(np.searchsorted(v, plocha / k) - 1, 0, len(v) - 2))
        m = int(np.clip(round(k * (plocha / k - v[i]) / (v[i + 1] - v[i])), 0, k))
        return .08, (t[i],) * (k - m) + (t[i + 1],) * m
    best = None
    for c in itertools.combinations_with_replacement(sorted(typy, key=typy.get), k):
        v = [typy[q] for q in c]
        ruzne = len(set(c))
        e = max(0, abs(sum(v) - plocha) / max(plocha, 1) - .06) - .035 * sum(np.log(PODIL[q] / .3) for q in c) / k
        e += .06 * max(0, ruzne - 3 + (k < 4)) + (.03 if k == 2 and ruzne == 2 else 0) + (.04 if k in (3, 5) and v[-1] != v[-2] else 0) + .05 * (v[-1] / v[0] > 2.7)
        if best is None or e < best[0]:
            best = (e, c)
    return best


def sekce_a_byty(p, a, vchodu):
    """Dopočet uspořádání bytového domu z počtu bytů, podlaží, vchodů a půdorysu. Vrátí odhad a míru souladu 0–1."""
    n, N = a["pocetpodlazi"] or 1, a["pocetbytu"]
    r = shapely.minimum_rotated_rectangle(p)
    c = shapely.get_coordinates(r)
    s = sorted((np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1]))))
    delka = p.area / min(max(s[0], 8), 14.5)             # délka rozvinutého domu při běžné hloubce traktu
    S = vchodu if vchodu else max(1, int(round(delka / 21)))
    typ = obdobi(a["rok"], a["kce"])
    best = None
    for prizemi in (0, 1, 2):                            # podlaží bez bytů: sklepy, kočárkárna, obchody
        m = n - prizemi
        if m < 1:
            continue
        k = N / (S * m)
        if not .8 < k < 34:
            continue
        q = int(max(round(k), 1))
        jadro = 19. if a["vytah"] else 12.               # schodiště, výtah, chodba
        plocha = (p.area / S - jadro) * .86              # bez zdí
        plocha = min(plocha, q * dict(panel=74., cihla=66., novy=76.)[typ])   # zbytek půdorysu jsou lodžie, terasy a nebytové prostory
        e, c_ = sestava(q, plocha, TYPY[typ])
        chyba = abs(k - q) / max(q, 1) ** .7 + .7 * e + (.0 if prizemi == (1 if typ == "panel" else 0) else .06 * (1 + prizemi))
        if best is None or chyba < best[0]:
            best = (chyba, dict(sekci=S, na_patre=q, obytnych=m, prizemi=prizemi, byty=list(c_), plochy=[TYPY[typ][t] for t in c_], typ=typ,
                               roz=[round(p.area / S / min(max(s[0], 8), 14.5), 1), round(float(min(max(s[0], 8), 14.5)), 1)]))
    if best is None:
        return None, 0.
    return best[1], float(np.clip(1 - best[0], 0, 1))


# areál, ve kterém budova stojí → co v něm nejspíš je (přednost má menší a určitější areál)
AREALY = {("amenity", "kindergarten"): "Pavilon mateřské školy", ("amenity", "school"): "Školní pavilon", ("leisure", "water_park"): "Bazén a koupaliště", ("amenity", "studio"): "Filmový ateliér",
          ("leisure", "sports_centre"): "Sportovní zázemí", ("landuse", "allotments"): "Zahradní chatka", ("landuse", "garages"): "Garáž", ("man_made", "wastewater_plant"): "Čistírna odpadních vod",
          ("man_made", "reservoir_covered"): "Vodojem", ("power", "substation"): "Trafostanice", ("landuse", "railway"): "Drážní objekt", ("landuse", "cemetery"): "Hřbitovní objekt",
          ("landuse", "retail"): "Obchodní budova", ("landuse", "industrial"): "Dílna nebo sklad", ("landuse", "commercial"): "Provozovna", ("landuse", "farmyard"): "Hospodářské stavení",
          ("landuse", "religious"): "Církevní objekt", ("tourism", "zoo"): "Objekt zookoutku", ("landuse", "construction"): "Dočasná stavba", ("amenity", "traffic_park"): "Objekt dopravního hřiště",
          ("leisure", "miniature_golf"): "Zázemí minigolfu"}


class Okoli:
    """Zatřídění budov, o kterých mapa ani registr nic neříkají: podle areálu, velikosti, sousedů a příjezdu."""

    def __init__(self, N, Wy, D):
        self.A, self.T = [], []
        for n, t in Wy.values():
            k = next((AREALY[q] for q in ((a, t.get(a)) for a in ("amenity", "leisure", "man_made", "power", "tourism", "landuse")) if q in AREALY), None)
            if not k or len(n) < 4 or n[0] != n[-1] or t.get("building") and k != "Trafostanice":
                continue
            q = [N[i][:2] for i in n if i in N]
            if len(q) > 3:
                self.A.append(Polygon([(x, -y) for x, y in q]).buffer(0))
                self.T.append("Filmový ateliér" if "Studio" in (t.get("name") or "") else k)
        self.ta = STRtree(self.A)
        S = vystup("plochy.pkl")
        self.jizda = STRtree(np.array([p for k, _, p in S if k in ("vozovka", "parkoviste")], object))
        self.ids = list(D)
        self.G = np.array([D[k] for k in self.ids], object)
        self.tg = STRtree(self.G)
        self.pl = shapely.area(self.G)

    def druh(self, b, p, jiste):
        """jiste = {id: druh} už zatříděných domů."""
        c = p.representative_point()
        j = sorted(self.ta.query(c, predicate="within"), key=lambda i: self.A[i].area)
        if j:
            return self.T[j[0]]
        a = p.area
        sous = [self.ids[i] for i in self.tg.query(p.buffer(.6), predicate="intersects") if self.ids[i] != b]
        v = {jiste.get(k) for k in sous}
        if "Bytový dům" in v:
            return "Vstup nebo nebytová přístavba" if a < 160 else "Nebytové prostory u bytového domu"
        r = p.minimum_rotated_rectangle.exterior.coords
        s1, s2 = sorted((np.hypot(r[1][0] - r[0][0], r[1][1] - r[0][1]), np.hypot(r[2][0] - r[1][0], r[2][1] - r[1][1])))
        prijezd = len(self.jizda.query(p, predicate="dwithin", distance=5.)) > 0
        rada = sum(1 for k in sous if 12 < self.pl[self.ids.index(k)] < 32) if a < 32 else 0
        if 2.4 < s1 < 4.6 and 4.4 < s2 < 8.5 and (prijezd or rada):
            return "Řadová garáž" if rada >= 2 else "Garáž"
        if "Rodinný dům" in v or "Objekt k bydlení" in v:
            return "Garáž u rodinného domu" if 13 < a < 45 and prijezd else "Přístavba rodinného domu"
        if a < 8:
            return "Technický domek" if prijezd else "Kůlna"
        if a < 45:
            return "Garáž" if prijezd and s2 < 9 and s1 > 2.6 else "Zahradní domek"
        blizko = {jiste.get(self.ids[i]) for i in self.tg.query(p.buffer(14), predicate="intersects")}
        if a < 260 and blizko & {"Rodinný dům", "Objekt k bydlení"}:
            return "Hospodářské stavení"
        return "Dílna nebo sklad" if a < 900 else "Hala"


def main():
    import geo
    D = pudorysy3d()
    G, A = ruian()
    tG = STRtree(G)
    N, Wy, _ = geo.osm()
    V = json.load(open(W + "vchody.json", encoding="utf-8"))["v"]
    tv = STRtree(shapely.points([(v[0], v[1]) for v in V]))
    # služby a obchody z mapy: body a obrysy
    U = []
    for x, n, t in N.values():
        if t and any(k in t for k in SLUZBY):
            U.append((Point(x, -n), t))
    garaze = [(Point(x, -n), t) for x, n, t in N.values() if t.get("amenity") == "parking_entrance"]
    B, BT = [], []
    for n, t in Wy.values():
        if len(n) > 3 and n[0] == n[-1] and (t.get("building") or any(k in t for k in SLUZBY)):
            q = [N[i][:2] for i in n if i in N]
            if len(q) > 3:
                g = Polygon([(x, -y) for x, y in q]).buffer(0)
                if t.get("building"):
                    B.append(g)
                    BT.append(t)
                elif g.area < 3000:
                    U.append((g.representative_point(), t))
    tb, tu, tg = STRtree(B), STRtree([u[0] for u in U]), STRtree([g[0] for g in garaze])
    out, st, objekty = {}, collections.Counter(), {}
    soulad, pocet = [], collections.Counter()
    for b, p in D.items():
        c = p.centroid
        if not (X0 < c.x < X1 and Z0 < c.y < Z1) or p.area < 4:
            continue
        # stavební objekt RÚIAN bývá delší než jedna sekce 3D modelu: patří k domu, který kryje největší část půdorysu
        kryje = tG.query(p, predicate="intersects")
        kr = shapely.area(shapely.intersection(G[kryje], p)) if len(kryje) else np.zeros(0)
        kryje = [int(i) for i in kryje[kr > .3 * np.minimum(p.area, shapely.area(G[kryje]))]] if len(kryje) else []
        a = [A[i] for i in kryje]
        o = [BT[i] for i in tb.query(p.representative_point(), predicate="within")]
        d = {}
        byty = sum(q.get("pocetbytu") or 0 for q in a)
        roky = sorted(rok(q) for q in a if rok(q))
        hl = max(a, key=lambda q: q["st_area(shape)"]) if a else {}
        if roky:
            d["rok"] = roky[len(roky) // 2] if roky[0] == roky[-1] or byty < 4 else [roky[0], roky[-1]]
        if hl.get("pocetpodlazi"):
            d["podlazi"] = max(q.get("pocetpodlazi") or 0 for q in a)
        if byty:
            d["bytu"] = byty
        if hl.get("druhkonstrukcekod") in KCE:
            d["kce"] = KCE[hl["druhkonstrukcekod"]]
        if any(q.get("vybavenivytahemkod") for q in a):
            d["vytah"] = any(q.get("vybavenivytahemkod") == 1 for q in a)
        sl = []
        for i in tu.query(p.buffer(1.5), predicate="contains"):
            t = U[i][1]
            for k in ("shop", "amenity", "healthcare", "leisure", "craft", "office"):
                if t.get(k) and t[k] not in ("bench", "waste_basket", "vending_machine", "parking_entrance", "recycling", "parcel_locker", "bicycle_parking", "post_box", "playground", "charging_station", "shelter", "vacant", "toilets", "telephone", "clock"):
                    j = CESKY.get(t[k], "kancelář" if k == "office" else None)
                    if j or t.get("name"):
                        sl.append((t.get("name") or "", j or ""))
                    break
        if sl:
            d["sluzby"] = [list(q) for q in dict.fromkeys(sl)][:8]
        g = [garaze[i][1] for i in tg.query(p.buffer(9), predicate="intersects")]
        # zatřídění: mapa → RÚIAN → tvar
        dr = next((SKOLY[t["building"]] for t in o if t.get("building") in SKOLY), "")
        uz = next((CESKY[t[k]] for t in o for k in ("amenity", "shop", "leisure") if t.get(k) in ("school", "kindergarten", "place_of_worship", "clinic", "supermarket", "fuel", "sports_centre", "parking")), "")
        kod = hl.get("zpusobvyuzitikod")
        if byty >= 4 or kod == 6 and byty != 1:
            druh = "Bytový dům"
        elif uz:
            druh = {"garáže": "Parkovací dům"}.get(uz, uz[0].upper() + uz[1:])
        elif dr:
            druh = dr
        elif kod in UZITI and UZITI[kod]:
            druh = UZITI[kod]
        elif sl:
            druh = "Obchody a služby"
        elif p.area < 32 and p.minimum_clearance > 2:
            druh = "Garáž" if 14 < p.area < 24 else "Kůlna"
        elif 32 <= p.area < 260 and a and any(q.get("cisladomovni") for q in a):
            druh = "Rodinný dům"
        else:
            druh = ""                                    # dořeší okolí, až budou zatříděné ostatní domy
        r = dict(t=druh, d=d)
        if druh == "Bytový dům" and byty >= 4:
            j = max(kryje, key=lambda i: G[i].intersection(p).area)
            if j not in objekty:
                vch = {(V[i][5], V[i][6]) for i in tv.query(G[j].buffer(1.6), predicate="contains") if V[i][5]}
                objekty[j] = sekce_a_byty(G[j], dict(pocetpodlazi=A[j].get("pocetpodlazi") or 1, pocetbytu=A[j].get("pocetbytu") or byty, rok=rok(A[j]), kce=A[j].get("druhkonstrukcekod"), vytah=A[j].get("vybavenivytahemkod") == 1), len(vch))
            e, m = objekty[j]
            e = dict(e) if e else e
            if e:
                e["soulad"] = round(m, 2)
                r["o"] = e
            R = roky[0] if roky else 1985
            if g or any(t.get("parking") in ("underground", "multi-storey") for t in o):
                r.setdefault("d", {})["garaz"] = True
            elif R >= 1996 and byty >= 12:
                r.setdefault("o", {})["garaz"] = int(round(byty * .95))
        elif g:
            r["d"]["garaz"] = True
        out[str(b)] = r
    jiste = {b: out[str(b)]["t"] for b in D if str(b) in out and out[str(b)]["t"]}
    ok = Okoli(N, Wy, D)
    for b, p in D.items():
        r = out.get(str(b))
        if r and (not r["t"] or r["t"] in ("Garáž", "Kůlna") and "rok" not in r["d"]):
            r["t"] = ok.druh(b, p, jiste) if not r["t"] or ok.ta.query(p.representative_point(), predicate="within").size else r["t"]
            r.setdefault("o", {})["druh"] = 1            # odhad podle okolí, ne údaj z registru
        if r:
            st[r["t"]] += 1
    json.dump(out, open(W + "uvnitr.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    hustota.uloz(D, out)
    for e, m in objekty.values():
        if e:
            soulad.append(m)
            for t in e["byty"]:
                pocet[t] += e["sekci"] * e["obytnych"]
    print("domů", len(out), "druhy", dict(st.most_common(24)))
    print("bytových s dopočtem", len(soulad), "soulad medián %.2f" % np.median(soulad), "pod 0,6:", sum(s < .6 for s in soulad), "bytů podle typu", dict(pocet.most_common()))
    print("garáže: doložené", sum("garaz" in q["d"] for q in out.values()), "odhad stání v nových domech", sum(q.get("o", {}).get("garaz", 0) for q in out.values()))
    print(os.path.getsize(W + "uvnitr.json") // 1024, "kB")


if __name__ == "__main__":
    main()
