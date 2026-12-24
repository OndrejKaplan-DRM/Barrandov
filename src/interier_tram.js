// Vnitřek tramvají 15T a T3R.P podle fotek (Wikimedia Commons, seznam v docs/PREDLOHY.md): klenutý strop, šikmé panely s mapami, červené sloupky dveří a nerez v 15T; žluté tyče s poutky, černá sedadla a přepážka kabiny v T3
import { Geo } from './geo.js';
// druhy materiálu viz interier.js: 1 zářivka, 2 podlaha, 3 dřevo (u novějších vozů plast), 4 látka, 9 křídlo dveří, 11 obrazovka, 13 plakáty a mapy, 14 strop, 15 svítící řádek, 16 potah T3, 17 mramorový laminát
const BI = [.62, .63, .62], SE = [.40, .41, .42], TM = [.040, .043, .050], CR = [.36, .016, .022], NE = [.27, .275, .285], ZL = [.66, .47, .02], OR = [.72, .33, .015], DREVO = [.50, .30, .13], PODL = [.275, .28, .285];
const pl = [.55, .05], kov = [.24, .38], lak = [.34, .06];
const tyc = (g, P, r = .017, c = NE, m = kov) => { g.at().set(c, m).tube(P, r, 8); };
// profil protažený podél x: P = [[y, z], …] shora viděno zevnitř
const pas = (g, x0, x1, P) => { for (let i = 0; i < P.length - 1; i++) { const [a, b] = [P[i], P[i + 1]]; g.quad([x0, a[0], a[1]], [x1, a[0], a[1]], [x1, b[0], b[1]], [x0, b[0], b[1]]); } };
// skořepina sedadla: profil (x, y) od předního okraje po horní hranu opěradla, šířka se nahoře zužuje
const PROFIL = [[.215, .405], [.19, .435], [.05, .425], [-.10, .42], [-.18, .45], [-.225, .53], [-.255, .70], [-.285, .86], [-.31, .97]];
function skorepina(g, w0, w1, t, od = 0) { const n = PROFIL.length; for (let i = od; i < n - 1; i++) { const [xa, ya] = PROFIL[i], [xb, yb] = PROFIL[i + 1], a = w0 + (w1 - w0) * i / (n - 1), b = w0 + (w1 - w0) * (i + 1) / (n - 1), z = i > 3 ? [-t, 0] : [0, -t]; g.quad([xa, ya, a], [xa, ya, -a], [xb, yb, -b], [xb, yb, b]).quad([xa + z[0], ya + z[1], -a], [xa + z[0], ya + z[1], a], [xb + z[0], yb + z[1], b], [xb + z[0], yb + z[1], -b]); for (const s of [1, -1]) g.quad([xa, ya, a * s], [xb, yb, b * s], [xb + z[0], yb + z[1], b * s], [xa + z[0], ya + z[1], a * s]); } }
function sedadlo15(g, x, z, o, fl) {
  const u = o > 0 ? 0 : Math.PI; g.at(x, fl, z, u).set(DREVO, [.5, .05, 0, 3]); skorepina(g, .215, .195, .016);
  g.set([.022, .023, .025], [.5, .06]).tube([[-.30, .90, -.196], [-.318, 1.045, -.185], [-.318, 1.045, .185], [-.30, .90, .196]], .016, 7).box(.022, .055, .37, -.312, .93, 0).box(.30, .05, .30, .02, .36, 0).box(.09, .36, .10, 0, 0, 0); g.at();
}
function sedadloT3(g, x, z, o, fl) {
  const u = o > 0 ? 0 : Math.PI; g.at(x, fl, z, u).set([.032, .034, .038], [.32, .06]); skorepina(g, .225, .205, .030); g.set([.42, .43, .44], [.5, .05]).box(.40, .030, .47, .02, .385, 0); g.set([1, 1, 1], [.95, .04, 0, 16]).box(.34, .028, .38, .02, .425, 0).quad([-.205, .50, .175], [-.205, .50, -.175], [-.272, .90, -.165], [-.272, .90, .165]);
  g.set([.032, .034, .038], [.32, .06]).tube([[-.30, .92, -.20], [-.325, 1.075, -.17], [-.325, 1.075, .17], [-.30, .92, .20]], .020, 7).box(.03, .05, .38, -.316, .95, 0).set(TM, [.55, .1]).box(.32, .30, .10, -.02, .07, 0).box(.42, .07, .12, 0, 0, 0); g.at();
}
// označovač: oblé oranžové tělo, tmavé okénko, zelené světlo
const oznacovac = (g, x, y, z, u = 0) => { g.at(x, y, z, u).set(OR, [.38, .05]).box(.12, .24, .10, 0, .03, 0).box(.105, .32, .085, 0, -.01, 0).box(.13, .17, .07, 0, .065, 0).set([.015, .017, .02], [.2]).box(.062, .055, .004, 0, .20, .052).set([.08, .55, .18], [.3, .04, .05, 1]).box(.030, .010, .005, 0, .185, .054).set([.02, .02, .022], [.5]).box(.07, .006, .03, 0, .305, .02); g.at(); };
// okna boční stěny: rám, sloupky, vodorovný příčník a horní výklopná část; volná je vynechaná u dveří
function okna(g, gl, a, c, s, w, yb, yt, sl, pric, ram = TM) {
  const z = w * s, l = c - a, n = Math.max(1, Math.round(l / sl)); gl.at().set([.1, .1, .1], [.1]).quad([a, yb, z], [c, yb, z], [c, yt, z], [a, yt, z]);
  for (let k = 0; k <= n; k++) { const x = a + l * k / n, k0 = k === 0 || k === n; g.at().set(ram, pl).box(k0 ? .08 : .13, yt - yb, .07, x + (k === 0 ? .04 : k === n ? -.04 : 0), yb, z + .015 * s); }
  g.box(l, .05, .07, (a + c) / 2, yb - .01, z + .015 * s).box(l, .06, .07, (a + c) / 2, yt - .05, z + .015 * s);
  for (let k = 0; k < n; k++) { const x0 = a + l * k / n + .06, x1 = a + l * (k + 1) / n - .06, r = .10; for (const [x, y, u, v] of [[x0, yb + .04, 1, 1], [x1, yb + .04, -1, 1], [x1, yt - .05, -1, -1], [x0, yt - .05, 1, -1]]) for (let i = 0; i < 3; i++) { const b = i / 3 * Math.PI / 2, d = (i + 1) / 3 * Math.PI / 2, P = t => [x + u * r * (1 - Math.cos(t)), y + v * r * (1 - Math.sin(t)), z]; g.quad([x, y, z], P(b), P(d), [x, y, z]); }
    if (x1 - x0 > .8 && pric) { g.box(x1 - x0, .045, .055, (x0 + x1) / 2, pric, z + .01 * s).box(.05, yt - pric - .05, .05, (x0 + x1) / 2, pric, z + .01 * s).set([.02, .02, .022], [.6]).box(.035, .035, .05, (x0 + x1) / 2 + .06, pric + .10, z - .04 * s); g.set(ram, pl); } }
}
// dvoukřídlé dveře s posuvem do stran
function dvere(g, gl, dx, dw, w, fl, yt, sloup, madlo) {
  const h = dw / 2, z = w; g.at().set(TM, pl).box(dw + .1, .22, .13, dx, yt - .02, z - .01).set([.12, .12, .125], pl).box(dw, .02, .10, dx, fl - .005, z).set([.62, .43, .02], [.6]).box(dw - .1, .006, .05, dx, fl + .012, z - .08);
  for (const q of [-1, 1]) {
    const a = q < 0 ? dx - h + .03 : dx + .005, c = q < 0 ? dx - .005 : dx + h - .03, m = (a + c) / 2, l = c - a, o = q * h * .93; g.set(TM, [.5, .06, o, 9]).box(l, .30, .035, m, fl + .02, z - .005).box(l, .05, .035, m, fl + 1.02, z - .005).box(l, .07, .035, m, yt - .09, z - .005).box(.05, yt - fl - .1, .035, a + .025, fl + .02, z - .005).box(.05, yt - fl - .1, .035, c - .025, fl + .02, z - .005);
    g.set(madlo, [.3, .3, o, 9]).box(.026, .95, .026, q < 0 ? c - .1 : a + .1, fl + .70, z - .07); gl.at().set([.1, .1, .1], [.1, .04, o, 9]).quad([a + .05, fl + .32, z], [c - .05, fl + .32, z], [c - .05, yt - .09, z], [a + .05, yt - .09, z]);
    const x = dx + q * (h + .055); g.at().set(sloup, lak).box(.11, yt - fl + .1, .19, x, fl, z - .045); g.set([.75, .76, .75], [.4]).box(.07, .13, .012, x, fl + 1.02, z - .147).set([.02, .02, .022], [.4]).box(.07, .05, .014, x, fl + 1.20, z - .147).set([.04, .42, .10], [.4, .04, .03, 1]).box(.035, .035, .018, x, fl + 1.32, z - .147);
  }
}
// krajní úseky boční stěny mezi dveřmi: [od, do]
const useky = (x0, x1, D) => { const b = [x0, ...D.flatMap(d => [d[0] - d[1] / 2 - .11, d[0] + d[1] / 2 + .11]).sort((a, c) => a - c), x1], o = []; for (let i = 0; i < b.length; i += 2) if (b[i + 1] - b[i] > .04) o.push([b[i], b[i + 1]]); return o; };

