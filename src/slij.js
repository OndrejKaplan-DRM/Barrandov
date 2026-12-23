// Slévání sítí sousedních buněk do jedné: místo stovek malých dávek kreslí grafika desítky větších
import * as THREE from 'three';

// D = [{ g: geometrie, M: matice do světa, od, po: rozsah indexů }]; výsledek má polohy jako čísla s plovoucí čárkou vůči bodu o
export function slij(D, o) {
  let nv = 0, ni = 0;
  const U = D.map(({ g, od = 0, po = g.index.count }) => {
    const I = g.index.array, m = new Int32Array(g.getAttribute('position').count).fill(-1), R = new Uint32Array(po - od), z = nv; let k = 0;
    for (let i = od; i < po; i++) { const v = I[i]; if (m[v] < 0) m[v] = k++; R[i - od] = m[v] + z; }
    nv += k; ni += R.length; return { m, R, z };
  });
  const G = new THREE.BufferGeometry();
  for (const jm of Object.keys(D[0].g.attributes)) {
    const a0 = D[0].g.attributes[jm], n = a0.itemSize, pol = jm === 'position', T0 = (a0.isInterleavedBufferAttribute ? a0.data.array : a0.array).constructor;
    const T = pol || (n * T0.BYTES_PER_ELEMENT) % 4 && !a0.normalized ? Float32Array : T0, A = new T(nv * n);
    D.forEach(({ g, M }, p) => {
      const a = g.attributes[jm], S = a.isInterleavedBufferAttribute ? a.data.array : a.array, st = a.isInterleavedBufferAttribute ? a.data.stride : n, of = a.offset || 0, { m, z } = U[p], e = M.elements;
      for (let v = 0; v < m.length; v++) {
        if (m[v] < 0) continue; const s = v * st + of, d = (z + m[v]) * n; for (let c = 0; c < n; c++) A[d + c] = S[s + c];
        if (pol) { const x = S[s], y = S[s + 1], w = S[s + 2]; A[d] = e[0] * x + e[4] * y + e[8] * w + e[12] - o.x; A[d + 1] = e[1] * x + e[5] * y + e[9] * w + e[13] - o.y; A[d + 2] = e[2] * x + e[6] * y + e[10] * w + e[14] - o.z; }
      }
    });
    G.setAttribute(jm, new THREE.BufferAttribute(A, n, a0.normalized));
  }
  const I = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni); let q = 0; for (const u of U) { I.set(u.R, q); u.od = q; q += u.R.length; }
  G.userData.casti = U.map(u => [u.od, u.R.length]);                                 // rozsahy indexů po položkách: jde z nich udělat výřez beze změny dat
  G.setIndex(new THREE.BufferAttribute(I, 1)); return G;
}
// výřez jedné položky slité sítě (sdílí data na grafice), s vlastní obalovou koulí pro ořez
export function vyrez(G, k, koule) { const g = new THREE.BufferGeometry(); for (const n in G.attributes) g.setAttribute(n, G.attributes[n]); g.setIndex(G.index); g.setDrawRange(...G.userData.casti[k]); g.boundingSphere = koule; return g; }
// pevná síť ve světě: bez automatických matic a ořezu, o to se stará volající
export function pevna(G, m, o, poradi) { const e = new THREE.Mesh(G, m); e.matrixAutoUpdate = false; e.matrix.makeTranslation(o.x, o.y, o.z); e.matrixWorld.copy(e.matrix); e.frustumCulled = false; e.renderOrder = poradi; return e; }
// seskupí položky s indexy buněk i, j do bloků n × n
export function bloky(L, n) { const B = new Map(); for (const c of L) { const k = Math.floor(c.i / n) + ',' + Math.floor(c.j / n); (B.get(k) || B.set(k, []).get(k)).push(c); } return [...B.values()]; }
export const obal = L => L.reduce((b, c) => b.union(c.box), L[0].box.clone());
