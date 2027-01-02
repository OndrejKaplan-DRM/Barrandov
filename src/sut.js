// Pod skalami: suť (ostrohranné kameny, drobné u paty, velké se dokutálely dál) a suché trsy trávy na římsách. Obojí jen v okolí kamery, po jednom kreslení.
import * as THREE from 'three';
import { mat, WX, HGLSL } from './spolecne.js';
import { SKALA } from './skaly.js';
import { TRIDA } from './world.js';

const ROSTLE = new Set([TRIDA.trava, TRIDA.les, TRIDA.ostatni]),
  SMERY = Array.from({ length: 12 }, (_, i) => [Math.cos(i * 0.5236), Math.sin(i * 0.5236)]);
const los = s => () => {
  s = (s + 0x6d2b79f5) | 0;
  let t = Math.imul(s ^ (s >>> 15), 1 | s);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
// kámen: kvádr, kterému shader podle semínka posune každý roh zvlášť; vápenec se láme do hranolů, žádné dva nejsou stejné
const KV =
  HGLSL +
  /* glsl */ `in vec4 iK; in vec2 iS; out vec3 vP; out float vH; flat out float vS; float h1(float p){ p=fract(p*.1031); p*=p+33.33; return fract(p*(p+p)); }
void main(){ float s=iS.x*97.; float v=float(gl_VertexID)*7.; vec3 p=position+(vec3(h1(s+v),h1(s+v+2.3),h1(s+v+4.7))-.5)*.95; vH=0.;
 p*=vec3(1.,mix(.45,.85,h1(s+3.)),mix(.6,1.,h1(s+4.))); float a=s,b=(h1(s+6.)-.5)*.9; p.xz=mat2(cos(a),sin(a),-sin(a),cos(a))*p.xz; p.xy=mat2(cos(b),sin(b),-sin(b),cos(b))*p.xy; vH=p.y; vS=iS.x; vP=iK.xyz+p*iK.w*.5; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const KF =
  WX +
  SKALA +
  /* glsl */ `in vec3 vP; in float vH; flat in float vS; void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; vec3 X=dFdx(vP),Y=dFdy(vP),N=normalize(cross(X,Y)); if(dot(N,V)<0.)N=-N; gNg=N; float px=max(length(X),length(Y)),n=vn(vP.xz*7.+vP.y*9.)*.6+vn(vP.zy*19.+vP.x*13.)*.4;
 vec3 a=mix(vec3(.118,.112,.102),vec3(.245,.228,.196),fract(vS*7.3))*mix(vec3(1.),vec3(1.10,1.,.86),step(.66,fract(vS*3.1)))*(.78+.44*n); a=mix(a,vec3(.15,.118,.08),smoothstep(.10,-.35,vH)*.7); a=mix(a,vec3(.085,.088,.045),smoothstep(.62,.80,vn(vP.xz*3.1+vS*40.))*max(N.y,0.)*.5);      /* dole zaprášené hlínou, nahoře lišejník */
 Mat m; m.a=a; m.n=normalize(N+(n-.5)*.35*smoothstep(.06,.01,px)*vec3(1.,0.,1.)); m.r=.94; m.f0=.035; m.ao=mix(.40,1.,smoothstep(-.35,.25,vH)); m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=.05; float rf; wx(m,vP,.15,0.,0.,rf); fin(lit(m,vP,V,vP.y),vP,0.); }`;
// trs: čtrnáct ohnutých stébel
const TV =
  HGLSL +
  /* glsl */ `in vec4 iK; in vec2 iS; out vec3 vP; out vec2 vG; flat out float vS; void main(){ float b=position.z,s=fract(iS.x*57.+b*.377),a=b*2.4+iS.x*40.,h=iK.w*mix(.55,1.1,s),t=position.y; vec2 e=vec2(cos(a),sin(a)),q=vec2(-e.y,e.x); vec3 p=iK.xyz; p.xz+=e*(.01+.03*s)*iK.w/.3+e*h*mix(.35,.95,fract(s*7.))*t*t+q*position.x*max(.0055,distance(uCam,p)*.0008)*(1.-t*.7); p.xz+=uWind*(.012+.010*sin(uTime*2.6+iK.x*2.+b))*t*t; p.y+=h*t*(1.-.45*t); vP=p; vG=vec2(t,s); vS=iS.x; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`;
const TF =
  WX +
  /* glsl */ `in vec3 vP; in vec2 vG; flat in float vS; void main(){ vec3 V=normalize(uCam-vP); Mat m; vec3 z=seasonG(vec3(.10,.115,.045),vP.xz),s=mix(vec3(.30,.245,.125),vec3(.235,.175,.085),vG.y); m.a=mix(z,s,mix(.45,.95,fract(vS*9.)))*mix(.55,1.25,vG.x); m.a=mix(m.a,vec3(.78,.60,.03),step(vS,.42)*smoothstep(.72,.90,vG.x)*clamp(1.35-1.9*min(uSeason,4.-uSeason),0.,1.));      /* na jaře kvete tařice skalní */ m.n=normalize(vec3(0.,1.,0.)+V*.3); m.r=.85; m.f0=.03; m.ao=mix(.55,1.,vG.x); m.em=vec3(0); m.sh=1.; m.sss=.5; m.so=.06; m.a*=1.-.2*uWet; fin(lit(m,vP,V,vP.y),vP,-.5); }`;

export class Sut {
  constructor(B) {
    this.B = B;
    const q = B.q.id;
    this.R = { usporna: 50, stredni: 90, vysoka: 130, ultra: 180 }[q] || 130;
    this.max = [
      { usporna: 900, stredni: 2200, vysoka: 4200, ultra: 7000 }[q] || 4200,
      { usporna: 0, stredni: 1200, vysoka: 2600, ultra: 4500 }[q] || 0
    ];
    this.p = new THREE.Vector3(1e9, 0, 0);
    this.pool();
  }
  pool() {
    const koule = new THREE.BufferGeometry(),
      stebla = new THREE.BufferGeometry(),
      P = [],
      I = [];
    for (let b = 0; b < 14; b++) {
      const o = P.length / 3;
      P.push(-1, 0, b, 1, 0, b, -0.8, 0.55, b, 0.8, 0.55, b, 0, 1, b);
      I.push(o, o + 1, o + 2, o + 2, o + 1, o + 3, o + 2, o + 3, o + 4);
    }
    stebla.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    stebla.setIndex(I);
    koule.setAttribute(
      'position',
      new THREE.Float32BufferAttribute(
        [-1, -1, -1, 1, -1, -1, 1, 1, -1, -1, 1, -1, -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1].map(v => v * 0.72),
        3
      )
    );
    koule.setIndex([0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 2, 3, 7, 2, 7, 6, 0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5]);
    this.m = [
      [koule, KV, KF],
      [stebla, TV, TF]
    ].map(([g0, v, f], i) => {
      if (!this.max[i]) return null;
      const g = new THREE.InstancedBufferGeometry();
      g.setAttribute('position', g0.getAttribute('position'));
      if (g0.index) g.setIndex(g0.index);
      const a = new THREE.InstancedBufferAttribute(new Float32Array(this.max[i] * 4), 4),
        b = new THREE.InstancedBufferAttribute(new Float32Array(this.max[i] * 2), 2);
      g.setAttribute('iK', a);
      g.setAttribute('iS', b);
      g.instanceCount = 0;
      const m = new THREE.Mesh(g, mat(this.B.U, v, f, {}, { defines: { SHQ: this.B.q.shq }, p: { side: THREE.DoubleSide } }));
      m.frustumCulled = false;
      m.renderOrder = 5;
      m.visible = false;
      this.B.world.scene.add(m);
      return { m, g, a, b };
    });
  }
  /** Kameny jedné dlaždice: místa pod stěnou (do 9 m od paty, stěna je výš), ne na cestě ani kolejích. */
  kameny(t) {
    const { n } = this.B.skaly.q,
      W = this.B.world,
      r = los(t.x * 7919 + t.z * 104729),
      K = [],
      w = (x, z) => t.w[Math.round(z - t.z + 1) * n + Math.round(x - t.x + 1)] || 0,
      h = (x, z) => t.h[Math.round(z - t.z + 1) * n + Math.round(x - t.x + 1)] * 0.01;
    const pas = [];
    for (let b = 0; b < 64; b++)
      for (let a = 0; a < 64; a++) {
        const x = t.x + a + 0.5,
          z = t.z + b + 0.5;
        if (w(x, z) > 90) continue;
        const y = h(x, z);
        for (let k = 1.2; k < 9.5; k += 1.3) {
          const [u, v] = [x, z];
          if (
            SMERY.some(([c, e]) => {
              const X = u + c * k,
                Z = v + e * k;
              return X >= t.x - 1 && Z >= t.z - 1 && X <= t.x + 65 && Z <= t.z + 65 && w(X, Z) > 120 && h(X, Z) > y + 0.9 + 0.25 * k;
            })
          ) {
            pas.push([x - 0.5, z - 0.5, k]);
            break;
          }
        }
      }
    for (let i = 0; i < pas.length * 9; i++) {
      const [a, b, d] = pas[i % pas.length],
        x = a + r(),
        z = b + r(),
        q = r(),
        u = r(),
        s = r();
      if (q > Math.exp(-d / 2.6) * 1.2) continue;
      if (!ROSTLE.has(W.trida(x, z)) || W.uzly.zakaz(x, z) || W.uzly.podMostem(x, z) || this.B.props.onTrack(x, z, 2.4)) continue;
      const D = Math.min(1.1, (0.06 / Math.pow(1 - u * 0.992, 0.6)) * (0.7 + 0.12 * d));
      K.push(x, W.hAt(x, z) + D * 0.09, z, D, s);
    }
    return K;
  }
  /** Trsy na římsách: vrcholy hotové sítě stěny, kde je plocha skoro vodorovná. */
  trsy(t) {
    const g = t.g[1],
      K = [];
    if (!g) return null;
    const p = g.getAttribute('position').array,
      n = g.getAttribute('normal').array,
      o = g.getAttribute('ow').array,
      r = los(t.x * 31 + t.z * 17);
    for (let i = 0; i < p.length / 3; i++) {
      const u = r(),
        s = r(),
        a = r() - 0.5,
        b = r() - 0.5;
      if (n[i * 3 + 1] < 0.64 - 0.28 * (1 - o[i * 2 + 1]) || o[i * 2 + 1] < 0.08 || u > 0.55) continue;
      K.push(t.x + p[i * 3] + a * 0.35, p[i * 3 + 1] - 0.03, t.z + p[i * 3 + 2] + b * 0.35, 0.2 + 0.34 * s * s, s);
    }
    return K;
  }
  update(P) {
    const S = this.B.skaly;
    if (!S?.t) return;
    let nove = this.p.distanceToSquared(P) > 64,
      prace = (this.sn = (this.sn || 0) + 1) % 5 === 0; /* jedna dlaždice je asi 10 ms práce, proto jen v každém pátém snímku */

    for (const t of S.t) {
      if (t.d > this.R || t.d === undefined) continue;
      if (prace && !t.sk) {
        t.sk = this.kameny(t);
        nove = true;
        prace = false;
      } else if (prace && this.m[1] && !t.tr && t.g[1]) {
        t.tr = this.trsy(t);
        nove = true;
        prace = false;
      }
    }
    if (!nove) return;
    this.p.copy(P);
    const L = S.t.filter(t => t.d < this.R).sort((a, b) => a.d - b.d);
    this.m.forEach((e, i) => {
      if (!e) return;
      const R2 = (this.R * (i ? 0.7 : 1)) ** 2;
      let n = 0;
      for (const t of L) {
        const K = i ? t.tr : t.sk;
        if (K)
          for (let j = 0; j < K.length && n < this.max[i]; j += 5) {
            const dx = K[j] - P.x,
              dy = K[j + 1] - P.y,
              dz = K[j + 2] - P.z,
              d = dx * dx + dy * dy + dz * dz;
            if (d > R2 || (!i && d > (K[j + 3] * 260) ** 2)) continue;
            e.a.array.set(K.slice(j, j + 4), n * 4);
            e.b.array[n++ * 2] = K[j + 4];
          }
      }
      e.g.instanceCount = n;
      e.m.visible = n > 0;
      e.a.needsUpdate = e.b.needsUpdate = true;
    });
  }
}