// ---------- 15T: článek 'cab' s kabinou řidiče vpředu, 'mid' střední
export function clanek(part) {
  const g = new Geo(), gl = new Geo(), mid = part === 'mid', L = mid ? 9 : 10.6, w = 1.165, fl = .40, yb = 1.10, yt = 2.36, D = mid ? [[-2.4, 1.35], [2.4, 1.35]] : [[-.9, 1.35], [-3.9, 1.35]], S = [], x0 = -L / 2, x1 = L / 2 - (mid ? 0 : 2.45);
  g.at().set(PODL, [.7, .04, 0, 2]).quad([x0, fl, w], [x1, fl, w], [x1, fl, -w], [x0, fl, -w]);
  // strop: klenba uprostřed, světlo v hraně, červený pruh, šikmý panel s mapami nad okny
  const KL = []; for (let i = 0; i <= 8; i++) { const t = -1 + i / 4; KL.push([2.60 + .13 * (1 - t * t), t * .50]); } g.set([1, 1, 1], [.34, .06, 0, 14]); pas(g, x0, x1, KL);
  for (const s of [-1, 1]) { g.set(BI, pl); pas(g, x0, x1, [[2.60, .50 * s], [2.565, .53 * s], [2.565, .555 * s]]); g.set([.85, .86, .84], [.4, .04, 0, 1]); pas(g, x0, x1, [[2.565, .555 * s], [2.565, .62 * s]]); g.set(CR, lak); pas(g, x0, x1, [[2.565, .62 * s], [2.60, .66 * s], [2.585, .74 * s]]); g.set(BI, pl); pas(g, x0, x1, [[2.585, .74 * s], [2.565, .78 * s]]); g.set([1, 1, 1], [.30, .05, s, 13]); pas(g, x0, x1, [[2.565, .78 * s], [2.40, 1.06 * s]]); g.set(BI, pl); pas(g, x0, x1, [[2.40, 1.06 * s], [2.345, 1.125 * s], [2.34, w * s]]); }
  for (const s of [-1, 1]) for (const [a, c] of useky(x0, x1, s > 0 ? D : [])) { const m = (a + c) / 2, l = c - a, z = w * s; g.at().set([.60, .61, .61], pl).box(l, yb - fl - .02, .05, m, fl, z + .015 * s).set(BI, pl).box(l, .035, .12, m, yb - .03, z - .01 * s).set([.15, .155, .16], pl).box(l, .10, .03, m, fl, z - .025 * s); okna(g, gl, a, c, s, w, yb, yt, 1.62, 1.98); }
  for (const d of D) dvere(g, gl, d[0], d[1], w, fl, yt, CR, NE);
  // nerezové tyče: podélná na každé straně, vzpěry ke stropu, u dveří tyč zahnutá k sedadlu
  for (const s of [-.66, .66]) { tyc(g, [[x0 + .25, 2.30, s], [x0 + .32, 2.12, s], [x1 - .32, 2.12, s], [x1 - .25, 2.30, s]], .017); for (let x = x0 + .9; x < x1 - .5; x += 1.64) { tyc(g, [[x, 2.12, s], [x + .10, 2.58, s * .92]], .014); g.at().set([.03, .03, .033], [.6]).box(.05, .05, .05, x, 2.095, s); } }
  for (const d of D) for (const q of [-1, 1]) { const x = d[0] + q * (d[1] / 2 + .17); tyc(g, [[x, fl + .34, w - .09], [x, fl + .33, w - .36], [x, fl + .42, w - .42], [x - q * .02, fl + 1.3, w - .42], [x, 2.12, .66]], .016); }
  // sedadla: vlevo dvojice, vpravo jednotlivě mezi dveřmi; po skupinách proti sobě
  const vol = x => D.every(d => Math.abs(x - d[0]) > d[1] / 2 + .45), dal = [];
  for (let x = x0 + .78; x < (mid ? x1 - .6 : x1 - .5); x += .80) for (const s of [-1, 1]) { if (s > 0 && !vol(x)) continue; if (s < 0 && !mid && Math.abs(x + 2.4) < .7) continue; const o = Math.floor((x + 9) / 2.4) % 2 ? 1 : -1; for (const z of s < 0 && (mid || x < 1.2) ? [.90, .46] : [.90]) { sedadlo15(g, x, s * z, o, fl); S.push([x, s * z, o]); } if (dal[s + 1] === undefined || x - dal[s + 1] > 1.5) { dal[s + 1] = x; const z = s * (s < 0 && (mid || x < 1.2) ? .27 : .71); tyc(g, [[x - .315 * o, fl + 1.0, z], [x - .33 * o, 1.75, z], [x - .25 * o, 2.12, s * .66]], .016); } }
  for (const d of D) { const x = d[0] - d[1] / 2 - .17; oznacovac(g, x, fl + 1.02, w - .42, -Math.PI / 2); }
  // obrazovky u stropu a svítící řádek na portálu kloubu
  for (const x of mid ? [0] : [x0 + 5.2]) { g.at().set([.02, .02, .022], [.4]).box(.06, .33, 1.10, x, 2.13, 0); g.set([1, 1, 1], [.3, 2.165, 1, 11]).quad([x + .032, 2.165, .52], [x + .032, 2.165, -.52], [x + .032, 2.425, -.52], [x + .032, 2.425, .52]).quad([x - .032, 2.165, -.52], [x - .032, 2.165, .52], [x - .032, 2.425, .52], [x - .032, 2.425, -.52]); tyc(g, [[x, 2.46, -.4], [x, 2.66, -.4]], .012); tyc(g, [[x, 2.46, .4], [x, 2.66, .4]], .012); }
  // kloub: světlý portál s podestou nad podvozkem, točna v podlaze, měch
  for (const e of mid ? [-1, 1] : [-1]) {
    const X = e * L / 2; g.at().set([.52, .53, .545], [.5, .05]); for (const s of [-1, 1]) g.box(.42, 2.0, .30, X - e * .21, fl, s * 1.02).box(.95, .24, .62, X - e * .52, fl, s * .87); g.box(.10, .24, 1.75, X - e * .05, 2.36, 0).set([.03, .03, .033], pl).box(.05, .11, 1.02, X - e * .125, 2.40, 0).set([1, 1, 1], [.3, 2.41, 1, 15]).quad([X - e * .152, 2.41, .48 * e], [X - e * .152, 2.41, -.48 * e], [X - e * .152, 2.50, -.48 * e], [X - e * .152, 2.50, .48 * e]);
    g.set([.10, .10, .105], [.6, .1]).cyl(.60, .60, .012, 28, X - e * .02, fl, 0).set([.32, .33, .34], [.35, .4]).cyl(.63, .63, .006, 28, X - e * .02, fl, 0);
    for (let k = 0; k < 5; k++) { const x = X + e * (.02 + k * .07), r = k % 2 ? .98 : 1.06; g.at().set(k % 2 ? [.03, .03, .032] : [.07, .07, .075], [.95]).box(.06, 2.2, .07, x, fl, r).box(.06, 2.2, .07, x, fl, -r).box(.06, .07, 2 * r, x, 2.52, 0).box(.07, .03, 2 * r, x, fl - .02, 0); }
  }
  if (!mid) kabina15(g, gl, L / 2, fl); return { g, gl, S };
}
function kabina15(g, gl, X, fl) {
  const x = X - 2.45, SV = [.56, .57, .57]; g.at().set([.30, .31, .32], pl).box(.05, 2.25, .62, x, fl, -.86).box(.05, 2.25, .5, x, fl, .92).box(.05, .45, 1.3, x, 2.25, .1).set([.17, .18, .19], pl).box(.05, .95, 1.3, x, fl, .1); gl.at().set([.02, .02, .02], [.1]).quad([x, fl + .95, -.55], [x, fl + .95, .67], [x, 2.25, .67], [x, 2.25, -.55]);
  g.set([1, 1, 1], [.3, 2.41, 1, 15]).quad([x - .03, 2.41, -.48], [x - .03, 2.41, .48], [x - .03, 2.50, .48], [x - .03, 2.50, -.48]);
  g.set([.075, .078, .082], [.8, .04, 0, 2]).quad([x, fl + .06, 1.0], [X - .3, fl + .06, .6], [X - .3, fl + .06, -.6], [x, fl + .06, -1.0]); g.set([.09, .092, .097], [.75]).box(.62, .72, 1.72, X - .62, fl + .06, 0).quad([X - .93, 1.18, .86], [X - .93, 1.18, -.86], [X - .32, 1.30, -.66], [X - .32, 1.30, .66]).box(.05, .16, 1.5, X - .90, 1.16, 0);
  for (const [z, w] of [[-.42, .30], [0, .30], [.40, .24]]) g.set([.02, .02, .022], [.3]).box(.03, .19, w, X - .80, 1.22, z).set([.05, .16, .22], [.3, .04, .02, 1]).box(.032, .14, w - .05, X - .803, 1.245, z); for (let i = 0; i < 14; i++) g.set(i % 5 === 0 ? [.5, .05, .03] : i % 3 === 0 ? [.05, .3, .1] : [.28, .28, .3], [.5]).box(.02, .014, .022, X - .86 + (i % 2) * .05, 1.19, -.7 + i * .108); g.set([.12, .12, .13], [.5]).cyl(.025, .03, .16, 8, X - 1.02, 1.18, .62).set([.05, .05, .05], [.6]).cyl(.035, .03, .05, 10, X - 1.02, 1.34, .62);
  g.set([.10, .10, .11], [.9, .04, 0, 4]).box(.5, .12, .5, X - 1.55, fl + .50, 0).box(.12, .72, .48, X - 1.84, fl + .58, 0).box(.12, .2, .28, X - 1.86, fl + 1.34, 0).set(TM, pl).box(.12, .46, .12, X - 1.55, fl + .06, 0);
  // rám čelního skla a boční okna kabiny
  const A = [[X - .10, 1.10, .0], [X - .22, 1.12, .52], [X - .62, 1.16, .92], [X - 1.35, 1.16, 1.12]], T = A.map(([a, b, c], i) => [a - [.55, .55, .50, .25][i], 2.50, c * .95]), tr = (P, r) => tyc(g, P, r, TM, pl);
  for (const s of [1, -1]) { const z = p => [p[0], p[1], p[2] * s]; tr(T.map(z), .05); tr(A.map(z), .04); tr([A[2], T[2]].map(z), .055); tr([A[3], T[3]].map(z), .05); g.at().set(SV, pl).box(1.12, .72, .05, X - 1.9, fl, 1.13 * s); for (let i = 0; i < 3; i++) gl.at().set([.1, .1, .1], [.1]).quad(...[A[i], A[i + 1], T[i + 1], T[i]].map(z)); g.set([.62, .63, .62], pl).quad(...[T[0], T[1], [x, 2.7, .9], [x, 2.7, 0]].map(z)).quad(...[T[1], T[3], [x, 2.6, 1.16], [x, 2.7, .9]].map(z)); }
  tyc(g, [[X - .16, 1.16, -.34], [X - .42, 1.86, .10]], .012, [.03, .03, .03], pl);
}

