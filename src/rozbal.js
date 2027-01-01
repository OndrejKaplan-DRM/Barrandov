// Rozbalení sítí ze souborů web/data (rozdílové kódování po složkách) a opačný směr pro nástroje. Bez závislosti na Three.js, čte ho i tools/gen2/daleko.mjs.
const zig = d => (d & 1 ? -(d + 1) >> 1 : d >> 1);
/** Povrch: P poloha a staničení v ulici uint16 × 4, N normála xz + druh + sklon int8 × 4, I indexy; n vrcholů, t trojúhelníků. */
export function rozbalPovrch(u8, o = 0) {
  const v = new DataView(u8.buffer, u8.byteOffset + o), n = v.getUint32(0, true), t = v.getUint32(4, true); let p = o + 8; const P = new Uint16Array(n * 4), N = new Int8Array(n * 4);
  for (let k = 0; k < 4; k++) { let a = 0; for (let i = 0; i < n; i++) { a = (a + zig(u8[p + i] | u8[p + n + i] << 8)) & 65535; P[i * 4 + k] = a; } p += 2 * n; }
  for (let k = 0; k < 4; k++) { let a = 0; for (let i = 0; i < n; i++) { a = (a + u8[p + i]) & 255; N[i * 4 + k] = a << 24 >> 24; } p += n; }
  const I = n > 65535 ? new Uint32Array(t * 3) : new Uint16Array(t * 3); let hw = 0; for (let i = 0; i < t * 3; i++) { const d = u8[p + i] | u8[p + t * 3 + i] << 8; I[i] = hw - d; if (d === 0) hw++; } p += 6 * t;
  return { P, N, I, n, t, end: p };
}
/** Stavby: navíc Q souřadnice vzoru uint16 × 2, C barva uint8 × 4 a `to` = počet neprůhledných trojúhelníků (jsou první). */
export function rozbalStavby(u8) {
  const v = new DataView(u8.buffer, u8.byteOffset), n = v.getUint32(0, true), t = v.getUint32(4, true), to = v.getUint32(8, true); let p = 12; const P = new Uint16Array(n * 4), Q = new Uint16Array(n * 2), N = new Int8Array(n * 4), C = new Uint8Array(n * 4);
  for (let k = 0; k < 5; k++) { let a = 0; for (let i = 0; i < n; i++) { a = (a + zig(u8[p + i] | u8[p + n + i] << 8)) & 65535; k < 3 ? P[i * 4 + k] = a : Q[i * 2 + k - 3] = a; } p += 2 * n; }
  for (let k = 0; k < 8; k++) { let a = 0; for (let i = 0; i < n; i++) { a = (a + u8[p + i]) & 255; k < 4 ? N[i * 4 + k] = a << 24 >> 24 : C[i * 4 + k - 4] = a; } p += n; }
  const I = n > 65535 ? new Uint32Array(t * 3) : new Uint16Array(t * 3), m = t * 3; let hw = 0; for (let i = 0; i < m; i++) { const d = u8[p + i] | u8[p + m + i] << 8 | u8[p + 2 * m + i] << 16; I[i] = hw - d; if (d === 0) hw++; }
  return { P, Q, N, C, I, n, t, to };
}
/** Opačný směr. V = [[pole uint16, krok, posun], …], W = [[pole bajtů, krok, posun], …]; indexy musí nové vrcholy brát popořadě. */
export function zabal(hlava, n, V, W, I, rovin) {
  const m = I.length, o = new Uint8Array(hlava.length * 4 + V.length * 2 * n + W.length * n + rovin * m); new Uint32Array(o.buffer, 0, hlava.length).set(hlava); let p = hlava.length * 4;
  for (const [A, s, f] of V) { let a = 0; for (let i = 0; i < n; i++) { const d = (A[i * s + f] - a) << 16 >> 16, z = (d << 1 ^ d >> 15) & 65535; o[p + i] = z; o[p + n + i] = z >> 8; a = A[i * s + f]; } p += 2 * n; }
  for (const [A, s, f] of W) { let a = 0; for (let i = 0; i < n; i++) { o[p + i] = A[i * s + f] - a; a = A[i * s + f]; } p += n; }
  let hw = 0; for (let i = 0; i < m; i++) { const d = hw - I[i]; if (d < 0) throw new Error('indexy nejsou popořadě'); for (let r = 0; r < rovin; r++) o[p + r * m + i] = d >> 8 * r; if (d === 0) hw++; }
  return o;
}
