// Stavby ze zaměření: mosty, lávky, tunely, stanice, zdi, ploty, zábradlí a koleje; druh povrchu je ve vrcholu
import { bloky, obal, pevna, slij, vyrez } from './slij.js';
import * as THREE from 'three';
import * as A from './assets.js';
import { mat, HGLSL, WX } from './spolecne.js';
import { VZOR, BUNKA } from './povrch.js';

const V = HGLSL + /* glsl */`in vec2 uf; in vec4 nk; in vec4 bar; out vec3 vP; out vec3 vN; out vec2 vF; flat out float vK; out vec3 vC; out float vG; out float vO;
void main(){ vec4 w=modelMatrix*vec4(position.xyz,1.); vN=nk.xyz; vK=floor(nk.w*127.+.5); vF=uf*327.675; vC=bar.rgb*bar.rgb*(bar.rgb*.305+.695); vO=bar.a;
 if(vK>21.5){ float r=vF.y*.001,m=max(r,1.1*(viewMatrix*w).z/(-projectionMatrix[1][1]*uVyp)); w.xyz+=vN*(m-r); vO=r/m; } // drát: aspoň bod široký, o to průhlednější
 vP=w.xyz; vG=hAt(vP.xz); gl_Position=projectionMatrix*viewMatrix*w; }`;
