# Rozhodnutí (nejnovější nahoře; strojově v `.std/journal.jsonl`, druh `dec`)

- **D-024, 2. 1. 2027 – panel měření je součást aplikace**, ne jen vývojářský režim: rychlost na skutečné kartě umí změřit jen Ondřejův počítač, sandbox grafiku nemá.
- **D-023, 2. 1. 2027 – zakrývání obzorem z místa oka**, ne dotazy na grafiku ani zmenšenou hloubkou. Dotazy mají zpoždění a při otočce by nechaly díry, čtení hloubky zastaví kartu.
  Město je výškové pole, takže stačí pro 4 096 směrů vědět, jak vysoko sahá plná hmota. Ochrany a zkoušky: `docs/vykon/README.md`.
- **D-022, 2. 1. 2027 – verze 3.0.0 je výchozí materiál** (Ondřej): dál se vylepšuje, nezačíná se znovu.
- **D-021, 2. 1. 2027 – fotky skutečných míst jen ve větvi `fotky`, nikdy v aplikaci**; jen s jistým autorem a licencí, bez jistoty odkaz místo kopie.
- **D-020, 2. 1. 2027 – AgX jako volba, výchozí zůstává ACES**: ACES byl naladěný proti uličním fotkám; AgX je klidnější v přepalech.
- **D-019, 1. 1. 2027 – skála má sklon líce bloku počítaný analyticky**, ne z rozdílu výšek mezi body obrazu: schod výšky dával jednobodové černé a bílé čáry.
- **D-018, 1. 1. 2027 – výlohy podle bodů OSM jako vlastní vrstva.** Vzor navíc uvnitř shaderu fasády zvedl jeho překlad z 10 na 55 s; letecká textura přízemí je rozmazaná.
- **D-017, 1. 1. 2027 – asfalt má souřadnice podél osy ulice** (staničení a odstup): stopy kol, překopy, spáry a prach u obrubníku musí jít s ulicí.
- **D-016, 1. 1. 2027 – grafika po fázích**, `docs/SPEC.md` je závazné zadání; fáze končí vlastní verzí a další nezačne, dokud předchozí nesplní kritéria a rozpočet.
- **D-015, 1. 1. 2027 – zkoušky a měření jen nad hotovou složkou, která půjde ven.** Verze 2.5.0 vyšla s daty přepočtenými až po zkouškách.
- **D-014, 25. 12. 2026 – druhý režim „Architektonická 3D struktura“**: vlastní čárový výkres z týchž dat, čtyři odstíny podle jistoty (černá = změřeno, nejsvětlejší = odhad).
- **D-013, 24. 12. 2026 – reklamy a malby na štítech jako vlastní motivy** bez textu a značek na skutečných místech; cizí loga, grafika, maskoti a plastiky se nekopírují.
- **D-012, 24. 12. 2026 – patina v shaderech, ne v texturách**: záplaty, trhliny, stékance, řasy na severu; závisí na místě, neopakuje se, nic neváží.
- **D-011, 23. 12. 2026 – tramvaje a auta čtou dráhu, ne směr**: srážky a uhýbání se počítají po skutečné dráze vozu na 4 s dopředu.

- **D-010, 22. 12. 2026 – víceúrovňová místa řeší nástroj, ne ruční opravy** (`tools/uzly/`): najde místa, složí spis z pěti druhů podkladů, navrhne
  geometrii a zkontroluje pravidla. Posudky člověka nebo AI jsou v souboru, aby další běh rozhodl stejně. Alternativa: opravovat po jednom, 300+ míst.
- **D-009, 22. 12. 2026 – program pro Windows jako přenosný Electron** z GitHub Actions, data ve větvi `data`, vydání v Releases. Alternativy: Tauri
  (WebView2, menší, ale jiný prohlížeč na každém počítači), Unreal (v sandboxu nejde přeložit).
- **D-008, 22. 12. 2026 – auta jako pole vzdáleností** (bok × půdorys × průřez) místo nakoupených modelů: hladké odlesky, žádné značky, 6 typů za 90 s.
- **D-007, 22. 12. 2026 – vzdálené buňky se slévají** do větších dávek (`slij.js`): kreslení z 1 700 na 600–800 volání.
- **D-006, 22. 12. 2026 – omítka není sterilní ani zkomolená** (Ondřej, 13:48): barva a tvar čistě, k tomu šmouhy pod parapety, stíny ve spárách, zašlý sokl.
- **D-005, 22. 12. 2026 – fasády analyticky ve shaderu** z tabulky (patra × sloupce oken, lodžie, barevná pole); ostění a rám se dopočítává paprskem.
  Alternativa: skutečná geometrie oken (miliony trojúhelníků, na slabé grafice nejde).
- **D-004, 22. 12. 2026 – povrch jako síť s obrubníky** po buňkách 128 m ve třech podrobnostech místo rastru.
- **D-003, 22. 12. 2026 – ovládání jako ve střílečce** s nástroji v ruce (dalekohled, fotoaparát, baterka, dron) místo zbraní.
- **D-002, 22. 12. 2026 – ulice a domy z Digitální technické mapy Prahy.** Geodeticky zaměřené obrubníky, chodníky a půdorysy nahrazují masky
  z ortofota, které dávaly zvlněné okraje a ostrůvky zeleně. Alternativy: OSM + ortofoto (verze 1), ZABAGED (metrová přesnost).
- **D-001, 22. 12. 2026 – konec fotek na fasádách.** Snímky z letecké sítě (8 cm na bod) zůstávají jen jako měřidlo: odečítá se z nich výška
  pater, sloupce oken, lodžie a barvy, domy se pak staví čistě.
