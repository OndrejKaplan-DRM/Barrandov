"""Kandidáti z volných nahrávek Freesoundu (datová sada benjamin-paine/freesound-laion-640k, jen CC0): vyhledá je v názvech (popisy.py) a stáhne začátek každé.

python3 stahni.py [násobek=5]   → $ZVUK/kandidati.json a $ZVUK/fs/<číslo>.flac; přerušené stahování naváže.
"""
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

import duckdb

from skupiny import SKUPINY, Z

ADR = "https://datasets-server.huggingface.co/rows?dataset=benjamin-paine/freesound-laion-640k&config=default&split=train&length=1&offset=%d"
# autoři, u nichž bývá v názvu jedna věc a na nahrávce jiná nebo jen elektronika
VEN = "('modularsamples','samulis','phonosupf','strangehorizon','cabled_mess','deadrobotmusic','reitanna','trp','suicidity')"


def hledej(c, vyrazy, ne, chci):
    """Kandidáti z popisů: shoda v názvu, nejvýš několik od jednoho autora; co výraz, to díl míst."""
    V, kdo, uz = [], {}, set()
    for v in vyrazy:
        kde = " AND ".join("lower(username) LIKE '%" + s[1:] + "%'" if s[0] == "@" else "t LIKE '%" + s + "%'" for s in v.split("+")) + "".join(" AND t NOT LIKE '%" + s + "%'" for s in ne.split())
        R = c.execute("SELECT radek, title, tags, username, freesound_id FROM z WHERE %s AND lower(username) NOT IN %s ORDER BY lower(username) LIKE '%%panska%%' DESC, hash(freesound_id)" % (kde, VEN)).fetchall()
        n = 0
        for radek, title, tags, u, i in R:
            if i in uz or kdo.get(u, 0) >= max(3, chci // 7) * (3 if 'panska' in u.lower() else 1) or n >= max(4, chci // 2):      # pražské nahrávky mají přednost
                continue
            kdo[u] = kdo.get(u, 0) + 1
            uz.add(i)
            n += 1
            V.append(dict(id=i, nazev=title, autor=u, stitky=list(tags or [])[:12], radek=radek))
    return V[:chci]


def stahni(a):
    c = Z + "fs/%d.flac" % a["id"]
    if os.path.exists(c):
        return 1
    for k in range(7):
        try:
            r = json.load(urllib.request.urlopen(ADR % a["radek"], timeout=60))["rows"][0]["row"]
            break
        except urllib.error.HTTPError as e:
            time.sleep(15 * (k + 1) if e.code == 429 else 2 + 2 * k)
        except OSError:
            time.sleep(2 + 2 * k)
    else:
        return 0
    if r["freesound_id"] != a["id"] or r["license"] != 0:
        return 0
    q = subprocess.run(["curl", "-s", "-m", "150", "--retry", "2", "-r", "0-11534335", "-o", c + ".t", r["audio"][0]["src"]])
    if q.returncode or not os.path.exists(c + ".t") or os.path.getsize(c + ".t") < 900:
        return 0
    os.replace(c + ".t", c)
    return 1


def main():
    nas = float(sys.argv[1]) if len(sys.argv) > 1 else 5
    os.makedirs(Z + "fs", exist_ok=True)
    c = duckdb.connect()
    c.execute("CREATE TABLE z AS SELECT *, lower(title) t FROM '%spopisy.parquet'" % Z)
    K = {jm: hledej(c, v, ne, max(16, int(n * nas))) for jm, (v, ne, n, _, _, _) in SKUPINY.items()}
    json.dump(K, open(Z + "kandidati.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("kandidátů", sum(map(len, K.values())), flush=True)
    with cf.ThreadPoolExecutor(8) as ex:
        for jm, L in K.items():
            print("%-14s kandidátů %3d staženo %3d" % (jm, len(L), sum(ex.map(stahni, L))), flush=True)
    print("HOTOVO")


if __name__ == "__main__":
    main()
