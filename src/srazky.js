// Srážky: auta, autobusy, tramvaje a vlaky jsou pevné skříně s dveřmi. Řidič člověka v cestě vidí, zareaguje a brzdí; koho nestihne, toho srazí –
// hráče i chodce. Bez krve: sražený upadne, chvíli leží a vstane. Vypnout jde v nastavení, pevné zůstanou vozy i pak.
const cl = (x, a, b) => Math.max(a, Math.min(b, x)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));

/** Dveře pro cestující: vzdálenost středu od čela vozu a šířka [m]; všechny jsou na pravé straně. */
export const DVERE = {
  nova: [[6.2, 1.35], [9.2, 1.35], [13.02, 1.35], [17.82, 1.35], [21.64, 1.35], [24.64, 1.35]],
  stara: [[2.3, 1.25], [6.95, 1.25], [11.6, 1.25], [17.1, 1.25], [21.75, 1.25], [26.4, 1.25]],
  bus: [[1, 1.15], [5.65, 1.25], [9.9, 1.25]],
};
export const dvere = v => v.bus ? DVERE.bus : v.old ? DVERE.stara : DVERE.nova;
const CLOVEK = .32, POSTAVA = 1.7;                                        // poloměr a výška člověka [m]
const REAKCE = { auto: .75, bus: .75, tram: 1 };                          // než řidič šlápne na brzdu [s]; na přechodu člověka čeká, tam stačí 0,3 s
const JMENO = { auto: ['Srazilo tě auto', 'jelo'], bus: ['Srazil tě autobus', 'jel'], tram: ['Srazila tě tramvaj', 'jela'], vlak: ['Srazil tě vlak', 'jel'] };

export class Srazky {
  constructor(B) { this.B = B; this.blizko = []; this.kolem = []; this.cile = []; this.zap = true; this.min = new Map(); this.stoj = new Map(); this.zima = 1; this.nehody = 0; this.uhyby = 0; }

