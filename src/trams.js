// Tramvaje: jízdní řád PID na skutečných kolejích. Vůz jede podle řádu; když má něco před sebou, zabrzdí a zpoždění cestou dohání (rozestupy.js).
import { Rozestupy, DW, PREDEM, SMYCKY, KROK } from './rozestupy.js';
const SM = t => t * t * (3 - 2 * t);
export const hsh = (a, b = 0) => { let x = Math.imul(a ^ 0x9e3779b9, 0x85ebca6b) ^ Math.imul(b + 77, 0xc2b2ae35); x ^= x >>> 15; x = Math.imul(x, 0x2c1b3c6d); return ((x ^ x >>> 13) >>> 0) / 4294967296; };

/** Jízda mezi zastávkami za čas T: rozjezd, výběh, brzda. Vrací [dráha, rychlost]. */
export function run(D, T, t, a = 1.05) {
  if (t <= 0) return [0, 0];
  if (t >= T) return [D, 0];
  const q = T * T - 4 * D / a;
  if (q <= 0) { const u = t / T; return [D * SM(u), D / T * 6 * u * (1 - u)]; }
  const v = a / 2 * (T - Math.sqrt(q)), ta = v / a;
  if (t < ta) return [a * t * t / 2, a * t];
  if (t > T - ta) { const r = T - t; return [D - a * r * r / 2, a * r]; }
  return [v * (t - ta / 2), v];
}
/** Druh dne v jízdním řádu: pracovní, sobota, neděle a svátek. */
export const DEN = d => { const m = d.m + 1, x = m * 100 + d.d; if ([101, 501, 508, 705, 706, 928, 1028, 1117, 1224, 1225, 1226].includes(x)) return 'ne'; return d.dow === 0 ? 'ne' : d.dow === 6 ? 'so' : 'prac'; };

const VMAX = 16.4;                                                        // 59 km/h; kdo by podle řádu musel rychleji, raději se zpozdí
const VYJEZD = 30;                                                        // kolik sekund předem vůz vyjíždí z odstavné koleje k zastávce

