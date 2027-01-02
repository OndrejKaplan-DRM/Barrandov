// Holé koruny zblízka: tisíce tenkých proutků jako úsečky natočené ke kameře. Tenčí než bod obrazu se kreslí průhledně, ne přerušovaně, takže
// koruna má jemnou kresbu a z dálky přejde do závoje (dál než blízký okruh ji kreslí snímek z tools/gen2/vetve.py se stejným krytím).
import * as THREE from 'three';
import { mat, HGLSL } from './spolecne.js';
import { LIGHT } from './glsl.js';

const L_ = LIGHT.replace(/gl_FragCoord/g, 'vec4(1.)').replace(/dFd[xy]\(/g, 'nic(');      // osvětlení se počítá ve vrcholech, proutek je tenký
const VS = HGLSL + 'vec3 nic(vec3 v){ return v; }\n' + L_ + /* glsl */`in vec4 pa,pb; in vec4 iA,iB; uniform vec4 uVar[9]; uniform float uBare,uPx; uniform vec2 uPl; out vec3 vC; out vec3 vD;
vec3 valec(vec3 V){ float c=clamp(dot(V,uSun),-1.,1.),f=acos(c),d=.785*(sin(f)+(3.14159-f)*c)/3.14159; vec3 T=V-uSun*c; return normalize(uSun*d+T/max(length(T),.001)*sqrt(1.-d*d)); }
vec3 misto(vec3 p,float H,float sx,float gy){ vec3 z=p; p*=2.*H*vec3(1.); p.xz*=mix(.72,sx,smoothstep(.030,.12,length(p.xz)/H)); float ca=cos(iB.z),sa=sin(iB.z); p.xz=mat2(ca,sa,-sa,ca)*p.xz; float h=p.y/H,ph=iA.x*.13+iA.y*.17; p.xz+=uWind*.0042*H*h*h*(1.+.6*sin(uTime*1.25+ph)+.25*sin(uTime*2.9+ph*2.)+.18*sin(uTime*6.+p.x*3.+p.z*2.)); { float rv=length(p.xz),ky=sin(uTime*(1.45+.5*fract(ph))+ph+dot(z,vec3(11.,6.,9.)))*(.4+length(uWind))*.0052*max(rv-.05*H,0.); p+=vec3(-p.z/max(rv,.01),.8,p.x/max(rv,.01))*ky; } return vec3(iA.x,gy-.06,iA.y)+p; }
void main(){ gl_Position=vec4(2.,2.,2.,1.); vC=vec3(0); vD=vec3(0); if(iB.y>=.5||uBare<=iB.w||uSeason>3.5&&mod(fract(iB.x+.004),.4)>.05)return; int k=int(iB.x+.5); float H=iA.z,gy=hAt(iA.xy),sx=clamp(iA.w/(uVar[k].x*H),.72,1.75); vec3 A=misto(pa.xyz,H,sx,gy),B=misto(pb.xyz,H,sx,gy); if(iB.z>50.&&A.y-gy<min(2.15+.5*fract(iB.w*31.),H*.45))return;      /* vyvětvená koruna nad chodníkem */
 vec4 a=projectionMatrix*viewMatrix*vec4(A,1.),b=projectionMatrix*viewMatrix*vec4(B,1.); if(a.w<.06||b.w<.06)return; float asp=projectionMatrix[1][1]/projectionMatrix[0][0]; vec2 d=(b.xy/b.w-a.xy/a.w)*vec2(asp,1.); float l=length(d); d=l>1e-6?d/l:vec2(1.,0.); vec2 n=vec2(-d.y,d.x);
 float s=pb.w>0.?1.:-1.,w=pa.w*32768.*1e-5*H*uPl.x*uPx/a.w,r=max(w*.5,.5)+.5; a.xy+=n*s*r*2./uPl.y*vec2(1./asp,1.)*a.w; vD=vec3(s*r,r,min(w,1.));      // uPx = bodů na metr ve vzdálenosti 1 m, uPl.y = výška obrazu
 vec3 V=uCam-A; float ds=length(V); V/=ds; Mat m; float ao=abs(pb.w); m.a=vec3(.088,.075,.062)*mix(.78,1.22,fract(iB.w*7.77)); m.n=valec(V); m.r=1.; m.f0=.02; m.ao=mix(.45,1.,ao); m.em=vec3(0); m.sh=mix(.6,1.,ao); m.sss=0.; m.so=iA.w*.6; m.a=mix(m.a,vec3(.82,.85,.9),uSnow*.55); m.a*=1.-.25*uWet; vC=fog(lit(m,A,V,gy),A); gl_Position=a; }`;
const FS = /* glsl */`in vec3 vC; in vec3 vD; layout(location=0) out vec4 o; void main(){ float a=clamp(vD.y-abs(vD.x),0.,1.)*vD.z; if(a<.012)discard; o=vec4(min(vC,vec3(60.)),a); }`;

// náhodná čísla podle semínka
const los = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const nrm = v => { const l = Math.hypot(v[0], v[1], v[2]) || 1; v[0] /= l; v[1] /= l; v[2] /= l; return v; };
const kriz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

/** Úsečky jednoho druhu: karty listů z geometrie blízkého stromu dávají místo a směr proutků. jemne = počet postranních prutů. */
function usecky(p4, nl, m, plocha, delka, vzhuru, jemne, semeno) {
  const r = los(semeno), g = () => (r() + r() + r() - 1.5) * 1.6, S = [], c0 = [0, 0, 0], Z = [];
  for (let i = nl; i + 3 < p4.length / 4; i += 4) { const v = j => [p4[(i + j) * 4], p4[(i + j) * 4 + 1], p4[(i + j) * 4 + 2]], q = [0, 1, 2, 3].map(v), c = [0, 1, 2].map(d => (q[0][d] + q[1][d] + q[2][d] + q[3][d]) / 4), b = [0, 1, 2].map(d => c[d] + ((q[1][d] + q[2][d]) / 2 - c[d]) / m), t = [0, 1, 2].map(d => c[d] - (q[1][d] + q[2][d]) / 2); Z.push([b, nrm(t), p4[i * 4 + 3]]); for (let d = 0; d < 3; d++) c0[d] += b[d]; }
  c0.forEach((v, d) => { c0[d] = v / Z.length; }); let su = 0;
  const cara = (a, b, w, ao) => { S.push([a, b, w, ao]); su += Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) * 2 * w; };
  for (const [b, d, ao] of Z) {
    const ven = nrm([b[0] - c0[0], (b[1] - c0[1]) * .5, b[2] - c0[2]]); let t = nrm([0, 1, 2].map(i => d[i] * .5 + ven[i] * .35 + (i === 1 ? vzhuru : 0) + g() * .22)); const l = delka / 2 * (.65 + .65 * r()), osa = [b], sm = [], A = Math.min(1, ao * .5); let p = b;
    for (let i = 0; i < 3; i++) { const q = p.map((v, j) => v + t[j] * l / 3); sm.push(t); t = nrm(t.map((v, j) => v + (j === 1 ? .16 : 0) + g() * .13)); osa.push(q); p = q; }
    if (jemne > 3) for (let i = 0; i < 3; i++) cara(osa[i], osa[i + 1], [2.6, 1.7, 1][i], A); else cara(osa[0], osa[3], 1.8, A);
    const v0 = nrm(kriz(sm[0], [g(), g(), g()]));
    for (let i = 0; i < jemne; i++) { const f = (.10 + .87 / jemne * i + .05 * r()) * 3, j = Math.min(2, f | 0), u = f - j, s0 = osa[j].map((v, q) => v + (osa[j + 1][q] - v) * u), o = sm[j], fi = i * 2.4 + g() * .35, vb = nrm(kriz(o, v0)), vc = kriz(o, vb), bok = [0, 1, 2].map(q => vb[q] * Math.cos(fi) + vc[q] * Math.sin(fi)), sv = nrm([0, 1, 2].map(q => o[q] * .78 + bok[q] * .66 + (q === 1 ? .2 : 0))), ls = l * ((1 - f / 3) * .5 + .16) * (.75 + .5 * r()); cara(s0, s0.map((v, q) => v + sv[q] * ls), .55, A); if (jemne > 3) { const z = s0.map((v, q) => v + sv[q] * ls * .45), w = nrm([0, 1, 2].map(q => sv[q] * .8 + bok[q] * .3 + v0[q] * (i & 1 ? .6 : -.6))); cara(z, z.map((v, q) => v + w[q] * ls * .42), .36, A); } }
  }
  const k = plocha / su, n = S.length, a = new Int16Array(n * 16), e = new Int16Array(n * 16), I = new Uint32Array(n * 6), f = v => Math.max(-32767, Math.min(32767, Math.round(v * 32767)));
  S.forEach(([p, q, w, ao], i) => { for (let j = 0; j < 4; j++) { const o = (i * 4 + j) * 4, [x, y] = j < 2 ? [p, q] : [q, p], s = (j === 0 || j === 3) ? 1 : -1; for (let d = 0; d < 3; d++) { a[o + d] = f(x[d]); e[o + d] = f(y[d]); } a[o + 3] = Math.max(1, Math.min(32767, Math.round(w * k * 1e5 * (j < 2 ? 1 : .72)))); e[o + 3] = f(Math.max(.02, ao)) * s; } I.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 1, i * 4 + 3, i * 4 + 2], i * 6); });
  return { a, e, I };
}
const DELKA = [[.085, .30], [.090, .22], [.080, .34], [.110, .30], [.085, .55], [.110, .26]];      // délka osy (výška stromu = 1) a sklon vzhůru, stejně jako vetve.py

