// Kontejnery na tříděný odpad: řada čtyř barevných a jednoho na směs. Jsou čtyři různě neuklizené řady, aby žádné dvě stání vedle sebe nebyla stejná.
import * as THREE from 'three';
import { Geo } from './geo.js';

const BEZ = (c, k) => {
  const C = new THREE.Color(c).toArray(),
    l = 0.25 * C[0] + 0.6 * C[1] + 0.15 * C[2];
  return C.map(v => v * (1 - k) + l * k);
};
/** Kontejner 1 100 l: zkosené tělo s prolisy a lemem, kolečka, madla, nálepka; potom oblé víko, u tříděného odpadu s otvorem. Vrací, kde v seznamu vrcholů začíná víko. */
function kontejner(g, x, barva, d) {
  const T = [0.045, 0.048, 0.05],
    telo = d < 4 ? BEZ(barva, 0.1) : [0.05, 0.053, 0.055],
    viko = BEZ(barva, 0.06),
    q = (y, w, h) => [
      [x - w, y, h],
      [x + w, y, h],
      [x + w, y, -h],
      [x - w, y, -h]
    ],
    A = q(0.2, 0.56, 0.4),
    H = q(1.08, 0.66, 0.52);
  g.at().set(telo, [0.62, 0.045, 0, 6]);
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4;
    g.quad(A[i], A[j], H[j], H[i]);
  }
  for (const s of [-0.42, -0.14, 0.14, 0.42]) {
    g.quad([x + s - 0.03, 0.24, 0.418], [x + s + 0.03, 0.24, 0.418], [x + s + 0.035, 1.0, 0.522], [x + s - 0.035, 1.0, 0.522]);
    g.quad([x + s + 0.03, 0.24, -0.418], [x + s - 0.03, 0.24, -0.418], [x + s - 0.035, 1.0, -0.522], [x + s + 0.035, 1.0, -0.522]);
  }
  g.box(1.38, 0.06, 1.1, x, 1.06, 0);
  g.set([0.022, 0.022, 0.024], [0.95, 0.02]).quad(
    [x - 0.62, 1.123, 0.48],
    [x + 0.62, 1.123, 0.48],
    [x + 0.62, 1.123, -0.48],
    [x - 0.62, 1.123, -0.48]
  ); // tma uvnitř, vidět je jen pod odklopeným víkem
  if (d < 4)
    g.set([0.6, 0.6, 0.58], [0.6, 0.04, 0, 6])
      .quad([x - 0.2, 0.56, 0.474], [x + 0.2, 0.56, 0.474], [x + 0.2, 0.84, 0.508], [x - 0.2, 0.84, 0.508])
      .set(viko, [0.6, 0.04, 0, 6])
      .quad([x - 0.17, 0.6, 0.481], [x + 0.17, 0.6, 0.481], [x + 0.17, 0.72, 0.496], [x - 0.17, 0.72, 0.496]);
  g.set(T, [0.7]);
  for (const s of [1, -1]) {
    g.tube(
      [
        [x + 0.7 * s, 0.98, 0.3],
        [x + 0.77 * s, 0.98, 0.22],
        [x + 0.77 * s, 0.98, -0.22],
        [x + 0.7 * s, 0.98, -0.3]
      ],
      0.018,
      5
    );
    for (const z of [0.3, -0.3])
      g.at(x + 0.42 * s, 0.095, z, 0, Math.PI / 2)
        .cyl(0.095, 0.095, 0.05, 12, 0, -0.025, 0)
        .at()
        .box(0.07, 0.12, 0.07, x + 0.42 * s, 0.1, z);
  }
  const i0 = g.p.length,
    n = 7,
    V = [];
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * Math.PI;
    V.push([Math.cos(a) * 0.55, 1.125 + Math.sin(a) * 0.24]);
  }
  g.set(viko, [0.5, 0.05, 0, 6]);
  for (let i = 0; i < n; i++)
    g.quad([x + 0.69, V[i][1], V[i][0]], [x + 0.69, V[i + 1][1], V[i + 1][0]], [x - 0.69, V[i + 1][1], V[i + 1][0]], [x - 0.69, V[i][1], V[i][0]]);
  for (const s of [1, -1])
    for (let i = 1; i < n; i++) {
      const o = [x + 0.69 * s, 1.125, 0],
        a = [x + 0.69 * s, V[i][1], V[i][0]],
        b = [x + 0.69 * s, V[i + 1][1], V[i + 1][0]],
        u = s > 0 ? b : a;
      g.quad(s > 0 ? a : b, o, u, u);
    }
  for (const s of [1, -1]) {
    const u = [x + 0.69 * s, V[1][1], V[1][0]],
      w = [x + 0.69 * s, 1.125, 0.55],
      o = [x + 0.69 * s, 1.125, 0],
      m = s > 0 ? u : w;
    g.quad(s > 0 ? w : u, o, m, m);
    const u2 = [x + 0.69 * s, V[n - 1][1], V[n - 1][0]],
      w2 = [x + 0.69 * s, 1.125, -0.55],
      m2 = s > 0 ? w2 : u2;
    g.quad(s > 0 ? u2 : w2, o, m2, m2);
  }
  if (d < 4) {
    g.set(T, [0.8]);
    if (d === 2) g.at(x, 1.245, 0.46, 0, -0.75).cyl(0.12, 0.12, 0.02, 14).at();
    else g.at(x, 1.265, 0.42, 0, -0.75).box(0.62, 0.02, 0.13).at();
  }
  return i0;
}
/** Díly řady od vrcholu i0 natočí o a kolem (x, 0) a posune; díly od vrcholu iv (víko) navíc odklopí kolem zadního závěsu o v. */
function posun(g, i0, iv, x, a, dx, dz, v = 0) {
  const c = Math.cos(a),
    s = Math.sin(a),
    cv = Math.cos(v),
    sv = Math.sin(v);
  for (let i = i0; i < g.p.length; i += 3) {
    if (v && i >= iv) {
      const y = g.p[i + 1] - 1.125,
        z = g.p[i + 2] + 0.55,
        ny = g.n[i + 1],
        nz = g.n[i + 2];
      g.p[i + 1] = 1.125 + y * cv + z * sv;
      g.p[i + 2] = -0.55 + z * cv - y * sv;
      g.n[i + 1] = ny * cv + nz * sv;
      g.n[i + 2] = nz * cv - ny * sv;
    }
    const X = g.p[i] - x,
      Z = g.p[i + 2],
      nx = g.n[i],
      nz = g.n[i + 2];
    g.p[i] = x + c * X + s * Z + dx;
    g.p[i + 2] = -s * X + c * Z + dz;
    g.n[i] = c * nx + s * nz;
    g.n[i + 2] = -s * nx + c * nz;
  }
}
const KARTON = [
  [0.44, 0.3, 0.17],
  [0.38, 0.26, 0.15],
  [0.5, 0.36, 0.22]
];
/** Složená krabice: dvě vrstvy lepenky, jedna chlopeň ohnutá; opřená nebo trčí z víka. */
const krabice = (g, k, x, y, z, w, h, ry, rx) => {
  const c = KARTON[k % 3];
  g.at(x, y, z, ry, rx)
    .set(c, [0.9, 0.03])
    .box(w, h, 0.012, 0, 0, 0.008)
    .set(
      c.map(v => v * 0.8),
      [0.9, 0.03]
    )
    .box(w * 0.94, h * 0.97, 0.012, 0.02, 0.01, -0.01)
    .set(
      c.map(v => v * 0.55),
      [0.9, 0.03]
    )
    .box(w * 0.9, 0.006, 0.002, 0, h * 0.24, 0.015)
    .box(w * 0.9, 0.006, 0.002, 0, h * 0.76, 0.015)
    .set(c, [0.9, 0.03])
    .quad([-w / 2, h, 0.01], [w / 2, h, 0.01], [w * 0.47, h * 1.18, 0.075], [-w * 0.46, h * 1.2, 0.09])
    .at();
};
/** Zavázaný pytel: zmačkaný, nahoře stažený krk s růžkem; r = poloměr, tvar se mění s místem. */
function pytel(g, x, y, z, r, barva) {
  const P = [
      [0, 0.62],
      [0.16, 0.9],
      [0.45, 1.04],
      [0.78, 0.95],
      [1.08, 0.7],
      [1.28, 0.34],
      [1.38, 0.11],
      [1.5, 0.16],
      [1.66, 0.3]
    ],
    n = 12,
    s = x * 37 + z * 91,
    b = [];
  const bod = (i, k) => {
    const t = ((k % n) / n) * Math.PI * 2,
      [v, q] = P[i],
      f =
        q *
        (1 +
          0.07 * Math.sin(3 * t + s) +
          0.05 * Math.sin(5 * t - s * 1.7 + i) +
          (i < 6 ? 0.035 * Math.sin(9 * t + i * 2.1) : 0.2 * Math.sin(4 * t + s)));
    return [Math.cos(t) * f * r, v * r * (1 + 0.05 * Math.sin(2 * t + s)), Math.sin(t) * f * r];
  };
  g.set(barva, [0.34, 0.05]).at(x, y, z);
  for (let i = 0; i < P.length; i++)
    for (let k = 0; k <= n; k++) {
      const p = bod(i, k),
        q = new THREE.Vector3(...bod(i, k + 1)).sub(new THREE.Vector3(...bod(i, k + n - 1))),
        w = new THREE.Vector3(...bod(Math.min(i + 1, P.length - 1), k)).sub(new THREE.Vector3(...bod(Math.max(i - 1, 0), k))),
        m = w.cross(q).normalize();
      b.push(g.v(...p, m.x, m.y, m.z));
    }
  for (let i = 0; i < P.length - 1; i++)
    for (let k = 0; k < n; k++) {
      const o = i * (n + 1) + k,
        u = o + n + 1;
      g.i.push(b[o], b[u], b[o + 1], b[o + 1], b[u], b[u + 1]);
    }
  g.at();
}
const BARVY = [0x1f4f86, 0xb8941c, 0x2c6b38, 0xb5632a, 0x2b2d2f],
  X = [-2.2, -0.74, 0.72, 2.18, 3.7];
