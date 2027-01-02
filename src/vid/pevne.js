// Jednotlivé velké sítě, které se samy nemění (označníky, značky, tabule, hřiště, domovní čísla): místo celé sítě se kreslí jen čtverce 32 m,
// které prošly viditelností, a do stínu jen ty, které leží v kaskádě.
import { rozdel, naKusy, vyber, stin } from './kusy.js';
import { propMat, depthMat } from '../geo.js';
const NULA = { x: 0, y: 0, z: 0 };
export class Pevne {
  constructor(B) {
    this.B = B;
    this.L = [];
    B.sh.plni.push((c, F) => {
      for (const p of this.L) if (p.s) stin(p.s, p.K, F, c.i < 2 ? null : p.hruba);
    });
  }
  // hromadné kreslení má vlastní překlad programu, proto vlastní materiály (sdílené jen mezi sítěmi odsud)
  get pm() {
    return (this._pm ??= propMat(this.B.U, this.B.q, false));
  }
  get dm() {
    return (this._dm ??= depthMat(false));
  }
  /** m = síť ve scéně (vrcholy ve světových souřadnicích), s = její stín nebo null; dos = odkud je celá menší než bod obrazu (m). */
  dej(m, s, jm, dos) {
    const G = m.geometry;
    if (!G.index) G.setIndex(Array.from({ length: G.attributes.position.count }, (_, i) => i));
    const K = rozdel(G, NULA, 32);
    naKusy(m, K.length);
    if (s) naKusy(s, K.length);
    this.L.push({ m, s, K, jm, dos, hruba: dos > 600 ? null : () => false });
    return m;
  }
  cull(v, P) {
    for (const p of this.L) {
      const d2 = p.dos * p.dos;
      vyber(p.m, p.K, v, P, p.jm, 1, k => {
        const d = v.vzdal(k.box);
        k.bl = d < (k.bl ? d2 * 1.1 : d2);
        if (!k.bl) v.daleko(k.po / 3);
        return k.bl;
      });
    }
  }
}
