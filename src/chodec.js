// Hráč jako skutečný chodec: rychlosti, délka kroku, svahy, výskok a pády podle lidí; ostatní lidé jsou pevné překážky, které po chvíli ustoupí
// Volná chůze 1,34 ± 0,26 m/s (Weidmann 1993), svah podle Toblera (1993), výskok 0,3–0,5 m
const cl = (x, a, b) => Math.max(a, Math.min(b, x));
export const TEMPO = { krci: .95, mireni: 1.1, chuze: 1.65, beh: 4.6 };       // m/s
export const TIHA = 9.81, VYSKOK = 3.2, VYSKOK_DREP = 2.4;                    // m/s², m/s: výskok 0,52 a 0,29 m
export const SCHOD = .42;                                                     // co se dá vykročit bez skoku [m]
export const STRMO = 1.15;                                                    // sklon, na který se už nevyleze (49°)
const TELO = .22;                                                             // poloměr cizího těla [m]

/** Délka kroku [m] při rychlosti v [m/s]: chůze 0,6–0,9 m, běh 1,3–1,7 m. */
export const delkaKroku = v => v < 2.6 ? .42 + .22 * v : .55 + .245 * v;
/** Násobek rychlosti na sklonu s (kladný = do kopce): Tobler; na schodech nejmíň polovina, aby se dalo dojít nahoru. */
export const podleSvahu = s => cl(Math.exp(-3.5 * (Math.abs(s + .05) - .05)), .5, 1.06);

const STOPA = [0, 1, 2, 3, 4, 5, 6, 7].map(i => [Math.cos(i * Math.PI / 4) * .16, Math.sin(i * Math.PI / 4) * .16]);
/** Výška země pod nohama ve výšce y. Noha má délku: do spáry užší než chodidlo (mezi schody a podestou) se nepropadne a z hrany nespadne hned. */
export function podChodidlem(W, x, z, y) { const h = W.hAt(x, z, y); if (y === undefined || h > y - .3) return h; let m = h; for (const [a, b] of STOPA) { const q = W.hAt(x + a, z + b, y); if (q > m && q < y + .12) m = q; } return m; }

/** Voda pod hráčem: { y = hladina, dno, brodi = hloubka [m], plave } nebo null; břeh řeky a rybníka klesá pozvolna, bazén hned. Potoky a kašna mají dno v terénu. */
export function voda(K) {
  const v = K.B.hladina?.(K.p.x, K.p.z); if (!v || v.druh === 2 || v.druh === 4 || K.nohy > v.y + .25 || K.nohy < v.y - v.h - 3) return null;
  const hl = v.druh === 3 ? v.h : Math.min(v.h, .12 + v.kraj * .42); return { y: v.y, dno: v.y - hl, brodi: hl, plave: hl > 1.4, bazen: v.druh === 3 };
}

/** Spád země [m/m] ve směru x a z. Bere menší ze dvou jednostranných rozdílů: hrana, schod ani obrubník tak není svah. */
export function spad(W, x, z, y, d = .3) {
  const h = (a, b) => W.hAt(a, b, y), h0 = h(x, z), m = (a, b) => a * b <= 0 ? 0 : Math.abs(a) < Math.abs(b) ? a : b;
  return [m((h(x + d, z) - h0) / d, (h0 - h(x - d, z)) / d), m((h(x, z + d) - h0) / d, (h0 - h(x, z - d)) / d)];
}

/** Do strmého svahu se nevyleze: odebere z rychlosti díl mířící vzhůru; kdo na něm stojí, sjíždí dolů. Vrací sklon ve směru chůze. */
export function svah(K, dt) {
  const W = K.B.world, [gx, gz] = spad(W, K.p.x, K.p.z, K.nohy), g = Math.hypot(gx, gz), v = Math.hypot(K.v.x, K.v.z); if (g < 1e-3) return 0;
  const nahoru = (K.v.x * gx + K.v.z * gz) / g;
  if (g > STRMO) { if (nahoru > 0) { K.v.x -= nahoru * gx / g; K.v.z -= nahoru * gz / g; } const s = cl((g - STRMO) * 3, 0, 1) * 9 * dt; K.v.x -= gx / g * s; K.v.z -= gz / g * s; }
  return v > .1 ? nahoru * g / v : 0;
}

