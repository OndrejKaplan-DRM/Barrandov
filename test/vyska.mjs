// Nikdo se nevznáší: celá síť chodníků po čtvrt metru. Chodec musí stát na povrchu, výška nesmí skákat (v cestě ani v uzlu)
// a kočárek musí být na úrovni člověka i na povrchu. Kočárky a psi se zkoušejí skutečným kódem (venceni.usad).
// node test/vyska.mjs [výstup.json]
import { open } from './h.mjs'; import fs from 'fs';
const MEZ = { uzel: 0, skok: 20, visi: 5, kocarek: 1, zive: .05 };           // visi v metrech z 203 km sítě, zive v procentech času; meze smějí jen klesat
const o = await open({ w: 320, h: 180, q: 'usporna', page: 'index.html', init: () => { window.requestAnimationFrame = f => { window.__dal = f; return 1; }; }, cekej: () => window.__B?.ui && window.__dal });
const r = await o.pg.evaluate(async () => {
  const { vrstvy, prubeh } = await import('/js/vyskysite.js'), B = __B, W = B.world, K = B.walkers, V = { uzel: [], skok: [], visi: [], kocarek: [] }, S = { metru: 0, prubeh: 0, sKocarkem: 0 }, { abs, min, max } = Math;
  const y = (e, s, l = 0) => { const p = K.at(e, s), x = p[0] - p[3] * l, z = p[1] + p[2] * l; return [K.vyska(e, s, x, z), x, z, p]; }, dej = (k, ...v) => V[k].push(v.map(q => typeof q === 'number' ? +q.toFixed(2) : q));
  K.adj.forEach((A, n) => { const H = A.map(([i, k]) => [i, y(K.E[i], k ? K.E[i].L : 0)[0]]); if (H.length < 2) return; const h = H.map(q => q[1]), d = max(...h) - min(...h); if (d > .45) dej('uzel', d, ...K.N[n], H.map(q => q[0] + ':' + q[1].toFixed(2)).join(' ')); });
  const fk = { dr: 0, d: 0 }, ven = Object.create(B.venceni);
  for (const e of K.E) {
    if (e.L < .3 || e.nejde) continue; S.metru += e.L; if (e.V) S.prubeh += e.L; const n = Math.ceil(e.L / .25), ds = e.L / n, lze = e.ty !== 1 && !(e.sklon > .22); if (lze) S.sKocarkem += e.L;
    const P = e.V ? K.V.hned(e) : null, slepa = s => min(K.adj[e.a].length < 2 ? s : 9, K.adj[e.b].length < 2 ? e.L - s : 9) < 1.2;
    for (const q of [-1, 0, 1]) { const l0 = q * max(0, e.hw - .45); let a = null, vi = 0, vm = 0, vb = null;
      for (let i = 0; i <= n; i++) { const s = e.L * i / n, k = P ? Math.round(s / e.L * (P.n - 1)) : 0, l = P ? min(P.hi[k], max(P.lo[k], l0)) : l0, [h, x, z, p] = y(e, s, l); if (a !== null && abs(h - a) > .42 + ds) dej('skok', abs(h - a), x, z, e.i, e.ty, q); a = h;
        const d = min(...vrstvy(W, x, z).map(v => abs(v - h))); if (d > .3) { vi += ds / 3; if (d > vm) { vm = d; vb = [x, z]; } }
        if (lze && !q && !slepa(s)) for (const sm of [0, Math.PI]) { const w = { x, y: h, z, a: Math.atan2(-p[3], p[2]) + sm, v: 1 }; fk.w = w; ven.usad(fk); const g = min(...vrstvy(W, fk.x, fk.z).map(v => abs(v - fk.y))); if (abs(fk.y - h) > .6 || g > .45) dej('kocarek', abs(fk.y - h), g, x, z, e.i, e.ty); } }
      if (vi > 0) dej('visi', vi, vm, ...vb, e.i, e.ty, q); } }
  // a naživo: u lávek a podchodů, každý třetí dospělý s kočárkem; kde by kdo visel nebo jel jinde než jeho kočárek
  const Z = { n: 0, zle: 0, koc: 0 }; B.env.setLocal(2026, 5, 17, 16); B.env.set('jasno', true); V.zive = []; for (const [x, z] of [[-1103, 735], [150, 433], [312, 131], [430, -240], [720, -355], [-770, 313], [30, -225], [-177, 668]]) {
    B.cam.position.set(x, W.hAt(x, z) + 3, z); K.A = []; K.sit.clear(); B.venceni.K = []; B.venceni.L = []; K.init = false; K.lp = null; for (let t = 0; t < 700; t++) { K.update(.1, .1); if (t % 50 === 0) for (const w of K.A) if (w.st === 'walk' && !w.koc && !w.psi && w.id % 3 === 0 && B.people.M.lide[w.k].kind < 2) B.venceni.prirad(w, 'kocarek');
      if (t % 5 === 0) for (const w of K.A) { if (!['walk', 'par', 'free'].includes(w.st)) continue; Z.n++; const d = min(...vrstvy(W, w.x, w.z).map(v => abs(v - w.y))), k = w.koc ? abs(w.koc.y - w.y) : 0; if (w.koc) Z.koc++; if (d > .45 || k > .6) { Z.zle++; dej('zive', d, k, w.x, w.z, w.y, w.st, w.e ?? '', t); } } } }
  return { V, S, Z, vysky: B.vysky }; });
await o.close(); if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify(r)); const { V, S } = r, m = { uzel: V.uzel.length, skok: V.skok.length, visi: +V.visi.reduce((a, v) => a + v[0], 0).toFixed(1), kocarek: V.kocarek.length, zive: +(r.Z.zle / r.Z.n * 100).toFixed(3) }; console.log('naživo vzorků', r.Z.n, 'z toho s kočárkem', r.Z.koc);
console.log('síť', Math.round(S.metru), 'm, s dopočteným průběhem', Math.round(S.prubeh), 'm', JSON.stringify(r.vysky), ', pro kočárek', Math.round(S.sKocarkem), 'm'); let zle = o.errs.length;
for (const k in MEZ) { const ok = m[k] <= MEZ[k]; zle += !ok; console.log(ok ? '✓' : '✗', k, m[k], '(mez', MEZ[k] + ')'); const L = V[k].sort((a, b) => b[k === 'visi' ? 1 : 0] - a[k === 'visi' ? 1 : 0]); for (const v of L.slice(0, ok ? 3 : 14)) console.log('    ', v.join(' ')); }
if (o.errs.length) console.log('✗ chyby stránky', o.errs.slice(0, 4)); process.exit(zle ? 1 : 0);
