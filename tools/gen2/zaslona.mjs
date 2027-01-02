// Plné hmoty světa pro zakrývání (src/vid/obzor.js): výška, do které je v každém čtverci 2 × 2 m jistě neprůhledná hmota (země nebo dům). → web/data/zaslona.bin.txt
// node zaslona.mjs [složka dat] ; pouští se po daleko.mjs, trvá asi půl minuty.
// Proč ne strechy.webp: je to pohled shora, neví o průchodech, podloubí a otevřených rozích. Hmota se tu počítá z téže sítě, jaká se kreslí:
//   1. země = nejnižší výška ze všech úrovní povrchu (aby platila pro každou, kterou aplikace zrovna kreslí),
//   2. dům = vodorovné řezy po metru; co je v řezu dosažitelné zvenku (okolo domu, průchodem, podloubím), není plné; plné je jen to, co je plné bez přerušení od země,
//   3. tunely a podchody jsou v hmotě otevřené příkopy, protože je jimi vidět skrz,
//   4. hmota se zmenší o metr do stran a o 15 cm shora: mezera mezi domy tak nemůže zmizet mezi dvěma paprsky a výsledek platí i kousek od místa výpočtu.
import fs from 'fs';
import zlib from 'zlib';
import { rozbalPovrch } from '../../src/rozbal.js';
const D = (process.argv[2] || (process.env.BARRANDOV_WEB || '/home/claude/barrandov/web') + '/data').replace(/\/?$/, '/'),
  cti = f => fs.readFileSync(D + f, 'latin1'),
  json = f => JSON.parse(cti(f));
const rozb = s => {
    const b = zlib.gunzipSync(Buffer.from(s, 'base64'));
    return new Uint8Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
  },
  sklad = f => {
    const t = cti(f),
      i = t.indexOf('\n'),
      h = JSON.parse(t.slice(0, i));
    return Object.entries(h).map(([k, [o, n]]) => [k, rozb(t.substr(i + 1 + o, n))]);
  };
const ob = json('oblast.json'),
  X0 = ob.x0,
  Z0 = ob.z0,
  W = ob.w,
  H = ob.h,
  BUNKA = 128,
  NIC = -1e4,
  t00 = Date.now(),
  cas = s => console.log(((Date.now() - t00) / 1000).toFixed(1).padStart(6), 's', s);

// --- 1. země: spodní odhad výšky v čtverci 1 m, přes všechny úrovně
const zem = new Float32Array(W * H).fill(1e9),
  kryto = new Uint8Array(W * H);
