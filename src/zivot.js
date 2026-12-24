// Stopy života na domech: květiny, prádlo, paraboly, klimatizace a markýzy na balkonech; komínky, výlezy a antény na střechách
import * as THREE from 'three';
import { Geo } from './geo.js';
import { Inst } from './props.js';
import * as A from './assets.js';
const ZEL = [.050, .105, .026], hash = i => { const x = Math.sin(i * 12.9898 + 4.1414) * 43758.5453; return x - Math.floor(x); };

function truhlik() { // samozavlažovací truhlík s převislými květinami; barva květů podle instance
  const g = new Geo().set([.22, .10, .055], [.7]).box(.78, .15, .16, 0, 0, .09); for (let i = 0; i < 44; i++) { const x = (hash(i) - .5) * .80, z = .02 + hash(i + 50) * .19, y = .13 + hash(i + 90) * .17 - (z > .13 ? .10 * hash(i + 7) : 0), s = .028 + .034 * hash(i + 130), a = hash(i + 170) * 2 * Math.PI; g.at(x, y, z, a, (hash(i + 210) - .5) * 1.4).set(i % 5 < 2 ? [1, 1, 1] : ZEL, [.85, .04, 0, i % 5 < 2 ? 1 : 0]).quad([-s, -s, 0], [s, -s, 0], [s, s, 0], [-s, s, 0]); } return g;
}
function pradlo(v) { // sušák na lodžii: řada kusů prádla na šňůře
  const g = new Geo().set([.5, .51, .52], [.4, .2]).tube([[-.85, 0, 0], [.85, 0, 0]], .008, 5); let x = -.80, i = v * 31; while (x < .62) { const w = .22 + hash(i) * .30, h = .34 + hash(i + 3) * .42, c = [[.62, .62, .60], [.10, .16, .30], [.42, .07, .06], [.60, .50, .30], [.12, .22, .16], [.35, .40, .46], [.55, .32, .36]][Math.floor(hash(i + 5) * 7)], q = (hash(i + 9) - .5) * .07; g.set(c, [.95]).quad([x, -h, q], [x + w, -h - .02, q * .3], [x + w, 0, 0], [x, 0, 0]); x += w + .03 + hash(i + 11) * .07; i++; } return g;
}
function parabola(r) { // talíř otočený do +x (jih se nastaví natočením instance), ramínko a držák
  const g = new Geo().at(.10, 0, 0, 0, 0, .42).set([.62, .62, .61], [.45, .06]); const n = 14, K = []; for (let i = 0; i <= 3; i++) { const q = i / 3, R = r * q, x = .16 * r * q * q / .35; K[i] = []; for (let j = 0; j <= n; j++) { const a = j / n * 2 * Math.PI; K[i][j] = g.v(x, Math.cos(a) * R * 1.06, Math.sin(a) * R, 1, -Math.cos(a) * q * .8, -Math.sin(a) * q * .8); } } for (let i = 0; i < 3; i++) for (let j = 0; j < n; j++) { const a = K[i][j], b = K[i][j + 1], c = K[i + 1][j + 1], d = K[i + 1][j]; g.i.push(a, b, c, a, c, d); }
  return g.set([.16, .16, .165], [.5, .2]).tube([[.10, -r, 0], [r * .55, -r * .62, 0], [r * .95, -r * .05, 0]], .011, 5).box(.09, .06, .06, r * .95, -r * .08, 0).at().tube([[0, -r * 1.5, 0], [0, 0, 0]], .02, 6);
}
function klima() { const g = new Geo().set([.66, .665, .66], [.5, .05]).box(.80, .55, .29, 0, 0, 0).set([.10, .10, .105], [.8]); for (let k = 0; k < 9; k++) { const r = .055 + .02 * k; if (r > .22) break; const P = []; for (let j = 0; j <= 18; j++) { const a = j / 18 * 2 * Math.PI; P.push([-.12 + Math.cos(a) * r, .275 + Math.sin(a) * r, .151]); } g.tube(P, .0045, 4); } return g.set([.05, .05, .052], [.8]).box(.42, .42, .006, -.12, .065, .144).set([.35, .355, .36], [.4, .2]).box(.05, .03, .34, -.3, -.03, 0).box(.05, .03, .34, .3, -.03, 0); }
function markyza() { const g = new Geo().set([1, 1, 1], [.9, .04, 0, 1]); g.quad([-.5, -.42, .95], [.5, -.42, .95], [.5, 0, .02], [-.5, 0, .02]).quad([-.5, -.60, .95], [.5, -.60, .95], [.5, -.42, .95], [-.5, -.42, .95]); return g; }
// větrací hlavice panelového domu: plechová skříň na nízkém soklu se stříškou; dvojitá má skříně spojené ležatým potrubím
function hlavice(n, c) {
  const g = new Geo(), skrin = x => { g.set(0x8f8c86, [.9]).box(1.06, .16, .92, x, 0, 0).set(c, [.5, .35]).box(.86, .62, .74, x, .16, 0).set(0x2b2d2f, [.8]).box(.88, .10, .76, x, .66, 0).set(c, [.48, .35]).box(1.02, .05, .90, x, .84, 0).box(.12, .10, .12, x, .76, 0); };
  if (n === 1) { skrin(0); return g; } skrin(-.98); skrin(.98); g.set(c, [.42, .45]).tube([[-.6, .46, 0], [.6, .46, 0]], .19, 10); for (const x of [-.28, .28]) g.set(0x74797c, [.5, .4]).tube([[x - .02, .46, 0], [x + .02, .46, 0]], .205, 10); return g;
}
const komin = () => new Geo().set([.46, .465, .46], [.5, .2]).cyl(.085, .085, .55, 9, 0, 0, 0, false).cyl(.15, .04, .09, 9, 0, .60, 0).set([.30, .30, .29], [.8]).cyl(.17, .12, .06, 9);
const vylez = () => new Geo().set([.34, .34, .33], [.8]).box(1.05, .38, 1.05).set([.42, .43, .44], [.35, .3]).box(1.12, .05, 1.12, 0, .38, 0).set([.20, .24, .27], [.1, .1]).box(.86, .02, .86, 0, .43, 0);
// stožárek mobilního operátora na hraně strojovny: trubka, panelové antény ven (+x), pod nimi jednotky a kabely; druh 2 má místo druhého panelu mikrovlnný talíř
function stozarek(druh) {
  const g = new Geo().set([.42, .43, .44], [.45, .3]).cyl(.05, .045, 4.7, 8, 0, -1.4, 0); for (const y of [-1.1, -.3]) g.box(.26, .05, .10, -.10, y, 0);
  const panel = (ry, x) => { g.at(0, 0, 0, ry).set([.60, .61, .61], [.55, .04]).box(.13, 2.05, .30, x, 1.12, 0).set([.42, .43, .44], [.45, .3]); for (const y of [1.35, 2.9]) g.box(x, .05, .06, x / 2, y, 0); g.set([.50, .51, .51], [.6]).box(.16, .48, .32, x - .06, .42, 0).set([.03, .03, .035], [.7]).tube([[x, 1.12, .05], [x * .7, .98, .04], [x * .5, .9, .02]], .018, 5).at(); };
  panel(druh === 1 ? .62 : .2, .30); if (druh === 1) panel(-.62, .30); else g.at(0, 0, 0, -1.1).set([.62, .63, .63], [.5, .04]).at(.30, 2.3, .34, -1.1, 0, -Math.PI / 2).cyl(.31, .31, .22, 16).at();
  return g.set([.03, .03, .035], [.7]).tube([[.05, .4, .03], [.07, -.5, .03], [.06, -1.4, .03]], .025, 5);
}
function skrinka() { return new Geo().set([.55, .56, .56], [.5, .06]).box(.72, 1.55, .72, 0, .28, 0).set([.42, .43, .43], [.55, .06]).box(.62, 1.35, .02, 0, .38, .37).box(.80, .05, .80, 0, 1.83, 0).set([.30, .31, .31], [.6, .2]).box(.95, .10, .95, 0, .18, 0).box(.10, .18, .95, -.38, 0, 0).box(.10, .18, .95, .38, 0, 0); }
function antena() { const g = new Geo().set([.40, .41, .42], [.45, .3]).cyl(.022, .018, 3.4, 6); for (const [y, l, n, s] of [[3.25, 1.15, 9, .20], [2.55, .85, 6, .34]]) { g.box(l, .014, .014, l * .32, y, 0); for (let i = 0; i < n; i++) g.box(.008, .008, s * (1 - i * .035) * 2, -.12 * l + i * l / n, y + .012, 0); } return g.set([.25, .25, .25], [.8]).box(.5, .10, .5, 0, 0, 0); }
const vzt = () => new Geo().set([.52, .53, .54], [.45, .15]).box(2.2, 1.05, 1.3, 0, .18, 0).set([.10, .10, .105], [.8]).box(.02, .8, 1.05, 1.105, .3, 0).cyl(.38, .38, .10, 16, -.45, 1.23, 0).set([.45, .46, .47], [.4, .2]).box(.9, .45, .5, -1.5, .3, 0).set([.18, .18, .18], [.8]).box(2.1, .18, .1, 0, 0, .55).box(2.1, .18, .1, 0, 0, -.55);

