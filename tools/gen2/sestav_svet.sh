#!/bin/sh
# Celý přepočet světa od zaměřených ploch po data aplikace (~50 min na dvou jádrech).
# Předpoklad: stažená data (docs/PODKLADY.md), surové čáry značení (znaceni.py a znaceni5.py vse, ~20 min) a čtení fasád
# (fasady1.py, fasady3.py, fasady4.py, pasy.py, fasady5.py, foto_barvy.py, barvy.py; z hotového fasady1.pkl ~5 min).
# OD=uzly přeskočí třídění ploch, OD=pesi navíc značení (vozovka se nezměnila), OD=teren začne výškami kolem uzlů, OD=budovy až domy (když se mění jen domy, vchody a stavby),
# OD=strechy až věci na střechách, stavby a zeleň (stěny domů zůstávají).
# Každý krok píše do vlastního záznamu a při chybě se řetěz zastaví: další kroky by jinak tiše počítaly nad starými daty.
cd "$(dirname "$0")" || exit 1
Z=${TMPDIR:-/tmp}/krok.log
k() {
  echo "== $*"
  "$@" > "$Z" 2>&1
  r=$?
  grep -v Warning "$Z" | tail -"${N:-4}"
  [ $r = 0 ] || [ -n "$MUZE" ] || { echo "KONEC S CHYBOU: $* ($r)"; exit 1; }
}
dk() { [ "$OD" = strechy ] || k "$@"; }                   # kroky domů, které OD=strechy přeskočí
[ -f "${BARRANDOV_OUT:-/home/claude/barrandov/v2}/uzly/uzly.json" ] || k python3 ../uzly/najdi.py   # druhy.py už potřebuje vědět, kde jsou mosty
if [ -z "$OD" ]; then
  k python3 plochy.py              # technická mapa rozdělená zaměřenými hranami → plochy_tm.pkl
  k python3 snimek_ploch.py        # co je na každém dílku vidět na snímcích
  N=30 k python3 druhy.py          # druh dílku podle důkazů, nová zástavba a cesty → plochy0.pkl
fi
if [ -z "$OD" ] || [ "$OD" = uzly ] || [ "$OD" = pesi ]; then
  k python3 teren_dnes.py          # výškopis opravený o dnešní stav: navážky, zářezy a dvory nových domů
  N=2 k python3 mosty_navic.py     # mosty a lávky z mapy, které 3D model města nemá
  k python3 ../uzly/najdi.py       # seznam víceúrovňových míst i s nimi
  k python3 domy_dnes.py           # zastaralé domy z modelu města složené znovu podle měření, zbourané pryč
  k python3 nastavby.py            # ustoupená patra, strojovny a technika, které na jinak platných domech chybějí
  k python3 fasady_novostavby.py         # snímky a čtení průčelí domů složených z měření a větších domů mimo sídliště, omítky malých domů
  k python3 fasady_kontrast.py     # průčelí s tmavými okny ve světlé zdi, na která předchozí čtení nestačila
  k python3 barvy.py               # barvy všech přečtených průčelí
  k python3 dvory.py               # dvory a odstavné plochy pod zaparkovanými auty
  k python3 ostrovy.py             # trávníky a ostrůvky uvnitř vozovky, cesty bez asfaltu
  [ -f "${BARRANDOV_OUT:-/home/claude/barrandov/v2}/cary.pkl" ] && k python3 bile_kraje.py    # vozovka sahá aspoň za bílou čáru
  k python3 zelen_leto.py          # záhony a trávníky, které jsou zelené až na letním snímku
  k python3 lesni_cesty.py         # polní a lesní cesty po skutečné ose, bez zdvojení
  N=12 k python3 ../uzly/resic.py       # plochy0.pkl → plochy.pkl (povrch na zemi) a uzly/reseni.pkl
  N=6 k python3 pristupy.py        # chodníčky od vchodů k ulici, brány a branky v plotech
  if [ "$OD" != pesi ]; then
    [ -f "${BARRANDOV_OUT:-/home/claude/barrandov/v2}/znaceni5_vozovka.pkl" ] && k python3 znaceni5.py zmeny   # čáry na snímku tam, kde se změnila vozovka
    k python3 pruhy5.py            # široké pruhy přechodů a stínů jako celé plochy
    k python3 sipky.py             # směrové šipky podle šablon
    N=24 k python3 znaceni2.py     # čáry a přechody ze snímku 5 cm: řetězy s pravidelným vzorem
    k python3 zbytky.py            # nátěr, který žádný řetěz nevysvětlil: symboly vozíčku, šrafy, čáry hřiště (~6 min)
    k python3 stani.py             # čáry stání podle řad zaparkovaných aut
  fi
  k python3 zastavky.py zalivy     # dlážděné zálivy autobusů
  k python3 svrsek.py plocha       # trať i tam, kde ji technická mapa ještě nemá
  k python3 vyska.py
  N=2 k python3 zdi_navic.py       # opěrné zdi, které mapa nevede jako zeď (skok výškopisu na zaměřené hraně)
  N=12 k python3 koleje.py         # osy, niveleta, povrch trati ze snímku (svrsek.py)
  k python3 ulice_vyska.py         # vozovky bez vln: plynulý podélný profil, příčný sklon do 6 %
