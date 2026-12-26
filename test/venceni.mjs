// Zkouška psů a kočárků: pes na vodítku nedojde dál, než sahá, nechodí zdmi, auty ani lidmi, drží se země a mimo vozovku; kočárek nejede po schodech ani zdí;
// počty podle hodiny, rychlosti a podíl čichání proti měření. node test/venceni.mjs [kvalita] [minut]
import { open } from './h.mjs';
const q = process.argv[2] || 'usporna', MIN = +(process.argv[3] || 4);
const o = await open({ w: 480, h: 270, page: 'index.html', q, init: q => { window.requestAnimationFrame = f => { window.__dal = f; return 1; }; try { localStorage.setItem('barrandov.v1', JSON.stringify({ kval: q, dyn: false })); } catch { /* bez úložiště */ } }, iarg: q, cekej: () => window.__B?.ready && window.__B?.kam });
const pg = o.pg, naz = [], zk = (jm, ok, d = '') => { naz.push(ok); console.log(ok ? '✓' : '✗ CHYBA', jm, d); }, ev = (f, a) => pg.evaluate(f, a);
await ev(() => { const B = window.__B, K = B.kam, R = B.r, r0 = R.render; window.tik = (n = 1, dt = .05) => { R.render = () => {}; for (let i = 0; i < n; i++) B.step(dt); R.render = r0; }; window.postav = (x, z) => { K.set('let'); K.p.set(x, B.world.hAt(x, z) + 1.7, z); K.set('pesky', { misto: [x, z] }); K.nohy = K.ground(x, z); K.p.y = K.nohy + 1.68; }; B.env.setLocal(2026, 5, 17, 15.4); B.env.jump = true; B.env.set('polojasno', true); tik(3); });
// kolik jich je v kterou hodinu
const h = await ev(() => { const B = window.__B, V = B.venceni, O = []; postav(-160, 40); for (const h of [7, 10.5, 15, 22.5]) { B.env.setLocal(2026, 5, 17, h); B.walkers.A.forEach(w => { w.dead = true; }); tik(4); B.walkers.init = false; let a = 0, p = 0, k = 0; for (let i = 0; i < 12; i++) { tik(20, .1); const A = B.walkers.A.filter(w => w.st === 'walk'); a += A.length; p += A.filter(w => w.psi).length; k += A.filter(w => w.koc).length; } O.push([h, Math.round(a / 12), +(p / a).toFixed(3), +(k / a).toFixed(3)]); } return O; });
zk('podíl lidí se psem a s kočárkem podle hodiny', h.every(([t, , p, k]) => p > .02 && p < .5 && k < .16 && (t < 20 || k < .03)), h.map(([t, n, p, k]) => `${t} h: ${n} lidí, pes ${(p * 100).toFixed(0)} %, kočárek ${(k * 100).toFixed(0)} %`).join('; '));
// samí pejskaři a kočárky
const d = await ev(MIN => {
  const B = window.__B, V = B.venceni, W = B.walkers, K = B.kolize; B.env.setLocal(2026, 5, 17, 15); const p0 = V.prirad; let n = 0; V.prirad = function (w) { return p0.call(this, w, n++ % 3 ? 'pes' : 'kocarek'); }; W.A.forEach(w => { w.dead = true; }); W.init = false; tik(5);
  const S = { pesS: 0, zed: 0, auto: 0, lide: 0, vozovka: 0, vzduch: 0, dlouhe: 0, maxl: 0, cich: 0, sed: 0, noha: 0, stoj: 0, vp: [], vk: [], kS: 0, kzed: 0, kschod: 0, kvzduch: 0, skok: 0, otoc: 0, mist: [] }, G = [[-160, 40], [250, -150], [330, -120], [-600, 480], [30, -200], [740, -480]], mim = m => { if (S.mist.filter(q => q[0] === m[0]).length < 9 && !S.mist.some(q => q[0] === m[0] && Math.hypot(q[1] - m[1], q[2] - m[2]) < 1.5)) S.mist.push(m); /* od každého druhu jen různá místa */ };
  for (const [x, z] of G) {
    postav(x, z); W.A.forEach(w => { w.dead = true; }); W.init = false; tik(40, .1); const pred = new Map();
    for (let i = 0; i < MIN * 60 / .1 / G.length; i++) {
      tik(1, .1);
      for (const d of V.L) {
        const w = d.w, P = B.cam.position; if ((d.x - P.x) ** 2 + (d.z - P.z) ** 2 > 12000 || w.life < 3) continue; S.pesS++; const m = B.psi.M[d.b], kx = d.x + Math.cos(d.a) * d.pul * .8, kz = d.z - Math.sin(d.a) * d.pul * .8, c = Math.cos(w.a), s = -Math.sin(w.a), l = Math.hypot(kx - (w.x + c * .22 - s * .25), kz - (w.z + s * .22 + c * .25)) - d.l; S.maxl = Math.max(S.maxl, l); if (l > .35) S.dlouhe++;
        if (!K.volno(d.x, d.z, d.y, d.r * .6)) { S.zed++; mim(['zeď', +d.x.toFixed(1), +d.z.toFixed(1), d.st]); } const A = W.V.auta(d.x, d.z), [ax, az] = K.vytlac(d.x, d.z, .06, d.y, .5, .24, A); if (Math.hypot(ax - d.x, az - d.z) > .05) { S.auto++; mim(['auto', +d.x.toFixed(1), +d.z.toFixed(1), d.st]); }
        for (const q of W.A) if (Math.hypot(q.x - d.x, q.z - d.z) < .22 && Math.abs(q.y - d.y) < 1) { S.lide++; break; } const e = w.st === 'walk' && W.E[w.e]; if (e && e.ty === 0 && B.world.vozovka(d.x, d.z) && !B.world.vozovka(w.x, w.z)) S.vozovka++; const g = B.world.hAt(d.x, d.z, d.y + .45); if (Math.abs(g - d.y) > .16) { S.vzduch++; mim(['výška', +d.x.toFixed(1), +d.z.toFixed(1), +(d.y - g).toFixed(2)]); }
        if (d.kl === 3 || d.kl === 4) S.cich++; if (d.kl === 5) S.sed++; if (d.kl === 6) S.noha++; if (d.kl === 0) S.stoj++; const r = pred.get(d.id); if (r) { if (Math.hypot(d.x - r[0], d.z - r[1]) > .55) { S.skok++; mim(['skok', +d.x.toFixed(1), +d.z.toFixed(1), d.st, +Math.hypot(d.x - r[0], d.z - r[1]).toFixed(2)]); } } pred.set(d.id, [d.x, d.z, d.a]);
      }
      for (const w of W.A) if (w.st === 'walk' && w.v > .5 && W.E[w.e].ty !== 1) { if (w.psi) S.vp.push(w.v); if (w.koc) S.vk.push(w.v); }
      for (const k of V.K) { const w = k.w; if ((w.life ?? 0) < 3) continue; S.kS++; if (W.E[w.e]?.ty === 1) S.kschod++; const c = Math.cos(k.a), s = -Math.sin(k.a), [x, z] = K.vytlac(k.x + c * .1, k.z + s * .1, .24, k.y, 1, .2, W.V.auta(k.x, k.z)); if (Math.hypot(x - k.x - c * .1, z - k.z - s * .1) > .06) { S.kzed++; mim(['kočárek zeď', +k.x.toFixed(1), +k.z.toFixed(1)]); } const g = B.world.hAt(k.x, k.z, k.y + .4); if (Math.abs(g - k.y) > .14) S.kvzduch++; }
    }
  }
  V.prirad = p0; const st = L => { const m = L.reduce((a, b) => a + b, 0) / L.length; return [+m.toFixed(2), +Math.sqrt(L.reduce((a, b) => a + (b - m) ** 2, 0) / L.length).toFixed(2), L.length]; }; S.vp = st(S.vp); S.vk = st(S.vk); S.zap = V.zapsano; return S;
}, MIN);
const pc = (a, b = d.pesS) => +(100 * a / Math.max(1, b)).toFixed(2); console.log('  pozorování psů', d.pesS, 'kočárků', d.kS, JSON.stringify(d.zap));
zk('vodítko se nenatáhne', pc(d.dlouhe) < 1 && d.maxl < 1.6, `přes 35 cm ${pc(d.dlouhe)} %, nejvíc ${d.maxl.toFixed(2)} m`); zk('pes neprojde zdí ani autem', pc(d.zed) < .4 && pc(d.auto) < .4, `zeď ${pc(d.zed)} %, auto ${pc(d.auto)} %`); zk('pes neprojde člověkem', pc(d.lide) < .8, pc(d.lide) + ' %');
zk('pes se drží země', pc(d.vzduch) < 1.5, pc(d.vzduch) + ' %'); zk('pes nevbíhá do vozovky, když člověk jde po chodníku', pc(d.vozovka) < 2.5, pc(d.vozovka) + ' %'); zk('pes neskáče', pc(d.skok) < .05, d.skok + '×');
zk('čichá asi 12 % času (Westgarth a kol. 2010)', pc(d.cich) > 5 && pc(d.cich) < 22, `čichá ${pc(d.cich)} %, sedí ${pc(d.sed)} %, zvednutá noha ${pc(d.noha)} %, stojí ${pc(d.stoj)} %`); zk('rychlost chůze se psem 1,19 ± 0,22 m/s (PMC11002884)', Math.abs(d.vp[0] - 1.19) < .16, d.vp.join(' ')); zk('rychlost s kočárkem 0,9–1,25 m/s', d.vk[0] > .9 && d.vk[0] < 1.25, d.vk.join(' '));
zk('kočárek nejede po schodech', d.kschod === 0, d.kschod + '×'); zk('kočárek nejede zdí ani autem', pc(d.kzed, d.kS) < 1.5, pc(d.kzed, d.kS) + ' %'); zk('kočárek stojí na zemi', pc(d.kvzduch, d.kS) < 1.5, pc(d.kvzduch, d.kS) + ' %');
console.log('  místa', JSON.stringify(d.mist)); console.log([...new Set(o.errs)].slice(0, 4).join('\n').slice(0, 1500)); await o.close(); console.log(naz.every(Boolean) ? 'VŠE V POŘÁDKU' : 'CHYBY: ' + naz.filter(x => !x).length); process.exit(naz.every(Boolean) ? 0 : 1);