let urovni = 0;
function uroven(casti) {
  // casti = [P, I, t, sx, sy, ox, oz]: jedna úroveň povrchu
  urovni++;
  const K = new Uint8Array(W * H),
    dot = new Uint8Array(W * H);
  for (const [P, I, t, sx, sy, ox, oz, i0, j0, n] of casti) {
    for (let j = Math.max(0, j0 - Z0); j < Math.min(H, j0 - Z0 + n); j++) dot.fill(1, j * W + Math.max(0, i0 - X0), j * W + Math.min(W, i0 - X0 + n));
    for (let q = 0; q < t; q++) {
      const a = I[q * 3] * 4,
        b = I[q * 3 + 1] * 4,
        c = I[q * 3 + 2] * 4,
        ax = P[a] * sx + ox - X0,
        az = P[a + 2] * sx + oz - Z0,
        bx = P[b] * sx + ox - X0,
        bz = P[b + 2] * sx + oz - Z0,
        cx = P[c] * sx + ox - X0,
        cz = P[c + 2] * sx + oz - Z0,
        ay = P[a + 1] * sy - 163.84,
        by = P[b + 1] * sy - 163.84,
        cy = P[c + 1] * sy - 163.84;
      const x0 = Math.max(0, Math.floor(Math.min(ax, bx, cx))),
        x1 = Math.min(W - 1, Math.floor(Math.max(ax, bx, cx))),
        z0 = Math.max(0, Math.floor(Math.min(az, bz, cz))),
        z1 = Math.min(H - 1, Math.floor(Math.max(az, bz, cz))),
        m = Math.min(ay, by, cy),
        D2 = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
      if (Math.abs(D2) < 1e-4) {
        for (let j = z0; j <= z1; j++)
          for (let i = x0; i <= x1; i++) {
            const k = j * W + i;
            if (m < zem[k]) zem[k] = m;
          }
        continue;
      } // svislá stěna obrubníku nebo zdi
      const gx = ((by - ay) * (cz - az) - (cy - ay) * (bz - az)) / D2,
        gz = ((cy - ay) * (bx - ax) - (by - ay) * (cx - ax)) / D2,
        h = (Math.abs(gx) + Math.abs(gz)) / 2;
      for (let j = z0; j <= z1; j++)
        for (let i = x0; i <= x1; i++) {
          const px = i + 0.5,
            pz = j + 0.5,
            e = ((px - ax) * (cz - az) - (cx - ax) * (pz - az)) / D2,
            f = ((bx - ax) * (pz - az) - (px - ax) * (bz - az)) / D2,
            k = j * W + i;
          if (e >= -1e-4 && f >= -1e-4 && e + f <= 1.0001) K[k] = 1;
          else if (x1 - x0 > 3 && z1 - z0 > 3) {
            /* velký trojúhelník: čtverec, který se ho nedotýká, přeskočit */ const u = (0.5 * (Math.abs(cz - az) + Math.abs(cx - ax))) / Math.abs(D2),
              v = (0.5 * (Math.abs(bx - ax) + Math.abs(bz - az))) / Math.abs(D2);
            if (e < -u || f < -v || e + f > 1 + u + v) continue;
          }
          const y = Math.max(m, ay + gx * (px - ax) + gz * (pz - az) - h);
          if (y < zem[k]) zem[k] = y;
        }
    }
  }
  for (let k = 0; k < K.length; k++)
    if (dot[k] && !K[k]) kryto[k] |= 2;
    else if (K[k]) kryto[k] |= 1; // 2 = v některé úrovni tu země chybí
}
{
  const j = json('povrch.json'),
    b = rozb(cti('povrch2.bin.txt')),
    C = [];
  for (const [i, k, o] of j.bunky) {
    const g = rozbalPovrch(b, o),
      x = i * BUNKA,
      z = k * BUNKA;
    C.push([g.P, g.I, g.t, 1 / 500, 1 / 200, x, z, x, z, BUNKA]);
  }
  uroven(C);
  cas('hrubá úroveň povrchu, buněk ' + C.length);
}
{
  const C = [];
  for (const [k, u] of sklad('p_dalka.txt')) {
    const [a, c] = k.split('_').map(Number),
      g = rozbalPovrch(u),
      x = a * 4 * BUNKA,
      z = c * 4 * BUNKA;
    C.push([g.P, g.I, g.t, 1 / 100, 1 / 200, x, z, x, z, BUNKA * 4]);
  }
  uroven(C);
  cas('bloky velké dálky ' + C.length);
}
{
  const J = [],
    S = [];
  for (const f of fs.readdirSync(D))
    if (/^p_-?\d+_-?\d+\.txt$/.test(f))
      for (const [k, u] of sklad(f)) {
        const [l, i, j] = k.split('_'),
          g = rozbalPovrch(u),
          x = i * BUNKA,
          z = j * BUNKA;
        (l === 't0' ? J : S).push([g.P, g.I, g.t, 1 / 500, 1 / 200, x, z, x, z, BUNKA]);
      }
  uroven(S);
  uroven(J);
  cas('podrobné úrovně ' + S.length + ' + ' + J.length);
}
let der = 0;
for (let k = 0; k < zem.length; k++)
  if (kryto[k] !== 1) {
    zem[k] = NIC;
    if (kryto[k] === 3) der++;
  }

