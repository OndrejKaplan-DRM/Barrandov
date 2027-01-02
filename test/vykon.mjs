// Cena snímku na pevných místech a trasách, po průchodech (obraz, stíny, odraz) a po částech scény. Skutečně se nekreslí (počty dává renderer), proto je to rychlé i bez grafické karty.
// node test/vykon.mjs kvalita výstup.json [místa: docs/vykon/mista.json] [vse=vypnuto]
import { open } from './h.mjs';
import fs from 'fs';
import path from 'path';
const [q = 'usporna', cil = '/tmp/vykon.json', co = ''] = process.argv.slice(2).filter(a => !a.startsWith('vse=')),
  D = path.join(import.meta.dirname, '../docs/vykon/'),
  BEZV = process.argv.includes('vse=vypnuto');
const L = JSON.parse(fs.readFileSync(co && !co.includes('=') ? co : D + 'mista.json'));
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
const M = await o.pg.evaluate(
  async ([L, BEZV]) => {
    const B = __B,
      K = B.kam,
      R = B.r,
      W = B.world,
      p0 = R.renderBufferDirect,
      M = [];
    if (BEZV && B.vid) B.vid.zap = false;
    // jméno části scény podle materiálu
    const jm = new Map(),
      dej = (m, n) => m && jm.set(m, n);
    dej(W.domy.m, 'domy');
    dej(W.domy.mr, 'domy ruby');
    dej(W.pov.m, 'povrch');
    dej(W.stavby.m, 'stavby');
    dej(W.stavby.mp, 'stavby průhledné');
    dej(W.stavby.pm?.material, 'pražce');
    dej(W.balkony.m, 'balkony');
    dej(W.rN?.material, 'okolí');
    dej(W.rF?.material, 'okolí');
    dej(W.rD?.material, 'okolí');
    dej(B.veg.mG, 'stromy zblízka');
    dej(B.veg.mI, 'keře obrázky');
    for (const m of B.veg.rt) dej(m.material, 'stromy okolí');
    for (const m of B.veg.mt) dej(m.material, 'stromy obrázky');
    dej(B.skaly?.m, 'skály');
    dej(B.pmI, 'předměty');
    dej(B.pm, 'předměty');
    dej(B.trava?.e?.material, 'tráva');
    dej(B.trava?.m, 'tráva');
    dej(B.fleet?.m, 'vozy');
    dej(B.people?.m, 'lidé');
    dej(B.psi?.m, 'psi');
    for (const [k, z] of Object.entries({
      zivot: 'život',
      znacky: 'značky',
      tabule: 'tabule',
      semafory: 'semafory',
      parter: 'výlohy',
      vchody: 'vchody',
      voda: 'voda',
      sut: 'suť',
      odjezdy: 'tabule',
      svetla: 'světla',
      prach: 'prach',
      fleet: 'vozy',
      people: 'lidé',
      psi: 'psi',
      kocarky: 'kočárky',
      props: 'předměty'
    })) {
      const videl = new Set(),
        jdi = (o, h) => {
          if (!o || typeof o !== 'object' || h > 3 || videl.has(o) || o === B || o === W || o.isScene) return;
          videl.add(o);
          if (o.isMaterial) {
            if (!jm.has(o)) jm.set(o, z);
            return;
          }
          if (ArrayBuffer.isView(o) || o.isTexture || o.isBufferGeometry) return;
          for (const v of Array.isArray(o) ? o.slice(0, 40) : o instanceof Map ? [...o.values()].slice(0, 40) : Object.values(o)) jdi(v, h + 1);
        };
      jdi(B[k], 0);
    }
    // stínové materiály: jméno podle sítě ve stínové scéně
    const js = new Map(),
      sj = (o, n) => {
        if (o?.isObject3D) o.traverse(q => js.set(q, n));
        else if (o) js.set(o, n);
      };
    sj(W.domy.s1, 'domy');
    for (const p of B.pevne?.L || []) if (p.s) sj(p.s, p.jm);
    sj(W.balkony.s, 'balkony');
    sj(B.veg?.sm, 'stromy');
    for (const I of [...(B.props?.I || []), ...(B.zivot?.I || [])]) sj(I.s?.e ?? I.sm, 'předměty');
    for (const c of W.stavby.bunky) {
      sj(c.s?.e, 'stavby');
      sj(c.fs?.e, 'stavby hrubě');
    }
    for (const k in B.fleet?.G || {}) sj(B.fleet.G[k].S.m, 'vozy');
    for (const k in B.people?.P || {}) sj(B.people.P[k].S?.m, 'lidé');
    const stin = B.sh.c.map(c => c.cam);
    let pr = 'obraz',
      C = null;
    const naz = m =>
      jm.get(m) ||
      m.name ||
      (m.uniforms?.tD || m.uniforms?.tA || m.uniforms?.t
        ? 'závěrečné průchody'
        : m.type +
          ' ' +
          Object.keys(m.uniforms || {})
            .filter(k => !/^u[A-Z]|^t(Sky|Amb|Lamp|AO|H|Cov|Sh)$/.test(k))
            .slice(0, 4)
            .join());
    R.renderBufferDirect = function (cam, sc, g, m, ob, gr) {
      const i = R.info.render,
        c0 = i.calls,
        t0 = i.triangles;
      p0.call(this, cam, sc, g, m, ob, gr);
      if (!C) return;
      const s = stin.indexOf(cam),
        k =
          (s >= 0 ? 'stín' + s : cam === B.cam ? 'obraz' : cam === B.zrcadlo?.cam ? 'odraz' : 'závěr') +
          '|' +
          (s >= 0 ? js.get(ob) || naz(m) : cam === B.cam || cam === B.zrcadlo?.cam ? naz(m) : ''),
        e = (C[k] ||= [0, 0]);
      e[0] += i.calls - c0;
      e[1] += i.triangles - t0;
    };
    let posl = null;
    for (const s of L) {
      if (s.time) B.env.setLocal(...s.time);
      if (s.w) B.env.set(s.w, true);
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
      const dal = !posl || Math.hypot(posl[0] - s.oko[0], posl[2] - s.oko[2]) > 60;
      posl = s.oko;
      if (dal)
        for (let i = 0; i < 12; i++) {
          nast();
          B.step(0.1);
        }
      for (let i = 0; i < 200; i++) {
        nast();
        B.step(0.01);
        if (i > (dal ? 6 : 1) && !W.loading && !B.skaly?.pr) break;
        await new Promise(r => setTimeout(r, 15));
      }
      nast();
      B.forceSh = true;
      B.step(0.001);
      nast();
      C = {};
      R.info.autoReset = false;
      const t = performance.now();
      R.info.reset();
      B.step(0.001);
      const cpu = performance.now() - t;
      const v = { k: s.k, volani: 0, troj: 0, cpu: +cpu.toFixed(1), casti: C };
      B.forceSh = false;
      C = null;
      for (const [c, t] of Object.values(v.casti)) {
        v.volani += c;
        v.troj += t;
      }
      const P = { obraz: [0, 0], stin0: [0, 0], stin1: [0, 0], stin2: [0, 0], odraz: [0, 0], zaver: [0, 0] };
      for (const [k, [c, t]] of Object.entries(v.casti)) {
        const a = P[k.split('|')[0].replace('stín', 'stin').replace('závěr', 'zaver')];
        a[0] += c;
        a[1] += t;
      }
      v.pruchody = P;
      if (B.vid) v.vid = { ...B.vid.stat };
      M.push(v);
    }
    return M;
  },
  [L, BEZV]
);
if (o.errs.length) console.log('✗ chyby v konzoli\n' + o.errs.slice(0, 5).join('\n'));
await o.close();
const S = {};
for (const m of M)
  for (const [k, [c, t]] of Object.entries(m.casti)) {
    const e = (S[k] ||= [0, 0]);
    e[0] += c / M.length;
    e[1] += t / M.length;
  }
