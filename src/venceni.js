// Kdo jde se psem a kdo s kočárkem: kolik jich v kterou hodinu je, jak pes jde na vodítku, čichá, čeká a sedá si, jak kočárek jede před člověkem
import * as THREE from 'three';
import { KLIP } from './people.js';
import { KLIP as PK } from './psi_pohyb.js';
import { PUDORYS, barvaLatky } from './kocarky.js';
const R = Math.random, cl = (x, a, b) => Math.max(a, Math.min(b, x)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), { sin, cos, hypot, atan2, abs, max, min } = Math;
/* Podíl mezi jdoucími dospělými podle hodiny, odvozený z počtu obyvatel (docs/CHODCI.md): v Hlubočepích 23 461 lidí, v Praze jeden pes na 16 lidí a 2,5 vycházky denně po půl hodině;
   děti do tří let jsou 3 % obyvatel a venku bývají dopoledne a po spaní. V noci jde skoro každý druhý chodec se psem. */
const PSI = [[0, .40], [4, .35], [5.5, .34], [7.5, .17], [9, .12], [12, .09], [15, .11], [17.5, .15], [19.5, .24], [21.5, .33], [24, .40]], KOC = [[0, 0], [6.5, 0], [7.5, .03], [9, .06], [10.5, .075], [12, .05], [13, .025], [14.5, .045], [16.5, .065], [18.5, .04], [20, .01], [21, 0], [24, 0]];
export const podil = (T, h) => { let i = 0; while (i < T.length - 2 && T[i + 1][0] <= h) i++; const [a, p] = T[i], [b, q] = T[i + 1]; return p + (q - p) * cl((h - a) / (b - a), 0, 1); };
const PLEMENA = [.17, .10, .15, .17, .09, .10, .22];                          // labrador, ovčák, jezevčík, teriér, kolie, buldoček, voříšek
export const JMENA = ['labrador', 'německý ovčák', 'jezevčík', 'teriér', 'border kolie', 'francouzský buldoček', 'voříšek'];
const VODITKA = [[.026, .026, .028], [.16, .018, .020], [.020, .040, .12], [.12, .065, .035], [.030, .030, .034]];
export const ODSTUP = .88;                                                  // střed kočárku před člověkem (ruce na madle, src/people.js)
const V0 = new THREE.Vector3(), SP = new THREE.Sphere();
export class Venceni {
  constructor(B) { this.B = B; this.L = []; this.K = []; this.t = 0; this.zapsano = { cichani: 0, stehu: 0, sedu: 0, presunu: 0 }; }
  /** Novému chodci přidá psa nebo kočárek (nebo nic). */
  prirad(w, vynut) {
    const { B } = this, m = B.people.M.lide[w.k]; if (m.kind > 1 || w.base === KLIP.beh || w.base === KLIP.telefonchuze && !vynut) return; const l = B.env.local(), E = B.env.w, e = B.walkers.E[w.e], zle = min(1, E.rain * 1.6 + E.snow * .3), r = R(), pk = podil(KOC, l.h) * (1 - .8 * zle) * (B.walkers.cold() ? .75 : 1) * 1.15, pp = podil(PSI, l.h) * 1.15;
    if (vynut === 'kocarek' || !vynut && r < pk) { if (e && (e.ty === 1 || e.sklon > .22)) return; this.kocarek(w); } else if (vynut === 'pes' || !vynut && r < pk + pp) { const n = R() < .12 ? 2 : 1; for (let i = 0; i < n; i++) this.pes(w, i, n); }
  }
  kocarek(w) { const d = R() < .45 ? 0 : R() < .62 ? 1 : 2, k = { d, w, x: w.x, y: w.y, z: w.z, a: w.a, v: 0, sk: 0, dr: R() * 3, c: barvaLatky(R()), id: -w.id - .5, vud: w }; w.koc = k; w.um = null; w.sc = 1; if (w.base !== KLIP.prochazka) w.base = KLIP.chuze; this.K.push(k); this.usad(k); return k; }
  pes(w, i = 0, n = 1, b) {
    if (b === undefined) { let r = R(); b = 0; while (b < 6 && (r -= PLEMENA[b]) > 0) b++; } const M = this.B.psi.M[b], str = n > 1 ? (i ? 1 : -1) : R() < .5 ? 1 : -1, c = cos(w.a), s = -sin(w.a), f0 = .35 + R() * .75;
    const d = { b, w, n: i, vel: M.H * (.94 + R() * .12), x: w.x + c * f0 - s * str * .5, z: w.z + s * f0 + c * str * .5, y: w.y, a: w.a, v: 0, kl: PK.krok, t: R(), sk: 0, s: R(), po: R() < .42 ? 1 : 0, bo: R(), pk: 0, pr: 0, l: R() < .72 ? 1.5 + R() * .5 : 2.6 + R() * 1.2, str, f0, st: 'jde', T: 0, tc: 3 + R() * 24, ceka: 0, samec: R() < .5, sedne: R() < .5, vo: VODITKA[Math.floor(R() * 5)], fa: R() * 60, zas: 0, id: -w.id - .25 - i * .1, vud: w };
    d.r = max(.12, .20 * d.vel + .035); d.pul = M.L * .36 * d.vel; (w.psi ??= []).push(d); w.um = null; if (w.base === KLIP.svizne) w.base = KLIP.chuze; d.y = this.B.world.hAt(d.x, d.z, w.y + .4); this.L.push(d); return d;
  }
  /** Klip člověka, který drží madlo nebo vodítko. */
  klip(w, c) { const stoj = c === KLIP.klid || c === KLIP.rozhlizi || c === KLIP.telefon || c === KLIP.hovor; return w.koc ? (stoj ? KLIP.kocarekstoj : KLIP.kocarek) : stoj ? KLIP.voditkostoj : KLIP.voditko; }
  /** Tělesa psů a kočárků pro mřížku vyhýbání. */
  * tela() { for (const d of this.L) yield d; for (const k of this.K) yield k; }
  krok(dt) {
    this.t += dt; const P = this.B.cam.position; if (this.L.some(d => d.w.dead)) this.L = this.L.filter(d => !d.w.dead); if (this.K.some(k => k.w.dead)) this.K = this.K.filter(k => !k.w.dead);
    for (const k of this.K) { k.dr += k.w.v * dt; this.usad(k); this.pruchod(k, dt); }
    for (const d of this.L) this.krokPsa(d, dt, (d.x - P.x) ** 2 + (d.z - P.z) ** 2 < 14400);
  }
  usad(k) { const w = k.w, W = this.B.world, c = cos(w.a), s = -sin(w.a); k.a = w.a; k.v = w.v; k.x = w.x + c * ODSTUP; k.z = w.z + s * ODSTUP; const u = (x, z) => { const h = W.hAt(x, z, w.y); return abs(h - w.y) < .55 ? h : w.y; }; /* kde pod kočárkem povrch chybí nebo je o patro jinde, jede ve výšce člověka */ const h1 = u(k.x + c * .33, k.z + s * .33), h2 = u(k.x - c * .25, k.z - s * .25); k.sk = atan2(cl(h1 - h2, -.25, .25), .58); k.y = h2 + (h1 - h2) * .43; }
  // kočárek je širší než člověk: kde by zavadil, tam člověk uhne stranou
  pruchod(k, dt) {
    const { B } = this, w = k.w; if (w.st !== 'walk' || w.v < .1) return; const e = B.walkers.E[w.e], A = B.walkers.V.auta(k.x, k.z), [x, z, nar] = B.kolize.vytlac(k.x + cos(k.a) * .12, k.z - sin(k.a) * .12, .31, k.y, 1, .2, A); if (!nar) return;
    const p = B.walkers.at(e, w.s), dx = x - k.x - cos(k.a) * .12, dz = z - k.z + sin(k.a) * .12, n = cl(-dx * p[3] + dz * p[2], -.9 * dt, .9 * dt); const p2 = e.vp, i = p2 ? cl(Math.round(w.s / e.L * (p2.n - 1)), 0, p2.n - 1) : 0, lo = p2 ? p2.lo[i] : -e.hw, hi = p2 ? p2.hi[i] : e.hw; w.lat = cl(w.lat + n, min(lo, w.lat), max(hi, w.lat)); w.tl = cl(w.tl + n * 1.5, lo, hi);
  }
  /** Nejbližší strom, lampa nebo sloupek, ke kterému pes dosáhne. */
  znacka(d) {
    const { K } = this.B.kolize, w = d.w, i = Math.floor(d.x / 8), j = Math.floor(d.z / 8); let n = null, nd = 2.4; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const o of K.get((i + a + 4096) * 8192 + j + b + 4096) || []) { if (o.r > .6 || o === d.byl) continue; const D = hypot(o.x - d.x, o.z - d.z); if (D < nd && hypot(o.x - w.x, o.z - w.z) < d.l + .5 && abs((o.y ?? this.B.world.hAt(o.x, o.z, d.y + .5)) - d.y) < .6) { nd = D; n = o; } } return n;
  }
  krokPsa(d, dt, bliz) {
    const { B } = this, w = d.w, W = B.world, M = B.psi.M[d.b], e = w.st === 'walk' && B.walkers.E[w.e], hx = cos(w.a), hz = -sin(w.a), stoji = w.v < .12, T = this.t + d.fa; d.ceka = stoji ? d.ceka + dt : 0; let gx, gz, ux = hx * w.v, uz = hz * w.v, natoc = null;
    // kdy začne čichat: v průměru jednou za 22 s na 3,2 s, tedy 12 % času jako u psů na vodítku (Westgarth a kol. 2010)
    if (d.st === 'jde' && !w.sr && !w.uh) { d.tc -= dt; if (d.tc < 0 && e && e.ty !== 3 && !w.wx && !stoji) { d.tc = 8 + R() * 28; const o = this.znacka(d); if (o) { d.st = 'kcili'; d.cil = o; d.byl = o; d.T = 3.5; } else { d.st = 'cichajde'; d.T = 2 + R() * 3; if (R() < .4) w.stuj = max(w.stuj || 0, d.T + .3); } } if (stoji && d.ceka > 2.4 && d.sedne && d.v < .05 && e?.ty !== 3) { d.st = 'sedi'; this.zapsano.sedu++; } }
    if (d.st === 'sedi' && !stoji) d.st = 'jde'; if ((w.sr || w.uh) && d.st !== 'jde') d.st = 'jde';
    if (d.st === 'kcili' || d.st === 'cicha' || d.st === 'keznacce' || d.st === 'noha') {
      const o = d.cil; d.T -= dt; ux = uz = 0; if (d.st === 'kcili' || d.st === 'cicha') { const D = hypot(o.x - d.x, o.z - d.z) || 1, q = [(o.x - d.x) / D, (o.z - d.z) / D], k = o.r + .04 + (M.klouby.loket[0] + .30) * d.vel; gx = o.x - q[0] * k; gz = o.z - q[1] * k; natoc = atan2(-q[1], q[0]); }
      else { gx = d.zx; gz = d.zz; natoc = d.za; } w.stuj = max(w.stuj || 0, .5);
      if (d.st === 'kcili' && (hypot(gx - d.x, gz - d.z) < .14 && abs(wrap(natoc - d.a)) < .5 || d.T < 0)) { d.st = 'cicha'; d.T = 1.4 + R() * 2.4; this.zapsano.cichani++; }
      else if (d.st === 'cicha' && d.T < 0) { if (d.samec && R() < .55) { /* bokem ke kmeni, pravou zadní nohou k němu */ const b = d.a + Math.PI / 2, c = cos(b), s = sin(b), q = o.r + .30 * d.vel, h = .34 * d.vel; d.za = b; d.zx = o.x - s * q + c * h; d.zz = o.z - c * q - s * h; d.st = 'keznacce'; d.T = 2.2; } else d.st = 'jde'; }
      else if (d.st === 'keznacce' && (hypot(gx - d.x, gz - d.z) < .10 && abs(wrap(natoc - d.a)) < .35 || d.T < 0)) { d.st = d.T < 0 ? 'jde' : 'noha'; d.T = 1.8 + R(); if (d.st === 'noha') this.zapsano.stehu++; } else if (d.st === 'noha' && d.T < 0) d.st = 'jde';
      if (hypot(o.x - w.x, o.z - w.z) > d.l + 1.4) d.st = 'jde';
    } else {
      // místo vedle člověka nebo před ním; na konci cesty a u vozovky jde u nohy
      if (d.st === 'cichajde' && (d.T -= dt) < 0) d.st = 'jde'; let f = d.f0 + .32 * sin(T * .23) + .18 * sin(T * .61 + 2), s = d.str * (.56 + .16 * sin(T * .31 + 4)); if (e) { const zb = w.d ? w.s : e.L - w.s; if (zb < 2.4) f = min(f, .15); if (e.hw < .75 && f > 0) { s *= .45; f = max(f, .85); } } if (stoji || !e) { f = min(f, .05); s = d.str * .52; }
      if ((d.tk = (d.tk ?? 0) - dt) < 0) { d.tk = .4; const vz = (k, F) => W.vozovka(w.x + hx * F - hz * k, w.z + hz * F + hx * k); d.vyh = !W.vozovka(w.x, w.z) && vz(s, max(f, .2)); if (d.vyh && !vz(-s, max(f, .2))) { d.str *= -1; s *= -1; d.vyh = false; } }
      if (d.vyh) { s *= .3; f = max(.7, f); if (stoji) f = -.55; } gx = w.x + hx * f - hz * s; gz = w.z + hz * f + hx * s; if (stoji) natoc = w.kouka ? atan2(w.z - (w.kouka.w?.z ?? w.z), (w.kouka.w?.x ?? w.x) - w.x) : w.a; if (d.st === 'sedi') { gx = d.x; gz = d.z; natoc = null; }
    }
    // rychlost: s člověkem a k místu; otáčí se nejvýš 3,6 rad/s a do protisměru nepoběží
    const ex = gx - d.x, ez = gz - d.z, D = hypot(ex, ez), k = D < .07 && !ux && !uz ? 0 : 1.7; let vx = ux + ex * k, vz = uz + ez * k, v = hypot(vx, vz); if (v < .10) v = 0; let om = 0, a0 = d.a; if (v) { const da = wrap(atan2(-vz, vx) - d.a); om = cl(da * 6, -3.6, 3.6); v = min(v, d.st === 'cichajde' ? 1.3 : 3.4) * max(.12, cos(cl(da, -1.45, 1.45))); } else if (natoc !== null) { const da = wrap(natoc - d.a); if (abs(da) > .06) om = cl(da * 3, -2.2, 2.2); }
    d.v += cl(v - d.v, -5 * dt, 3.4 * dt); if (d.v < .03 && !v) d.v = 0; d.a = wrap(d.a + om * dt); d.x += cos(d.a) * d.v * dt; d.z -= sin(d.a) * d.v * dt;
    // vodítko ho nepustí dál
    const rx = w.x + hx * .22 - hz * .25, rz = w.z + hz * .22 + hx * .25, kx = d.x + cos(d.a) * d.pul * .8, kz = d.z - sin(d.a) * d.pul * .8, dl = hypot(kx - rx, kz - rz), moc = dl - d.l; if (moc > 0) { const p = min(moc, (1.6 + moc * 3) * dt) / dl; d.x -= (kx - rx) * p; d.z -= (kz - rz) * p; }
    // zdi, auta, lidé
    if (bliz) {
      const V = B.walkers.V, A = V.auta(d.x, d.z); for (const o of V.kolem(d.x, d.z)) { if (o === d) continue; if (o.d !== undefined && o.c) { const q = PUDORYS[o.d], c = cos(o.a), s = -sin(o.a); A.push({ x: o.x + c * q.x, y: o.y, z: o.z + s * q.x, a: o.a, l: q.l, w: q.w, h: q.h }); } else A.push({ x: o.x, y: o.y, z: o.z, r: o.r ?? (o === w ? .20 : .26), h: 1 }); }
      const c = cos(d.a), s = -sin(d.a); let [x, z] = B.kolize.vytlac(d.x, d.z, d.r, d.y, max(.45, d.vel), .24, A); const [fx, fz] = B.kolize.vytlac(x + c * d.pul, z + s * d.pul, d.r * .8, d.y, max(.45, d.vel), .24, A); x = fx - c * d.pul; z = fz - s * d.pul; const po = hypot(x - d.x, z - d.z); d.x = x; d.z = z; d.zas = po > .4 * dt && dl > d.l + .25 ? d.zas + dt : max(0, d.zas - dt * .5);
      if (d.zas > 1.5 || dl > d.l + 1.2) { d.zas = 0; d.x = w.x - hx * .6; d.z = w.z - hz * .6; d.a = w.a; this.zapsano.presunu++; }                    // zeď mezi psem a člověkem: vrátí se za něj
    } else if (dl > d.l + 1) { d.x = w.x + hx * .4 - hz * d.str * .5; d.z = w.z + hz * .4 + hx * d.str * .5; }
    const c = cos(d.a), s = -sin(d.a), u = (x, z) => { const h = W.hAt(x, z, max(d.y, w.y - .6) + .2); return abs(h - w.y) < 1.3 ? h : w.y; }, h1 = u(d.x + c * d.pul, d.z + s * d.pul), h2 = u(d.x - c * d.pul, d.z - s * d.pul), sk = atan2(cl(h1 - h2, -.5, .5), 2 * d.pul); d.sk += (sk - d.sk) * min(1, dt * 9); d.y += (cl((h1 + h2) / 2, w.y - 2, w.y + 2) - d.y) * min(1, dt * 14);
    // klip podle rychlosti; otáčení na místě přešlapuje
    const vk = max(d.v, abs(om) * .26), kk = M.kk * (d.kl === PK.klus ? .90 : 1.06); let kl = vk > .10 ? (d.st === 'cichajde' && vk < 1 ? PK.cichakrok : vk > kk ? PK.klus : PK.krok) : d.st === 'cicha' || d.st === 'cichajde' ? PK.cicha : d.st === 'noha' ? PK.noha : d.st === 'sedi' ? PK.sed : PK.stoj; if (d.st === 'kcili' && hypot(ex, ez) < .5) kl = vk > .10 ? PK.cichakrok : PK.cicha;
    if (kl !== d.kl && (d.drzi = (d.drzi ?? 0) + dt) > .09) { d.pr = B.psi.radky(d)[0]; d.pk = 1; if (!(kl <= 2 && kl > 0 && d.kl <= 2 && d.kl > 0)) d.t = kl === PK.krok || kl === PK.klus ? .1 : 0; d.kl = kl; d.drzi = 0; } else if (kl === d.kl) d.drzi = 0; if (d.pk > 0) d.pk = max(0, d.pk - dt / .26);
    const q = M.K[d.kl], ch = d.kl === PK.krok || d.kl === PK.klus || d.kl === PK.cichakrok; d.t += ch ? vk * dt / (q.d * d.vel) : dt / q.d; d.om = wrap(d.a - a0) / dt;
  }
  draw(P, K) {
    const { B } = this, fr = B.frustum, c = [0, 0, 0]; if (!P.add) return; for (const k of this.K) K.add(k);
    for (const d of this.L) { const vis = !fr || fr.intersectsSphere(SP.set(V0.set(d.x, d.y + d.vel * .6, d.z), d.vel * 1.4)); P.add(d, vis); const w = d.w; if (!vis || w.sr || w.koc || hypot(d.x - P.cam.x, d.z - P.cam.z) > 80) continue; const h = B.people.kdeRuka(w.k, w.x, w.y, w.z, w.a, w.cl ?? KLIP.voditkostoj, w.t, w.sc); P.uchyt(d, c); P.voditko(h[0], h[1], h[2], c, d.l, min(d.y, w.y), d.vo); }
  }
  /** Překážky pro hráče: pes jako dva kruhy, kočárek jako obdélník. */
  prekazky(x, z, y, r = 4) {
    const o = []; for (const d of this.L) if (abs(d.x - x) < r && abs(d.z - z) < r && abs(d.y - y) < 1.2) for (const k of [-.7, .7]) o.push({ x: d.x + cos(d.a) * d.pul * k, z: d.z - sin(d.a) * d.pul * k, y: d.y, r: d.r * .85, h: max(.55, d.vel * 1.2) });
    for (const k of this.K) if (abs(k.x - x) < r && abs(k.z - z) < r && abs(k.y - y) < 1.2) { const q = PUDORYS[k.d]; o.push({ x: k.x + cos(k.a) * q.x, z: k.z - sin(k.a) * q.x, y: k.y, a: k.a, l: q.l, w: q.w, h: q.h }); } return o;
  }
}
