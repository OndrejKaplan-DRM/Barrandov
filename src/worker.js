// Pracovní vlákno: stažení obrázku, dekódování, zmenšeniny a komprese BC1 (osmina paměti proti RGBA)
let S3 = true;
function mip(a, w, h, ch) {
  const W = Math.max(1, w >> 1), H = Math.max(1, h >> 1), o = new Uint8Array(W * H * ch), sx = w > 1 ? ch : 0, sy = h > 1 ? w * ch : 0;
  for (let y = 0, k = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = (y * (h > 1 ? 2 : 1) * w + x * (w > 1 ? 2 : 1)) * ch; for (let c = 0; c < ch; c++, k++) o[k] = (a[i + c] + a[i + c + sx] + a[i + c + sy] + a[i + c + sx + sy] + 2) >> 2; }
  return o;
}
function bc1(a, w, h) {
  const bw = Math.max(1, (w + 3) >> 2), bh = Math.max(1, (h + 3) >> 2), o = new Uint8Array(bw * bh * 8), v = new DataView(o.buffer), R = new Int32Array(16), G = new Int32Array(16), B = new Int32Array(16); let q = 0;
  for (let by = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++, q += 8) {
    let r0 = 255, g0 = 255, b0 = 255, r1 = 0, g1 = 0, b1 = 0, sr = 0, sg = 0, sb = 0;
    for (let y = 0, k = 0; y < 4; y++) { const Y = Math.min(h - 1, by * 4 + y) * w; for (let x = 0; x < 4; x++, k++) { const i = (Y + Math.min(w - 1, bx * 4 + x)) * 4, r = a[i], g = a[i + 1], b = a[i + 2]; R[k] = r; G[k] = g; B[k] = b; sr += r; sg += g; sb += b; if (r < r0) r0 = r; if (r > r1) r1 = r; if (g < g0) g0 = g; if (g > g1) g1 = g; if (b < b0) b0 = b; if (b > b1) b1 = b; } }
    let cr = 0, cb = 0; sr >>= 4; sg >>= 4; sb >>= 4; for (let k = 0; k < 16; k++) { const g = G[k] - sg; cr += (R[k] - sr) * g; cb += (B[k] - sb) * g; }
    if (cr < 0) { const t = r0; r0 = r1; r1 = t; } if (cb < 0) { const t = b0; b0 = b1; b1 = t; }
    const ir = (r1 - r0) >> 4, ig = (g1 - g0) >> 4, ib = (b1 - b0) >> 4; r0 += ir; r1 -= ir; g0 += ig; g1 -= ig; b0 += ib; b1 -= ib;
    let c1 = ((r1 * 31 + 127) / 255 | 0) << 11 | ((g1 * 63 + 127) / 255 | 0) << 5 | ((b1 * 31 + 127) / 255 | 0), c0 = ((r0 * 31 + 127) / 255 | 0) << 11 | ((g0 * 63 + 127) / 255 | 0) << 5 | ((b0 * 31 + 127) / 255 | 0);
    if (c1 < c0) { const t = c0; c0 = c1; c1 = t; let u = r0; r0 = r1; r1 = u; u = g0; g0 = g1; g1 = u; u = b0; b0 = b1; b1 = u; }
    v.setUint16(q, c1, true); v.setUint16(q + 2, c0, true); if (c0 === c1) continue;
    const dr = r0 - r1, dg = g0 - g1, db = b0 - b1, L = dr * dr + dg * dg + db * db || 1; let idx = 0;
    for (let k = 15; k >= 0; k--) { const t = ((R[k] - r1) * dr + (G[k] - g1) * dg + (B[k] - b1) * db) * 3 / L; idx = idx << 2 | (t < .5 ? 0 : t < 1.5 ? 2 : t < 2.5 ? 3 : 1); }
    v.setUint32(q + 4, idx >>> 0, true);
  }
  return o;
}
// BC1 s jednobitovou průhledností (vlasy)
function bc1a(a, w, h) {
  const o = bc1(a, w, h), v = new DataView(o.buffer), bw = Math.max(1, (w + 3) >> 2), bh = Math.max(1, (h + 3) >> 2); let q = 0;
  for (let by = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++, q += 8) {
    let n = 0, r0 = 255, g0 = 255, b0 = 255, r1 = 0, g1 = 0, b1 = 0; const K = []; for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const i = (Math.min(h - 1, by * 4 + y) * w + Math.min(w - 1, bx * 4 + x)) * 4; K.push(i); if (a[i + 3] < 110) { n++; continue; } r0 = Math.min(r0, a[i]); r1 = Math.max(r1, a[i]); g0 = Math.min(g0, a[i + 1]); g1 = Math.max(g1, a[i + 1]); b0 = Math.min(b0, a[i + 2]); b1 = Math.max(b1, a[i + 2]); }
    if (!n) { if (v.getUint16(q, true) === v.getUint16(q + 2, true)) v.setUint32(q + 4, 0, true); continue; } if (n === 16) { v.setUint32(q, 0, true); v.setUint32(q + 4, 0xffffffff, true); continue; }
    const p = (r, g, b) => ((r * 31 + 127) / 255 | 0) << 11 | ((g * 63 + 127) / 255 | 0) << 5 | ((b * 31 + 127) / 255 | 0), c0 = p(r0, g0, b0), c1 = p(r1, g1, b1); v.setUint16(q, Math.min(c0, c1), true); v.setUint16(q + 2, Math.max(c0, c1), true);
    const dr = r1 - r0, dg = g1 - g0, db = b1 - b0, L = dr * dr + dg * dg + db * db || 1; let idx = 0; for (let k = 15; k >= 0; k--) { const i = K[k]; let c = 3; if (a[i + 3] >= 110) { const t = ((a[i] - r0) * dr + (a[i + 1] - g0) * dg + (a[i + 2] - b0) * db) / L; c = t < .25 ? 0 : t < .75 ? 2 : 1; } idx = idx << 2 | c; } v.setUint32(q + 4, idx >>> 0, true);
  }
  return o;
}
async function pixels(url, half, buf) {
  let bl; if (buf) bl = new Blob([buf], { type: 'image/webp' }); else { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); bl = await r.blob(); } const b = await createImageBitmap(bl, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); const w = b.width >> half, h = b.height >> half, c = new OffscreenCanvas(w, h), g = c.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(b, 0, 0, w, h); b.close(); return { w, h, d: g.getImageData(0, 0, w, h).data };
}
function chain(d, w, h, max, al) {
  const m = []; let a = d, l = 0; for (;;) { const ok = S3 ? (w % 4 === 0 && h % 4 === 0) : true; if (!ok) break; m.push(S3 ? (al ? bc1a : bc1)(a, w, h) : a instanceof Uint8Array ? a : new Uint8Array(a.buffer)); if (++l >= max || (w === 1 && h === 1)) break; a = mip(a, w, h, 4); w = Math.max(1, w >> 1); h = Math.max(1, h >> 1); } return m;
}
onmessage = async e => {
  const { id, url, buf, kind, half = 0, max = 12, S = 512, s3, al = 0 } = e.data; if (s3 !== undefined) S3 = s3;
  try {
    let o;
    if (kind === 'tex') { const p = await pixels(url, half, buf); o = { w: p.w, h: p.h, mips: chain(p.d, p.w, p.h, max), s3: S3 }; }
    else if (kind === 'arr') {                                    // stránka 4×4 vrstev
      const p = await pixels(url, half), s = S >> half, n = p.w / s, L = []; for (let k = 0; k < n * n; k++) { const t = new Uint8Array(s * s * 4), ox = (k % n) * s, oy = (k / n | 0) * s; for (let y = 0; y < s; y++) t.set(p.d.subarray(((oy + y) * p.w + ox) * 4, ((oy + y) * p.w + ox + s) * 4), y * s * 4); L.push(chain(t, s, s, max, al)); }
      const nl = L[0].length, m = []; for (let l = 0; l < nl; l++) { const z = L[0][l].length, a = new Uint8Array(z * L.length); L.forEach((q, i) => a.set(q[l], i * z)); m.push(a); } o = { w: s, h: s, layers: L.length, mips: m, s3: S3 };
    } else if (kind === 'mask') {                                 // 1024×1280: značení, dole SDF a třída po 0,5 m
      const p = await pixels(url, 0, buf), M = 1024, a = new Uint8Array(M * M); for (let i = 0; i < M * M; i++) a[i] = p.d[i * 4]; const m = [a]; let q = a, w = M; while (w > 1) { q = mip(q, w, w, 1); w >>= 1; m.push(q); }
      const s = new Uint8Array(256 * 256 * 2); for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) { const i = ((M + y) * p.w + x) * 4; s[(y * 256 + x) * 2] = p.d[i]; s[(y * 256 + x) * 2 + 1] = p.d[i + 1024]; } o = { mark: m, sdf: s };
    } else if (kind === 'raw') { const p = await pixels(url, half, buf); o = { w: p.w, h: p.h, d: new Uint8Array(p.d.buffer) }; }
    const tr = []; const col = x => { if (ArrayBuffer.isView(x)) tr.push(x.buffer); else if (Array.isArray(x)) x.forEach(col); }; Object.values(o).forEach(col); postMessage({ id, o }, [...new Set(tr)]);
  } catch (err) { postMessage({ id, err: String(err) }); }
};
