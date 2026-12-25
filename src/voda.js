// Vodní hladiny: řeka, rybníky, potoky, kanál a kašna na Trnkově náměstí, zahradní bazény. Odraz (rovinné zrcadlo nebo obloha), průhled na dno se světelnou sítí (kaustika), vlnky, třpyt slunce
import * as THREE from 'three';
import { mat } from './spolecne.js';
import { VZOR } from './povrch.js';
import { Zrcadlo } from './zrcadlo.js';
import * as A from './assets.js';

const REKA = 0, RYBNIK = 1, POTOK = 2, BAZEN = 3, KANAL = 4, HLOUBKA = [6, 1.6, .28, 1.35, .34];
const FS = VZOR + /* glsl */`in vec3 vP; in vec2 vD; uniform sampler2D tZr; uniform mat4 uZrM; uniform vec4 uZr;
vec2 gr(vec2 p){ float e=.05,a=fbm(p); return vec2(fbm(p+vec2(e,0))-a,fbm(p+vec2(0,e))-a)/e; }
// drobné vlnky mělké vody jako součet sinusovek: sklon (xy) i zakřivení (Hessova matice) vyjdou přesně, bez vzorkování navíc
void vlnky(vec2 p,int druh,out vec2 g,out vec3 H){ float a=druh==3?1.1:druh==2?2.4:3.2,l=druh==3?.86:.32; g=vec2(0); H=vec3(0); p+=.55*vec2(vn(p*.9+uTime*.11),vn(p*.9+17.-uTime*.09)); for(int i=0;i<7;i++){ float t=float(i)*2.39996+.7,k=6.2832/(l*pow(.80,float(i))),f=dot(p,vec2(cos(t),sin(t)))*k+uTime*sqrt(9.81*k)*.55+float(i)*1.7; vec2 d=vec2(cos(t),sin(t)); float b=a/(k*k); g+=d*k*b*cos(f); float s=-b*k*k*sin(f); H+=s*vec3(d.x*d.x,d.y*d.y,d.x*d.y); } }
// kaustika: vlnka láme světlo jako čočka; jas dna = poměr plochy svazku před lomem a na dně (převrácený determinant), pro každou barvu trochu jiný lom
vec3 kaustika(vec2 p,float h,int druh){ if(uEfB.z<.5)return vec3(1.); vec2 g; vec3 H; vlnky(p,druh,g,H); vec3 c=h*vec3(.244,.250,.257); vec3 D=(1.+c*H.x)*(1.+c*H.y)-c*c*H.z*H.z; return min(1./max(abs(D),vec3(.13)),vec3(6.)); }
void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; int druh=int(vD.x+.5); float h=vD.y,melka=druh>1?1.:0.; vec3 L=uSun; float w=length(uWind); vec2 dr=normalize(uWind+1e-3); vec2 g; vec3 H_;
 if(melka<.5){ float k=1./(1.+d*.006); g=gr(vP.xz*.42-dr*uTime*.35)*.16+gr(vP.xz*1.7+dr.yx*uTime*.5)*.10*k; g*=(druh==1?.45:1.)*(.25+w*.07); } else { vlnky(vP.xz,druh,g,H_); g*=1./(1.+d*.03); if(druh==2)g+=gr(vec2(vP.x*2.1,vP.z*2.1)-uTime*.6)*.05; }
 vec3 N=normalize(vec3(-g.x,1.,-g.y)); float nv=clamp(dot(N,V),.02,1.),F=.02+.98*pow(1.-nv,5.); vec3 R=reflect(-V,N); R.y=abs(R.y)+.01; vec3 e=skyLut(normalize(R)); float zr=0.;
 if(uZr.y>.5&&abs(vP.y-uZr.x)<.35){ vec4 q=uZrM*vec4(vP.x,uZr.x,vP.z,1.); vec2 u=q.xy/q.w-N.xz*(.045+.5/(d+4.))*vec2(1.,1.6); vec2 k=smoothstep(vec2(-.02),vec2(.03),u)*smoothstep(vec2(-.02),vec2(.03),1.-u); zr=k.x*k.y; vec2 px=1./vec2(textureSize(tZr,0)); u=clamp(u,.002,.998); vec3 z=textureLod(tZr,u,0.).rgb*.4+(textureLod(tZr,u+px*vec2(1.3,.6),0.).rgb+textureLod(tZr,u-px*vec2(1.3,.6),0.).rgb+textureLod(tZr,u+px*vec2(-.6,1.3),0.).rgb+textureLod(tZr,u-px*vec2(-.6,1.3),0.).rgb)*.15; e=mix(e,min(z,vec3(30.)),zr); }
 float sh=shadow(vP,vec3(0,1,0),max(L.y,.05)); vec3 up=amb(vec3(0,1,0)),slun=uSunCol*max(L.y,0.)*sh,c;
 vec3 hlt=druh==3?vec3(.42,.075,.030):druh==4?vec3(.55,.20,.16):druh==2?vec3(1.5,1.05,1.7):druh==1?vec3(2.6,1.9,2.9):vec3(2.4,1.7,2.0),roz=druh==3?vec3(.02,.16,.20):druh==4?vec3(.10,.15,.12):druh==1?vec3(.050,.062,.030):vec3(.052,.060,.040);      // pohlcení na metr a barva rozptylu
 if(druh>=2){ // průhled na dno: lomený pohled dolů, slunce lomené do vody, stěna bazénu u kraje
  vec3 Vr=refract(-V,N,.752),Lr=refract(-L,vec3(0,1,0),.752); vec2 p=vP.xz+Vr.xz/max(-Vr.y,.2)*h; float dl=h/max(-Vr.y,.2),ds=h/max(-Lr.y,.3); vec2 gx=dFdx(vP.xz),gy=dFdy(vP.xz); vec3 a;
  if(druh==3){ vec2 q=p/.30,f=abs(fract(q)-.5),wv=fwidth(vP.xz)/.30; float s=1.-smoothstep(.0,.03+wv.x+wv.y,.5-max(f.x,f.y)); a=vec3(.30,.60,.66)*(.93+.14*h21(floor(q)+.5)); a=mix(a,a*.72,s*(1.-smoothstep(.1,.5,wv.x+wv.y))); }
  else if(druh==4)a=vec3(.40,.375,.33)*pB(p,12.,1.9,gx,gy); else { a=mix(vec3(.150,.128,.092),vec3(.105,.115,.055),smoothstep(.4,.7,vn(p*.7)))*pB(p,6.,1.3,gx,gy); }
  vec3 k=kaustika(p-Lr.xz/max(-Lr.y,.3)*h,h,druh); c=a/PI*(slun*k*exp(-hlt*ds)+up*exp(-hlt*h*.8)*.85)*exp(-hlt*dl)+roz*(1.-exp(-hlt*(dl+ds)*.55))*(up+slun*.8)/PI*.9; c*=1.-F; }
 else c=roz*(up+slun)*.62*(1.-F);
 vec3 H=normalize(V+L); float s=pow(max(dot(N,H),0.),druh>1?900.:420.)*18.*step(.0,L.y)*mix(.15,1.,sh); c+=e*F+min(uSunCol*s*F*2.,vec3(8.));
 if(uLampK>0.)c+=lampL(vP,vec3(0,1,0),vP.y)*F*.35;
 if(uSnow>.75)c=mix(c,vec3(.55,.58,.62)*(up/PI+uSunCol*.1),smoothstep(.75,1.,uSnow)*.35*smoothstep(.35,.6,fbm(vP.xz*.03))); fin(c,vP,0.); }`;

