// Zátěžové trasy: kamera jede po pevné trase snímek za snímkem. Počítá trojúhelníky, volání a čas procesoru (po částech); skutečně se nekreslí, takže čas grafiky tu není.
// node test/trasa.mjs kvalita [výstup.json] [trasa,trasa]   ; WEB=<jiná verze> dá stejnou trasu nad jinou verzí (před a po); KROK=2 vezme každý druhý snímek
// node test/trasa.mjs navrhni    znovu vyrobí src/vid/trasy.js (síť chodníků a kolejí); popis a měřený úsek každé trasy zůstanou
import { open } from './h.mjs';
import fs from 'fs';
import path from 'path';
import { TRASY } from '../src/vid/trasy.js';
const [q = 'usporna', cil = '', jen = ''] = process.argv.slice(2),
  F = path.join(import.meta.dirname, '../src/vid/trasy.js'),
  navrh = q === 'navrhni';
const o = await open({
  w: 1366,
  h: 768,
  q: navrh ? 'usporna' : q,
  page: 'index.html',
  init: q => {
    const nic = (o, L) => {
      for (const k of L) {
        const f = o[k];
        o[k] = function (...a) {
          if (!window.__nekresli) f.apply(this, a);
        };
      }
    };
    window.__nekresli = true;
    nic(WebGL2RenderingContext.prototype, ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'drawRangeElements']);
    const g = WebGL2RenderingContext.prototype.getExtension;
    WebGL2RenderingContext.prototype.getExtension = function (n) {
      const e = g.call(this, n);
      if (n === 'WEBGL_multi_draw' && e && !e.__z) {
        e.__z = 1;
        nic(e, ['multiDrawElementsWEBGL', 'multiDrawArraysWEBGL']);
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
  iarg: navrh ? 'usporna' : q,
  cekej: () => window.__B?.ui && window.__dal
});
if (navrh) {
  const T = await o.pg.evaluate(() => {
    const B = __B,
      W = B.world,
      A = B.walkers,
      V = B.vid,
      z2 = v => +v.toFixed(2),
      yaw = (a, b) => Math.atan2(-(b[2] - a[2]), b[0] - a[0]);
    // klouzavý pohled: bod o D metrů dál na trase; snímek každých `ds` metrů
    const natah = (P, ds, D, zdvih) => {
      const s = [0];
      for (let i = 1; i < P.length; i++) s.push(s[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][2] - P[i - 1][2]));
      const L = s.at(-1),
        bod = t => {
          t = Math.max(0, Math.min(L - 0.01, t));
          let i = 1;
          while (s[i] < t) i++;
          const f = (t - s[i - 1]) / (s[i] - s[i - 1] || 1),
            a = P[i - 1],
            b = P[i];
          return [0, 1, 2].map(k => a[k] + (b[k] - a[k]) * f);
        },
        O = [];
      for (let t = 0; t < L - D; t += ds) {
        const a = bod(t),
          b = bod(t + D);
        O.push([z2(a[0]), z2(a[1] + zdvih), z2(a[2]), z2(yaw(a, b)), z2(Math.atan2(b[1] - a[1], D) * 0.6)]);
      }
      return O;
    };
    // nejkratší cesta po chodnících (Dijkstra)
    const nej = (x, z) => {
      let m = 1e9,
        k = 0;
      A.N.forEach((n, i) => {
        const d = Math.hypot(n[0] - x, n[1] - z);
        if (d < m && A.adj[i].length) {
          m = d;
          k = i;
        }
      });
      return k;
    };
    const cesta = (...M) => {
      const C = [];
      for (let u = 1; u < M.length; u++) {
        const a = nej(...M[u - 1]),
          b = nej(...M[u]),
          D = new Map([[a, 0]]),
          Z = new Map(),
          H = new Set(),
          Q = [a];
        while (Q.length) {
          Q.sort((p, q) => D.get(q) - D.get(p));
          const n = Q.pop();
          if (H.has(n)) continue;
          H.add(n);
          if (n === b) break;
          for (const [i, d] of A.adj[n]) {
            const e = A.E[i],
              m = d ? e.a : e.b,
              v = D.get(n) + e.L;
            if (v < (D.get(m) ?? 1e9)) {
              D.set(m, v);
              Z.set(m, [n, i, d]);
              Q.push(m);
            }
          }
        }
        const S = [];
        for (let n = b; n !== a;) {
          const c = Z.get(n);
          if (!c) throw new Error('trasa: mezi body nevede cesta');
          const P = A.E[c[1]].P.map(p => [...p]);
          S.unshift(c[2] ? P.reverse() : P);
          n = c[0];
        }
        for (const P of S)
          for (const p of P) if (!C.length || Math.hypot(C.at(-1)[0] - p[0], C.at(-1)[2] - p[1]) > 0.6) C.push([p[0], W.hAt(p[0], p[1]), p[1]]);
      }
      return C;
    };
    // estakáda: kabina tramvaje od zářezu u Lamačovy po Hlubočepy
    const K = [];
    for (let s = 2; s < B.trams.P.A.L - 2; s += 2) {
      const a = B.trams.at('A', s);
      if (a && a.x > 700 && a.x < 2050) K.push([a.x, a.y, a.z]);
    }
    if (K[0][0] > K.at(-1)[0]) K.reverse();
    // svah: místo na cestě mimo sídliště, odkud je nad terénem vidět nejvíc domů (počítá obzor)
    const D = W.domy.K?.length ? W.domy.K : [],
      domy = [];
    for (let i = 0; i < 400; i++) {
      const x = -1000 + 90 * (i % 20),
        z = -900 + 90 * ((i / 20) | 0),
        y = W.strecha.at(x, z);
      if (y > W.hAt(x, z) + 9) domy.push([x, y, z]);
    }
    let nj = null;
    const cam = { ...B.cam };
    for (const e of A.E) {
      if (e.ty === 3) continue;
      const x = e.mx,
        z = e.mz,
        y = W.hAt(x, z) + 1.7;
      if (Math.hypot(x + 100, z) < 650) continue;
      V.obzor.oko(x, y, z, 0, Math.PI);
      let n = 0,
        sx = 0,
        sz = 0;
      for (const d of domy) {
        const r = Math.hypot(d[0] - x, d[2] - z);
        if (r < 150 || r > 2200 || V.obzor.skryto(d[0] - 3, d[2] - 3, d[0] + 3, d[2] + 3, d[1] + 1)) continue;
        n++;
        sx += (d[0] - x) / r;
        sz += (d[2] - z) / r;
      }
      n = Math.hypot(sx, sz);
      if (!nj || n > nj.n) nj = { n, x, y, z, a: Math.atan2(-sz, sx) };
    }
    const svah = Array.from({ length: 90 }, (_, i) => [z2(nj.x), z2(nj.y), z2(nj.z), z2(nj.a + Math.sin((i / 90) * 2 * Math.PI) * 1.1), -0.02]);
    const ot = W.hAt(-250, 30) + 1.7,
      otocka = Array.from({ length: 60 }, (_, i) => [-250, z2(ot), 30, z2((i / 60) * 2 * Math.PI), z2(0.1 * Math.sin(i / 9))]);
    return {
      domu: D.length,
      T: {
        estakada: {
          popis: 'kabina tramvaje ze zářezu přes estakádu do Hlubočep',
          cas: [2026, 5, 17, 9.5],
          w: 'polojasno',
          fov: 62,
          dt: 0.25,
          P: natah(K, 14, 30, 2.3)
        },
        svah: {
          popis: 'pohled z cesty na svahu na sídliště, hlava se otáčí ze strany na stranu',
          cas: [2026, 5, 17, 16],
          w: 'jasno',
          fov: 62,
          dt: 0.05,
          P: svah
        },
        bloky: {
          popis: 'chodec mezi bloky: po chodnících od Trnkova náměstí k západu',
          cas: [2026, 9, 9, 10.5],
          w: 'polojasno',
          fov: 70,
          dt: 0.25,
          P: natah(cesta([19, 32], [-149, 165], [-330, 31], [-615, 176]), 7, 9, 1.7)
        },
        otocka: { popis: 'rychlé otočení na náměstí za soumraku', cas: [2026, 9, 20, 18.6], w: 'dest', fov: 70, dt: 0.033, P: otocka }
      }
    };
  });
  for (const [k, t] of Object.entries(T.T)) console.log(k, t.P.length, 'snímků', JSON.stringify(t.P[0]), JSON.stringify(t.P.at(-1)));
  const puv = fs.readFileSync(F, 'utf8');
  fs.writeFileSync(
    F,
    puv.slice(0, puv.indexOf('{') + 1) +
      '\n' +
      Object.entries(T.T)
        .map(([k, { P, ...t }]) => {
          const { P: _, ...h } = { ...TRASY[k], ...t };
          let r = `  ${k}: { ...${JSON.stringify(h)}, P: [\n`;
          for (let i = 0; i < P.length; i += 4)
            r +=
              '    ' +
              P.slice(i, i + 4)
                .map(p => JSON.stringify(p))
                .join(', ') +
              ',\n';
          return r + '  ] },\n';
        })
        .join('') +
      '};\n'
  );
  await o.close();
  process.exit(0);
}
const T = TRASY,
  K = jen ? jen.split(',') : Object.keys(T),
  V = {};
for (const k of K) {
  const t = T[k],
    kr = +(process.env.KROK || 1);
  t.podrobne = !!process.env.PODROBNE;
  t.P = t.P.filter((_, i) => i % kr === 0);
  V[k] = await o.pg.evaluate(
    async ([t, kr]) => {
      const B = __B,
        K = B.kam,
        W = B.world,
        R = B.r,
        I = R.info,
        C = (window.__C ||= {}),
        O = [];
      B.env.setLocal(...t.cas);
      B.env.set(t.w, true);
      B.env.jump = true;
      K.set('let');
      const nast = p => {
        K.p.set(p[0], p[1], p[2]);
        K.yaw = p[3];
        K.pitch = p[4];
        if (B.cam.fov !== t.fov) {
          B.cam.fov = t.fov;
          B.cam.updateProjectionMatrix();
        }
      };
      const obal = (o, f, jm) => {
        if (!o?.[f] || o[f].__m) return;
        const g = o[f];
        o[f] = function (...a) {
          const s = performance.now(),
            v = g.apply(this, a);
          C[jm] = (C[jm] || 0) + performance.now() - s;
          return v;
        };
        o[f].__m = 1;
      };
      obal(B.env, 'update', 'obloha');
      obal(B.sky, 'update', 'obloha');
      obal(W, 'update', 'dlaždice');
      obal(B, 'simulate', 'provoz');
      obal(B.vid, 'zacni', 'obzor');
      obal(W, 'cull', 'výběr světa');
      obal(B.veg, 'update', 'zeleň');
      obal(B.trava, 'update', 'tráva');
      obal(B.props, 'update', 'předměty');
      obal(B.zivot, 'update', 'předměty');
      for (const k of ['parked', 'trams', 'vlaky', 'traffic']) obal(B[k], 'draw', 'vozy');
      obal(B.fleet, 'end', 'vozy');
      for (const k of ['walkers', 'venceni']) obal(B[k], 'draw', 'lidé');
      obal(B.people, 'end', 'lidé');
      if (t.podrobne) {
        const J = ['domy', 'balkony', 'stavby', 'předměty', 'zeleň', 'život'];
        B.sh.plni.forEach((f, i) => {
          if (window.__pl) return;
          if (i === 5) window.__pl = 1;
          const o = { f };
          obal(o, 'f', 'stín:' + J[i]);
          B.sh.plni[i] = (c, F) => o.f(c, F);
        });
        obal(W.domy, 'cull', 'v:domy');
        obal(W.pov, 'cull', 'v:povrch');
        obal(W.balkony, 'cull', 'v:balkony');
        obal(W.stavby, 'cull', 'v:stavby');
        obal(W, 'cullOkoli', 'v:okolí');
        if (!window.__rr) {
          window.__rr = 1;
          const r0 = R.render;
          R.render = function (s, c) {
            const a = performance.now();
            r0.call(this, s, c);
            const k = s === B.sh.scene ? 'r:stíny' : s === W.scene ? 'r:obraz' : 'r:jiné';
            C[k] = (C[k] || 0) + performance.now() - a;
          };
        }
      }
      obal(B.sh, 'update', 'stíny');
      obal(B.zrcadlo, 'render', 'odraz');
      obal(B.post, 'render', 'závěr');
      for (let i = 0; i < 12; i++) {
        nast(t.P[0]);
        B.step(0.1);
      }
      for (let i = 0; i < 250; i++) {
        nast(t.P[0]);
        B.step(0.01);
        if (i > 6 && !W.loading && !B.skaly?.pr) break;
        await new Promise(r => setTimeout(r, 15));
      }
      for (const p of t.P.slice(0, 8)) {
        nast(p);
        B.step(t.dt);
      }
      for (const k in C) delete C[k];
      I.autoReset = false;
      let n = 0;
      for (const p of t.P) {
        nast(p);
        if (++n % 6 === 0) await new Promise(r => setTimeout(r, 0));
        I.reset();
        const s = performance.now();
        B.step(t.dt * kr);
        O.push([I.render.calls, I.render.triangles, +(performance.now() - s).toFixed(2), B.vid?.stat?.visible_triangles ?? 0]);
      }
      I.autoReset = true;
      for (const k in C) C[k] = +(C[k] / t.P.length).toFixed(2);
      return { O, C: { ...C } };
    },
    [t, kr]
  );
}
if (o.errs.length) console.log('✗ konzole', o.errs.slice(0, 3).join('\n'));
await o.close();
const kv = (L, p) => [...L].sort((a, b) => a - b)[Math.min(L.length - 1, Math.floor(L.length * p))],
  f = t => (t / 1e6).toFixed(2),
  S = {};
for (const [k, { O, C }] of Object.entries(V)) {
  const c = O.map(o => o[0]),
    t = O.map(o => o[1]),
    m = O.map(o => o[2]),
    pr = L => L.reduce((a, b) => a + b, 0) / L.length;
  S[k] = {
    snimku: O.length,
    volani: [Math.round(pr(c)), Math.max(...c)],
    troj: [Math.round(pr(t)), Math.max(...t)],
    cpu: [+pr(m).toFixed(2), kv(m, 0.5), kv(m, 0.95)],
    casti: C
  };
  console.log(
    q,
    k.padEnd(9),
    'volání ø',
    String(S[k].volani[0]).padStart(4),
    'max',
    String(S[k].volani[1]).padStart(4),
    '| mil. △ ø',
    f(S[k].troj[0]),
    'max',
    f(S[k].troj[1]),
    '| procesor ms: střed',
    S[k].cpu[1].toFixed(1),
    'p95',
    S[k].cpu[2].toFixed(1),
    '|',
    Object.entries(C)
      .sort((a, b) => b[1] - a[1])
      .slice(0, process.env.PODROBNE ? 30 : 9)
      .map(([k, v]) => k + ' ' + v.toFixed(1))
      .join(', ')
  );
}
if (cil) fs.writeFileSync(cil, JSON.stringify({ kvalita: q, trasy: S }));
process.exitCode = o.errs.length ? 1 : 0;