// --- 2. domy: řezy po metru v síti 0,5 m
const vt = new DataView(rozb(cti('vyska.bin.txt')).buffer),
  tw = ob.tw,
  th = ob.th,
  hR = new Float32Array(tw * th);
{
  let r = 0;
  for (let j = 0; j < th; j++) {
    r += vt.getInt16(j * tw * 2, true);
    let v = r;
    hR[j * tw] = v * 0.02 - 50;
    for (let i = 1; i < tw; i++) {
      v += vt.getInt16((j * tw + i) * 2, true);
      hR[j * tw + i] = v * 0.02 - 50;
    }
  }
}
const teren = (x, z) => {
  const a = Math.max(0, Math.min(tw - 1.001, x / 2)),
    b = Math.max(0, Math.min(th - 1.001, z / 2)),
    i = a | 0,
    j = b | 0,
    f = a - i,
    g = b - j,
    k = j * tw + i;
  return (hR[k] * (1 - f) + hR[k + 1] * f) * (1 - g) + (hR[k + tw] * (1 - f) + hR[k + tw + 1] * f) * g;
};
const jd = json('domy.json'),
  bd = rozb(cti('domy.bin.txt')).buffer,
  TR = []; // trojúhelníky domů: 9 čísel v souřadnicích rastru
for (const [i, j, o, nv, ni, wide] of jd.bunky) {
  const P = new Uint16Array(bd, o, nv * 4),
    N = new Int8Array(bd, o + nv * 12, nv * 4),
    p = o + nv * 16,
    I = wide ? new Uint32Array(bd.slice(p, p + ni * 4)) : new Uint16Array(bd, p, ni),
    ox = i * BUNKA - 100 - X0,
    oz = j * BUNKA - 100 - Z0;
  for (let t = 0; t < ni; t += 3) {
    const v = [];
    for (let q = 0; q < 3; q++) {
      const k = I[t + q] * 4;
      v.push(P[k] / 200 + ox, P[k + 1] / 200 - 163.84, P[k + 2] / 200 + oz);
    }
    v.push(N[I[t] * 4 + 1]);
    TR.push(v);
  }
}
// shluky domů, které se dotýkají (obdélníky trojúhelníků v síti 2 m)
const GW = W >> 1,
  GH = H >> 1,
  otec = new Int32Array(GW * GH).fill(-1),
  naj = k => {
    while (otec[k] !== k) k = otec[k] = otec[otec[k]];
    return k;
  };
const box = v => [
  Math.max(0, Math.floor(Math.min(v[0], v[3], v[6]) / 2)),
  Math.max(0, Math.floor(Math.min(v[2], v[5], v[8]) / 2)),
  Math.min(GW - 1, Math.floor(Math.max(v[0], v[3], v[6]) / 2)),
  Math.min(GH - 1, Math.floor(Math.max(v[2], v[5], v[8]) / 2))
];
for (const v of TR) {
  const [a, b, c, d] = box(v);
  let r = -1;
  for (let j = b; j <= d; j++)
    for (let i = a; i <= c; i++) {
      const k = j * GW + i;
      if (otec[k] < 0) otec[k] = k;
      const q = naj(k);
      if (r < 0) r = q;
      else if (q !== r) otec[q] = r;
    }
}
const SH = new Map();
for (const v of TR) {
  const [a, b] = box(v);
  if (v[0] < -1e3) continue;
  const k = b * GW + a;
  if (otec[k] < 0) continue;
  const r = naj(k);
  (SH.get(r) || SH.set(r, []).get(r)).push(v);
}
cas('shluků domů ' + SH.size);
const dum = new Float32Array(W * H).fill(NIC);
let plnych = 0,
  pudorys = 0;
