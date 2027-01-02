// Kde snímek tráví čas: skutečné kreslení v softwarové grafice, po každé části scény počká na dokončení. Čísla nejsou milisekundy na grafické kartě, ale poměry mezi částmi vypovídají (počítají se body i vrcholy).
// node test/cena.mjs kvalita 01,06,15 [vse=vypnuto]
import { open } from './h.mjs';
import fs from 'fs';
import path from 'path';
const [q = 'usporna', kt = '06,11,15'] = process.argv.slice(2),
  BEZV = process.argv.includes('vse=vypnuto');
const V = JSON.parse(fs.readFileSync(path.join(import.meta.dirname, '../docs/vykon/mista.json'))),
  L = kt.split(',').map(k => V.find(m => m.k === k));
const o = await open({
  w: 1366,
  h: 768,
  q,
  page: 'index.html',
  init: q => {
    window.__nekresli = true;
    for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'drawRangeElements']) {
      const f = WebGL2RenderingContext.prototype[k];
      WebGL2RenderingContext.prototype[k] = function (...a) {
        if (!window.__nekresli) f.apply(this, a);
      };
    }
    {
      const g = WebGL2RenderingContext.prototype.getExtension;
      WebGL2RenderingContext.prototype.getExtension = function (n) {
        const e = g.call(this, n);
        if (n === 'WEBGL_multi_draw' && e && !e.__z) {
          e.__z = 1;
          for (const k of ['multiDrawElementsWEBGL', 'multiDrawArraysWEBGL']) {
            const f = e[k];
            e[k] = function (...a) {
              if (!window.__nekresli) f.apply(e, a);
            };
          }
        }
        return e;
      };
    }
    window.requestAnimationFrame = f => {
      window.__dal = f;
      return 1;
    };
    try {
      localStorage.setItem('barrandov.v1', JSON.stringify({ kval: q, dyn: false }));
    } catch {
      /* bez úložiště */
    }
  },
  iarg: q,
  cekej: () => window.__B?.ui && window.__dal
});
for (const s of L) {
  const r = await o.pg.evaluate(
    async ([s, BEZV]) => {
      const B = __B,
        K = B.kam,
        R = B.r,
        W = B.world,
        gl = R.getContext(),
        p0 = R.renderBufferDirect;
      if (BEZV && B.vid) B.vid.zap = false;
      window.__nekresli = true;
      const px = new Uint8Array(4),
        fb = gl.createFramebuffer(),
        tx = gl.createTexture(),
        a0 = gl.getParameter(gl.TEXTURE_BINDING_2D);
      gl.bindTexture(gl.TEXTURE_2D, tx);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.bindTexture(gl.TEXTURE_2D, a0);
      const f0 = gl.getParameter(gl.DRAW_FRAMEBUFFER_BINDING);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tx, 0);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f0);
      const cekej = () => {
        const r0 = gl.getParameter(gl.READ_FRAMEBUFFER_BINDING);
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, fb);
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, r0);
        return performance.now();
      };
      const jm = new Map(),
        dej = (m, n) => m && jm.set(m, n);
      dej(W.domy.m, 'domy');
      dej(W.domy.mr, 'domy ruby');
      dej(W.pov.m, 'povrch');
      dej(W.stavby.m, 'stavby');
      dej(W.stavby.mp, 'stavby průhledné');
      dej(W.stavby.pm?.material, 'pražce');
      dej(W.balkony.m, 'balkony');
      for (const k of ['rN', 'rF', 'rD']) dej(W[k]?.material, 'okolí');
      dej(B.veg.mG, 'stromy zblízka');
      dej(B.veg.mI, 'keře obrázky');
      for (const m of B.veg.rt) dej(m.material, 'stromy okolí');
      for (const m of B.veg.mt) dej(m.material, 'stromy obrázky');
      dej(B.pmI, 'předměty');
      dej(B.pm, 'předměty');
      dej(B.sky.mesh?.material, 'obloha');
      dej(B.trava?.e?.material, 'tráva');
      B.env.setLocal(...s.time);
      B.env.set(s.w, true);
      B.env.jump = true;
      K.set('let');
      const nast = () => {
        K.p.set(...s.oko);
        K.yaw = s.yaw;
        K.pitch = s.pitch;
        if (B.cam.fov !== s.fov) {
          B.cam.fov = s.fov;
          B.cam.updateProjectionMatrix();
        }
      };
      for (let i = 0; i < 12; i++) {
        nast();
        B.step(0.1);
      }
      for (let i = 0; i < 200; i++) {
        nast();
        B.step(0.01);
        if (i > 6 && !W.loading) break;
        await new Promise(r => setTimeout(r, 15));
      }
      window.__nekresli = false;
      for (let i = 0; i < 2; i++) {
        nast();
        B.step(0.001);
      }
      cekej();
      const C = {},
        stin = B.sh.c.map(c => c.cam);
      let posl = null,
        t0 = 0;
      const konec = () => {
        if (posl) {
          const t = cekej();
          C[posl] = (C[posl] || 0) + t - t0;
          t0 = t;
        }
      };
      nast();
      let t1 = cekej();
      B.step(0.001);
      const celk0 = cekej() - t1; // celý snímek bez čekání mezi částmi
      R.renderBufferDirect = function (cam, sc, g, m, ob, gr) {
        const n =
          (stin.includes(cam) ? 'stín ' : cam === B.zrcadlo?.cam ? 'odraz ' : cam === B.cam ? '' : 'závěr ') +
          (stin.includes(cam) ? stin.indexOf(cam) : cam === B.cam ? jm.get(m) || 'ostatní' : '');
        if (n !== posl) {
          konec();
          posl = n;
          if (!t0) t0 = cekej();
        }
        p0.call(this, cam, sc, g, m, ob, gr);
      };
      for (let i = 0; i < 2; i++) {
        nast();
        t0 = cekej();
        B.step(0.001);
        konec();
        posl = null;
      }
      for (const k in C) C[k] = +(C[k] / 2).toFixed(1);
      const J = { ...C };
      for (const k in C) delete C[k];
      R.setRenderTarget(B.post.main);
      t0 = cekej();
      R.render(W.scene, B.cam);
      konec();
      R.renderBufferDirect = p0;
      R.setRenderTarget(null);
      const Z = {};
      for (const k in C) if (J[k]) Z[k] = +C[k].toFixed(1); // podruhé přes hotovou hloubku: cena jen těch bodů, které jsou nakonec vidět
      return { k: s.k, snimek: +celk0.toFixed(0), body: B.post.w + '×' + B.post.h, C: J, Z };
    },
    [s, BEZV]
  );
  console.log(
    r.k,
    'snímek',
    r.snimek,
    'ms',
    r.body,
    Object.entries(r.C)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 16)
      .map(([k, t]) => k + ' ' + t + (r.Z[k] !== undefined ? ' (vidět ' + r.Z[k] + ')' : ''))
      .join(' · ')
  );
}
if (o.errs.length) console.log('✗', o.errs.slice(0, 3).join('\n'));
await o.close();
