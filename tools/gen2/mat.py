"""Materiály povrchu. Pořadí je společné s src/povrch.js – jen přidávat na konec."""
MAT = ["trava", "louka", "les", "pole", "hlina", "asfalt", "chodnik", "ikona", "parketa", "dlazdice", "kostky", "beton", "mlat", "sterk", "pisek",
       "tartan", "umela", "obrubnik", "lem", "bila", "zluta", "dno", "travnata_trat", "tvarnice", "hmat", "modra", "trat_asfalt", "antuka", "koleje_panel", "koleje_kostky",
       "guma_modra", "guma_okr", "guma_zelena", "ruzova", "cervena", "svetla", "koleje_cihla", "zlab"]
M = {n: i for i, n in enumerate(MAT)}
DIRA = 250                                               # místo, kde povrch celý nahrazuje stavba (kód 1999 v plochy.pkl): terén se tam nekreslí
VOZOVKA = {"asfalt", "bila", "zluta", "modra", "kostky_v", "trat_asfalt"}
