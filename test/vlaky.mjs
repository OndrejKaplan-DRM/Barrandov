// Vlaky a přejezdy: jízda bez skoků, závory se zavřou včas, žádné auto nestojí vlaku v cestě. node vlaky.mjs [minut] [hodina]
import { open } from './h.mjs';
const MIN = +(process.argv[2] || 12), HOD = +(process.argv[3] || 7.45), o = await open({ w: 320, h: 200, q: 'usporna' });
const v = await o.pg.evaluate(([MIN, HOD]) => {
  const B = __B, V = B.vlaky; B.env.setLocal(2026, 5, 18, HOD); B.env.jump = true; B.skip(30);
  const R = { cest: Object.keys(V.P).length, prejezdu: V.prej.length, vlaku: new Set(), skok: 0, vmax: 0, predstih: 1e9, zavreno: 0, nejdel: 0, srazka: [], stani: 0 }, pos = new Map(), zav = new Map(), d = .1;
  for (let t = 0; t < MIN * 60; t += d) {
    B.skip(d, d); const auta = B.traffic.cars.filter(c => c.p);
    for (const w of V.list) {
      R.vlaku.add(w.sp.l + '/' + w.id); const p = pos.get(w.id); if (p !== undefined) R.skok = Math.max(R.skok, Math.abs(w.s - p) / d); pos.set(w.id, w.s); R.vmax = Math.max(R.vmax, w.v); if (w.stoji) R.stani++;
      if (Math.round(t * 10) % 5) continue; for (let f = 1; f < w.len; f += 5) { const a = V.at(w.sp.k, w.s - f); if (a) for (const c of auta) if (Math.abs(c.p.x - a.x) < 3 && Math.abs(c.p.z - a.z) < 3 && Math.hypot(c.p.x - a.x, c.p.z - a.z) < 2.6 && Math.abs(c.p.y - a.y) < 2.5) R.srazka.push([w.sp.l, Math.round(a.x), Math.round(a.z)]); }
    }
    V.prej.forEach((p, i) => {
      const z = zav.get(i); if (p.zavreno && !z) { zav.set(i, { t, vlak: null }); R.zavreno++; } if (!p.zavreno && z) { R.nejdel = Math.max(R.nejdel, t - z.t); zav.delete(i); }
      if (z && z.vlak === null) for (const [k, s] of p.koleje) for (const w of V.list) if (w.sp.k === k && w.s >= s && w.s - w.len < s) { z.vlak = t; if (z.t > 1) R.predstih = Math.min(R.predstih, t - z.t); }
    });
  }
  R.srazka = [...new Set(R.srazka.map(String))].slice(0, 5); R.vlaku = R.vlaku.size; return R;
}, [MIN, HOD]);
const zk = (jm, ok, d) => { console.log(ok ? '✓' : '✗ CHYBA', jm, d); if (!ok) process.exitCode = 1; };
zk('vlaky jezdí', v.vlaku >= 2, `${v.vlaku} vlaků za ${MIN} min, nejvíc ${(v.vmax * 3.6).toFixed(0)} km/h`); zk('bez skoků', v.skok < 46, v.skok.toFixed(1) + ' m/s');
zk('závory se zavřou včas', v.zavreno === 0 || v.predstih > 15, `${v.prejezdu} výstražníků, zavřeno ${v.zavreno}×, nejkratší předstih ${v.predstih.toFixed(0)} s, nejdéle zavřeno ${v.nejdel.toFixed(0)} s`);
zk('auta vlaku nestojí v cestě', !v.srazka.length, v.srazka.join(' | ')); zk('bez chyb v konzoli', !o.errs.length, [...new Set(o.errs)].slice(0, 3).join('\n').slice(0, 600)); await o.close();
