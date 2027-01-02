// Nastavení aplikace: jedno schéma (výchozí hodnota, popisek, rozsah) a z něj čtení, uložení, návrat k výchozím hodnotám i panel v ui.js
import { TECHNIKY } from './techniky.js';
const KEY = 'barrandov.v1';
/** v = výchozí, n = popisek v panelu, od/do/krok = posuvník, j = jednotka, z = zaškrtávátko pod posuvníky, nove = neukládá se */
export const SCHEMA = {
  kval: { v: null },                                                      // kvalita obrazu, null = odhad podle grafické karty
  dyn: { v: true, n: 'Přizpůsobovat rozlišení plynulosti' },
  rozl: { v: 100, n: 'Rozlišení', od: 50, do: 100, krok: 5, j: ' %' },
  fov: { v: 62, n: 'Zorné pole', od: 40, do: 95, krok: 1, j: '°' },
  mys: { v: 100, n: 'Citlivost pohledu', od: 30, do: 250, krok: 10, j: ' %' },
  tempo: { v: 100, n: 'Tempo chůze', od: 100, do: 200, krok: 10, j: ' %' },      // 100 % = skutečný člověk: chůze 6 km/h, běh 16 km/h
  hlas: { v: 60, n: 'Hlasitost', od: 0, do: 100, krok: 5, j: ' %' },
  lide: { v: 100, n: 'Chodci', od: 0, do: 200, krok: 10, j: ' %' },
  auta: { v: 100, n: 'Provoz', od: 0, do: 200, krok: 10, j: ' %' },
  srazky: { v: true, n: 'Auta a tramvaje tě mohou srazit', z: true },
  nazvy: { v: false, n: 'Názvy ulic a zastávek', z: true },
  fps: { v: false, n: 'Snímky za sekundu', z: true },
  mer: { v: false, n: 'Měření vykreslování', z: true },
  ...Object.fromEntries(Object.entries(TECHNIKY).map(([k, [n, t, v = true]]) => [k, { v, n, t }])),
  zvuk: { v: true }, rych: { v: 1 }, poc: { v: 'polojasno' }, obd: { v: 'auto' }, pauza: { v: false, nove: true }
};
const K = Object.entries(SCHEMA);
export const vychozi = () => Object.fromEntries(K.map(([k, q]) => [k, q.v]));
export const POSUVNIKY = K.filter(([, q]) => q.krok), PREPINACE = K.filter(([, q]) => q.z), VOLBY_OBRAZU = K.filter(([, q]) => q.t), PLATNE = K.filter(([, q]) => q.n && !q.nove).map(([k]) => k);
/** Uložené nastavení doplněné o výchozí hodnoty; neplatná hodnota se nahradí, číslo se vejde do rozsahu. */
export function nacti() {
  let u = {}; try { u = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { /* první spuštění nebo zakázané úložiště: výchozí nastavení */ }
  const o = { ...u, ...vychozi() };
  for (const [k, q] of K) { const h = u[k]; if (h === undefined || q.nove || q.v !== null && typeof h !== typeof q.v) continue; o[k] = q.krok ? Math.min(q.do, Math.max(q.od, h)) : h; }
  return o;
}
/** Uloží nastavení a s ním místo a čas ve světě, aby se po novém načtení pokračovalo tamtéž. */
export function uloz(st, misto) { try { const o = { ...st }; delete o.misto; if (misto) o.misto = misto; localStorage.setItem(KEY, JSON.stringify(o)); } catch { /* úložiště nemusí být povolené */ } }