  // --- skříně vozů -------------------------------------------------------------------------------------------------------------------------------
  /** Skříně jedoucích i stojících vozů do vzdálenosti R od bodu: { druh, id, ref, x, y, z, a, l, w, h, v, f } (f = vzdálenost středu od čela). */
  vozy(x, z, R) {
    const { traffic: T, trams: M, vlaky: V } = this.B, o = [], dej = (druh, ref, a, q, f, l, w, h, v) => { if (!a || !q) return; const cx = (a.x + q.x) / 2, cz = (a.z + q.z) / 2; if ((cx - x) ** 2 + (cz - z) ** 2 > (R + l) ** 2) return; o.push({ druh, id: druh + ref.id + '/' + f, ref, x: cx, y: (a.y + q.y) / 2, z: cz, a: Math.atan2(-(a.z - q.z), a.x - q.x), l, w, h, v, f }); };
    for (const c of T.cars) { const p = c.p; if (p && Math.abs(p.x - x) > R + 40) continue; T.poloha(c); if ((c.p.x - x) ** 2 + (c.p.z - z) ** 2 < (R + 6) ** 2) o.push({ druh: c.bus ? 'bus' : 'auto', id: 'a' + c.id, ref: c, x: c.p.x, y: c.p.y, z: c.p.z, a: c.a, l: c.len, w: c.bus ? 2.55 : c.k === 'van' ? 2.0 : 1.84, h: c.bus ? 3.1 : c.k === 'van' ? 2.4 : 1.48, v: c.v, f: c.len / 2 }); }
    for (const v of M.list) {
      if (v.pos && Math.abs(v.pos.x - x) > R + 60) continue;
      for (const [, f, b, , l] of M.parts(v)) dej('tram', v, M.at(v.k, v.s - f + b), M.at(v.k, v.s - f - b), f, l + (v.old ? 0 : .35), 2.48, 3.4, v.v);
      if (v.old) dej('tram', v, M.at(v.k, v.s - 13.8), M.at(v.k, v.s - 14.9), 14.35, 1.2, 1.1, 1.6, v.v);        // spřáhlo: mezi vozy se neprojde
    }
    for (const v of V?.list || []) for (const [, f, b] of V.dily(v)) dej('vlak', v, V.at(v.sp.k, v.s - f + b), V.at(v.sp.k, v.s - f - b), f, 2 * b + 6.5, 2.9, 4.3, v.v);
    return o;
  }
  /** Otevřené dveře, do kterých člověk právě vchází: { box, u } (u = vzdálenost dveří od čela). */
  vchazi(x, z, y, vx, vz) {
    for (const o of this.blizko) {
      if ((o.druh !== 'tram' && o.druh !== 'bus') || !o.ref.open || o.v > .3 || Math.abs(o.y - y) > 1.2) continue;
      const c = Math.cos(o.a), s = Math.sin(o.a), dx = x - o.x, dz = z - o.z, u = o.f - (dx * c - dz * s), b = dx * s + dz * c, k = vx * s + vz * c;
      if (b < o.w / 2 - .5 || b > o.w / 2 + CLOVEK + .1 || k > -.25) continue;
      const d = dvere(o.ref).find(d => Math.abs(u - d[0]) < d[1] / 2 - .1 && Math.abs(d[0] - o.f) < o.l / 2); if (d) return { box: o, u: d[0] };
    }
    return null;
  }
  /** Místo venku přede dveřmi u metrů od čela: { u, x, y, z, a = směr vozu, nx, nz = směr ven }. */
  uDveri(v, u) {
    const M = this.B.trams; let p, a;
    if (v.bus) { this.B.traffic.poloha(v); const c = Math.cos(v.a), s = Math.sin(v.a), m = v.len / 2 - u; a = v.a; p = { x: v.p.x + c * m, y: v.p.y, z: v.p.z - s * m }; }
    else { const q = M.at(v.k, v.s - u + .5), r = M.at(v.k, v.s - u - .5); if (!q || !r) return null; a = Math.atan2(-(q.z - r.z), q.x - r.x); p = { x: (q.x + r.x) / 2, y: (q.y + r.y) / 2, z: (q.z + r.z) / 2 }; }
    const nx = Math.sin(a), nz = Math.cos(a); return { u, a, nx, nz, x: p.x + nx * 1.74, y: p.y, z: p.z + nz * 1.74 };
  }
  nejblizsiDvere(v, x, z) { let n = null; for (const [u] of dvere(v)) { const q = this.uDveri(v, u); if (!q) continue; q.d = Math.hypot(q.x - x, q.z - z); if (!n || q.d < n.d) n = q; } return n; }

