// Technická mapa: značky. Stromy jako obrysy korun s kmenem, znaky inženýrských sítí, měřické body a místa fotek; vše počítá shader, žádné obrázky
import * as THREE from 'three';
import { BLOK, NX, X0, Y0, Z0, soucet } from './data.js';
import { BARVA, HL, OKRAJ, Sberac, sitBloku } from './cary.js';

// strom: obdélník od země k vrcholu koruny, natočený po směru kmene na obrazovce
const VT = HL + BARVA + /* glsl */`in vec3 position; in vec4 sa,sb; uniform vec3 uBlk; out vec2 vQ; flat out vec4 vR; out vec4 vC;
void main(){ gl_Position=vec4(2.,2.,2.,1.); vQ=vec2(0.); vR=vec4(0.); vC=vec4(0.); int q=int(sb.z+.5),l=q&255,j=(q>>8)&3; vec4 S=texelFetch(tVr,ivec2(l,0),0); if(S.x<.5||float(j)>uJist)return; vec3 G=sa.xyz*.01+uBlk; float h=sa.w*.01,r=sb.x*.01; bool ko=sb.y>.5; vec3 K=G+vec3(0.,ko?h*.5:max(h-r,h*.45),0.); float D=distance(K,uKam),mpp=D*uK,dal=texelFetch(tVr,ivec2(l,1),0).a*(j==0?1.:.75),al=1.-smoothstep(dal*.6,dal,mpp); if(al<.02)return;
 vec4 a=uVP*vec4(K,1.),b=uVP*vec4(G,1.),c=uVP*vec4(G+vec3(0.,h,0.),1.); if(min(a.w,min(b.w,c.w))<.4)return; vec2 H=uRes*.5,pa=a.xy/a.w*H,pb=b.xy/b.w*H,pc=c.xy/c.w*H,ax=pa-pb; float L=length(ax),R=r/(a.w*uK)*uDpr; ax=L>.5?ax/L:vec2(0.,1.); float lo=-L-1.5,hi=ko?max(dot(pc-pa,ax),R)+1.5:R+1.5; lo=min(lo,-R-1.5); vec2 k=vec2((position.x*2.-1.)*(R+1.5),mix(lo,hi,position.y*.5+.5)),p=pa+vec2(ax.y,-ax.x)*k.x+ax*k.y;
 float po=min(.3+D*.0016*uPred,D*.3); vec4 Q=uVP*vec4(K+(uKam-K)*(po/D),1.); gl_Position=vec4(p/H*a.w,Q.z/Q.w*a.w,a.w); vQ=k; vR=vec4(R,L,ko?dot(pc-pa,ax):0.,S.y*uDpr*clamp(pow(.25/mpp,.25),.6,1.4)); vC=vec4(inkoust(l,j,-9.,D),al*(j==0?smoothstep(.8,2.6,R):.62*smoothstep(3.5,9.,R/uDpr))); }`;
const FT = HL + /* glsl */`in vec2 vQ; flat in vec4 vR; in vec4 vC; out vec4 o; float cr(float d,float w){ return clamp(w*.5+.5-abs(d),0.,1.); }
void main(){ float R=vR.x,L=vR.y,w=vR.w,k; vec2 q=vQ; if(vR.z>R*.75){ float t=vR.z,b=-L*.55,s=(t-q.y)/(t-b),e=R/length(vec2(R,t-b))*(t-b)/max(R,1e-3); float d=(abs(q.x)-R*s)*(t-b)/length(vec2(R,t-b)); k=max(cr(d,w)*step(b-.5,q.y)*step(q.y,t+1.),cr(q.y-b,w)*step(abs(q.x),R)); k=max(k,cr(q.x,w)*step(q.y,b)*step(-L,q.y)); }
 else if(vR.z>.0){ float d=length(q),a=atan(q.y,q.x); k=max(cr(d-R,w)*.0,cr(abs(sin(a*4.))*d,w*.9)*step(d,R)*step(R*.25,d)); k=max(k,cr(d-R*.98,w*.7)*.55); }
 else { float d=length(q); k=max(cr(d-R,w),clamp(w*.9+.5-d,0.,1.)*step(L,R)); k=max(k,cr(q.x,w)*step(q.y,-R)*step(-L,q.y)); } if(k*vC.a<.01)discard; o=vec4(vC.rgb,k*vC.a); }`;

