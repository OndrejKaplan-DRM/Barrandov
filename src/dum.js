// Karta domu: doložené údaje z registru a mapy, odhad uspořádání typického patra s půdorysem (tools/gen2/domy_uvnitr.py)
import * as A from './assets.js';
import { rozvrzeni } from './dispozice.js';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const mn = (n, a, b, c) => `${n} ${n === 1 ? a : n < 5 ? b : c}`;          // 1 byt, 2 byty, 5 bytů
let data = null, nacita = null;
/** Údaje o vnitřku domů se stáhnou až s první otevřenou kartou. */
export const uvnitr = () => data ? Promise.resolve(data) : nacita ??= A.json('uvnitr.json').then(d => data = d, () => data = {});

/** Půdorys jedné sekce typického patra jako SVG: jádro se schodištěm a výtahem, byty, místnosti, lodžie. */
export function pudorys(o, vytah) {
  const R = o.na_patre > 8 ? null : rozvrzeni(o, vytah); if (!R) return ''; const { W, D, cx, C, H, chodba } = R;
  const f = v => v.toFixed(2), t = (x, y, s, v, c = '') => `<text x="${f(x)}" y="${f(y)}" font-size="${v}" text-anchor="middle"${c}>${s}</text>`, r = (c, x, y, w, h) => `<rect class="${c}" x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}"/>`, S = [], N = [], pis = Math.min(1.05, W / 17);
  for (const q of R.byty) {
    for (const [m, a, b, c, d] of q.mist) {
      S.push(r(`b${q.i % 4}`, a, b, c - a, d - b)); const j = m === 'pokoj s kuchyní' ? (c - a > 5.4 * pis / .9 ? m : 'pokoj') : m === 'obývací pokoj' && c - a < 4.4 * pis / .9 ? 'obývák' : m;
      if (m.startsWith('před')) N.push(t((a + c) / 2, (b + d) / 2 + .36 * pis, q.typ, pis, ' class="h"')); else if (c - a > j.length * .36 * pis) N.push(t((a + c) / 2, (b + d) / 2 + .2, j, (.66 * pis).toFixed(2)));
    }
  }
  for (const [x, y, w, h] of R.lodzie) S.push(r('l', x, y, w, h));
  const x = cx - C / 2, y = D - H; if (chodba) S.push(r('j', chodba[0], chodba[1], chodba[2], chodba[3])); S.push(r('j', x, y, C, H)); for (let i = 0; i < 8; i++) S.push(`<path class="s" d="M${f(x + .2)} ${f(y + H * .28 + i * .3)}h${f(vytah ? C - 2 : C - .4)}"/>`);
  if (vytah) S.push(r('v', x + C - 1.6, y + H * .28, 1.35, 1.9), t(x + C - .93, y + H * .28 + 1.3, '↕', 1)); S.push(...N, `<path class="d" d="M${f(cx - .8)} ${f(D)}h1.6"/>`);
  return `<svg class="pud" viewBox="-.4 -1.7 ${f(W + .8)} ${f(D + 3.3)}" role="img" aria-label="Odhad půdorysu typického patra">${S.join('')}</svg>`;
}
/** HTML karty domu; f = položka cisla.info [id, x, n, dole, nahoře, podlaží, druh]. */
export function kartaDomu(B, f, ulice, hotovo) {
  const u = data?.[f[0]], H = f[4] - f[3], d = u?.d ?? {}, o = u?.o ?? {}, V = B.vchody?.by.get(f[0]); if (!data) uvnitr().then(hotovo);
  const druh = u?.t || { 'bytové domy': 'Bytový dům', 'rodinné domy': 'Rodinný dům' }[f[6]] || (f[6] ? f[6][0].toUpperCase() + f[6].slice(1) : 'Budova'), n = d.podlazi || f[5];
  const radky = [`${n ? `${n} podlaží, v` : 'V'}ýška ${H.toFixed(0)} m`]; if (V) { const m = new Map(); for (const v of V) (m.get(v.ul) || m.set(v.ul, []).get(v.ul)).push(v.cp + (v.co ? '/' + v.co : '')); for (const [a, c] of m) radky.push(`${esc(a || 'Číslo')} ${esc(c.join(', '))}`); } else { const s = ulice(f[1], f[2]); if (s) radky.push(esc(s)); }
  const fakta = [d.rok && (Array.isArray(d.rok) ? `postaveno ${d.rok[0]}–${d.rok[1]}` : `postaveno ${d.rok}`), d.kce, d.bytu && mn(d.bytu, 'byt', 'byty', 'bytů'), 'vytah' in d && (d.vytah ? 'výtah' : 'bez výtahu'), d.garaz && 'garáže'].filter(Boolean); if (fakta.length) radky.push(esc(fakta.join(', ')));
  if (d.sluzby) radky.push('V domě: ' + esc(d.sluzby.map(([a, b]) => a && b ? `${a} (${b})` : a || b).join(', ')));
  let h = `<h2>${esc(druh)}</h2>` + radky.map(r => `<p>${r}</p>`).join('');
  if (o.byty) {
    const S = new Map(); o.byty.forEach((t, i) => S.set(t, [(S.get(t)?.[0] ?? 0) + 1, o.plochy[i]])); const sk = [...S].map(([t, [m, p]]) => `${m > 1 ? m + '× ' : ''}${t} asi ${p} m²`).join(', ');
    h += `<details class="odh"><summary>Uvnitř: odhad typického patra</summary>${pudorys(o, d.vytah)}<p>${mn(o.sekci, 'schodiště', 'schodiště', 'schodišť')}, na patře ${mn(o.na_patre, 'byt', 'byty', 'bytů')}: ${sk}.${o.prizemi ? ' V přízemí vstup, sklepy a společné prostory.' : ' Sklepy v suterénu.'}${o.garaz ? ` V podzemí nejspíš garáže, asi ${o.garaz} stání.` : ''}</p><p class="poz">Počty bytů a podlaží jsou z registru budov, dispozice jsou odhad z půdorysu a obvyklých velikostí bytů na Barrandově.</p></details>`;
  } else if (o.garaz) h += `<p>V podzemí nejspíš garáže, asi ${o.garaz} stání.</p>`;
  if (o.druh) h += '<p class="poz">Druh stavby je odhad podle areálu, velikosti a sousedů.</p>';
  return h;
}
