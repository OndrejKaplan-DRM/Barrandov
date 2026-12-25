// Zkouška srážek: vozy se nepřekrývají, zavřenými dveřmi se neprojde, auta a tramvaje brzdí a koho nestihnou, toho srazí; chodci nejsou duchové.
// node test/srazky.mjs [den,dvere,tram,auto,chodci] [kvalita]
import { open } from './h.mjs';
const co = (process.argv[2] || 'den,dvere,tram,auto,chodci').split(','), q = process.argv[3] || 'usporna';
const o = await open({ w: 640, h: 360, page: 'index.html', q, init: q => { window.requestAnimationFrame = f => { window.__dal = f; return 1; }; try { localStorage.setItem('barrandov.v1', JSON.stringify({ kval: q, dyn: false })); } catch { /* bez úložiště */ } }, iarg: q, cekej: () => window.__B?.ui && window.__dal });
const pg = o.pg, naz = [], zk = (jm, ok, d = '') => { naz.push(ok); console.log(ok ? '✓' : '✗ CHYBA', jm, d); };
await pg.evaluate(() => {
  const B = window.__B, K = B.kam, R = B.r; window.k = (c, dolu = 1) => dispatchEvent(new KeyboardEvent(dolu ? 'keydown' : 'keyup', { code: c, key: c, bubbles: true }));
  const r0 = R.render; window.tik = (n = 1, dt = .033) => { R.render = () => {}; for (let i = 0; i < n; i++) B.step(dt); R.render = r0; };
  window.naKolej = (v, ds, bok = 0) => { const a = B.trams.at(v.k, v.s + ds), b = B.trams.at(v.k, v.s + ds - 1), l = Math.hypot(a.x - b.x, a.z - b.z) || 1, dx = (a.x - b.x) / l, dz = (a.z - b.z) / l; return [a.x - dz * bok, a.z + dx * bok, Math.atan2(-dz, dx), a.y]; };
  window.postav = (x, z, y, yaw = 0) => { K.set('let'); K.p.set(x, y + 1.7, z); K.set('pesky', { misto: [x, z] }); K.nohy = K.ground(x, z, y + .5); K.p.y = K.nohy + 1.68; K.yaw = yaw; K.pitch = 0; K.v.set(0, 0, 0); };
  // skříně vozů jako natočené obdélníky; dva se kryjí, když je neoddělí žádná z jejich čtyř os (0,1 m se odpouští)
  const osy = o => { const c = Math.cos(o.a), s = Math.sin(o.a); return [[c, -s], [s, c]]; }, pul = (o, [x, z]) => { const [u, v] = osy(o); return Math.abs(u[0] * x + u[1] * z) * (o.l / 2 - .05) + Math.abs(v[0] * x + v[1] * z) * (o.w / 2 - .05); };
  const dotyk = (a, b) => { let m = 9; for (const n of [...osy(a), ...osy(b)]) { const d = Math.abs((a.x - b.x) * n[0] + (a.z - b.z) * n[1]) - pul(a, n) - pul(b, n); if (d >= 0) return 0; m = Math.min(m, -d); } return Math.abs(a.y - b.y) < 3 ? m : 0; };
  window.skrine = v => B.trams.parts(v).map(([, f, b, , l]) => { const p = B.trams.at(v.k, v.s - f + b), q = B.trams.at(v.k, v.s - f - b); return p && q && { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2, z: (p.z + q.z) / 2, a: Math.atan2(-(p.z - q.z), p.x - q.x), l, w: 2.48 }; }).filter(Boolean);
  window.kryti = L => { const T = L.map(v => [v, skrine(v)]), O = []; for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) { const p = T[i][0].pos, r = T[j][0].pos; if (!p || !r || Math.hypot(p.x - r.x, p.z - r.z) > 70) continue; let m = 0; for (const a of T[i][1]) for (const b of T[j][1]) m = Math.max(m, dotyk(a, b)); if (m > 0) O.push([T[i][0], T[j][0], m]); } return O; };
  B.env.setLocal(2026, 5, 17, 10.4); B.env.jump = true; B.env.set('polojasno', true); tik(3);
});
const ev = (f, a) => pg.evaluate(f, a);