// značka: natočená k zemi (shora) nebo ke čtenáři (z boku); velikost v metrech, na obrazovce v mezích
const VZ = HL + BARVA + /* glsl */`in vec3 position; in vec4 sa,sb; uniform vec3 uBlk; uniform sampler2D tH; out vec2 vQ; flat out vec3 vR; out vec4 vC;
float zem(vec2 p){ vec2 g=clamp((p-vec2(${X0}.,${Z0}.))*.5,vec2(0.),vec2(2239.,1407.)); ivec2 i=ivec2(g); vec2 f=g-vec2(i); return mix(mix(texelFetch(tH,i,0).r,texelFetch(tH,i+ivec2(1,0),0).r,f.x),mix(texelFetch(tH,i+ivec2(0,1),0).r,texelFetch(tH,i+ivec2(1,1),0).r,f.x),f.y); }
void main(){ gl_Position=vec4(2.,2.,2.,1.); vQ=vec2(0.); vR=vec3(0.); vC=vec4(0.); int q=int(sb.z+.5),l=q&255,j=(q>>8)&3; vec4 S=texelFetch(tVr,ivec2(l,0),0); if(S.x<.5||float(j)>uJist)return; vec3 G=sa.xyz*.01+uBlk; float D=distance(G,uKam); vec4 C=uVP*vec4(G,1.); if(C.w<.4)return; float mpp=C.w*uK,dal=texelFetch(tVr,ivec2(l,1),0).a,al=1.-smoothstep(dal*.7,dal,mpp); if(al<.02)return;
 float s=clamp(sb.x*.01/mpp,3.2,13.)*uDpr*.5+1.5,an=sb.w*1e-4; vec2 k=position.xy; k.x=k.x*2.-1.; vec4 E=uVP*vec4(G+vec3(sin(an),0.,-cos(an))*mpp*8.,1.); vec2 sm=E.xy/E.w-C.xy/C.w; sm*=uRes; sm=length(sm)>.01?normalize(sm):vec2(0.,1.); bool sme=sb.y>9.5&&sb.y<10.5; vec2 p=sme?vec2(sm.y,-sm.x)*k.x+sm*k.y:k; float po=min(.25+D*.0016*uPred,D*.3); vec4 Q=uVP*vec4(G+(uKam-G)*(po/D),1.); C.z=Q.z/Q.w*C.w; C.xy+=p*s*2./uRes*C.w; gl_Position=C; vQ=k*s; vR=vec3(sb.y,s-1.5,max(1.,S.y*uDpr)); vC=vec4(uBar>.5&&(q>>12&7)>0?znacena(q>>12&7):inkoust(l,j,-9.,D),al); }`;
