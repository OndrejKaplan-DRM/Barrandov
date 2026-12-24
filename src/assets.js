// Načítání dat: binární soubory (gzip v base64), JSON, textury přes pracovní vlákna
import * as THREE from 'three';
import { BALIKY } from './sestaveni.js';
export const BASE = new URL('../data/', import.meta.url).href;
export const st = { done: 0, total: 0, onprog: null };
const map = n => (globalThis.__VLOZENO && globalThis.__VLOZENO[n]) || BASE + n;
async function track(p) { st.total++; try { return await p; } finally { st.done++; st.onprog?.(st); } }
export const json = n => track(fetch(map(n)).then(r => { if (!r.ok) throw new Error(n + ' ' + r.status); return r.json(); }));
export const bin = n => track((async () => {
  const r = await fetch(map(n + '.txt')); if (!r.ok) throw new Error(n + ' ' + r.status); const s = await r.text(); let u; if (Uint8Array.fromBase64) u = Uint8Array.fromBase64(s); else { const b = atob(s); u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); }
  return new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
})());
const W = [], Q = new Map(); let seq = 0, s3 = true, src = null;
export async function initWorkers(renderer, n) {
  s3 = !!renderer.extensions.get('WEBGL_compressed_texture_s3tc') && !!renderer.extensions.get('WEBGL_compressed_texture_s3tc_srgb');
  const url = new URL('./worker.js', import.meta.url).href; src = globalThis.__WORKER ?? url; let u = src; if (!globalThis.__WORKER) { try { u = URL.createObjectURL(new Blob([await (await fetch(url)).text()], { type: 'text/javascript' })); } catch { u = url; } }
  for (let i = 0; i < n; i++) { const w = new Worker(u); w.busy = 0; w.onmessage = e => { w.busy--; const q = Q.get(e.data.id); Q.delete(e.data.id); e.data.err ? q[1](new Error(e.data.err)) : q[0](e.data.o); }; W.push(w); }
  return s3;
}
// obrázky buněk leží po čtveřicích v textových balíčcích
const PK = new Map(); const b64 = s => { if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s); const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; };
async function zbalicku(n) { const m = /^[cmf]_(-?\d+)_(-?\d+)\.webp$/.exec(n); if (!m) return null; const k = `b_${m[1] >> 1}_${m[2] >> 1}.txt`; let p = PK.get(k); if (!p) { p = fetch(map(k)).then(r => { if (!r.ok) throw new Error(k + ' ' + r.status); return r.text(); }).then(t => { const i = t.indexOf('\n'); return [JSON.parse(t.slice(0, i)), t, i + 1]; }); p.catch(() => PK.delete(k)); PK.set(k, p); if (PK.size > 14) PK.delete(PK.keys().next().value); } else { PK.delete(k); PK.set(k, p); } const [h, t, o] = await p, e = h[n]; if (!e) throw new Error('chybí ' + n); return b64(t.substr(o + e[0], e[1])).buffer; }
// sklad: 1. řádek JSON {jméno: [od, délka]}, dál base64(gzip) za sebou
export const zb64 = s => b64(s);
// drobné soubory dlaždic jsou ve vydání spojené po čtveřicích a šestnáctkách do balíků (tools/sestav.py): {jméno: [balík, od, délka]}
const BA = new Map();
async function text(n) {
  const b = BALIKY?.[n]; if (!b) { const r = await fetch(map(n)); if (!r.ok) throw new Error(n + ' ' + r.status); return r.text(); }
  let p = BA.get(b[0]); if (!p) { p = fetch(map(b[0])).then(r => { if (!r.ok) throw new Error(b[0] + ' ' + r.status); return r.arrayBuffer(); }); p.catch(() => BA.delete(b[0])); BA.set(b[0], p); if (BA.size > 10) BA.delete(BA.keys().next().value); }
  return new TextDecoder('latin1').decode(new Uint8Array(await p, b[1], b[2]));
}
export async function sklad(n) { const t = await text(n + '.txt'), i = t.indexOf('\n'); return { h: JSON.parse(t.slice(0, i)), t, o: i + 1 }; }
export async function zeSkladu(s, n) { const e = s.h[n]; if (!e) return null; return new Uint8Array(await new Response(new Blob([b64(s.t.substr(s.o + e[0], e[1]))]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); }
export async function job(o) { const buf = await zbalicku(o.url); const w = W.reduce((a, b) => b.busy < a.busy ? b : a); w.busy++; const id = ++seq; return new Promise((a, b) => { Q.set(id, [a, b]); w.postMessage({ ...o, url: map(o.url), buf, id, s3 }, buf ? [buf] : []); }); }
export const pending = () => Q.size;
// po nahrání do grafické karty není kopie v paměti potřeba
const NIC = new Uint8Array(0); export function uvolni(t) { t.onUpdate = () => { if (t.mipmaps?.length) for (const m of t.mipmaps) m.data = NIC; else if (t.image) t.image.data = null; t.onUpdate = null; }; return t; }
export function setTex(t, { aniso = 4, repeat = false, nearest = false, srgb = false } = {}) { t.minFilter = nearest ? THREE.NearestFilter : (t.mipmaps?.length > 1 || t.generateMipmaps) ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.magFilter = nearest ? THREE.NearestFilter : THREE.LinearFilter; t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; }
// barevná textura (sRGB); vrátí THREE.Texture
export async function tex(url, { half = 0, max = 12, aniso = 8 } = {}) {
  const o = await job({ kind: 'tex', url, half, max }); let w = o.w, h = o.h; const mm = o.mips.map(d => { const m = { data: d, width: w, height: h }; w = Math.max(1, w >> 1); h = Math.max(1, h >> 1); return m; });
  const t = o.s3 ? new THREE.CompressedTexture(mm, o.w, o.h, THREE.RGB_S3TC_DXT1_Format) : new THREE.DataTexture(mm[0].data, o.w, o.h, THREE.RGBAFormat); if (!o.s3) t.generateMipmaps = true; t.bytes = o.mips.reduce((a, b) => a + b.length, 0); if (o.s3) uvolni(t); return setTex(t, { aniso, srgb: true });
}
export async function pages(name, n, S, half, layers, al = 0) {           // pole vrstev z několika stránek
  const P = await Promise.all([...Array(n)].map((_, i) => track(job({ kind: 'arr', url: `${name}_${i}.webp`, S, half, max: 8, al })))); const s = P[0].w, L = Math.min(layers, P.reduce((a, p) => a + p.layers, 0)), nl = P[0].mips.length, mm = []; let w = s;
  for (let l = 0; l < nl; l++) { const z = P[0].mips[l].length / P[0].layers, a = new Uint8Array(z * L); let k = 0; for (const p of P) { const c = Math.min(p.layers, L - k); if (c <= 0) break; a.set(p.mips[l].subarray(0, z * c), k * z); k += c; } mm.push({ data: a, width: w, height: w, depth: L }); w = Math.max(1, w >> 1); }
  let t; if (P[0].s3) t = new THREE.CompressedArrayTexture(mm, s, s, L, al ? THREE.RGBA_S3TC_DXT1_Format : THREE.RGB_S3TC_DXT1_Format); else { t = new THREE.DataArrayTexture(mm[0].data, s, s, L); t.generateMipmaps = true; } if (P[0].s3) uvolni(t); return setTex(t, { aniso: 4, srgb: true });
}
export async function raw(url, half = 0) { return track(job({ kind: 'raw', url, half })); }
