// Zkouška z pohledu chodce: převzetí řízení a vystoupení nikdy nekončí ve vzduchu, lidmi se nedá projít, nohy zůstávají na zemi, svahy a schody se dají jen vyjít,
// chodci se vyhýbají sobě i překážkám, neklouzají a jdou rychlostí jako skuteční lidé.
// ke vchodům se dojde po schodech až ke dveřím, pod přístřešek se dá vejít.
// node test/chodec.mjs [rezimy,lide,teren,voda,vchody,chodci,pohyb] [kvalita]
import { open } from './h.mjs';
const co = (process.argv[2] || 'rezimy,lide,teren,voda,vchody,chodci,pohyb').split(','), q = process.argv[3] || 'usporna', MIST = +(process.env.MIST || 260);
const o = await open({ w: 640, h: 360, page: 'index.html', q, init: q => { window.requestAnimationFrame = f => { window.__dal = f; return 1; }; try { localStorage.setItem('barrandov.v1', JSON.stringify({ kval: q, dyn: false })); } catch { /* bez úložiště */ } }, iarg: q, cekej: () => window.__B?.ui && window.__dal });
const pg = o.pg, naz = [], zk = (jm, ok, d = '') => { naz.push(ok); console.log(ok ? '✓' : '✗ CHYBA', jm, d); }, ev = (f, a) => pg.evaluate(f, a);
await ev(() => {
  const B = window.__B, K = B.kam, R = B.r, r0 = R.render; window.k = (c, dolu = 1) => dispatchEvent(new KeyboardEvent(dolu ? 'keydown' : 'keyup', { code: c, key: c, bubbles: true }));
  window.tik = (n = 1, dt = .033) => { R.render = () => {}; for (let i = 0; i < n; i++) B.step(dt); R.render = r0; };
  window.postav = (x, z, yaw = 0, y) => { K.set('let'); K.p.set(x, (y ?? B.world.hAt(x, z)) + 1.7, z); K.set('pesky', { misto: [x, z] }); K.nohy = K.ground(x, z, y === undefined ? undefined : y + .5); K.p.y = K.nohy + 1.68; K.yaw = yaw; K.pitch = 0; K.v.set(0, 0, 0); };
  B.env.setLocal(2026, 5, 17, 15.4); B.env.jump = true; B.env.set('polojasno', true); tik(3);
});
if (process.env.VENCENI === '0') await ev(() => { window.__B.venceni.prirad = () => {}; });                // bez psů a kočárků, na porovnání

