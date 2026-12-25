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
import * as T_ from './texty.js';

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
    hlas('popisky'); const P = this.pop = new Popisky(this.U, this.sc, this.vr); await P.nacti(T.pismo); T_.mapa(P, T, this.V); T_.ulice(P, T, this.V); const [R, vch, obj] = await Promise.all([texty('vykres_registr.bin'), A.json('vchody.json'), A.json('objekty.json')]); this.R = R; this.vch = vch; this.obj = obj; T_.domy(P, R, this.V, vch.v); T_.zastavky(P, sb.u.zastavky, obj.busstop, this.V); this.vni = new Vnitrek(this); this.site.push(...this.vni.postav()); const Z = this.znaky = new Znaky(this.U, this.V, this.sc, this.vr, await balik('vykres_body.bin')); this.K = await texty('vykres_koty.bin'); this.site.push(...koty(this, this.K, (x, y, z, v, t, l) => Z.znacka(x, y, z, v, t, l)), ...P.hotovo()); this.zmena = true;
    hlas('znaky'); Z.stromy(); Z.site_(this.MG); this.site.push(...Z.site); this.zmena = true;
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
    const S = new Sberac(), G = new Sberac(), n = B.l.length, k = B.u.krok, id = this.vr.id, pod = new Set([id.get('podc'), id.get('tune')]); for (let m = 0; m < 3; m++) soucet(B.p, m * n, n);
    for (let i = 0; i < n; i++) { const l = B.l[i] & 63, j = B.l[i] >> 6 | (B.d[i] ? 8 : 0), x = X0 + B.p[i] * k, y = -200 + B.p[n + i] * k, z = Z0 + B.p[n * 2 + i] * k; (pod.has(l) ? G : S).usecka(x, y, z, x + B.q[i] * k, y + B.q[n + i] * k, z + B.q[n * 2 + i] * k, l, j, 0); }
    this.site.push(...S.hotovo(this.sc, this.ME, 1.8, 6), ...G.hotovo(this.sc, this.MG, 4, 6)); this.zmena = true;
  }
  velikost() { const e = this.el, W = e.clientWidth || innerWidth, H = e.clientHeight || innerHeight, d = Math.min(devicePixelRatio || 1, 2) * this.rozl; this.r.setPixelRatio(d); this.r.setSize(W, H, false); this.U.uRes.value.set(Math.floor(W * d), Math.floor(H * d)); this.U.uDpr.value = d; this.kam?.velikost(W, H); this.zmena = true; }
  kresli() {
    const K = this.kam, C = K.cam, U = this.U; this.VP.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse); U.uVP.value.copy(this.VP); U.uKam.value.copy(K.p); U.uK.value = 2 * Math.tan(C.fov * Math.PI / 360) / K.H; const per = C.fov > 12; U.uPred.value = per ? 1 : .05 * Math.min(1, K.s.roz / 900);
    if (per) U.uMlha.value.set(700, 4200); else U.uMlha.value.set(1e6, 2e6); this.fr.setFromProjectionMatrix(this.VP); this.ter.krok(K.p, this.fr); U.uLup.value.set(K.s.x, K.s.z, Math.min(170, Math.max(26, K.s.roz * .36)), 0); U.uSkr.value = 0; this.pop?.krok(C, K.s.sk); let n = 0;
    const shora = K.s.sk > 1.18; this.vni?.krok(shora && this.vr.vid('ubyt'), U.uRtg.value > .01 || U.uRozl.value.x >= 0); for (const m of this.site) { const v = !m.skryto && m.dal * 1.02 > m.box.distanceToPoint(K.p) * U.uK.value && this.fr.intersectsBox(m.box); m.visible = v; if (v) n++; } this.videt = n; const r = this.r; r.autoClear = true; r.render(this.sc, C); this.skryte(C); this.info = { volani: r.info.render.calls, troj: r.info.render.triangles };
  }
  /** Druhý průchod: hrany za stěnami (Rentgen) a pod zemí (Pod povrch) slaběji přes hotový obraz. */
  skryte(C) {
    const U = this.U, rtg = U.uRtg.value > .01, pod = U.uPod.value > .01; if (!rtg && !pod) return; const L = U.uLup.value, vyb = U.uVyb.value, d = vyb >= 0 ? this.R?.domy[vyb] : null, x = d ? d[1] : L.x, z = d ? d[2] : L.y, R = d ? 70 : L.z, ven = [], r = this.r;
    for (const o of this.sc.children) if (o.visible) { const b = o.box, G = o.material === this.MG, ok = o.cara && (G ? pod : rtg && b && x > b.min.x - R && x < b.max.x + R && z > b.min.z - R && z < b.max.z + R); if (!ok) { o.visible = false; ven.push(o); } }
    const M = [this.MC, this.MD, this.ME, this.MG]; for (const m of M) m.depthFunc = THREE.GreaterDepth; U.uSkr.value = 1; r.autoClear = false; r.render(this.sc, C); r.autoClear = true; U.uSkr.value = 0; for (const m of M) m.depthFunc = THREE.LessEqualDepth; for (const o of ven) o.visible = true;
  }
  smycka() {
    let t0 = performance.now(), ms = 16; const f = t => { if (!this.zivo) return; requestAnimationFrame(f); const dt = Math.min(.1, (t - t0) / 1000); t0 = t; if (this.kam.krok(dt) || this.zmena) { this.zmena = false; this.kresli(); this.priKresleni?.(dt); } }; requestAnimationFrame(f);
  }
}
