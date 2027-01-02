// Kontejnery na tříděný odpad: řada čtyř barevných a jednoho na směs. Jsou čtyři různě neuklizené řady, aby žádné dvě stání vedle sebe nebyla stejná.
import * as THREE from 'three';
import { Geo } from './geo.js';

const BEZ = (c, k) => { const C = new THREE.Color(c).toArray(), l = .25 * C[0] + .6 * C[1] + .15 * C[2]; return C.map(v => v * (1 - k) + l * k); };
/** Kontejner 1 100 l: zkosené tělo s prolisy a lemem, kolečka, madla, nálepka; potom oblé víko, u tříděného odpadu s otvorem. Vrací, kde v seznamu vrcholů začíná víko. */
function kontejner(g, x, barva, d) {
  const T = [.045, .048, .050], telo = d < 4 ? BEZ(barva, .10) : [.050, .053, .055], viko = BEZ(barva, .06), q = (y, w, h) => [[x - w, y, h], [x + w, y, h], [x + w, y, -h], [x - w, y, -h]], A = q(.20, .56, .40), H = q(1.08, .66, .52);
  g.at().set(telo, [.62, .045, 0, 6]);
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; g.quad(A[i], A[j], H[j], H[i]); }
  for (const s of [-.42, -.14, .14, .42]) { g.quad([x + s - .03, .24, .418], [x + s + .03, .24, .418], [x + s + .035, 1.0, .522], [x + s - .035, 1.0, .522]); g.quad([x + s + .03, .24, -.418], [x + s - .03, .24, -.418], [x + s - .035, 1.0, -.522], [x + s + .035, 1.0, -.522]); }
  g.box(1.38, .06, 1.10, x, 1.06, 0);
  g.set([.022, .022, .024], [.95, .02]).quad([x - .62, 1.123, .48], [x + .62, 1.123, .48], [x + .62, 1.123, -.48], [x - .62, 1.123, -.48]);      // tma uvnitř, vidět je jen pod odklopeným víkem
  if (d < 4) g.set([.60, .60, .58], [.6, .04, 0, 6]).quad([x - .20, .56, .474], [x + .20, .56, .474], [x + .20, .84, .508], [x - .20, .84, .508]).set(viko, [.6, .04, 0, 6]).quad([x - .17, .60, .481], [x + .17, .60, .481], [x + .17, .72, .496], [x - .17, .72, .496]);
  g.set(T, [.7]);
  for (const s of [1, -1]) {
    g.tube([[x + .70 * s, .98, .30], [x + .77 * s, .98, .22], [x + .77 * s, .98, -.22], [x + .70 * s, .98, -.30]], .018, 5);
    for (const z of [.30, -.30]) g.at(x + .42 * s, .095, z, 0, Math.PI / 2).cyl(.095, .095, .05, 12, 0, -.025, 0).at().box(.07, .12, .07, x + .42 * s, .10, z);
  }
  const i0 = g.p.length, n = 7, V = []; for (let i = 0; i <= n; i++) { const a = i / n * Math.PI; V.push([Math.cos(a) * .55, 1.125 + Math.sin(a) * .24]); }
  g.set(viko, [.5, .05, 0, 6]);
  for (let i = 0; i < n; i++) g.quad([x + .69, V[i][1], V[i][0]], [x + .69, V[i + 1][1], V[i + 1][0]], [x - .69, V[i + 1][1], V[i + 1][0]], [x - .69, V[i][1], V[i][0]]);
  for (const s of [1, -1]) for (let i = 1; i < n; i++) { const o = [x + .69 * s, 1.125, 0], a = [x + .69 * s, V[i][1], V[i][0]], b = [x + .69 * s, V[i + 1][1], V[i + 1][0]], u = s > 0 ? b : a; g.quad(s > 0 ? a : b, o, u, u); }
  for (const s of [1, -1]) { const u = [x + .69 * s, V[1][1], V[1][0]], w = [x + .69 * s, 1.125, .55], o = [x + .69 * s, 1.125, 0], m = s > 0 ? u : w; g.quad(s > 0 ? w : u, o, m, m); const u2 = [x + .69 * s, V[n - 1][1], V[n - 1][0]], w2 = [x + .69 * s, 1.125, -.55], m2 = s > 0 ? w2 : u2; g.quad(s > 0 ? u2 : w2, o, m2, m2); }
  if (d < 4) { g.set(T, [.8]); if (d === 2) g.at(x, 1.245, .46, 0, -.75).cyl(.12, .12, .02, 14).at(); else g.at(x, 1.265, .42, 0, -.75).box(.62, .02, .13).at(); }
  return i0;
}
/** Díly řady od vrcholu i0 natočí o a kolem (x, 0) a posune; díly od vrcholu iv (víko) navíc odklopí kolem zadního závěsu o v. */
function posun(g, i0, iv, x, a, dx, dz, v = 0) {
  const c = Math.cos(a), s = Math.sin(a), cv = Math.cos(v), sv = Math.sin(v);
  for (let i = i0; i < g.p.length; i += 3) {
    if (v && i >= iv) { const y = g.p[i + 1] - 1.125, z = g.p[i + 2] + .55, ny = g.n[i + 1], nz = g.n[i + 2]; g.p[i + 1] = 1.125 + y * cv + z * sv; g.p[i + 2] = -.55 + z * cv - y * sv; g.n[i + 1] = ny * cv + nz * sv; g.n[i + 2] = nz * cv - ny * sv; }
    const X = g.p[i] - x, Z = g.p[i + 2], nx = g.n[i], nz = g.n[i + 2]; g.p[i] = x + c * X + s * Z + dx; g.p[i + 2] = -s * X + c * Z + dz; g.n[i] = c * nx + s * nz; g.n[i + 2] = -s * nx + c * nz;
  }
}
const KARTON = [[.44, .30, .17], [.38, .26, .15], [.50, .36, .22]];
/** Složená krabice: dvě vrstvy lepenky, jedna chlopeň ohnutá; opřená nebo trčí z víka. */
const krabice = (g, k, x, y, z, w, h, ry, rx) => { const c = KARTON[k % 3]; g.at(x, y, z, ry, rx).set(c, [.9, .03]).box(w, h, .012, 0, 0, .008).set(c.map(v => v * .8), [.9, .03]).box(w * .94, h * .97, .012, .02, .01, -.010).set(c.map(v => v * .55), [.9, .03]).box(w * .9, .006, .002, 0, h * .24, .015).box(w * .9, .006, .002, 0, h * .76, .015).set(c, [.9, .03]).quad([-w / 2, h, .010], [w / 2, h, .010], [w * .47, h * 1.18, .075], [-w * .46, h * 1.2, .09]).at(); };
/** Zavázaný pytel: zmačkaný, nahoře stažený krk s růžkem; r = poloměr, tvar se mění s místem. */
function pytel(g, x, y, z, r, barva) {
  const P = [[0, .62], [.16, .90], [.45, 1.04], [.78, .95], [1.08, .70], [1.28, .34], [1.38, .11], [1.50, .16], [1.66, .30]], n = 12, s = x * 37 + z * 91, b = [];
  const bod = (i, k) => { const t = k % n / n * Math.PI * 2, [v, q] = P[i], f = q * (1 + .07 * Math.sin(3 * t + s) + .05 * Math.sin(5 * t - s * 1.7 + i) + (i < 6 ? .035 * Math.sin(9 * t + i * 2.1) : .2 * Math.sin(4 * t + s))); return [Math.cos(t) * f * r, v * r * (1 + .05 * Math.sin(2 * t + s)), Math.sin(t) * f * r]; };
  g.set(barva, [.34, .05]).at(x, y, z);
  for (let i = 0; i < P.length; i++) for (let k = 0; k <= n; k++) { const p = bod(i, k), q = new THREE.Vector3(...bod(i, k + 1)).sub(new THREE.Vector3(...bod(i, k + n - 1))), w = new THREE.Vector3(...bod(Math.min(i + 1, P.length - 1), k)).sub(new THREE.Vector3(...bod(Math.max(i - 1, 0), k))), m = w.cross(q).normalize(); b.push(g.v(...p, m.x, m.y, m.z)); }
  for (let i = 0; i < P.length - 1; i++) for (let k = 0; k < n; k++) { const o = i * (n + 1) + k, u = o + n + 1; g.i.push(b[o], b[u], b[o + 1], b[o + 1], b[u], b[u + 1]); }
  g.at();
}
const BARVY = [0x1f4f86, 0xb8941c, 0x2c6b38, 0xb5632a, 0x2b2d2f], X = [-2.2, -.74, .72, 2.18, 3.7];
// [pootočení, posun do strany, dopředu, odklopené víko] pro každý z pěti kontejnerů
const RADY = [
  [[.02, 0, .02, 0], [-.03, 0, -.04, 0], [.01, 0, .05, 0], [.04, 0, 0, 0], [-.02, 0, .03, 0]],
  [[.05, 0, .08, .34], [-.02, 0, -.03, 0], [-.05, .02, .10, 0], [.02, 0, 0, 0], [.03, 0, -.05, 0]],
  [[-.03, 0, 0, 0], [.03, 0, .06, 0], [.02, 0, -.05, 0], [-.06, -.02, .12, 0], [.13, .04, .24, .62]],
  [[.03, 0, -.04, 0], [-.07, 0, .14, .40], [.03, 0, .04, 0], [-.02, 0, -.02, 0], [.05, 0, .05, 0]],
];
function rada(k) {
  const g = new Geo(); RADY[k].forEach(([a, dx, dz, v], i) => { const i0 = g.p.length, iv = kontejner(g, X[i], BARVY[i], i); posun(g, i0, iv, X[i], a, dx, dz, v); });
  if (k === 1) { krabice(g, 0, -2.30, 1.02, .30, .62, .46, .10, -.5); krabice(g, 1, -2.02, 1.04, .22, .50, .52, -.18, -.35); krabice(g, 2, -2.46, 1.00, .10, .44, .50, .3, -.2); krabice(g, 0, -3.02, 0, .12, .72, .58, 1.4, -.22); krabice(g, 2, -3.10, 0, -.06, .60, .44, 1.5, -.26); }
  if (k === 2) { const C = [.030, .031, .034]; pytel(g, 3.52, .98, .30, .26, C); pytel(g, 3.94, 1.00, .22, .24, [.05, .052, .06]); pytel(g, 4.66, 0, .30, .27, C); pytel(g, 4.62, 0, -.22, .24, [.06, .10, .17]); pytel(g, 3.72, 1.10, -.05, .22, C); }
  if (k === 3) { const S = [.52, .54, .56]; pytel(g, -.86, 1.0, .28, .22, S); pytel(g, -.52, 1.02, .24, .20, [.55, .50, .22]); pytel(g, -.70, 1.08, 0, .21, S); krabice(g, 1, 1.46, 0, .56, .46, .38, .2, -.3); }
  g.jm = 'kontejnery'; return g;
}
/** Rozdělí stání mezi čtyři podoby podle místa; uklizených je nejvíc. */
export function kontejnery(props, L) {
  const S = [[], [], [], []]; L.forEach(o => { const q = Math.abs(Math.sin(o.x * 12.9898 + o.z * 78.233) * 43758.5453) % 1; S[q < .46 ? 0 : q < .66 ? 1 : q < .84 ? 2 : 3].push(o); });
  S.forEach((l, k) => { if (l.length) props.add(rada(k), l, 170); });
}