export async function zivot(B) {
  const L = B.world.domy.L, k0 = B.q.id === 'usporna' ? .55 : 1, I = [], T = { kv: [], pr: [[], [], []], pa: [], kl: [], ma: [] }, KV = [[.62, .05, .06], [.70, .16, .30], [.72, .70, .66], [.55, .10, .35], [.75, .42, .06]], MA = [[.10, .22, .14], [.46, .10, .07], [.62, .54, .38], [.14, .20, .34], [.60, .36, .08]];
  for (let i = 0, n = 0; i < L.length; i += 8, n++) {
    const [x, y, z, a, w, v] = L.subarray(i, i + 6), c = Math.cos(a), s = Math.sin(a), pr = Math.max(v, .07), bod = (u, o, h, q = {}) => ({ x: x + c * u + s * o, y: y + h, z: z - s * u + c * o, a, ...q }), h = m => hash(n * 7.13 + m);
    if (h(1) < .20) { T.kv.push(bod((h(2) - .5) * w * .4 - .4, pr, .80, { c: KV[Math.floor(h(3) * 5)] })); if (h(4) < .6 && w > 2.4) T.kv.push(bod((h(2) - .5) * w * .4 + .42, pr, .80, { c: KV[Math.floor(h(5) * 5)] })); }
    if (h(6) < .11 && w > 2) T.pr[Math.floor(h(7) * 3)].push(bod((h(8) - .5) * (w - 1.9), Math.min(pr, .5) - .45, 1.62 + h(9) * .2));
    if (h(10) < .10 && c > -.35) T.pa.push(bod((h(11) < .5 ? -1 : 1) * (w / 2 - .5), pr + .12, 1.15, { a: -Math.PI / 2 + (h(12) - .5) * .5 }));
    if (h(13) < .035) T.kl.push(bod((h(14) < .5 ? -1 : 1) * (w / 2 + .62), .19, .25));
    if (h(15) < .035 && w < 4.2) T.ma.push(bod(0, Math.max(v - .1, 0), 2.42, { c: MA[Math.floor(h(16) * 5)], sir: w }));
  }
  const add = (g, L, d, st) => { const i = new Inst(B, g, L, d * k0, st); I.push(i); return i; };
  add(truhlik(), T.kv, 75, false); T.pr.forEach((q, i) => add(pradlo(i), q, 85, false)); add(parabola(.40), T.pa, 130, false); add(klima(), T.kl, 110, false);
  // markýzy se dělají zvlášť pro tři šířky lodžií, aby látka seděla mezi stěny
  for (const s of [2.6, 3.2, 3.9]) { const g = markyza(); for (let i = 0; i < g.p.length; i += 3) g.p[i] *= s - .15; add(g, T.ma.filter(m => Math.abs(m.sir - s) < .35), 140, false); }
  const S = await A.json('strechy_veci.json'), at = q => { const o = []; for (let i = 0; i < q.length; i += 4) o.push({ x: q[i], y: q[i + 1], z: q[i + 2], a: q[i + 3] }); return o; };
  for (const [k, n, c] of [['hlavice2', 2, 0xa7adb0], ['hlavice1', 1, 0xa7adb0], ['hlavice2h', 2, 0x7d4a38], ['hlavice1h', 1, 0x7d4a38]]) if (S[k]?.length) add(hlavice(n, c), at(S[k]), 300, false);
  add(komin(), at(S.komin), 260, false); add(vylez(), at(S.vylez), 260, false); add(antena(), at(S.antena), 420, false); if (S.stozar1) { add(stozarek(1), at(S.stozar1), 900, true); add(stozarek(2), at(S.stozar2), 900, true); add(skrinka(), at(S.skrine), 420, true); } add(parabola(.45), at(S.parabola).map(t => ({ ...t, y: t.y + .75 })), 240, false); add(vzt(), at(S.vzt), 320, true);
  let lp = null, t = 0; return { I, pocty: Object.fromEntries(Object.entries(T).map(([k, v]) => [k, v.flat().length])), update(cam, dt) { t -= dt; if (lp && t > 0 && lp.distanceToSquared(cam.position) < 36) return; t = 2; (lp ??= new THREE.Vector3()).copy(cam.position); for (const i of I) i.update(lp, 1); } };
}
