// Technická mapa: čáry stálé tloušťky v bodech obrazu. Jedna instance = jedna úsečka (8 × uint16):
// začátek a konec v bloku po 1 cm, vrstva + jistota·256, délka od začátku čáry po 0,1 m nebo číslo domu
import * as THREE from 'three';
import { BLOK, NX, X0, Y0, Z0 } from './data.js';

export const OKRAJ = 100;                       // blok sahá 100 m za své hranice, aby úsečka začínající uvnitř mohla končit vedle
const KVAD = new THREE.BufferGeometry(); KVAD.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 0, 1, 0, 1, 1, 0]), 3)); KVAD.setIndex([0, 1, 2, 2, 1, 3]);

/** Společné uniformy výkresu. */
export function uniformy() {
  return {
    uVP: { value: new THREE.Matrix4() }, uKam: { value: new THREE.Vector3() }, uRes: { value: new THREE.Vector2(1, 1) }, uDpr: { value: 1 }, uK: { value: .001 }, uPred: { value: 1 },
    tVr: { value: null }, uTon: { value: ['#0d1114', '#4b5258', '#868c91', '#b3b8bb'].map(c => new THREE.Color().setStyle(c, THREE.LinearSRGBColorSpace)) }, uPap: { value: new THREE.Color().setStyle('#fcfcfa', THREE.LinearSRGBColorSpace) },
    uJist: { value: 3 }, uBar: { value: 0 }, uVyb: { value: -1 }, uCer: { value: new THREE.Color().setStyle('#c4122f', THREE.LinearSRGBColorSpace) }, uRtg: { value: 0 }, uPod: { value: 0 }, tH: { value: null }, uMlha: { value: new THREE.Vector2(1e5, 2e5) }, uRozl: { value: new THREE.Vector4(-1, 0, 0, 0) }, uLup: { value: new THREE.Vector4(0, 0, 100, 0) }, uSkr: { value: 0 }, uOst: { value: 0 },
  };
}

/** Tabulka vrstev v textuře: řada 0 = viditelnost, tloušťka, čárka, mezera; řada 1 = barva podle normy, největší měřítko. */
export class Vrstvy {
  constructor(sez) {
    this.sez = sez; this.id = new Map(sez.map((v, i) => [v.k, i])); this.d = new Float32Array(64 * 2 * 4);
    sez.forEach((v, i) => { v.i = i; v.vid = !!v.zap; v.zn = { dpat: 2, dokn: 2, dbal: 2, ujad: 3, ubyt: 3, uskl: 3 }[v.k] ?? 1; this.d.set([v.vid ? v.zn : 0, v.w, v.ca?.[0] ?? 0, v.ca?.[1] ?? 0], i * 4); this.d.set([...(v.barva || [0, 0, 0]), v.dal], (64 + i) * 4); });
    this.tex = new THREE.DataTexture(this.d, 64, 2, THREE.RGBAFormat, THREE.FloatType); this.tex.needsUpdate = true;
  }
  ukaz(k, z) { const v = this.sez[this.id.get(k)]; if (!v) return; v.vid = z; this.d[v.i * 4] = z ? v.zn : 0; this.tex.needsUpdate = true; }
  vid(k) { return !!this.sez[this.id.get(k)]?.vid; }
}

