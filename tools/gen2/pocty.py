"""Počty do nápovědy aplikace: doplní oblast.json o skutečné počty prvků hotového světa."""
import json
import os
import pickle
import sys

from spolecne import OUT, vystup

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")


def main():
    j = lambda n: json.load(open(W + n, encoding="utf-8"))
    with open(OUT + "uzly/reseni.pkl", "rb") as f:
        R = pickle.load(f)
    O = j("oblast.json")
    I = vystup("budovy.pkl")["info"]
    O["pocty"] = dict(domy=len({w["b"] for w in I}), fasady=len({w["b"] for w in I if w["A"]}), stromy=json.load(open(OUT + "pocty_stromy.json"))["stromy"], lampy=len(j("objekty.json")["lampy"]),
                      auta=os.path.getsize(W + "auta.bin") // 10, vchody=len(j("vchody.json")["v"]), mosty=len(R["mosty"]), podchody=len(R["podchody"]), pruchody=len(R["pruchody"]))
    json.dump(O, open(W + "oblast.json", "w"), separators=(",", ":"))
    print(O["pocty"])


if __name__ == "__main__":
    main()