if (co.includes('den')) {
  const d = await ev(() => {
    const B = window.__B, M = B.trams, cars = B.traffic.cars; B.traffic.cars = []; const O = { n: 0, vozu: 0, dvojic: new Map(), zp: [], druhe: 0, skok: 0, nejv: 0 }, pos = new Map(); B.env.setLocal(2026, 5, 17, 4.3); M.update(.5);
    for (let i = 0; i < 20.2 * 3600; i++) {
      B.env.ms += 1000; M.update(1); for (const v of M.list) { const p = pos.get(v.trip.car + '/' + v.trip.kind), a = M.at(v.k, v.s); if (p && a && i - p[3] < 2) { const s = Math.hypot(a.x - p[0], a.z - p[1]); if (s > 24) { O.skok++; if ((O.ks ??= []).length < 8) O.ks.push([v.k, Math.round(v.s), Math.round(s), B.env.local().h.toFixed(3), !!v.loop, p[2], v.id]); } } if (a) pos.set(v.trip.car + '/' + v.trip.kind, [a.x, a.z, v.k, i]); O.nejv = Math.max(O.nejv, v.v); }
      if (i % 5) continue; O.vozu += M.list.length; O.n++; for (const v of M.list) if (v.zp > 0) { O.zp.push(v.zp); if (v.zp > 200 && (O.dl ??= []).length < 6 && !O.dl.some(d => d[0] === v.id)) O.dl.push([v.id, v.k, Math.round(v.s), Math.round(v.zp), v.trip.l, B.env.local().h.toFixed(3)]); } for (const [a, b, dd] of kryti(M.list)) { const k = a.id + '-' + b.id; if (!O.dvojic.has(k)) O.dvojic.set(k, [B.env.local().h.toFixed(3), a.k, Math.round(a.s), b.k, Math.round(b.s), dd.toFixed(1), !!a.loop, !!b.loop, a.id, b.id]); }
      for (const z of M.zp.values()) if (z.ps) O.druhe++;
    }
    B.traffic.cars = cars; O.zp.sort((a, b) => a - b); const p = f => Math.round(O.zp[Math.floor(O.zp.length * f)] || 0); return { ...O, dvojic: [...O.dvojic.values()], zp: [p(.5), p(.9), p(.99), p(.99999)], podil: O.zp.length / O.vozu };
  });
  zk('tramvaje se celý den nepřekryjí', d.dvojic.length === 0, `dvojic ${d.dvojic.length}, průměrně ${(d.vozu / d.n).toFixed(1)} vozů`); for (const x of d.dvojic.slice(0, 12)) console.log('   ', JSON.stringify(x));
  zk('žádný vůz neposkočí', d.skok === 0, `skoků ${d.skok} ${JSON.stringify(d.ks || '')}`); if (d.dl) console.log('   dlouhá zpoždění', JSON.stringify(d.dl)); zk('zpoždění se dohání', d.zp[2] < 150, `zpožděných ${(d.podil * 100).toFixed(1)} %, medián ${d.zp[0]} s, 90 % ${d.zp[1]} s, 99 % ${d.zp[2]} s, nejvíc ${d.zp[3]} s; druhých míst v zastávce ${d.druhe}`); zk('rychlost do 60 km/h', d.nejv < 18.5, (d.nejv * 3.6).toFixed(0) + ' km/h');
}

