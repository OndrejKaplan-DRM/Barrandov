# Unreal Engine 5: co víme a co ne (podklad pro budoucí skill)

Stav 22. 12. 2026. Unreal v sandboxu neběží (editor má desítky GB, chce grafiku a přihlášení k Epicu), proto je u všeho napsané, jak je to ověřené.
Projekt: `unreal/BarrandovUE/` (Python v editoru), vývoz dat `tools/unreal/`, zkoušky bez enginu `test/ue/`.

## 1. Kdy Unreal a kdy prohlížeč
| | Prohlížeč (Three.js) | Unreal 5.8 |
|---|---|---|
| Počítač | i Lenovo T460 (kvalita `usporna`) | od RTX 2070 / RX 6700, 32 GB RAM |
| Předání | odkaz nebo `.exe` ~220 MB | projekt ~100 MB, první stavba 30–90 min (odhad), hotový `.exe` jen z editoru na Windows |
| Světlo | vlastní shadery, stíny, zákryt | Lumen, Nanite, objemové mraky a mlha hotové |
| Kontrola | snímky a zkoušky v sandboxu | jen proti náhradnímu modulu; obraz ověří až člověk nebo agent u počítače |

Závěr: dokud Claude nemá spuštěný editor, je prohlížeč místo, kde jde kvalitu dovést do konce. Unreal dává smysl na silném počítači s připojeným editorem.

## 2. Tři cesty, jak v Unrealu pracovat s AI
1. **Agent ve spuštěném editoru přes MCP** (takhle dělá Matthew Berman, viz `docs/BERMAN.md`): vidí výsledek, opravuje v minutách. Potřebuje počítač
   s Unreal 5.8, zapnutý plugin a Claude Code tamtéž. K tomu City Sample (díly fasád, auta, postavy; licence jen pro Unreal).
2. **Projekt, který si svět postaví sám** (naše cesta): Python v editoru načte data, vyrobí assety, mapu a materiály. Jde připravit bez Unrealu, ale první běh je naslepo.
3. **Ruční import** (glTF, Datasmith) a skládání člověkem: pro jednotlivé modely.

## 3. Stavba projektu, který se postaví sám
- `Content/Python/init_unreal.py` se spustí při otevření; zeptá se a stavbu dělí po krocích do `register_slate_post_tick_callback`, aby editor nezamrzl.
- Každý krok má vlastní `try` a záznam (`Saved/Barrandov/zaznam.txt`, `vysledek.txt`): u projektu, který nejde vyzkoušet, je záznam to nejcennější.
- Hotové assety se poznají podle značky verze (`set_metadata_tag`) a přeskočí se; stavba jde přerušit.
- Pluginy: PythonScriptPlugin, EditorScriptingUtilities, GeometryScripting. `EngineAssociation` nastavit na verzi, pro kterou se psalo.
- Python běží jen v editoru: samostatný `.exe` z něj nevznikne. Kdo ho chce, potřebuje chování v Blueprintech nebo C++ a „Package Project“.

## 4. Geometrie
- Osy: X východ, Y jih, Z nahoru, centimetry. Ze scény (x, y nahoru, z jih, metry): X = 100x, Y = 100z, Z = 100y. Pořadí vrcholů se obrací (levotočivá soustava).
- Vlastní soubor `.msh.gz` → `GeometryScriptSimpleMeshBuffers` → `append_buffers_to_mesh` → `create_new_static_mesh_asset_from_mesh`. Seznamy `Vector` v Pythonu jsou pomalé:
  2,5 mil. trojúhelníků je v pořádku, desítky milionů ne. Pro víc: glTF přes Interchange (C++).
