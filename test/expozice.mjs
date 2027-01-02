// Přizpůsobení jasu: při pohledu ze stínu do světla a zpět se obraz mění plynule, do tří vteřin se ustálí, soumrak není tma a noc není den
import { open } from './h.mjs';
const o = await open({ w: 480, h: 300, q: 'stredni' });
const R = await o.pg.evaluate(async () => {
  const B = __B, c = B.cam, W = B.world, cv = document.createElement('canvas'); cv.width = 96; cv.height = 60; const g = cv.getContext('2d', { willReadFrequently: true });
  let t = performance.now(); performance.now = () => t;      // vlastní hodiny: snímek v sandboxu trvá stovky milisekund
  const jas = () => { g.drawImage(B.r.domElement, 0, 0, 96, 60); const d = g.getImageData(0, 0, 96, 60).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += .3 * d[i] + .59 * d[i + 1] + .11 * d[i + 2]; return s / (d.length / 4); };
  const stuj = (p, l) => { c.position.set(p[0], W.hAt(p[0], p[2]) + p[1], p[2]); c.lookAt(l[0], W.hAt(l[0], l[2]) + l[1], l[2]); c.fov = 62; c.updateProjectionMatrix(); };
  const krok = n => { for (let i = 0; i < n; i++) { t += 100; B.frame(0, 0); } return jas(); };
  const cas = (h, w) => { B.env.set(w, true); B.env.setLocal(2026, 9, 20, h); B.env.jump = true; B.env.exp = null; B.frame(0, 0); krok(40); };
  const STIN = [[-900, 1.7, 232], [-905, 4, 233]], SVET = [[1250, 60, -250], [700, 10, -520]], o = {};
  stuj(...STIN); cas(14, 'polojasno'); o.stin = jas(); stuj(...SVET); o.skok = krok(1); o.prubeh = [3, 5, 10, 15, 30].map(n => krok(n)); stuj(...STIN); o.zpet = krok(1); o.zpetPo = krok(40);
  for (const [k, h] of [['zapad', 18], ['soumrak', 18.35], ['noc', 21]]) { stuj([-895, 1.7, 234], [-940, 2, 237]); cas(h, 'polojasno'); o[k] = jas(); }
  return o;
});
await o.close(); const zl = [], ok = (n, p) => { console.log(p ? '✓' : '✗', n); if (!p) zl.push(n); }, k = R.prubeh.at(-1), f = v => v.toFixed(0);
console.log(JSON.stringify(R, (_, v) => typeof v === 'number' ? +v.toFixed(1) : v));
ok(`výhled ze stínu: první okamžik ${f(R.skok)}, ustálený jas ${f(k)}`, Math.abs(R.skok - k) > 1 ? Math.abs(R.prubeh[2] - k) <= Math.abs(R.skok - k) : true);
ok('po třech vteřinách se jas už nemění', Math.abs(R.prubeh[3] - k) < 3);
ok(`návrat do stínu končí tam, kde začal (${f(R.stin)} → ${f(R.zpetPo)})`, Math.abs(R.zpetPo - R.stin) < 6);
ok(`západ ${f(R.zapad)} > soumrak ${f(R.soumrak)} > noc ${f(R.noc)}`, R.zapad > R.soumrak && R.soumrak > R.noc);
ok('soumrak není tma (jas aspoň 45) a noc není den (nejvýš 70)', R.soumrak >= 45 && R.noc <= 70);
ok('bez chyb v konzoli', !o.errs.length); if (o.errs.length) console.log(o.errs.slice(0, 3)); process.exit(zl.length ? 1 : 0);
