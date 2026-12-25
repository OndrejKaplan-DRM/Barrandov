// Technická mapa Barrandova: spuštění, postupné načítání vrstev, smyčka kreslení jen při změně
import * as THREE from 'three';
import * as A from '../assets.js';
import { DEL, SIR, X0, Z0, balik, soucet, texty, vysky } from './data.js';
import { Sberac, Vrstvy, latka, uniformy } from './cary.js';
import { Teren } from './teren.js';
import { Domy } from './domy.js';
import { Kamera } from './kamera.js';
import { Popisky } from './popisky.js';
import { Znaky } from './znaky.js';
import { Vnitrek } from './vnitrek.js';
import { koty } from './koty.js';
import { Rozklad } from './rozklad.js';
import * as T_ from './texty.js';

function vPolygonu(o, x, z) { const P = o[18]; let a = 0, b = 0, px = 0, pz = 0, v = false; const n = P.length / 2, X = new Array(n), Z = new Array(n); for (let i = 0; i < n; i++) { a += P[i * 2]; b += P[i * 2 + 1]; X[i] = X0 + a / 10; Z[i] = Z0 + b / 10; } px = X[n - 1]; pz = Z[n - 1]; for (let i = 0; i < n; i++) { if ((Z[i] > z) !== (pz > z) && x < (px - X[i]) * (z - Z[i]) / (pz - Z[i]) + X[i]) v = !v; px = X[i]; pz = Z[i]; } return v; }