- **Nanite čte jen UV0–UV3.** Barvu a drsnost vrcholu dávat do UV1 a UV2, ne do vertex color (převod sRGB).
- Opakované věci (okna, stromy, lampy) přes `HierarchicalInstancedStaticMeshComponent`, `add_instances` po tisících; dohled `set_cull_distances`.
- Průhledné a „masked“ materiály s Nanite opatrně: listí `preserve_area`, sklo bez Nanite.
- `complex as simple` kolize jen pro terén a domy.
- **Verze 2 světa:** buňky 128 × 128 m, zvlášť povrch (770), domy s vyříznutými otvory oken (472) a stavby (649). Fasády nejsou textury, ale geometrie a shader
  s tabulkou panelů, takže stačí asi 50 textur místo 620. Velikosti a počty: `tools/unreal/export_svet2.py`, výsledek zkoušky v `unreal/BarrandovUE/PRECTI_ME.md`.
- Vývoz musí spadnout na neplatném čísle (`Number.isFinite`): `null` v poloze lampy prošel celou stavbou a shodil až simulaci za soumraku.

## 5. Materiály
- Malý graf vstupů + jeden uzel **Custom** s HLSL (`shadery.py`), graf staví Python (`MaterialEditingLibrary`). Popis materiálů je bez závislosti na Unrealu, takže jde zkoušet zvlášť.
- V Custom uzlech **žádné `fwidth`/`ddx`** ve větvích a pro Nanite vůbec raději ne; mipmapy přes `Texture2DSampleGrad` nebo ponechat výchozí vzorkování mimo podmínky.
- Poloha ve světě je od UE5 dvojnásobně přesná: před Customem `TruncateLWC`.
- Hodnoty společné celému světu (mokro, sníh, noc, vítr) v jedné `MaterialParameterCollection`; hodnoty vozu v `CustomPrimitiveData`, instance v `PerInstanceCustomData`.
- Dvoustranný materiál: normálu vrcholu násobit `TwoSidedSign`.

## 6. Jak zkoušet bez Unrealu
- `test/ue/mock/unreal.py`: náhradní modul. Kontroluje existenci tříd, funkcí, vlastností a výčtů podle veřejného popisu Python API a počítá assety. Zachytil desítky překlepů.
- `test/ue/shadery.mjs`: HLSL z `shadery.py` přepsat na GLSL a přeložit v prohlížeči (`prevod.py`). Zachytí typy a překlepy, ne rozdíly DXC.
- `nahled.py`, `nahled.mjs`: tytéž sítě a materiály vykreslené mimo Unreal, ze stejných pohledů jako web.
- `tramvaje.py`: celý den tramvají v obyčejném Pythonu (simulace nesmí na `unreal` záviset); hlídá vozy v sobě, skoky, rychlost a zpoždění.
- Co tím ověřit nejde: skutečný překlad shaderů, Lumen a expozice, čas importu, výkon.

## 7. Pasti
- Názvy v Pythonu se mezi verzemi mění; každé volání, které není v popisu API, obalit zkouškou a záložním postupem.
- `set_editor_property` s neexistující vlastností vyhodí výjimku až za běhu: nastavovat po jedné a chyby jen zapsat (`spolecne.nastav`).
- Komponentu k aktérovi v mapě přidává `SubobjectDataSubsystem.add_new_subobject`, ne konstruktor.
- Editor na pozadí zpomalí na pár snímků (Editor Preferences → Performance → Use Less CPU when in Background).
- Cesta k projektu krátká (`C:\Barrandov`), jinak hranice 260 znaků.
- Žádné fotografie Googlu ani díly z City Sample mimo Unreal.

## 8. Osnova skillu (až bude první skutečný běh)
1. Rozhodnutí: web × Unreal, jaký počítač, kdo uvidí výsledek. 2. Připojení editoru přes MCP a ověření malým příkladem (krychle, materiál, snímek).
3. Měřítko a osy. 4. Vývoz a import (msh, glTF, instance). 5. Materiály v textu. 6. Světlo: obloha, slunce, mraky, expozice, noc. 7. Simulace v editoru × Blueprint/C++.
8. Zkoušky: mock, snímky z pevných kamer, srovnání s fotkami. 9. Balení `.exe`. 10. Pasti a verze.

**Co chybí, než z toho bude skill:** aspoň jeden skutečný běh stavby (soubory `vysledek.txt` a `zaznam.txt`), časy importu a snímky z editoru.
