"""Popisy všech nahrávek datové sady (číslo řádku, název, štítky, autor, číslo Freesoundu; jen CC0) bez zvuku → $ZVUK/popisy.parquet.

Soubory sady mají každý stovky MB zvuku; čtou se z nich po síti jen sloupce s texty (několik kB na soubor). Navazuje na přerušenou práci.
"""
import concurrent.futures as cf
import io
import os
import sys
import threading
import time

import pyarrow as pa
import pyarrow.parquet as pq
import requests

from skupiny import Z

N, ADR = 1352, "https://huggingface.co/datasets/benjamin-paine/freesound-laion-640k/resolve/main/data/train-%05d-of-01352.parquet"
SL = ["title", "tags", "username", "freesound_id", "license"]
M = threading.local()


class Sit(io.RawIOBase):
    """Soubor na síti: čte jen vyžádané úseky."""

    def __init__(self, url):
        r = self.ptej(url, "bytes=-131072")
        self.url, self.n = r.url, int(r.headers["content-range"].split("/")[1])
        self.konec, self.p = r.content, 0

    @staticmethod
    def ptej(url, usek):
        M.s = getattr(M, "s", None) or requests.Session()              # knihovna čte z vlastních vláken
        for k in range(7):
            try:
                r = M.s.get(url, headers={"Range": usek}, timeout=60)
                if r.status_code in (200, 206):
                    return r
                time.sleep(20 * (k + 1) if r.status_code == 429 else 2 + k)
            except requests.RequestException:
                time.sleep(2 + 2 * k)
        raise OSError(url)

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.p

    def seek(self, o, w=0):
        self.p = o if w == 0 else self.p + o if w == 1 else self.n + o
        return self.p

    def read(self, k=-1):
        k = self.n - self.p if k < 0 else min(k, self.n - self.p)
        z = self.n - len(self.konec)
        d = self.konec[self.p - z:self.p - z + k] if self.p >= z else self.ptej(self.url, "bytes=%d-%d" % (self.p, self.p + k - 1)).content
        self.p += k
        return d


def soubor(i):
    c = Z + "popisy/%04d.parquet" % i
    if os.path.exists(c):
        return
    f = pq.ParquetFile(Sit(ADR % i))
    T = [f.read_row_group(g, columns=SL, use_threads=False) for g in range(f.num_row_groups)]
    pq.write_table(pa.concat_tables(T), c + ".t")
    os.replace(c + ".t", c)


def main():
    os.makedirs(Z + "popisy", exist_ok=True)
    t = time.time()
    with cf.ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 12) as ex:
        for n, _ in enumerate(ex.map(soubor, range(N))):
            if n % 100 == 0:
                print(n, "%.0f s" % (time.time() - t), flush=True)
    T = [pq.read_table(Z + "popisy/%04d.parquet" % i) for i in range(N)]
    A = pa.concat_tables(T)
    A = A.append_column("radek", pa.array(range(A.num_rows)))
    A = A.filter(pa.compute.equal(A["license"], 0))
    pq.write_table(A, Z + "popisy.parquet")
    print("HOTOVO", A.num_rows, "%.0f s" % (time.time() - t))


if __name__ == "__main__":
    import pyarrow.compute  # noqa: F401
    main()