const FZ = HL + /* glsl */`in vec2 vQ; flat in vec3 vR; in vec4 vC; out vec4 o; float cr(float d,float w){ return clamp(w*.5+.5-abs(d),0.,1.); } float pl(float d){ return clamp(.5-d,0.,1.); } float bx(vec2 p,vec2 b){ vec2 q=abs(p)-b; return max(q.x,q.y); } float us(vec2 p,vec2 a,vec2 b){ vec2 q=p-a,d=b-a; return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.)); }
void main(){ int t=int(vR.x+.5); float r=vR.y,w=vR.z,k=0.,f=1.; vec2 q=vQ; float d=length(q);
 if(t==0){ k=max(cr(d-r*.92,w),cr(q.y,w)*step(d,r*.9)); f=pl(d-r); } else if(t==1){ float b=bx(q,vec2(r*.8)); k=max(cr(b,w),cr((q.x-q.y)*.7071,w)*step(b,0.)); f=pl(b); }
 else if(t==2){ float a=abs(q.x)-abs(q.y)*1.2,b=max(a,abs(q.y)-r*.75); b=max(abs(q.y)-abs(q.x)*.85,abs(q.x)-r*.95); k=pl(b); f=k; } else if(t==3){ k=max(cr(d-r*.92,w),pl(d-r*.42)); f=pl(d-r); } else if(t==4){ float b=bx(q,vec2(r*.95,r*.6)); k=max(cr(b,w),max(cr(us(q,vec2(-r*.2,r*.45),vec2(r*.12,0.)),w*.9),cr(us(q,vec2(-r*.12,0.),vec2(r*.2,-r*.45)),w*.9))); f=pl(b); }
 else if(t==5){ k=max(cr(d-r*.5,w),max(cr(q.x,w)*step(r*.5,abs(q.y)),cr(q.y,w)*step(r*.5,abs(q.x)))*step(d,r)); f=pl(d-r*.5); } else if(t==6){ k=pl(d-r*.55); f=k; } else if(t==7){ float b=bx(q,vec2(r*.9)); k=max(cr(b,w),step(q.y,q.x)*pl(b)); f=pl(b); } else if(t==8){ k=max(cr(q.x+q.y,w*1.4),cr(q.x-q.y,w*1.4))*step(max(abs(q.x),abs(q.y)),r*.6); f=0.; }
 else if(t==9){ float b=max(-q.y-r*.55,abs(q.x)*.866+q.y*.5-r*.55); k=max(cr(b,w*1.2),pl(d-w*1.1)); f=pl(b); } else if(t==11||t==12){ float b=bx(q,vec2(r*.86)); k=max(cr(b,w),t==11?pl(max(abs(q.y)-r*.3,b)):pl(max(abs(q.x+q.y)*.7071-r*.28,b))); f=pl(b); } else { float a=max(abs(q.x)-q.y*.62,d-r); k=max(pl(d-r*.26),cr(a,w*.8)*step(0.,q.y)*.75); f=0.; }
 float a=max(k,f*.9)*vC.a; if(a<.02)discard; o=vec4(mix(uPap,vC.rgb,k/max(max(k,f*.9),1e-3)),a); }`;

const KVAD = () => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 0, 1, 0, 1, 1, 0]), 3)); g.setIndex([0, 1, 2, 2, 1, 3]); return g; };
/** Instance po blocích: poloha, velikosti a příznaky v osmi číslech uint16. */
class Bloky {
  constructor() { this.b = []; }
  pridej(x, y, z, a, b, c, q, u) {
    const i = Math.floor((x - X0) / BLOK), k = Math.floor((z - Z0) / BLOK); if (i < 0 || k < 0 || i >= NX || k >= 11) return; const B = this.b[k * NX + i] ??= { d: new Uint16Array(4096), n: 0, y0: 1e9, y1: -1e9, i, k }; if (B.n + 8 > B.d.length) { const d = new Uint16Array(B.d.length * 2); d.set(B.d); B.d = d; }
    const D = B.d; let m = B.n; D[m++] = (x - X0 - i * BLOK + OKRAJ) * 100 + .5; D[m++] = (y - Y0) * 100 + .5; D[m++] = (z - Z0 - k * BLOK + OKRAJ) * 100 + .5; D[m++] = a; D[m++] = b; D[m++] = c; D[m++] = q; D[m++] = u; B.n = m; if (y < B.y0) B.y0 = y; if (y + 30 > B.y1) B.y1 = y + 30;
  }
  hotovo(sc, M, dal, por) { const S = []; for (const B of this.b) { if (!B) continue; const g = KVAD(), ib = new THREE.InstancedInterleavedBuffer(B.d.slice(0, B.n), 8, 1); g.setAttribute('sa', new THREE.InterleavedBufferAttribute(ib, 4, 0)); g.setAttribute('sb', new THREE.InterleavedBufferAttribute(ib, 4, 4)); g.instanceCount = B.n / 8; ib.onUpload(function () { this.array = null; }); const m = sitBloku(g, M, B, dal, por); sc.add(m); S.push(m); } this.b = []; return S; }
}

