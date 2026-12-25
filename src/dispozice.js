// Odhad dispozice jedné sekce bytového domu: jádro se schodištěm a výtahem, byty, místnosti, lodžie. Kreslí ho karta domu (dum.js) i technická mapa (struktura/vnitrek.js)
const POKOJE = { 1: ['pokoj'], 2: ['obývací pokoj', 'ložnice'], 3: ['obývací pokoj', 'ložnice', 'pokoj'], 4: ['obývací pokoj', 'ložnice', 'pokoj', 'pokoj'], 5: ['obývací pokoj', 'ložnice', 'pokoj', 'pokoj', 'pracovna'] };
const mez = (a, b, c) => a < b ? b : a > c ? c : a;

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
/**
 * Typické patro sekce W × D metrů; y = 0 je strana od vchodu odvrácená, y = D strana vchodu, sx = poloha vchodu od levého kraje.
 * @returns {{ W, D, byty: { i, typ, plocha, x0, x1, y0, y1, mist: [string, number, number, number, number][] }[], jadro: number[], chodba: number[]|null, lodzie: number[][], cx: number, C: number, H: number }|null}
 */
export function rozvrzeni(o, vytah, W = o.roz[0], D = o.roz[1], sx = W / 2) {
  const k = o.na_patre, P = o.plochy, T = o.byty, C = Math.min(vytah ? 4.3 : 2.9, W * .3), B = []; if (k > 12 || W < 5 || D < 5) return null;
  const pr = [...P.keys()].sort((a, b) => P[a] - P[b]), ch = 1.5; let cx = mez(sx, Math.min(W / 2, C / 2 + W * .22), Math.max(W / 2, W - C / 2 - W * .22)), H = Math.min(5.2, D * .42), chodba = null; const L = cx < W / 2;
  if (k === 1) B.push({ i: pr[0], x0: 0, x1: W, y0: 0, y1: D, skrz: true, horni: true, dole: [[0, cx - C / 2], [cx + C / 2, W]] });
  else if (k === 2) B.push({ i: pr[L ? 0 : 1], x0: 0, x1: cx, y0: 0, y1: D, skrz: true, horni: true, dole: [[0, cx - C / 2]] }, { i: pr[L ? 1 : 0], x0: cx, x1: W, y0: 0, y1: D, skrz: true, horni: true, dole: [[cx + C / 2, W]] });
  else if (k === 3) { const w = Math.min(W * .42, Math.max(4.8, P[pr[0]] / (D - H - ch) * 1.05)), a = mez(cx - w / 2, W * .2, W * .8 - w), b = a + w; chodba = [Math.min(a, cx - C / 2), D - H - ch, Math.max(b, cx + C / 2) - Math.min(a, cx - C / 2)]; B.push({ i: pr[1], x0: 0, x1: a, y0: 0, y1: D, skrz: true, horni: true, dole: [[0, cx - C / 2]] }, { i: pr[0], x0: a, x1: b, y0: 0, y1: D - H - ch, horni: true }, { i: pr[2], x0: b, x1: W, y0: 0, y1: D, skrz: true, horni: true, dole: [[cx + C / 2, W]] }); }
  else {
    const n = Math.ceil(k / 2), y = (D - ch) / 2; H = D - y - ch; chodba = [0, y, W]; let volno0 = null;
    const rada = (L, volno, y0, y1, horni) => { const s = L.reduce((q, i) => q + P[i], 0), pul = Math.floor(L.length / 2); let x = 0; L.forEach((i, j) => { if (volno && j === pul) { volno0 = x + volno / 2; x += volno; } const w = (W - volno) * P[i] / s; B.push({ i, x0: x, x1: x + w, y0, y1, horni }); x += w; }); };
    rada(pr.slice(-n), 0, 0, y, true); rada(pr.slice(0, k - n), C, y + ch, D, false); cx = volno0 ?? cx;
  }
  const byty = B.map(q => ({ i: q.i, typ: T[q.i], plocha: P[q.i], x0: q.x0, x1: q.x1, y0: q.y0, y1: q.y1, horni: !!q.horni, mist: byt(T[q.i], q, H) }));
  const lodzie = byty.filter(q => q.plocha > 40).map(q => { const w = Math.min(3.6, (q.x1 - q.x0) * .5); return [q.x0 + (q.x1 - q.x0) * .3 - w / 2, q.horni ? -1.25 : D, w, 1.25]; });
  return { W, D, byty, jadro: [cx - C / 2, D - H, C, H], chodba: chodba && [...chodba, ch], lodzie, cx, C, H };
}