for (const L of SH.values()) {
  let x0 = 1e9,
    z0 = 1e9,
    x1 = -1e9,
    z1 = -1e9,
    y0 = 1e9,
    y1 = -1e9;
  for (const v of L)
    for (let q = 0; q < 9; q += 3) {
      x0 = Math.min(x0, v[q]);
      x1 = Math.max(x1, v[q]);
      y0 = Math.min(y0, v[q + 1]);
      y1 = Math.max(y1, v[q + 1]);
      z0 = Math.min(z0, v[q + 2]);
      z1 = Math.max(z1, v[q + 2]);
    }
  x0 = Math.max(0, Math.floor(x0) - 2);
  z0 = Math.max(0, Math.floor(z0) - 2);
  x1 = Math.min(W, Math.ceil(x1) + 2);
  z1 = Math.min(H, Math.ceil(z1) + 2);
  const w = (x1 - x0) * 2,
    h = (z1 - z0) * 2,
    n = w * h;
  if (w < 8 || h < 8) continue;
  const KY = Math.floor(y0),
    ny = Math.ceil(y1) - KY + 1,
    yR = k => KY + k + 0.37,
    zemC = new Float32Array(n),
    rez = Array.from({ length: ny }, () => []); // řezy mimo celé metry, ať neběží podél hran
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) zemC[j * w + i] = teren(x0 + (i + 0.5) / 2, z0 + (j + 0.5) / 2);
  for (const v of L) {
    const a = Math.min(v[1], v[4], v[7]),
      b = Math.max(v[1], v[4], v[7]);
    for (let k = Math.max(0, Math.ceil(a - KY - 0.37)); k < ny && yR(k) <= b; k++) {
      const y = yR(k),
        s = [];
      for (let q = 0; q < 3; q++) {
        const e = q * 3,
          f = ((q + 1) % 3) * 3,
          ya = v[e + 1],
          yb = v[f + 1];
        if (ya < y !== yb < y) {
          const t = (y - ya) / (yb - ya);
          s.push((v[e] + (v[f] - v[e]) * t - x0) * 2, (v[e + 2] + (v[f + 2] - v[e + 2]) * t - z0) * 2);
        }
      }
      if (s.length === 4) rez[k].push(s);
    }
  }
  const vrch = new Int16Array(n).fill(-2),
    sten = new Uint8Array(n),
    ven = new Uint8Array(n),
    fr = new Int32Array(n); // vrch: −2 ještě nezačalo, −1 skončilo bez hmoty, jinak poslední plný řez
  const konec = new Uint8Array(n);
  for (let k = 0; k < ny; k++) {
    sten.fill(0);
    ven.fill(0);
    const y = yR(k);
    for (const [ax, az, bx, bz] of rez[k]) {
      const d = Math.max(Math.abs(bx - ax), Math.abs(bz - az)),
        m = Math.ceil(d * 3) + 1;
      for (let q = 0; q <= m; q++) {
        const i = Math.floor(ax + ((bx - ax) * q) / m),
          j = Math.floor(az + ((bz - az) * q) / m);
        if (i >= 0 && j >= 0 && i < w && j < h) sten[j * w + i] = 1;
      }
    }
    for (let q = 0; q < n; q++) if (zemC[q] > y + 0.2) sten[q] = 1; // pod zemí se zvenku nechodí
    let c = 0;
    const dej = q => {
      if (!ven[q] && !sten[q]) {
        ven[q] = 1;
        fr[c++] = q;
      }
    };
    for (let i = 0; i < w; i++) {
      dej(i);
      dej((h - 1) * w + i);
    }
    for (let j = 0; j < h; j++) {
      dej(j * w);
      dej(j * w + w - 1);
    }
    while (c) {
      const q = fr[--c],
        i = q % w;
      if (i) dej(q - 1);
      if (i < w - 1) dej(q + 1);
      if (q >= w) dej(q - w);
      if (q < n - w) dej(q + w);
    }
    for (let q = 0; q < n; q++) {
      if (konec[q] || y < zemC[q] - 0.2) continue;
      let o = ven[q];
      if (!o && sten[q]) {
        const i = q % w;
        o = (i && ven[q - 1]) || (i < w - 1 && ven[q + 1]) || (q >= w && ven[q - w]) || (q < n - w && ven[q + w]);
      }
      if (o || !rez[k].length) {
        konec[q] = 1;
        if (vrch[q] === -2) vrch[q] = -1;
      } else if (sten[q] && zemC[q] > y + 0.2) {
        /* ještě pod zemí */
      } else vrch[q] = k;
    }
  }
  // přesná střecha: nejnižší plocha vzhůru nad posledním plným řezem
  const st = new Float32Array(n).fill(1e9);
  for (const v of L) {
    if (v[9] < 20) continue;
    const D2 = (v[3] - v[0]) * (v[8] - v[2]) - (v[6] - v[0]) * (v[5] - v[2]);
    if (Math.abs(D2) < 1e-5) continue;
    const i0 = Math.max(0, Math.floor((Math.min(v[0], v[3], v[6]) - x0) * 2)),
      i1 = Math.min(w - 1, Math.floor((Math.max(v[0], v[3], v[6]) - x0) * 2)),
      j0 = Math.max(0, Math.floor((Math.min(v[2], v[5], v[8]) - z0) * 2)),
      j1 = Math.min(h - 1, Math.floor((Math.max(v[2], v[5], v[8]) - z0) * 2));
    const gx = ((v[4] - v[1]) * (v[8] - v[2]) - (v[7] - v[1]) * (v[5] - v[2])) / D2,
      gz = ((v[7] - v[1]) * (v[3] - v[0]) - (v[4] - v[1]) * (v[6] - v[0])) / D2,
      kr = (Math.abs(gx) + Math.abs(gz)) / 4;
    for (let j = j0; j <= j1; j++)
      for (let i = i0; i <= i1; i++) {
        const px = x0 + (i + 0.5) / 2,
          pz = z0 + (j + 0.5) / 2,
          e = ((px - v[0]) * (v[8] - v[2]) - (v[6] - v[0]) * (pz - v[2])) / D2,
          f = ((v[3] - v[0]) * (pz - v[2]) - (px - v[0]) * (v[5] - v[2])) / D2;
        if (e < -0.02 || f < -0.02 || e + f > 1.02) continue;
        const q = j * w + i,
          y = v[1] + gx * (px - v[0]) + gz * (pz - v[2]) - kr;
        if (vrch[q] >= 0 && y > yR(vrch[q]) - 0.05 && y < st[q]) st[q] = y;
      }
  }
  for (let j = 0; j < h; j += 2)
    for (let i = 0; i < w; i += 2) {
      let m = 1e9,
        a = 0;
      for (const q of [j * w + i, j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1]) {
        const y = vrch[q] >= 0 ? Math.min(st[q] < 1e8 ? st[q] : yR(vrch[q]), yR(vrch[q] + 1)) : NIC;
        if (vrch[q] >= 0) a++;
        m = Math.min(m, y);
      }
      if (a) pudorys++;
      const k = (z0 + (j >> 1)) * W + x0 + (i >> 1);
      if (m > NIC) plnych++;
      if (m > dum[k]) dum[k] = m;
    }
}
cas(`domy: plných čtverců ${plnych} z ${pudorys}`);
const S = new Float32Array(W * H);
for (let k = 0; k < S.length; k++) S[k] = Math.max(zem[k], dum[k]);

