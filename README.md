# Mezivýsledky přepočtu světa
Záloha složky `v2` (čtení fasád, plochy, výšky, značení, uzly) ze 24. 12. 2026. Díky ní jde pokračovat bez několikahodinového čtení snímků.

    cat v2.tar.xz.* | xz -d | tar -x -C /home/claude/barrandov/v2

Chybí jen to, co se rychle dopočítá (`tin`, `stavby_sit.pkl`, surové čáry značení). Stažené podklady popisuje `docs/PODKLADY.md` ve větvi `main`.
Větev má vždy jediný commit a přepisuje se. Licence dat: `CREDITS.md` ve větvi `main`.
