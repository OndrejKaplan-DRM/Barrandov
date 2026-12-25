// Filmová prohlídka: záběry s pohybem kamery; a, b poloha (x, výška nad zemí, z), la, lb kam se dívá
import * as THREE from 'three';
const tram = (f) => B => { const L = B.trams.list.filter(v => v.pos && !v.loop && f(v)); return L.length ? { id: L.sort((a, b) => b.v - a.v)[0].id } : null; };
const get = (B, q) => B.trams.list.find(v => v.id === q.id), hero = (B, v) => B.world.inHero(v.pos.x, v.pos.z);
export const ZABERY = [
  { d: 15, a: [640, 185, 330], b: [285, 112, 205], la: [-40, 4, -140], lb: [-190, 4, -150], n: 'Barrandov', p: 'Sídliště na jihozápadě Prahy, přesně jak stojí' },
  { d: 12, a: [128, 36, -128], b: [38, 21, -146], la: [16, 3, -236], lb: [-62, 3, -214], n: 'Chaplinovo náměstí' },
  { d: 14, on: tram(v => false), fn: () => null },
  { d: 13, a: [-238, 12.5, 80], b: [-250, 7.4, 86], la: [-270, 3, 100], lb: [-273, 2.6, 100.6], fov: 54, n: 'Most přes Štěpařskou', p: 'Pod ním vedou k zastávce jen schody' },
  { d: 12, a: [-474, 1.75, -400.2], b: [-463, 1.7, -400.5], la: [-430, 3.7, -411], lb: [-417, 3.5, -409] },
  { d: 13, a: [-840, 74, 470], b: [-985, 44, 432], la: [-1090, 5, 330], lb: [-1150, 5, 300], n: 'Kaskády Barrandov' },
  { d: 14, on: tram(v => false), fn: () => null },
  { d: 12, a: [-360, 64, 330], b: [-470, 40, 262], la: [-520, 12, 120], lb: [-600, 10, 110], n: 'Werichova a Voskovcova' },
  { d: 17, a: [-160, 77, 130], b: [-128, 72, 112], la: [60, 5, -150], lb: [70, 6, -150], h: [18.4, 23.2], lin: 1, n: 'Od podvečera do noci', p: 'Okna se rozsvěcejí podle toho, kdy bývají lidé doma' },
  { d: 13, a: [640, 92, -196], b: [772, 88, -268], la: [2000, -40, -930], lb: [2100, -40, -960], n: 'Údolí k Vltavě', p: 'Trať klesá po estakádě do Hlubočep' }];
// jízda vedle tramvaje
ZABERY[2] = { d: 14, on: B => tram(v => v.v > 5 && hero(B, v) && v.s > 500)(B) || tram(v => hero(B, v))(B), n: 'Linky 5, 12, 15 a 21', p: 'Jezdí na minutu podle skutečného jízdního řádu', fn: (B, q, t, dt, K) => { const v = get(B, q); if (!v || !v.pos) return null; const a = v.a, w = a + 2.55 - t * .9, D = 27 - t * 5, x = v.pos.x + Math.cos(w) * D, z = v.pos.z - Math.sin(w) * D, y = Math.max(B.world.hAt(x, z) + 2.4, K.roof.at(x, z) + 2, v.pos.y + 7.5 - t * 3.2); q.p = q.p ? q.p.map((o, i) => o + ([x, y, z][i] - o) * Math.min(1, dt * 3.2)) : [x, y, z]; return [q.p, [v.pos.x, v.pos.y + 1.6, v.pos.z]]; } };
// pohled z kabiny
ZABERY[6] = { d: 14, fov: 66, kabina: true, on: B => { const ok = v => [4, 50, 100, 150, 190].every(d => { const q = B.trams.at(v.k, v.s + d); return q && q.t !== 'T' && B.world.inHero(q.x, q.z); }); return tram(v => v.v > 5 && ok(v))(B) || tram(ok)(B); }, n: 'Z kabiny řidiče', fn: (B, q) => { const v = get(B, q); if (!v) return null; const T = B.trams, c = T.at(v.k, v.s + .35), a = T.at(v.k, v.s + 9) || c; if (!c || !a) return null; const dx = a.x - c.x, dz = a.z - c.z, l = Math.hypot(dx, dz) || 1, e = [c.x, c.y + 2.05, c.z], w = [c.x + dx / l * 12, c.y + 1.7 + (a.y - c.y) * 1.2, c.z + dz / l * 12]; q.w = q.w ? q.w.map((o, i) => o + (w[i] - e[i] - o) * .12) : w.map((v, i) => v - e[i]); return [e, q.w.map((v, i) => v + e[i])]; } };
