// Klávesy a myš: jeden seznam pro obsluhu (kam.on.key → ui.key), nápovědu i popisky tlačítek. Pohyb (WASD, šipky, Shift, mezerník, C, Ctrl) čte kamera.js průběžně.
// F11 patří prohlížeči; v programu pro Windows ji obsluhuje shell/main.cjs.
/** kód klávesy → akce; `opak` = smí se opakovat držením */
export const AKCE = {
  KeyM: 'mapa', KeyP: 'poc', KeyN: 'zvuk', KeyH: 'foto', KeyT: 'pauza', Pause: 'pauza', F1: 'pom', F10: 'nast', KeyJ: 'odkaz', KeyL: 'zamek',
  KeyE: 'ruka', KeyF: 'baterka', KeyG: 'dron', KeyR: 'fotka', F2: 'fotka', KeyV: 'sedadlo', KeyQ: 'predchozi', Escape: 'zpet', Comma: 'pomaleji', Period: 'rychleji',
  Digit1: 'film', Digit2: 'let', Digit3: 'pesky', Digit4: 'tram'
};
export const OPAKUJE = new Set(['pomaleji', 'rychleji']), REZIMY = new Set(['film', 'let', 'pesky', 'tram']);
/** Nabídka vpravo: [akce, popisek s klávesou] */
export const NABIDKA = [['mapa', 'Mapa a hledání (M)'], ['vykres', 'Technická 3D mapa tohoto místa'], ['poc', 'Počasí a roční období (P)'], ['nast', 'Nastavení (F10)'], ['zvuk', 'Zvuk (N)'], ['foto', 'Skrýt ovládání (H)'], ['cela', 'Celá obrazovka (F11)'], ['pom', 'Nápověda a zdroje (F1)']];
const k = (...z) => z.map(q => `<kbd>${q}</kbd>`).join(' ');
/** Nápověda: [klávesy, co dělají] */
export const NAPOVEDA = [
  [k('W', 'A', 'S', 'D'), 'pohyb, šipky fungují také'], ['klik do obrazu', 'převezme myš pro rozhlížení, uvolní ji Esc'], [k('mezerník'), 'skok, při letu stoupání'],
  [k('Shift'), 'běh, při letu zrychlení'], [k('C', 'Ctrl'), 'přikrčení, při letu klesání'], ['levé tlačítko', 'použije nástroj v ruce: nastoupí, prohlédne, vyfotí, posvítí'],
  ['pravé tlačítko', 'držením přiblíží, kolečko mění sílu'], ['kolečko', 'vybírá nástroj: ruka, dalekohled, fotoaparát, baterka, dron'], ['dvojklik', 'skočí na místo, kam míříš'],
  ['prostřední tlačítko', 'začne sledovat vůz nebo chodce'], [k('E'), 'nastoupí a vystoupí: do tramvaje a autobusu jen otevřenými dveřmi v zastávce (stačí jimi i projít), do auta, když stojí'],
  ['pozor', 'auta a tramvaje mají skutečnou brzdnou dráhu a můžou tě srazit; na přechodu ti auta zastaví, tramvaj má přednost'],
  [k('V'), 've voze přepíná místo cestujícího, kabinu a pohled zvenku'], [k('F'), 'baterka'], [k('G'), 'dron: vzlétne a přistane'], [k('R'), 'fotka'], [k('Q'), 'předchozí nástroj'],
  [k('1', '2', '3', '4'), 'prohlídka, let, pěšky, tramvají'], [k('T'), 'zastaví a pustí čas'], [k(',', '.'), 'zpomalí a zrychlí čas'], [k('M'), 'mapa'],
  [k('J'), 'zkopíruje odkaz na místo, kde právě jsi; hodí se, když najdeš chybu'], [k('H'), 'skryje ovládání'], [k('F10'), 'nastavení'], [k('F11'), 'celá obrazovka']
];
