// Stavby ze zaměření: mosty, lávky, tunely, stanice, zdi, ploty, zábradlí a koleje; druh povrchu je ve vrcholu
import { bloky, obal, pevna, slij, vyrez } from './slij.js';
import * as THREE from 'three';
import * as A from './assets.js';
import { mat, HGLSL, WX } from './spolecne.js';
import { VZOR, BUNKA } from './povrch.js';
import { rozbalStavby as rozbal } from './rozbal.js';

const V = HGLSL + /* glsl */`in vec2 uf; in vec4 nk; in vec4 bar; out vec3 vP; out vec3 vN; out vec2 vF; flat out float vK; out vec3 vC; out float vG; out float vO;
void main(){ vec4 w=modelMatrix*vec4(position.xyz,1.); vN=nk.xyz; vK=floor(nk.w*127.+.5); vF=uf*327.675; vC=bar.rgb*bar.rgb*(bar.rgb*.305+.695); vO=bar.a;
 if(vK>21.5&&vK<22.5){ float r=vF.y*.001,m=max(r,1.1*(viewMatrix*w).z/(-projectionMatrix[1][1]*uVyp)); w.xyz+=vN*(m-r); vO=r/m; } // drát: aspoň bod široký, o to průhlednější
 vP=w.xyz; vG=hAt(vP.xz); gl_Position=projectionMatrix*viewMatrix*w; }`;
