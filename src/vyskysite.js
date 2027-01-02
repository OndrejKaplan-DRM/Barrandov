// Výška cest pro chodce: po kterém povrchu cesta vede, když je jich nad sebou víc (terén, mostovka, rampa podchodu, podesta)
// Bod po bodu to poznat nejde: rampa podchodu leží pod „přikrytým“ terénem a mostovka nad ním. Hledá se proto souvislá cesta bez skoků:
// pro každou cestu nejlevnější průchod povrchy (Viterbi) a mezi cestami se přes společné uzly dohodne, kdo je na které úrovni (min-sum).
const { abs, max, min, ceil, hypot, floor } = Math, KROK = .5, STEJNE = .06;
const SKLON = [.42, 1.0, .30, .25];                                          // běžný sklon podle druhu: cesta, schody, podél silnice, přechod
/** Všechny pochozí výšky v bodě, terén první. */
export function vrstvy(W, x, z) {
  const g = W.hAt(x, z, -1e6), L = [g], c = W.poch?.get(floor(x / 4) * 4096 + floor(z / 4)); if (!c) return L; const P = W.pochP;
  for (const t of c) {
    const ax = P[t], az = P[t + 2], bx = P[t + 3] - ax, bz = P[t + 5] - az, cx = P[t + 6] - ax, cz = P[t + 8] - az, D = bx * cz - cx * bz, px = x * 100 - ax, pz = z * 100 - az, e = (px * cz - cx * pz) / D, f = (bx * pz - px * bz) / D;
    if (!(e >= -.01 && f >= -.01 && e + f <= 1.01)) continue; const h = (P[t + 1] + e * (P[t + 4] - P[t + 1]) + f * (P[t + 7] - P[t + 1])) / 100; if (!L.some(q => abs(q - h) < STEJNE)) L.push(h);
  }
  return L;
}
/** Cena úseku mezi dvěma výškami: co je nad běžný sklon, platí se čtyřicetkrát. */
const cena = (a, b, ds, sk) => { const d = abs(a - b), m = d - sk * ds - .19; return d * .05 + (m > 0 ? m * 40 : 0); };
export function vyskySite(B, K) {
  const W = B.world, N = K.N, H = N.map(([x, z]) => vrstvy(W, x, z)), hr = []; let nej = 0;
  for (const e of K.E) {
    if (e.L < .01) continue; const n = max(1, ceil(e.L / KROK)), ds = e.L / n, V = []; let vic = !!e.Y; for (let i = 0; i <= n; i++) { const p = K.at(e, e.L * i / n), L = vrstvy(W, p[0], p[1]); V.push(L); if (L.length > 1 && L.some(h => abs(h - L[0]) > .3)) vic = true; }
    let m = 0; if (e.ty !== 1) for (let i = 2; i <= n; i++) m = max(m, abs(V[i][0] - V[i - 2][0]) / (2 * ds)); e.sklon = m; e.nejde = m > 1.3; /* skála, ne pěšina */
    if (!vic && H[e.a].length < 2 && H[e.b].length < 2) continue; hr.push({ e, n, ds, V });
  }
  // předběžná výška z výroby dat (lávky, podchody) je jen nápověda
  const napoveda = (e, s) => { if (!e.Y) return null; const S = e.s; let i = 0; while (i < S.length - 2 && S[i + 1] < s) i++; return e.Y[i] + (e.Y[i + 1] - e.Y[i]) * max(0, min(1, (s - S[i]) / (S[i + 1] - S[i] || 1))); };
  const pruchod = (q, od, zpet) => { // nejnižší cena do každé výšky posledního bodu, když začíná v od
    const { e, n, ds, V } = q, sk = SKLON[e.ty] ?? .42; let C = V[0].map(h => cena(od, h, .3, sk)); const O = zpet && [];
    const nap = (h, i) => { const y = napoveda(e, e.L * i / n); return y === null ? 0 : min(1.5, abs(h - y)) * .6 * ds; };
    for (let i = 1; i <= n; i++) { const D = V[i].map(() => 1e9), o = []; V[i].forEach((h, j) => { V[i - 1].forEach((g, k) => { const c = C[k] + cena(g, h, ds, sk); if (c < D[j]) { D[j] = c; o[j] = k; } }); D[j] += nap(h, i) + (j ? .004 : 0); }); C = D; O?.push(o); } return { C, O };
  };
  for (const q of hr) { const A = H[q.e.a], Z = H[q.e.b], sk = SKLON[q.e.ty] ?? .42; q.M = A.map(a => { const { C } = pruchod(q, a), L = q.V[q.n]; return Z.map(z => min(...C.map((c, j) => c + cena(L[j], z, .3, sk)))); }); q.z = [Z.map(() => 0), A.map(() => 0)]; }     // z[0] = zpráva do uzlu b, z[1] = do uzlu a
  const U = new Map(); for (const q of hr) for (const [n, k] of [[q.e.a, 1], [q.e.b, 0]]) (U.get(n) || U.set(n, []).get(n)).push([q, k]);
  const vira = (n, krome) => { const o = H[n].map((h, i) => i ? .01 : 0); for (const [q, k] of U.get(n) || []) if (q !== krome) q.z[k].forEach((v, i) => { o[i] += v; }); return o; };
  for (let it = 0; it < 60; it++) { let zm = 0; for (const q of hr) { const a = vira(q.e.a, q), b = vira(q.e.b, q), nb = H[q.e.b].map((_, j) => min(...a.map((v, i) => v + q.M[i][j]))), na = H[q.e.a].map((_, i) => min(...b.map((v, j) => v + q.M[i][j]))); for (const [o, k] of [[nb, 0], [na, 1]]) { const m = min(...o); o.forEach((v, i) => { const w = min(60, v - m); zm = max(zm, abs(w - q.z[k][i])); q.z[k][i] = w; }); } } nej = it; if (zm < 1e-3) break; }
  const y = new Map(), uzel = n => { if (!y.has(n)) { const v = vira(n); y.set(n, H[n][v.indexOf(min(...v))]); } return y.get(n); };
  for (const q of hr) { const { e, n, ds, V } = q, a = uzel(e.a), b = uzel(e.b), sk = SKLON[e.ty] ?? .42, { C, O } = pruchod(q, a, true); let j = 0, m = 1e9; C.forEach((c, k) => { const v = c + cena(V[n][k], b, .3, sk); if (v < m) { m = v; j = k; } }); const Yv = new Float32Array(n + 1); for (let i = n; i >= 0; i--) { Yv[i] = V[i][j]; if (i) j = O[i - 1][j]; } e.V = Yv; /* prudkost a skoky podle skutečného průběhu; kde kus povrchu chybí, tudy lidé nechodí */ let s2 = 0, sc = 0; for (let i = 1; i <= n; i++) { sc = max(sc, abs(Yv[i] - Yv[i - 1]) - sk * ds); if (i > 1) s2 = max(s2, abs(Yv[i] - Yv[i - 2]) / (2 * ds)); } e.sklon = e.ty === 1 ? 0 : s2; e.nejde = sc > .62 || e.sklon > 1.15; /* STRMO v chodec.js */
    /* kočárek jede metr před člověkem: kde mu v zatáčce u hrany chybí povrch, tudy s ním lidé nechodí */ if (e.ty !== 1 && e.sklon <= .22) for (let i = 0; i <= n; i++) { const p = K.at(e, e.L * i / n); if ([-1, 1].some(f => { const [a, b] = [.60, 1.24].map(d => vrstvy(W, p[0] + p[2] * d * f, p[1] + p[3] * d * f).map(h => h - Yv[i]).sort((u, v) => abs(u) - abs(v))[0]); return abs(a) > .38 || abs(b) > .38 || abs(a - b) > .34; })) { e.sklon = .3; break; } } }
  const X = K.E.filter(e => e.nejde); return { hran: hr.length, kol: nej + 1, nejde: X.length, metru: Math.round(X.reduce((a, e) => a + e.L, 0)) };
}
/** Výška cesty v místě s: z dopočteného průběhu, nebo null, když je cesta prostá. */
export const prubeh = (e, s) => { const V = e.V; if (!V) return null; const u = max(0, min(1, s / e.L)) * (V.length - 1), i = min(V.length - 2, floor(u)); return V[i] + (V[i + 1] - V[i]) * (u - i); };
