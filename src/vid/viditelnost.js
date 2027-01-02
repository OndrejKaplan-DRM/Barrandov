// Viditelnost: jedno místo, které rozhoduje, co se v tomhle snímku kreslí, a počítá, co a proč odpadlo.
// Pořadí od nejlevnějšího: záběr kamery → dálka (rozhoduje volající podle své vrstvy) → menší než bod obrazu → schované za domem, skálou nebo kopcem.
// Nezávislé vypínače jsou v `vrstvy`, `zap = false` vypne zakrývání a drobnosti najednou (porovnání před a po, test/shoda.mjs).
import * as A from '../assets.js';
import { Obzor, rozbalHmotu } from './obzor.js';

const nula = () => ({ zaber: [0, 0], zakryto: [0, 0], dalka: [0, 0], bod: [0, 0], kresli: [0, 0], vadne: 0 });
export class Viditelnost {
  constructor(q) {
    this.q = q;
    this.zap = true;
    this.vrstvy = { zakryto: true, bod: true };
    this.p = new Float64Array(24);
    this.p2 = null;
    this.s = nula();
    this.stat = {};
    this.bodu = 800;
    this.prah = 1.2;
    this.obzor = null;
    this.ms = 0;
    this.vady = new Set();
    this.boxy = null;
  }
  /** ob = oblast.json. Když se hmoty nenačtou, kreslí se dál bez zakrývání a panel i konzole to hlásí. */
  async load(ob) {
    try {
      const w = ob.w >> 1,
        h = ob.h >> 1;
      this.obzor = new Obzor(rozbalHmotu(await A.bin('zaslona.bin'), w, h), w, h, ob.x0, ob.z0);
    } catch (e) {
      this.chyba = 'zakrývání neběží: ' + e.message;
      console.warn(this.chyba);
    }
    return this;
  }
  /** Začátek snímku: roviny záběru a obzor z místa oka. fr2 = druhý záběr (odraz na hladině): co je vidět v něm, se nezahodí. */
  zacni(cam, fr, vyska, fr2 = null) {
    const t = performance.now(),
      e = cam.matrixWorld.elements;
    this.s = nula();
    this.boxy?.zacni();
    for (let i = 0; i < 6; i++) {
      const q = fr.planes[i],
        n = q.normal;
      this.p.set([n.x, n.y, n.z, q.constant], i * 4);
    }
    this.p2 = fr2;
    const P = (this.P = cam.position);
    this.bodu = vyska / (2 * Math.tan((cam.fov * Math.PI) / 360));
    if (this.obzor) {
      // výseč, kterou obzor musí pokrýt: směry rohů obrazu; při pohledu skoro svisle celý kruh
      const fx = -e[8],
        fy = -e[9],
        fz = -e[10],
        ty = Math.tan((cam.fov * Math.PI) / 360) * (fr2 ? 1.14 : 1) /* odraz má záběr o osminu širší */,
        tx = ty * cam.aspect,
        sm = Math.atan2(fz, fx);
      let pul = 0;
      if (Math.abs(Math.asin(Math.max(-1, Math.min(1, fy)))) + Math.atan(Math.hypot(tx, ty)) > 1.45) pul = Math.PI;
      else
        for (const a of [-1, 1])
          for (const b of [-1, 0, 1]) {
            const x = fx + e[0] * a * tx + e[4] * b * ty,
              z = fz + e[2] * a * tx + e[6] * b * ty;
            let d = Math.atan2(z, x) - sm;
            d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI;
            pul = Math.max(pul, Math.abs(d));
          }
      this.obzor.oko(P.x, P.y, P.z, sm, pul + 0.01);
    }
    this.ms = performance.now() - t;
  }
  /** Konec snímku: čísla pro panel. Trojúhelníky a volání hlásí kreslič (jen obraz, bez stínů), zahozené jsou dvojice [kusů, trojúhelníků]. */
  konec(volani, troj) {
    const s = this.s;
    this.stat = {
      visible_triangles: troj,
      draw_calls: volani,
      culled_frustum: s.zaber,
      culled_occlusion: s.zakryto,
      culled_distance: s.dalka,
      culled_subpixel: s.bod,
      kusu: s.kresli,
      vadne_boxy: s.vadne,
      ms: this.ms
    };
  }
  get kryje() {
    return this.zap && this.vrstvy.zakryto && !!this.obzor;
  }
  _zaber(x0, y0, z0, x1, y1, z1) {
    const p = this.p;
    for (let i = 0; i < 24; i += 4) {
      const a = p[i],
        b = p[i + 1],
        c = p[i + 2];
      if (a * (a > 0 ? x1 : x0) + b * (b > 0 ? y1 : y0) + c * (c > 0 ? z1 : z0) + p[i + 3] < 0) return false;
    }
    return true;
  }
  /**
   * Kreslit kvádr? troj = kolik trojúhelníků by stál. Vadný kvádr (NaN, obrácený) se nakreslí, započítá a jednou ohlásí: nikdy nezmizí potichu.
   * Zakrytí platí i pro odraz: paprsek od hladiny jde níž než přímý pohled, co je schované přímo, je schované i v odrazu.
   */
  kvadr(x0, y0, z0, x1, y1, z1, troj = 0, jm = '') {
    const s = this.s;
    if (!(x1 >= x0 && y1 >= y0 && z1 >= z0)) {
      s.vadne++;
      if (!this.vady.has(jm)) {
        this.vady.add(jm);
        console.warn('vadný kvádr', jm, x0, y0, z0, x1, y1, z1);
      }
      s.kresli[0]++;
      s.kresli[1] += troj;
      return true;
    }
    if (!this._zaber(x0, y0, z0, x1, y1, z1) && !(this.p2 && this.p2.intersectsBox({ min: { x: x0, y: y0, z: z0 }, max: { x: x1, y: y1, z: z1 } }))) {
      s.zaber[0]++;
      this.duvod = 'zaber';
      s.zaber[1] += troj;
      return false;
    }
    if (this.zap) {
      if (this.vrstvy.bod) {
        const P = this.P,
          dx = Math.max(x0 - P.x, 0, P.x - x1),
          dy = Math.max(y0 - P.y, 0, P.y - y1),
          dz = Math.max(z0 - P.z, 0, P.z - z1),
          d2 = dx * dx + dy * dy + dz * dz,
          a = x1 - x0,
          b = y1 - y0,
          c = z1 - z0,
          k = this.prah / this.bodu;
        if (a * a + b * b + c * c < d2 * k * k) {
          s.bod[0]++;
          this.duvod = 'bod';
          s.bod[1] += troj;
          return false;
        }
      }
      if (this.vrstvy.zakryto && this.obzor && this.obzor.skryto(x0, z0, x1, z1, y1)) {
        s.zakryto[0]++;
        this.duvod = 'zakryto';
        s.zakryto[1] += troj;
        if (troj > 0) this.boxy?.pridej(x0, y0, z0, x1, y1, z1, 1);
        return false;
      }
    }
    s.kresli[0]++;
    s.kresli[1] += troj;
    if (troj > 0) this.boxy?.pridej(x0, y0, z0, x1, y1, z1, 0);
    return true;
  }
  box(b, troj = 0, jm = '') {
    const a = b.min,
      c = b.max;
    return this.kvadr(a.x, a.y, a.z, c.x, c.y, c.z, troj, jm);
  }
  /** Jen zakrytí, bez započítání: pro věci, které si záběr a dálku hlídají samy. */
  skryto(x0, z0, x1, z1, vrch) {
    return this.kryje && this.obzor.skryto(x0, z0, x1, z1, vrch);
  }
  /** Zahozený blok: připíše k důvodu, pro který vypadl, všechny kusy uvnitř. */
  pripis(kusu, troj) {
    const d = this.s[this.duvod];
    d[0] += kusu - 1;
    d[1] += troj;
  }
  /** Čtverec vodorovné vzdálenosti kvádru od oka. */
  vzdal(b) {
    const P = this.P,
      x = Math.max(b.min.x - P.x, 0, P.x - b.max.x),
      z = Math.max(b.min.z - P.z, 0, P.z - b.max.z);
    return x * x + z * z;
  }
  daleko(troj = 0) {
    const s = this.s.dalka;
    s[0]++;
    s[1] += troj;
  }
}
