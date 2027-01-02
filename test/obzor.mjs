// Zkouška obzoru proti přesnému výpočtu: náhodné oko a náhodný kvádr; když obzor tvrdí „schované“, nesmí na něj vést žádná volná přímka přes nezmenšenou hmotu.
// node test/obzor.mjs [počet míst] [číslo losu] ; potřebuje web/data/zaslona.bin.txt
import fs from 'fs';
import zlib from 'zlib';
import { Obzor, rozbalHmotu, RHO, RHO_Y, NEZNAMO } from '../src/vid/obzor.js';
const D = (process.env.WEB || '/home/claude/barrandov/web') + '/data/',
  ob = JSON.parse(fs.readFileSync(D + 'oblast.json')),
  w = ob.w >> 1,
  h = ob.h >> 1,
  b = zlib.gunzipSync(Buffer.from(fs.readFileSync(D + 'zaslona.bin.txt', 'latin1'), 'base64'));
const G = rozbalHmotu(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), w, h),
  O = new Obzor(G, w, h, ob.x0, ob.z0);
let s = 12345 + 7919 * +(process.argv[3] || 0);
const rnd = () => (s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
// Čtverec v souboru je nejnižší hmota až metr za jeho okrajem, skutečná hmota je tedy v bodě aspoň tak vysoká jako nejvyšší čtverec do metru od něj.
const Q = [-0.999, 0, 0.999],
  prava = (x, z) => {
    let m = -1e9;
    for (const a of Q)
      for (const c of Q) {
        const v = O.hmota(x + a, z + c);
        if (v > m) m = v;
      }
    return m;
  };
// Přímka oko → bod: je volná? Jde po 0,4 m přes skutečnou hmotu (v souboru chybí jen to, co zakrývá navíc, takže zkouška je o něco přísnější než svět).
const volna = (ax, ay, az, bx, by, bz) => {
  const L = Math.hypot(bx - ax, bz - az),
    n = Math.ceil(L / 0.4);
  let venku = prava(ax, az) <= ay;
  for (let i = 1; i < n; i++) {
    const t = i / n,
      v = prava(ax + (bx - ax) * t, az + (bz - az) * t),
      y = ay + (by - ay) * t;
    if (v > y) {
      if (venku) return false;
    } else venku = true;
  }
  return true;
};
const M = +(process.argv[2] || 400);
let skryte = 0,
  vse = 0,
  zle = 0,
  mohlo = 0,
  t = 0;
const t0 = performance.now();
for (let m = 0; m < M; m++) {
  const x = -1900 + rnd() * 4000,
    z = -1400 + rnd() * 2500,
    hm = O.hmota(x, z);
  if (hm < -1e8) continue;
  const y = hm + [1.7, 1.7, 2.5, 12, 60][m % 5],
    a = performance.now();
  if (m % 2) {
    const u = rnd() * 6.28;
    O.O.x = x + Math.cos(u) * 0.4;
    O.O.y = y + (rnd() - 0.5) * 0.3;
    O.O.z = z + Math.sin(u) * 0.4; /* chůze: střed výpočtu jde napřed */
  }
  O.oko(x, y, z, 0, Math.PI);
  t += performance.now() - a;
  for (let q = 0; q < 60; q++) {
    const r = 20 + rnd() ** 2 * 1500,
      u = rnd() * 2 * Math.PI,
      cx = x + Math.cos(u) * r,
      cz = z + Math.sin(u) * r,
      g = O.hmota(cx, cz);
    if (g < -1e8) continue;
    const a = 1 + rnd() * 20,
      c = 1 + rnd() * 20,
      v = 1 + rnd() * 15,
      B = [cx - a, cz - c, cx + a, cz + c, g + v];
    vse++;
    // kvádr ze všech stran: je aspoň jeden bod vršku nebo hran volně vidět z oka posunutého v mezích platnosti?
    const sk = O.skryto(...B);
    if (!sk && q % 6) continue;
    let vid = null;
    for (let k = 0; k < 40 && !vid; k++) {
      const ex = O.P.x + (rnd() - 0.5) * 2 * RHO * 0.7,
        ez = O.P.z + (rnd() - 0.5) * 2 * RHO * 0.7,
        ey = O.P.y + (rnd() - 0.5) * 2 * RHO_Y,
        px = B[0] + rnd() * (B[2] - B[0]),
        pz = B[1] + rnd() * (B[3] - B[1]),
        py = k < 30 ? B[4] : g + rnd() * v;
      if (prava(ex, ez) > ey) continue;
      if (volna(ex, ey, ez, px, py, pz)) vid = [px, py, pz];
    }
    if (sk) skryte++;
    if (!vid) mohlo += sk ? 1 : 6;
    if (sk && vid) {
      zle++;
      if (zle < 6)
        console.log(
          '✗ falešné zakrytí: oko',
          [x, y, z].map(c => c.toFixed(1)).join(),
          'bod',
          vid.map(c => c.toFixed(1)).join(),
          'vzdálenost',
          r.toFixed(0)
        );
    }
  }
}
console.log(
  `kvádrů ${vse}, schovaných podle obzoru ${skryte}, bez volné přímky ${mohlo} (obzor najde ${((skryte / mohlo) * 100).toFixed(0)} %), falešných ${zle}; celý kruh ${(t / M).toFixed(2)} ms, výseč 90° asi ${(t / M / 4).toFixed(2)} ms`
);
// záporná zkouška: bez zmenšení a s posunutým okem musí zkouška chybu najít, jinak nic neměří
{
  const z0 = O.skryto;
  let n = 0;
  const P = O.P;
  O.P = { ...P, y: P.y };
  for (let m = 0; m < 200; m++) {
    const x = -900 + rnd() * 1500,
      z = -500 + rnd() * 900,
      hm = O.hmota(x, z);
    if (hm < -1e8) continue;
    O.P = { x: 1e9, y: 1e9, z: 1e9 };
    O.oko(x, hm + 1.7, z, 0, Math.PI);
    const r = 60 + rnd() * 300,
      u = rnd() * 6.28,
      cx = x + Math.cos(u) * r,
      cz = z + Math.sin(u) * r,
      g = O.hmota(cx, cz) + 3;
    if (z0.call(O, cx - 1, cz - 1, cx + 1, cz + 1, g))
      for (let k = 0; k < 8; k++)
        if (volna(x, hm + 25, z, cx, g, cz)) {
          n++;
          break;
        }
  }
  if (!n) {
    console.log('✗ záporná zkouška nenašla nic');
    zle++;
  } else console.log('záporná zkouška (oko o 23 m výš) našla', n);
}
process.exit(zle ? 1 : 0);