// druhy podle tools/gen2/stavitel.py: 0 hladká, 1 beton, 2 kov, 3 dřevo, 4 sklo, 5 cihla, 6 kámen, 7 pletivo, 8 tyče, 9 lamely, 10 panel, 11 štěrk, 12 asfalt, 13 dlažba, 14 svítidlo, 15 tahokov, 16 plexi, 17 kostky, 18 děrovaná stojina, 19 parketová dlažba, 20 trapézový plech, 21 omítka
const F = VZOR + WX + /* glsl */`in vec3 vP; in vec3 vN; in vec2 vF; flat in float vK; in vec3 vC; in float vG; in float vO;
void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; vec3 N=normalize(vN); if(dot(N,V)<0.)N=-N; vec2 gx=dFdx(vF),gy=dFdy(vF),fw=abs(gx)+abs(gy)+1e-5; int k=int(vK+.5); float kn=smoothstep(50.,8.,d); Mat m; m.n=N; m.a=vC; m.r=.6; m.f0=.04; m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=0.; float ho=vP.y-vG; m.ao=mix(textureLod(tAO,heroUv(vP),0.).r*.9+.1,1.,clamp(ho/12.,0.,1.)); if(vO<.99)m.ao=min(m.ao,vO);
#ifdef PRU
 float al=1.;
 if(k==4||k==16){ vec3 R=reflect(-V,N); float Fr=.04+.96*pow(clamp(1.-dot(V,N),0.,1.),5.); vec3 e=skyLut(normalize(vec3(R.x,abs(R.y)+.02,R.z)))*mix(.35,1.,smoothstep(-.1,.3,R.y)); float tu=uTuN>.5?tunel(vP):1.; vec3 H=normalize(V+uSun); float s=pow(max(dot(N,H),0.),600.)*6.; float nl=abs(dot(N,uSun)); vec3 dif=(amb(N)/PI*.5+uSunCol*nl*.10*shadow(vP,N,max(nl,.1)))*vC*tu; float t=k==4?.10:.34; vec3 c=e*Fr*tu+uSunCol*min(s*Fr,1.5)*tu+dif*t*1.8; oCol=vec4(min(fog(c,vP),vec3(60.)),clamp(Fr+t+.10*smoothstep(.5,.9,fbm(vF*.7)),0.,.92)); return; }
 if(k==7){ vec2 q=vec2(vF.x+vF.y,vF.x-vF.y)/.0707,g=abs(fract(q)-.5),w=vec2(fw.x+fw.y)/.0707; float t=.032; vec2 c=1.-smoothstep(t-w*.5,t+w*.5,.5-g); al=max(c.x,c.y); al=mix(al,.13,smoothstep(.5,1.6,w.x)); m.r=.5; m.f0=.12; }
 else if(k==8){ float w=fw.x/.12,g=abs(fract(vF.x/.12)-.5); al=1.-smoothstep(.09-w*.5,.09+w*.5,g); al=mix(al,.18,smoothstep(.5,1.6,w)); float wy=fw.y; al=max(al,1.-smoothstep(.022,.022+wy,vF.y)); al=max(al,1.-smoothstep(.02,.02+wy,abs(vF.y-.98))); m.r=.45; m.f0=.12; }
 else if(k==15){ vec2 q=vF/.045; q.x+=step(1.,mod(q.y,2.))*.5; float w=(fw.x+fw.y)/.045,g=length(fract(q)-.5); al=mix(smoothstep(.34-w*.5,.34+w*.5,g),.64,smoothstep(.5,1.4,w)); m.r=.42; m.f0=.2; }
 else if(k==18){ vec2 q=vec2((fract(vF.x/.72)-.5)*.72,vF.y-.20); float w=fw.x+fw.y; al=smoothstep(.085-w*.5,.085+w*.5,length(q)); al=mix(al,.90,smoothstep(.12,.4,w)); m.r=.42; m.f0=.14; }
 else if(k==22){ al=pow(vO,.8); m.r=.55; m.f0=.05; m.ao=1.; }
 if(al<.02)discard; vec3 c=lit(m,vP,V,vG); oCol=vec4(min(fog(c,vP),vec3(60.)),al);
#else
 float rf=0.; vec3 T=abs(N.y)>.98?vec3(1,0,0):normalize(vec3(N.z,0.,-N.x)),B=cross(N,T); vec2 nn=vec2(0); vec3 b=vec3(1); float l=23.,s=2.,kb=0.,kk=0.;
 if(k==1){ l=12.;s=2.7;kb=.7;kk=.5;m.r=.88; } else if(k==5){ l=18.;s=1.9;kb=1.;kk=.9;m.r=.9; } else if(k==6){ l=5.;s=2.6;kb=1.;kk=1.1;m.r=.9; } else if(k==11){ l=6.;s=2.;kb=1.;kk=1.;m.r=.93; } else if(k==12){ l=1.;s=4.04;kb=.6;kk=.5;m.r=.86; m.a*=.86+.28*fbm(vP.xz*.07); } else if(k==13){ l=23.;s=2.;kb=.8;kk=.5;m.r=.88; } else if(k==17){ l=5.;s=2.;kb=1.;kk=1.;m.r=.8; } else if(k==19){ l=3.;s=2.4;kb=1.;kk=.9;m.r=.86; } else if(k==20){ l=13.;s=2.;kb=.3;kk=.2;m.r=.6; } else if(k==10){ l=13.;s=2.;kb=.25;kk=.15;m.r=.5; } else if(k==21){ l=13.;s=1.2;kb=.5;kk=.4;m.r=.93; } else if(k==0||k==2){ l=13.;s=1.3;kb=.12;kk=.05; }
 if(kb>0.){ bool vod=k==11||k==12||k==13; vec2 u=vod?vP.xz:vF; vec2 x=vod?dFdx(vP.xz):gx,y=vod?dFdy(vP.xz):gy; b=pB(u,l,s,x,y); nn=pN(u,l,s,x,y); }
 m.a*=mix(vec3(1.),b,kb*mix(1.,.5,smoothstep(40.,160.,d)));
 if(k==1||k==10||k==6||k==21){ float st=smoothstep(.45,.9,fbm(vec2(vF.x*1.3+floor(vP.x*.02)*7.,vF.y*.12+3.)))*(1.-abs(N.y)); m.a*=1.-.22*st*(k==10?.5:1.); m.a*=.90+.2*fbm(vF*.35); m.a*=mix(.74,1.,smoothstep(-.1,.7,ho+fbm(vP.xz*.8)*.3)); }
 if(k==1&&abs(N.y)<.5){ float w=fw.x,j=abs(fract(vF.x/2.5+.5)-.5)*2.5; m.a*=mix(1.,.62,(1.-smoothstep(.008,.008+w,j))*smoothstep(.12,.02,w)); }
 if(k==2){ m.r=.42; m.f0=.16; m.a*=.93+.14*fbm(vP.xz*2.+vP.y); float rz=smoothstep(.70,.84,fbm(vec2(vF.x*3.,vF.y*9.)+vP.xz)); m.a=mix(m.a,vec3(.16,.075,.035),rz*.35); }
 if(k==3){ float x=vF.x/.14,i=floor(x),f=abs(fract(x)-.5)*.14,w=fw.x; float gr=fbm(vec2(x*2.3+i*17.,vF.y*.7+i*3.))*.6+fbm(vec2(x*9.,vF.y*2.+i))*.4; m.a*=(.72+.5*gr)*(.85+.3*h11(i*1.7)); m.a*=mix(1.,.35,smoothstep(.062,.066+w,f)*smoothstep(.10,.02,w)); m.r=.82; }
 if(k==9){ float y=vF.y/.5,f=abs(fract(y)-.5)*2.,w=fw.y*4.; m.a*=mix(1.,.55,smoothstep(.86-w,.94,f)*smoothstep(.6,.2,fw.y)); vec2 r=fract(vF/vec2(.10,.5)); m.a*=mix(1.,.86+.2*step(.5,r.x),smoothstep(.12,.03,fw.x)); float p=abs(fract(vF.x/4.+.5)-.5)*4.; m.a*=mix(1.,.6,(1.-smoothstep(.06,.06+fw.x,p))*smoothstep(1.,.2,fw.x)); m.r=.9; }
 if(k==20){ float x=fract(vF.x/.28),w=fw.x/.28; float pr=smoothstep(.0,.12,x)-smoothstep(.42,.54,x); m.a*=mix(mix(.62,1.08,pr),.88,smoothstep(.3,.9,w)); float hr=(1.-smoothstep(.0,.12,abs(x-.06)))-(1.-smoothstep(.0,.12,abs(x-.48))); m.n=normalize(N+T*hr*.7*(1.-smoothstep(.2,.7,w))); m.a*=.85+.25*fbm(vec2(vF.x*.4,vF.y*.7)); }
 if(k==14){ m.em=vC*max(.075*uExp*uLampK,uTuN>.5?1.5*smoothstep(.02,.35,1.-tunel(vP)):0.); m.a=vec3(.8); m.r=.3; }
 if(k==0){ m.r=.62; }
 m.n=normalize((k==20?m.n:N)+(T*nn.x+B*nn.y)*kk*kn); m.ao*=mix(1.,clamp(dot(b,vec3(.33))*.5+.55,.6,1.),kb*kn);
 wx(m,vP,k==12||k==13||k==1||k==19?.9:.5,k==12?1.:0.,smoothstep(.985,.9995,N.y),rf); if(uTuN>.5){ float tu=tunel(vP); rf*=tu; if(uSnow>0.||uWet>0.){ m.a=mix(vC*mix(vec3(1.),b,kb),m.a,step(.98,tu)); } } fin(lit(m,vP,V,vG),vP,rf*.6);
#endif
}`;
const SM = 'void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position.xyz,1.);}';