// --- 3. podzemní prostory jsou v hmotě otevřené: pochozí plochy a koleje pod povrchem
let prikop = 0;
const vyrez = (x, z, y, r) => {
  const i0 = Math.max(0, Math.floor(x - X0 - r)),
    i1 = Math.min(W - 1, Math.floor(x - X0 + r)),
    j0 = Math.max(0, Math.floor(z - Z0 - r)),
    j1 = Math.min(H - 1, Math.floor(z - Z0 + r));
  for (let j = j0; j <= j1; j++)
    for (let i = i0; i <= i1; i++) {
      const k = j * W + i;
      if (S[k] > y - 0.5) {
        S[k] = y - 0.5;
        prikop++;
      }
    }
};
const nad = (x, z) => {
  const i = Math.floor(x - X0),
    j = Math.floor(z - Z0);
  return i < 0 || j < 0 || i >= W || j >= H ? NIC : S[j * W + i];
};
{
  const P = new Int32Array(rozb(cti('pochozi.bin.txt')).buffer),
    V = [];
  for (let t = 0; t < P.length; t += 9) {
    const A = [0, 3, 6].map(q => [P[t + q] / 100, P[t + q + 1] / 100, P[t + q + 2] / 100]),
      d = Math.max(Math.hypot(A[1][0] - A[0][0], A[1][2] - A[0][2]), Math.hypot(A[2][0] - A[0][0], A[2][2] - A[0][2])),
      n = Math.ceil(d) + 1;
    for (let a = 0; a <= n; a++)
      for (let b = 0; a + b <= n; b++) {
        const e = a / n,
          f = b / n,
          [x, y, z] = [0, 1, 2].map(c => A[0][c] + e * (A[1][c] - A[0][c]) + f * (A[2][c] - A[0][c]));
        if (nad(x, z) > y + 0.9) V.push([x, z, y, 2.5]);
      }
  }
  const t = json('tram.json').paths;
  for (const k in t)
    for (let i = 0; i < t[k].x.length; i++) {
      const x = t[k].x[i],
        z = -t[k].n[i],
        y = t[k].y[i];
      if (nad(x, z) > y + 1.2) V.push([x, z, y, 5]);
    }
  for (const c of json('vlaky.json').cesty) {
    const N = c.n || c.z?.map(v => -v),
      Y = c.y;
    if (N && Y) for (let i = 0; i < c.x.length; i++) if (nad(c.x[i], -N[i]) > Y[i] + 1.2) V.push([c.x[i], -N[i], Y[i], 5]);
  }
  for (const [x0, z0, x1, z1, y0, y1, s] of [
    ...json('stavby.json').podchody,
    ...json('stavby.json').tunely.map(t => [t[0], t[1], t[2], t[3], t[4], t[5], 6])
  ]) {
    const d = Math.hypot(x1 - x0, z1 - z0);
    for (let a = -6; a <= d + 6; a++)
      V.push([x0 + ((x1 - x0) * a) / d, z0 + ((z1 - z0) * a) / d, y0 + (y1 - y0) * Math.max(0, Math.min(1, a / d)), s + 1.5]);
  }
  for (const v of V) vyrez(...v);
  cas(`podzemní prostory: ${V.length} bodů, otevřeno ${prikop} čtverců`);
}