export const HL = /* glsl */`precision highp float; precision highp int; precision highp sampler2D;
uniform mat4 uVP; uniform vec4 uRozl,uLup; uniform float uSkr,uOst; uniform vec3 uKam,uTon[4],uPap,uCer; uniform vec2 uRes,uMlha; uniform float uDpr,uK,uPred,uJist,uBar,uVyb,uRtg,uPod; uniform sampler2D tVr;
`;
// barva podle jistoty (nebo podle normy), vybraný dům červeně; daleké čáry blednou
export const ROZLOZ = /* glsl */`float rozloz(float y,float dum){ return uRozl.x>=0.&&abs(dum-uRozl.x)<.5?floor((y-uRozl.y)/uRozl.z+.04)*uRozl.w:0.; }
`;
// Rentgen: lupa kolem cíle (nebo jen vybraný dům) zeslabí čáry na průčelí a ve druhém průchodu ukáže hrany za stěnami
export const LUPA = /* glsl */`float lupa(vec2 p,float dum){ return uVyb>=0.?(abs(dum-uVyb)<.5?1.:0.):1.-smoothstep(uLup.z*.8,uLup.z,distance(p,uLup.xy)); }
`;
export const BARVA = ROZLOZ + LUPA + /* glsl */`vec3 znacena(int k){ return k==1?vec3(.78,.10,.12):k==2?vec3(.10,.30,.72):k==3?vec3(.10,.48,.20):vec3(.86,.66,.0); }
vec3 inkoust(int l,int j,float dum,float w){ vec3 c=uTon[j]; if(uBar>.5){ vec3 n=texelFetch(tVr,ivec2(l,1),0).rgb; if(n.r+n.g+n.b>0.)c=mix(n,vec3(.80,.81,.82),float(j)*.24); } if(uRozl.x>=0.&&abs(dum-uRozl.x)<.5)return j==3?uTon[2]:c; if(uVyb>=0.&&abs(dum-uVyb)<.5)c=uCer; return mix(c,uPap,max(.72*smoothstep(uMlha.x,uMlha.y,w),uOst*.80)); }
`;
const VS = HL + BARVA + /* glsl */`in vec3 position; in vec3 a0,a1; in vec2 aq; uniform vec3 uBlk; uniform sampler2D tH; out vec4 vC; out vec3 vD; flat out vec2 vM;
#ifdef POD
float zem(vec2 p){ vec2 g=clamp((p-vec2(${X0}.,${Z0}.))*.5,vec2(0.),vec2(2239.,1407.)); ivec2 i=ivec2(g); vec2 f=g-vec2(i); return mix(mix(texelFetch(tH,i,0).r,texelFetch(tH,i+ivec2(1,0),0).r,f.x),mix(texelFetch(tH,i+ivec2(0,1),0).r,texelFetch(tH,i+ivec2(1,1),0).r,f.x),f.y); }
#endif
void main(){ gl_Position=vec4(2.,2.,2.,1.); vC=vec4(0.); vD=vec3(0.); vM=vec2(0.); int q=int(aq.x+.5),l=q&255,j=(q>>8)&3; bool nev=(q>>10&1)==1; vec4 S=texelFetch(tVr,ivec2(l,0),0); if(S.x<.5||float(j)>uJist)return;
 vec3 a=a0*.01+uBlk,b=a1*.01+uBlk;
#ifdef POD
 { float za=zem(a.xz),zb=zem(b.xz); a.y=mix(max(a.y,za),a.y,uPod); b.y=mix(max(b.y,zb),b.y,uPod); nev=nev||a.y<za-.2; }
#endif
#ifdef DUM
 a.y+=rozloz(a.y,aq.y); b.y+=rozloz(b.y,aq.y);
#endif
 vec4 A=uVP*vec4(a,1.),B=uVP*vec4(b,1.); float n=.3; if(A.w<n&&B.w<n)return; float ta=0.,tb=1.; if(A.w<n){ ta=(n-A.w)/(B.w-A.w); A=mix(A,B,ta); } if(B.w<n){ float t=(n-B.w)/(A.w-B.w); tb=1.-t*(1.-ta); B=mix(B,A,t); }
 vec2 h=uRes*.5,sa=A.xy/A.w*h,sb=B.xy/B.w*h,d=sb-sa; float L=length(d); d=L>1e-4?d/L:vec2(1.,0.); float k=position.x; vec4 C=k<.5?A:B; float mpp=C.w*uK,dal=texelFetch(tVr,ivec2(l,1),0).a; if((q>>11&1)==1)dal=min(dal,.075); float al=1.-smoothstep(dal*.7,dal,mpp); if(min(A.w,B.w)*uK>dal)return;
 float w=S.y*uDpr*clamp(pow(.35/mpp,.26),.5,1.5);
#ifndef NAZEMI
 al*=smoothstep(1.2,5.,L/uDpr);
#endif
#ifdef POD
 if(uSkr>.5)al*=uPod;
#else
 { float lu=lupa(k<.5?a.xz:b.xz,
#ifdef DUM
  aq.y
#else
  -9.
#endif
  ); if(uSkr>.5)al*=lu*uRtg*(S.x>2.5?1.:.42); else if(S.x>1.5&&S.x<2.5)al*=1.-lu*uRtg*.82; }
#endif
 if(al<.01)return;
#ifdef DUM
 float dum=aq.y,s=0.; if(uVyb>=0.&&abs(dum-uVyb)<.5)w*=1.7;
#else
 float dum=-9.,s=aq.y*.1+mix(ta,tb,k)*distance(a0.xz,a1.xz)*.01;
#endif
 float c=min(1.,w); w=max(w,1.); float r=w*.5+.75; vec2 o=vec2(-d.y,d.x)*position.y*r+d*(k*2.-1.)*(w*.5);
 vec3 P=k<.5?mix(a,b,ta):mix(a,b,tb); float D=distance(P,uKam),po=min(.10+D*.0016*uPred,D*.3); vec4 Q=uVP*vec4(P+(uKam-P)*(po/D),1.); C.z=Q.z/Q.w*C.w; C.xy+=o/h*C.w; gl_Position=C;
 vC=vec4(uBar>.5&&(q>>12&7)>0?znacena(q>>12&7):inkoust(l,j,dum,D),al*c); vD=vec3(position.y*r,s,w*.5); vM=nev?vec2(1.1,.8):S.zw;
#ifdef DUM
 if(uRozl.x>=0.&&uRozl.w>.05&&abs(dum-uRozl.x)<.5&&distance(a.xz,b.xz)<.06){ vM=vec2(.45,.35); vD.y=k<.5?a.y:b.y; vC.rgb=uTon[2]; vC.a*=.8; }
#endif
}`;
const FS = HL + /* glsl */`in vec4 vC; in vec3 vD; flat in vec2 vM; out vec4 o; void main(){ float a=vC.a*clamp(vD.z+.5-abs(vD.x),0.,1.),e=fwidth(vD.y); if(vM.x>0.){ float p=vM.x+vM.y,f=mod(vD.y,p); float k=clamp(min(f,vM.x-f)/max(e,1e-5)+.5,0.,1.); a*=mix(k,vM.x/p,smoothstep(.22,.5,e/p)); } if(a<.01)discard; o=vec4(vC.rgb,a); }`;

