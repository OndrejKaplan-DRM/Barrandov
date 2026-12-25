// Technická mapa: načítání balíků vykres_*.bin (hlavička JSON a pole čísel) a rozbalení rozdílů
import * as A from '../assets.js';
const TY = { uint8: Uint8Array, int8: Int8Array, uint16: Uint16Array, int16: Int16Array, uint32: Uint32Array, float32: Float32Array };
/** Balík → { u: údaje z hlavičky, jméno: pole }. */
export async function balik(jm) {
  const b = await A.bin(jm), n = new DataView(b).getUint32(0, true), u = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), o = { u };
  for (const [k, [t, od, m]] of Object.entries(u.pole)) o[k] = new TY[t](b, 4 + n + od, m);
  return o;
}
/** Text JSON zabalený jako .bin */
export const texty = async jm => JSON.parse(new TextDecoder().decode(await A.bin(jm)));
/** Zpětný součet rozdílů s přetečením; mění pole na místě. */
export function soucet(a, od = 0, n = a.length - od) { for (let i = od + 1; i < od + n; i++) a[i] += a[i - 1]; return a; }

export const X0 = -2048, Z0 = -1536, SIR = 4480, DEL = 2816, BLOK = 256, NX = 18, NZ = 11, Y0 = -200;
export const vBloku = (x, z) => Math.min(NX - 1, Math.max(0, Math.floor((x - X0) / BLOK))) + NX * Math.min(NZ - 1, Math.max(0, Math.floor((z - Z0) / BLOK)));

/** Výšky terénu po 2 m, stejná síť jako v procházce. */
export async function vysky() {
  const d = new Int16Array(await A.bin('vyska.bin')), W = SIR / 2 + 1, H = DEL / 2 + 1, h = new Float32Array(W * H); let r = 0;
  for (let j = 0; j < H; j++) { r += d[j * W]; let v = r; h[j * W] = v * .02 - 50; for (let i = 1; i < W; i++) { v += d[j * W + i]; h[j * W + i] = v * .02 - 50; } }
  const at = (x, z) => {
    let a = (x - X0) / 2, b = (z - Z0) / 2; a = Math.max(0, Math.min(W - 1.001, a)); b = Math.max(0, Math.min(H - 1.001, b));
    const i = a | 0, j = b | 0, f = a - i, g = b - j, k = j * W + i; return (h[k] * (1 - f) + h[k + 1] * f) * (1 - g) + (h[k + W] * (1 - f) + h[k + W + 1] * f) * g;
  };
  let mn = 1e9, mx = -1e9; for (const v of h) { if (v < mn) mn = v; if (v > mx) mx = v; }
  return { h, W, H, at, mn, mx };
}
