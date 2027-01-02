// Měkký stín v místě dotyku se zemí: pod nohama lidí a psů. Bez něj se pod mrakem, kde stín slunce chybí, postavy vznášejí. Jedno kreslení, země se jím jen ztmaví.
import * as THREE from 'three';
import { mat, HGLSL } from './spolecne.js';

const V =
  HGLSL +
  /* glsl */ `in vec4 iP; in vec4 iR; out vec2 vU; flat out float vK; void main(){ vec2 q=position.xy*iR.xy; float a=cos(iP.w),b=sin(iP.w),h=hAt(iP.xz); vec3 w=vec3(a*q.x+b*q.y,0.,-b*q.x+a*q.y)+iP.xyz; if(abs(h-iP.y)<.45)w.y+=clamp(hAt(w.xz)-h,-.25,.25); w.y+=.018+.0012*distance(uCam,w); vU=position.xy; vK=iR.z; gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`;
const F = /* glsl */ `in vec2 vU; flat in float vK; void main(){ float r=dot(vU,vU); oCol=vec4(vec3(1.-vK*pow(max(1.-r,0.),2.2)),1.); }`;
export class Kontakt {
  constructor(B) {
    this.N = B.q.id === 'usporna' ? 160 : 420;
    const g = (this.g = new THREE.InstancedBufferGeometry());
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    for (const k of ['iP', 'iR']) {
      const a = (this[k] = new THREE.InstancedBufferAttribute(new Float32Array(this.N * 4), 4));
      a.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute(k, a);
    }
    const m = mat(
      B.U,
      V,
      F,
      {},
      {
        p: {
          side: THREE.DoubleSide,
          transparent: true,
          depthWrite: false,
          blending: THREE.CustomBlending,
          blendSrc: THREE.ZeroFactor,
          blendDst: THREE.SrcColorFactor,
          blendSrcAlpha: THREE.ZeroFactor,
          blendDstAlpha: THREE.OneFactor
        }
      }
    );
    this.m = new THREE.Mesh(g, m);
    this.m.frustumCulled = false;
    this.m.renderOrder = 2;
    B.world.scene.add(this.m);
    this.n = 0;
  }
  begin() {
    this.n = 0;
  }
  /** Skvrna se středem (x, y, z), natočená o a; l a w jsou poloosy v metrech, k síla 0 až 1. */
  add(x, y, z, a, l, w, k) {
    if (this.n >= this.N) return;
    const o = this.n++ * 4,
      p = this.iP.array,
      r = this.iR.array;
    p[o] = x;
    p[o + 1] = y;
    p[o + 2] = z;
    p[o + 3] = a;
    r[o] = l;
    r[o + 1] = w;
    r[o + 2] = k;
  }
  end() {
    const n = (this.g.instanceCount = this.n);
    this.m.visible = n > 0;
    if (n)
      for (const a of [this.iP, this.iR]) {
        a.clearUpdateRanges();
        a.addUpdateRange(0, n * 4);
        a.needsUpdate = true;
      }
  }
}
