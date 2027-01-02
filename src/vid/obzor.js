// Obzor: co je z daného místa jistě schované za domy, skálami a terénem. Čistý výpočet bez Three.js, běží i v Node (test/obzor.mjs).
//
// Svět je výškové pole plných hmot (tools/gen2/zaslona.mjs). Z oka se na všechny strany posílá N paprsků a podél každého se sleduje nejvyšší
// dosud potkaný úhel hmoty. Těleso ve vzdálenosti d je schované, když jeho vršek leží pod tímhle úhlem ve VŠECH směrech, které zabírá,
// a úhel vznikl jen z hmot bližších než těleso. Výsledek nezávisí na otočení hlavy, proto nemá zpoždění a při otočce nevznikají díry.
//
// Ochrana proti falešnému zakrytí (těleso je vidět, a my ho zahodíme):
//  1. hmota v souboru je zmenšená o EPS = 1 m do stran. Mezi sousedními paprsky (rozestup r·2π/N) ani při posunu oka do RHO tak nemůže zmizet
//     mezera, kterou je vidět: RHO + r·π/N ≤ EPS platí do R_JEMNA = 650 m, dál se čte hrubší mřížka zmenšená aspoň o 3 m (platí do 3 200 m);
//  2. oko se bere o RHO_Y výš a vzdálenosti o RHO v neprospěch zakrytí, takže výsledek platí v celém okolí místa výpočtu, ne jen v bodě;
//  3. vynechaný vzorek nebo neznámá výška zakrytí jen ubere, nikdy nepřidá;
//  4. paprsek, který začíná uvnitř hmoty (podchod, garáž, kamera ve zdi), ji nejdřív opustí a teprve potom zakrývá.
export const N = 4096,
  RHO = 0.5,
  RHO_Y = 0.3,
  EPS = 1,
  R_JEMNA = 650,
  NEZNAMO = -32768;
const KROK = (2 * Math.PI) / N,
  PRSTENCE = [16, 24, 32, 44, 60, 80, 105, 135, 170, 215, 270, 340, 430, 540, 680, 860, 1100, 1400, 1800, 2400],
  K = PRSTENCE.length,
  DOSAH = PRSTENCE[K - 1];
// vzorky podél paprsku: [vzdálenost, prstenec]; nejtenčí dům má po zmenšení asi 8 m, krok proto do 600 m nepřekročí 8 m
const VZ = [];
for (let r = 3.5; r < DOSAH - 6;) {
  let k = 0;
  while (PRSTENCE[k] < r + 4.5) k++;
  VZ.push([r, k]);
  r += r < 60 ? 1.5 : r < 600 ? Math.min(8, r * 0.025) : r * 0.02;
}
const VR = Float32Array.from(VZ, v => v[0]),
  VK = Uint8Array.from(VZ, v => v[1]),
  VM = VR.length,
  CO = new Float32Array(N),
  SI = new Float32Array(N);
for (let i = 0; i < N; i++) {
  CO[i] = Math.cos((i + 0.5) * KROK);
  SI[i] = Math.sin((i + 0.5) * KROK);
}
const uhel = (x, z) => {
  const a = Math.atan2(z, x);
  return a < 0 ? a + 2 * Math.PI : a;
};