if (co.includes('dvere')) {
  // vůz ve skutečné zastávce: nejdřív zavřené dveře, pak otevřené
  const d = await ev(() => {
    const B = window.__B, K = B.kam, M = B.trams, O = {}; B.env.setLocal(2026, 5, 17, 10.2); B.env.jump = true; tik(2);
    const cekej = (f, n = 4000) => { for (let i = 0; i < n; i++) { const v = M.list.find(f); if (v) return v; B.env.ms += 250; M.update(.25); } return null; }, vNaZ = v => !v.loop && v.dwell && v.i > 0 && v.i < v.trip.o.length - 1 && B.world.inHero(v.pos.x, v.pos.z) && !v.zp;
    let v = cekej(v => vNaZ(v) && !v.open && v.V === 0); if (!v) return { chyba: 'vůz nenalezen' }; const id = v.id, ja = () => M.list.find(q => q.id === id); B.stav.pauza = true;
    const D = B.srazky.uDveri(v, v.old ? 11.6 : 13.02); postav(D.x + D.nx * 1.2, D.z + D.nz * 1.2, D.y, Math.atan2(D.nz, -D.nx)); tik(2); const [bx, bz] = [K.p.x, K.p.z]; k('KeyW'); tik(90); k('KeyW', 0); tik(2);
    const osa = () => { const w = ja(), a = M.at(w.k, w.s - (w.old ? 11.6 : 13.02)); return Math.hypot(K.p.x - a.x, K.p.z - a.z); }; O.zavrene = [K.mode, +osa().toFixed(2), +Math.hypot(K.p.x - bx, K.p.z - bz).toFixed(2)]; const dopad = document.querySelector('#hlas span'); k('KeyE'); k('KeyE', 0); tik(1); O.eZavrene = [K.mode, dopad.textContent];
    B.stav.pauza = false; for (let i = 0; i < 400 && !ja()?.open; i++) { B.env.ms += 100; M.update(.1); } O.otevrelo = !!ja()?.open; B.stav.pauza = true; tik(1);
    postav(D.x + D.nx * 1.2, D.z + D.nz * 1.2, D.y, Math.atan2(D.nz, -D.nx)); k('KeyW'); tik(60); k('KeyW', 0); O.otevrene = [K.mode, K.tg?.kind, K.seat, K.sedi && +K.sedi.u.toFixed(1), K.sedi && +K.sedi.o.toFixed(2)];
    if (K.mode === 'jizda') { // uvnitř: do uličky, pak ke dveřím a ven; potom totéž se zavřenými
      k('KeyW'); tik(40); k('KeyW', 0); O.uvnitr = +K.sedi.o.toFixed(2); K.ly += Math.PI; k('KeyW'); let n = 0; while (K.mode === 'jizda' && n++ < 140) tik(1); k('KeyW', 0); O.ven = [K.mode, +osa().toFixed(2), n];
      const s = K.p.clone(); tik(10); O.venku = +s.distanceTo(K.p).toFixed(2); B.stav.pauza = false; K.set('jizda', { target: { kind: 'tram', id } }); K.sedi = { u: v.old ? 11.6 : 13.02, o: 0 }; for (let i = 0; i < 900 && ja()?.open; i++) { B.env.ms += 100; M.update(.1); } B.stav.pauza = true; tik(2);
      const w = ja(), a = B.srazky.uDveri(w, K.sedi.u); K.ly = Math.atan2(-a.nz, a.nx) - a.a; k('KeyW'); tik(120); k('KeyW', 0); O.zevnitr = [K.mode, +K.sedi.o.toFixed(2), !!ja()?.open]; k('KeyE'); k('KeyE', 0); O.eZevnitr = [K.mode, dopad.textContent];
    }
    B.stav.pauza = false; K.set('let'); return O;
  });
  console.log('  ', JSON.stringify(d)); zk('zavřenými dveřmi se nedá projít', d.zavrene?.[0] === 'pesky' && d.zavrene[1] > 1.5 && d.zavrene[2] < 1.6, JSON.stringify(d.zavrene)); zk('E u zavřených dveří nenastoupí', d.eZavrene?.[0] === 'pesky' && /zavřen/.test(d.eZavrene[1]), d.eZavrene?.[1]);
  zk('otevřenými dveřmi se vejde', d.otevrene?.[0] === 'jizda' && d.otevrene[2] === 'vuz', JSON.stringify(d.otevrene)); zk('otevřenými dveřmi se vyjde', d.ven?.[0] === 'pesky' && d.ven[1] > 1.4 && d.venku < .3, JSON.stringify([d.ven, d.venku])); zk('zevnitř zavřené dveře nepustí', d.zevnitr?.[0] === 'jizda' && d.zevnitr[1] < .85 && !d.zevnitr[2] && d.eZevnitr[0] === 'jizda', JSON.stringify([d.zevnitr, d.eZevnitr]));
}

