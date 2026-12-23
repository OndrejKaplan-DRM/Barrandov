// Karta domu: doložené údaje z registru a mapy, odhad uspořádání typického patra s půdorysem (tools/gen2/domy_uvnitr.py)
import * as A from './assets.js';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const mn = (n, a, b, c) => `${n} ${n === 1 ? a : n < 5 ? b : c}`;          // 1 byt, 2 byty, 5 bytů
let data = null, nacita = null;
/** Údaje o vnitřku domů se stáhnou až s první otevřenou kartou. */
export const uvnitr = () => data ? Promise.resolve(data) : nacita ??= A.json('uvnitr.json').then(d => data = d, () => data = {});

const POKOJE = { 1: ['pokoj'], 2: ['obývací pokoj', 'ložnice'], 3: ['obývací pokoj', 'ložnice', 'pokoj'], 4: ['obývací pokoj', 'ložnice', 'pokoj', 'pokoj'], 5: ['obývací pokoj', 'ložnice', 'pokoj', 'pokoj', 'pracovna'] };
/** Místnosti bytu: q = { x0, x1, y0, y1 } obdélník bytu, skrz = okna na obě strany (dolní řada je pak v úsecích q.dole vedle schodiště), horni = okna nahoře. */
function byt(typ, q, H) {
  const n = +typ[0] || 1, M = [...POKOJE[Math.min(5, n)]], R = []; if (typ.endsWith('+1')) M.splice(1, 0, 'kuchyně'); else M[0] = 'pokoj s kuchyní';
  const vaha = m => m.startsWith('obýv') || m.includes(' s ') ? 1.45 : m === 'kuchyně' ? .85 : 1, rada = (L, x0, x1, a, b) => { const s = L.reduce((p, m) => p + vaha(m), 0); let x = x0; for (const m of L) { const d = (x1 - x0) * vaha(m) / s; R.push([m, x, a, x + d, b]); x += d; } };
  const h = q.y1 - q.y0, hl = Math.min(5.2, h * (q.skrz ? .42 : .60));
  if (q.skrz) {
    const nah = M.filter((_, i) => i % 2 === 0), dol = M.filter((_, i) => i % 2); if (!dol.length) dol.push('koupelna'); rada(nah, q.x0, q.x1, q.y0, q.y0 + hl);
    if (q.dole.length > 1 && dol.length < 2) dol.push('koupelna'); q.dole.forEach(([a, b], i) => rada(dol.filter((_, j) => j % q.dole.length === i), a, b, q.y1 - H, q.y1)); R.push(['předsíň, koupelna', q.x0, q.y0 + hl, q.x1, q.y1 - H]);
  } else if (q.horni) { rada(M, q.x0, q.x1, q.y0, q.y0 + hl); R.push(['předsíň, koupelna', q.x0, q.y0 + hl, q.x1, q.y1]); }
  else { rada(M, q.x0, q.x1, q.y1 - hl, q.y1); R.push(['předsíň, koupelna', q.x0, q.y0, q.x1, q.y1 - hl]); }
  return R;
}
/** Půdorys jedné sekce typického patra jako SVG: jádro se schodištěm a výtahem, byty, místnosti, lodžie. */
export function pudorys(o, vytah) {
  const [W, D] = o.roz, k = o.na_patre, P = o.plochy, T = o.byty, C = Math.min(vytah ? 4.3 : 2.9, W * .3), B = []; if (k > 8 || W < 5) return '';
  const pr = [...P.keys()].sort((a, b) => P[a] - P[b]), ch = 1.5; let cx = W / 2, H = Math.min(5.2, D * .42), chodba = null;
  if (k === 1) B.push({ i: pr[0], x0: 0, x1: W, y0: 0, y1: D, skrz: true, horni: true, dole: [[0, cx - C / 2], [cx + C / 2, W]] });
  else if (k === 2) B.push({ i: pr[1], x0: 0, x1: cx, y0: 0, y1: D, skrz: true, horni: true, dole: [[0, cx - C / 2]] }, { i: pr[0], x0: cx, x1: W, y0: 0, y1: D, skrz: true, horni: true, dole: [[cx + C / 2, W]] });
  else if (k === 3) { const w = Math.min(W * .42, Math.max(4.8, P[pr[0]] / (D - H - ch) * 1.05)), a = cx - w / 2, b = cx + w / 2; chodba = [a, D - H - ch, w]; B.push({ i: pr[1], x0: 0, x1: a, y0: 0, y1: D, skrz: true, horni: true, dole: [[0, cx - C / 2]] }, { i: pr[0], x0: a, x1: b, y0: 0, y1: D - H - ch, horni: true }, { i: pr[2], x0: b, x1: W, y0: 0, y1: D, skrz: true, horni: true, dole: [[cx + C / 2, W]] }); }
  else {
    const n = Math.ceil(k / 2), y = (D - ch) / 2; H = D - y - ch; chodba = [0, y, W];
    const rada = (L, volno, y0, y1, horni) => { const s = L.reduce((q, i) => q + P[i], 0), pul = Math.floor(L.length / 2); let x = 0; L.forEach((i, j) => { if (volno && j === pul) { cx = x + volno / 2; x += volno; } const w = (W - volno) * P[i] / s; B.push({ i, x0: x, x1: x + w, y0, y1, horni }); x += w; }); };
    rada(pr.slice(-n), 0, 0, y, true); rada(pr.slice(0, k - n), C, y + ch, D, false);
  }
  const f = v => v.toFixed(2), t = (x, y, s, v, c = '') => `<text x="${f(x)}" y="${f(y)}" font-size="${v}" text-anchor="middle"${c}>${s}</text>`, r = (c, x, y, w, h) => `<rect class="${c}" x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}"/>`, S = [], N = [], pis = Math.min(1.05, W / 17);
  for (const q of B) {
    for (const [m, a, b, c, d] of byt(T[q.i], q, H)) {
      S.push(r(`b${q.i % 4}`, a, b, c - a, d - b)); const j = m === 'pokoj s kuchyní' ? (c - a > 5.4 * pis / .9 ? m : 'pokoj') : m === 'obývací pokoj' && c - a < 4.4 * pis / .9 ? 'obývák' : m;
      if (m.startsWith('před')) N.push(t((a + c) / 2, (b + d) / 2 + .36 * pis, T[q.i], pis, ' class="h"')); else if (c - a > j.length * .36 * pis) N.push(t((a + c) / 2, (b + d) / 2 + .2, j, (.66 * pis).toFixed(2)));
    }
    if (P[q.i] > 40) { const w = Math.min(3.6, (q.x1 - q.x0) * .5); S.push(r('l', q.x0 + (q.x1 - q.x0) * .3 - w / 2, q.horni ? -1.25 : D, w, 1.25)); }
  }
  const x = cx - C / 2, y = D - H; if (chodba) S.push(r('j', chodba[0], chodba[1], chodba[2], ch)); S.push(r('j', x, y, C, H)); for (let i = 0; i < 8; i++) S.push(`<path class="s" d="M${f(x + .2)} ${f(y + H * .28 + i * .3)}h${f(vytah ? C - 2 : C - .4)}"/>`);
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