/** Lidé kolem hráče jako kruhové překážky pro kolize.vytlac; ležícího se dá překročit. */
export function telaKolem(K, R = 4) {
  const o = [], P = K.p; for (const w of K.B.walkers?.A || []) { const dx = w.x - P.x, dz = w.z - P.z; if (dx * dx + dz * dz > R * R || Math.abs(w.y - K.nohy) > 1.3 || w.sr) continue; o.push({ x: w.x, z: w.z, y: w.y, r: w.st === 'sit' ? .3 : TELO, h: w.st === 'sit' ? 1.3 : 1.65, kdo: w }); }
  if (K.B.venceni) o.push(...K.B.venceni.prekazky(P.x, P.z, K.nohy, R)); return o;
}

/** Dotyk s lidmi: kdo do někoho vrazí, ten se zastaví; oslovený se ohlédne, po chvíli tlačení ustoupí o krok. sx, sz = kam hráč míří. */
export function dotyk(K, L, dt, sx, sz) {
  const B = K.B, l = Math.hypot(sx, sz), v = Math.hypot(K.v.x, K.v.z);
  for (const { kdo: w, r } of L) {
    if (!w) continue;                                      // pes nebo kočárek: jen překážka (jejich „w“ je šířka)
    const dx = w.x - K.p.x, dz = w.z - K.p.z, d = Math.hypot(dx, dz) || .01, celem = l > .01 ? (dx * sx + dz * sz) / (d * l) : 0; if (d > r + .42 || celem < .35) { if (w.tlak) w.tlak = Math.max(0, w.tlak - dt); continue; }
    if (K.narazV > 2.6 && !(w.lekl > B.traffic.t)) { w.lekl = B.traffic.t + 3; w.stuj = 1.1; w.kouka = { w: K.p, t: 1.7 }; K.otres = .22; B.zvuk?.naraz(w.x, w.z, 1.2); K.v.x *= .25; K.v.z *= .25; }
    w.tlak = (w.tlak || 0) + dt; if (w.tlak > .45 && !w.ust && !w.stranou && w.st !== 'sit') { w.tlak = 0; ustup(B, w, sx / l, sz / l); }
  }
  K.narazV = v;
}
/** Kam ustoupit: o 0,8 m do té strany, kde je volno, přednostně tam, kam už je vychýlený. */
function ustup(B, w, sx, sz) {
  const P = B.kam.p, k0 = Math.sign((w.x - P.x) * -sz + (w.z - P.z) * sx) || 1;
  for (const [k, m] of [[k0, .85], [-k0, .85], [k0, .55], [-k0, .55]]) { const nx = -sz * k, nz = sx * k, x = w.x + nx * m, z = w.z + nz * m, y = B.world.hAt(x, z, w.y + .3); if (Math.abs(y - w.y) > .35 || !B.kolize.volno(x, z, w.y, .24)) continue; w.ust = { x0: w.x, z0: w.z, x1: x, z1: z, a: w.a, t: 0, zpet: 0 }; return; }
}
/** Krok člověka, který ustoupil: dva kroky stranou, počká, až hráč přejde, a vrátí se (jdoucí rovnou pokračuje). Vrací rychlost. */
export function ustupuje(B, w, dt) {
  const q = w.ust, K = B.kam, cil = q.zpet ? [q.x0, q.z0] : [q.x1, q.z1], dx = cil[0] - w.x, dz = cil[1] - w.z, d = Math.hypot(dx, dz); q.t += dt;
  if (d > .04) { const s = Math.min(d, 1.15 * dt); w.x += dx / d * s; w.z += dz / d * s; w.y = B.world.hAt(w.x, w.z, w.y + .3); return s / dt; }
  if (q.zpet) { w.a = q.a; w.ust = null; return 0; }
  if (q.t > 1.2 && (K?.mode !== 'pesky' || Math.hypot(K.p.x - q.x0, K.p.z - q.z0) > 1.5 || q.t > 9)) { if (w.st === 'walk' || w.st === 'free' || w.st === 'board') w.ust = null; else q.zpet = 1; } return 0;
}
