// Technická mapa Barrandova: spuštění, postupné načítání vrstev, smyčka kreslení jen při změně
import * as THREE from 'three';
import * as A from '../assets.js';
import { DEL, SIR, X0, Z0, balik, soucet, texty, vysky } from './data.js';
import { Sberac, Vrstvy, latka, uniformy } from './cary.js';
import { Teren } from './teren.js';
import { Domy } from './domy.js';
import { Kamera } from './kamera.js';

export class Struktura {
  constructor(el) {
    this.el = el; const r = this.r = new THREE.WebGLRenderer({ canvas: el, antialias: true, powerPreference: 'high-performance', stencil: false }); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.sortObjects = true; r.setClearColor(0xfcfcfa, 1);
    this.U = uniformy(); this.sc = new THREE.Scene(); this.sc.matrixWorldAutoUpdate = false; this.site = []; this.fr = new THREE.Frustum(); this.VP = new THREE.Matrix4(); this.rozl = 1; this.zivo = true; this.zmena = true;
  }
  async nacti(hlas = () => {}) {
    await A.initWorkers(this.r, 1); const T = this.T = await texty('vykres_texty.bin'); this.vr = new Vrstvy(T.vrstvy); this.U.tVr.value = this.vr.tex; hlas('teren'); this.V = await vysky(); this.kam = new Kamera(this.V, this.el); this.ter = new Teren(this.U, this.V, this.sc); this.velikost(); await this.ter.tridy(); this.zmena = true;
    this.MC = latka(this.U); this.MD = latka(this.U, { DUM: 1 }); this.MG = latka(this.U, { POD: 1 });
    hlas('mapa'); this.mapa(await balik('vykres_mapa.bin'));
    hlas('domy'); this.domy = new Domy(this.U, this.V, this.sc, await balik('vykres_domy.bin'), this.vr.id); Object.assign(this.domy, { vr: this.vr, MD: this.MD }); this.domy.hrany(); this.domy.patra(); this.site.push(...this.domy.site); this.zmena = true; hlas('hotovo'); return this;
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
  velikost() { const e = this.el, W = e.clientWidth || innerWidth, H = e.clientHeight || innerHeight, d = Math.min(devicePixelRatio || 1, 2) * this.rozl; this.r.setPixelRatio(d); this.r.setSize(W, H, false); this.U.uRes.value.set(Math.floor(W * d), Math.floor(H * d)); this.U.uDpr.value = d; this.kam?.velikost(W, H); this.zmena = true; }
  kresli() {
    const K = this.kam, C = K.cam, U = this.U; this.VP.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse); U.uVP.value.copy(this.VP); U.uKam.value.copy(K.p); U.uK.value = 2 * Math.tan(C.fov * Math.PI / 360) / K.H; const per = C.fov > 12; U.uPred.value = per ? 1 : .05 * Math.min(1, K.s.roz / 900);
    if (per) U.uMlha.value.set(700, 4200); else U.uMlha.value.set(1e6, 2e6); this.fr.setFromProjectionMatrix(this.VP); this.ter.krok(K.p, this.fr); this.domy?.rentgen(U.uRtg.value); let n = 0;
    for (const m of this.site) { const v = m.dal * 1.02 > m.box.distanceToPoint(K.p) * U.uK.value && this.fr.intersectsBox(m.box); m.visible = v; if (v) n++; } this.videt = n; this.r.render(this.sc, C);
  }
  smycka() {
    let t0 = performance.now(), ms = 16; const f = t => { if (!this.zivo) return; requestAnimationFrame(f); const dt = Math.min(.1, (t - t0) / 1000); t0 = t; if (this.kam.krok(dt) || this.zmena) { this.zmena = false; this.kresli(); this.priKresleni?.(dt); } }; requestAnimationFrame(f);
  }
}