// --- 4. zmenšení o metr a uložení po 2 m
const w2 = W >> 1,
  h2 = H >> 1,
  O = new Int16Array(w2 * h2);
let n = 0;
for (let j = 0; j < h2; j++)
  for (let i = 0; i < w2; i++) {
    let m = 1e9;
    for (let b = j * 2 - 1; b <= j * 2 + 2; b++)
      for (let a = i * 2 - 1; a <= i * 2 + 2; a++) m = Math.min(m, a < 0 || b < 0 || a >= W || b >= H ? NIC : S[b * W + a]);
    O[j * w2 + i] = m <= NIC + 1 ? -32768 : Math.floor((m - 0.15) * 10);
    if (m > NIC + 1) n++;
  }
const R = new Int16Array(O.length);
let p = 0;
for (let j = 0; j < h2; j++) {
  for (let i = 0; i < w2; i++) {
    const k = j * w2 + i,
      v = O[k];
    R[k] = i ? v - O[k - 1] : v - p;
  }
  p = O[j * w2];
}
const B = new Uint8Array(R.length * 2);
for (let k = 0; k < R.length; k++) {
  const z = ((R[k] << 1) ^ (R[k] >> 15)) & 65535;
  B[k] = z;
  B[k + R.length] = z >> 8;
}
const s = zlib.gzipSync(B, { level: 9 }).toString('base64');
fs.writeFileSync(D + 'zaslona.bin.txt', s);
if (process.argv.includes('--obraz')) {
  const g = Buffer.alloc(w2 * h2);
  for (let k = 0; k < g.length; k++) {
    const i = k % w2,
      j = (k / w2) | 0,
      t = teren(i * 2 + 1, j * 2 + 1);
    g[k] = O[k] === -32768 ? 0 : Math.max(20, Math.min(255, 90 + (O[k] / 10 - t) * 6));
  }
  fs.writeFileSync('/tmp/zaslona.pgm', Buffer.concat([Buffer.from(`P5 ${w2} ${h2} 255\n`), g]));
}
cas(`hmota ${w2} × ${h2}, známo ${((n / O.length) * 100).toFixed(1)} %, děr v povrchu ${der} m², soubor ${(s.length / 1e6).toFixed(2)} MB`);