export class Obzor {
  /** D = výška hmoty v desetinách metru (Int16, mřížka 2 m), w × h, roh x0, z0. */
  constructor(D, w, h, x0, z0) {
    this.D = D;
    this.w = w;
    this.h = h;
    this.x0 = x0;
    this.z0 = z0;
    const a = (this.w1 = w >> 1),
      b = (this.h1 = h >> 1),
      E = (this.E = new Int16Array(a * b));
    let m = NEZNAMO;
    // hrubší mřížka 4 m: nejnižší hmota i z okolí jednoho čtverce na každou stranu
    for (let j = 0; j < b; j++)
      for (let i = 0; i < a; i++) {
        let v = 32767;
        for (let q = j * 2 - 1; q <= j * 2 + 2; q++)
          for (let p = i * 2 - 1; p <= i * 2 + 2; p++) {
            const s = p < 0 || q < 0 || p >= w || q >= h ? NEZNAMO : D[q * w + p];
            if (s < v) v = s;
          }
        E[j * a + i] = v;
      }
    for (let i = 0; i < D.length; i++) if (D[i] > m) m = D[i];
    this.max = m / 10; // nad nejvyšší hmotou světa už úhel neporoste
    this.H = new Float32Array(N * K);
    this.hot = new Uint32Array(N);
    this.gen = 0;
    this.P = { x: 1e9, y: 1e9, z: 1e9 };
    this.O = { x: 1e9, y: 1e9, z: 1e9 };
    this.v0 = 0;
    this.vn = N;
    this.uvnitr = false;
    this.stat = { paprsku: 0, vypoctu: 0 };
  }
  hmota(x, z) {
    const i = Math.floor((x - this.x0) / 2),
      j = Math.floor((z - this.z0) / 2);
    return i < 0 || j < 0 || i >= this.w || j >= this.h ? -1e9 : this.D[j * this.w + i] / 10;
  }
  /** Oko a výseč pohledu (směr a polovina šířky v radiánech). Výsledek z předchozího místa platí, dokud oko neopustí jeho okolí. */
  oko(x, y, z, smer, pul) {
    const P = this.P;
    if (Math.hypot(x - P.x, z - P.z) > RHO || Math.abs(y - P.y) > RHO_Y) {
      // při chůzi a jízdě se střed výpočtu posune po směru pohybu: výsledek pak platí dvakrát tak dlouho. Od oka se nevzdálí víc než o RHO, takže ochrana 2 drží
      const o = this.O,
        ux = x - o.x,
        uy = y - o.y,
        uz = z - o.z,
        l = Math.hypot(ux, uz),
        f = l > 1e-3 && l < 2 * RHO ? (0.9 * RHO) / l : 0,
        g = f && Math.abs(uy) < 2 * RHO_Y ? Math.max(-0.9 * RHO_Y, Math.min(0.9 * RHO_Y, uy * f)) : 0;
      o.x = x;
      o.y = y;
      o.z = z;
      P.x = x + ux * f;
      P.y = y + g;
      P.z = z + uz * f;
      this.gen++;
      this.stat.vypoctu++;
      this.uvnitr = this.hmota(x, z) > y;
    }
    const n = Math.min(N, Math.ceil((pul * 2) / KROK) + 4);
    this.vn = n;
    this.v0 = ((Math.floor(smer / KROK - n / 2) % N) + N) % N;
    this.stat.paprsku = 0;
    for (let q = 0; q < n; q++) {
      const c = (this.v0 + q) % N;
      if (this.hot[c] !== this.gen) {
        this.paprsek(c);
        this.hot[c] = this.gen;
        this.stat.paprsku++;
      }
    }
  }
  paprsek(c) {
    const { D, E, w, h, w1, h1, H, P } = this,
      y = P.y + RHO_Y,
      dx = CO[c],
      dz = SI[c],
      ox = P.x - this.x0,
      oz = P.z - this.z0,
      strop = this.max - y;
    let m = -1e9,
      k = 0,
      vne = !this.uvnitr;
    for (let s = 0; s < VM; s++) {
      const r = VR[s],
        kk = VK[s];
      while (k < kk) {
        H[k * N + c] = m;
        k++;
      }
      if (m * r > strop) break; // nic vyššího už ve světě není
      const x = ox + dx * r,
        z = oz + dz * r;
      if (x < 0 || z < 0) break;
      let v;
      if (r < R_JEMNA) {
        const i = (x * 0.5) | 0,
          j = (z * 0.5) | 0;
        if (i >= w || j >= h) break;
        v = D[j * w + i];
      } else {
        const i = (x * 0.25) | 0,
          j = (z * 0.25) | 0;
        if (i >= w1 || j >= h1) break;
        v = E[j * w1 + i];
      }
      if (v === NEZNAMO) continue;
      const d = v * 0.1 - y;
      if (!vne) {
        if (d < -RHO_Y) vne = true;
        else continue;
      }
      const e = d > 0 ? d / (r + RHO) : d / (r - RHO);
      if (e > m) m = e;
    }
    while (k < K) {
      H[k * N + c] = m;
      k++;
    }
  }
  /** Je kvádr jistě celý schovaný? Ve směrech mimo výseč pohledu se neptá, tam není vidět tak jako tak. */
  skryto(x0, z0, x1, z1, vrch) {
    const P = this.P,
      ax = x0 - P.x,
      bx = x1 - P.x,
      az = z0 - P.z,
      bz = z1 - P.z,
      nx = ax > 0 ? ax : bx < 0 ? -bx : 0,
      nz = az > 0 ? az : bz < 0 ? -bz : 0,
      d = Math.sqrt(nx * nx + nz * nz) - RHO;
    if (d < PRSTENCE[0]) return false;
    let k = 0;
    while (k < K - 1 && PRSTENCE[k + 1] <= d) k++;
    const t = vrch - P.y - RHO_Y,
      fx = Math.max(-ax, bx),
      fz = Math.max(-az, bz),
      e = (t > 0 ? t / d : t / (Math.sqrt(fx * fx + fz * fz) + RHO)) + 1e-4;
    // krajní směry: dva rohy, podle toho, ze které strany se na kvádr dívám
    let a, b;
    if (ax > 0) {
      a = uhel(az > 0 ? bx : ax, az);
      b = uhel(bz < 0 ? bx : ax, bz);
    } else if (bx < 0) {
      a = uhel(bz < 0 ? ax : bx, bz);
      b = uhel(az > 0 ? ax : bx, az);
    } else if (az > 0) {
      a = uhel(bx, az);
      b = uhel(ax, az);
    } else {
      a = uhel(ax, bz);
      b = uhel(bx, bz);
    }
    const o = RHO / d;
    let c0 = Math.floor((a - o) / KROK),
      n = Math.ceil((((((b - a) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) + 2 * o) / KROK) + 2;
    c0 -= 1;
    if (n > N >> 1) return false;
    const R = k * N,
      H = this.H;
    let u = (((c0 - this.v0) % N) + N) % N; // pořadí ve výseči
    for (let q = 0; q < n; q++) {
      if (u < this.vn) {
        let c = this.v0 + u;
        if (c >= N) c -= N;
        if (H[R + c] <= e) return false;
      }
      if (++u >= N) u = 0;
    }
    return true;
  }
}
/** Soubor zaslona.bin: rozdíly po řádcích, cikcak, nižší a vyšší bajty zvlášť. */
export function rozbalHmotu(buf, w, h) {
  const B = new Uint8Array(buf),
    n = w * h,
    D = new Int16Array(n);
  let p = 0;
  for (let j = 0; j < h; j++) {
    let v = p;
    for (let i = 0; i < w; i++) {
      const k = j * w + i,
        z = B[k] | (B[k + n] << 8);
      v = ((v + ((z >>> 1) ^ -(z & 1))) << 16) >> 16;
      D[k] = v;
    }
    p = D[j * w];
  }
  return D;
}
