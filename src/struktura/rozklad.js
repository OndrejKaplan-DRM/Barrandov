// Technická mapa: rozložená axonometrie vybraného domu. Podlahy jako bílé desky, popisky pater, patra se rozjedou svisle a kamera najede tak, aby se dům vešel
import * as THREE from 'three';
import { X0, Z0 } from './data.js';
import { BARVA, HL, Sberac } from './cary.js';
import { KE_MNE, LEZI, Popisky } from './popisky.js';
import { rozvrzeni } from '../dispozice.js';
const VS = HL + BARVA + /* glsl */`in vec3 position; uniform vec3 uBlk; out vec3 vP; void main(){ vP=position+uBlk; vP.y+=rozloz(vP.y,uRozl.x); gl_Position=uVP*vec4(vP,1.); }`, FS = HL + /* glsl */`in vec3 vP; out vec4 o; void main(){ o=vec4(uPap,.93); }`;
export const MEZERA = 3.3;

export class Rozklad {
  constructor(S) { this.S = S; this.d = -1; this.cil = 0; this.M = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { ...S.U, uBlk: { value: new THREE.Vector3() } }, side: THREE.DoubleSide, transparent: true, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 2 }); this.site = []; }
  uklid() { for (const m of this.site) { this.S.sc.remove(m); m.geometry.dispose(); const i = this.S.site.indexOf(m); if (i >= 0) this.S.site.splice(i, 1); } this.site = []; }
  /** Rozjede dům číslo d; -1 složí. */
  dum(d) {
    const { S } = this, u = S.U.uRozl.value, L = d >= 0 ? S.R.sekce.filter(q => q[0] === d) : []; if (d >= 0 && !L.length) return; if (d < 0) { this.cil = 0; S.kam.c.yo = 0; S.zmena = true; if (this.d < 0) u.set(-1, 0, 1, 0); return; }
    this.uklid(); this.d = d; this.cil = MEZERA; const [, cx, cz, a, W, D, , yT, P, nk, zem] = L[0], o = S.R.domy[d][8], y0 = yT - (nk - 1) * P; u.set(d, y0 - .15, P, Math.min(u.w, MEZERA));
    const R = S.R.pudorysy?.[d]; if (R) { const p = []; let x = 0, z = 0; for (let i = 0; i < R.length; i += 2) { x += R[i]; z += R[i + 1]; p.push(new THREE.Vector2(X0 + x / 10, Z0 + z / 10)); } const T = THREE.ShapeUtils.triangulateShape(p, []), V = [], I = []; for (let k = 0; k < nk; k++) { const n = V.length / 3; for (const q of p) V.push(q.x, y0 + k * P - .02, q.y); for (const t of T) I.push(n + t[0], n + t[1], n + t[2]); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(V), 3)); g.setIndex(I); const m = new THREE.Mesh(g, this.M); m.frustumCulled = false; m.matrixAutoUpdate = false; m.renderOrder = 2; S.sc.add(m); this.site.push(m);
      const C = new Sberac(), l = S.vr.id.get('dobr'); for (let k = 0; k < nk; k++) p.forEach((q, i) => { const r = p[(i + 1) % p.length], y = y0 + k * P; C.usecka(q.x, y, q.y, r.x, y, r.y, l, 1, d); }); const O = C.hotovo(S.sc, S.MD, 9, 6); this.site.push(...O); S.site.push(...O); }
    // popisky: patro vedle desky, byty a místnosti na deskách
    const t = new Popisky(S.U, S.sc, S.vr), q = S.vni.pop; t.L = q.L; t.zn = q.zn; t.sm = q.sm; const c = Math.cos(a), s = Math.sin(a), pri = o.prizemi || 0; for (let k = 0; k < nk; k++) { const y = y0 + k * P + .06, u0 = -W / 2 - 1.2; t.text(k < pri ? (k ? 'nebytové patro' : 'vstup a sklepy') : k ? `${k + 1}. podlaží` : 'přízemí', cx + c * u0 - s * D / 2, y, cz + s * u0 + c * D / 2, { vrstva: 'ubyt', vel: 1.5, rezim: KE_MNE, jist: 2, dum: d, max: 15, dal: .4, zar: 1 }); }
    for (const [, x, z, b, w, h, sx, , , , , vyt] of L) { const r = rozvrzeni(o, !!vyt, w, h, sx); if (!r) continue; const e = Math.cos(b), f = Math.sin(b), T = (n, u, v, vel, y) => t.text(n, x + e * (u - w / 2) - f * (v - h / 2), y, z + f * (u - w / 2) + e * (v - h / 2), { vrstva: 'ubyt', vel, rezim: LEZI, uhel: b, jist: 3, dum: d, max: 18, dal: .16 }); for (let k = pri; k < nk; k++) { const y = y0 + k * P + .08; for (const B of r.byty) { const m = B.mist.find(m => m[0].startsWith('před')); if (m) T(`${B.typ}  ${B.plocha} m²`, (m[1] + m[3]) / 2, (m[2] + m[4]) / 2, .62, y); if (k === nk - 1) for (const [n, q0, w0, q1, w1] of B.mist) if (!n.startsWith('před')) T(n === 'pokoj s kuchyní' && q1 - q0 < 4 ? 'pokoj + kk' : n, (q0 + q1) / 2, (w0 + w1) / 2, Math.min(.56, (q1 - q0 - .3) / n.length / .52), y); } } }
    const N = t.hotovo(); this.site.push(...N); S.site.push(...N); const H = nk * (P + MEZERA), K = S.kam; if (K.m === 'pudorys') K.pohled('axo'); K.leť({ x: cx, z: cz, roz: Math.max(H * 1.35, W * 1.7, 46), az: Math.atan2(-s, c) + .62, ...(K.m === 'persp' ? { sk: .42 } : {}) }); K.c.yo = yT - (nk - 1) * P - zem + H * .46; S.zmena = true;
  }
  krok(dt) { const u = this.S.U.uRozl.value; if (u.x < 0) return; this.S.U.uOst.value = Math.min(1, u.w / MEZERA); const r = this.cil - u.w; if (Math.abs(r) > .004) { u.w += r * (1 - Math.exp(-dt * 5)); this.S.zmena = true; } else if (u.w !== this.cil) { u.w = this.cil; this.S.zmena = true; } if (this.cil === 0 && u.w < .02) { u.set(-1, 0, 1, 0); this.d = -1; this.S.U.uOst.value = 0; this.uklid(); this.S.zmena = true; } }
}
