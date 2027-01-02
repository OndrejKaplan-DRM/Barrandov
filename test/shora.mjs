// Ukázka zahazování shora: zmrazený záběr chodce a pohled z výšky na to, co se pro něj kreslí, bez zakrývání a s ním.
// node test/shora.mjs kvalita '{"oko":[x,y,z],"yaw":…,"pitch":…}' výška odstup výstup_   → <výstup>_oko.png, _bez.png, _s.png a řádek s počty
import { open } from './h.mjs';
import fs from 'fs';
const [q = 'usporna', m = '{"oko":[-56.91,13.04,-264.87],"yaw":2.7838,"pitch":0.05}', vys = '230', ods = '60', cil = '/tmp/shora'] = process.argv.slice(2),
  s = JSON.parse(m);
const o = await open({
  w: +(process.env.W || 960),
  h: +(process.env.H || 540),
  q,
  page: 'index.html',
  init: q => {
    window.requestAnimationFrame = f => {
      window.__dal = f;
      return 1;
    };
    window.__nekresli = true;
    const G = WebGL2RenderingContext.prototype,
      g = G.getExtension;
    G.getExtension = function (n) {
      const e = g.call(this, n);
      if (n === 'WEBGL_multi_draw' && e && !e.__z) {
        e.__z = 1;
        for (const k of ['multiDrawElementsWEBGL', 'multiDrawArraysWEBGL']) {
          const f = e[k].bind(e);
          e[k] = (...a) => {
            if (!window.__nekresli) f(...a);
          };
        }
      }
      return e;
    };
    for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'drawRangeElements']) {
      const f = G[k];
      G[k] = function (...a) {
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
const r = await o.pg.evaluate(
  async ([s, vys, ods]) => {
    const B = __B,
      K = B.kam,
      V = B.vid,
      P = B.mereni,
      out = {},
      c = B.r.domElement;
    B.env.setLocal(...(s.time || [2026, 5, 17, 11]));
    B.env.set(s.w || 'jasno', true);
    B.env.jump = true;
    K.set('let');
    const nast = () => {
      K.p.set(...s.oko);
      K.yaw = s.yaw;
      K.pitch = s.pitch;
    };
    for (let i = 0; i < 12; i++) {
      nast();
      B.step(0.1);
    }
    for (let i = 0; i < 200; i++) {
      nast();
      B.step(0.01);
      if (i > 6 && !B.world.loading && !B.skaly?.pr) break;
      await new Promise(r => setTimeout(r, 15));
    }
    const kresli = () => {
      window.__nekresli = false;
      B.msP = 0;
      B.sky.key = B.sky.ck = B.sky.sk = null;
      B.env.jump = true;
      B.forceSh = true;
      B.step(0.0001);
      const u = c.toDataURL('image/png');
      window.__nekresli = true;
      return u;
    };
    nast();
    out.oko = kresli();
    P.zapni(true);
    P.el.hidden = true;
    P.zmraz(true);
    P.R.zap = false;
    const pryc = k => {
      const d = ods;
      K.p.set(s.oko[0] - Math.cos(s.yaw) * d, s.oko[1] + vys, s.oko[2] + Math.sin(s.yaw) * d);
      K.yaw = s.yaw;
      K.pitch = -0.82;
    };
    for (const [k, z] of [
      ['bez', false],
      ['s', true]
    ]) {
      V.zap = z;
      for (let i = 0; i < 3; i++) {
        pryc();
        B.step(0.0001);
      }
      pryc();
      P.R.zap = false;
      P.R.m.visible = false;
      out[k] = kresli();
      out['n' + k] = [V.stat.visible_triangles, V.stat.draw_calls];
    }
    return out;
  },
  [s, +vys, +ods]
);
for (const k of ['oko', 'bez', 's']) fs.writeFileSync(`${cil}_${k}.png`, Buffer.from(r[k].split(',')[1], 'base64'));
console.log('bez zakrývání', r.nbez.join(' △, '), 'kreslení | s ním', r.ns.join(' △, '), 'kreslení');
await o.close();
process.exit(o.errs.length ? 1 : 0);
