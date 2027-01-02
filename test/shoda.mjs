// Shoda obrazu se zahazováním neviditelného a bez něj: stejné místo, stejný okamžik, rozdíl smí být jen v šumu dvou stejných snímků. Takhle se pozná díra (falešné zakrytí).
// node test/shoda.mjs kvalita [počet náhodných míst | mista | D3,21] [číslo losu]   ; W=640 H=360 ; snímky rozdílů /tmp/shoda_*.png
import { open } from './h.mjs';
import fs from 'fs';
import path from 'path';
const [q = 'usporna', co = '24', los = '1'] = process.argv.slice(2),
  VS = JSON.parse(fs.readFileSync(path.join(import.meta.dirname, '../docs/vykon/mista.json')));
const o = await open({
  w: +(process.env.W || 640),
  h: +(process.env.H || 360),
  q,
  page: 'index.html',
  init: q => {
    window.requestAnimationFrame = f => {
      window.__dal = f;
      return 1;
    };
    window.__nekresli = true;
    {
      const g = WebGL2RenderingContext.prototype.getExtension;
      WebGL2RenderingContext.prototype.getExtension = function (n) {
        const e = g.call(this, n);
        if (e && n === 'WEBGL_multi_draw' && !e.__h) {
          e.__h = 1;
          for (const k of ['multiDrawElementsWEBGL', 'multiDrawArraysWEBGL', 'multiDrawElementsInstancedWEBGL', 'multiDrawArraysInstancedWEBGL']) {
            const f = e[k].bind(e);
            e[k] = (...a) => {
              if (!window.__nekresli) f(...a);
            };
          }
        }
        return e;
      };
    }
    for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'drawRangeElements']) {
      const f = WebGL2RenderingContext.prototype[k];
      WebGL2RenderingContext.prototype[k] = function (...a) {
        if (!window.__nekresli) f.apply(this, a);
      };
    }
    try {
      localStorage.setItem('barrandov.v1', JSON.stringify({ kval: q, dyn: false }));
    } catch {
      /* bez úložiště */
    }
  },
  iarg: q,
  cekej: () => window.__B?.ui && window.__dal
});
// náhodná místa: chodec na chodnících a cestách, v podchodech a pod mosty (tam zakrývání nejspíš selže), řidič, dron
const L =
  /^[D\d,]+$/.test(co) && co.includes(',')
    ? VS.filter(s => co.split(',').includes(s.k))
    : co === 'mista'
      ? VS
      : await o.pg.evaluate(
          ([n, los]) => {
            let s = 7919 * los + 11;
            const r = () => (s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff,
              W = __B.world,
              L = [],
              U = W.stavby.j,
              P = [...(U.podchody || []), ...(U.tunely || [])].filter(p => p.length > 5);
            for (let i = 0; i < 4000 && L.length < n; i++) {
              const d = L.length % 4;
              let x, z, y;
              if (d === 1 && P.length) {
                const p = P[Math.floor(r() * P.length)],
                  t = -0.15 + 1.3 * r();
                x = p[0] + (p[2] - p[0]) * t;
                z = p[1] + (p[3] - p[1]) * t;
                y = p[4] + (p[5] - p[4]) * Math.max(0, Math.min(1, t)) + 1.7;
                if (!(Math.abs(y) < 200)) continue;
                const h = W.hAt(x, z);
                if (t < 0 || t > 1) y = h + 1.7;
              } else {
                x = -1100 + r() * 2300;
                z = -900 + r() * 1700;
                const t = W.trida(x, z);
                if (![3, 4, 5, 7, 16].includes(t)) continue;
                y = W.hAt(x, z) + [1.7, 0, 1.3, 15 + 70 * r()][d];
                if (W.strecha.at(x, z) > y - 1) continue;
              }
              L.push({
                k: 'n' + los + '_' + L.length,
                oko: [x, y, z],
                yaw: r() * 2 * Math.PI,
                pitch: d === 3 ? -0.05 - 0.5 * r() : (r() - 0.55) * 0.35,
                fov: 62,
                time: [2026, [0, 4, 6, 9][i % 4], 12, 9 + 8 * r()],
                w: 'polojasno'
              });
            }
            return L;
          },
          [+co, +los]
        );
let zle = 0,
  zahoz = 0,
  hor = 0;
for (const s of L) {
  const r = await o.pg.evaluate(async s => {
    const B = __B,
      K = B.kam,
      W = B.world,
      V = B.vid,
      c = B.r.domElement,
      x = (window.__x ||= new OffscreenCanvas(c.width, c.height)).getContext('2d', { willReadFrequently: true });
    window.__nekresli = true;
    B.env.setLocal(...s.time);
    B.env.set(s.w, true);
    B.env.jump = true;
    K.set('let');
    const nast = () => {
      K.p.set(...s.oko);
      K.yaw = s.yaw;
      K.pitch = s.pitch;
      B.cam.fov = s.fov;
      B.cam.updateProjectionMatrix();
    };
    for (let i = 0; i < 10; i++) {
      nast();
      B.step(0.1);
    }
    for (let i = 0; i < 200; i++) {
      nast();
      B.step(0.01);
      if (i > 5 && !W.loading && !B.skaly?.pr) break;
      await new Promise(r => setTimeout(r, 15));
    }
    nast();
    B.step(0.0001);
    window.__nekresli = false;
    B.msP = 0;
    B.sky.key = B.sky.ck = B.sky.sk = null;
    /* oblohu a světlo spočítat znovu, už doopravdy */ const snimek = zap => {
      V.zap = zap;
      nast();
      B.forceSh = true;
      B.env.jump = true;
      B.frame(0, 0);
      x.drawImage(c, 0, 0);
      return x.getImageData(0, 0, c.width, c.height).data;
    };
    snimek(false);
    const a = snimek(false),
      b = snimek(false),
      d = snimek(true),
      st = B.vid.stat,
      n = a.length;
    let su = 0,
      ro = 0,
      x0 = 1e9,
      y0 = 1e9,
      x1 = -1,
      y1 = -1;
    const R = new Uint8ClampedArray(d);
    for (let i = 0; i < n; i += 4) {
      const m = (p, q) => Math.max(Math.abs(p[i] - q[i]), Math.abs(p[i + 1] - q[i + 1]), Math.abs(p[i + 2] - q[i + 2]));
      if (m(a, b) > 24) su++;
      if (m(a, d) > 24 && m(b, d) > 24) {
        ro++;
        const X = (i >> 2) % c.width,
          Y = ((i >> 2) / c.width) | 0;
        x0 = Math.min(x0, X);
        x1 = Math.max(x1, X);
        y0 = Math.min(y0, Y);
        y1 = Math.max(y1, Y);
        R[i] = 255;
        R[i + 1] = 0;
        R[i + 2] = 255;
      }
    }
    let png = null;
    if (ro > su + 12) {
      const k = new OffscreenCanvas(c.width, c.height * 2),
        y = k.getContext('2d');
      y.putImageData(new ImageData(new Uint8ClampedArray(a), c.width, c.height), 0, 0);
      y.putImageData(new ImageData(R, c.width, c.height), 0, c.height);
      const u = new Uint8Array(await (await k.convertToBlob({ type: 'image/png' })).arrayBuffer());
      let t = '';
      for (let i = 0; i < u.length; i += 8192) t += String.fromCharCode(...u.subarray(i, i + 8192));
      png = btoa(t);
    }
    return { su, ro, r: [x0, y0, x1, y1], png, z: st.culled_occlusion, t: st.visible_triangles, uv: V.obzor?.uvnitr };
  }, s);
  zahoz += r.z[0];
  hor = Math.max(hor, r.ro - r.su);
  const zl = r.ro > r.su + 12;
  if (zl) {
    zle++;
    fs.writeFileSync(`/tmp/shoda_${s.k}.png`, Buffer.from(r.png, 'base64'));
  }
  if (zl || process.env.VSE)
    console.log(
      zl ? '✗' : '✓',
      s.k,
      'rozdíl',
      r.ro,
      'bodů, šum',
      r.su,
      r.ro ? r.r.join() : '',
      'zakryto',
      r.z.map(Math.round).join('/'),
      '△',
      r.t,
      r.uv ? 'uvnitř hmoty' : '',
      zl ? `#m=${s.oko.map(v => v.toFixed(1)).join()},${(s.yaw * 57.2958).toFixed(0)},${(s.pitch * 57.2958).toFixed(0)}` : ''
    );
}
console.log(`${q}: míst ${L.length}, s dírou ${zle}, největší rozdíl nad šum ${hor} bodů, zakrytých kusů průměrně ${(zahoz / L.length).toFixed(0)}`);
if (o.errs.length) console.log('✗ konzole', o.errs.slice(0, 3).join('\n'));
await o.close();
process.exit(zle || o.errs.length || !zahoz ? 1 : 0);