/** Hledání hladiny pod bodem: (x, z) → { y, druh, h = největší hloubka, kraj = vzdálenost ke břehu do 12 m } nebo null. */
function hladina(P, T, I) {
  const S = 24, G = new Map(), H = new Map(), k = (i, j) => (i + 2048) * 4096 + j + 2048; for (let t = 0; t < I.length; t += 3) { const X = [0, 1, 2].map(i => P[I[t + i] * 3]), Z = [0, 1, 2].map(i => P[I[t + i] * 3 + 2]); for (let i = Math.floor(Math.min(...X) / S); i <= Math.floor(Math.max(...X) / S); i++) for (let j = Math.floor(Math.min(...Z) / S); j <= Math.floor(Math.max(...Z) / S); j++) { const q = k(i, j), a = G.get(q); a ? a.push(t) : G.set(q, [t]); } for (const [a, b] of [[0, 1], [1, 2], [2, 0]]) { const u = I[t + a], v = I[t + b], q = u < v ? u * 1e6 + v : v * 1e6 + u; H.set(q, (H.get(q) || 0) + 1); } }
  const kraje = new Map(); for (const [q, n] of H) { if (n > 1) continue; const u = Math.floor(q / 1e6), v = q % 1e6, e = [P[u * 3], P[u * 3 + 2], P[v * 3], P[v * 3 + 2]]; for (let i = Math.floor((Math.min(e[0], e[2]) - 12) / S); i <= Math.floor((Math.max(e[0], e[2]) + 12) / S); i++) for (let j = Math.floor((Math.min(e[1], e[3]) - 12) / S); j <= Math.floor((Math.max(e[1], e[3]) + 12) / S); j++) { const c = k(i, j), a = kraje.get(c); a ? a.push(e) : kraje.set(c, [e]); } }
  return (x, z) => {
    const c = k(Math.floor(x / S), Math.floor(z / S)); for (const t of G.get(c) || []) {
      const [a, b, d] = [I[t] * 3, I[t + 1] * 3, I[t + 2] * 3], D = (P[b] - P[a]) * (P[d + 2] - P[a + 2]) - (P[d] - P[a]) * (P[b + 2] - P[a + 2]), e = ((x - P[a]) * (P[d + 2] - P[a + 2]) - (P[d] - P[a]) * (z - P[a + 2])) / D, f = ((P[b] - P[a]) * (z - P[a + 2]) - (x - P[a]) * (P[b + 2] - P[a + 2])) / D; if (!(e >= 0 && f >= 0 && e + f <= 1)) continue;
      let m = 144; for (const [ax, az, bx, bz] of kraje.get(c) || []) { const ux = bx - ax, uz = bz - az, s = Math.max(0, Math.min(1, ((x - ax) * ux + (z - az) * uz) / (ux * ux + uz * uz || 1))); m = Math.min(m, (x - ax - ux * s) ** 2 + (z - az - uz * s) ** 2); } return { y: P[a + 1] + e * (P[b + 1] - P[a + 1]) + f * (P[d + 1] - P[a + 1]), druh: T[I[t] * 2], h: T[I[t] * 2 + 1], kraj: Math.sqrt(m) };
    } return null;
  };
}
export async function voda(B) {
  const D = await A.json('voda.json'), P = [], T = [], I = [], V = []; let ys = 0;
  const pridej = (c, h, Y, y, druh) => {
    const vse = [c, ...h].flat(), o = P.length / 3, box = new THREE.Box3(), v = new THREE.Vector3(), Ys = vse.map((p, i) => Y ? Y[i] ?? y : y); vse.forEach((p, i) => { P.push(p.x, Ys[i], -p.y); T.push(druh, HLOUBKA[druh]); box.expandByPoint(v.set(p.x, Ys[i], -p.y)); });
    for (const f of THREE.ShapeUtils.triangulateShape(c, h)) I.push(o + f[0], o + f[1], o + f[2]); ys = Ys.reduce((a, b) => a + b, 0) / Ys.length; V.push({ box, y: ys, A: Math.abs(THREE.ShapeUtils.area(c)), druh });
  };
  for (const w of D) {
    const c = w.p.map(p => new THREE.Vector2(p[0], p[1])), h = (w.h || []).filter(r => r.length > 3).map(r => r.map(p => new THREE.Vector2(p[0], p[1]))), Y = w.Y && w.Y.slice(); if (THREE.ShapeUtils.isClockWise(c)) { c.reverse(); Y?.reverse(); } h.forEach(r => { if (!THREE.ShapeUtils.isClockWise(r)) r.reverse(); });
    const namesti = w.y > 23 && w.p[0][0] > -660 && w.p[0][0] < -630 && w.p[0][1] < -285 && w.p[0][1] > -320; pridej(c, h, Y, w.y + (w.p.length > 100 || w.y < -112 ? .85 : .12), namesti ? KANAL : w.y < -111 ? REKA : Y ? POTOK : RYBNIK);      // potok klesá, má výšku v každém bodě břehu
  }
  for (const b of B.props.hladiny || []) { const c = [], s = Math.sin(b.a), k = Math.cos(b.a), bod = (x, z) => c.push(new THREE.Vector2(b.x + k * x + s * z, -(b.z - s * x + k * z))); if (b.kr) for (let i = 0; i < 28; i++) bod(Math.cos(i / 14 * Math.PI) * b.w / 2, Math.sin(i / 14 * Math.PI) * b.w / 2); else for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) bod(i * b.w / 2, j * b.d / 2); if (THREE.ShapeUtils.isClockWise(c)) c.reverse(); pridej(c, [], null, b.y, BAZEN); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('dn', new THREE.BufferAttribute(new Float32Array(T), 2)); g.setIndex(I);
  B.hladina = hladina(P, T, I);
  { const M = new Map(); for (let i = 0; i < P.length / 3; i++) if (T[i * 2] === POTOK) M.set(Math.floor(P[i * 3] / 4) * 9000 + Math.floor(P[i * 3 + 2] / 4), [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]); B.potoky = [...M.values()]; }     // body po 4 m: odkud je slyšet bublání
  const Z = B.zrcadlo = new Zrcadlo(B, V), t = B.world.pov.T, m = new THREE.Mesh(g, mat(B.U, 'in vec2 dn; out vec3 vP; out vec2 vD; void main(){ vP=position; vD=dn; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }', FS, { ...Z.u, tPB: t.tPB, tPN: t.tPN }, { defines: { SHQ: 1 }, p: { side: THREE.DoubleSide } })); m.frustumCulled = false; m.renderOrder = 9; m.name = 'voda'; B.world.scene.add(m); return m;
}