if (co.includes('rezimy')) {
  const d = await ev(() => {
    const B = window.__B, K = B.kam, W = B.world, O = {}, agl = () => +(K.p.y - W.hAt(K.p.x, K.p.z, K.p.y - 1)).toFixed(2);
    // prohlídka: šipka v záběru z výšky očí má člověka postavit na zem, z výšky pokračovat v letu
    O.film = []; for (let i = 0; i < K.shots.length; i++) { K.set('film', { i }); tik(20); const h = agl(); k('ArrowUp'); tik(25); k('ArrowUp', 0); O.film.push([i, h, K.mode, agl()]); }
    // vystoupení tlačítkem v kartě a konec jízdy
    const v = B.trams.list.find(v => v.pos && !v.loop && W.inHero(v.pos.x, v.pos.z)); if (v) { K.set('jizda', { target: { kind: 'tram', id: v.id } }); tik(3); B.ui.card({ kind: 'tram', id: v.id }); const t = [...document.querySelectorAll('#karta button')].find(b => /Vystoupit/.test(b.textContent)); for (let i = 0; i < 9000 && !(B.trams.list.find(q => q.id === v.id)?.open); i++) { B.env.ms += 100; B.trams.update(.1); } tik(2); t?.click(); tik(30); O.vystoupit = [!!t, K.mode, agl()]; }
    const c = B.traffic.cars.find(c => c.p && !c.bus && W.inHero(c.p.x, c.p.z)); if (c) { K.set('jizda', { target: { kind: 'auto', id: c.id } }); tik(3); K.tg = { kind: 'auto', id: -5 }; tik(20); O.lost = [K.mode, agl()]; }
    // sledování zvenku se ukončí tam, odkud se vyšlo
    postav(...K.free(-250, 60)); tik(3); const [x, z] = [K.p.x, K.p.z], w = B.walkers.A.find(w => w.st === 'walk'); K.set('sleduj', { target: { kind: 'chodec', id: w.id } }); tik(30); B.ui.card({ kind: 'chodec', id: w.id }); [...document.querySelectorAll('#karta button')].find(b => /Nechat/.test(b.textContent))?.click(); tik(5); O.sleduj = [K.mode, agl(), +Math.hypot(K.p.x - x, K.p.z - z).toFixed(1)]; document.querySelector('#rezim [data-m=let]').focus(); document.querySelector('#rezim [data-m=let]').click(); tik(10); return O;
  });
  await pg.keyboard.press('Digit3'); await ev(() => tik(3)); await pg.keyboard.press('Space'); await pg.keyboard.down('ArrowUp'); await ev(() => tik(40)); await pg.keyboard.up('ArrowUp'); d.klavesy = await ev(() => { const K = window.__B.kam; tik(20); return [K.mode, +(K.p.y - K.ground(K.p.x, K.p.z, K.nohy)).toFixed(2), document.activeElement?.id]; });
  const spatne = d.film.filter(([, h, m, a]) => h < 6 && m !== 'jizda' && (m !== 'pesky' || a > 1.9)); zk('šipka v prohlídce z výšky očí neodstartuje let', !spatne.length, `záběrů ${d.film.length}, u země ${d.film.filter(f => f[1] < 6).length}, špatně ${JSON.stringify(spatne.slice(0, 6))}`);
  zk('tlačítko Vystoupit postaví na zem', d.vystoupit?.[1] === 'pesky' && d.vystoupit[2] < 1.9, JSON.stringify(d.vystoupit)); zk('konec sledování vrátí chodce na místo', d.sleduj?.[0] === 'pesky' && d.sleduj[1] < 1.9 && d.sleduj[2] < 3, JSON.stringify(d.sleduj)); zk('po tlačítku Let a klávese 3 mezerník ani šipka nevzlétne', d.klavesy[0] === 'pesky' && d.klavesy[1] < 1.9, JSON.stringify(d.klavesy)); zk('když vůz zmizí, člověk zůstane na zemi', d.lost?.[0] === 'pesky' && d.lost[1] < 1.9, JSON.stringify(d.lost));
}

if (co.includes('lide')) {
  const d = await ev(() => {
    const B = window.__B, K = B.kam, W = B.world, A = B.walkers, O = { pokusu: 0, prosel: 0, nej: 9, zpusoby: {} }; const e = A.E.filter(e => e.ty !== 3 && e.L > 24 && !e.Y && e.hw > .9 && W.inHero(e.mx, e.mz) && Math.abs(e.mx) < 900 && Math.abs(e.mz) < 700);
    const zkus = (st, beh, bok) => {
      const E = e[(O.pokusu * 37) % e.length], s = E.L / 2, p = A.at(E, s), y = W.hAt(p[0], p[1]); K.set('let'); K.p.set(p[0], y + 20, p[1]); tik(4); for (const w of A.A) if (Math.hypot(w.x - p[0], w.z - p[1]) < 12) w.dead = true; tik(1);
      const w = A.mk({ e: E.i, d: 0, s, st: st === 'stoji' ? 'wait' : 'walk', c: 4, x: p[0], z: p[1], y, a: Math.atan2(-p[3], p[2]) }); w.qa = w; if (st === 'stoji') w.ttl = 60; if (/kocar|pes/.test(st)) B.venceni.prirad(w, st === 'pes' ? 'pes' : 'kocarek');
      const D = 4, x = p[0] + p[2] * D - p[3] * bok, z = p[1] + p[3] * D + p[2] * bok; if (!B.kolize.volno(x, z, W.hAt(x, z), .4)) { w.dead = true; return; } postav(x, z, Math.atan2(p[3], -p[2])); const y0 = K.yaw; k('ArrowUp'); if (beh) k('ShiftLeft'); let m = 9, za = false; const n0 = [K.p.x, K.p.z];
      for (let i = 0; i < 130; i++) { K.yaw = y0; tik(1); const q = A.A.find(q => q === w); if (!q) break; const dd = Math.hypot(K.p.x - w.x, K.p.z - w.z); m = Math.min(m, dd); if (dd < .30) za = true; } k('ArrowUp', 0); k('ShiftLeft', 0); w.dead = true; O.pokusu++; if (za) O.prosel++; O.nej = Math.min(O.nej, m); const kl = st + (beh ? ' běh' : ' chůze'); (O.zpusoby[kl] ??= []).push(+m.toFixed(2)); O.dosel ??= []; O.dosel.push(+Math.hypot(K.p.x - n0[0], K.p.z - n0[1]).toFixed(1));
    };
    for (let i = 0; i < 6; i++) for (const st of ['stoji', 'jde', 'kocar', 'pes']) for (const b of [0, 1]) zkus(st, b, [0, .12, -.2][i % 3]); return O;
  });
  zk('lidmi se nedá projít', d.pokusu > 12 && d.prosel === 0, `pokusů ${d.pokusu}, prošel ${d.prosel}, nejblíž ${d.nej.toFixed(2)} m ${JSON.stringify(d.zpusoby)}`); zk('člověk, do kterého vrážíš, nakonec uhne', d.dosel?.filter(v => v > 5).length >= d.pokusu * .7, JSON.stringify(d.dosel));
}

