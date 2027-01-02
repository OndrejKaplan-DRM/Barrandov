# Kolik stojí shader na grafice ThinkPadu T460

Sandbox nemá grafickou kartu, ale má překladač skutečného ovladače. `takty.py` přeloží shadery aplikace ovladačem Mesa iris pro Skylake GT2 (HD 520) nad napodobeným zařízením a vypíše
instrukce na bod, čtení textur a odkládání registrů do paměti (`spills`). Odkládání nad nulou je varování: shader se nevešel do registrů a bude pomalý několikanásobně.

1. `node tools/shader/vypis.mjs usporna /tmp/sh` – vypíše hotové shadery tak, jak je dostane grafika.
2. `python3 tools/shader/takty.py /tmp/sh [jméno…]` – tabulka; `+uSnow=1.` dosadí jiný den, `@text=>náhrada` zkusí úpravu bez zásahu do zdrojů.

Mesa: zdrojový balík 25.2.8, `meson setup b -Dgallium-drivers=iris -Dvulkan-drivers= -Dtools=drm-shim,intel -Dplatforms= -Degl=enabled -Dglx=disabled`, potom `ninja -C b` a `gcc takty.c -lEGL -lgbm -lGL`; cesta v `MESA_TAKTY`.

Milisekundy v tabulce jsou odhad na celou obrazovku bez překreslování. Slouží k porovnání dvou podob téhož shaderu, ne k předpovědi snímků za sekundu. Ovladač Intelu ve Windows překládá jinak.
