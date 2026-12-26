// Poslední slovo nad hotovým světem: vrstvy vznikají zvlášť a o sobě nevědí, takže co se nesnese, ustoupí (auto ve zdi, skříň v podestě, stojan na schodech)
import { AUTA } from './vehicles.js'; import { prunik } from './prunik.js';
const { hypot, sin, cos, abs, max, min, floor } = Math, C = 8, klic = (i, j) => i * 100003 + j;
const VOLNE = 1.45;                                                       // půl šířky podesty u vchodu [m]
class Mriz {
  constructor() { this.G = new Map(); }
  dej(q) { const r = q.l ? hypot(q.l, q.w) / 2 : q.r; for (let i = floor((q.x - r) / C); i <= floor((q.x + r) / C); i++) for (let j = floor((q.z - r) / C); j <= floor((q.z + r) / C); j++) { const k = klic(i, j), a = this.G.get(k); a ? a.push(q) : this.G.set(k, [q]); } }
  * kolem(q) { const r = q.l ? hypot(q.l, q.w) / 2 : q.r, V = new Set(); for (let i = floor((q.x - r) / C); i <= floor((q.x + r) / C); i++) for (let j = floor((q.z - r) / C); j <= floor((q.z + r) / C); j++) for (const b of this.G.get(klic(i, j)) || []) if (!V.has(b)) { V.add(b); yield b; } }
}
/** Prostor, který má zůstat volný: podesta se schody a kus za nimi, přechody pro chodce, nástup na schody. */
function volnyProstor(B) {
  const M = new Mriz(), W = B.world;
  for (const v of B.vchody.L) { if (v.t === 1) continue; const d = (v.t === 2 ? .3 : 1.5) + .31 * max(0, (v.n || 0) - 1) + 1.3, s = sin(v.a), c = cos(v.a); M.dej({ x: v.x + s * d / 2, z: v.z + c * d / 2, a: v.a, l: v.t === 2 ? 1.7 : 2 * VOLNE, w: d, y: v.y - .165 * (v.n || 0), druh: 'dvere' }); }
  for (const e of B.walkers.E) { if (e.ty !== 3 && e.ty !== 1) continue; const p = B.walkers.at(e, 0), r = B.walkers.at(e, e.L), a = Math.atan2(-(r[1] - p[1]), r[0] - p[0]); if (e.ty === 3) M.dej({ x: (p[0] + r[0]) / 2, z: (p[1] + r[1]) / 2, a, l: e.L * .8, w: 2.6, y: W.hAt(e.mx, e.mz), druh: 'prechod' }); else for (const [q, k, s] of [[p, -1, 0], [r, 1, e.L]]) M.dej({ x: q[0] + cos(a) * k * .9, z: q[1] - sin(a) * k * .9, a, l: 2.2, w: 1.6, y: B.walkers.vyska(e, s, q[0], q[1]), druh: 'schody' }); }
  return M;
}
const VYSKA = 1.6;                                                        // o kolik se smí lišit výška, aby šlo o stejné místo [m]
const PRENOSNE = new Set(['kola', 'lavicka', 'kos', 'kontejnery', 'skrin', 'stoly', 'sloupky', 'nabijecky', 'schranky', 'tabule', 'rozcestniky', 'ohniste', 'pitko']);
const KERE_PRYC = [[-103.5, -124.2, 5]];                                  // x, z, r [m]: povrch kreslí dlažbu, rastr hlásí trávu (Krškova 790); příčina ve výrobě povrchu, viz TODO
/** Keře z cest pryč: přístupové cesty a pěšiny vznikly později než zeleň, rastr povrchu o nich neví. */
function kereZCest(B) {
  const V = B.veg, W = B.walkers, BUNKA = 64, KROK = .8; let n = 0; if (!V?.kc || !W?.E) return 0;
  for (const e of W.E) { if (e.ty === 1 || e.ty === 3 || !B.world.inHero(e.mx, e.mz)) continue; const m = max(2, Math.ceil(e.L / KROK));
    for (let i = 0; i <= m; i++) { const p = W.at(e, e.L * i / m), R = e.hw + .9; for (let a = floor((p[0] - R) / BUNKA); a <= floor((p[0] + R) / BUNKA); a++) for (let b = floor((p[1] - R) / BUNKA); b <= floor((p[1] + R) / BUNKA); b++) for (const j of V.kc.get(a * 4096 + b)?.i || []) { const k = V.K[j]; if (k.h < .01) continue; const d = hypot(k.x - p[0], k.z - p[1]); if (d < e.hw + k.r * .35) { k.h = k.r = .002; n++; } } } }
  for (const [x, z, r] of KERE_PRYC) for (const k of V.K) if (k.h > .01 && hypot(k.x - x, k.z - z) < r) { k.h = k.r = .002; n++; }
  return n;
}
/** Upraví svět po načtení všech vrstev. Vrací počty: { auta, predmety, skrine, kere }. */
export function srovnej(B) {
  const K = B.kolize, W = B.world, O = { auta: 0, predmety: 0, skrine: 0 }; if (!K?.P?.size || !B.vchody?.L) return O;
  // 1) skříně u vchodu: vedle podesty, zády ke zdi
  const skr = B.props.I.find(I => I.items.length && I.jm === 'skrin'), V = new Mriz(); for (const v of B.vchody.L) if (v.t === 0 || v.t === 3) V.dej({ x: v.x + sin(v.a) * .7, z: v.z + cos(v.a) * .7, a: v.a, l: 2 * VOLNE + .5, w: 1.9, v });
  if (skr) for (const o of skr.items) for (const { v, ...q } of V.kolem({ x: o.x, z: o.z, r: .3 })) { if (abs(o.y - v.y) > 2.2 || !prunik(q, { x: o.x, z: o.z, r: .3 })) continue; const s = sin(v.a), c = cos(v.a), dx = o.x - v.x, dz = o.z - v.z, bok = (dx * c - dz * s < 0 ? -1 : 1) * (VOLNE + .62), x = v.x + c * bok + s * .24, z = v.z - s * bok + c * .24; K.presun(o, x, z); o.x = x; o.z = z; o.a = v.a; o.y = min(W.hAt(x, z), v.y); O.skrine++; break; }
  // 2) přenosné předměty z přechodů, ze schodů a od dveří pryč
  const volno = volnyProstor(B), pryc = new Set(); for (const L of K.P.values()) for (const q of L) if (q.zdroj && PRENOSNE.has(q.jm) && !pryc.has(q.zdroj)) for (const m of volno.kolem(q)) if (abs((q.y ?? 0) - m.y) < VYSKA && prunik(q, m) > .2 && !(q.jm === 'skrin' && m.druh === 'dvere' && prunik(q, m) < .3)) { pryc.add(q.zdroj); break; }
  if (pryc.size) { for (const I of B.props.I) if (PRENOSNE.has(I.jm)) I.items = I.items.filter(o => !pryc.has(o)); O.predmety = pryc.size; }
  // překážky předmětů, které se nekreslí (vyřazené tady i u vchodů), by zůstaly jako neviditelné zdi
  const zive = new Set(); for (const I of B.props.I) for (const o of I.items) zive.add(o); for (const v of B.vchody.L) zive.add(v); for (const [k, L] of K.P) K.P.set(k, L.filter(q => !q.zdroj || zive.has(q.zdroj)));
  // 3) zaparkovaná auta: ne do zdi, stromu, lampy, kontejneru, jiného auta, před dveře ani na přechod
  const A = new Mriz(), ven = new Set(); for (const c of B.parked.C) {
    const q = { x: c.x, z: c.z, a: c.a, l: (AUTA[c.k]?.L ?? 5.4) - .1, w: 1.74 }; let zle = K.hloubka(q, c.y) > .3 || abs(c.y - W.hAt(c.x, c.z, c.y + .5)) > .3; if (!zle) for (const m of volno.kolem(q)) if (abs(c.y - m.y) < VYSKA && prunik(q, m) > .25) { zle = true; break; } if (!zle) for (const b of A.kolem(q)) if (abs(b.y - c.y) < 1.5 && prunik(q, b) > .22) { zle = true; break; }
    if (zle) ven.add(c); else A.dej({ ...q, y: c.y });
  }
  if (ven.size) { B.parked.C = B.parked.C.filter(c => !ven.has(c)); for (const e of B.parked.G.values()) e.i = e.i.filter(c => !ven.has(c)); O.auta = ven.size; }
  O.kere = kereZCest(B); return O;
}
