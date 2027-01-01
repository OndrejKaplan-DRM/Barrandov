// Zlevní dálku: hrubá úroveň povrchu a staveb bez zbytečně drobných trojúhelníků a ještě hrubší bloky pro velkou vzdálenost.
// node daleko.mjs [složka dat] ; pouští se po exp_povrch.py a stavby.py, podruhé nad týmiž daty nic nedělá.
// Proč: v hrubé úrovni povrchu byla třetina trojúhelníků pod 0,05 m² (kraje ploch), u staveb zábradlí po tyčích, která z 300 m nikdo nevidí.
import fs from 'fs'; import zlib from 'zlib'; import { createRequire } from 'module';
import { rozbalPovrch, rozbalStavby, zabal } from '../../src/rozbal.js';
const { MeshoptSimplifier: S, MeshoptEncoder: E } = createRequire('/home/claude/barrandov/gen/npm/')('meshoptimizer'); await S.ready; await E.ready;
const D = (process.argv[2] || (process.env.BARRANDOV_WEB || '/home/claude/barrandov/web') + '/data').replace(/\/?$/, '/'), cti = f => fs.readFileSync(D + f, 'latin1');
const MEZ = { povrch: .15, blok: 1, stavby: .2, stavbyDal: 1 };                 // dovolená odchylka tvaru [m]
const b64 = u => zlib.gzipSync(u, { level: 9 }).toString('base64'), rozb = s => new Uint8Array(zlib.gunzipSync(Buffer.from(s, 'base64')));
const sklad = (jm, P) => { const h = {}; let t = '', o = 0; for (const [k, u] of P) { const s = b64(u); h[k] = [o, s.length]; t += s; o += s.length; } fs.writeFileSync(D + jm + '.txt', JSON.stringify(h) + '\n' + t); return o; };
const FL = ['ErrorAbsolute', 'Permissive'];

// --- povrch: druh plochy je v N[2], přechod mezi druhy má vysokou cenu, aby se kraje silnic neposunuly víc než tvar
function zjPovrch(P, A, I, mez) { const [R] = S.simplifyWithAttributes(I, P, 3, A, 3, [.2, .2, 2], null, 0, mez, [...FL, 'LockBorder']); return R; }
function ulozPovrch(P, N, I, m) { // P v celých krocích uint16 × 3
  const R = Uint32Array.from(I), [mapa, n] = E.reorderMesh(R, true, false), p = new Uint16Array(n * 3), q = new Int8Array(n * 4);
  for (let v = 0; v < mapa.length; v++) { const w = mapa[v]; if (w === 0xffffffff) continue; for (let c = 0; c < 3; c++) p[w * 3 + c] = P[v * 3 + c]; for (let c = 0; c < 4; c++) q[w * 4 + c] = N[v * 4 + c]; }
  m.t += R.length / 3; const u = new Uint8Array(q.buffer); return zabal([n, R.length / 3], n, [...[0, 1, 2].map(c => [p, 3, c]), [new Uint16Array(n), 1, 0]], [0, 1, 2, 3].map(c => [u, 4, c]), R, 2);
}
function povrch() {
  const j = JSON.parse(cti('povrch.json')); if (j.zj) return console.log('povrch už zjednodušený je'); const b = rozb(cti('povrch2.bin.txt')), casti = [], B = new Map(), m0 = { t: 0 }, m1 = { t: 0 }, m2 = { t: 0 }; let o = 0;
  for (const c of j.bunky) {
    const g = rozbalPovrch(b, c[2]), P = new Float32Array(g.n * 3), Pc = new Uint16Array(g.n * 3), A = new Float32Array(g.n * 3); m0.t += g.t;
    for (let v = 0; v < g.n; v++) for (let q = 0; q < 3; q++) { Pc[v * 3 + q] = g.P[v * 4 + q]; P[v * 3 + q] = g.P[v * 4 + q] / (q === 1 ? 200 : 500); A[v * 3 + q] = q < 2 ? g.N[v * 4 + q] / 127 : g.N[v * 4 + 2]; }
    const R = zjPovrch(P, A, Uint32Array.from(g.I), MEZ.povrch), u = ulozPovrch(Pc, g.N, R, m1); c[2] = o; o += u.length; casti.push(u);
    const k = Math.floor(c[0] / 4) + '_' + Math.floor(c[1] / 4); (B.get(k) || B.set(k, []).get(k)).push([c, g, R]);
  }
  fs.writeFileSync(D + 'povrch2.bin.txt', b64(Buffer.concat(casti)));
  const bl = [];
  for (const [k, L] of B) { // blok 4 × 4 buněk: společné kraje buněk se svaří, takže se dají zjednodušit; venkovní kraj zůstane, aby seděl k sousedům
    const [bi, bj] = k.split('_').map(Number), V = new Map(), P = [], N = [], I = [];
    for (const [c, g, R] of L) { const m = new Int32Array(g.n).fill(-1), dx = (c[0] - bi * 4) * 12800, dz = (c[1] - bj * 4) * 12800; for (const v of R) { if (m[v] < 0) { const x = Math.round(g.P[v * 4] / 5) + dx, y = g.P[v * 4 + 1], z = Math.round(g.P[v * 4 + 2] / 5) + dz, kl = `${x},${y},${z},${g.N[v * 4 + 2]}`; let q = V.get(kl); if (q === undefined) { V.set(kl, q = P.length / 3); P.push(x, y, z); N.push(...g.N.subarray(v * 4, v * 4 + 4)); } m[v] = q; } I.push(m[v]); } }
    const Pf = Float32Array.from(P, (x, i) => x / (i % 3 === 1 ? 200 : 100)), A = new Float32Array(P.length); for (let v = 0; v < P.length / 3; v++) { A[v * 3] = N[v * 4] / 127; A[v * 3 + 1] = N[v * 4 + 1] / 127; A[v * 3 + 2] = N[v * 4 + 2]; }
    bl.push([k, ulozPovrch(P, N, zjPovrch(Pf, A, Uint32Array.from(I), MEZ.blok), m2)]);
  }
  j.zj = MEZ.povrch; fs.writeFileSync(D + 'povrch.json', JSON.stringify(j)); const v = sklad('p_dalka', bl);
  console.log(`povrch: hrubá úroveň ${m0.t} → ${m1.t} △ (${(fs.statSync(D + 'povrch2.bin.txt').size / 1e6).toFixed(1)} MB), dálka ${m2.t} △ v ${bl.length} blocích (${(v / 1e6).toFixed(1)} MB)`);
}

