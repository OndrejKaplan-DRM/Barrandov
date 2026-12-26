// Drobný mobiliář z mapy a ze zaměření (tools/gen2/mobiliar.py): stojany na kola, sloupky, tabule, schránky, závory, pikniková místa
import { Geo } from './geo.js';
const KOV = [0x8f9496, [.45, .6]], TM = [0x2b2f31, [.55, .35]], DR = [0x6d4a2c, [.78, .04]], BET = [0xa7a59d, [.85, .03]];
/** Tvary jednotlivých druhů; čelo je +z, počátek na zemi. Bez značek a nápisů skutečných firem. */
const TVARY = {
  sloupky: g => g.set(...TM).cyl(.055, .055, .92, 10).set(0xe9e6dc, [.6]).cyl(.057, .057, .10, 10, 0, .70, 0),
  schranky: g => g.set(...KOV).box(.07, 1.0, .07, 0, 0, -.06).set(0xd77a14, [.45, .1]).box(.40, .52, .30, 0, .92, 0).box(.42, .06, .32, 0, 1.44, 0).set(0x2a2a2a).box(.24, .025, .01, 0, 1.33, .152).set(0xf4f1e6).box(.20, .16, .008, 0, 1.06, .152),
  parkomaty: g => g.set(0x3b464e, [.5, .3]).box(.36, 1.38, .30).set(0x2a3137, [.5, .3]).box(.38, .16, .32, 0, 1.38, 0).box(.05, .10, .05, 0, 1.54, 0).set(0x141c2b, [.15, .5]).tube([[0, 1.66, -.14], [0, 1.70, .02], [0, 1.66, .14]], .02, 4).box(.34, .02, .30, 0, 1.65, 0)
    .set(0x1f55a5, [.5]).box(.20, .20, .008, 0, 1.12, .152).set(0xf2f3f1, [.5]).box(.024, .13, .004, -.034, 1.155, .158).box(.075, .022, .004, -.008, 1.263, .158).box(.075, .022, .004, -.008, 1.205, .158).box(.022, .08, .004, .034, 1.205, .158)
    .set(0x90a5ae, [.15, .1]).box(.20, .11, .008, -.03, .94, .152).set(0xc9ccce, [.35, .6]).box(.05, .10, .010, .12, .94, .152).set(0x15181a, [.7]).box(.20, .10, .010, 0, .66, .151),
  psi: g => g.set(...KOV).cyl(.03, .03, 1.45, 8).set(0x2f6b3a, [.55, .1]).box(.26, .34, .12, 0, 1.08, .05).set(0xf2f0e8).box(.16, .10, .006, 0, 1.24, .113),
  nabijecky: g => g.set(0xe8eaea, [.4, .1]).box(.42, 1.55, .28).set(0x2d8a57, [.45]).box(.425, .12, .285, 0, 1.30, 0).set(0x101214, [.2]).box(.24, .16, .008, 0, 1.06, .142).set(0x17191a, [.6]).tube([[-.21, .92, .08], [-.34, .62, .12], [-.24, .40, .10], [-.215, .78, .02]], .016, 6),
  pitko: g => g.set(0x37503f, [.5, .3]).cyl(.13, .10, .82, 12).cyl(.21, .23, .07, 14, 0, .82, 0).set(...KOV).tube([[0, .88, -.10], [0, 1.02, -.08], [0, 1.02, .02]], .014, 6),
  stoly: g => { g.set(...DR).box(1.75, .05, .70, 0, .72, 0); for (const s of [-1, 1]) g.box(1.75, .045, .26, 0, .43, s * .68).box(.07, .74, .09, s * .62, 0, -.22).box(.07, .74, .09, s * .62, 0, .22).box(.07, .06, 1.50, s * .62, .38, 0); return g; },
  ohniste: g => { g.set(0x6e6a63, [.9]); for (let k = 0; k < 11; k++) { const a = k / 11 * Math.PI * 2; g.at(Math.cos(a) * .55, 0, Math.sin(a) * .55, a).box(.20, .17, .26); } return g.at().set(0x1a1816, [.98]).cyl(.46, .46, .04, 14); },
  tabule: g => { g.set(...DR); for (const s of [-.62, .62]) g.box(.10, 2.05, .10, s, 0, 0); return g.box(1.55, .05, .42, 0, 2.06, 0).set(0xd9dccf, [.5]).box(1.16, .92, .03, 0, .92, .02).set(0x5f7f57, [.55]).box(1.04, .52, .006, 0, 1.22, .038).set(0x8b8f86).box(1.04, .012, .006, 0, 1.14, .038).box(.72, .012, .006, -.16, 1.07, .038).box(.88, .012, .006, -.08, 1.0, .038); },
  rozcestniky: g => { g.set(0x3f6f45, [.5, .1]).cyl(.035, .035, 2.7, 8).set(0xe6b42a, [.5]); for (const [y, s, r] of [[2.42, 1, 0], [2.24, -1, .5], [2.06, 1, -.7]]) g.at(0, y, 0, r).box(.52, .14, .02, .28 * s, 0, .03); return g.at(); },
  bloky: g => g.set(...BET).box(1.0, .62, .60).box(1.0, .16, .74),
  krize: g => g.set(0x8c877c, [.9]).box(.62, .55, .62).box(.42, .55, .42, 0, .55, 0).set(0x2c2c2e, [.5, .4]).box(.07, 1.35, .05, 0, 1.10, 0).box(.72, .07, .05, 0, 1.95, 0),
  zavory: g => { g.set(0xd9d4c4, [.5, .2]).box(.34, 1.02, .30).set(0x33373a, [.5, .3]).box(.36, .06, .32, 0, 1.02, 0); for (let k = 0; k < 8; k++) g.set(k % 2 ? 0xf0eee8 : 0xc22620, [.5]).box(.52, .09, .05, .44 + k * .52, .88, .06); return g.set(...KOV).box(.06, .86, .06, 4.42, 0, .06); },
};
const DAL = { sloupky: 90, tabule: 150, zavory: 220, stoly: 130, bloky: 150, krize: 170, kola: 110 };
export function mobiliar(props, O, at) {
  const M = O.mob; if (!M) return;
  for (const [k, f] of Object.entries(TVARY)) if (M[k]?.length) { const g = f(new Geo()); g.jm = k; props.add(g, M[k].map(l => ({ ...at(l), a: l[2] })), DAL[k] || 110); }
  if (M.kola?.length) { // stojany na kola: řada oblouků podle kapacity
    const g = new Geo().set(...KOV).tube([[0, 0, -.38], [0, .72, -.38], [0, .80, -.28], [0, .80, .28], [0, .72, .38], [0, 0, .38]], .024, 7), L = [];
    for (const l of M.kola) for (let i = 0; i < l[3]; i++) { const d = (i - (l[3] - 1) / 2) * .85, p = at([l[0] + Math.cos(l[2]) * d, l[1] + Math.sin(l[2]) * d]); L.push({ ...p, a: l[2] }); }
    g.jm = 'kola'; props.add(g, L, DAL.kola);
  }
}
