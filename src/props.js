// Vybavení ulic: koleje, označníky, lavičky, koše, kontejnery, skříně, kanály (lampy viz lampy.js)
import { svetla } from './uzly.js';
import { mobiliar } from './mobiliar.js';
import { hriste } from './hriste.js';
import { lampy } from './lampy.js';
import * as THREE from 'three';
import { Geo, propMat, depthMat } from './geo.js';
import * as A from './assets.js';
// skupina instancí s výběrem podle vzdálenosti
export class Inst {
  constructor(B, geo, items, dist, shadow = true) { this.B = B; this.items = items; this.dist = dist; const g = this.g = geo.build(true), n = Math.max(1, items.length); this.a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); this.c = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); this.a.setUsage(THREE.DynamicDrawUsage); this.c.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iP', this.a); g.setAttribute('iC', this.c); g.instanceCount = 0; this.m = new THREE.Mesh(g, B.pmI); this.m.frustumCulled = false; this.m.renderOrder = 3; B.world.scene.add(this.m); if (shadow) { this.s = new THREE.Mesh(g, B.dmI); this.s.frustumCulled = false; B.sh.scene.add(this.s); } }
  update(P, k = 1) { const d2 = (this.dist * k) ** 2, a = this.a.array, c = this.c.array; let n = 0; for (const t of this.items) { const x = t.x - P.x, z = t.z - P.z; if (x * x + z * z > d2) continue; const o = n * 4; a[o] = t.x; a[o + 1] = t.y; a[o + 2] = t.z; a[o + 3] = t.a || 0; const q = t.c || W1; c[o] = q[0]; c[o + 1] = q[1]; c[o + 2] = q[2]; c[o + 3] = t.e ?? 1; n++; } this.g.instanceCount = n; this.a.needsUpdate = this.c.needsUpdate = true; this.m.visible = n > 0; if (this.s) this.s.visible = n > 0; }
}
const W1 = [1, 1, 1], STEEL = 0x8b9196, GAL = 0xa6abad;
// kontejner 1 100 l: zkosené tělo s prolisy a lemem, oblé víko, madla, kolečka, u tříděného odpadu vhozový otvor a nálepka
function kontejner(g, x, barva, d) {
  const T = [.045, .048, .050], telo = d < 4 ? new THREE.Color(barva).toArray() : [.050, .053, .055], viko = new THREE.Color(barva).toArray(), q = (y, w, h) => [[x - w, y, h], [x + w, y, h], [x + w, y, -h], [x - w, y, -h]], A = q(.20, .56, .40), B_ = q(1.08, .66, .52); g.at().set(telo, [.62, .045]);
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; g.quad(A[i], A[j], B_[j], B_[i]); } for (const s of [-.42, -.14, .14, .42]) for (const z of [1, -1]) g.quad(...(z > 0 ? [[x + s - .03, .24, .418], [x + s + .03, .24, .418], [x + s + .035, 1.0, .522], [x + s - .035, 1.0, .522]] : [[x + s + .03, .24, -.418], [x + s - .03, .24, -.418], [x + s - .035, 1.0, -.522], [x + s + .035, 1.0, -.522]]));
  g.box(1.38, .06, 1.10, x, 1.06, 0); g.set(viko, [.5, .05]); const n = 7, V = []; for (let i = 0; i <= n; i++) { const a = i / n * Math.PI; V.push([Math.cos(a) * .55, 1.12 + Math.sin(a) * .24]); } for (let i = 0; i < n; i++) g.quad([x + .69, V[i][1], V[i][0]], [x + .69, V[i + 1][1], V[i + 1][0]], [x - .69, V[i + 1][1], V[i + 1][0]], [x - .69, V[i][1], V[i][0]]); for (const s of [1, -1]) for (let i = 1; i < n; i++) { const p = [[x + .69 * s, 1.12, 0], [x + .69 * s, V[i][1], V[i][0]], [x + .69 * s, V[i + 1][1], V[i + 1][0]]]; g.quad(p[0], s > 0 ? p[2] : p[1], s > 0 ? p[1] : p[2], p[0]); }
  if (d < 4) { g.set(T, [.8]); if (d === 2) g.at(x, 1.24, .46, 0, -.75).cyl(.12, .12, .02, 14).at(); else g.at(x, 1.26, .42, 0, -.75).box(.62, .02, .13).at(); g.set([.62, .62, .60], [.6]).quad([x - .20, .56, .474], [x + .20, .56, .474], [x + .20, .84, .508], [x - .20, .84, .508]).set(viko, [.6]).quad([x - .17, .60, .481], [x + .17, .60, .481], [x + .17, .72, .496], [x - .17, .72, .496]); }
  g.set(T, [.7]); for (const s of [1, -1]) { g.tube([[x + .70 * s, .98, .30], [x + .77 * s, .98, .22], [x + .77 * s, .98, -.22], [x + .70 * s, .98, -.30]], .018, 5); for (const z of [.30, -.30]) { g.at(x + .42 * s, .095, z, 0, Math.PI / 2).cyl(.095, .095, .05, 12, 0, -.025, 0).at().box(.07, .12, .07, x + .42 * s, .10, z); } }
}
export class Props {
  constructor(B) { this.B = B; this.I = []; }
  async load() {
    const { B } = this, W = B.world, U = B.U, O = this.O = await A.json('objekty.json'), T = this.T = await A.json('tram.json'); B.pm = propMat(U, B.q, false); B.pmI = propMat(U, B.q, true); B.dm = depthMat(false); B.dmI = depthMat(true); const VY = new Map((O.vys || []).map(v => [v[0].toFixed(2) + v[1].toFixed(2), v[2]])), at = (p, f = 0) => ({ x: p[0], z: -p[1], y: (VY.get(p[0].toFixed(2) + p[1].toFixed(2)) ?? W.hAt(p[0], -p[1])) + f }); this.at = at; // u zdí a srázů přesná výška z dat, hrubá síť by předmět zavěsila do půli stěny
   
    this.cesty(T); this.heads = lampy(this, O, at); this.street(O, at); mobiliar(this, O, at); B.kolize?.kruhy(hriste(this, O, at)); this.oznacniky(O); this.t = 0; return this;
  }
  add(geo, items, dist, sh) { const i = new Inst(this.B, geo, items, dist, sh); this.I.push(i); return i; }
  street(O, at) {
    const w = 0x7a5230; let g = new Geo().set(0x55595c, [.5, .3]); for (const s of [-.62, .62]) { g.box(.06, .42, .42, s, 0, 0).box(.05, .46, .05, s, .42, -.2); } g.set(w, [.75, .04]); for (let k = 0; k < 4; k++) g.box(1.7, .035, .085, 0, .43, -.12 + k * .105); for (let k = 0; k < 3; k++) g.box(1.7, .085, .035, 0, .54 + k * .12, -.21 - k * .02); this.add(g, O.lavicky.map(l => ({ ...at(l), a: l[2] - Math.PI / 2 })), 150);
    g = new Geo().set(0x34483c, [.6, .1]).cyl(.2, .22, .78, 12, 0, .12, 0).set(0x20262a).cyl(.05, .05, .14, 6).set(0x2a3a30).cyl(.235, .2, .06, 12, 0, .9, 0); this.add(g, O.kose.map(l => at(l)), 110);
    g = new Geo(); [[0x1f4f86, 0], [0xb8941c, 1], [0x2c6b38, 2], [0xb5632a, 3]].forEach(([c, k]) => kontejner(g, k * 1.46 - 2.2, c, k)); kontejner(g, 3.7, 0x2b2d2f, 4); this.add(g, O.trideny.map((l, i) => ({ ...at(l), a: l[2] ?? i * 1.3 })), 170);
    g = new Geo().set([.30, .305, .30], [.75]).box(.84, .14, .36).set([.36, .37, .365], [.55, .06]).box(.78, .98, .30, 0, .14, 0).box(.86, .05, .38, 0, 1.12, 0).set([.12, .12, .12], [.8]).box(.008, .90, .004, 0, .18, .152).box(.70, .006, .004, 0, .18, .152).box(.70, .006, .004, 0, 1.08, .152); for (let k = 0; k < 5; k++) g.box(.22, .010, .004, -.2, .30 + k * .03, .152); g.set([.55, .42, .02], [.6]).quad([.12, .78, .1535], [.24, .78, .1535], [.18, .88, .1535], [.18, .88, .1535]).set([.16, .16, .165], [.4, .3]).box(.03, .10, .02, .06, .60, .158); this.add(g, O.skrine.map((l, i) => ({ ...at(l), a: l[2] ?? (i * 2.4) % (2 * Math.PI) })), 90, false);
    // kanály a vpusti: ploché kotouče těsně nad vozovkou
    g = new Geo().set(0x3b3d3e, [.55, .2]).cyl(.33, .33, .012, 14).set(0x232425, [.6, .2]); for (let k = -2; k <= 2; k++) g.box(.46, .004, .035, 0, .012, k * .1); this.add(g, O.sachty.filter(l => !this.onTrack(l[0], -l[1], 1.9)).map(l => at(l, .004)), 60, false); g = new Geo().set(0x3a3c3d, [.55, .2]).box(.5, .012, .5).set(0x0c0d0d, [.9, .02]); for (let k = -4; k <= 4; k++) g.box(.42, .004, .024, 0, .011, k * .048); this.add(g, O.vpusti.map(l => at(l, .004)), 60, false);
    // semafory
    this.sig = O.semafory.map(l => ({ ...at(l), a: 0 }));
  }
  onTrack(x, z, r) { if (!this.tg) { this.tg = new Set(); for (const k of 'AB') { const p = this.paths[k]; for (let i = 0; i < p.x.length; i++) this.tg.add(Math.round(p.x[i] / 1.5) * 8192 + Math.round(p.z[i] / 1.5)); } } const a = Math.round(x / 1.5), b = Math.round(z / 1.5), k = Math.ceil(r / 1.5); for (let i = -k; i <= k; i++) for (let j = -k; j <= k; j++) if (this.tg.has((a + i) * 8192 + b + j)) return true; return false; }
  // osy kolejí obou směrů a smyček; samotnou trať, stanice a tunely kreslí stavby.js
  cesty(T) { this.paths = {}; for (const k in T.paths) { const p = T.paths[k], n = p.x.length, s = [0]; for (let i = 1; i < n; i++) s.push(s[i - 1] + Math.hypot(p.x[i] - p.x[i - 1], p.n[i] - p.n[i - 1])); this.paths[k] = { x: p.x.slice(), z: p.n.map(v => -v), y: p.y.slice(), s, t: p.t, L: s[n - 1], stops: p.stops, names: p.names }; } }
  oznacniky(O) { const g = new Geo(), W = this.B.world; for (const s of O.busstop) { const x = s[0], z = -s[1], y = W.hAt(x, z); g.at(x, y, z, s[4] || 0).set(0xc9ccce, [.4, .4]).cyl(.035, .035, 2.9, 8).set(0xf3f3f0, [.5]).box(.5, .62, .04, 0, 2.2, 0).set(0xb5231f).box(.5, .16, .045, 0, 2.84, 0).set(0xe8e8e4, [.5]).box(.32, .46, .05, 0, 1.3, 0); } const m = new THREE.Mesh(g.build(), this.B.pm); m.frustumCulled = false; m.renderOrder = 3; W.scene.add(m); const q = new THREE.Mesh(m.geometry, this.B.dm); q.frustumCulled = false; this.B.sh.scene.add(q); }
  idx(p, s) { let a = 0, b = p.s.length - 1; while (b - a > 1) { const m = (a + b) >> 1; p.s[m] <= s ? a = m : b = m; } return a; }
  pose(p, s) { s = Math.max(0, Math.min(p.L - .01, s)); const i = this.idx(p, s), t = (s - p.s[i]) / Math.max(1e-6, p.s[i + 1] - p.s[i]), k = i + 1; const x = p.x[i] + (p.x[k] - p.x[i]) * t, y = p.y[i] + (p.y[k] - p.y[i]) * t, z = p.z[i] + (p.z[k] - p.z[i]) * t; return { x, y, z, a: Math.atan2(-(p.z[k] - p.z[i]), p.x[k] - p.x[i]), i }; }
  update(cam, dt) { this.t -= dt; const moved = !this.lp || this.lp.distanceToSquared(cam.position) > 64; if (moved || this.t < 0) { this.t = 1; (this.lp ??= new THREE.Vector3()).copy(cam.position); const k = this.B.q.id === 'usporna' ? .7 : 1; for (const i of this.I) i.update(cam.position, k); } this.bodyLamp.visible = this.B.U.uLampK.value > 0; this.bodyLamp.material.uniforms.uPx.value = this.B.post.h / (2 * Math.tan(cam.fov * Math.PI / 360)); { const P = cam.position, U = this.B.U; const p = svetla(U, this.B.world.stavby.j.podchody || [], P); let d = 1e9; for (const t of U.uTuA.value.slice(0, 2)) d = Math.min(d, Math.hypot(P.x - t.x, P.z - t.y), Math.hypot(P.x - t.z, P.z - t.w)); U.uTuN.value = d < 420 || p < 170 ? 1 : 0; } }
}
