// Světlomety aut, autobusů a tramvají: nejbližší vozy v noci svítí na vozovku, zdi, stromy i lidi (výpočet je v glsl.js), dál stačí zářící čočky
const N = 6, DOSAH = 90;                                                 // víc světel shader neunese; m od kamery
const VYSKA = { auto: .64, bus: .78, tram: .86, vlak: 1.2 }, SILA = { auto: 1, bus: 1.1, tram: .8, vlak: 1.4 };
const SVITIVOST = 1300;                                                  // tlumená světla asi 20 000 cd, jednotka = osvětlení 15 lx (jako pod lampou)

export class Svetla {
  constructor(B) { this.B = B; this.n = { usporna: 2, stredni: 4 }[B.q.id] ?? N; this.pocet = 0; }
  update(cam) {
    const { B } = this, U = B.U, k = U.uLampK.value * SVITIVOST; if (k < 1) { U.uSvN.value = this.pocet = 0; return; }
    const P = cam.position, L = [], celo = new Map();
    for (const o of B.srazky?.kolem || []) { const c = Math.cos(o.a), s = -Math.sin(o.a), x = o.x + c * o.l / 2, z = o.z + s * o.l / 2, d = Math.hypot(x + c * 8 - P.x, z + s * 8 - P.z); if (d > DOSAH) continue; const v = { o, c, s, x, z, d }, j = celo.get(o.ref); if (!j || o.f < j.o.f) celo.set(o.ref, v); }
    for (const v of celo.values()) L.push(v); L.sort((a, b) => a.d - b.d); const mez = Math.min(DOSAH, L[this.n]?.d ?? 1e9), n = Math.min(this.n, L.length);
    for (let i = 0; i < n; i++) { // slabší k okraji dosahu, aby se nic nerozsvítilo skokem; paprsek sleduje sklon silnice
      const { o, c, s, x, z, d } = L[i], h = y => y ?? o.y, y1 = h(B.world.hAt(x + c * 9, z + s * 9, o.y + .8)), skl = Math.max(-.12, Math.min(.12, (y1 - o.y) / 9));
      U.uSvA.value[i].set(x, o.y + VYSKA[o.druh], z, k * SILA[o.druh] * Math.min(1, Math.max(0, (mez - d) / 12))); U.uSvB.value[i].set(c, s, skl - .012, 48 * 48);
    }
    U.uSvN.value = this.pocet = n;
  }
}