  // --- kdo stojí v cestě ---------------------------------------------------------------------------------------------------------------------------
  // lidé, které musí řidiči vidět: hráč, ležící a uskakující chodci
  lide() {
    const { kam: K, walkers: W } = this.B, o = []; if (K?.mode === 'pesky' && !K.dash) o.push({ x: K.p.x, y: K.nohy, z: K.p.z, hrac: true, prechod: this.naPrechodu(K.p.x, K.p.z), lezi: !!K.pad });
    for (const w of W.A) if (w.sr || w.uh || w.nac || w.vdraze > this.B.traffic.t) o.push({ x: w.x, y: w.y, z: w.z, w, lezi: !!w.sr }); return o;
  }
  naPrechodu(x, z) { for (const c of this.B.traffic.cross) { const dx = x - c.x, dz = z - c.z; if (dx * dx + dz * dz > 100) continue; if (Math.abs(dx * c.dx + dz * c.dz) < 2.6 && Math.abs(dx * -c.dz + dz * c.dx) < c.w / 2 + 1.6) return c; } return null; }
  /** Volná dráha auta k člověku v cestě [m]; dokud řidič nezareaguje, vrací nekonečno. */
  predAutem(c, dt) {
    if (!this.cile.length) return 1e4; const T = this.B.traffic, p = c.p; if (!p) return 1e4;
    const dos = c.v * c.v / 9 + c.v * 1.5 + 7, sir = (c.bus ? 1.3 : c.k === 'van' ? 1 : .92) + CLOVEK + .22; let nej = 1e4, kdo = null;
    for (const q of this.cile) {
      if (Math.abs(q.x - p.x) > dos + 8 || Math.abs(q.z - p.z) > dos + 8 || Math.abs(q.y - p.y) > 4) continue;
      let bd = 9, bs = 0; for (let ds = .4; ds < dos; ds += 1.2) { T.vpred(c, ds, Q); const d = Math.hypot(Q[0] - q.x, Q[2] - q.z); if (d < bd) { bd = d; bs = ds; } }
      if (bd < sir + .35 && Math.abs(Q[1] - q.y) < 6 && bs < nej) { nej = bs; kdo = q; }
    }
    if (!kdo) { c.vi = null; return 1e4; }
    if (!c.vi || c.vi.kdo !== (kdo.w || 'hrac')) c.vi = { kdo: kdo.w || 'hrac', t: 0, d0: nej, v0: c.v }; c.vi.t += dt;
    if (c.vi.t < (kdo.prechod || kdo.lezi ? .3 : REAKCE.auto)) return 1e4;
    c.vi.stoji = (c.vi.stoji || 0) + (c.v < .5 ? dt : 0); return Math.max(.05, nej - 1.1);
  }
  /** Člověk nebo auto na koleji před tramvají: { d, kdo, vidi } nebo null. */
  predTramvaji(v, dt) {
    const M = this.B.trams, a = M.at(v.k, v.s), dos = Math.min(190, v.v * v.v / 2.2 + v.v * 2 + 14); if (!a) return null; let nej = 1e4, kdo = null;
    const L = this.cile.filter(q => Math.hypot(q.x - a.x, q.z - a.z) < dos + 4 && Math.abs(q.y - a.y) < 6);
    for (const c of this.B.traffic.cars) if (c.p && c.v < 3 && Math.abs(c.p.x - a.x) < dos && Math.abs(c.p.z - a.z) < dos) for (const m of [-.38, 0, .38]) L.push({ x: c.p.x + Math.cos(c.a) * c.len * m, y: c.p.y, z: c.p.z - Math.sin(c.a) * c.len * m, auto: c });
    if (this.stoj.get(v.id) > M.ls) return { d: 2.5, kdo: 'nehoda', vidi: true };
    if (!L.length) { this.min.delete(v.id); return null; }
    for (let ds = .5; ds < dos; ds += 1.5) { const p = M.at(v.k, v.s + ds); if (!p) break; for (const q of L) if (Math.abs(p.y - q.y) < 2 && (p.x - q.x) ** 2 + (p.z - q.z) ** 2 < (q.auto ? 2.1 : 1.24 + CLOVEK + .3) ** 2 && ds < nej) { nej = ds; kdo = q; } if (kdo) break; }
    if (!kdo) { this.min.delete(v.id); return null; }
    let m = this.min.get(v.id); if (!m) this.min.set(v.id, m = { t: 0, d0: nej, zv: 0 }); m.t += dt; m.zv -= dt;
    if (m.zv < 0) { m.zv = 1.7; this.B.zvuk?.bell(a.x, a.z); }
    return { d: nej, kdo: kdo.auto || kdo.w || 'hrac', vidi: m.t > (kdo.lezi || kdo.auto ? .4 : REAKCE.tram) };
  }

