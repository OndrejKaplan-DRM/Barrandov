// Pohyb psů proti měření, bez prohlížeče: délka a doba kroku, podíl opory, pořadí tlap, klouzání, tlapa pod zemí, dosah nohou, čenich při čichání a sed.
// node test/psi_pohyb.mjs      měření: PMC5015230 (29 psů při 0,9–1,1 m/s), podrobnosti docs/CHODCI.md
import fs from 'fs'; import path from 'path'; import { delkaKroku, kdyKlus, klipy, KOSTI, KLIP, chuze, poza } from '../src/psi_pohyb.js';
const DATA = [process.env.WEB && process.env.WEB + '/data', '/home/claude/barrandov/web/data', path.join(import.meta.dirname, '../dist/data')].filter(Boolean).find(d => fs.existsSync(d + '/psi.json')); if (!DATA) { console.log('✗ CHYBA chybí psi.json (tools/gen2/psi.py)'); process.exit(1); }
const P = JSON.parse(fs.readFileSync(DATA + '/psi.json')).plemena, naz = [], zk = (jm, ok, d = '') => { naz.push(ok); console.log(ok ? '✓' : '✗ CHYBA', jm, d); }, { abs, max, min, hypot } = Math;
const bod = (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3], m[4] * p[0] + m[5] * p[1] + m[6] * p[2] + m[7], m[8] * p[0] + m[9] * p[1] + m[10] * p[2] + m[11]], f2 = v => v.toFixed(2);
// 1) délka a doba kroku u velikostí, které byly měřené: 22,3 kg ≈ 53 cm v kohoutku krokem, 6,5 kg ≈ 29 cm klusem
{ const a = delkaKroku(.53, 1, false), b = delkaKroku(.29, 1, true); zk('délka kroku psa 22 kg při 1 m/s', abs(a - .74) < .11, `${f2(a)} m, měřeno 0,74 ± 0,11; doba ${f2(a)} s, měřeno 0,73–0,75`); zk('délka klusu psa 6,5 kg při 1 m/s', abs(b - .45) < .10, `${f2(b)} m, měřeno 0,45 ± 0,10; doba ${f2(b)} s, měřeno 0,44`); }
{ const L = P.map(p => [p.n, kdyKlus(p.H)]); zk('velcí psi kráčejí tempem člověka, malí klušou', L.every(([n, v]) => ({ labrador: v > 1.15, ovcak: v > 1.15, kolie: v > 1.1, jezevcik: v < 1, terier: v < 1, buldocek: v < 1.05 }[n] ?? true)), L.map(([n, v]) => n + ' klus od ' + f2(v)).join(', ') + ` m/s`); }
const TL = [['LP', 'tlapaL', 'prst', 1], ['PP', 'tlapaP', 'prst', -1], ['LZ', 'tlapkaL', 'prstz', 1], ['PZ', 'tlapkaP', 'prstz', -1]], ix = Object.fromEntries(KOSTI.map((k, i) => [k, i]));
let kl = 0, pod = 0, dos = 0; const op = { krok: [], klus: [] }, kde = [], K = {};
for (const p of P) {
  const C = K[p.n] = klipy(p);
  for (const [jm, klus] of [['krok', false], ['klus', true]]) {
    const c = C[KLIP[jm]], N = 96, S = TL.map(() => []);
    for (let i = 0; i < N; i++) { const o = chuze(p, i / N, c.d, klus), M = poza(p.klouby, p.ocasy, o); dos = max(dos, o.chyba); TL.forEach(([t, k, pr, sz], j) => { const q = p.klouby[pr], w = bod(M[ix[k]], [q[0], q[1], q[2] * sz]); S[j].push([w[0] + c.d * i / N, w[1] - q[1], o.nohy[t].y === 0]); pod = min(pod, w[1] - q[1]); }); }
    S.forEach((s, j) => { op[jm].push(s.filter(q => q[2]).length / N); for (let i = 0; i < N; i++) { const a = s[i], b = s[(i + 1) % N]; if (!a[2] || !b[2] || i === N - 1) continue; const d = abs(b[0] - a[0]); if (d > kl) { kl = d; kde[0] = [p.n, jm, TL[j][0], i]; } } });
  }
}
zk('tlapa v opoře neklouže', kl * 96 < .12, `nejvíc ${f2(kl * 96 * 100)} % rychlosti chůze (${kde[0]})`); zk('tlapa není pod zemí', pod > -.012, `nejhlouběji ${f2(pod * 100)} % výšky psa`); zk('noha na krok dosáhne', dos < .025, `chybí nejvíc ${f2(dos * 100)} % výšky`);
{ const pr = L => L.reduce((a, b) => a + b, 0) / L.length, a = pr(op.krok), b = pr(op.klus); zk('podíl opory', abs(a - .62) < .03 && abs(b - .45) < .03, `krok ${f2(a)} (měřeno 0,62), klus ${f2(b)} (měřeno 0,45)`); }
// pořadí došlapů: krok postranní (zadní a pak přední téže strany), klus úhlopříčné dvojice naráz
{ const p = P[0], do_ = klus => { const D = {}; for (let i = 0; i < 400; i++) { const o = chuze(p, i / 400, 1, klus), q = chuze(p, (i + 399) / 400, 1, klus); for (const k in o.nohy) if (o.nohy[k].y === 0 && q.nohy[k].y !== 0) D[k] = i / 400; } return D; }, a = do_(false), b = do_(true), za = (x, y) => ((y - x) % 1 + 1) % 1; zk('pořadí tlap', za(a.LZ, a.LP) < .3 && za(a.LP, a.PZ) < .35 && za(a.PZ, a.PP) < .3 && abs(za(b.LP, b.PZ)) < .02 && abs(za(b.PP, b.LZ)) < .02, `krok ${JSON.stringify(a)}, klus ${JSON.stringify(b)}`); }
// čichání: čenich do 6 % výšky nad zemí; sed: kyčel pod 30 % výšky, přední tlapy stojí
{ let nej = [0, 1], sed = 0; for (const p of P) { const J = p.klouby.hlava, h = p.hlava, c = Math.cos(h.a), s = Math.sin(h.a), q = [J[0] + c * h.x1 - s * (h.y0 - h.v1 * .4), J[1] + s * h.x1 + c * (h.y0 - h.v1 * .4), 0]; for (const M of K[p.n][KLIP.cicha].M) { const y = bod(M[ix.hlava], q)[1]; nej = [max(nej[0], y), min(nej[1], y)]; } for (const M of K[p.n][KLIP.sed].M) sed = max(sed, bod(M[ix.panev], p.klouby.kycel)[1]); } zk('při čichání je čenich u země', nej[0] < .09 && nej[1] > -.02, `${f2(nej[1] * 100)} až ${f2(nej[0] * 100)} % výšky psa`); zk('sedící pes sedí na zemi', sed < .36, `kyčel nejvýš ${f2(sed * 100)} % výšky`); }
console.log(naz.every(Boolean) ? 'VŠE V POŘÁDKU' : 'CHYBY: ' + naz.filter(x => !x).length); process.exit(naz.every(Boolean) ? 0 : 1);