if (co.includes('teren')) {
  // náhodné rovné cesty se stisknutou šipkou nahoru: jak strmě se dá vyjít, jestli nohy sedí na zemi a jestli se nezmění režim
  const d = await ev(N => {
    const B = window.__B, K = B.kam, W = B.world, A = B.walkers, O = { m: 0, strme: [], skok: [], rezim: 0, voda: [], uvnitr: [], uvizl: 0 }; let sd = 7; const rnd = () => (sd = (sd * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
    B.stav.pauza = true; for (let i = 0; i < N; i++) {
      const E = A.E[Math.floor(rnd() * A.E.length)]; if (E.L < 3 || !W.inHero(E.mx, E.mz)) continue; const p = A.at(E, E.L * rnd()), a = rnd() * 2 * Math.PI, Y = A.vyska(E, E.L / 2, p[0], p[1]); postav(p[0], p[1], a, E.Y ? Y : undefined); tik(2); k('ArrowUp'); const H = [];
      for (let j = 0; j < 240; j++) { const x = K.p.x, z = K.p.z, y = K.nohy; tik(1); if (K.mode !== 'pesky') { O.rezim++; break; } const s = Math.hypot(K.p.x - x, K.p.z - z); O.m += s; H.push([K.p.x, K.p.z, K.nohy]);
        if (K.nohy - y > .56) O.skok.push([+K.p.x.toFixed(1), +K.p.z.toFixed(1), +(K.nohy - y).toFixed(2)]);
        const u = H.length - 13; if (u >= 0) { const h = K.nohy - H[u][2], l = Math.hypot(K.p.x - H[u][0], K.p.z - H[u][1]); if (h > .9 && h > l * 1.15 && !(O.strme.length && Math.hypot(O.strme.at(-1)[0] - K.p.x, O.strme.at(-1)[1] - K.p.z) < 6)) O.strme.push([+K.p.x.toFixed(1), +K.p.z.toFixed(1), +h.toFixed(2), +l.toFixed(2)]); }
        const st = K.roof.at(K.p.x, K.p.z); if (st > K.nohy + 2.2 && B.world.cisla.at(K.p.x, K.p.z) >= 0 && W.dum(K.p.x, K.p.z)) O.uvnitr.push([+K.p.x.toFixed(1), +K.p.z.toFixed(1)]); }
      k('ArrowUp', 0);
    } B.stav.pauza = false; K.set('let'); return O;
  }, MIST);
  zk('chůzí se nemění režim', d.rezim === 0, `${(d.m / 1000).toFixed(1)} km chůze`); zk('po strmé stěně se nedá vyjít', d.strme.length === 0, `míst ${d.strme.length}: ${JSON.stringify(d.strme.slice(0, 14))}`); zk('žádný krok nevyskočí o víc než 0,55 m', d.skok.length === 0, `${d.skok.length} ${JSON.stringify(d.skok.slice(0, 8))}`);
}

if (co.includes('voda')) {
  const d = await ev(() => {
    const B = window.__B, K = B.kam, W = B.world, O = { reka: [], bazen: [] }; let sd = 11; const rnd = () => (sd = (sd * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff; B.stav.pauza = true;
    const zkus = (x, z, druh) => {
      const v = B.hladina(x, z), r = { p: [Math.round(x), Math.round(z)] }; K.set('let'); K.set('pesky', { misto: [x, z] }); K.p.set(x, v.y + .3, z); K.nohy = v.y - 1.4; tik(6); r.nad = +(K.p.y - v.y).toFixed(2); r.plave = !!K.vod?.plave; r.brodi = +(K.vod?.brodi ?? -1).toFixed(2); r.ven = 0; r.m = 0;
      for (let s = 0; s < 8 && !r.ven; s++) { K.p.set(x, v.y + .3, z); K.nohy = v.y - 1.4; K.v.set(0, 0, 0); K.zeme = true; tik(2); K.yaw = s * Math.PI / 4; k('ArrowUp'); for (let i = 0; i < 900 && K.vod; i++) { const a = K.p.x, b = K.p.z; tik(1); if (K.vod?.plave) r.m = Math.max(r.m, Math.hypot(K.p.x - a, K.p.z - b) / .033); } k('ArrowUp', 0); tik(8); if (!K.vod && K.mode === 'pesky') r.ven = [s, +(K.p.y - W.hAt(K.p.x, K.p.z, K.nohy)).toFixed(2)]; } r.m = +r.m.toFixed(2); O[druh].push(r);
    };
    for (let i = 0, n = 0; i < 60000 && n < 5; i++) { const x = W.X0 + 60 + rnd() * (W.wx - 120), z = W.Z0 + 60 + rnd() * (W.wz - 120), v = B.hladina(x, z); if (v?.druh === 0 && v.kraj > 3.5 && v.kraj < 8) { n++; zkus(x, z, 'reka'); } }
    for (const b of (B.props.hladiny || []).slice(0, 5)) zkus(b.x, b.z, 'bazen'); B.stav.pauza = false; K.set('let'); return O;
  });
  zk('v řece se plave, po hladině se nechodí', d.reka.length > 2 && d.reka.every(r => r.plave && r.nad > .05 && r.nad < .35 && r.m < 1.3), JSON.stringify(d.reka)); zk('z vody se dá vylézt', [...d.reka, ...d.bazen].every(r => r.ven), JSON.stringify(d.bazen));
}

if (co.includes('vchody')) {
  // 90 vchodů různých typů a počtu schodů: z 5 m rovně ke dveřím, nohy na podestě, tělo nejvýš 60 cm od dveří
  const r = await ev(() => {
    const B = window.__B, K = B.kam, W = B.world, L = B.vchody.L.filter(v => v.t !== 1 && W.inHero(v.x, v.z)), O = [], ty = {}; const U = B.vozy; B.traffic.cars.length = 0;
    for (const v of L.map((v, i) => [(i * 7919) % 997, v]).sort((a, b) => a[0] - b[0]).map(q => q[1])) {
      const kl = v.t + '/' + v.n; if ((ty[kl] = (ty[kl] || 0) + 1) > (v.t === 2 ? 14 : 12)) continue; const s = Math.sin(v.a), c = Math.cos(v.a), D = 2.2 + v.n * .31 + 1.6, x = v.x + s * D, z = v.z + c * D, zp = W.hAt(x, z); if (!B.kolize.volno(x, z, zp, .35)) { ty.zatarasene = (ty.zatarasene || 0) + 1; continue; }
      window.postav(x, z, Math.atan2(c, -s) + Math.PI / 2 * 0); K.yaw = Math.atan2(c, -s); window.tik(3); window.k('KeyW'); window.tik(170 + v.n * 16); window.k('KeyW', 0); window.tik(3); const dx = K.p.x - v.x, dz = K.p.z - v.z, zb = dx * s + dz * c, bok = dx * c - dz * s; O.push([v.t, v.n, +zb.toFixed(2), +bok.toFixed(2), +(K.nohy - v.y).toFixed(2), +v.x.toFixed(1), +v.z.toFixed(1), +(v.y - zp).toFixed(2), +(v.zved || 0).toFixed(2)]);
    } ty.zvednute = B.vchody.L.filter(v => v.zved).length; return { O, ty };
  });
  const jadro = r.O.filter(q => q[5] > -1950 && q[5] < 900), spatne = jadro.filter(q => q[2] > (q[0] === 3 ? .8 : 1.15) || (q[0] !== 2 && Math.abs(q[4]) > .12));
  zk('ke dveřím se dojde po schodech na podestu', spatne.length <= jadro.length * .08, `${jadro.length - spatne.length} z ${jadro.length}; ${JSON.stringify(r.ty)}; nedošlo [typ, schodů, zbývá m, stranou, výška proti podestě, x, z, převýšení]: ${JSON.stringify(spatne.slice(0, 14))}`);
}
if (co.includes('chodci')) {
  const d = await ev(() => {
    const B = window.__B, K = B.kam, W = B.world, A = B.walkers, O = []; for (const [jm, x, z] of [['Tilleho náměstí', 160, 60], ['Lamačova', -250, 20], ['Chaplinovo náměstí', 172, -148], ['Poliklinika', -560, -160], ['u školy', -900, 420]]) {
      B.env.setLocal(2026, 5, 17, 16.4); B.env.jump = true; K.set('let'); K.p.set(x, W.hAt(x, z) + 24, z); tik(20, .05); const S = { jm, n: 0, prekryv: 0, dvoj: new Set(), prekazka: 0, kde: [], klouz: [], rych: [], skok: 0, vozovka: 0, sekund: 0, otoc: 0 }, pred = new Map();
      for (let i = 0; i < 1500; i++) { B.env.ms += 50; B.simulate(.05, .05); const L = A.A.filter(w => Math.hypot(w.x - x, w.z - z) < 110); for (let a = 0; a < L.length; a++) { const w = L[a], p = pred.get(w.id); S.n++; S.sekund += .05;
        if (i % 4 === 0) { for (let b = a + 1; b < L.length; b++) { const q = L[b], dd = Math.hypot(q.x - w.x, q.z - w.z); if (dd < .42 && Math.abs(q.y - w.y) < 1 && !w.sr && !q.sr && w.st !== 'sit' && q.st !== 'sit') { S.prekryv += .2; const t = [w, q].map(g => g.st + (g.vud ? '+' : '') + (g.wx ? ' čeká' : (g.v || 0) < .15 ? ' stojí' : '') + (g.stranou ? ' stranou' : g.ust ? ' ust' : '')).sort().join(' × ') + (w.vud === q || q.vud === w ? ' spolu' : ''); (S.druhy ??= {})[t] = (S.druhy[t] || 0) + 1; S.dvoj.add(Math.min(w.id, q.id) + '-' + Math.max(w.id, q.id)); } }
          if (w.st === 'walk') { const [vx, vz] = B.kolize.vytlac(w.x, w.z, .2, w.y, 1.7, .3, K.auta.call({ ...K, B, p: w, ap: null, pad: null }, true)); if (Math.hypot(vx - w.x, vz - w.z) > .06) { S.prekazka += .2; if (S.kde.length < 400) S.kde.push([w.x, w.z, w.id]); } } }
        if (p && p[5] === i - 1 && !w.sr) { const s = Math.hypot(w.x - p[0], w.z - p[1]) / .05; if (w.st === 'walk' && s > .1) { if (Math.abs(w.sk || 0) < .06 && !(w.wx || w.stuj > 0)) S.rych.push(s); const cl = B.people.clip(w.k, w.cl), an = cl.v ? (w.t - p[2]) * B.people.speed(w.k, w.cl) * w.sc / .05 : 0; S.klouz.push(Math.abs(s - an)); } if (s > 14) { S.skok++; if ((S.sk ??= []).length < 5) S.sk.push([w.st, +(s * .05).toFixed(2), +p[0].toFixed(1), +p[1].toFixed(1), +(w.y - p[3]).toFixed(2), w.uh ? 'uh' : w.ust ? 'ust' : p[4]]); } }
        pred.set(w.id, [w.x, w.z, w.t, w.y, w.st, i]); } }
      const kv = (L, f) => { L.sort((a, b) => a - b); return +(L[Math.floor(L.length * f)] ?? 0).toFixed(2); }; const mista = []; for (const c of S.kde) if (!mista.some(m => Math.hypot(m[0] - c[0], m[1] - c[1]) < 2.5)) mista.push([+c[0].toFixed(1), +c[1].toFixed(1)]);
      O.push({ jm, lidi: +(S.n / 1500).toFixed(0), prekryv: +(S.prekryv / S.sekund * 100).toFixed(2), dvojic: S.dvoj.size, prekazka: +(S.prekazka / S.sekund * 100).toFixed(2), mist: mista.length, mista: mista.slice(0, 8), rych: [kv(S.rych, .05), kv(S.rych, .5), kv(S.rych, .95)], klouz: [kv(S.klouz, .5), kv(S.klouz, .95)], skok: S.skok, sk: S.sk, druhy: S.druhy });
    } return O;
  });
  for (const r of d) console.log('  ', JSON.stringify(r)); const s = f => d.reduce((a, r) => a + f(r), 0) / d.length, m = f => Math.max(...d.map(f));
  zk('chodci neprocházejí sebou', s(r => r.prekryv) < .3, `překryv ${s(r => r.prekryv).toFixed(2)} % času, dvojic ${d.map(r => r.dvojic)}`); zk('chodci neprocházejí překážkami', s(r => r.prekazka) < .3, `${s(r => r.prekazka).toFixed(2)} % času, míst ${d.map(r => r.mist)}`);
  /* u osmi lidí kolísá medián o 0,3 m/s, u stovky o 0,1: mez podle počtu (3 směrodatné odchylky), přísně se hlídá průměr všech míst */ const vz = d.reduce((a, r) => a + r.lidi, 0), rs = d.reduce((a, r) => a + r.lidi * r.rych[1], 0) / vz;
  zk('rychlost chůze jako ve skutečnosti', rs > 1.12 && rs < 1.5 && d.filter(r => r.lidi > 7).every(r => Math.abs(r.rych[1] - 1.25) < .1 + .94 / Math.sqrt(r.lidi) && r.rych[2] < 3.6), `průměr mediánů ${rs.toFixed(2)} m/s ` + JSON.stringify(d.map(r => [r.lidi, ...r.rych]))); zk('nohy neklouzají', m(r => r.klouz[0]) < .08 && m(r => r.klouz[1]) < .35, JSON.stringify(d.map(r => r.klouz))); zk('nikdo neposkočí', m(r => r.skok) === 0, JSON.stringify(d.map(r => r.skok)));
}

if (co.includes('pohyb')) {
  const d = await ev(() => {
    const B = window.__B, K = B.kam, W = B.world, A = B.walkers, O = {}, E = A.E.filter(e => e.L > 40 && !e.Y && e.hw > 1 && e.ty !== 3 && W.inHero(e.mx, e.mz)).map(e => { const a = A.at(e, 4), b = A.at(e, e.L - 4); return [Math.abs(W.hAt(a[0], a[1]) - W.hAt(b[0], b[1])) / e.L, e]; }).sort((a, b) => a[0] - b[0]);
    const jdi = (e, beh, n = 100) => { const p = A.at(e, 6); postav(p[0], p[1], Math.atan2(-p[3], p[2])); let kr = 0; const s0 = K.on.step; K.on.step = () => kr++; k('ArrowUp'); if (beh) k('ShiftLeft'); tik(30); const x = K.p.x, z = K.p.z; kr = 0; tik(n); const s = Math.hypot(K.p.x - x, K.p.z - z); k('ArrowUp', 0); k('ShiftLeft', 0); K.on.step = s0; return [+(s / (n * .033)).toFixed(2), +(kr / (n * .033)).toFixed(2), +(s / Math.max(1, kr)).toFixed(2)]; };
    O.chuze = E.slice(0, 6).map(([, e]) => jdi(e, 0, 60)); O.beh = E.slice(0, 6).map(([, e]) => jdi(e, 1, 45)); const p = A.at(E[0][1], 12); postav(p[0], p[1]); tik(5); const y = K.nohy; k('Space'); let m = 0, n = 0; tik(1); k('Space', 0); for (; n < 90; n++) { m = Math.max(m, K.nohy - y); tik(1); if (K.zeme) break; } O.skok = [+m.toFixed(2), +(n * .033).toFixed(2)]; O.oci = +(K.p.y - K.nohy).toFixed(2); return O;
  }); console.log('  ', JSON.stringify(d)); const md = L => [...L].sort((a, b) => a[0] - b[0])[L.length >> 1];
  const c = md(d.chuze), b = md(d.beh); zk('chůze: rychlost a délka kroku', c[0] > 1.3 && c[0] < 2.1 && c[2] > .6 && c[2] < .95, `${c[0]} m/s, ${c[1]} kroku/s, krok ${c[2]} m`); zk('běh: rychlost a délka kroku', b[0] > 3.5 && b[0] < 5.5 && b[2] > 1.1 && b[2] < 1.8, `${b[0]} m/s, ${b[1]} kroku/s, krok ${b[2]} m`); zk('výskok jako člověk', d.skok[0] > .3 && d.skok[0] < .65, `${d.skok[0]} m za ${d.skok[1]} s`);
}
console.log(naz.every(Boolean) ? 'VŠE V POŘÁDKU' : `CHYB ${naz.filter(v => !v).length} z ${naz.length}`, o.errs.length ? 'hlášky: ' + o.errs.slice(0, 4).join(' | ') : ''); await o.close(); process.exit(naz.every(Boolean) ? 0 : 1);
