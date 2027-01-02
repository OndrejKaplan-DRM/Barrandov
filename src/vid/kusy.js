// Velká síť rozdělená na kusy: jedním voláním se nakreslí jen ty, které prošly viditelností, seřazené od nejbližšího (co je za nimi, už grafika nepočítá).
// Používá cestu three.js pro hromadné kreslení (WEBGL_multi_draw); kde rozšíření chybí, three.js kusy nakreslí po jednom a obraz je stejný.
import * as THREE from 'three';
import { pevna } from './../slij.js';

/** Seřadí indexy sítě do čtverců krok × krok podle těžiště trojúhelníku. Obal každého kusu se počítá ze všech jeho vrcholů, ne ze čtverce, takže dlouhá stěna nepřečnívá ven. o = posun sítě ve světě. */
export function rozdel(G, o, krok, od = 0, po = G.index.count, M = null) {
  const I = G.index.array,
    a = G.getAttribute('position'),
    S = a.isInterleavedBufferAttribute ? a.data.array : a.array,
    st = a.isInterleavedBufferAttribute ? a.data.stride : a.itemSize,
    of = a.offset || 0,
    e = M ? M.elements : null,
    n = (po - od) / 3,
    kl = new Int32Array(n),
    D = new Map();
  const X = e ? v => S[v * st + of] * e[0] + e[12] : v => S[v * st + of] + o.x,
    Y = e ? v => S[v * st + of + 1] * e[5] + e[13] : v => S[v * st + of + 1] + o.y,
    Z = e ? v => S[v * st + of + 2] * e[10] + e[14] : v => S[v * st + of + 2] + o.z;
  for (let t = 0; t < n; t++) {
    const i = od + t * 3,
      p = I[i],
      q = I[i + 1],
      r = I[i + 2],
      x = (X(p) + X(q) + X(r)) / 3,
      z = (Z(p) + Z(q) + Z(r)) / 3,
      k = Math.floor(x / krok) * 65536 + Math.floor(z / krok);
    let d = D.get(k);
    if (!d) D.set(k, (d = { n: 0, i: D.size }));
    d.n++;
    kl[t] = d.i;
  }
  const K = [...D.values()],
    z = new Int32Array(K.length);
  let s = 0;
  K.forEach((d, i) => {
    z[i] = s;
    d.od = od + s * 3;
    d.po = d.n * 3;
    s += d.n;
    d.box = new THREE.Box3();
  });
  const J = I.slice(od, po),
    b = K.map(() => [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]);
  for (let t = 0; t < n; t++) {
    const k = kl[t],
      c = z[k]++,
      B = b[k];
    for (let j = 0; j < 3; j++) {
      const v = J[t * 3 + j];
      I[od + c * 3 + j] = v;
      const x = X(v),
        y = Y(v),
        w = Z(v);
      if (x < B[0]) B[0] = x;
      if (y < B[1]) B[1] = y;
      if (w < B[2]) B[2] = w;
      if (x > B[3]) B[3] = x;
      if (y > B[4]) B[4] = y;
      if (w > B[5]) B[5] = w;
    }
  }
  K.forEach((d, i) => {
    const B = b[i];
    d.box.min.set(B[0], B[1], B[2]);
    d.box.max.set(B[3], B[4], B[5]);
    d.x = (B[0] + B[3]) / 2;
    d.z = (B[2] + B[5]) / 2;
  });
  return K;
}
/** Hotovou síť přepne na kreslení po kusech (seznam plní napln). */
export function naKusy(e, kapacita) {
  e.isBatchedMesh = true;
  e._multiDrawStarts = new Int32Array(kapacita);
  e._multiDrawCounts = new Int32Array(kapacita);
  e._multiDrawCount = 0;
  e._colorsTexture = null;
  e._matricesTexture = undefined;
  e._indirectTexture = undefined;
  e.visible = false;
  return e;
}
/** Síť, která kreslí seznam kusů. Materiál smí mít jen sítě téhle třídy: three.js překládá pro hromadné kreslení zvláštní program a střídání by ho přepínalo. */
export function sitKusu(G, m, o, poradi, kapacita) {
  return naKusy(pevna(G, m, o, poradi), kapacita);
}
const V = [];
/** Vybere z kusů K ty viditelné, seřadí je od nejbližšího (smer = -1 od nejvzdálenějšího, pro průhledné) a zařadí ke kreslení. nech(k) = false kus vynechá. */
export function vyber(e, K, vid, P, jm, smer = 1, nech = null) {
  let n = 0;
  for (const k of K) {
    if (nech && !nech(k)) continue;
    if (vid.box(k.box, k.po / 3, jm)) {
      const b = k.box,
        x = Math.max(b.min.x - P.x, 0, P.x - b.max.x),
        y = Math.max(b.min.y - P.y, 0, P.y - b.max.y),
        z = Math.max(b.min.z - P.z, 0, P.z - b.max.z);
      k.d = (x * x + y * y + z * z) * smer;
      V[n++] = k;
    }
  }
  V.length = n;
  if (n > 1) V.sort((a, b) => a.d - b.d);
  return napln(e, V, n);
}
/** Kusy v záběru slunce do stínové sítě. */
export function stin(e, K, F, nech = null) {
  let n = 0;
  for (const k of K) if ((!nech || nech(k)) && F.intersectsBox(k.box)) V[n++] = k;
  V.length = n;
  return napln(e, V, n);
}
/** Kolik trojúhelníků je v kusech. */
export const trojKusu = K => {
  let t = 0;
  for (const k of K) t += k.po;
  return t / 3;
};
/** Naplní seznam ke kreslení; sousední kusy spojí. L = kusy, n = kolik jich platí. */
export function napln(e, L, n) {
  if (n > e._multiDrawStarts.length) {
    e._multiDrawStarts = new Int32Array(n * 2);
    e._multiDrawCounts = new Int32Array(n * 2);
  }
  const B = e.geometry.index.array.BYTES_PER_ELEMENT,
    S = e._multiDrawStarts,
    C = e._multiDrawCounts;
  let c = 0,
    konec = -1;
  for (let i = 0; i < n; i++) {
    const k = L[i];
    if (k.od === konec) C[c - 1] += k.po;
    else {
      S[c] = k.od * B;
      C[c++] = k.po;
    }
    konec = k.od + k.po;
  }
  e._multiDrawCount = c;
  e.visible = c > 0;
  return c;
}