if (co.includes('tram')) {
  const d = await ev(() => {
    const B = window.__B, K = B.kam, M = B.trams, O = {}, cekej = f => { for (let i = 0; i < 6000; i++) { const v = M.list.find(f); if (v) return v; B.env.ms += 250; M.update(.25); } return null; }, jede = (v, a = 11) => !v.loop && v.v > a && !v.zp && B.world.inHero(v.pos.x, v.pos.z) && M.at(v.k, v.s + 60)?.t === '.' && M.at(v.k, v.s)?.t === '.' && v.trip.o.length - v.i > 3;
    B.env.setLocal(2026, 5, 17, 11.1); B.env.jump = true; tik(2); const hl = () => document.querySelector('#hlas span').textContent;
    // 1) člověk stojí 90 m před vozem: řidič zvoní a zastaví
    let v = cekej(v => jede(v)), id = v.id, ja = () => M.list.find(q => q.id === id), [x, z, a, y] = naKolej(v, 90); postav(x, z, y, a + Math.PI); let zv = 0; const b0 = B.zvuk.bell; B.zvuk.bell = () => { zv++; }; let n = 0, nej = 1e9; const v0 = v.v;
    for (; n < 900 && ja()?.v > .05; n++) { tik(1); const w = ja(), p = M.at(w.k, w.s); nej = Math.min(nej, Math.hypot(p.x - K.p.x, p.z - K.p.z)); } O.zastavi = { v0: +v0.toFixed(1), odstup: +nej.toFixed(1), zvoni: zv, s: +(n * .033).toFixed(1), stoji: +(ja()?.v ?? 9).toFixed(2), rezim: K.mode, pad: !!K.pad };
    tik(90); const w = ja(); O.ceka = [+w.v.toFixed(2), +(w.zp || 0).toFixed(1)]; K.set('let'); K.p.y += 30; tik(400); O.pokracuje = [+(ja()?.v ?? -1).toFixed(1), +(ja()?.zp || 0).toFixed(1)];
    // 2) vstoupí 14 m před jedoucí vůz: nestihne
    B.env.jump = true; v = cekej(v => jede(v, 10) && v.id !== id); id = v.id; [x, z, a, y] = naKolej(v, 14); postav(x, z, y, a + Math.PI); const h0 = B.srazky.nehody; let smin = 9; for (n = 0; n < 200 && !K.pad; n++) tik(1); O.srazil = { v0: +v.v.toFixed(1), nehod: B.srazky.nehody - h0, pad: !!K.pad, hlaska: hl(), za: +(n * .033).toFixed(2) };
    for (n = 0; n < 60; n++) { tik(1); smin = Math.min(smin, K.p.y - K.nohy); } O.lezi = +smin.toFixed(2); for (n = 0; n < 160 && K.pad; n++) tik(1); tik(40); O.potom = { rezim: K.mode, pad: !!K.pad, naTrati: B.props.onTrack(K.p.x, K.p.z, 2.5), vyska: +(K.p.y - K.nohy).toFixed(2), fade: +getComputedStyle(document.querySelector('#zaver')).opacity };
    // 3) vypnuté srážky: vůz zabrzdí nebo odtlačí, nikdo neupadne
    B.srazky.zap = false; v = cekej(v => jede(v, 10) && v.id !== id && !v.zp); id = v.id; [x, z, a, y] = naKolej(v, 12); postav(x, z, y, a + Math.PI); for (n = 0; n < 150; n++) tik(1); O.vypnuto = { pad: !!K.pad }; B.srazky.zap = true; B.zvuk.bell = b0; K.set('let'); return O;
  });
  console.log('  ', JSON.stringify(d)); zk('tramvaj před člověkem zazvoní a zastaví', d.zastavi.stoji < .1 && d.zastavi.odstup > 1.2 && d.zastavi.odstup < 12 && d.zastavi.zvoni > 0 && !d.zastavi.pad, JSON.stringify(d.zastavi)); zk('dokud stojí na kolejích, čeká; pak pokračuje', d.ceka[0] < .1 && d.pokracuje[0] > 4, JSON.stringify([d.ceka, d.pokracuje]));
  zk('kdo vstoupí těsně před ni, toho srazí', d.srazil.pad && d.srazil.nehod === 1 && /km\/h/.test(d.srazil.hlaska), JSON.stringify(d.srazil)); zk('sražený leží a probere se na chodníku', d.lezi < .6 && d.potom.rezim === 'pesky' && !d.potom.pad && !d.potom.naTrati && d.potom.vyska > 1.5 && d.potom.fade < .05, JSON.stringify([d.lezi, d.potom])); zk('s vypnutými srážkami nikdo neupadne', !d.vypnuto.pad);
}