export function rozbal(u8) {
  const v = new DataView(u8.buffer, u8.byteOffset), n = v.getUint32(0, true), t = v.getUint32(4, true), to = v.getUint32(8, true); let p = 12; const P = new Uint16Array(n * 4), Q = new Uint16Array(n * 2), N = new Int8Array(n * 4), C = new Uint8Array(n * 4);
  for (let k = 0; k < 5; k++) { let a = 0; for (let i = 0; i < n; i++) { const d = u8[p + i] | u8[p + n + i] << 8; a = (a + ((d >> 1) ^ -(d & 1))) & 65535; k < 3 ? P[i * 4 + k] = a : Q[i * 2 + k - 3] = a; } p += 2 * n; }
  for (let k = 0; k < 8; k++) { let a = 0; for (let i = 0; i < n; i++) { a = (a + u8[p + i]) & 255; k < 4 ? N[i * 4 + k] = a << 24 >> 24 : C[i * 4 + k - 4] = a; } p += n; }
  const I = n > 65535 ? new Uint32Array(t * 3) : new Uint16Array(t * 3); let hw = 0; const m = t * 3; for (let i = 0; i < m; i++) { const d = u8[p + i] | u8[p + m + i] << 8 | u8[p + 2 * m + i] << 16; I[i] = hw - d; if (d === 0) hw++; }
  return { P, Q, N, C, I, n, t, to };
}
function geom(g, od, po, box) {
  const b = new THREE.BufferGeometry(); b.setAttribute('position', g.aP ??= new THREE.BufferAttribute(g.P, 4)); b.setAttribute('uf', g.aQ ??= new THREE.BufferAttribute(g.Q, 2, true)); b.setAttribute('nk', g.aN ??= new THREE.BufferAttribute(g.N, 4, true)); b.setAttribute('bar', g.aC ??= new THREE.BufferAttribute(g.C, 4, true)); b.setIndex(g.aI ??= new THREE.BufferAttribute(g.I, 1)); b.setDrawRange(od * 3, (po - od) * 3); b.boundingSphere = box; return b;
}
export class Stavby {
  constructor(W) { this.W = W; this.q = W.q; this.U = W.U; this.bunky = []; this.bl = new Map(); this.nacita = 0; this.dal = W.q.near * 1.6 + 120; }
  async load() {
    const [j, pr] = await Promise.all([A.json('stavby.json'), A.bin('prazce.bin')]); this.j = j; const T = this.W.pov.T, tp = { tPB: T.tPB, tPN: T.tPN }; const o = { SHQ: this.q.shq };
    this.m = mat(this.U, V, F, tp, { defines: o, p: { side: THREE.DoubleSide } }); this.mp = mat(this.U, V, F, tp, { defines: { ...o, PRU: 1 }, p: { side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } }); this.sm = new THREE.ShaderMaterial({ vertexShader: SM, fragmentShader: 'void main(){gl_FragColor=vec4(1.);}', side: THREE.DoubleSide });
    for (const [bl, i, k, x0, y0, z0, x1, y1, z1, t] of j.bunky) { const box = new THREE.Box3(new THREE.Vector3(x0, y0, z0), new THREE.Vector3(x1, y1, z1)); this.bunky.push({ bl, i, j: k, box, t, x: i * BUNKA, z: k * BUNKA }); }
    const U = this.U; j.tunely.slice(0, 2).forEach((t, i) => { U.uTuA.value[i].set(t[0], t[1], t[2], t[3]); U.uTuB.value[i].set(t[4], t[5], t[6], t[7]); }); U.uTuN.value = Math.min(2, j.tunely.length);
    this.prazce(new Float32Array(pr)); this.cedule(j.cedule); this.hrube(); return this;
  }
  vyrob(c, u8) {
    const g = rozbal(u8), s = new THREE.Sphere(), M = new THREE.Matrix4().makeScale(1 / 200, 1 / 200, 1 / 200).setPosition(c.x - 100, -163.84, c.z - 100); c.box.getBoundingSphere(s); s.center.set((s.center.x - c.x + 100) * 200, (s.center.y + 163.84) * 200, (s.center.z - c.z + 100) * 200); s.radius *= 200; c.o = []; g.aP = null;
    const pr = (a, b, m, ro) => { if (b <= a) return; const e = new THREE.Mesh(geom(g, a, b, s), m); e.matrixAutoUpdate = false; e.matrix.copy(M); e.matrixWorld.copy(M); e.frustumCulled = false; e.renderOrder = ro; this.W.scene.add(e); c.o.push(e); return e; };
    const e = pr(0, g.to, this.m, 4); pr(g.to, g.t, this.mp, 60); if (e && this.sh) { const q = new THREE.Mesh(e.geometry, this.sm); q.matrixAutoUpdate = false; q.matrix.copy(M); q.matrixWorld.copy(M); this.sh.scene.add(q); c.s = q; }
  }
  stiny(sh) { this.sh = sh; for (const c of this.bunky) if (c.o?.[0] && !c.s) { const e = c.o[0]; if (e.material !== this.m) continue; if (c.dily) { c.s = c.dily.map((d, k) => { const s = d.getBoundingSphere(new THREE.Sphere()), q = new THREE.Mesh(vyrez(e.geometry, k, s), this.sm); s.center.sub(e.position.setFromMatrixPosition(e.matrix)); q.matrixAutoUpdate = false; q.matrix.copy(e.matrix); q.matrixWorld.copy(e.matrix); sh.scene.add(q); return q; }); continue; } const q = new THREE.Mesh(e.geometry, this.sm); q.matrixAutoUpdate = false; q.matrix.copy(e.matrix); q.matrixWorld.copy(e.matrix); sh.scene.add(q); c.s = q; } }
  // vzdálená vrstva: všechny buňky bloku 4 × 4 v jedné dávce (zvlášť neprůhledná a průhledná část)
  async hrube() {
    const s = await A.sklad('s_hrube'), H = this.bunky.filter(c => !c.bl); this.bunky = this.bunky.filter(c => c.bl);
    for (const L of bloky(H, 4)) {
      const o = new THREE.Vector3(L[0].x, 0, L[0].z), D = []; for (const c of L) { const u = await A.zeSkladu(s, `h_${c.i}_${c.j}`); if (u) { const g = rozbal(u); D.push({ g, box: c.box, M: new THREE.Matrix4().makeScale(1 / 200, 1 / 200, 1 / 200).setPosition(c.x - 100, -163.84, c.z - 100) }); } } if (!D.length) continue;
      const b = { bl: 0, box: obal(L), o: [] }, dil = (f, m, ro) => { const K = D.map(({ g, M, box }) => { const [od, po] = f(g); return { g: geom(g, 0, g.t, null), M, od: od * 3, po: po * 3, box }; }).filter(k => k.po > k.od); if (!K.length) return; if (m === this.m) b.dily = K.map(k => k.box); const G = slij(K, o); G.boundingSphere = b.box.getBoundingSphere(new THREE.Sphere()); G.boundingSphere.center.sub(o); const e = pevna(G, m, o, ro); this.W.scene.add(e); b.o.push(e); };
      dil(g => [0, g.to], this.m, 4); dil(g => [g.to, g.t], this.mp, 60); this.bunky.push(b); if (this.sh) this.stiny(this.sh);
    }
    this.hotovo = true;
  }
  async blok(k) { this.nacita++; try { const s = await A.sklad('s_' + k); for (const c of this.bl.get(k).c) { const u = await A.zeSkladu(s, `s_${c.i}_${c.j}`); if (u && this.bl.get(k).on) this.vyrob(c, u); } } catch (e) { console.warn('stavby', k, e); } finally { this.nacita--; } }
  update(P) {
    if (!this.skup) { this.skup = new Map(); for (const c of this.bunky) if (c.bl) { const k = (c.i >> 1) + '_' + (c.j >> 1); let b = this.skup.get(k); if (!b) this.skup.set(k, b = { k, c: [], x: ((c.i >> 1) * 2 + 1) * BUNKA, z: ((c.j >> 1) * 2 + 1) * BUNKA }); b.c.push(c); } this.bl = this.skup; }
    const ch = []; for (const b of this.skup.values()) { b.d = Math.hypot(Math.max(0, Math.abs(P.x - b.x) - BUNKA), Math.max(0, Math.abs(P.z - b.z) - BUNKA)); if (!b.on && b.d < this.dal + 40) ch.push(b); else if (b.on && b.d > this.dal * 1.5 + 150) { b.on = false; for (const c of b.c) { for (const o of c.o || []) { this.W.scene.remove(o); o.geometry.dispose(); } if (c.s) { this.sh.scene.remove(c.s); c.s = null; } c.o = null; } } }
    ch.sort((a, b) => a.d - b.d); for (const b of ch) { if (this.nacita >= this.q.par) break; b.on = true; this.blok(b.k); }
  }
  cull(fr, P) {
    for (const c of this.bunky) { if (!c.o) continue; let v = fr.intersectsBox(c.box); if (v && c.bl) v = c.box.distanceToPoint(P) < this.dal; for (const o of c.o) o.visible = v; if (c.s && c.bl) c.s.visible = c.box.distanceToPoint(P) < (this.q.shStav || 150); }
    const g = this.pg; if (g) { const d2 = 190 * 190, a = g.attributes.iP.array; if (!this.pp || this.pp.distanceToSquared(P) > 100) { this.pp = P.clone(); let n = 0; const D = this.pd; for (let i = 0; i < D.length; i += 4) { const x = D[i] - P.x, z = D[i + 2] - P.z; if (x * x + z * z > d2) continue; a[n * 4] = D[i]; a[n * 4 + 1] = D[i + 1]; a[n * 4 + 2] = D[i + 2]; a[n * 4 + 3] = D[i + 3]; if (++n >= this.pmax) break; } g.instanceCount = n; g.attributes.iP.needsUpdate = true; this.pm.visible = n > 0; } }
  }
  // betonové pražce s upevněním; kreslí se jen kolem kamery
  prazce(D) {
    this.pd = D; const p = [], n = [], c = [], I = []; const kv = (w, h, d, x, y, z, w2, col) => { const a = w / 2, b = w2 / 2, e = d / 2, Q = [[-a, y, e], [a, y, e], [a, y + h, b], [-a, y + h, b], [a, y, -e], [-a, y, -e], [-a, y + h, -b], [a, y + h, -b]]; for (const f of [[0, 1, 2, 3], [4, 5, 6, 7], [1, 4, 7, 2], [5, 0, 3, 6], [3, 2, 7, 6]]) { const o = p.length / 3, A_ = Q[f[0]], B = Q[f[1]], D_ = Q[f[3]], u = [B[0] - A_[0], B[1] - A_[1], B[2] - A_[2]], v = [D_[0] - A_[0], D_[1] - A_[1], D_[2] - A_[2]], N = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], L = Math.hypot(...N); for (const i of f) { p.push(Q[i][0] + x, Q[i][1], Q[i][2] + z); n.push(...N.map(q => q / L)); c.push(...col); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); } };
    kv(2.4, .2, .28, 0, -.37, 0, .22, [.33, .315, .285]); for (const s of [-.7535, .7535]) for (const t of [-.11, .11]) kv(.09, .05, .12, s + t, -.17, 0, .08, [.12, .085, .065]);
    const g = this.pg = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(p), 3)); g.setAttribute('nn', new THREE.BufferAttribute(new Float32Array(n), 3)); g.setAttribute('col', new THREE.BufferAttribute(new Float32Array(c), 3)); g.setIndex(I); this.pmax = 1600; g.setAttribute('iP', new THREE.InstancedBufferAttribute(new Float32Array(this.pmax * 4), 4).setUsage(THREE.DynamicDrawUsage)); g.instanceCount = 0;
    const T = this.W.pov.T, m = mat(this.U, HGLSL + 'in vec3 nn,col; in vec4 iP; out vec3 vP,vN,vC,vL; out float vS; void main(){ float a=cos(iP.w),b=sin(iP.w); vec3 p=vec3(b*position.x-a*position.z,position.y,a*position.x+b*position.z)+iP.xyz; vP=p; vN=vec3(b*nn.x-a*nn.z,nn.y,a*nn.x+b*nn.z); vC=col; vL=position; vS=fract(iP.x*7.3+iP.z*3.1); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }', VZOR + WX + 'in vec3 vP,vN,vC,vL; in float vS; void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; Mat m; m.n=normalize(vN); vec2 q=vL.xz+vS*7.; vec3 b=pB(q,23.,1.3,dFdx(vL.xz),dFdy(vL.xz)); m.a=vC*mix(vec3(1.),b,.8)*(.8+.35*vS); m.a=mix(m.a,vec3(.13,.09,.065),.45*(1.-smoothstep(.0,.35,abs(abs(vL.x)-.75)))); m.r=.9; m.f0=.04; m.ao=textureLod(tAO,heroUv(vP),0.).r*mix(.45,1.,smoothstep(-.32,-.17,vL.y)); m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=0.; float rf; wx(m,vP,.8,0.,0.,rf); fin(lit(m,vP,V,vP.y),vP,0.); }', { tPB: T.tPB, tPN: T.tPN }, { defines: { SHQ: this.q.shq } });
    const e = this.pm = new THREE.Mesh(g, m); e.frustumCulled = false; e.renderOrder = 4; this.W.scene.add(e);
  }
  // názvy zastávek na přístřešcích
  cedule(C) {
    const kl = c => (c.d === 'vlak' ? '|' : '') + c.t, J = [...new Set(C.map(kl))], h = 64,      // | = modrá tabule železniční stanice
      c = document.createElement('canvas'); c.width = 768; c.height = Math.max(64, J.length * h); const x = c.getContext('2d'); x.fillStyle = '#f4f3ee'; x.fillRect(0, 0, c.width, c.height); J.forEach((k, i) => { const vl = k[0] === '|', t = vl ? k.slice(1) : k; x.fillStyle = vl ? '#143a78' : '#b1201c'; x.fillRect(0, i * h + (vl ? 0 : h - 9), 768, vl ? h : 9); x.fillStyle = vl ? '#f4f4f0' : '#15171a'; x.font = '600 40px "Helvetica Neue",Arial,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; const w = x.measureText(t).width; x.save(); x.translate(384, i * h + 29); if (w > 740) x.scale(740 / w, 1); x.fillText(t, 0, 0); x.restore(); });
    const t = new THREE.CanvasTexture(c); t.anisotropy = 8; t.flipY = false; const p = [], u = [], n = [], I = [], w = 3.0, v = .25; for (const q of C) { const i = J.indexOf(kl(q)), ca = Math.cos(q.a), sa = Math.sin(q.a); for (const s of [1, -1]) { const o = p.length / 3; for (const [a, b, U1, V1] of [[-1, 0, 0, 1], [1, 0, 1, 1], [1, 1, 1, 0], [-1, 1, 0, 0]]) { p.push(q.p[0] + ca * a * w / 2 * s + sa * .03 * s, q.p[1] + b * v, q.p[2] - sa * a * w / 2 * s + ca * .03 * s); u.push(U1, (i + V1) / J.length); n.push(sa * s, 0, ca * s); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(p), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(u), 2)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n), 3)); g.setIndex(I);
    const m = mat(this.U, 'out vec3 vP,vN; out vec2 vU; void main(){ vP=position; vN=normal; vU=uv; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }', 'in vec3 vP,vN; in vec2 vU; uniform sampler2D tC; void main(){ vec3 V=normalize(uCam-vP); Mat m; vec3 a=texture(tC,vU).rgb; m.a=a*a*.8; m.n=vN; m.r=.5; m.f0=.04; m.ao=1.; m.em=a*a*.006*uExp*uLampK; m.sh=1.; m.sss=0.; m.so=0.; fin(lit(m,vP,V,vP.y-3.),vP,0.); }', { tC: { value: t } }, { defines: { SHQ: this.q.shq } }); const e = new THREE.Mesh(g, m); e.frustumCulled = false; e.renderOrder = 6; this.W.scene.add(e);
  }
}