export function latka(U, def = {}) { return new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { ...U, uBlk: { value: new THREE.Vector3() } }, defines: def, transparent: true, depthWrite: false, depthTest: true, side: THREE.DoubleSide }); }

/** Sběrač úseček po blocích; hotovo() z nich udělá sítě do scény. */
export class Sberac {
  constructor(nx = NX * 11) { this.b = new Array(nx); }
  usecka(x0, y0, z0, x1, y1, z1, vrstva, j, e) {                 // j: jistota 0–3, +4 shora neviditelné, +8 drobný detail
    let i = Math.floor(((x0 + x1) / 2 - X0) / BLOK), k = Math.floor(((z0 + z1) / 2 - Z0) / BLOK); if (i < 0 || k < 0 || i >= NX || k >= 11) return;
    const n = k * NX + i, B = this.b[n] ??= { d: new Uint16Array(4096), n: 0, y0: 1e9, y1: -1e9, i, k }; if (B.n + 8 > B.d.length) { const d = new Uint16Array(B.d.length * 2); d.set(B.d); B.d = d; }
    const ox = X0 + i * BLOK - OKRAJ, oz = Z0 + k * BLOK - OKRAJ, d = B.d; let m = B.n; const c = v => v < 0 ? 0 : v > 65535 ? 65535 : v + .5;
    d[m++] = c((x0 - ox) * 100); d[m++] = c((y0 - Y0) * 100); d[m++] = c((z0 - oz) * 100); d[m++] = c((x1 - ox) * 100); d[m++] = c((y1 - Y0) * 100); d[m++] = c((z1 - oz) * 100); d[m++] = vrstva | j << 8; d[m++] = e; B.n = m;
    if (y0 < B.y0) B.y0 = y0; if (y1 < B.y0) B.y0 = y1; if (y0 > B.y1) B.y1 = y0; if (y1 > B.y1) B.y1 = y1;
  }
  hotovo(sc, M, dal, poradi = 5) {
    const S = []; for (const B of this.b) {
      if (!B?.n) continue; const g = new THREE.InstancedBufferGeometry(); g.index = KVAD.index; g.attributes.position = KVAD.attributes.position; const ib = new THREE.InstancedInterleavedBuffer(B.d.slice(0, B.n), 8, 1);
      g.setAttribute('a0', new THREE.InterleavedBufferAttribute(ib, 3, 0)); g.setAttribute('a1', new THREE.InterleavedBufferAttribute(ib, 3, 3)); g.setAttribute('aq', new THREE.InterleavedBufferAttribute(ib, 2, 6)); g.instanceCount = B.n / 8; ib.onUpload(function () { this.array = null; });
      S.push(sitBloku(g, M, B, dal, poradi)); sc.add(S[S.length - 1]);
    } this.b = null; return S;
  }
}
/** Síť bloku s vlastním počátkem; dal = měřítko, od kterého se celý blok přeskočí. */
export function sitBloku(g, M, B, dal, poradi) {
  const m = new THREE.Mesh(g, M), o = new THREE.Vector3(X0 + B.i * BLOK - OKRAJ, Y0, Z0 + B.k * BLOK - OKRAJ); m.matrixAutoUpdate = false; m.renderOrder = poradi; m.frustumCulled = false;
  m.box = new THREE.Box3(new THREE.Vector3(o.x + OKRAJ - 12, B.y0 - 1, o.z + OKRAJ - 12), new THREE.Vector3(o.x + OKRAJ + BLOK + 12, B.y1 + 1, o.z + OKRAJ + BLOK + 12)); m.dal = dal; m.blok = o; m.cara = !!g.attributes.a0;
  m.onBeforeRender = (r, s, c, g2, mat) => { mat.uniforms.uBlk.value.copy(o); mat.uniformsNeedUpdate = true; }; return m;
}