if (co.includes('auto')) {
  const d = await ev(() => {
    const B = window.__B, K = B.kam, T = B.traffic, O = {}; B.env.setLocal(2026, 5, 17, 16.2); B.env.jump = true; K.set('let'); K.p.set(-250, B.world.hAt(-250, 40) + 30, 40); tik(30);
    const volne = (c, ds, min) => { const l = T.lanes[c.l]; if (c.bus || c.v < min || !c.p || l.L - c.s < ds + 25 || !B.world.inHero(c.p.x, c.p.z)) return false; const q = T.ev(l, c.s + ds, [0, 0, 0]); if (B.srazky.naPrechodu(q[0], q[2])) return false; return !(T.occ.get(c.l) || []).some(b => b !== c && b.s > c.s && b.s < c.s + ds + 25) && !l.tx.some(t => t[0] > c.s && t[0] < c.s + ds + 20) && !l.sg.length; };
    const cekej = f => { for (let i = 0; i < 1500; i++) { const c = T.cars.find(f); if (c) return c; tik(2, .05); } return null; }, pred = (c, ds) => { const q = T.ev(T.lanes[c.l], c.s + ds, [0, 0, 0]); postav(q[0], q[2], q[1], c.a + Math.PI); };
    let c = cekej(c => volne(c, 55, 9)); if (!c) return { chyba: 'auto nenalezeno' }; let v0 = c.v, n = 0; pred(c, 50); for (; n < 500 && c.v > .1; n++) tik(1); const od = () => { const [u] = B.srazky.mistne({ x: c.p.x, z: c.p.z, a: c.a }, K.p.x, K.p.z); return +(u - c.len / 2).toFixed(1); }; O.zastavi = { v0: +v0.toFixed(1), odstup: od(), v: +c.v.toFixed(2), pad: !!K.pad, za: +(n * .033).toFixed(1) };
    let tr = 0; const t0 = B.zvuk.troubeni; B.zvuk.troubeni = () => { tr++; }; tik(150); O.troubi = tr; B.zvuk.troubeni = t0; K.set('let'); K.p.y += 25; tik(120); O.pokracuje = +c.v.toFixed(1);
    c = cekej(q => q !== c && volne(q, 14, 10)); if (!c) return { ...O, chyba: 'druhé auto nenalezeno' }; v0 = c.v; const h0 = B.srazky.nehody; pred(c, 9 + c.len * 0); for (n = 0; n < 150 && !K.pad; n++) tik(1); O.srazil = { v0: +v0.toFixed(1), pad: !!K.pad, nehod: B.srazky.nehody - h0, hlaska: document.querySelector('#hlas span').textContent }; for (n = 0; n < 60 || (c.v > .1 && n < 140); n++) tik(1); O.stoji = +c.v.toFixed(2); for (n = 0; n < 200 && K.pad; n++) tik(1); tik(40);
    const naVoz = T.lanes.some(l => { if (!l) return false; for (let i = 0; i < l.n; i++) if (Math.hypot(l.X[i] - K.p.x, l.Z[i] - K.p.z) < 1.6) return true; return false; }); O.potom = { rezim: K.mode, pad: !!K.pad, naVozovce: naVoz };
    // bok stojícího auta je pevný
    c = T.cars.find(q => q.p && q.v < .1 && !q.bus && B.world.inHero(q.p.x, q.p.z)) || cekej(q => q.p && q.v < .1 && !q.bus && B.world.inHero(q.p.x, q.p.z)); if (c) { const s = Math.sin(c.a), k0 = Math.cos(c.a); B.stav.pauza = true; postav(c.p.x + s * 2.4, c.p.z + k0 * 2.4, c.p.y, Math.atan2(k0, -s)); k('KeyW'); tik(70); k('KeyW', 0); const [u, b] = B.srazky.mistne({ x: c.p.x, z: c.p.z, a: c.a }, K.p.x, K.p.z); O.bok = [+u.toFixed(2), +b.toFixed(2)]; B.stav.pauza = false; } K.set('let'); return O;
  });
  console.log('  ', JSON.stringify(d)); zk('auto před člověkem na silnici zastaví', d.zastavi?.v < .15 && d.zastavi.odstup > .1 && d.zastavi.odstup < 8 && !d.zastavi.pad, JSON.stringify(d.zastavi)); zk('když tam stojí dál, zatroubí', d.troubi > 0, String(d.troubi)); zk('pak se rozjede', d.pokracuje > 2, d.pokracuje + ' m/s');
  zk('na krátkou vzdálenost nezabrzdí a srazí', d.srazil?.pad && /km\/h/.test(d.srazil.hlaska), JSON.stringify(d.srazil)); zk('po srážce auto stojí a člověk skončí mimo vozovku', d.stoji < .5 && d.potom?.rezim === 'pesky' && !d.potom.naVozovce, JSON.stringify([d.stoji, d.potom])); zk('bokem auta se neprojde', !d.bok || Math.abs(d.bok[1]) > 1.1 || Math.abs(d.bok[0]) > 2.3, JSON.stringify(d.bok));
}