fi
if [ "$OD" != budovy ] && [ "$OD" != strechy ]; then
  k python3 potoky.py              # hladiny a koryta potoků podle výškopisu
  k python3 ../uzly/teren.py
  k python3 ../uzly/zdi_teren.py   # výškopis těsně u opěrných zdí bez rozmazaného skoku
  k python3 ../uzly/uzke.py        # terén kolem zdí, schodišť a ramp: každá zeď má svislé boky
  [ -f "${BARRANDOV_OUT:-/home/claude/barrandov/v2}/dlazba_rastr.npy" ] && k python3 dlazba.py -r || k python3 dlazba.py   # barva dlažby ze snímku
  k python3 hriste_povrch.py       # písek, guma, tráva a tartan hřišť a sportovišť ze snímku
  k python3 povrchy.py
  k python3 tin.py vse
  k python3 exp_povrch.py tin
  k python3 skaly.py               # skalní stěny ze strmých přírodních svahů (kreslí src/skaly.js)
fi
[ -f "${BARRANDOV_OUT:-/home/claude/barrandov/v2}/spary.pkl" ] || k python3 spary.py       # nezateplené paneláky podle přetmelených spár na štítech
[ -f "${BARRANDOV_OUT:-/home/claude/barrandov/v2}/lampy.pkl" ] || k python3 lampy.py       # výšky a ramena lamp ze stínů
dk python3 vlozky.py               # barevné výplně mezi okny a falešná okna na sytých stěnách
dk python3 budovy.py               # okna vynechává podle dveří a vrat z předchozího běhu, proto dvakrát
dk python3 vchody2.py
dk python3 budovy.py
dk python3 vylohy.py             # obchodní parter podle fotek: pilíře, rámy, výlohy (kreslí src/parter.js)
dk python3 vchody2.py
dk python3 domy_uvnitr.py          # druhy domů, byty na patře, dispozice a garáže do karty domu
k python3 strecha_veci.py
k python3 kominy.py              # komíny na šikmých střechách z povrchu fotogrammetrie (kreslí stavby.py)
k python3 stresni_okna.py        # střešní okna a sluneční panely na šikmých střechách ze snímku 5 cm (kreslí stavby.py)
k python3 ploche_panely.py       # řady slunečních panelů na plochých střechách (kreslí stresni_okna.py)
k python3 rastry.py
k python3 stavby.py
k python3 vlaky.py               # jízdy vlaků po osách kolejí, které uložily stavby.py; přejezdy
k python3 stromy.py
k python3 kvety.py                # co v dubnu kvete a které stromy na snímku nejsou
k python3 ../uzly/site.py
k python3 pesinky.py             # vyšlapané pěšinky přes trávník
k python3 ../uzly/predmety.py
k python3 zastavky.py oznacniky
k python3 bazeny.py              # zahradní bazény ze snímku
k python3 mobiliar.py            # lavičky, koše, stojany, sloupky, tabule… z mapy, správně natočené
k python3 tabule.py              # nápisy nad provozovnami, malby na štítech, billboardy a portály (vlastní motivy, bez značek)
k python3 vylohy.py              # podruhé: výlohy provozoven pod právě rozmístěnými nápisy
MUZE=1 N=60 k python3 ../uzly/kontrola.py
k python3 laky.py
k python3 auta_park.py
k python3 pocty.py
k node daleko.mjs                      # hrubá úroveň bez drobných trojúhelníků a bloky pro velkou dálku
(cd /home/claude/barrandov/gen && python3 pack.py | tail -1) || exit 1
k node zaslona.mjs                     # plné hmoty pro zakrývání; čte hotové zabalené soubory, proto až po pack.py
echo KONEC