// [pootočení, posun do strany, dopředu, odklopené víko] pro každý z pěti kontejnerů
const RADY = [
  [
    [0.02, 0, 0.02, 0],
    [-0.03, 0, -0.04, 0],
    [0.01, 0, 0.05, 0],
    [0.04, 0, 0, 0],
    [-0.02, 0, 0.03, 0]
  ],
  [
    [0.05, 0, 0.08, 0.34],
    [-0.02, 0, -0.03, 0],
    [-0.05, 0.02, 0.1, 0],
    [0.02, 0, 0, 0],
    [0.03, 0, -0.05, 0]
  ],
  [
    [-0.03, 0, 0, 0],
    [0.03, 0, 0.06, 0],
    [0.02, 0, -0.05, 0],
    [-0.06, -0.02, 0.12, 0],
    [0.13, 0.04, 0.24, 0.62]
  ],
  [
    [0.03, 0, -0.04, 0],
    [-0.07, 0, 0.14, 0.4],
    [0.03, 0, 0.04, 0],
    [-0.02, 0, -0.02, 0],
    [0.05, 0, 0.05, 0]
  ]
];
function rada(k) {
  const g = new Geo();
  RADY[k].forEach(([a, dx, dz, v], i) => {
    const i0 = g.p.length,
      iv = kontejner(g, X[i], BARVY[i], i);
    posun(g, i0, iv, X[i], a, dx, dz, v);
  });
  if (k === 1) {
    krabice(g, 0, -2.3, 1.02, 0.3, 0.62, 0.46, 0.1, -0.5);
    krabice(g, 1, -2.02, 1.04, 0.22, 0.5, 0.52, -0.18, -0.35);
    krabice(g, 2, -2.46, 1.0, 0.1, 0.44, 0.5, 0.3, -0.2);
    krabice(g, 0, -3.02, 0, 0.12, 0.72, 0.58, 1.4, -0.22);
    krabice(g, 2, -3.1, 0, -0.06, 0.6, 0.44, 1.5, -0.26);
  }
  if (k === 2) {
    const C = [0.03, 0.031, 0.034];
    pytel(g, 3.52, 0.98, 0.3, 0.26, C);
    pytel(g, 3.94, 1.0, 0.22, 0.24, [0.05, 0.052, 0.06]);
    pytel(g, 4.66, 0, 0.3, 0.27, C);
    pytel(g, 4.62, 0, -0.22, 0.24, [0.06, 0.1, 0.17]);
    pytel(g, 3.72, 1.1, -0.05, 0.22, C);
  }
  if (k === 3) {
    const S = [0.52, 0.54, 0.56];
    pytel(g, -0.86, 1.0, 0.28, 0.22, S);
    pytel(g, -0.52, 1.02, 0.24, 0.2, [0.55, 0.5, 0.22]);
    pytel(g, -0.7, 1.08, 0, 0.21, S);
    krabice(g, 1, 1.46, 0, 0.56, 0.46, 0.38, 0.2, -0.3);
  }
  g.jm = 'kontejnery';
  return g;
}
/** Rozdělí stání mezi čtyři podoby podle místa; uklizených je nejvíc. */
export function kontejnery(props, L) {
  const S = [[], [], [], []];
  L.forEach(o => {
    const q = Math.abs(Math.sin(o.x * 12.9898 + o.z * 78.233) * 43758.5453) % 1;
    S[q < 0.46 ? 0 : q < 0.66 ? 1 : q < 0.84 ? 2 : 3].push(o);
  });
  S.forEach((l, k) => {
    if (l.length) props.add(rada(k), l, 170);
  });
}
