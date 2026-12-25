// Technická mapa: kamera nad výkresem. Cíl na zemi, rozsah = výška obrazu v metrech u cíle, azimut a sklon; Axonometrie a Půdorys jsou pohledy z dálky dlouhým ohniskem
import * as THREE from 'three';
import { DEL, SIR, X0, Z0 } from './data.js';
const RAD = Math.PI / 180, mez = (a, b, c) => a < b ? b : a > c ? c : a, blizko = a => ((a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
export const POHLEDY = { persp: { jm: 'Perspektiva', fov: 38, el: 34 }, axo: { jm: 'Axonometrie', fov: 2.6, el: 35.264 }, pudorys: { jm: 'Půdorys', fov: 2.6, el: 90 } };

export class Kamera {
  constructor(V, el) {
    this.V = V; this.el = el; this.cam = new THREE.PerspectiveCamera(38, 1, 1, 9000); this.p = new THREE.Vector3(); this.m = 'persp';
    this.s = { x: 40, z: -130, y: 0, roz: 330, az: -.55, sk: 33 * RAD, fov: 38, yo: 0 }; this.c = { ...this.s }; this.let_ = null; this.kl = new Set(); this.zmena = true; this.W = 1; this.H = 1; this.ovladej();
  }
  velikost(W, H) { this.W = W; this.H = H; this.cam.aspect = W / H; this.zmena = true; }
  /** Poloha kamery ze stavu. */
  poloz() {
    const s = this.s, t = Math.tan(s.fov * RAD / 2), d = s.roz / (2 * t), ce = Math.cos(s.sk), se = Math.sin(s.sk), C = this.cam; this.vz = d; this.p.set(s.x + Math.sin(s.az) * ce * d, s.y + se * d, s.z + Math.cos(s.az) * ce * d);
    if (s.fov > 12) { const h = this.V.at(this.p.x, this.p.z) + 1.4; if (this.p.y < h) this.p.y = h; }
    C.fov = s.fov; C.near = Math.max(.4, s.fov > 12 ? Math.min(d * .03, 12) : d - 3600); C.far = d + (s.fov > 12 ? 7200 : 5200); C.position.copy(this.p); C.up.set(-Math.sin(s.az) * se, ce, -Math.cos(s.az) * se).normalize(); C.lookAt(s.x, s.y, s.z); C.updateProjectionMatrix(); C.updateMatrixWorld(true);
  }
  pohled(m, ihned) { const P = POHLEDY[m]; if (!P) return; this.m = m; const c = this.c; c.fov = P.fov; if (m === 'axo') { c.sk = P.el * RAD; c.az = Math.round((c.az - Math.PI / 4) / (Math.PI / 2)) * Math.PI / 2 + Math.PI / 4; } else if (m === 'pudorys') { c.sk = P.el * RAD; c.az = Math.round(c.az / (Math.PI / 2)) * Math.PI / 2; } else c.sk = Math.min(c.sk, 42 * RAD); if (ihned) this.skoc(); this.zmena = true; this.pri?.(); }
  skoc() { this.c.y = this.V.at(this.c.x, this.c.z) + this.c.yo; Object.assign(this.s, this.c); this.zmena = true; }
  leť(o) { Object.assign(this.c, o); if (o.az !== undefined) this.c.az = this.s.az + blizko(o.az - this.s.az); this.zmena = true; }
  /** Bod terénu pod místem na obrazovce; null mimo mapu. */
  bod(mx, my) {
    const C = this.cam, r = new THREE.Vector3(mx / this.W * 2 - 1, 1 - my / this.H * 2, .5).unproject(C).sub(this.p).normalize(); let t = Math.max(0, r.y < 0 ? (this.p.y - this.V.mx - 2) / -r.y : 0), k = Math.max(1, this.s.roz * .004), q = null; const L = this.vz + 7000;
    for (; t < L; t += k) { const x = this.p.x + r.x * t, y = this.p.y + r.y * t, z = this.p.z + r.z * t; if (y < this.V.at(x, z)) { let a = Math.max(0, t - k), b = t; for (let i = 0; i < 12; i++) { const m = (a + b) / 2; if (this.p.y + r.y * m < this.V.at(this.p.x + r.x * m, this.p.z + r.z * m)) b = m; else a = m; } q = new THREE.Vector3(this.p.x + r.x * b, this.p.y + r.y * b, this.p.z + r.z * b); break; } if (this.s.fov > 12) k = Math.max(1, t * .004); if (y < this.V.mn - 5 && r.y <= 0) break; }
    return q && q.x > X0 - 5 && q.x < X0 + SIR + 5 && q.z > Z0 - 5 && q.z < Z0 + DEL + 5 ? q : null;
  }
  posun(dx, dy) { const c = this.c, k = c.roz / this.H, s = Math.max(.35, Math.sin(this.s.sk)), a = c.az, x = -dx * k, z = -dy * k / s; c.x = mez(c.x + Math.cos(a) * x + Math.sin(a) * z, X0, X0 + SIR); c.z = mez(c.z - Math.sin(a) * x + Math.cos(a) * z, Z0, Z0 + DEL); this.zmena = true; }
  otoc(dx, dy) { const c = this.c; c.az -= dx * .0052; if (this.m !== 'pudorys') c.sk = mez(c.sk + dy * .0045, (this.m === 'persp' ? 2.5 : 12) * RAD, 89.9 * RAD); this.zmena = true; }
  priblizit(f, mx, my) { const c = this.c, r = mez(c.roz * f, 6, 5200), k = r / c.roz; if (mx !== undefined && k !== 1) { const b = this.bod(mx, my); if (b) { c.x = mez(b.x + (c.x - b.x) * k, X0, X0 + SIR); c.z = mez(b.z + (c.z - b.z) * k, Z0, Z0 + DEL); } } c.roz = r; this.zmena = true; }
  ovladej() {
    const e = this.el, U = new Map(); let min = null, ujeto = 0; e.addEventListener('contextmenu', a => a.preventDefault()); const pol = a => { const r = e.getBoundingClientRect(); return [a.clientX - r.left, a.clientY - r.top]; };
    e.addEventListener('pointerdown', a => { e.focus({ preventScroll: true }); e.setPointerCapture?.(a.pointerId); const [x, y] = pol(a); U.set(a.pointerId, { x, y, b: a.button, m: a.ctrlKey || a.metaKey || a.shiftKey }); ujeto = 0; min = null; });
    e.addEventListener('pointermove', a => {
      const q = U.get(a.pointerId), [x, y] = pol(a); if (!q) { this.nad?.(x, y); return; } const dx = x - q.x, dy = y - q.y; ujeto += Math.abs(dx) + Math.abs(dy);
      if (U.size === 1) { q.x = x; q.y = y; if (this.tah?.(x, y, dx, dy)) return; if (q.b === 2 || q.b === 1 || q.m) this.otoc(dx, dy); else this.posun(dx, dy); }
      else if (U.size === 2) { q.x = x; q.y = y; const [A, B] = [...U.values()], d = Math.hypot(A.x - B.x, A.y - B.y), u = Math.atan2(B.y - A.y, B.x - A.x), cx = (A.x + B.x) / 2, cy = (A.y + B.y) / 2; if (min) { this.priblizit(min.d / d, cx, cy); this.c.az += blizko(u - min.u); const sy = cy - min.cy; if (Math.abs(d - min.d) < 3 && Math.abs(sy) > 1) this.otoc(0, -sy * .7); else this.posun(cx - min.cx, sy); } min = { d, u, cx, cy }; }
    });
    const pryc = a => { const q = U.get(a.pointerId); U.delete(a.pointerId); min = null; if (q && a.type === 'pointerup' && ujeto < 6 && q.b === 0 && !U.size) this.klik?.(...pol(a), a); this.pusteno?.(); }; e.addEventListener('pointerup', pryc); e.addEventListener('pointercancel', pryc);
    e.addEventListener('wheel', a => { a.preventDefault(); const k = a.deltaMode === 1 ? 30 : 1; this.priblizit(Math.exp(mez(a.deltaY * k, -240, 240) * .0016), ...pol(a)); }, { passive: false });
    e.addEventListener('dblclick', a => { const [x, y] = pol(a); this.priblizit(.45, x, y); });
    e.addEventListener('keydown', a => { if (a.ctrlKey || a.metaKey || a.altKey) return; this.kl.add(a.code); if (/^Arrow|^Page|^Space/.test(a.code)) a.preventDefault(); }); e.addEventListener('keyup', a => this.kl.delete(a.code)); e.addEventListener('blur', () => this.kl.clear());
  }
  krok(dt) {
    const k = this.kl, c = this.c, s = this.s; if (k.size) {
      const h = (a, b) => (k.has(a) ? 1 : 0) - (k.has(b) ? 1 : 0), r = (k.has('ShiftLeft') || k.has('ShiftRight') ? 2.2 : 1) * dt * this.H * .75, x = h('KeyD', 'KeyA') + h('ArrowRight', 'ArrowLeft'), y = h('KeyW', 'KeyS') + h('ArrowUp', 'ArrowDown'); if (x || y) this.posun(-x * r, y * r);
      const o = h('KeyE', 'KeyQ'), t = h('KeyR', 'KeyF'), z = h('NumpadSubtract', 'NumpadAdd') + h('Minus', 'Equal') + h('PageDown', 'PageUp'); if (o || t) this.otoc(o * dt * 230, t * dt * 200); if (z) this.priblizit(Math.exp(z * dt * 1.5));
    }
    c.y = this.V.at(c.x, c.z) + c.yo; let d = 0; const f = 1 - Math.exp(-dt * 9), g = 1 - Math.exp(-dt * 5.5); for (const q of ['x', 'z', 'y', 'az', 'sk', 'fov', 'roz']) { const w = q === 'y' || q === 'fov' ? g : f; if (q === 'roz' || q === 'fov') { const a = Math.log(c[q] / s[q]); d = Math.max(d, Math.abs(a)); s[q] = Math.abs(a) < 2e-4 ? c[q] : s[q] * Math.exp(a * w); } else { const a = c[q] - s[q], m = q === 'az' || q === 'sk' ? 1 : 1 / s.roz; d = Math.max(d, Math.abs(a) * m); s[q] = Math.abs(a) * m < 2e-4 ? c[q] : s[q] + a * w; } }
    const z = this.zmena || d > 0; this.zmena = false; this.poloz(); return z;
  }
  /** Metry na bod obrazu u cíle. */
  get mpp() { return this.s.roz / this.H; }
}
