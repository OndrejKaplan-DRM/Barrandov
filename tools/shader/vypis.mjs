// Vypíše hotové shadery aplikace (tak, jak je dostane grafika) do složky: <jméno části>.vert a .frag, pro měření taktů (takty.sh).
// node tools/shader/vypis.mjs kvalita složka
import { open } from '../../test/h.mjs';
import fs from 'fs';
const [q = 'usporna', cil = '/tmp/shadery'] = process.argv.slice(2);
fs.mkdirSync(cil, { recursive: true });
for (const f of fs.readdirSync(cil)) if (/\.(vert|frag)$/.test(f)) fs.unlinkSync(cil + '/' + f);
const o = await open({
  w: 320,
  h: 180,
  q,
  page: 'index.html',
  init: q => {
    window.requestAnimationFrame = f => {
      window.__dal = f;
      return 1;
    };
    for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'drawRangeElements'])
      WebGL2RenderingContext.prototype[k] = function () {};
    try {
      localStorage.setItem('barrandov.v1', JSON.stringify({ kval: q, dyn: false }));
    } catch {
      /* bez úložiště */
    }
  },
  iarg: q,
  cekej: () => window.__B?.ui && window.__dal
});
const L = await o.pg.evaluate(async () => {
  const B = __B,
    W = B.world,
    r = B.r,
    gl = r.getContext(),
    J = new Map(),
    d = (m, n) => m && !J.has(m) && J.set(m, n);
  B.env.setLocal(2026, 0, 14, 12);
  B.env.set('polojasno', true);
  B.env.jump = true;
  for (let i = 0; i < 30; i++) {
    B.step(0.05);
    await new Promise(r => setTimeout(r, 20));
  }
  d(W.domy.m, 'domy');
  d(W.domy.mr, 'domy_rub');
  d(W.pov.m, 'povrch');
  d(W.stavby.m, 'stavby');
  d(W.stavby.mp, 'stavby_pruhledne');
  d(W.stavby.pm?.material, 'prazce');
  d(W.balkony.m, 'balkony');
  d(W.rN?.material, 'okoli');
  d(B.veg.mG, 'stromy_zblizka');
  d(B.veg.mI, 'kere');
  d(B.veg.mt[0].material, 'stromy_obrazky');
  d(B.veg.rt[0].material, 'stromy_okoli');
  d(B.veg.pr.m, 'proutky');
  d(B.skaly.m, 'skaly');
  d(B.pmI, 'predmety');
  d(B.trava?.e?.material, 'trava');
  d(B.fleet.mat, 'vozy');
  d(B.sky.mesh.material, 'obloha');
  W.scene.traverse(o => {
    if (o.material && !Array.isArray(o.material) && !J.has(o.material)) d(o.material, 'jine_' + o.renderOrder + '_' + o.material.id);
  });
  const V = [];
  for (const [m, n] of J) {
    const p = r.properties.get(m)?.currentProgram?.program;
    if (!p) continue;
    const S = gl.getAttachedShaders(p);
    V.push([n, ...[gl.VERTEX_SHADER, gl.FRAGMENT_SHADER].map(t => gl.getShaderSource(S.find(s => gl.getShaderParameter(s, gl.SHADER_TYPE) === t)))]);
  }
  return V;
});
// Mesa na místě čte jen GLSL ES 3.0 bez rozšíření hromadného kreslení
const cist = t =>
  t
    .replace(/#extension GL_ANGLE_multi_draw[^\n]*/g, '')
    .replace(/^\s*#define gl_DrawID[^\n]*$/gm, '')
    .replace(/gl_DrawID/g, '0');
for (const [n, v0, f] of L) {
  const v = cist(v0);
  fs.writeFileSync(`${cil}/${n}.vert`, v);
  fs.writeFileSync(`${cil}/${n}.frag`, f);
}
console.log(L.length, 'dvojic v', cil);
await o.close();
