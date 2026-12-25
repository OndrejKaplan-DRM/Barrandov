// Pohyb psa: krok, klus, stoj, čichání, sed a zvednutá noha spočítané z kloubů (bez Three.js, měří ho test/psi_pohyb.mjs)
/* Délka kroku a podíl opory jsou z měření 29 psů při 0,9–1,1 m/s (PMC5015230): 22 kg krokem 0,74 m a opora 62 %, 6,5 kg klusem 0,45 m a opora 45 %.
   Na jiné velikosti a rychlosti se přepočítávají podle dynamické podobnosti (Alexander a Jayes 1983: délka kroku / výška kyčle ~ Froudeovo číslo^0,34). */
export const KLIP = { stoj: 0, krok: 1, klus: 2, cicha: 3, cichakrok: 4, sed: 5, noha: 6 };
const { PI, sin, cos, atan2, hypot, min, max, sqrt, acos } = Math, G = 9.81, r = d => d * PI / 180, cl = (x, a, b) => max(a, min(b, x)), sm = t => { t = cl(t, 0, 1); return t * t * (3 - 2 * t); };
export const VYSKA_KYCLE = .745;
/** Délka celého kroku [m] psa o výšce v kohoutku H při rychlosti v. */
export const delkaKroku = (H, v, klus) => (klus ? 1.19 : 1.33) * (VYSKA_KYCLE * H) ** .66 * max(.2, v) ** .68;
/** Od které rychlosti pes kluše (Froudeovo číslo 0,35: mezi změřenými 0,24 u kráčejících a 0,41 u klusajících). */
export const kdyKlus = H => sqrt(.35 * G * VYSKA_KYCLE * H);
// matice 3 × 4 po řádcích
const JED = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
const nas = (a, b) => { const o = new Array(12); for (let i = 0; i < 3; i++) for (let j = 0; j < 4; j++) o[i * 4 + j] = a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] + a[i * 4 + 2] * b[8 + j] + (j === 3 ? a[i * 4 + 3] : 0); return o; };
const bod = (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3], m[4] * p[0] + m[5] * p[1] + m[6] * p[2] + m[7], m[8] * p[0] + m[9] * p[1] + m[10] * p[2] + m[11]];
/** Otočení kolem bodu p: sklon kolem z (nos nahoru +), stočení kolem y (doleva +), náklon kolem x. */
const ot = (p, sklon = 0, stoc = 0, nakl = 0) => {
  const a = cos(sklon), b = sin(sklon), c = cos(stoc), d = sin(stoc), e = cos(nakl), f = sin(nakl);
  const Z = [a, -b, 0, 0, b, a, 0, 0, 0, 0, 1, 0], Y = [c, 0, d, 0, 0, 1, 0, 0, -d, 0, c, 0], X = [1, 0, 0, 0, 0, e, -f, 0, 0, f, e, 0], m = nas(Y, nas(Z, X)), q = bod(m, p); m[3] = p[0] - q[0]; m[7] = p[1] - q[1]; m[11] = p[2] - q[2]; return m;
};
const pos = (x, y, z) => [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z];
/** Kost v rovině nohy: klidový kloub J přejde do N a kost se otočí o d; celé se pak nakloní maticí A. */
const kost = (A, J, N, d) => { const a = cos(d), b = sin(d); return nas(A, [a, -b, 0, N[0] - a * J[0] + b * J[1], b, a, 0, N[1] - b * J[0] - a * J[1], 0, 0, 1, N[2] - J[2]]); };
/** Dvě kosti a, b mezi body P a Q: prostřední kloub na straně s (+1 dopředu, −1 dozadu); vrací [kloub, chyba dosahu]. */
function dve(P, Q, a, b, s) {
  const dx = Q[0] - P[0], dy = Q[1] - P[1], d0 = hypot(dx, dy) || 1e-6, d = cl(d0, Math.abs(a - b) * 1.02 + 1e-4, (a + b) * .9985), u = [dx / d0, dy / d0], h = (d * d + a * a - b * b) / (2 * d), k = sqrt(max(0, a * a - h * h));
  let n = [-u[1], u[0]]; if (n[0] * s < 0) n = [-n[0], -n[1]]; return [[P[0] + u[0] * h + n[0] * k, P[1] + u[1] * h + n[1] * k], Math.max(0, d0 - (a + b) * .9985)];
}
/** Kosti celého psa pro jednu polohu. J klidové klouby (kladné z = levá strana), o poloha trupu, krku, ocasu a čtyř tlap. Vrací pole matic; o.chyba = nedosažená vzdálenost tlap. */
export function poza(J, OC, o) {
  const M = [], N = {}; const bed = nas(pos(o.x || 0, o.y || 0, 0), ot(o.os || [0, .9, 0], o.sklon || 0, o.smer || 0, o.nakl || 0));
  const xr = J.kycel[0] - .115, xf = J.loket[0] + .012; N.panev = nas(bed, ot([xr + .26, .9, 0], o.panev?.[0] || 0, o.panev?.[1] || 0, o.panev?.[2] || 0)); N.bedra = bed; N.hrudnik = nas(bed, ot([xf - .22, .9, 0], o.hrud?.[0] || 0, o.hrud?.[1] || 0, o.hrud?.[2] || 0));
  const K = o.krk || [0, 0], S = o.sije || [0, 0], H = o.hlava || [0, 0]; N.krk = nas(N.hrudnik, ot(J.krk, K[0], K[1])); N.sije = nas(N.krk, ot(J.sije, S[0], S[1])); N.hlava = nas(N.sije, ot(J.hlava, H[0], H[1], H[2] || 0));
  const T = o.ocas || [[0, 0], [0, 0], [0, 0]], q = OC.map(p => [p[0], p[1], 0]); N.ocas1 = nas(N.panev, ot(q[0], T[0][0], T[0][1])); N.ocas2 = nas(N.ocas1, ot(q[1], T[1][0], T[1][1])); N.ocas3 = nas(N.ocas2, ot(q[2], T[2][0], T[2][1]));
  const u = o.usi || 0, ub = [J.hlava[0] + .04, J.hlava[1] + .10, .07]; N.uchoL = nas(N.hlava, ot(ub, 0, 0, -u)); N.uchoP = nas(N.hlava, ot([ub[0], ub[1], -ub[2]], 0, 0, u));
  o.chyba = 0; o.klouby = {};
  for (const [jm, zad, sz] of [['LP', 0, 1], ['PP', 0, -1], ['LZ', 1, 1], ['PZ', 1, -1]]) {
    const n = o.nohy[jm], s = sz > 0 ? 'L' : 'P', j = k => [J[k][0], J[k][1], J[k][2] * sz], tr = zad ? N.panev : N.hrudnik, uk = j(zad ? 'kycel' : 'lopatka'), P = bod(tr, uk), dz = P[2] - uk[2], zak = (o.sklon || 0) + ((zad ? o.panev : o.hrud)?.[0] || 0);
    const pr = j(zad ? 'prstz' : 'prst'), cil = [n.x, n.y + pr[1]], ae = n.odtah ?? atan2((n.z || 0) - dz, max(.2, P[1] - n.y)) * 1, A = ot(P, 0, 0, -ae * 1);
    const mj = zad ? j('hlezno') : j('zapesti'), lm = hypot(mj[0] - pr[0], mj[1] - pr[1]), m0 = atan2(mj[0] - pr[0], mj[1] - pr[1]), uhel = (a, b) => atan2(b[1] - a[1], b[0] - a[0]); let D, mu = n.mu;
    // kam noha nedosáhne, tam pomůže natočení záprstí nebo nártu (nejvýš o 28°)
    const dosah = (S, a, b, s) => { let q; for (let k = 0; k < 9; k++) { mu = n.mu + (cil[0] > S[0] ? -1 : 1) * k * .06; D = [cil[0] + lm * sin(mu), cil[1] + lm * cos(mu)]; q = dve(S, D, a, b, s); if (q[1] <= 1e-6) break; } return q; };
    const dd = (a, b, c, d) => { const v = uhel(c, d) - uhel(a, b); return atan2(sin(v), cos(v)); }, z = (p, k) => [p[0], p[1], k[2] + dz];
    if (zad) {
      const ko = j('koleno'), [E, ch] = dosah(P, hypot(ko[0] - uk[0], ko[1] - uk[1]), hypot(mj[0] - ko[0], mj[1] - ko[1]), 1); o.chyba = max(o.chyba, ch);
      N['stehno' + s] = kost(A, uk, z(P, uk), dd(uk, ko, P, E)); N['berec' + s] = kost(A, ko, z(E, ko), dd(ko, mj, E, D)); N['nart' + s] = kost(A, mj, z(D, mj), -(mu - m0)); N['tlapka' + s] = kost(A, pr, z(cil, pr), n.tl || 0); o.klouby[jm] = [P, E, D, cil];
    } else {
      const ra = j('rameno'), lo = j('loket'), ds = zak + (n.lop || 0), v = [ra[0] - uk[0], ra[1] - uk[1]], R = [P[0] + cos(ds) * v[0] - sin(ds) * v[1], P[1] + sin(ds) * v[0] + cos(ds) * v[1]], [E, ch] = dosah(R, hypot(lo[0] - ra[0], lo[1] - ra[1]), hypot(mj[0] - lo[0], mj[1] - lo[1]), -1); o.chyba = max(o.chyba, ch);
      N['lopatka' + s] = kost(A, uk, z(P, uk), ds); N['paze' + s] = kost(A, ra, z(R, ra), dd(ra, lo, R, E)); N['predlokti' + s] = kost(A, lo, z(E, lo), dd(lo, mj, E, D)); N['zaprsti' + s] = kost(A, mj, z(D, mj), -(mu - m0)); N['tlapa' + s] = kost(A, pr, z(cil, pr), n.tl || 0); o.klouby[jm] = [P, R, E, D, cil];
    }
  }
  for (const k of KOSTI) M.push(N[k] || JED); return M;
}
export const KOSTI = ['panev', 'bedra', 'hrudnik', 'krk', 'sije', 'hlava', 'ocas1', 'ocas2', 'ocas3', 'uchoL', 'uchoP', ...'LP'.split('').flatMap(s => ['lopatka', 'paze', 'predlokti', 'zaprsti', 'tlapa'].map(k => k + s)), ...'LP'.split('').flatMap(s => ['stehno', 'berec', 'nart', 'tlapka'].map(k => k + s))];
const kf = (T, p) => { let i = 0; while (i < T.length - 2 && T[i + 1][0] <= p) i++; const [a, u] = T[i], [b, v] = T[i + 1]; return u + (v - u) * sm((p - a) / (b - a)); };
/** Tlapa v části kroku p (0 = dotyk se zemí): poloha vůči středu opory, zvednutí, sklon záprstí nebo nártu a natočení prstů. A = polovina dráhy v opoře, b = podíl opory. */
export function tlapa(p, zad, A, b, klus, m0) {
  if (p < b) { const q = p / b; const mu = zad ? kf([[0, m0 - .30], [.55, m0 + .02], [1, m0 + .74]], q) : kf([[0, m0 - .20], [.55, m0 + .22], [1, m0 + .78]], q); return { x: A * (1 - 2 * q), y: 0, mu, tl: q > .72 ? -sm((q - .72) / .28) * .42 : 0 }; }
  const s = (p - b) / (1 - b), d = -2 * A * (1 - b) / b, h1 = s * s * (3 - 2 * s), h2 = s * (1 - s) * (1 - s), h3 = s * s * (s - 1), zv = (klus ? .145 : .105) * (zad ? klus ? .60 : .78 : 1) * sin(PI * s ** .82) ** 1.15;
  const mu = zad ? kf([[0, m0 + .74], [.30, m0 + 1.05], [.72, m0 + .22], [1, m0 - .30]], s) : kf([[0, m0 + .78], [.36, m0 + 1.42], [.78, m0 + .10], [1, m0 - .20]], s);
  return { x: -A + 2 * A * h1 + d * .35 * h2 + d * .8 * h3, y: zv, mu, tl: kf([[0, -.42], [.30, -.95], [.75, -.15], [1, 0]], s) };
}
/** Poloha v části kroku t (0–1): krok (postranní pořadí tlap) nebo klus (úhlopříčné dvojice). dl = délka kroku v násobcích H. */
export function chuze(p, t, dl, klus, o = {}) {
  const J = p.klouby, xf = J.loket[0] + .012, xr = J.kycel[0] - .115, b = klus ? [.47, .43] : [.63, .61], w = 2 * PI, f = t % 1, m = klus ? { LP: 0, PZ: 0, PP: .5, LZ: .5 } : { LZ: 0, LP: .22, PZ: .5, PP: .72 }, mp = atan2(J.zapesti[0] - J.prst[0], J.zapesti[1] - J.prst[1]), mz = atan2(J.hlezno[0] - J.prstz[0], J.hlezno[1] - J.prstz[1]);
  const nohy = {}; for (const k in m) { const zad = k[1] === 'Z' ? 1 : 0, q = ((f - m[k]) % 1 + 1) % 1, A = dl * b[zad] / 2, n = tlapa(q, zad, A, b[zad], klus, zad ? mz : mp); nohy[k] = { ...n, x: (zad ? xr + .055 : xf - .030) + n.x, z: (k[0] === 'L' ? -1 : 1) * (klus ? .030 : .012), lop: -.13 + .33 * cl(n.x / max(.12, A), -1.05, 1.05) /* lopatka klouže po hrudníku a dělá větší část kroku (Fischer a Lilje 2011) */ }; }
  const kol = klus ? { y: -.046 + .013 * cos(2 * w * (f - .47 / 2) + PI), sklon: 0, panev: [0, .05 * sin(w * f), .03 * sin(w * f)], hrud: [0, -.035 * sin(w * f), -.03 * sin(w * f)] } : { y: -.036 + .011 * cos(2 * w * (f - .06)), sklon: .012 * sin(2 * w * f), panev: [0, .075 * sin(w * (f - .06)), .055 * sin(w * (f + .10))], hrud: [0, -.055 * sin(w * (f - .06)), -.045 * sin(w * (f - .12))] };
  const kyv = klus ? .02 * cos(2 * w * f) : .055 * sin(2 * w * (f + .12)); return { ...kol, krk: [-.20 + kyv + (o.krk || 0), .03 * sin(w * f)], sije: [-.06, 0], hlava: [.20 - kyv * .8 + (o.hlava || 0), 0], ocas: ocasem(p, w * f, klus ? .16 : .24), usi: (klus ? .16 : .07) * (.5 + .5 * sin(2 * w * f + 1)), nohy, ...(o.dalsi || {}) };
}
const ocasem = (p, f, a) => p.ocas === 'pahyl' ? [[0, a * .8 * sin(f)], [0, 0], [0, 0]] : [[p.ocas === 'nahoru' ? .05 : -.02, a * sin(f)], [0, a * .8 * sin(f - .7)], [0, a * .9 * sin(f - 1.4)]];
const stojici = (p, o = {}) => { const J = p.klouby, mp = atan2(J.zapesti[0] - J.prst[0], J.zapesti[1] - J.prst[1]), mz = atan2(J.hlezno[0] - J.prstz[0], J.hlezno[1] - J.prstz[1]), n = {}; for (const k of ['LP', 'PP', 'LZ', 'PZ']) { const z = k[1] === 'Z'; n[k] = { x: (z ? J.prstz : J.prst)[0] + (k[0] === 'L' ? .022 : -.022) * (z ? 1.6 : 1), y: 0, mu: z ? mz : mp, tl: 0, lop: k[0] === 'L' ? .03 : -.03 }; } return { y: -.004, nohy: n, ...o }; };
const nos = (p, M) => { const h = p.hlava, J = p.klouby.hlava, c = cos(h.a), s = sin(h.a); return bod(M[5], [J[0] + c * h.x1 - s * (h.y0 - h.v1 * .4), J[1] + s * h.x1 + c * (h.y0 - h.v1 * .4), 0]); };
/** Krk skloněný tak, aby čenich byl v dané výšce nad zemí: vrací úhly krku, šíje a hlavy. */
export function kZemi(p, vyska = .03, z = sklonen(p, stojici(p))) {
  let a = 0, b = 2.6; for (let i = 0; i < 24; i++) { const m = (a + b) / 2, u = uhlyCichani(m), y = nos(p, poza(p.klouby, p.ocasy, { ...z, ...u }))[1]; if (y > vyska) a = m; else b = m; } return uhlyCichani((a + b) / 2);
}
const uhlyCichani = m => ({ krk: [-m * .60, 0], sije: [-m * .40, 0], hlava: [m * .46, 0] });
/** Hrudník klesne mezi lopatky: trup se nakloní kolem kyčlí. */
const sklonen = (p, o, k = 1) => ({ ...o, os: [p.klouby.kycel[0], p.klouby.kycel[1], 0], sklon: -.15 * k * min(1, p.klouby.loket[1] / .45), y: -.01 });
/** Sed: trup se zvedne kolem lopatek, až kyčel klesne k zemi; hlezno leží na zemi, přední nohy stojí. */
export function sedici(p) {
  const J = p.klouby, z = stojici(p), os = J.lopatka.slice(0, 2).concat(0), cil = max(.21, J.hlezno[1] * .55 + .12), dolu = -.085 * min(1, J.loket[1] / .45); let a = 0, b = 1.35;
  const kyc = t => bod(poza(J, p.ocasy, { ...z, ...trupSedu(t, os, dolu) })[0], J.kycel); for (let i = 0; i < 24; i++) { const m = (a + b) / 2; if (kyc(m)[1] > cil) a = m; else b = m; }
  const t = (a + b) / 2, k = kyc(t), n = z.nohy, lm = hypot(J.hlezno[0] - J.prstz[0], J.hlezno[1] - J.prstz[1]);
  for (const s of 'LP') { n[s + 'Z'] = { x: k[0] + lm * .55, y: .002, mu: -1.42, tl: 0, z: s === 'L' ? -.06 : .06 }; n[s + 'P'].x = J.prst[0] - .02; n[s + 'P'].lop = -t * .55; }
  const o = { ...z, ...trupSedu(t, os, dolu), krk: [-t * .40, 0], sije: [-t * .20, 0], hlava: [-t * .22, 0] };
  // ocas leží na zemi: první díl vodorovně dozadu, konec těsně nad zemí
  const koren = bod(poza(J, p.ocasy, o)[0], [...p.ocasy[0], 0]), smer = i => atan2(p.ocasy[i + 1][1] - p.ocasy[i][1], p.ocasy[i + 1][0] - p.ocasy[i][0]), del = hypot(p.ocasy[1][0] - p.ocasy[0][0], p.ocasy[1][1] - p.ocasy[0][1]), otoc = t + .10, dolni = PI + cl(Math.asin(cl((koren[1] - .055) / del, -1, 1)), -.6, 1.2);
  const u0 = dolni - smer(0) - otoc, u1 = PI - smer(1) - otoc - u0; o.ocas = [[u0, 0], [u1, 0], [PI - smer(2) - otoc - u0 - u1, 0]]; for (const q of o.ocas) q[0] = atan2(sin(q[0]), cos(q[0])); return o;
}
const trupSedu = (t, os, y) => ({ y, os, sklon: t, hrud: [-.20 * min(1, t), 0, 0], panev: [.10, 0, 0] });
/** Všechny klipy plemene: [{ N, d, v, M: [snímek][kost] matice 3 × 4 }]; u kroku a klusu je d = délka kroku v násobcích H, jinak doba v sekundách. */
export function klipy(p) {
  const w = 2 * PI, J = p.klouby, F = (N, f) => Array.from({ length: N }, (_, i) => { const o = f(i / N); return poza(J, p.ocasy, o); }), dol = kZemi(p), H = p.H;
  // co noha neobsáhne, tím se krok zkrátí (jezevčík): počet kroků za sekundu pak vyjde vyšší
  const naMiru = (v, klus) => { let l = delkaKroku(H, v, klus) / H; for (let i = 0; i < 40; i++) { let ch = 0; for (let k = 0; k < 24; k++) { const o = chuze(p, k / 24, l, klus); poza(J, p.ocasy, o); ch = max(ch, o.chyba); } if (ch < .012) break; l *= .965; } return l; };
  const vk = min(1.15, kdyKlus(H) * .92), vt = max(1.25, kdyKlus(H) * 1.12), lk = naMiru(vk, false), lt = naMiru(vt, true), lc = lk * .62, sed = sedici(p), st = () => stojici(p);
  const mav = (f, a, n) => ocasem(p, w * f * n, a);
  return [
    { N: 40, d: 3.6, M: F(40, f => ({ ...st(), y: -.004 + .003 * sin(w * f * 3), krk: [-.10 + .05 * sin(w * f), .22 * sin(w * f)], sije: [-.03, .16 * sin(w * f)], hlava: [.12 + .05 * sin(w * f * 2), .10 * sin(w * f), .05 * sin(w * f)], ocas: mav(f, .42, 7), usi: .05 * sin(w * f * 3) })) },
    { N: 24, d: lk, M: F(24, f => chuze(p, f, lk, false)) },
    { N: 20, d: lt, M: F(20, f => chuze(p, f, lt, true)) },
    { N: 24, d: 2.6, M: F(24, f => ({ ...sklonen(p, st()), ...posun(dol, .05 * sin(w * f), .16 * sin(w * f + .8)), ocas: mav(f, .30, 4), usi: .12 })) },
    { N: 24, d: lc, M: F(24, f => { const o = chuze(p, f, lc, false); return { ...o, ...sklonen(p, {}, .8), y: o.y, ...posun(kZemiPriChuzi(p, dol), .05 * sin(2 * w * f), .13 * sin(w * f)), usi: .12 }; }) },
    { N: 24, d: 3.2, M: F(24, f => ({ ...sed, krk: [sed.krk[0] + .04 * sin(w * f), .20 * sin(w * f)], hlava: [sed.hlava[0] + .03 * sin(w * f * 2), .22 * sin(w * f - .3), 0], ocas: [[sed.ocas[0][0], .30 * sin(w * f * 5)], [sed.ocas[1][0], .24 * sin(w * f * 5 - .6)], [sed.ocas[2][0], .2 * sin(w * f * 5 - 1.2)]] })) },
    { N: 8, d: 2.2, M: F(8, f => { const o = st(), n = o.nohy.PZ; o.nohy.PZ = { ...n, x: J.kycel[0] + .02, y: .26, mu: n.mu - .5, tl: -.3, odtah: -1.12 }; return { ...o, nakl: -.09, panev: [0, 0, -.16], y: -.012, krk: [-.05, -.25 + .04 * sin(w * f)], hlava: [.05, -.2, 0], ocas: [[.25, .1], [.1, 0], [0, 0]] }; }) },
  ];
}
const posun = (u, a, b) => ({ krk: [u.krk[0] + a * .6, b], sije: [u.sije[0], b * .5], hlava: [u.hlava[0] - a * .8, b * .6] });
const kZemiPriChuzi = (p, d) => ({ krk: [d.krk[0] * .97, 0], sije: d.sije, hlava: d.hlava });