export class Znaky {
  constructor(U, V, sc, vr, B) {
    Object.assign(this, { U, V, sc, vr, B }); const lat = (v, f) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: v, fragmentShader: f, uniforms: { ...U, uBlk: { value: new THREE.Vector3() } }, transparent: true, depthWrite: false, side: THREE.DoubleSide }); this.MT = lat(VT, FT); this.MZ = lat(VZ, FZ); this.site = []; this.S = new Bloky();
    for (const k of ['sx', 'sz', 'zx', 'zz', 'fx', 'fz']) soucet(B[k]);
  }
  /** Jednotlivá značka navíc (trasy, místa); vel v cm. */
  znacka(x, y, z, vel, tvar, vrstva, barva = 0) { this.S.pridej(x, y, z, 0, vel, tvar, vrstva | barva << 12, 0); }
  stromy() {
    const { B, V } = this, S = new Bloky(), l = this.vr.id.get('stro'), n = B.sx.length; for (let i = 0; i < n; i++) { const x = X0 + B.sx[i] * .1, z = Z0 + B.sz[i] * .1, k = B.sk[i]; S.pridej(x, V.at(x, z), z, B.sh[i] * 12.5, B.sr[i] * 5, k & 1, l | (k & 2 ? 0 : 2) << 8, 0); }
    this.site.push(...S.hotovo(this.sc, this.MT, this.vr.sez[l].dal, 5)); this.stromu = n; B.sx = B.sz = B.sh = B.sr = B.sk = null;
  }
  /** Znaky sítí, odhad průběhu vedení, měřické body, fotky. */
  site_(MG) {
    const { B, V, vr } = this, S = this.S, n = B.zx.length; for (let i = 0; i < n; i++) { const x = X0 + B.zx[i] * .1, z = Z0 + B.zz[i] * .1, t = B.zt[i]; S.pridej(x, V.at(x, z) + .05, z, 0, t === 1 || t === 2 ? 90 : 120, t, B.zl[i], 0); }
    const lb = vr.id.get('body'); for (const [x, z] of B.u.body) S.pridej(x, V.at(x, z) + .1, z, 0, 600, 9, lb, 0); const lf = vr.id.get('fota'); for (let i = 0; i < B.fx.length; i++) { const x = X0 + B.fx[i] * .1, z = Z0 + B.fz[i] * .1; S.pridej(x, V.at(x, z) + .2, z, 0, 420, 10, lf, B.fa[i] * 2 * Math.PI / 180 * 1e4); }
    const L = new Sberac(); for (let i = 0; i < B.ll.length; i++) { const l = B.ll[i], h = B.lh[i] * .1, xa = X0 + B.l0[i] * .1, za = Z0 + B.l1[i] * .1, xb = X0 + B.l2[i] * .1, zb = Z0 + B.l3[i] * .1, d = Math.hypot(xb - xa, zb - za), m = Math.max(1, Math.ceil(d / 7)); let a = xa, c = za, y = V.at(a, c) - h; for (let q = 1; q <= m; q++) { const e = xa + (xb - xa) * q / m, f = za + (zb - za) * q / m, w = V.at(e, f) - h; L.usecka(a, y, c, e, w, f, l, 3 | 4, (q - 1) * d / m * 10); a = e; c = f; y = w; } }
    this.site.push(...S.hotovo(this.sc, this.MZ, 6, 7), ...L.hotovo(this.sc, MG, 1, 4));
  }
}