// --- stavby: neprůhledná část se zjednoduší, průhledná (pletivo, sklo) zůstane; pro velkou dálku jen neprůhledná
function zjStavby(g, mez, m, jenPevne) {
  const P = new Float32Array(g.n * 3), A = new Float32Array(g.n * 6); for (let v = 0; v < g.n; v++) { for (let c = 0; c < 3; c++) { P[v * 3 + c] = g.P[v * 4 + c] / 200; A[v * 6 + c] = g.N[v * 4 + c] / 127; } A[v * 6 + 3] = g.N[v * 4 + 3]; A[v * 6 + 4] = g.Q[v * 2] / 200; A[v * 6 + 5] = g.Q[v * 2 + 1] / 200; }
  const pev = [], dr = [], dal = mez > .5; for (let q = 0; q < g.to; q++) (g.N[g.I[q * 3] * 4 + 3] > 21 ? dr : pev).push(g.I[q * 3], g.I[q * 3 + 1], g.I[q * 3 + 2]); m.z += g.t;
  const [R] = pev.length ? S.simplifyWithAttributes(Uint32Array.from(pev), P, 3, A, 6, [.1, .1, .1, 3, .02, .02], null, 0, mez, [...FL, 'Prune']) : [[]], O = [...R, ...(dal ? [] : dr)], to = O.length / 3; if (!jenPevne) for (let q = g.to * 3; q < g.t * 3; q++) O.push(g.I[q]); if (!O.length) return null;
  return prepocti(g, O, to, m);
}
function prepocti(g, O, to, m) { // nové vrcholy popořadě podle prvního použití
  const mapa = new Int32Array(g.n).fill(-1), I = new Uint32Array(O.length); let n = 0; O.forEach((v, i) => { if (mapa[v] < 0) mapa[v] = n++; I[i] = mapa[v]; });
  const P = new Uint16Array(n * 3), Q = new Uint16Array(n * 2), N = new Uint8Array(n * 4), C = new Uint8Array(n * 4); for (let v = 0; v < g.n; v++) { const w = mapa[v]; if (w < 0) continue; for (let c = 0; c < 3; c++) P[w * 3 + c] = g.P[v * 4 + c]; for (let c = 0; c < 2; c++) Q[w * 2 + c] = g.Q[v * 2 + c]; for (let c = 0; c < 4; c++) { N[w * 4 + c] = g.N[v * 4 + c]; C[w * 4 + c] = g.C[v * 4 + c]; } }
  m.do += O.length / 3; return zabal([n, O.length / 3, to], n, [[P, 3, 0], [P, 3, 1], [P, 3, 2], [Q, 2, 0], [Q, 2, 1]], [...[0, 1, 2, 3].map(c => [N, 4, c]), ...[0, 1, 2, 3].map(c => [C, 4, c])], I, 3);
}
function stavby() {
  const t = cti('s_hrube.txt'), i0 = t.indexOf('\n') + 1, H = JSON.parse(t.slice(0, i0)); if (Object.keys(H).some(k => k[0] === 'f')) return console.log('stavby už zjednodušené jsou'); const m1 = { z: 0, do: 0 }, m2 = { z: 0, do: 0 }, P = [];
  for (const [k, [o, l]] of Object.entries(H)) { const g = rozbalStavby(rozb(t.substr(i0 + o, l))), a = zjStavby(g, MEZ.stavby, m1, false), b = zjStavby(g, MEZ.stavbyDal, m2, true); if (a) P.push([k, a]); if (b) P.push(['f' + k.slice(1), b]); }
  const v = sklad('s_hrube', P); console.log(`stavby: hrubá úroveň ${m1.z} → ${m1.do} △, dálka ${m2.do} △ (${(v / 1e6).toFixed(1)} MB)`);
}
povrch(); stavby();