export class Proutky {
  /** lod[úroveň][druh] = dávky blízkých stromů z veg.js; meta = strom.json (pl = plocha proutků, m = zvětšení karet v úrovni 0) */
  constructor(B, lod, meta, vu) {
    this.B = B; this.L = []; this.u = { ...vu, uPx: { value: 900 }, uPl: { value: new THREE.Vector2(1, 1080) } };
    this.m = mat(B.U, VS, '', this.u, { p: { transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } }); this.m.fragmentShader = 'precision highp float;\n' + FS;
    this.zdroj = { lod, meta };
  }
  /** Geometrie se staví až v bezlistém období, v létě nic nestojí. */
  postav() {
    const { lod, meta } = this.zdroj; for (let l = 0; l < 2; l++) for (let k = 0; k < 6; k++) { const s = lod[l][k], z = lod[0][k].g.getAttribute('pos4').array; let nl = 0; while (nl < z.length / 4 && z[nl * 4 + 3] === 0) nl++; const u = usecky(z, nl, meta[k].m, meta[k].pl, ...DELKA[k], l ? 1 : 5, 91 + k), g = new THREE.InstancedBufferGeometry(); g.setAttribute('pa', new THREE.BufferAttribute(u.a, 4, true)); g.setAttribute('pb', new THREE.BufferAttribute(u.e, 4, true)); g.setAttribute('position', g.getAttribute('pa')); g.setIndex(new THREE.BufferAttribute(u.I, 1)); g.setAttribute('iA', s.a); g.setAttribute('iB', s.c); g.instanceCount = 0; const me = new THREE.Mesh(g, this.m); me.frustumCulled = false; me.renderOrder = 56; me.visible = false; this.B.world.scene.add(me); this.L.push({ s, me, g, n: u.I.length / 3 }); }
  }
  update(cam, hole) {
    if (hole > 0 && !this.L.length) this.postav(); const h = this.B.post.h || 1080; this.u.uPx.value = h / (2 * Math.tan(cam.fov * Math.PI / 360)); this.u.uPl.value.y = h;
    for (const o of this.L) { o.g.instanceCount = o.s.n; o.me.visible = hole > 0 && o.s.n > 0; }
  }
}
