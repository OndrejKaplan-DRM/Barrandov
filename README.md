# Mezivýsledky přepočtu světa
Záloha složky `v2` (čtení fasád, plochy, výšky, značení, uzly, skály, koruny) z 2027-01-02, ke světu verze 3.0.0. Díky ní jde pokračovat bez několikahodinového čtení snímků.

    cat v2.tar.xz.* | xz -d | tar -x -C /home/claude/barrandov/v2

Chybí jen to, co se dopočítá (`tin`, `stavby_sit.pkl`, spojené ortofoto, surové čáry značení). Stažené podklady popisuje `docs/PODKLADY.md` ve větvi `main`.
Větev má vždy jediný commit a přepisuje se. Licence dat: `CREDITS.md` ve větvi `main`.