export class Trams {
  constructor(B) {
    this.B = B; const P = this.P = B.props.paths, W = B.world; this.T = B.props.T;
    this.next = {}; this.prev = {};
    for (const S of SMYCKY) {
      S.kol = S.kol.filter(k => P[k]);
      this.prev[S.na] = S.kol[0]; this.next[S.z] = S.kol[0];
      for (const k of S.kol) {
        const L = P[k], p = P[S.z], q = P[S.na], e = p.x.length - 1; this.next[k] = S.na; this.prev[k] = S.z;
        L.x = [p.x[e], ...L.x, q.x[0]]; L.z = [p.z[e], ...L.z, q.z[0]]; L.y = [p.y[e], ...L.y, q.y[0]]; L.t = '.' + L.t + '.'; L.s = [0];
        for (let i = 1; i < L.x.length; i++) L.s.push(L.s[i - 1] + Math.hypot(L.x[i] - L.x[i - 1], L.z[i] - L.z[i - 1]));
        L.L = L.s[L.s.length - 1];
      }
    }
    for (const k in P) { const p = P[k]; p.yr = p.y.map((y, i) => y + (W.inHero(p.x[i], p.z[i]) ? .16 : .32)); }
    this.list = []; this.sm = new Map(); this.zp = new Map();              // vozy ve smyčkách a zpoždění spojů
    this.roz = new Rozestupy(this);
    this.day = {}; for (const d in this.T.jr) this.day[d] = this.prep(this.T.jr[d]);
  }
  /** Spáruje příjezdy a odjezdy na konečných a každému vozu přidělí odstavnou kolej. */
  prep(J) {
    const tr = J.map(([l, p, t0, o, h], id) => ({ id, l, p, t0, o, t1: t0 + o[o.length - 1], h })), LP = [];
    const vuz = t => { t.kind ??= hsh(t.id, 5); t.car ??= 9100 + Math.floor(hsh(t.id, 9) * 250); };
    for (const S of SMYCKY) {
      const dep = tr.filter(t => t.p === S.na).sort((x, y) => x.t0 - y.t0), used = new Set(), L = [];
      for (const t of tr.filter(t => t.p === S.z).sort((x, y) => x.t1 - y.t1)) {
        const d = dep.find(d => !used.has(d.id) && d.l === t.l && d.t0 >= t.t1 + 90);
        if (!d || d.t0 - t.t1 >= 3600) continue;
        used.add(d.id); vuz(t); d.kind = t.kind; d.car = t.car;
        const p = { id: 100000 + t.id, z: t.id, na: d.id, l: t.l, S, ta: t.t1 + DW + 4, td: d.t0 - PREDEM, h: d.h, kind: t.kind, car: t.car };
        t.lp = d.lp = p; L.push(p);
      }
      this.odstav(S, L.sort((a, b) => a.ta - b.ta)); LP.push(...L);
    }
    tr.forEach(vuz); return { tr, LP: LP.sort((a, b) => a.ta - b.ta) };
  }
  // vůz patří na kolej, ze které všichni před ním odjedou dřív než on; volné koleje se střídají podle linky
  odstav(S, L) {
    const n = S.kol.length, ob = S.kol.map(() => []), misto = S.kol.map(k => Math.max(1, Math.floor((this.roz.cista[k][1] - this.roz.cista[k][0]) / KROK)));
    for (const p of L) {
      const V = ob.map((o, j) => ({ j, o: o.filter(q => q.td > p.ta) })), ok = V.filter(v => v.o.length < misto[v.j] && v.o.every(q => q.td < p.td)), rad = j => (j + Number(p.l)) % n;
      const c = (ok.length ? ok : V).sort((a, b) => a.o.length - b.o.length || rad(a.j) - rad(b.j))[0];
      ob[c.j] = [...c.o, p]; p.p = S.kol[c.j];
    }
  }
  /** Bod koleje k na staničení s; před začátkem a za koncem pokračuje navazující kolej. */
  at(k, s) {
    const p = this.P[k];
    if (s < 0) { const q = this.prev[k]; return q ? this.at(q, this.P[q].L + s) : null; }
    if (s > p.L) { const q = this.next[k]; return q ? this.at(q, s - p.L) : null; }
    let a = 0, b = p.s.length - 1; while (b - a > 1) { const m = (a + b) >> 1; p.s[m] <= s ? a = m : b = m; }
    const t = (s - p.s[a]) / Math.max(1e-6, p.s[b] - p.s[a]);
    return { x: p.x[a] + (p.x[b] - p.x[a]) * t, y: p.yr[a] + (p.yr[b] - p.yr[a]) * t, z: p.z[a] + (p.z[b] - p.z[a]) * t, t: p.t[a] };
  }
  /** Úsek ze zastávky i do další: odkud, kolik metrů, čas do odjezdu z ní a z toho jízda. `ps` = o kolik metrů dřív vůz v zastávce zastavil, protože vpředu stál jiný. */
  usek(t, i, ps) {
    const p = this.P[t.p], o = t.o, a = p.stops[i] - (ps?.[i] || 0), D = p.stops[i + 1] - (ps?.[i + 1] || 0) - a, span = o[i + 1] - o[i];
    const stani = i === o.length - 2 ? 0 : Math.max(Math.min(8, span * .3), Math.min(DW, span * .42, span - D / VMAX - VMAX / 1.05)); return { a, D, span, T: span - stani };
  }
  /** Kde je spoj v čase `now` svých hodin. */
  state(t, now, ps) {
    const p = this.P[t.p], o = t.o, n = o.length, rel = now - t.t0, base = { trip: t, k: t.p, open: 0, dwell: false };
    if (rel < 0) return { ...base, s: p.stops[0], v: 0, i: 0, open: rel > -30 && rel < -4 ? 1 : 0, dwell: true, nx: 0, stoji: -rel };
    let i = 0; while (i < n - 1 && o[i + 1] <= rel) i++;
    if (i >= n - 1) return { ...base, s: Math.min(p.stops[n - 1] - (ps?.[n - 1] || 0), p.L), v: 0, i: n - 1, dwell: true, open: rel - o[n - 1] < DW - 6 ? 1 : 0, nx: n - 1 };
    const { a, D, span, T } = this.usek(t, i, ps), r = rel - o[i], [q, v] = run(D, T, r), dl = r >= T;
    return { ...base, s: Math.min(a + q, p.L), v, i, nx: i + 1, dwell: dl, open: dl && r - T > 1.5 && span - r > (span - T < 12 ? 2 : 4) ? 1 : 0, stoji: dl ? span - r : 0 };
  }
  update(dt) {
    const l = this.B.env.local(), sec = l.h * 3600, yd = new Date(Date.UTC(l.y, l.m, l.d - 1)), skok = Math.abs(sec - (this.ls ?? -1e9)) > 30; this.ls = sec;
    if (skok) { this.zp.clear(); this.sm.clear(); }
    const L = this.list = [], dny = [[this.day[DEN(l)], sec, 0], [this.day[DEN({ m: yd.getUTCMonth(), d: yd.getUTCDate(), dow: yd.getUTCDay() })], sec + 86400, 5e5]];
    for (const [S, now, off] of dny) {
      this.smycky(S, now, off, dt, skok);
      for (const t of S.tr) {
        if (now < t.t0 - PREDEM) continue;
        const id = t.id + off, z = this.zp.get(id), te = z ? now - z.d : now;
        if (te > t.t1 + DW + 4) { if (z && (!t.lp || this.sm.has(t.lp.id + off))) this.zp.delete(id); continue; }
        if (te < t.t0 - PREDEM || this.ceka(t, off, now)) continue;
        const v = this.state(t, te, z?.ps); v.id = id; v.now = now; v.V = v.v; if (z) { v.v *= z.r; v.zp = z.d; v.brk = z.brzdi; } L.push(v);
      }
    }
    for (const v of L) { v.old = v.trip.kind > .74; v.us = this.roz.useky(v); }
    if (skok) this.roz.rozestav();
    this.roz.krok(dt);
    for (const v of this.list) { const a = this.at(v.k, v.s - 5), b = this.at(v.k, v.s - 7.5); if (a && b) { v.pos = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, z: (a.z + b.z) / 2 }; v.a = Math.atan2(-(a.z - b.z), a.x - b.x); } }
    return this.list;
  }
  // odjezd z konečné smí začít, až jeho vůz dojel ze smyčky k zastávce (nebo když se teprve opozdil na příjezdu)
  ceka(t, off, now) {
    const p = t.lp; if (!p || p.na !== t.id) return false;
    const s = this.sm.get(p.id + off); return s ? !s.konec : now - (this.zp.get(p.z + off)?.d || 0) <= p.ta;
  }
  /** Vozy ve smyčkách: z příjezdové zastávky na odstavnou kolej, posun ve frontě a přistavení k odjezdu. */
  smycky(S, now, off, dt, skok) {
    const A = [];
    for (const p of S.LP) {
      const id = p.id + off; if (now <= p.ta) continue; if (now > p.td + 1800) { this.sm.delete(id); continue; }
      let q = this.sm.get(id); if (q?.konec) continue;
      if (skok && now >= p.td) { this.sm.set(id, { konec: true }); continue; }                   // po skoku v čase: tenhle už odjel
      if (!q) { const z = this.zp.get(p.z + off), ps = z?.ps ? Math.max(0, ...Object.values(z.ps)) : 0; if (now <= p.ta + (z?.d || 0)) continue; this.sm.set(id, q = { s: skok && now - p.ta > 8 ? null : -ps, v: 0 }); }
      A.push([p, q, id]);
    }
    for (const [p, q, id] of A) {
      const P = this.P[p.p], [od, doo] = this.roz.cista[p.p], pred = A.filter(([r]) => r.p === p.p && r.td < p.td).length, jede = p.td - now < VYJEZD && !pred;
      const cil = jede ? P.L + Math.min(0, this.P[p.S.na].stops[0]) : Math.max(od + 32, doo - pred * KROK); if (q.s === null) q.s = cil;
      const d = Math.max(0, cil - q.s), vm = Math.min(5, Math.sqrt(1.6 * d) + (d > .05 ? .12 : 0), q.max ?? 99); q.v = Math.min(vm, q.v + .9 * dt); q.s = Math.min(cil, q.s + q.v * dt);
      if (jede && now >= p.td && d < .4) { q.konec = true; if (now - p.td > .5) this.zp.set(p.na + off, { d: now - p.td, r: 1 }); }
      else this.list.push({ trip: p, k: p.p, s: q.s, v: d > .05 ? q.v : 0, V: q.v, dwell: d < .1, open: 0, i: 0, nx: 0, id, now, loop: true, sm: q });
    }
  }
  // sekce vozu: [typ, vzdálenost středu od čela, půl rozteče podvozků, otočení, délka]
  parts(v) { return v.old ? [['told', 6.95, 3.2, 0, 13.9], ['told', 21.75, 3.2, 0, 13.9]] : [['tcab', 5.3, 3.4, 0, 10.6], ['tmid', 15.42, 2.6, 0, 9], ['tcab2', 25.54, 3.4, 0, 10.6]]; }
  draw(F) {
    const P = F.P, plno = this.load();
    for (const v of this.list) {
      const c = this.at(v.k, v.s - 15); if (!c) continue;
      const uv = this.skryt === v.id; if ((c.x - P.x) ** 2 + (c.z - P.z) ** 2 > 1900 * 1900) continue;
      const load = v.loop ? 0 : v.trip.l > 90 ? .15 : plno, dily = [], led = F.led.radek(String(v.trip.l ?? ''), this.T.cile[v.trip.h] || '');
      this.parts(v).forEach(([k, f, b, r], i) => {
        const a = this.at(v.k, v.s - f + b), q = this.at(v.k, v.s - f - b); if (!a || !q) return;
        if (a.t === 'T' && q.t === 'T' && P.y > a.y + 7) return;
        const dx = a.x - q.x, dz = a.z - q.z, ang = Math.atan2(-dz, dx), h = Math.hypot(dx, dz), x = (a.x + q.x) / 2, y = (a.y + q.y) / 2, z = (a.z + q.z) / 2, pt = Math.atan2(a.y - q.y, h);
        if (uv) { dily.push([k, i, x, y, z, ang, pt, { lide: v.trip.car || i + 1, load }]); return; }
        F.add(k, x, y, z, ang + (r ? Math.PI : 0), [led, F.led.N, 1], (i === 0 ? 1 : 2) + (v.brk && i ? 2 : 0), r ? -pt : pt, hsh(v.id, i), load, true, v.open * (r ? -1 : 1));
      });
      if (uv && dily.length) this.B.interier.tramvaj(v, dily);
    }
  }
  // příští zastávka, další a konečná
  jmena(v) { const p = this.P[v.k], N = p.names, i = v.dwell && v.open > .1 ? v.i : (v.nx ?? v.i + 1), n = Math.min(N.length, v.trip.o.length); return [N[Math.min(i, n - 1)] || '', i + 1 < n ? N[i + 1] : '', N[n - 1] || '']; }
  load() { const h = this.B.env.local().h, f = (c, w) => Math.exp(-(((h - c) / w) ** 2)); return .12 + .75 * f(7.4, 1.3) + .62 * f(16.2, 2.3) + .30 * f(12, 3); }
  /** Blíží se k bodu dráhy některá tramvaj nebo na něm stojí? (úrovňové přejezdy a přechody) */
  near(k, s) {
    if (k[0] === 'V') return this.B.vlaky.near(k, s);
    for (const v of this.list) for (const u of v.us || []) {
      if (u.k !== k) continue; const d = s - u.b; if (d < u.a - u.b - 3) continue;
      if (d < 3 || u.celo && d < Math.max(22, v.v * 5.5) && (v.v > .4 || d < 6 && !v.dwell)) return true;
    }
    return false;
  }
}
