// Stav prostředí: čas, počasí a z nich odvozené osvětlení
import * as THREE from 'three';
import { astro, transmit, pragueOffset } from './sky.js';
const mix = (a, b, t) => a + (b - a) * t, cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), ss = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); };
// druhy počasí: cov oblačnost, over zatažení, vis dohlednost km, mie zákal, cir řasy vysoko, rain, snow, wind m/s, base/top základna a vrchol mraků, dark
export const POCASI = {
  jasno: { cov: .0, over: 0, vis: 46, mie: 10, cir: .55, rain: 0, snow: 0, wind: 2.2, base: 1700, top: 2300, dark: 0, dens: .8 },
  polojasno: { cov: .40, over: .0, vis: 38, mie: 13, cir: .42, rain: 0, snow: 0, wind: 4, base: 1300, top: 2050, dark: .05, dens: 1 },
  oblacno: { cov: .74, over: .32, vis: 28, mie: 26, cir: .3, rain: 0, snow: 0, wind: 5, base: 1050, top: 2000, dark: .3, dens: 1.15 },
  zatazeno: { cov: .96, over: .86, vis: 26, mie: 20, rain: 0, snow: 0, wind: 4, base: 900, top: 1900, dark: .28, dens: 1.2 },
  dest: { cov: .98, over: .92, vis: 7, mie: 2.6, rain: .62, snow: 0, wind: 6, base: 700, top: 2300, dark: .72, dens: 1.4 },
  podesti: { cov: .58, over: .12, vis: 40, mie: 11, cir: .25, rain: 0, snow: 0, wind: 3.4, base: 950, top: 2000, dark: .22, dens: 1.15, mokro: .8 },      // vyčištěný vzduch, mokrá země a kaluže, slunce mezi mraky
  bourka: { cov: 1, over: .97, vis: 4.2, mie: 3, rain: 1, snow: 0, wind: 12, base: 650, top: 4200, dark: 1, dens: 1.7, storm: 1 },
  mlha: { cov: .5, over: .72, vis: .26, mie: 2.4, rain: 0, snow: 0, wind: .8, base: 900, top: 1700, dark: .1, dens: 1, fogH: .028 },
  snih: { cov: .97, over: .88, vis: 2.6, mie: 2, rain: 0, snow: .75, wind: 3.5, base: 700, top: 2000, dark: .25, dens: 1.2 },
};
// osvětlení od oblohy podle výšky slunce [°, log10]: nad 5° spojitý vzorec, za soumraku padá desetkrát za 2,5° (600 lx při západu, 3,6 lx při −6°); mezi oběma kompromis, ať obloha u obzoru není vypálená
const SOUMRAK = [[-12, -6.3], [-10, -5.5], [-8, -4.6], [-6, -3.64], [-5, -3.2], [-4, -2.74], [-3, -2.36], [-2, -2.02], [-1, -1.7], [0, -1.42], [2, -.96], [5, -.60]];
function oblohaE(v) {
  const a = 1.9 * Math.pow(Math.max(0, Math.sin(cl((v / 57.2958 + .11) / 1.68, 0, 1) * Math.PI / 2)), 1.15); if (v >= 5) return a; if (v <= -12) return 0;
  let i = 0; while (SOUMRAK[i + 1][0] < v) i++; const [x0, y0] = SOUMRAK[i], [x1, y1] = SOUMRAK[i + 1], b = 10 ** (y0 + (y1 - y0) * (v - x0) / (x1 - x0));
  return Math.pow(Math.max(a, b), .45) * Math.pow(b, .55);
}
export class Env {
  constructor(U) { this.U = U; this.ms = Date.UTC(2026, 5, 18, 15, 40); this.w = { ...POCASI.polojasno }; this.name = 'polojasno'; this.target = this.w; this.wet = 0; this.snowC = 0; this.exp = null; this.flash = 0; this.nextFlash = 9; this.fogT = 0; this.season = null; this.dir = 1.9; }
  set(name, now) { this.name = name; this.target = POCASI[name]; if (now) { this.w = { ...this.target }; this.wet = this.target.rain > 0 ? 1 : this.target.mokro || 0; if (this.target.mokro) this.pud = .85; this.snowC = this.target.snow > 0 ? .85 : 0; } }
  local() { const d = new Date(this.ms), o = pragueOffset(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), d.getUTCHours()), l = new Date(this.ms + o * 3600000); return { y: l.getUTCFullYear(), m: l.getUTCMonth(), d: l.getUTCDate(), h: l.getUTCHours() + l.getUTCMinutes() / 60 + l.getUTCSeconds() / 3600 + l.getUTCMilliseconds() / 3.6e6, dow: l.getUTCDay(), off: o }; }
  setLocal(y, m, d, h) { const o = pragueOffset(y, m, d, h | 0); this.ms = Date.UTC(y, m, d) + (h - o) * 3600000; }
  seasonAuto() { const l = this.local(), t = l.m + l.d / 30.5; return t < 2.2 ? 3 : t < 3.75 ? 3 + (t - 2.2) / 1.55 : t < 4.6 ? 0 : t < 5.4 ? (t - 4.6) / .8 : t < 8.7 ? 1 : t < 10 ? 1 + Math.pow((t - 8.7) / 1.3, 1.5) : t < 10.35 ? 2 : t < 11.2 ? 2 + (t - 10.35) / .85 : 3; }
  update(dt, vdt, cam) {
    const U = this.U, w = this.w, T = this.target, k = 1 - Math.exp(-vdt / 7); for (const p in T) if (typeof T[p] === 'number') w[p] = mix(w[p] ?? T[p], T[p], k); for (const p in w) if (!(p in T)) w[p] = mix(w[p], p === 'fogH' ? .0016 : 0, k);
    const A = this.A = astro(this.ms), s = A.sun, L = this.local(); const t0 = transmit(s.y, .32, w.mie), sunVis = ss(-.012, .02, s.y);
    const mok = Math.max(w.rain, w.mokro || 0), wetT = mok > .05 ? 1 : 0, dry = (s.y > .1 ? 1 / 420 : 1 / 1500) * (1 - w.over * .7); this.wet = cl(this.wet + vdt * (w.rain > .05 ? w.rain / 40 : wetT ? (mok - this.wet) / 60 : -dry)); this.snowC = cl(this.snowC + vdt * (w.snow > .05 ? w.snow / 110 : (this.season3 ? -1 / 9000 : -1 / 240))); this.pud = cl((this.pud ?? 0) + vdt * (w.rain > .05 ? w.rain / 70 : mok > .05 ? (.8 - this.pud) / 40 : -dry * .7)); if (this.forcePud !== undefined) this.pud = this.forcePud;
    // přímé světlo prochází oblačností
    const direct = Math.pow(1 - w.over, 2.2) * (1 - .0 * w.cov), day = ss(-.10, .12, s.y); this.sunTrue = [t0[0], t0[1], t0[2]].map(v => v * 20 * sunVis);
    const se = Math.max(0, s.y), skyI = oblohaE(Math.asin(cl(s.y, -1, 1)) * 57.2958) * (1 + w.over * .1), moonE = A.moon.y > 0 ? 6e-5 * Math.pow(A.phase, 1.6) * ss(0, .25, A.moon.y) * (1 - w.over) : 0;
    const Ec = this.sunTrue[1] * se + skyI * 3, Eo = Ec * mix(.40, .13, w.dark), Eh = mix(this.sunTrue[1] * se * direct + skyI * 3, Eo, w.over); this.ovc = [.965, 1, 1.065].map(v => v * Eo * 1.4 / Math.PI); const nightL = 3.6e-4 * (1 + .55 * this.snowC), avg = Eh * .17 / Math.PI + nightL + moonE * .1; const tl = Math.log10(avg), key = mix(.045, .185, ss(-3.7, -.9, tl)) * mix(1, .84, w.over); let e = key / avg; this.exp = this.exp === null || this.jump ? e : Math.exp(mix(Math.log(this.exp), Math.log(e), 1 - Math.exp(-dt * 1.6))); this.jump = false; const E = this.exp;
    this.night = 1 - ss(-.09, .035, s.y - w.over * .02 - w.dark * .035);
    // noc: když slunce zapadne, svítí měsíc
    const wb = mix(.12, .38, ss(.05, .40, s.y));          // vyvážení bílé: fotoaparát teplou barvu slunce zčásti vyrovná, u obzoru ji nechá
    let L0 = s, C = this.sunTrue.map(v => v * direct * (this.sunTrue[1] > 0 ? Math.pow(this.sunTrue[1] / Math.max(v, 1e-9), wb) : 1)); this.flash = Math.max(0, this.flash - dt * (3 + 9 * Math.random())); if (w.storm > .5) { this.nextFlash -= vdt; if (this.nextFlash < 0) { this.flash = .6 + Math.random() * .8; this.flash2 = .12; this.nextFlash = 5 + Math.random() * 16; this.onFlash?.(700 + Math.random() * 4200); } } if (this.flash2 > 0 && (this.flash2 -= dt) <= 0 && Math.random() < .7) this.flash = Math.max(this.flash, .9);
    if (s.y < -.02 && moonE > 0) { L0 = A.moon; const m = transmit(A.moon.y, .32, w.mie); C = [m[0] * .95, m[1] * .97, m[2]].map(v => v * moonE * 3.2 * ss(-.02, -.08, s.y)); }
    U.uSun.value.copy(L0).normalize(); U.uSunCol.value.set(C[0] * E, C[1] * E, C[2] * E); U.uSunTrue.value.copy(s); const glow = 2.6e-4 * (1 + 1.6 * w.over + (w.fogH > .01 ? 1.2 : 0));
    this.skyIn = { cir: (w.cir || 0) * (1 - w.over), ovc: this.ovc, astro: A, night: this.night, exp: E, mie: w.mie, cov: w.cov, over: w.over, dark: w.dark, dens: w.dens, base: w.base, top: w.top, moonE: moonE * 4, glow, gndL: [1.06, 1, .86].map((c, i) => c * (mix(this.sunTrue[i] * se * direct + skyI * 1.4, Eo, w.over) + moonE) * .155 / Math.PI * E), cloudL: [1, 1, 1.02].map((c, i) => c * (this.sunTrue[i] * (.25 + .75 * se) * .17 + skyI * .22) * E) }; this.cloudSun = transmit(Math.max(s.y, -.02), 2, w.mie).map(v => v * 20 * ss(-.045, .0, s.y) * E * (1 - .55 * w.over)); if (s.y < -.04 && moonE > 0) this.cloudSun = C.map(v => v * E * .22);
    const beta = 4.6 / (w.vis * 1000); U.uFogD.value = beta; U.uFogH.value = w.fogH > .005 ? w.fogH : .0016; U.uFogY.value = w.fogH > .005 ? 8 : 20; const g = (Eh * .11 / Math.PI * (1 - .35 * w.dark) + glow * 1.6) * E; U.uFogCol.value.set(g * .94, g * .98, g * 1.05);
    U.uExp.value = E; U.uSkyK.value = mix(1, 2.05, ss(-.04, .22, s.y));      // jas viditelné oblohy vůči zemi podle uličních fotek (poměr obloha : asfalt 1,8)
    U.uAmbK.value = 1 + (1 - w.over) * mix(.30, .05, ss(.1, .8, s.y)) * ss(-.1, .02, s.y); U.uNight.value = this.night; U.uWet.value = this.wet; U.uPud.value = this.pud; U.uSnow.value = this.snowC; U.uSeason.value = this.season ?? this.seasonAuto(); U.uLampK.value = this.lamps() * E * .0165; U.uFlash.value = this.flash * .06 * E * (this.night > .5 ? .02 : 1); U.uHour.value = L.h; U.uCloudSh.value = w.cov > .1 ? cl((w.cov - .1) * 2.2) * (1 - w.over) * .82 : 0;
    // ranní inverze: za jasna a bezvětří se v údolí Vltavy a Prokopského potoka drží mlha, nejvíc na podzim; jak slunce vystoupá, rozpustí se
    const obd = U.uSeason.value, inv = (L.h < 12 ? ss(-.30, -.05, s.y) * (1 - ss(.12, .40, s.y)) : 0) * (obd > 1.4 && obd < 3 ? 1 : obd >= 3 || obd < .6 ? .75 : .4) * (1 - w.over) * Math.max(0, 1 - 3 * w.rain - 3 * w.snow) * (w.fogH > .005 ? 0 : 1); U.uMlz.value.set(this.mlhaVyp ? 0 : .045 * inv, -98 + 26 * inv, 5, (U.uTime.value % 36000) * .0009);
    const wd = this.dir; U.uWind.value.set(Math.cos(wd) * w.wind, Math.sin(wd) * w.wind); U.uCloudOff.value.x -= Math.cos(wd) * (w.wind * 1.3 + 3) * vdt; U.uCloudOff.value.y -= Math.sin(wd) * (w.wind * 1.3 + 3) * vdt; U.uTime.value += Math.min(vdt, dt * 1.6); U.uLit.value = this.occupancy(L.h, L.dow) ; return this;
  }
  lamps() { return ss(.35, .62, this.night); }
  occupancy(h, dow) { const P = [[0, .16], [1, .07], [2, .04], [4, .035], [5, .10], [6, .30], [7, .42], [8, .30], [10, .22], [15, .30], [17, .52], [19, .66], [21, .64], [22, .50], [23, .30], [24, .16]]; let i = 0; while (P[i + 1][0] < h) i++; const [a, b] = [P[i], P[i + 1]], t = (h - a[0]) / (b[0] - a[0]); return a[1] + (b[1] - a[1]) * t + (dow % 6 === 0 && h < 2 ? .06 : 0); }
}
