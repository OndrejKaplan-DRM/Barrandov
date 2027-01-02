// Rozmístěné předměty (lavičky, lampy, koše, poklopy…): buňky 32 m, v každé skupiny po druzích. Snímek projde jen buňky v dosahu, zahodí je naráz záběrem, zakrytím nebo malostí
// a teprve ve zbylých se ptá po kusech. Obraz a stín mají vlastní seznam: stín vrhá i to, co stojí mimo záběr nebo za rohem.
import * as THREE from 'three';
const BUNKA = 32,
  W1 = [1, 1, 1],
  ZONA = 1.1; // ZONA = mrtvá zóna dosahu (čtverec vzdálenosti): co už je vidět, zmizí až o 5 % dál

/** Seznam instancí jednoho druhu pro jednu síť; geometrii sdílí, polohy má vlastní. */
export function seznam(g0, m, n) {
  const g = new THREE.InstancedBufferGeometry();
  g.index = g0.index;
  for (const k in g0.attributes) g.setAttribute(k, g0.attributes[k]);
  const a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4),
    c = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4);
  a.setUsage(THREE.DynamicDrawUsage);
  c.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('iP', a);
  g.setAttribute('iC', c);
  g.instanceCount = 0;
  const e = new THREE.Mesh(g, m);
  e.frustumCulled = false;
  e.visible = false;
  return { e, g, a, c, n: 0, h: 0, klic: -1 };
}
const dej = (s, t) => {
  const o = s.n++ * 4,
    a = s.a.array,
    c = s.c.array,
    q = t.c || W1;
  a[o] = t.x;
  a[o + 1] = t.y;
  a[o + 2] = t.z;
  a[o + 3] = (t.a || 0) + (t.nk || 0) * 62.83185307;
  c[o] = q[0];
  c[o + 1] = q[1];
  c[o + 2] = q[2];
  c[o + 3] = t.e ?? 1;
};
const posli = s => {
  s.g.instanceCount = s.n;
  s.e.visible = s.n > 0;
  if (s.n)
    for (const b of [s.a, s.c]) {
      b.clearUpdateRanges();
      b.addUpdateRange(0, s.n * 4);
      b.needsUpdate = true;
    }
};

export class Rozmisteni {
  constructor(druhy) {
    this.I = druhy;
    this.B = [];
    const M = new Map(),
      v = new THREE.Vector3();
    druhy.forEach((I, d) => {
      const g = I.g;
      if (!I.r) {
        g.computeBoundingBox();
        const b = g.boundingBox;
        I.r = Math.hypot(Math.max(-b.min.x, b.max.x), Math.max(-b.min.z, b.max.z)) + 0.05 + 0.04 * b.max.y;
        I.y0 = b.min.y - 0.05;
        I.y1 = b.max.y + 0.05;
        I.tri = g.index.count / 3;
      }
      I.items.forEach((t, i) => {
        t.id = d * 65536 + i;
        t.vid = false;
        const k = Math.floor(t.x / BUNKA) * 65536 + Math.floor(t.z / BUNKA);
        let b = M.get(k);
        if (!b) M.set(k, (b = { box: new THREE.Box3(), S: new Map(), dos: 0, n: 0, t: 0 }));
        let s = b.S.get(I);
        if (!s) b.S.set(I, (s = []));
        s.push(t);
        b.n++;
        b.t += I.tri;
        b.dos = Math.max(b.dos, I.dist);
        b.box.expandByPoint(v.set(t.x - I.r, t.y + I.y0, t.z - I.r));
        b.box.expandByPoint(v.set(t.x + I.r, t.y + I.y1, t.z + I.r));
      });
    });
    for (const b of M.values()) this.B.push({ ...b, S: [...b.S].map(([I, L]) => ({ I, L })) });
  }
  cull(v, P, k) {
    for (const I of this.I) {
      I.o.n = 0;
      I.o.h = 7;
    }
    const z = v.vzdal;
    for (const b of this.B) {
      const db = z.call(v, b.box);
      if (db > (b.dos * k * 1.05) ** 2) {
        v.daleko(b.t);
        continue;
      }
      if (!v.box(b.box, 0, 'předměty')) {
        v.pripis(b.n, b.t);
        continue;
      }
      for (const { I, L } of b.S) {
        const d2 = (I.dist * k) ** 2;
        if (db > d2 * ZONA) {
          v.daleko(I.tri * L.length);
          continue;
        }
        const r = I.r,
          o = I.o;
        for (const t of L) {
          const x = t.x - P.x,
            y = t.z - P.z,
            d = x * x + y * y;
          if (d > (t.vid ? d2 * ZONA : d2)) {
            t.vid = false;
            v.daleko(I.tri);
            continue;
          }
          t.vid = true;
          if (v.kvadr(t.x - r, t.y + I.y0, t.z - r, t.x + r, t.y + I.y1, t.z + r, I.tri, 'předmět')) {
            dej(o, t);
            o.h = (o.h * 31 + t.id) | 0;
          }
        }
      }
    }
    for (const I of this.I) {
      const o = I.o,
        h = o.h ^ (o.n * 7919);
      if (h !== o.klic) {
        o.klic = h;
        posli(o);
      }
    }
  }
  /** Stíny předmětů do jedné kaskády. Nejvzdálenější je nedostává: její bod má skoro dva metry a lampa deset centimetrů. */
  stin(c, F, P, k) {
    for (const I of this.I) if (I.s) I.s.n = 0;
    if (c.i < 2 && P)
      for (const b of this.B) {
        const db = Math.max(b.box.min.x - P.x, 0, P.x - b.box.max.x) ** 2 + Math.max(b.box.min.z - P.z, 0, P.z - b.box.max.z) ** 2;
        if (db > (b.dos * k) ** 2 || !F.intersectsBox(b.box)) continue;
        for (const { I, L } of b.S) {
          if (!I.s || db > (I.dist * k) ** 2) continue;
          for (const t of L) if (I.s.n * 4 < I.s.a.array.length) dej(I.s, t);
        }
      }
    for (const I of this.I) if (I.s) posli(I.s);
  }
}