const pr = (k, i) => M.reduce((a, m) => a + m.pruchody[k][i], 0) / M.length,
  mx = f => M.reduce((a, m) => (f(m) > f(a) ? m : a));
fs.writeFileSync(
  cil,
  JSON.stringify({
    kvalita: q,
    mist: M.length,
    prumer: Object.fromEntries(Object.keys(M[0].pruchody).map(k => [k, [Math.round(pr(k, 0)), Math.round(pr(k, 1))]])),
    casti: Object.fromEntries(
      Object.entries(S)
        .sort((a, b) => b[1][1] - a[1][1])
        .map(([k, v]) => [k, v.map(Math.round)])
    ),
    mista: M
  })
);
const f = t => (t / 1e6).toFixed(2);
console.log(
  q,
  'míst',
  M.length,
  '| obraz ø',
  Math.round(pr('obraz', 0)),
  'volání',
  f(pr('obraz', 1)),
  'mil. △, nejvíc',
  mx(m => m.pruchody.obraz[1]).k,
  f(mx(m => m.pruchody.obraz[1]).pruchody.obraz[1]),
  '| stíny ø',
  ['stin0', 'stin1', 'stin2'].map(k => Math.round(pr(k, 0)) + '/' + f(pr(k, 1))).join(' '),
  '| odraz',
  f(pr('odraz', 1)),
  '| procesor nejvíc',
  Math.max(...M.map(m => m.cpu)),
  'ms'
);
for (const [k, [c, t]] of Object.entries(S)
  .sort((a, b) => b[1][1] - a[1][1])
  .slice(0, +(process.env.N || 24)))
  console.log(String(c.toFixed(1)).padStart(7), f(t).padStart(6), ' ', k);
process.exitCode = o.errs.length ? 1 : 0;
// meze nejhoršího místa (celý snímek); smějí jen klesat, viz docs/vykon/README.md
const MEZ = { usporna: [340, 1.25e6], stredni: [640, 3.1e6], vysoka: [750, 5.2e6] }[q];
if (MEZ && !co && !BEZV && M[0].vid) {
  const v = [mx(m => m.volani), mx(m => m.troj)],
    zl = v[0].volani > MEZ[0] || v[1].troj > MEZ[1];
  console.log(zl ? '✗' : '✓', `nejhorší místo ${v[0].k}: ${v[0].volani} kreslení (mez ${MEZ[0]}), ${v[1].k}: ${f(v[1].troj)} mil. △ (mez ${f(MEZ[1])})`);
  if (zl) process.exitCode = 1;
}