// ---------- T3R.P
export function t3() {
  const g = new Geo(), gl = new Geo(), L = 13.9, fl = .93, w = 1.15, yb = 1.62, yt = 2.70, ce = 3.04, S = [], D = [[4.65, 1.25], [0, 1.25], [-4.65, 1.25]], x0 = -L / 2 + .8, x1 = -x0, PR = 4.0;   // PR: přepážka kabiny
  g.at().set(PODL, [.7, .04, 0, 2]).quad([x0, fl, w], [x1, fl, w], [x1, fl, -w], [x0, fl, -w]);
  // bílý klenutý strop, nad okny oblouk s plakáty, dvě řady krátkých zářivek
  const KL = []; for (let i = 0; i <= 8; i++) { const t = -1 + i / 4; KL.push([ce - .03 + .07 * (1 - t * t), t * .62]); } g.set([.68, .68, .66], [.38, .06]); pas(g, x0, x1, KL); for (let x = x0 + 1; x < x1; x += 1.62) g.set([.30, .30, .30], pl).box(.012, .006, 1.2, x, ce + .02, 0);
  for (const s of [-1, 1]) { g.at().set([.68, .68, .66], [.38, .06]); pas(g, x0, x1, [[ce - .03, .62 * s], [ce - .05, .70 * s]]); g.set([1, 1, 1], [.28, .06, s, 13]); pas(g, x0, x1, [[ce - .05, .70 * s], [ce - .11, .86 * s], [ce - .22, 1.02 * s]]); g.set([.60, .60, .58], pl); pas(g, x0, x1, [[ce - .22, 1.02 * s], [yt + .02, 1.12 * s], [yt, w * s]]); for (let x = x0 + .8; x < x1 - .8; x += 1.62) g.set([.85, .86, .84], [.4, .04, 0, 1]).box(1.05, .035, .075, x + .4, ce - .10, .66 * s); }
  for (const s of [-1, 1]) for (const [a, c] of useky(x0, x1, s > 0 ? D : [])) { const m = (a + c) / 2, l = c - a, z = w * s; g.at().set([1, 1, 1], [.42, .05, 0, 17]).box(l, yb - fl - .02, .05, m, fl, z + .015 * s).set(TM, pl).box(l, .20, .10, m, fl, z - .05 * s).box(l, .03, .08, m, yb - .03, z - .01 * s); okna(g, gl, a, c, s, w, yb, yt, 1.28, 2.24); }
  for (const d of D) dvere(g, gl, d[0], d[1], w, fl, yt, [.055, .058, .062], ZL);
  // žluté tyče: dvě řady nad sedadly s poutky, dvě u středu stropu, svislé s patkou
  const zl = (P, r = .019) => tyc(g, P, r, ZL, [.35, .12]);
  for (const s of [-.62, .62]) { zl([[x0 + .3, ce - .06, s], [x0 + .3, ce - .27, s], [PR - .2, ce - .27, s], [PR - .2, ce - .06, s]]); zl([[x0 + .5, ce - .13, s * .42], [PR - .4, ce - .13, s * .42]], .015); for (let x = x0 + .8; x < PR - .3; x += 1.62) { zl([[x, ce - .27, s], [x, ce - .05, s * .98]], .013); zl([[x + .4, ce - .13, s * .42], [x + .4, ce + .01, s * .42]], .012); }
    for (let x = x0 + 1.15; x < PR - .4; x += .81) { g.at().set([.24, .25, .26], [.5]).box(.045, .13, .034, x, ce - .40, s); const P = []; for (let i = 0; i <= 12; i++) { const a = i / 12 * 2 * Math.PI; P.push([x + .052 * Math.sin(a), ce - .475 + .080 * Math.cos(a), s + .012 * Math.sin(a)]); } zl(P, .0075); } }
  const svisla = (x, z, oz) => { zl([[x, fl, z], [x, ce - .27, z]]); g.at().set(ZL, [.35, .12]).cyl(.045, .022, .07, 10, x, fl, z).box(.06, .06, .06, x, ce - .30, z); if (oz) { g.set([.02, .02, .022], [.4]).cyl(.0215, .0215, .75, 8, x, fl + .50, z, false); oznacovac(g, x, fl + .92, z + (z < 0 ? .06 : -.06), z < 0 ? 0 : Math.PI); } };
  const vol = x => D.every(d => Math.abs(x - d[0]) > d[1] / 2 + .4); let k = 0;
  for (let x = x0 + .62; x < PR - .5; x += .80, k++) for (const s of [-1, 1]) { if (s > 0 && !vol(x)) continue; sedadloT3(g, x, s * .86, 1, fl); S.push([x, s * .86, 1]); if (k % 2 === 0) svisla(x - .33, s * .60, s < 0 && k % 4 === 0); }
  for (const d of D) for (const q of [-1, 1]) if (d[0] + q > x0 + .4 && d[0] + q * .8 < x1 - .4) { svisla(d[0] + q * (d[1] / 2 + .20), .66, q < 0 && d[0] < 4); g.at().set([.02, .025, .02], [.4]).box(.10, .10, .06, d[0] + q * (d[1] / 2 + .20), fl + 1.12, .62).set([.03, .40, .16], [.4, .04, .03, 1]).cyl(.022, .022, .008, 12, 0, 0, 0); }
  prepazka(g, gl, PR, x1, fl, w, yb, yt, ce);
  for (const e of [1, -1]) { const X = e * x1; g.at().set([1, 1, 1], [.42, .05, 0, 17]).box(.05, .72, 2.1, X, fl, 0).set(TM, pl).box(.06, 1.10, .08, X, yb, .98).box(.06, 1.10, .08, X, yb, -.98).box(.06, .30, 2.1, X, 2.70, 0).box(.06, .10, 1.5, X, 2.99, 0).box(.07, .05, 2.0, X, yb - .02, 0); gl.at().set([.1, .1, .1], [.1]).quad([X, yb, -.95], [X, yb, .95], [X, 2.72, .92], [X, 2.72, -.92]); }
  // zadní lavice pod oknem
  g.at().set([.20, .205, .21], pl).box(.40, .42, 2.1, x0 + .22, fl, 0); return { g, gl, S };
}
// přepážka za řidičem: šedá skříň, mramorový laminát, dveře s oknem, svítící řádek a hodiny; za ní pracoviště řidiče
function prepazka(g, gl, x, X, fl, w, yb, yt, ce) {
  const SK = [.15, .165, .185]; g.at().set(SK, [.5, .06]).box(.42, ce - fl - .05, .62, x + .21, fl, -.84).set([.10, .11, .125], [.5, .06]).box(.012, .006, .56, x - .003, fl + 1.18, -.84).box(.012, .006, .56, x - .003, fl + .05, -.84).set([.70, .55, .04], [.5]).box(.006, .09, .09, x - .003, fl + 1.36, -.82).box(.006, .09, .09, x - .003, fl + .92, -.82);
  g.set([1, 1, 1], [.42, .05, 0, 17]).box(.04, ce - fl - .05, .62, x + .02, fl, -.22).box(.04, 1.02, .56, x + .02, fl, .37).box(.04, ce - fl - 1.78, .56, x + .02, fl + 1.73, .37).box(.04, .75, .12, x + .02, fl + 1.0, .15).box(.04, .75, .12, x + .02, fl + 1.0, .59).set([.05, .052, .056], pl).box(.05, .74, .03, x + .015, fl + 1.0, .20).box(.05, .74, .03, x + .015, fl + 1.0, .54).box(.05, .03, .34, x + .015, fl + 1.0, .37).box(.05, .03, .34, x + .015, fl + 1.71, .37).set([.45, .46, .46], kov).box(.02, ce - fl - .1, .012, x - .003, fl, .09);
  gl.at().set([.1, .1, .1], [.1]).quad([x + .02, fl + 1.02, .21], [x + .02, fl + 1.02, .53], [x + .02, fl + 1.72, .53], [x + .02, fl + 1.72, .21]); tyc(g, [[x - .05, fl + 1.12, -.50], [x - .05, fl + 1.12, .10]], .015, ZL, [.35, .12]);
  g.at().set([.02, .02, .022], [.4]).box(.05, .13, 1.16, x - .02, ce - .27, .02); g.set([1, 1, 1], [.3, ce - .255, 1, 15]).quad([x - .048, ce - .255, -.52], [x - .048, ce - .255, .56], [x - .048, ce - .160, .56], [x - .048, ce - .160, -.52]); g.set([.02, .02, .022], [.4]).box(.04, .12, .46, x - .01, ce - .47, -.82).set([.55, .03, .015], [.4, .04, .10, 1]); for (const z of [-.95, -.89, -.79, -.73]) g.box(.004, .055, .026, x - .032, ce - .437, z);
  // boční stěna kabiny u předních dveří: dole laminát, nahoře sklo
  g.at().set([1, 1, 1], [.42, .05, 0, 17]).box(1.15, .95, .035, x + .60, fl, .66).set([.05, .052, .056], pl).box(1.15, .04, .045, x + .60, fl + .94, .66).box(.05, ce - fl - .95, .05, x + 1.16, fl + .92, .66); gl.at().set([.1, .1, .1], [.1]).quad([x + .04, fl + .97, .66], [x + 1.14, fl + .97, .66], [x + 1.14, ce - .15, .66], [x + .04, ce - .15, .66]);
  // pult, sedačka, kontrolér
  g.at().set([.085, .09, .095], [.7]).box(.40, .74, 1.5, X - .26, fl, -.28).quad([X - .52, fl + .80, .46], [X - .52, fl + .80, -1.0], [X - .08, fl + .92, -1.0], [X - .08, fl + .92, .46]).box(.03, .12, 1.46, X - .52, fl + .70, -.27); for (let i = 0; i < 12; i++) g.set(i % 4 === 0 ? [.5, .05, .03] : i % 3 === 0 ? [.05, .3, .1] : [.28, .28, .3], [.5]).box(.022, .014, .024, X - .44 + (i % 2) * .06, fl + .835 + (i % 2) * .016, -.86 + i * .105); g.set([.02, .02, .022], [.3]).cyl(.075, .075, .02, 16, X - .24, fl + .885, -.28).set([.05, .16, .22], [.3, .04, .02, 1]).box(.012, .10, .20, X - .15, fl + .93, .12);
  g.set([.07, .075, .085], [.9, .04, 0, 4]).box(.46, .12, .48, X - 1.05, fl + .46, -.28).box(.12, .62, .46, X - 1.30, fl + .56, -.28).set(TM, pl).box(.12, .46, .12, X - 1.05, fl, -.28);
}
