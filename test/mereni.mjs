// Panel měření v aplikaci: čísla se plní, vypínače opravdu něco dělají, zmrazený záběr drží výběr, Změřit rychlost doběhne a vrátí kameru na místo.
// node test/mereni.mjs [kvalita] [obrázek.png]
import { open } from './h.mjs';
import fs from 'fs';
const [q = 'usporna', obr = ''] = process.argv.slice(2),
  o = await open({
    w: +(process.env.W || 960),
    h: +(process.env.H || 540),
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
      const g = WebGL2RenderingContext.prototype.getExtension;
      WebGL2RenderingContext.prototype.getExtension = function (n) {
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
const zle = [],
  ok = (v, t) => {
    console.log(v ? '✓' : '✗', t);
    if (!v) zle.push(t);
  };
const r = await o.pg.evaluate(async () => {
  const B = __B,
    K = B.kam,
    P = B.mereni,
    V = B.vid,
    cekej = t => new Promise(r => setTimeout(r, t)),
    krok = async (n, dt = 0.03) => {
      for (let i = 0; i < n; i++) {
        B.step(dt);
        await cekej(4);
      }
    },
    klik = k => P.el.querySelector(`[data-v=${k}]`).click(),
    v = {};
  K.set('let');
  K.p.set(-56.9, 13, -264.9);
  K.yaw = 2.78;
  K.pitch = 0.05;
  await krok(60);
  v.skryty = P.el.hidden;
  B.stav.mer = true;
  B.ui.apply('mer');
  v.videt = !P.el.hidden;
  await krok(20);
  await cekej(260);
  await krok(3);
  v.text = P.pre.textContent;
  const s = { ...V.stat };
  v.s = s;
  klik('zakryto');
  await krok(2);
  v.bez = V.stat.visible_triangles;
  v.bezZ = V.stat.culled_occlusion[0];
  klik('zakryto');
  await krok(2);
  v.s2 = V.stat.visible_triangles;
  klik('zmraz');
  await krok(2);
  v.zm1 = V.stat.kusu[0];
  const n1 = P.R.n;
  K.p.set(-130, 120, -60);
  K.yaw = 1.2;
  K.pitch = -0.7;
  await krok(4);
  v.zm2 = V.stat.kusu[0];
  v.ram = [n1, P.R.n, P.R.m.visible, P.R.z.visible];
  return v;
});
ok(r.skryty && r.videt, 'panel se zapíná nastavením');
for (const k of ['fps', 'frame_time_ms', 'visible_triangles', 'draw_calls', 'culled_frustum', 'culled_occlusion', 'culled_distance', 'culled_subpixel'])
  ok(new RegExp(`^${k}\\s+\\d`, 'm').test(r.text), k + ' má číslo');
ok(r.bez > r.s.visible_triangles * 1.15 && r.bezZ === 0, `bez zakrývání víc trojúhelníků: ${r.s.visible_triangles} → ${r.bez}`);
ok(Math.abs(r.s2 / r.s.visible_triangles - 1) < 0.15, `po zapnutí zpět ${r.s2}`);
ok(Math.abs(r.zm2 / r.zm1 - 1) < 0.12, `zmrazený záběr drží výběr: ${r.zm1} a z jiného místa ${r.zm2} kusů`);
ok(r.ram[1] > 100 && r.ram[2] && r.ram[3], `rámečků ${r.ram[1]}, obrys záběru`);
if (obr) {
  const u = await o.pg.evaluate(() => {
    const B = __B;
    window.__nekresli = false;
    B.msP = 0;
    B.sky.key = B.sky.ck = B.sky.sk = null;
    B.forceSh = true;
    B.env.jump = true;
    for (let i = 0; i < 2; i++) B.step(0.001);
    const c = new OffscreenCanvas(B.r.domElement.width, B.r.domElement.height);
    const d = B.r.domElement.toDataURL('image/png');
    window.__nekresli = true;
    return d;
  });
  fs.writeFileSync(obr, Buffer.from(u.split(',')[1], 'base64'));
}
// měření: smyčka běží z časovače, kreslení je vypnuté; jde o průběh, ne o čísla
const m = await o.pg.evaluate(async () => {
  const B = __B,
    K = B.kam;
  B.mereni.klik('zmraz', B.mereni.el.querySelector('[data-v=zmraz]'));
  K.set('let');
  K.p.set(-56.9, 13, -264.9);
  B.step(0.01);
  const h = setInterval(() => B.step(0.03), 16);
  const v = await B.mereni.zmer(['otocka', 'bloky']);
  B.step(0.01);
  clearInterval(h);
  return { text: v.text, n: v.VY.length, tr: v.VY.map(x => x.troj), p: [K.p.x, K.p.z], zap: B.vid.zap, meri: B.meri };
});
console.log(m.text);
ok(m.n === 3 && m.tr[1] > m.tr[2] * 1.1, 'změřené tři úseky, bez zakrývání víc trojúhelníků');
ok(Math.hypot(m.p[0] + 56.9, m.p[1] + 264.9) < 1 && m.zap && !m.meri, 'kamera i nastavení jsou zpátky');
ok(!o.errs.length, 'konzole čistá ' + o.errs.slice(0, 2).join(' '));
await o.close();
process.exit(zle.length ? 1 : 0);
