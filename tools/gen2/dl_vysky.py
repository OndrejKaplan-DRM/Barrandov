"""Výšky ČÚZK pro rozšířenou oblast: DMR 5G (terén, 1 m) a DMP OK (povrch s korunami a domy, 0,5 m)."""
import os
import sys

sys.path.insert(0, "/home/claude/barrandov/gen")
from dl_cuzk import elev  # noqa: E402

from spolecne import DATA, O  # noqa: E402

VX0, VZ0, VX1, VZ1 = -2304, -1792, 2688, 1536
B = (O[0] + VX0, O[1] - VZ1, O[0] + VX1, O[1] - VZ0)
if __name__ == "__main__":
    os.chdir(DATA)
    elev("dmr5g", B, 1, "vysky_dmr_1m.npy", 1024)
    elev("dmp", B, .5, "vysky_dmp_05m.npy", 2048)