  // --- krok ----------------------------------------------------------------------------------------------------------------------------------------
  krok(dt, vdt) {
    const B = this.B, K = B.kam, P = K?.p || B.cam.position; this.zima = 1 - .3 * cl(B.env.wet ?? 0, 0, 1) - .4 * cl(B.env.snowC ?? 0, 0, 1);
    const O = this.kolem = this.vozy(P.x, P.z, 210), rychle = vdt > dt * 1.5; this.blizko = O.filter(o => (o.x - P.x) ** 2 + (o.z - P.z) ** 2 < (26 + o.l / 2) ** 2);
    if (vdt > 0 && vdt <= .5) this.chodci(O, vdt);
    if (K?.mode === 'pesky' && !K.dash) { this.lideKolem(dt); if (vdt > 0 && !rychle && !K.pad) this.hrac(dt); const c = this.naPrechodu(P.x, P.z); if (c) c.busy = Math.max(c.busy, B.traffic.t + .35); }
    this.cile = this.lide(); this.pos = O.length ? new Map(this.blizko.map(o => [o.id, [o.x, o.z, o.a]])) : new Map(); this.phr = K ? [K.p.x, K.p.z] : null;
    for (const o of this.blizko) { const c = o.ref; if ((o.druh === 'auto' || o.druh === 'bus') && c.vi?.stoji > (c.troubil ? 7 : 2.4)) { c.vi.stoji = 0; c.troubil = true; B.zvuk?.troubeni(o.x, o.z, c.bus); } if (c.vi && c.ac < -4.5 && !c.skripal) { c.skripal = true; B.zvuk?.brzdy(o.x, o.z); } else if (c.v < .3) c.skripal = false; }
  }
  /** Místo v souřadnicích skříně: u dopředu, b doprava. */
  mistne(o, x, z) { const c = Math.cos(o.a), s = Math.sin(o.a), dx = x - o.x, dz = z - o.z; return [dx * c - dz * s, dx * s + dz * c]; }
  // srazil některý vůz hráče?
  hrac(dt) {
    const { B } = this, K = B.kam, x = K.p.x, z = K.p.z, y = K.nohy;
    for (const o of this.blizko) {
      if (o.v < 1.2 || o.y + o.h < y + .4 || o.y > y + POSTAVA) continue; const [u, b] = this.mistne(o, x, z), hu = o.l / 2 + CLOVEK, hb = o.w / 2 + CLOVEK; if (Math.abs(u) > hu || Math.abs(b) > hb) continue;
      const q = this.pos?.get(o.id), p = this.phr; let cel = u > 0 && hu - u < o.v * dt * 1.5 + .35; if (q && p) { const [u0, b0] = this.mistne({ x: q[0], z: q[1], a: q[2] }, p[0], p[1]); cel = u0 > hu - .06 || (Math.abs(b0) <= hb && u0 > o.l / 2 - .2); }
      const kryti = hb - Math.abs(b), smer = [Math.cos(o.a), -Math.sin(o.a)], bok = [Math.sin(o.a), Math.cos(o.a)], vn = o.v - (K.v.x * smer[0] + K.v.z * smer[1]);
      if (!this.zap) continue;
      if (cel && kryti > .15 && vn > 1.8) { this.srazHrace(o, vn, smer, bok, b); return; }
      if (o.v > 4 && !(this.skr > 0)) { this.skr = 4; K.v.x += bok[0] * Math.sign(b) * 2.6; K.v.z += bok[1] * Math.sign(b) * 2.6; K.otres = .35; B.zvuk?.naraz(o.x, o.z, 2); B.ui?.msg({ auto: 'Auto tě škrtlo.', bus: 'Autobus tě škrtl.', tram: 'Tramvaj tě škrtla. Ustup od hrany.', vlak: 'Vlak tě škrtl.' }[o.druh], null, null, 2600); }
    }
    this.skr = Math.max(0, (this.skr || 0) - dt);
  }
  srazHrace(o, v, smer, bok, b) {
    const { B } = this, K = B.kam, kmh = Math.round(v * 3.6), tezke = v > 4.6, c = o.ref, [veta, slov] = JMENO[o.druh], m = o.druh === 'tram' ? this.min.get(c.id) : c.vi, r = o.druh === 'tram' ? REAKCE.tram : REAKCE.auto;
    let dov = ''; if (m && tezke) { const v0 = Math.max(m.v0 ?? v, v), dr = v0 * r + v0 * v0 / (2 * (o.druh === 'tram' ? 2.8 : 7.5 * this.zima)); dov = m.d0 < dr - 1 ? ` Řidič tě uviděl na ${Math.max(1, Math.round(m.d0))} m, na zastavení potřebuje ${Math.round(dr)} m.` : ''; }
    if (o.druh === 'tram' && tezke && !dov) dov = ' Tramvaj má přednost i na přechodu.'; if (o.druh === 'vlak') dov = ' Vlak brzdí stovky metrů.';
    if (o.druh === 'tram') this.stoj.set(c.id, B.trams.ls + 9); else if (o.druh !== 'vlak') c.nehoda = B.traffic.t + 9;
    K.srazen({ v, smer, bok, str: Math.sign(b) || 1, tezke }); B.zvuk?.naraz(K.p.x, K.p.z, v); this.nehody++;
    B.ui?.msg(tezke ? `${veta}, ${slov} ${kmh} km/h.${dov}` : `${veta} naštěstí jen pomalu, ${kmh} km/h.`, null, null, tezke ? 7000 : 3000);
  }
  // chodci kolem hráče nejsou duchové: odstrčí se navzájem, jdoucí uhne víc
  lideKolem(dt) {
    const { B } = this, K = B.kam, P = K.p; if (K.pad) return;
    for (const w of B.walkers.A) { const dx = P.x - w.x, dz = P.z - w.z, d2 = dx * dx + dz * dz; if (d2 > .36 || Math.abs(w.y - K.nohy) > 1.2 || w.sr) continue; const d = Math.sqrt(d2) || .01, p = (.6 - d) * Math.min(1, dt * 14), n = [dx / d, dz / d], uh = w.st === 'walk' || w.st === 'free' ? .65 : 0; w.x -= n[0] * p * uh; w.z -= n[1] * p * uh; if (w.st === 'walk') w.tl = (w.tl || 0) + (n[0] * Math.sin(w.a) + n[1] * Math.cos(w.a) > 0 ? -1 : 1) * p * (w.d ? -1 : 1); K.odstrc(n[0] * p * (1 - uh), n[1] * p * (1 - uh)); }
  }
  /** Kde bude skříň za 0,4–4 s, když pojede dál stejně rychle: [čas, x, z, cos, sin] po skutečné dráze, tedy i do zatáčky. */
  vyhled(o) {
    const { traffic: T, trams: M, vlaky: V } = this.B, O = [], r = o.ref; let p = [o.x, o.z];
    for (let t = .4; t < 4.1; t += .4) {
      const ds = o.v * t; let x, z; if (o.druh === 'auto' || o.druh === 'bus') { T.vpred(r, ds - r.len / 2, Q); x = Q[0]; z = Q[2]; } else { const q = o.druh === 'tram' ? M.at(r.k, r.s + ds - o.f) : V.at(r.sp.k, r.s + ds - o.f); if (!q) break; x = q.x; z = q.z; }
      const dx = x - p[0], dz = z - p[1], l = Math.hypot(dx, dz); O.push(l > .05 ? [t, x, z, dx / l, -dz / l] : [t, x, z, Math.cos(o.a), Math.sin(o.a)]); p = [x, z];
    }
    return O;
  }
  // chodec se před vozem zastaví, pospíší si, ustoupí ke kraji, nebo uskočí; koho vůz přece zasáhne, ten upadne
  chodci(O, dt) {
    const { B } = this, A = B.walkers.A, now = B.traffic.t;
    for (const o of O) {
      if (o.v < 1) continue; const c = Math.cos(o.a), s = Math.sin(o.a), hu = o.l / 2, hb = o.w / 2, R = o.v * 4 + hu + 4; let D = null;
      for (const w of A) {
        const dx = w.x - o.x, dz = w.z - o.z; if (dx * dx + dz * dz > R * R || w.sr || Math.abs(w.y - o.y) > 1.6) continue;
        const u = dx * c - dz * s, b = dx * s + dz * c, k = Math.sign(b) || 1, ab = Math.abs(b);
        if (Math.abs(u) < hu + .15 && ab < hb + .15) { // dotyk: čelem srazí, bokem jen odstrčí
          if (u > hu - .5 - o.v * dt * 1.5 && ab < hb && this.zap && o.v > 1.8 && !w.koc) this.srazChodce(w, o, [c, -s], [s, c], b); else { const p = hb + .22 - ab; w.x += s * k * p; w.z += c * k * p; w.stuj = .4; } continue;
        }
        if (w.uh) continue; const vx = Math.cos(w.a) * (w.v || 0), vz = -Math.sin(w.a) * (w.v || 0);
        // kdy se s vozem potká, když jde dál rychlostí n-krát větší, a kdy, když zůstane stát
        const stret = n => { for (const [t, x, z, e, f] of D) { const px = w.x + vx * n * t - x, pz = w.z + vz * n * t - z; if (Math.abs(px * e - pz * f) < hu + .5 && Math.abs(px * f + pz * e) < hb + .42) return [t, f, e, Math.sign(px * f + pz * e) || 1, hb + .42 - Math.abs(px * f + pz * e)]; } return null; };
        D ??= this.vyhled(o); const ja = stret(0), dal = w.v > .2 ? stret(1) : ja; if (!ja) { if (dal) w.stuj = .35; continue; }
        w.vdraze = now + .5; if (!dal) continue; const [t, bx, bz, m, o_] = ja; if (t < 1.1) this.uskoc(w, [bx, bz], m, o_); else if (w.v > .2 && !stret(1.8)) w.spech = .5; else w.stranou = { t: 1.5, x: bx * m, z: bz * m };
      }
    }
  }
  uskoc(w, bok, k, o) { w.uh = { t: cl((o + .35) / 3.4, .2, .7), x: bok[0] * k, z: bok[1] * k }; this.uhyby++; }
  srazChodce(w, o, smer, bok, b) {
    const t = o.v > 4.6 ? 7 + 5 * w.seed : 2.5; w.sr = { t: 0, lezi: t, v: Math.min(o.v, 15), x: smer[0], z: smer[1], bok: (Math.sign(b) || 1) * .25, bx: bok[0], bz: bok[1], y0: w.y, zad: Math.cos(wrap(w.a - o.a)) < 0 }; w.a = w.sr.zad ? wrap(o.a + Math.PI) : o.a; w.uh = null; this.nehody++;
    if (o.druh === 'tram') this.stoj.set(o.ref.id, this.B.trams.ls + t + 3); else if (o.druh !== 'vlak') o.ref.nehoda = this.B.traffic.t + t + 3;
    this.B.zvuk?.naraz(w.x, w.z, o.v * .7); for (const q of this.B.walkers.A) if (q !== w && q.st === 'walk' && !q.sr && (q.x - w.x) ** 2 + (q.z - w.z) ** 2 < 260 && !q.kouka) q.kouka = { w, t: t + 1 + 2 * q.seed };
  }
  /** Nejbližší bezpečné místo na chodníku: mimo vozovku i trať. */
  bezpeci(x, z) {
    const { walkers: W, traffic: T, trams: M, world, kam } = this.B; let n = null, nd = 1e9;
    for (const e of W.E) { if (e.ty === 3 || e.L < 1 || Math.hypot(e.mx - x, e.mz - z) > 90 + e.L) continue; for (let s = 1; s < e.L; s += 3) { const p = W.at(e, s), d = Math.hypot(p[0] - x, p[1] - z); if (d > nd || d < 1.5 || !world.inHero(p[0], p[1])) continue; if (T.lanes.some(l => l && Math.abs(l.X[0] - p[0]) < l.L + 8 && Math.abs(l.Z[0] - p[1]) < l.L + 8 && naCare(l, p[0], p[1], 2.4)) || this.B.props.onTrack(p[0], p[1], 3) || M.near && !this.B.kolize.volno(p[0], p[1], world.hAt(p[0], p[1]))) continue; nd = d; n = [p[0], p[1], Math.atan2(-p[3], p[2])]; } }
    return n || [...kam.free(x, z), kam.yaw];
  }
}
const Q = [0, 0, 0], naCare = (l, x, z, r) => { for (let i = 0; i < l.n - 1; i++) { const dx = l.X[i + 1] - l.X[i], dz = l.Z[i + 1] - l.Z[i], t = cl(((x - l.X[i]) * dx + (z - l.Z[i]) * dz) / (dx * dx + dz * dz || 1), 0, 1); if (Math.hypot(l.X[i] + dx * t - x, l.Z[i] + dz * t - z) < r) return true; } return false; };
