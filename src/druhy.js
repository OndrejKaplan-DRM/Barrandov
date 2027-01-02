// Druhy stromů pro barvu na podzim a tvar koruny: stromy v řadě (alej) jsou jeden druh, ostatní podle místa a náhody; strom u chodníku má koruny vyvětvené
import { TRIDA } from './world.js';

const ZPEV = new Set([TRIDA.vozovka, TRIDA.chodnik, TRIDA.parkoviste, TRIDA.zpevnena]),
  B = 16;
/** 0 javor mléč (žlutooranžová), 1 červený javor a třešeň (oranžovočervená), 2 lípa a bříza (žlutá; štíhlá osamělá = bříza, t.br), 3 jasan (žlutozelená, opadá brzy), 4 dub a habr (rezavohnědá, drží dlouho) */
const PODIL = { alej: [0.34, 0.24, 0.24, 0.08, 0.1], volny: [0.24, 0.14, 0.32, 0.12, 0.18], les: [0.16, 0.05, 0.26, 0.15, 0.38] };
/** Aleje, u kterých druh prozradily podzimní fotky (Panoramax): x0, z0, x1, z1, druh. */
const RUCNE = [
  [-980, 228, -900, 246, 1],
  [-792, 360, -778, 392, 4]
];
const vyber = (p, u) => {
  let i = 0;
  while (i < 4 && u >= p[i]) u -= p[i++];
  return i;
};
const nah = (x, z) => {
  const v = Math.sin(Math.round(x * 10) * 12.9898 + Math.round(z * 10) * 78.233) * 43758.5453;
  return v - Math.floor(v);
};

/** Doplní stromům t.d (druh) a t.ul (koruna vyvětvená do průchozí výšky); ve druhu posune i dobu opadu t.s. */
export function druhy(T, W) {
  const G = new Map(),
    kl = (a, b) => a * 8192 + b,
    R = T.map((_, i) => i),
    koren = i => {
      while (R[i] !== i) i = R[i] = R[R[i]];
      return i;
    };
  T.forEach((t, i) => {
    const k = kl(Math.floor(t.x / B), Math.floor(t.z / B));
    (G.get(k) || G.set(k, []).get(k)).push(i);
  });
  const rada = new Uint8Array(T.length);
  T.forEach((t, i) => {
    if (t.k > 5 || t.les > 0.3) return;
    const a = Math.floor(t.x / B),
      b = Math.floor(t.z / B),
      S = [];
    for (let p = a - 1; p <= a + 1; p++)
      for (let q = b - 1; q <= b + 1; q++)
        for (const j of G.get(kl(p, q)) || []) {
          const u = T[j],
            d = Math.hypot(u.x - t.x, u.z - t.z);
          if (j !== i && u.k < 6 && d > 2.5 && d < 15 && Math.abs(u.h - t.h) < 0.4 * Math.max(u.h, t.h))
            S.push([j, d, (u.x - t.x) / d, (u.z - t.z) / d]);
        }
    if (S.length > 7) return; // hustý porost není alej, přímky v něm vznikají náhodou
    for (let p = 0; p < S.length; p++)
      for (let q = p + 1; q < S.length; q++) {
        const [j, d, x, z] = S[p],
          [l, e, u, v] = S[q];
        if (x * u + z * v < -0.975 && Math.max(d, e) < 1.7 * Math.min(d, e)) {
          rada[i] = rada[j] = rada[l] = 1;
          R[koren(j)] = koren(i);
          R[koren(l)] = koren(i);
        }
      } // sousedé na opačných stranách v přímce
  });
  let n = 0,
    u = 0;
  T.forEach((t, i) => {
    const r = rada[i] ? T[koren(i)] : t,
      q = nah(r.x, r.z),
      m = 0.5 + 0.25 * Math.sin(t.x * 0.021 + 1.3) + 0.25 * Math.sin(t.z * 0.027 + t.x * 0.008);
    t.d = rada[i] ? vyber(PODIL.alej, q) : vyber(t.les > 0.55 ? PODIL.les : PODIL.volny, t.les > 0.55 ? 0.5 * q + 0.5 * m : q);
    n += rada[i];
    if (t.kv) t.d = t.kv === 1 ? 1 : t.kv === 2 ? 0 : 3;
    else for (const [x0, z0, x1, z1, d] of RUCNE) if (t.x > x0 && t.x < x1 && t.z > z0 && t.z < z1) t.d = d;
    t.br = !rada[i] && t.d === 2 && !t.kv && (t.k === 0 || t.k === 4) && nah(t.x + 3, t.z) < 0.7 ? 1 : 0;
    if (t.d === 4) t.s = 0.45 + 0.54 * t.s;
    else if (t.d === 3) t.s *= 0.55;
    if (t.k < 6 && t.les < 0.6 && t.h > 3.4)
      for (let a = 0; a < 8 && !t.ul; a++)
        if (ZPEV.has(W.trida(t.x + Math.cos(a * 0.785) * Math.max(1.9, t.r * 0.95), t.z + Math.sin(a * 0.785) * Math.max(1.9, t.r * 0.95)))) {
          t.ul = 1;
          u++;
        }
  });
  return { rady: n, vyvetvene: u };
}