if (co.includes('chodci')) {
  // rušná křižovatka: kolikrát vůz projede chodcem, kolik jich uskočí a kolik je sraženo
  const d = await ev(() => {
    const B = window.__B, K = B.kam, S = B.srazky, O = []; for (const [jm, x, z] of [['Lamačova', -250, 20], ['Štěpařská', 330, -120], ['Tilleho náměstí', 160, 60]]) {
      B.env.setLocal(2026, 5, 17, 16.4); B.env.jump = true; K.set('let'); K.p.set(x, B.world.hAt(x, z) + 22, z); tik(20, .05); const u0 = S.uhyby, h0 = S.nehody; let duch = 0, krok = 0, lezi = 0; const byl = new Set();
      for (let i = 0; i < 6000; i++) { B.env.ms += 100; B.simulate(.1, .1); if (i % 2) continue; krok++; for (const o of S.kolem) { if (o.v < 1.2) continue; for (const w of B.walkers.A) { if (w.sr || Math.abs(w.x - o.x) > 16 || Math.abs(w.z - o.z) > 16 || Math.abs(w.y - o.y) > 1.6) continue; const [a, b] = S.mistne(o, w.x, w.z); if (Math.abs(a) < o.l / 2 - .1 && Math.abs(b) < o.w / 2 - .05) { const kk = w.id + '/' + o.id; if (!byl.has(kk)) { byl.add(kk); duch++; if (byl.size < 7) (O.kde ??= []).push([jm, o.druh, +o.v.toFixed(1), +w.x.toFixed(0), +w.z.toFixed(0), w.st]); } } } } }
      O.push([jm, { min: 10, chodcu: B.walkers.A.length, aut: B.traffic.cars.length, duchu: duch, uhybu: S.uhyby - u0, nehod: S.nehody - h0, lezi }]);
    }
    // sražený chodec: ručně postavit do cesty
    const T = B.traffic, rovne = q => [1.5, 5].every(m => { const p = T.ev(T.lanes[q.l], q.s + m, [0, 0, 0]); return Math.abs(B.srazky.mistne({ x: q.p.x, z: q.p.z, a: q.a }, p[0], p[2])[1]) < .3; }); K.p.set(-250, B.world.hAt(-250, 20) + 22, 20); let c = null; for (let i = 0; i < 2400 && !c; i++) { c = T.cars.find(q => !q.bus && q.v > (i < 1200 ? 9 : 6.5) && q.p && T.lanes[q.l].L - q.s > 25 && Math.hypot(q.p.x - K.p.x, q.p.z - K.p.z) < 150 && rovne(q)); if (!c) { B.env.ms += 100; B.simulate(.1, .1); } } if (!c) return { O: [...O], kde: O.kde, sr: false, nk: 0, st: 'žádné auto' }; const q = T.ev(T.lanes[c.l], c.s + 1.5, [0, 0, 0]), w = B.walkers.mk({ st: 'stand', x: q[0], z: q[2], y: q[1], a: c.a + 1.5, c: 4 }); let nk = 0, t = 0; for (; t < 12 && !w.sr; t++) { B.env.ms += 50; B.simulate(.05, .05); } const sr = !!w.sr; for (let i = 0; i < 40; i++) { B.env.ms += 50; B.simulate(.05, .05); nk = Math.max(nk, Math.abs(w.nk || 0)); } let vstal = 0; for (let i = 0; i < 400 && w.sr; i++) { B.env.ms += 50; B.simulate(.05, .05); vstal = i; } return { O: [...O], kde: O.kde, sr, nk, vstal: !w.sr, st: w.st, za: vstal * .05 };
  });
  for (const x of d.O) console.log('  ', x[0], JSON.stringify(x[1])); if (d.kde) console.log('   kde', JSON.stringify(d.kde)); const S = d.O.reduce((a, x) => ({ duchu: a.duchu + x[1].duchu, nehod: a.nehod + x[1].nehod }), { duchu: 0, nehod: 0 });
  zk('žádný vůz neprojede chodcem jako duchem', S.duchu === 0, `za 30 minut ${S.duchu}`); zk('běžný provoz chodce skoro nesráží', S.nehod <= 2, `za 30 minut ${S.nehod}`); zk('chodec v cestě upadne a zase vstane', d.sr && d.nk > .9 && d.vstal && d.st !== 'stand', JSON.stringify([d.sr, +d.nk.toFixed(2), d.vstal, d.st, d.za]));
}
const er = [...new Set(o.errs)]; zk('bez chyb v konzoli', !er.length, er.slice(0, 4).join('\n').slice(0, 1800)); console.log(naz.filter(x => x).length + ' / ' + naz.length); await o.close(); process.exit(naz.every(x => x) ? 0 : 1);
