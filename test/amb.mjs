// Poměr okolního a slunečního světla na vodorovné ploše podle výšky slunce; srovnání s modelem IES pro jasnou oblohu
import { open } from './h.mjs';
const o = await open({ w: 320, h: 180, q: 'stredni' });
const R = await o.pg.evaluate(async () => {
  const B = __B, THREE = await import('three'), out = []; const r = B.r || B.renderer || B.post?.r || B.gl; const buf = new Uint16Array(6 * 4); const h2f = v => { const s = v >> 15 ? -1 : 1, e = v >> 10 & 31, f = v & 1023; return e === 0 ? s * f * 2 ** -24 : s * (1 + f / 1024) * 2 ** (e - 15); };
  for (const [m, d, h, w] of [[5, 21, 13, 'jasno'], [5, 21, 17.5, 'jasno'], [9, 14, 13, 'jasno'], [9, 14, 16.6, 'jasno'], [9, 14, 17.6, 'jasno'], [11, 21, 12, 'jasno'], [5, 21, 13, 'polojasno'], [9, 14, 16.6, 'polojasno'], [5, 21, 13, 'oblacno'], [5, 21, 13, 'dest']]) {
    B.env.set(w, true); B.env.setLocal(2026, m, d, h); B.env.jump = true; B.skip?.(.2); for (let k = 0; k < 6; k++) B.frame ? B.frame(.05) : 0; await new Promise(q => setTimeout(q, 60));
    const E = B.env.exp, s = B.env.A.sun; r.readRenderTargetPixels(B.sky.rtA, 0, 0, 6, 1, buf); const a = Array.from(buf, h2f), up = a.slice(8, 11).map(v => v / E), px = a.slice(4, 7).map(v => v / E), S = B.env.U.uSunCol.value.toArray().map(v => v / E * Math.max(0, s.y));
    const Y = c => c[0] * .2126 + c[1] * .7152 + c[2] * .0722, sy = s.y, ed = .8 + 15.5 * Math.sqrt(Math.max(0, sy)), es = 127.5 * Math.exp(-.21 / Math.max(.02, sy)) * sy;
    out.push([w, `${d}.${m + 1}. ${h}`, +(Math.asin(sy) * 57.3).toFixed(1), 'difuzní', +Y(up).toFixed(2), 'přímé vod.', +Y(S).toFixed(2), 'podíl', +(Y(up) / (Y(up) + Y(S))).toFixed(2), 'IES', +(ed / (ed + es)).toFixed(2), 'barva difuz.', up.map(v => +(v / Y(up)).toFixed(2)), 'slunce', S.map(v => +(v / Y(S)).toFixed(2)), 'bok', +Y(px).toFixed(2)].join(' '));
  }
  return out;
});
console.log(R.join('\n')); console.log([...new Set(o.errs)].slice(0, 4)); await o.close();