export class Struktura {
  constructor(el) {
    this.el = el; const r = this.r = new THREE.WebGLRenderer({ canvas: el, antialias: true, powerPreference: 'high-performance', stencil: false }); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.sortObjects = true; r.setClearColor(0xfcfcfa, 1);
    this.U = uniformy(); this.sc = new THREE.Scene(); this.sc.matrixWorldAutoUpdate = false; this.site = []; this.fr = new THREE.Frustum(); this.VP = new THREE.Matrix4(); this.rozl = 1; this.zivo = true; this.zmena = true;
  }
  async nacti(hlas = () => {}) {
    await A.initWorkers(this.r, 1); const T = this.T = await texty('vykres_texty.bin'); this.vr = new Vrstvy(T.vrstvy); this.U.tVr.value = this.vr.tex; hlas('teren'); this.V = await vysky(); this.kam = new Kamera(this.V, this.el); this.ter = new Teren(this.U, this.V, this.sc); this.velikost(); await this.ter.tridy(); this.zmena = true;
    this.MC = latka(this.U, { NAZEMI: 1 }); this.ME = latka(this.U); this.MD = latka(this.U, { DUM: 1 }); this.MG = latka(this.U, { POD: 1 });
    hlas('mapa'); this.mapa(await balik('vykres_mapa.bin'));
    hlas('domy'); this.domy = new Domy(this.U, this.V, this.sc, await balik('vykres_domy.bin'), this.vr.id); Object.assign(this.domy, { vr: this.vr, MD: this.MD }); this.domy.hrany(); this.domy.patra(); this.site.push(...this.domy.site); this.zmena = true;
    hlas('stavby'); const sb = await balik('vykres_stavby.bin'); this.stavby(sb);
    hlas('popisky'); const P = this.pop = new Popisky(this.U, this.sc, this.vr); await P.nacti(T.pismo); T_.mapa(P, T, this.V); T_.ulice(P, T, this.V); const [R, vch, obj] = await Promise.all([texty('vykres_registr.bin'), A.json('vchody.json'), A.json('objekty.json')]); this.R = R; this.vch = vch; this.obj = obj; this.zast = sb.u.zastavky; T_.domy(P, R, this.V, vch.v); T_.zastavky(P, sb.u.zastavky, obj.busstop, this.V); this.vni = new Vnitrek(this); this.site.push(...this.vni.postav()); const Z = this.znaky = new Znaky(this.U, this.V, this.sc, this.vr, await balik('vykres_body.bin')); this.K = await texty('vykres_koty.bin'); this.site.push(...koty(this, this.K, (...a) => Z.znacka(...a)), ...P.hotovo()); this.zmena = true;
    hlas('znaky'); Z.stromy(); Z.site_(this.MG); this.site.push(...Z.site); this.zmena = true;
    const [st, pa] = await Promise.all([A.raw('strechy.webp'), A.raw('vykres_parc.webp')]); { const n = st.w * st.h, d = new Uint8Array(n); for (let i = 0; i < n; i++) d[i] = st.d[i * 4]; this.str = { w: st.w, h: st.h, d }; const e = new Uint16Array(pa.w * pa.h); for (let i = 0; i < e.length; i++) e[i] = pa.d[i * 4] | pa.d[i * 4 + 1] << 8; this.par = { w: pa.w, h: pa.h, d: e }; this.ter.parcely(this.par); }
    hlas('hotovo'); return this;
  }
  /** Čáry na zemi: výšky ze sítě terénu, dlouhé úsečky se dělí tam, kde by se do terénu zabořily. */
  mapa(B) {
    const V = this.V, S = [new Sberac(), new Sberac()], x = soucet(B.x), z = soucet(B.z), sez = this.vr.sez; let q = 0;
    const deli = (s, a, b, ya, c, d, yb, l, j, e, h) => { const L = Math.hypot(c - a, d - b); if (h < 5 && L > 2.5) { const m = (a + c) / 2, n = (b + d) / 2, y = V.at(m, n) + .02; if (L > 24 || Math.abs(y - (ya + yb) / 2) > .05) { deli(s, a, b, ya, m, n, y, l, j, e, h + 1); deli(s, m, n, y, c, d, yb, l, j, e + L * 5, h + 1); return; } } s.usecka(a, ya, b, c, yb, d, l, j, e & 65535); };
    for (let i = 0; i < B.n.length; i++) {
      const l = B.druh[i], j = B.jist[i] & 3 | (B.jist[i] & 128 ? 4 : 0), s = S[sez[l].dal >= 1.5 ? 0 : 1], n = B.n[i]; let a = X0 + x[q] * .1, b = Z0 + z[q] * .1, ya = V.at(a, b) + .02, e = 0;
      for (let k = 1; k < n; k++) { const c = X0 + x[q + k] * .1, d = Z0 + z[q + k] * .1, yb = V.at(c, d) + .02; deli(s, a, b, ya, c, d, yb, l, j, e, 0); e += Math.hypot(c - a, d - b) * 10; a = c; b = d; ya = yb; } q += n;
    }
    this.site.push(...S[0].hotovo(this.sc, this.MC, 30, 4), ...S[1].hotovo(this.sc, this.MC, 1.3, 4)); this.zmena = true;
  }
  /** Hrany mostů, zastávek, zdí, koleje a stožáry; podzemní se dají spustit do skutečné hloubky. */
  stavby(B) {
    const S = new Sberac(), G = new Sberac(), n = B.l.length, k = B.u.krok, id = this.vr.id, pod = new Set([id.get('podc'), id.get('tune')]), poc = {}; for (let m = 0; m < 3; m++) soucet(B.p, m * n, n);
    for (let i = 0; i < n; i++) { const l = B.l[i] & 63, j = B.l[i] >> 6 | (B.d[i] ? 8 : 0), x = X0 + B.p[i] * k, y = -200 + B.p[n + i] * k, z = Z0 + B.p[n * 2 + i] * k; if (!(j & 8)) poc[l] = (poc[l] ?? 0) + Math.hypot(B.q[i], B.q[n + i], B.q[n * 2 + i]) * k; (pod.has(l) ? G : S).usecka(x, y, z, x + B.q[i] * k, y + B.q[n + i] * k, z + B.q[n * 2 + i] * k, l, j, 0); }
    this.pocStav = Object.fromEntries(Object.entries(poc).filter(([l]) => /^(trol|nast|bude)$/.test(this.vr.sez[l].k)).map(([l, m]) => [this.vr.sez[l].k, (m / 1000).toFixed(1).replace('.', ',') + ' km'])); this.site.push(...S.hotovo(this.sc, this.ME, 1.8, 6), ...G.hotovo(this.sc, this.MG, 4, 6)); this.zmena = true;
  }
  /** Dům a parcela pod bodem obrazovky: číslo domu z jednoho bodu kresby, parcela z rastru po metru. */
  vyber(mx, my) {
    const K = this.kam, C = K.cam, r = this.r, t = this.tVyb ??= new THREE.WebGLRenderTarget(1, 1), ven = []; C.setViewOffset(K.W, K.H, mx, my, 1, 1); C.updateProjectionMatrix(); this.U.uVP.value.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse);
    for (const m of this.sc.children) { const p = m.material === this.domy?.MP, z = this.ter.stupne.includes(m); if (p) m.material = this.domy.MI; else if (m.visible && !z) { m.visible = false; ven.push(m); } } const b = new Uint8Array(4), cc = r.getClearColor(new THREE.Color()).getHex(); r.setRenderTarget(t); r.setClearColor(0, 1); r.clear(); r.render(this.sc, C); r.readRenderTargetPixels(t, 0, 0, 1, 1, b); r.setRenderTarget(null); r.setClearColor(cc, 1);
    for (const m of ven) m.visible = true; for (const m of this.domy?.pl ?? []) m.material = this.domy.MP; C.clearViewOffset(); C.updateProjectionMatrix(); this.zmena = true; const dum = b[2] === 255 && b[0] + b[1] * 256 < 65535 ? b[0] + b[1] * 256 : -1;
    const g = this.bod3(mx, my) || K.bod(mx, my); if (!g && dum < 0) return null; const D = dum >= 0 ? this.R.domy[dum] : null, x = g?.x ?? D[1], z = g?.z ?? D[2]; let obj = this.objekt(x, z); if (!obj && dum >= 0) { const L = this.R.obj.filter(o => o[21] === dum); obj = L.sort((a, b) => Math.hypot(a[0] - x, a[1] - z) - Math.hypot(b[0] - x, b[1] - z))[0] ?? null; }
    const n = this.par ? this.par.d[Math.floor(z - Z0) * this.par.w + Math.floor(x - X0)] : 0; return { dum: dum >= 0 ? dum : obj?.[21] ?? -1, obj, x, z, cp: n, parcela: n ? this.T.mapa.parcely[n - 1] : null };
  }
  /** Stavba z registru, ve které bod leží. */
  objekt(x, z) { for (const o of this.R.obj) if (Math.abs(o[0] - x) < 140 && Math.abs(o[1] - z) < 140 && vPolygonu(o, x, z)) return o; return null; }
  oznac(v) { this.U.uVyb.value = v?.dum ?? -1; this.ter.uPv.value = v?.cp ?? 0; this.zmena = true; }
  /** Rozjede patra domu do výšky; -1 složí. */
  rozloz(d) { (this.rozkl ??= new Rozklad(this)).dum(d); }
  /** První zásah paprsku: terén nebo střecha a stěna domu podle výšek po metru. */
  bod3(mx, my) {
    const K = this.kam, S = this.str; if (!S) return null; const r = new THREE.Vector3(mx / K.W * 2 - 1, 1 - my / K.H * 2, .5).unproject(K.cam).sub(K.p).normalize(), p = K.p, t0 = r.y < 0 ? Math.max(0, (p.y - this.V.mx - 60) / -r.y) : 0, vy = (x, z) => { const i = Math.floor(x - X0), j = Math.floor(z - Z0), v = i >= 0 && j >= 0 && i < S.w && j < S.h ? S.d[j * S.w + i] : 0; return this.V.at(x, z) + v / 4; };
    for (let t = t0, k = 1, L = K.vz + 6500; t < L; t += k) { const x = p.x + r.x * t, z = p.z + r.z * t; if (p.y + r.y * t < vy(x, z)) return x > X0 && z > Z0 && x < X0 + SIR && z < Z0 + DEL ? new THREE.Vector3(x, p.y + r.y * t, z) : null; k = Math.max(.6, (t - t0) * .002); } return null;
  }
  /** Souřadnice S-JTSK (Y, X) afinním přiblížením z křížků sítě. */
  jtsk(x, z) { const J = this.K?.jtsk; if (!J) return [0, 0]; const [a, b, y, X] = J.body[J.body.length >> 1], c = Math.cos(J.uhel), s = Math.sin(J.uhel), u = x - a, v = z - b; return [y - (u * c + v * s), X + (-u * s + v * c)]; }
  /** Počty prvků ve vrstvách do panelu. */
  pocty() {
    const P = {}, n = v => Math.round(v).toString().replace(/\B(?=(\d{3})+$)/g, '\u00a0'), M = this.T.mapa.pocty; for (const k in M) P[k] = k === 'parc' ? n(this.T.mapa.parcely.length) : M[k][1] >= 3 ? n(M[k][1]) + ' km' : n(M[k][0]); const B = this.znaky?.B, vr = this.T.vrstvy; if (B?.zl) { const c = {}; for (const l of B.zl) c[l] = (c[l] || 0) + 1; for (const l in c) P[vr[l].k] = n(c[l]); }
    Object.assign(P, { pcis: n(this.T.mapa.parcely.length), dobr: n(this.R?.domy.length ?? 0), dokn: n(this.domy?.oken ?? 0), stro: n(this.znaky?.stromu ?? 0), cpco: n(this.R?.obj.filter(o => o[17]).length ?? 0), dvch: n(this.vch?.v.length ?? 0), ubyt: n(this.vni?.bytu ?? 0), ugar: n(this.R?.garaze.length ?? 0), ujad: n(this.R?.sekce.length ?? 0), kdom: n(this.K?.domy.length ?? 0), kuli: n(this.K?.ulice.length ?? 0), vkot: n(this.K?.vys.length ?? 0), jtsk: n(this.K?.jtsk.body.length ?? 0), mist: n(this.K?.mista.length ?? 0), zast: n(new Set((this.zast ?? []).map(z => z[0]).concat((this.obj?.busstop ?? []).map(z => z[2]))).size), uskl: n(this.R?.sekce.length ?? 0), dbal: n(this.domy?.balkonu ?? 0), dstr: n(this.domy?.hranStrech ?? 0), dpat: n(this.domy?.podlah ?? 0), ...this.pocStav, tzna: n(this.trasKm ?? 0) + ' km', body: n(B?.u.body.length ?? 0), fota: n(B?.fx.length ?? 0), ulna: n(new Set(this.T.mapa.ulice.map(u => u[0])).size) }); return P;
  }
  velikost() { const e = this.el, W = e.clientWidth || innerWidth, H = e.clientHeight || innerHeight, d = Math.min(devicePixelRatio || 1, 2) * this.rozl; this.r.setPixelRatio(d); this.r.setSize(W, H, false); this.U.uRes.value.set(Math.floor(W * d), Math.floor(H * d)); this.U.uDpr.value = d; this.kam?.velikost(W, H); this.zmena = true; }
  kresli() {
    const K = this.kam, C = K.cam, U = this.U; this.VP.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse); U.uVP.value.copy(this.VP); U.uKam.value.copy(K.p); U.uK.value = 2 * Math.tan(C.fov * Math.PI / 360) / K.H; const per = C.fov > 12; U.uPred.value = per ? 1 : .05 * Math.min(1, K.s.roz / 900);
    if (per) U.uMlha.value.set(700, 4200); else U.uMlha.value.set(1e6, 2e6); this.fr.setFromProjectionMatrix(this.VP); this.ter.krok(K.p, this.fr); if (U.uRtg.value > .01) { const b = this.bod3(...(this.mys ?? [K.W / 2, K.H / 2])); if (b) U.uLup.value.set(b.x, b.z, Math.min(170, Math.max(24, K.s.roz * .3)), 0); } U.uSkr.value = 0; this.pop?.krok(C, K.s.sk); let n = 0;
    const shora = K.s.sk > 1.18; this.vni?.krok(shora && this.vr.vid('ubyt'), U.uRtg.value > .01 || U.uRozl.value.x >= 0); for (const m of this.site) { const v = !m.skryto && m.dal * 1.02 > m.box.distanceToPoint(K.p) * U.uK.value && this.fr.intersectsBox(m.box); m.visible = v; if (v) n++; } this.videt = n; const r = this.r; r.autoClear = true; r.render(this.sc, C); this.skryte(C); this.info = { volani: r.info.render.calls, troj: r.info.render.triangles };
  }
  /** Druhý průchod: hrany za stěnami (Rentgen) a pod zemí (Pod povrch) slaběji přes hotový obraz. */
  skryte(C) {
    const U = this.U, rtg = U.uRtg.value > .01, pod = U.uPod.value > .01; if (!rtg && !pod) return; const L = U.uLup.value, vyb = U.uVyb.value, d = vyb >= 0 ? this.R?.domy[vyb] : null, x = d ? d[1] : L.x, z = d ? d[2] : L.y, R = d ? 70 : L.z, ven = [], r = this.r;
    for (const o of this.sc.children) if (o.visible) { const b = o.box, G = o.material === this.MG, ok = o.cara && (G ? pod : rtg && b && x > b.min.x - R && x < b.max.x + R && z > b.min.z - R && z < b.max.z + R); if (!ok) { o.visible = false; ven.push(o); } }
    const M = [this.MC, this.MD, this.ME, this.MG]; for (const m of M) m.depthFunc = THREE.GreaterDepth; U.uSkr.value = 1; r.autoClear = false; r.render(this.sc, C); r.autoClear = true; U.uSkr.value = 0; for (const m of M) m.depthFunc = THREE.LessEqualDepth; for (const o of ven) o.visible = true;
  }
  smycka() {
    let t0 = performance.now(), ms = 16; const f = t => { if (!this.zivo) return; requestAnimationFrame(f); const dt = Math.min(.1, (t - t0) / 1000); t0 = t; this.rozkl?.krok(dt); if (this.kam.krok(dt) || this.zmena) { this.zmena = false; this.kresli(); this.priKresleni?.(dt); } }; requestAnimationFrame(f);
  }
}