// druhy podle tools/gen2/stavitel.py: 0 hladká, 1 beton, 2 kov, 3 dřevo, 4 sklo, 5 cihla, 6 kámen, 7 pletivo, 8 tyče, 9 lamely, 10 panel, 11 štěrk, 12 asfalt, 13 dlažba, 14 svítidlo, 15 tahokov, 16 plexi, 17 kostky, 18 děrovaná stojina, 19 parketová dlažba, 20 trapézový plech, 21 omítka, 22 drát, 23 leštěná žula, 24 zámková dlažba, 25 plachta
const F = VZOR + WX + /* glsl */`in vec3 vP; in vec3 vN; in vec2 vF; flat in float vK; in vec3 vC; in float vG; in float vO;
void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; vec3 N=normalize(vN); if(dot(N,V)<0.)N=-N; vec2 gx=dFdx(vF),gy=dFdy(vF),fw=abs(gx)+abs(gy)+1e-5; int k=int(vK+.5); float kn=smoothstep(50.,8.,d); Mat m; m.n=N; m.a=vC; m.r=.6; m.f0=.04; m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=0.; float ho=vP.y-vG; m.ao=mix(textureLod(tAO,heroUv(vP),0.).r*.9+.1,1.,clamp(ho/12.,0.,1.)); if(vO<.99)m.ao=min(m.ao,vO);
#ifdef PRU
 float al=1.;
 if(k==4||k==16){ vec3 R=reflect(-V,N); float Fr=.04+.96*pow(clamp(1.-dot(V,N),0.,1.),5.); vec3 e=skyLut(normalize(vec3(R.x,abs(R.y)+.02,R.z)))*mix(.35,1.,smoothstep(-.1,.3,R.y)); float tu=uTuN>.5?tunel(vP):1.; vec3 H=normalize(V+uSun); float s=pow(max(dot(N,H),0.),600.)*6.; float nl=abs(dot(N,uSun)); vec3 dif=(amb(N)/PI*.5+uSunCol*nl*.10*shadow(vP,N,max(nl,.1)))*vC*tu; float t=k==4?.10:.34; vec3 c=e*Fr*tu+uSunCol*min(s*Fr,1.5)*tu+dif*t*1.8; if(k==16&&abs(N.y)>.5){ float pod=smoothstep(.0,.25,V.y*-1.); t=mix(t,.72,pod); c+=vC*(amb(vec3(0.,1.,0.))/PI*.75+uSunCol*.035*max(uSun.y,0.))*pod*tu*(.75+.4*fbm(vF*.6)); } oCol=vec4(min(fog(c,vP),vec3(60.)),clamp(Fr+t+.10*smoothstep(.5,.9,fbm(vF*.7)),0.,.92)); return; }
 if(k==7){ vec2 q=vec2(vF.x+vF.y,vF.x-vF.y)/.0707,g=abs(fract(q)-.5),w=vec2(fw.x+fw.y)/.0707; float t=.032; vec2 c=1.-smoothstep(t-w*.5,t+w*.5,.5-g); al=max(c.x,c.y); al=mix(al,.13,smoothstep(.5,1.6,w.x)); m.r=.5; m.f0=.12; }
 else if(k==8){ float w=fw.x/.12,g=abs(fract(vF.x/.12)-.5); al=1.-smoothstep(.09-w*.5,.09+w*.5,g); al=mix(al,.18,smoothstep(.5,1.6,w)); float wy=fw.y; al=max(al,1.-smoothstep(.022,.022+wy,vF.y)); al=max(al,1.-smoothstep(.02,.02+wy,abs(vF.y-.98))); m.r=.45; m.f0=.12; }
 else if(k==15){ vec2 q=vF/.045; q.x+=step(1.,mod(q.y,2.))*.5; float w=(fw.x+fw.y)/.045,g=length(fract(q)-.5); al=mix(smoothstep(.34-w*.5,.34+w*.5,g),.64,smoothstep(.5,1.4,w)); m.r=.42; m.f0=.2; }
 else if(k==18){ vec2 q=vec2((fract(vF.x/.62)-.5)*.62,vF.y-.21); float w=fw.x+fw.y; al=smoothstep(.118-w*.5,.118+w*.5,length(q)); al=mix(al,.80,smoothstep(.12,.4,w)); m.r=.42; m.f0=.14; }
 else if(k==22){ al=pow(vO,.8); m.r=.55; m.f0=.05; m.ao=1.; }
 if(al<.02)discard; vec3 c=lit(m,vP,V,vG); oCol=vec4(min(fog(c,vP),vec3(60.)),al);
#else
 float rf=0.; vec3 T=abs(N.y)>.98?vec3(1,0,0):normalize(vec3(N.z,0.,-N.x)),B=cross(N,T); vec2 nn=vec2(0); vec3 b=vec3(1); float l=23.,s=2.,kb=0.,kk=0.;
 if(k==1){ l=12.;s=2.7;kb=.7;kk=.5;m.r=.88; } else if(k==5){ l=18.;s=1.9;kb=1.;kk=.9;m.r=.9; } else if(k==6){ l=5.;s=2.6;kb=1.;kk=1.1;m.r=.9; } else if(k==11){ l=6.;s=2.;kb=1.;kk=1.;m.r=.93; } else if(k==12){ l=1.;s=4.04;kb=.6;kk=.5;m.r=.86; m.a*=.86+.28*fbm(vP.xz*.07); } else if(k==13){ l=23.;s=2.;kb=.8;kk=.5;m.r=.88; } else if(k==17){ l=5.;s=2.;kb=1.;kk=1.;m.r=.8; } else if(k==19){ l=3.;s=2.4;kb=1.;kk=.9;m.r=.86; } else if(k==20){ l=13.;s=2.;kb=.3;kk=.2;m.r=.6; } else if(k==10){ l=13.;s=2.;kb=.25;kk=.15;m.r=.5; } else if(k==21){ l=13.;s=1.2;kb=.5;kk=.4;m.r=.93; } else if(k==0||k==2){ l=13.;s=1.3;kb=.12;kk=.05; }
 if(kb>0.){ bool vod=k==11||k==12||k==13; vec2 u=vod?vP.xz:vF; vec2 x=vod?dFdx(vP.xz):gx,y=vod?dFdy(vP.xz):gy; b=pB(u,l,s,x,y); nn=pN(u,l,s,x,y); }
 m.a*=mix(vec3(1.),b,kb*mix(1.,.5,smoothstep(40.,160.,d)));
 if(k==1||k==10||k==6||k==21){ float st=smoothstep(.45,.9,fbm(vec2(vF.x*1.3+floor(vP.x*.02)*7.,vF.y*.12+3.)))*(1.-abs(N.y)); m.a*=1.-.34*st*(k==10?.7:1.); m.a*=.84+.30*fbm(vF*.35); float s3=smoothstep(.55,.88,vn(vec2(vF.x*6.1+3.,.5))*.6+vn(vec2(vF.x*19.,1.5))*.4)*(1.-abs(N.y)); m.a=mix(m.a,m.a*vec3(.52,.50,.45),s3*smoothstep(-.4,1.,sin(vF.y*.9+vF.x*.3))*.55); float ra=smoothstep(.56,.84,fbm(vP.xz*.21+vP.y*.13+5.)); m.a=mix(m.a,m.a*vec3(.72,.80,.60),ra*.6); m.a*=mix(.60,1.,smoothstep(-.1,.8,ho+fbm(vP.xz*.8)*.4)); }
 if(k==1&&abs(N.y)<.5){ float w=fw.x,j=abs(fract(vF.x/2.5+.5)-.5)*2.5; m.a*=mix(1.,.62,(1.-smoothstep(.008,.008+w,j))*smoothstep(.12,.02,w)); }
 if(k==2){ m.r=.42+.25*vn(vP.xz*3.1+vP.y*2.); m.f0=.12; m.a*=.86+.24*fbm(vP.xz*2.+vP.y); m.a*=1.-.16*smoothstep(.4,.9,N.y); float rz=smoothstep(.70,.84,fbm(vec2(vF.x*3.,vF.y*9.)+vP.xz)); m.a=mix(m.a,vec3(.13,.062,.030),rz*.42); }
 if(k==3){ float x=vF.x/.14,i=floor(x),f=abs(fract(x)-.5)*.14,w=fw.x; float gr=fbm(vec2(x*2.3+i*17.,vF.y*.7+i*3.))*.6+fbm(vec2(x*9.,vF.y*2.+i))*.4; m.a*=(.72+.5*gr)*(.85+.3*h11(i*1.7)); m.a*=mix(1.,.35,smoothstep(.062,.066+w,f)*smoothstep(.10,.02,w)); m.r=.82; }
 if(k==9){ float y=vF.y/.5,f=abs(fract(y)-.5)*2.,w=fw.y*4.; m.a*=mix(1.,.55,smoothstep(.86-w,.94,f)*smoothstep(.6,.2,fw.y)); vec2 r=fract(vF/vec2(.10,.5)); m.a*=mix(1.,.86+.2*step(.5,r.x),smoothstep(.12,.03,fw.x)); float p=abs(fract(vF.x/4.+.5)-.5)*4.; m.a*=mix(1.,.6,(1.-smoothstep(.06,.06+fw.x,p))*smoothstep(1.,.2,fw.x)); m.r=.9; }
 if(k==20){ float x=fract(vF.x/.28),w=fw.x/.28; float pr=smoothstep(.0,.12,x)-smoothstep(.42,.54,x); m.a*=mix(mix(.62,1.08,pr),.88,smoothstep(.3,.9,w)); float hr=(1.-smoothstep(.0,.12,abs(x-.06)))-(1.-smoothstep(.0,.12,abs(x-.48))); m.n=normalize(N+T*hr*.7*(1.-smoothstep(.2,.7,w))); m.a*=.85+.25*fbm(vec2(vF.x*.4,vF.y*.7)); }
 if(k==24){ vec2 sk=vec2(.20,.165),q=vF/sk; q.x+=.5*mod(floor(q.y),2.); vec2 i=floor(q),c=(fract(q)-.5)*sk,f=sk*.5-abs(c); float w=fw.x+fw.y,e=min(f.x,f.y),bl=smoothstep(.10,.012,w),h=h21(i+.5),h2=h21(i*1.7+9.);      // betonové kameny 20 × 16,5 cm, řady o půl kamene
  m.a*=mix(1.,.80+.30*h+.10*(h2-.5),bl); m.a*=mix(vec3(1.),vec3(1.03,1.,.95),h2*bl); m.a*=mix(1.,.42+.2*h2,(1.-smoothstep(.004,.005+w,e))*bl); m.a*=mix(1.,.93,1.-bl); m.a*=.86+.22*fbm(vP.xz*.55); m.a*=1.-.28*smoothstep(.62,.80,fbm(vP.xz*2.3+7.)); m.a*=.93+.14*h21(floor(vF*260.))*bl; nn+=sign(c)*(f.x<f.y?vec2(1,0):vec2(0,1))*smoothstep(.012,.002,e)*bl*-1.4; kk=.5; m.r=.84; }
 if(k==25){ float a=abs(fract(vF.x/1.55+.5)-.5)*1.55; m.a*=mix(1.,.80,(1.-smoothstep(.012,.012+fw.x,a))*smoothstep(.3,.02,fw.x)); m.a*=.90+.12*fbm(vF*.8); m.a*=1.-.22*smoothstep(.55,.85,fbm(vec2(vF.x*1.7,vF.y*.4)+4.)); m.r=.7; m.sss=.55; }
 if(k==14){ m.em=vC*max(.075*uExp*uLampK,uTuN>.5?1.5*smoothstep(.02,.35,1.-tunel(vP)):0.); m.a=vec3(.8); m.r=.3; }
 if(k==0){ m.r=.62; }
 if(k==23){ vec2 q=abs(N.y)>.7?vP.xz:vF,sk=vec2(.9,.6),i=floor(q/sk),f=abs(fract(q/sk)-.5)*sk; float w=fw.x+fw.y,sp=1.-smoothstep(.003,.003+w,min(sk.x*.5-f.x,sk.y*.5-f.y)); m.a*=.80+.5*h11(i.x*7.1+i.y*13.7)*(1.-smoothstep(.1,.6,w)); m.a+=vC*1.6*smoothstep(.70,.95,h21(floor(q*170.)))*smoothstep(.02,.003,w); m.a*=mix(1.,.35,sp*smoothstep(.12,.02,w)); m.r=.20+.18*fbm(q*.9); m.f0=.055; rf=.10; m.a+=vec3(.020,.019,.017)*smoothstep(.45,.85,fbm(vec2(q.x*2.2,q.y*.25)))*(1.-abs(N.y)); }
 m.n=normalize((k==20?m.n:N)+(T*nn.x+B*nn.y)*kk*kn); m.ao*=mix(1.,clamp(dot(b,vec3(.33))*.5+.55,.6,1.),kb*kn);
 wx(m,vP,k==12||k==13||k==1||k==19?.9:.5,k==12?1.:0.,smoothstep(.985,.9995,N.y),rf); if(uTuN>.5){ float tu=tunel(vP); rf*=tu; if(uSnow>0.||uWet>0.){ m.a=mix(vC*mix(vec3(1.),b,kb),m.a,step(.98,tu)); } } fin(lit(m,vP,V,vG),vP,rf*.6);
#endif
}`;
const SM = 'void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position.xyz,1.);}';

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
      const F = []; for (const c of L) { const u = await A.zeSkladu(s, `f_${c.i}_${c.j}`); if (u) { const g = rozbal(u); F.push({ g: geom(g, 0, g.t, null), M: new THREE.Matrix4().makeScale(1 / 200, 1 / 200, 1 / 200).setPosition(c.x - 100, -163.84, c.z - 100) }); } }
      if (F.length) { b.f = pevna(slij(F, o), this.m, o, 4); b.f.visible = false; this.W.scene.add(b.f); }                    // totéž bez zábradlí a drobností, pro velkou vzdálenost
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
    for (const c of this.bunky) { if (!c.o) continue; let v = fr.intersectsBox(c.box); if (v && c.bl) v = c.box.distanceToPoint(P) < this.dal; const dal = v && !!c.f && c.box.distanceToPoint(P) > this.q.dalka; if (c.f) c.f.visible = dal; for (const o of c.o) o.visible = v && !dal; if (c.s && c.bl) c.s.visible = c.box.distanceToPoint(P) < (this.q.shStav || 150); }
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
    const BAR = { vlak: ['#143a78', '#f4f4f0'], cervena: ['#a6242a', '#f4f1ec'], modra: ['#1f56a6', '#f4f4f0'], zelena: ['#14584e', '#f0f4ee'], zluta: ['#dc961e', '#1c1a16'], bila: ['#f0f0ec', '#15171a'] };
    const kl = c => (c.d === 'vlak' ? 'vlak' : c.b || '') + '|' + c.t, J = [...new Set(C.map(kl))], h = 64,      // každá zastávka má vlastní barvu tabule
      c = document.createElement('canvas'); c.width = 768; c.height = Math.max(64, J.length * h); const x = c.getContext('2d'); x.fillStyle = '#f4f3ee'; x.fillRect(0, 0, c.width, c.height);
    J.forEach((k, i) => { const [b, t] = k.split('|'), B = BAR[b]; x.fillStyle = B ? B[0] : '#b1201c'; x.fillRect(0, i * h + (B ? 0 : h - 9), 768, B ? h : 9); x.fillStyle = B ? B[1] : '#15171a'; x.font = '600 40px "Helvetica Neue",Arial,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; const w = x.measureText(t).width; x.save(); x.translate(384, i * h + (B ? 33 : 29)); if (w > 740) x.scale(740 / w, 1); x.fillText(t, 0, 0); x.restore(); });
    const t = new THREE.CanvasTexture(c); t.anisotropy = 8; t.flipY = false; const p = [], u = [], n = [], I = [], w = 3.0, v = .25; for (const q of C) { const i = J.indexOf(kl(q)), ca = Math.cos(q.a), sa = Math.sin(q.a); for (const s of [1, -1]) { const o = p.length / 3; for (const [a, b, U1, V1] of [[-1, 0, 0, 1], [1, 0, 1, 1], [1, 1, 1, 0], [-1, 1, 0, 0]]) { p.push(q.p[0] + ca * a * w / 2 * s + sa * .03 * s, q.p[1] + b * v, q.p[2] - sa * a * w / 2 * s + ca * .03 * s); u.push(U1, (i + V1) / J.length); n.push(sa * s, 0, ca * s); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(p), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(u), 2)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n), 3)); g.setIndex(I);
    const m = mat(this.U, 'out vec3 vP,vN; out vec2 vU; void main(){ vP=position; vN=normal; vU=uv; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }', 'in vec3 vP,vN; in vec2 vU; uniform sampler2D tC; void main(){ vec3 V=normalize(uCam-vP); Mat m; vec3 a=texture(tC,vU).rgb; m.a=a*a*.8; m.n=vN; m.r=.5; m.f0=.04; m.ao=1.; m.em=a*a*.006*uExp*uLampK; m.sh=1.; m.sss=0.; m.so=0.; fin(lit(m,vP,V,vP.y-3.),vP,0.); }', { tC: { value: t } }, { defines: { SHQ: this.q.shq } }); const e = new THREE.Mesh(g, m); e.frustumCulled = false; e.renderOrder = 6; this.W.scene.add(e);
  }
}
