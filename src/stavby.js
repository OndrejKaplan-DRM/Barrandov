// Stavby ze zaměření: mosty, lávky, tunely, stanice, zdi, ploty, zábradlí a koleje; druh povrchu je ve vrcholu
import { bloky, obal, slij } from './slij.js';
import { naKusy, rozdel, sitKusu, stin, vyber } from './vid/kusy.js';

const KUS = 32;      // strana kusu v metrech
import * as THREE from 'three';
import * as A from './assets.js';
import { mat, HGLSL, WX } from './spolecne.js';
import { VZOR, BUNKA, STERK_A, STERK_M } from './povrch.js';
import { rozbalStavby as rozbal } from './rozbal.js';

const V = HGLSL + /* glsl */`in vec2 uf; in vec4 nk; in vec4 bar; out vec3 vP; out vec3 vN; out vec2 vF; flat out float vK; out vec3 vC; out float vG; out float vO;
void main(){ vec4 w=modelMatrix*vec4(position.xyz,1.); vN=nk.xyz; vK=floor(nk.w*127.+.5); vF=uf*327.675; vC=bar.rgb*bar.rgb*(bar.rgb*.305+.695); vO=bar.a;
 if(vK>21.5&&vK<22.5){ float r=vF.y*.001,m=max(r,1.1*(viewMatrix*w).z/(-projectionMatrix[1][1]*uVyp)); w.xyz+=vN*(m-r); vO=r/m; } // drát: aspoň bod široký, o to průhlednější
 vP=w.xyz; vG=hAt(vP.xz); gl_Position=projectionMatrix*viewMatrix*w; }`;
// druhy podle tools/gen2/stavitel.py: 0 hladká, 1 beton, 2 kov, 3 dřevo, 4 sklo, 5 cihla, 6 kámen, 7 pletivo, 8 tyče, 9 lamely, 10 panel, 11 štěrk, 12 asfalt, 13 dlažba, 14 svítidlo, 15 tahokov, 16 plexi, 17 kostky, 18 děrovaná stojina, 19 parketová dlažba, 20 trapézový plech, 21 omítka, 22 drát, 23 leštěná žula, 24 zámková dlažba, 25 plachta, 26 zelenavé sklo s vodorovnými linkami
const F = VZOR + WX + /* glsl */`in vec3 vP; in vec3 vN; in vec2 vF; flat in float vK; in vec3 vC; in float vG; in float vO;
void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; vec3 N=normalize(vN); if(dot(N,V)<0.)N=-N; gNg=N; vec2 gx=dFdx(vF),gy=dFdy(vF),fw=abs(gx)+abs(gy)+1e-5; int k=int(vK+.5); float kn=smoothstep(50.,8.,d); Mat m; m.n=N; m.a=vC; m.r=.6; m.f0=.04; m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=0.; float ho=vP.y-vG; m.ao=mix(textureLod(tAO,heroUv(vP),0.).r*.9+.1,1.,clamp(ho/12.,0.,1.)); if(vO<.99)m.ao=min(m.ao,vO);
#ifdef PRU
 float al=1.;
 if(k==4||k==16||k==26){ vec3 R=reflect(-V,N); float Fr=.04+.96*pow(clamp(1.-dot(V,N),0.,1.),5.); vec3 e=skyLut(normalize(vec3(R.x,abs(R.y)+.02,R.z)))*mix(.35,1.,smoothstep(-.1,.3,R.y)); float tu=uTuN>.5?tunel(vP):1.; vec3 H=normalize(V+uSun); float s=pow(max(dot(N,H),0.),600.)*6.; float nl=abs(dot(N,uSun)); vec3 dif=(amb(N)/PI*.5+uSunCol*nl*.10*shadow(vP,N,max(nl,.1)))*vC*tu; float sy=k==16?smoothstep(.03,.16,max(vC.r,max(vC.g,vC.b))-min(vC.r,min(vC.g,vC.b))):0.,t=k==4?.07:k==26?.40:mix(.15,.50,sy); vec3 c=e*Fr*tu+uSunCol*min(s*Fr,1.5)*tu+dif*t*1.8; if(k==16&&abs(N.y)>.5){ float pod=smoothstep(.0,.25,V.y*-1.); t=mix(t,mix(.22,.72,sy),pod); c+=vC*(amb(vec3(0.,1.,0.))/PI*.75+uSunCol*.035*max(uSun.y,0.))*pod*tu*(.75+.4*fbm(vF*.6))*mix(.12,1.,sy); } float li=0.; if(k==26){ float y=abs(fract(vF.y/.17)-.5)*.17; li=clamp((.0065-y)/fw.y+.5,0.,1.)*min(1.,.015/fw.y); c=mix(c,vec3(.10,.30,.27)*(amb(N)/PI+uSunCol*nl*.25),li); t+=li*.5; } oCol=vec4(min(fog(c,vP),vec3(60.)),clamp(Fr*.8+t+.05*smoothstep(.5,.9,fbm(vF*.7)),0.,.92)); return; }
 if(k==7){ vec2 q=vec2(vF.x+vF.y,vF.x-vF.y)/.0707,g=abs(fract(q)-.5),w=vec2(fw.x+fw.y)/.0707; float t=.032; vec2 c=1.-smoothstep(t-w*.5,t+w*.5,.5-g); al=max(c.x,c.y); al=mix(al,.13,smoothstep(.5,1.6,w.x)); m.r=.5; m.f0=.12; }
 else if(k==8){ float w=fw.x/.12,g=abs(fract(vF.x/.12)-.5); al=1.-smoothstep(.09-w*.5,.09+w*.5,g); al=mix(al,.18,smoothstep(.5,1.6,w)); float wy=fw.y; al=max(al,1.-smoothstep(.022,.022+wy,vF.y)); al=max(al,1.-smoothstep(.02,.02+wy,abs(vF.y-.98))); m.r=.45; m.f0=.12; }
 else if(k==15){ vec2 q=vF/.045; q.x+=step(1.,mod(q.y,2.))*.5; float w=(fw.x+fw.y)/.045,g=length(fract(q)-.5); al=mix(smoothstep(.34-w*.5,.34+w*.5,g),.64,smoothstep(.5,1.4,w)); m.r=.42; m.f0=.2; }
 else if(k==18){ vec2 q=vec2((fract(vF.x/.62)-.5)*.62,vF.y-.21); float w=fw.x+fw.y; al=smoothstep(.118-w*.5,.118+w*.5,length(q)); al=mix(al,.80,smoothstep(.12,.4,w)); m.r=.42; m.f0=.14; }
 else if(k==22){ al=pow(vO,.8); m.r=.55; m.f0=.05; m.ao=1.; }
 if(al<.02)discard; vec3 c=lit(m,vP,V,vG); oCol=vec4(min(fog(c,vP),vec3(60.)),al);
#else
 float rf=0.; vec3 T=abs(N.y)>.98?vec3(1,0,0):normalize(vec3(N.z,0.,-N.x)),B=cross(N,T); vec2 nn=vec2(0); vec3 b=vec3(1); float l=23.,s=2.,kb=0.,kk=0.;
 if(k==1){ l=12.;s=2.7;kb=.7;kk=.5;m.r=.88; m.a*=vec3(.985,1.,1.09); } else if(k==5){ l=18.;s=1.9;kb=1.;kk=.9;m.r=.9; } else if(k==6){ l=5.;s=2.6;kb=1.;kk=1.1;m.r=.9; } else if(k==11){ l=6.;s=3.;kb=1.25;kk=1.;m.r=.93; } else if(k==12){ l=1.;s=4.04;kb=.6;kk=.5;m.r=.86; m.a*=.86+.28*fbm(vP.xz*.07); } else if(k==13){ l=23.;s=2.;kb=.8;kk=.5;m.r=.88; } else if(k==17){ l=5.;s=2.;kb=1.;kk=1.;m.r=.8; } else if(k==19){ l=3.;s=2.4;kb=1.;kk=.9;m.r=.86; } else if(k==20){ l=13.;s=2.;kb=.3;kk=.2;m.r=.6; } else if(k==10){ l=13.;s=2.;kb=.25;kk=.15;m.r=.5; } else if(k==21){ l=13.;s=1.2;kb=.5;kk=.4;m.r=.93; } else if(k==0||k==2){ l=13.;s=1.3;kb=.12;kk=.05; }
 if(kb>0.){ bool vod=k==11||k==12||k==13; vec2 u=vod?vP.xz:vF; vec2 x=vod?dFdx(vP.xz):gx,y=vod?dFdy(vP.xz):gy; b=pB(u,l,s,x,y); nn=pN(u,l,s,x,y); }
 m.a*=mix(vec3(1.),b,kb*mix(1.,.5,smoothstep(40.,160.,d)));
 if(k==10){ float s3=smoothstep(.55,.9,vn(vec2(vF.x*5.3+3.,.5))*.6+vn(vec2(vF.x*17.,1.5))*.4)*(1.-abs(N.y)); m.a*=.95+.08*fbm(vF*.5); m.a=mix(m.a,m.a*vec3(.74,.71,.64),s3*smoothstep(-.5,1.,sin(vF.y*.8+vF.x*.23))*.42); m.a*=mix(vec3(.72,.70,.64),vec3(1.),smoothstep(.0,.55,ho+fbm(vP.xz*.9)*.35)); float sp=abs(fract(vF.y/1.2)-.5)*1.2; m.a*=1.-.35*(1.-smoothstep(.003,.003+fw.y,sp))*smoothstep(.05,.01,fw.y); m.r=.42; m.f0=.05; }      // smaltovaný plech zářezů: bílý, od koruny slabé šmouhy, dole prach z trati
 if(k==1||k==6||k==21){ float st=smoothstep(.45,.9,fbm(vec2(vF.x*1.3+floor(vP.x*.02)*7.,vF.y*.12+3.)))*(1.-abs(N.y)); m.a*=1.-.34*st; m.a*=.84+.30*fbm(vF*.35); float s3=smoothstep(.55,.88,vn(vec2(vF.x*6.1+3.,.5))*.6+vn(vec2(vF.x*19.,1.5))*.4)*(1.-abs(N.y)); m.a=mix(m.a,m.a*vec3(.52,.50,.45),s3*smoothstep(-.4,1.,sin(vF.y*.9+vF.x*.3))*.55); float ra=smoothstep(.56,.84,fbm(vP.xz*.21+vP.y*.13+5.)); m.a=mix(m.a,m.a*vec3(.72,.80,.60),ra*.6); m.a*=mix(.60,1.,smoothstep(-.1,.8,ho+fbm(vP.xz*.8)*.4)); }
 if(k==1&&abs(N.y)<.5){ float w=fw.x,j=abs(fract(vF.x/2.5+.5)-.5)*2.5; m.a*=mix(1.,.62,(1.-smoothstep(.008,.008+w,j))*smoothstep(.12,.02,w)); }
 if(k==2){ m.r=.42+.25*vn(vP.xz*3.1+vP.y*2.); m.f0=.12; m.a*=.86+.24*fbm(vP.xz*2.+vP.y); m.a*=1.-.16*smoothstep(.4,.9,N.y); float rz=smoothstep(.70,.84,fbm(vec2(vF.x*3.,vF.y*9.)+vP.xz)); m.a=mix(m.a,vec3(.13,.062,.030),rz*.42); }
 if(k==3){ float x=vF.x/.14,i=floor(x),f=abs(fract(x)-.5)*.14,w=fw.x; float gr=fbm(vec2(x*2.3+i*17.,vF.y*.7+i*3.))*.6+fbm(vec2(x*9.,vF.y*2.+i))*.4; m.a*=(.72+.5*gr)*(.85+.3*h11(i*1.7)); m.a*=mix(1.,.35,smoothstep(.062,.066+w,f)*smoothstep(.10,.02,w)); m.r=.82; }
 if(k==9){ float y=vF.y/.5,f=abs(fract(y)-.5)*2.,w=fw.y*4.; m.a*=mix(1.,.55,smoothstep(.86-w,.94,f)*smoothstep(.6,.2,fw.y)); vec2 r=fract(vF/vec2(.10,.5)); m.a*=mix(1.,.86+.2*step(.5,r.x),smoothstep(.12,.03,fw.x)); float p=abs(fract(vF.x/4.+.5)-.5)*4.; m.a*=mix(1.,.6,(1.-smoothstep(.06,.06+fw.x,p))*smoothstep(1.,.2,fw.x)); m.r=.9; }
 if(k==20){ float x=fract(vF.x/.28),w=fw.x/.28; float pr=smoothstep(.0,.12,x)-smoothstep(.42,.54,x); m.a*=mix(mix(.62,1.08,pr),.88,smoothstep(.3,.9,w)); float hr=(1.-smoothstep(.0,.12,abs(x-.06)))-(1.-smoothstep(.0,.12,abs(x-.48))); m.n=normalize(N+T*hr*.7*(1.-smoothstep(.2,.7,w))); m.a*=.85+.25*fbm(vec2(vF.x*.4,vF.y*.7)); }
 if(k==24){ vec2 sk=vec2(.20,.165),q=vF/sk; q.x+=.5*mod(floor(q.y),2.); vec2 i=floor(q),c=(fract(q)-.5)*sk,f=sk*.5-abs(c); float w=fw.x+fw.y,e=min(f.x,f.y),bl=smoothstep(.10,.012,w),h=h21(i+.5),h2=h21(i*1.7+9.);      // betonové kameny 20 × 16,5 cm, řady o půl kamene
  m.a*=mix(1.,.80+.30*h+.10*(h2-.5),bl); m.a*=mix(vec3(1.),vec3(1.03,1.,.95),h2*bl); m.a*=mix(1.,.42+.2*h2,(1.-smoothstep(.004,.005+w,e))*bl); m.a*=mix(1.,.93,1.-bl); m.a*=.86+.22*fbm(vP.xz*.55); m.a*=1.-.28*smoothstep(.62,.80,fbm(vP.xz*2.3+7.)); m.a*=.93+.14*h21(floor(vF*260.))*bl; nn+=uEfB.x*sign(c)*(f.x<f.y?vec2(1,0):vec2(0,1))*smoothstep(.014,.002,e)*bl*-1.6; { vec2 k2=(h22(i+3.)-.5)*.10*uEfB.x*bl; nn+=k2; vec2 sl=vec2(dot(uSun,T),dot(uSun,B))/max(dot(uSun,N),.15)*.006,o=(fract(q)-.5)*sk+sl,fo=sk*.5-abs(o); m.sh*=mix(1.,.55,uEfB.x*bl*(1.-smoothstep(.0,.004+w,min(fo.x,fo.y)))*step(.003,e)); } kk=.8; m.r=.84; }      // každý kámen leží trochu jinak, zkosená hrana, za spárou úzký stín
 if(k==25){ float a=abs(fract(vF.x/1.55+.5)-.5)*1.55; m.a*=mix(1.,.80,(1.-smoothstep(.012,.012+fw.x,a))*smoothstep(.3,.02,fw.x)); m.a*=.90+.12*fbm(vF*.8); m.a*=1.-.22*smoothstep(.55,.85,fbm(vec2(vF.x*1.7,vF.y*.4)+4.)); m.r=.7; m.sss=.55; }
 if(k==14){ m.em=vC*max(.075*uExp*uLampK,uTuN>.5?1.5*smoothstep(.02,.35,1.-tunel(vP)):0.); m.a=vec3(.8); m.r=.3; }
 if(k==0){ m.r=.62; }
 if(k==23){ vec2 q=abs(N.y)>.7?vP.xz:vF,sk=vec2(.9,.6),i=floor(q/sk),f=abs(fract(q/sk)-.5)*sk; float w=fw.x+fw.y,sp=1.-smoothstep(.003,.003+w,min(sk.x*.5-f.x,sk.y*.5-f.y)); m.a*=.80+.5*h11(i.x*7.1+i.y*13.7)*(1.-smoothstep(.1,.6,w)); m.a+=vC*.55*(h21(floor(q*310.))-.35)*smoothstep(.012,.002,w); m.a*=mix(1.,.35,sp*smoothstep(.12,.02,w)); m.r=.20+.18*fbm(q*.9); m.f0=.055; rf=.10; m.a+=vec3(.020,.019,.017)*smoothstep(.45,.85,fbm(vec2(q.x*2.2,q.y*.25)))*(1.-abs(N.y)); }
 m.n=normalize((k==20?m.n:N)+(T*nn.x+B*nn.y)*kk*kn*1.4); m.ao*=mix(1.,clamp(dot(b,vec3(.33))*.5+.55,.6,1.),kb*kn);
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
    this.prazce(new Float32Array(pr)); this.cedule(j.cedule); this.odjezdy = j.odjezdy; this.hrube(); return this;
  }
  /** Buňka zblízka: jedna geometrie, dvě sítě (neprůhledná a průhledná část) a stín; každá má seznam kusů 32 m, kreslí se jen ty viditelné. */
  vyrob(c, u8) {
    const g = rozbal(u8), M = new THREE.Matrix4().makeScale(1 / 200, 1 / 200, 1 / 200).setPosition(c.x - 100, -163.84, c.z - 100), G = geom(g, 0, g.t, null); c.o = []; c.g = G;
    const sit = (m, ro, od, po) => { if (po <= od) return null; const e = naKusy(new THREE.Mesh(G, m), 32); e.matrixAutoUpdate = false; e.matrix.copy(M); e.matrixWorld.copy(M); e.frustumCulled = false; e.renderOrder = ro; const o = { e, K: rozdel(G, null, KUS, od * 3, po * 3, M) }; this.W.scene.add(e); c.o.push(o); return o; };
    const o = sit(this.m, 4, 0, g.to); sit(this.mp, 60, g.to, g.t); c.n = c.o.reduce((n, o) => n + o.K.length, 0); c.t3 = g.t; if (o && this.sh) this.stin(c, o);
  }
  /** Stínová dvojice sítě: stejná geometrie i kusy, plní ji zaber() pro každou kaskádu. */
  stin(c, o) { const q = naKusy(new THREE.Mesh(o.e.geometry, this.sm), o.K.length); q.matrixAutoUpdate = false; q.matrix.copy(o.e.matrix); q.matrixWorld.copy(o.e.matrix); q.frustumCulled = false; this.sh.scene.add(q); c.s = { e: q, K: o.K }; }
  stiny(sh) { this.sh = sh; for (const c of this.bunky) this.doStinu(c); sh.plni.push((k, F) => this.zaber(k, F)); }
  doStinu(c) { const o = c.o?.[0]; if (o && !c.s && o.e.material === this.m) this.stin(c, o); if (c.f && !c.fs) { const s = {}; this.stin(s, { e: c.f, K: c.fK }); c.fs = s.s; } }
  /** Kaskáda stínu: zblízka přesné buňky, jinak hrubé bloky bez těch, které přesná buňka zastupuje. Nejvzdálenější kaskádě (bod stínu je skoro dva metry) stačí obrys bez zábradlí. */
  zaber(k, F) { const S = this.stS ??= new Set(), daleko = k.i === 2; for (const c of this.bunky) { if (!c.s) continue; if (c.fs) c.fs.e.visible = false; c.s.e.visible = false; if (c.bl ? daleko || !c.zs : false) continue; if (!F.intersectsBox(c.box)) continue; if (daleko && c.fs) stin(c.fs.e, c.fs.K, F); else stin(c.s.e, c.s.K, F, c.bl || daleko ? null : q => !S.has(q.kl)); } }
  // vzdálená vrstva: všechny buňky bloku 4 × 4 v jedné dávce (zvlášť neprůhledná a průhledná část)
  async hrube() {
    const s = await A.sklad('s_hrube'), H = this.bunky.filter(c => !c.bl); this.bunky = this.bunky.filter(c => c.bl);
    for (const L of bloky(H, 4)) {
      const o = new THREE.Vector3(L[0].x, 0, L[0].z), D = []; for (const c of L) { const u = await A.zeSkladu(s, `h_${c.i}_${c.j}`); if (u) { const g = rozbal(u); D.push({ g, kl: c.i + ',' + c.j, M: new THREE.Matrix4().makeScale(1 / 200, 1 / 200, 1 / 200).setPosition(c.x - 100, -163.84, c.z - 100) }); } } if (!D.length) continue;
      const b = { bl: 0, box: obal(L), o: [], n: 0, t3: 0 }, dil = (f, m, ro) => { const C = D.map(({ g, M, kl }) => { const [od, po] = f(g); return { g: geom(g, 0, g.t, null), M, od: od * 3, po: po * 3, kl }; }).filter(k => k.po > k.od); if (!C.length) return; const G = slij(C, o), K = []; C.forEach((c, i) => { const [od, n] = G.userData.casti[i]; for (const k of rozdel(G, o, KUS, od, od + n)) { k.kl = c.kl; K.push(k); } }); const e = sitKusu(G, m, o, ro, K.length); this.W.scene.add(e); b.o.push({ e, K }); b.n += K.length; b.t3 += G.index.count / 3; };
      dil(g => [0, g.to], this.m, 4); dil(g => [g.to, g.t], this.mp, 60);
      const F_ = []; for (const c of L) { const u = await A.zeSkladu(s, `f_${c.i}_${c.j}`); if (u) { const g = rozbal(u); F_.push({ g: geom(g, 0, g.t, null), M: new THREE.Matrix4().makeScale(1 / 200, 1 / 200, 1 / 200).setPosition(c.x - 100, -163.84, c.z - 100) }); } }
      if (F_.length) { const G = slij(F_, o); b.fK = rozdel(G, o, 64); b.f = sitKusu(G, this.m, o, 4, b.fK.length); this.W.scene.add(b.f); }                    // totéž bez zábradlí a drobností, pro velkou vzdálenost
      this.bunky.push(b); if (this.sh) this.doStinu(b);
    }
    this.hotovo = true;
  }
  async blok(k) { this.nacita++; try { const s = await A.sklad('s_' + k); for (const c of this.bl.get(k).c) { const u = await A.zeSkladu(s, `s_${c.i}_${c.j}`); if (u && this.bl.get(k).on) this.vyrob(c, u); } } catch (e) { console.warn('stavby', k, e); } finally { this.nacita--; } }
  update(P) {
    if (!this.skup) { this.skup = new Map(); for (const c of this.bunky) if (c.bl) { const k = (c.i >> 1) + '_' + (c.j >> 1); let b = this.skup.get(k); if (!b) this.skup.set(k, b = { k, c: [], x: ((c.i >> 1) * 2 + 1) * BUNKA, z: ((c.j >> 1) * 2 + 1) * BUNKA }); b.c.push(c); } this.bl = this.skup; }
    const ch = []; for (const b of this.skup.values()) { b.d = Math.hypot(Math.max(0, Math.abs(P.x - b.x) - BUNKA), Math.max(0, Math.abs(P.z - b.z) - BUNKA)); if (!b.on && b.d < this.dal + 40) ch.push(b); else if (b.on && b.d > this.dal * 1.5 + 150) { b.on = false; for (const c of b.c) { for (const o of c.o || []) this.W.scene.remove(o.e); c.g?.dispose(); c.g = null; if (c.s) { this.sh.scene.remove(c.s.e); c.s = null; } c.o = null; } } }
    ch.sort((a, b) => a.d - b.d); for (const b of ch) { if (this.nacita >= this.q.par) break; b.on = true; this.blok(b.k); }
  }
  /** Přesné buňky kolem kamery, za nimi hrubé bloky bez těch buněk, které přesná zastupuje. Hranice mají mrtvou zónu, ať se podoba nepřepíná tam a sem. */
  cull(P) {
    const v = this.W.vid, st = this.q.shStav || 150; let zm = this.bunky.length !== this.nb; this.nb = this.bunky.length;
    for (const c of this.bunky) if (c.bl) { const d = c.o ? c.box.distanceToPoint(P) : 1e9, a = d < this.dal * (c.akt ? 1.06 : 1), z = a && !!c.s && d < st * (c.zs ? 1.08 : 1); if (a !== !!c.akt || z !== !!c.zs) { c.akt = a; c.zs = z; zm = true; } }
    if (zm) { this.S = new Set(); this.stS = new Set(); for (const c of this.bunky) if (c.bl) { const k = c.i + ',' + c.j; if (c.akt) this.S.add(k); if (c.zs) this.stS.add(k); } } const S = this.S, nech = k => !S.has(k.kl);
    for (const c of this.bunky) { if (!c.o) continue; for (const o of c.o) o.e.visible = false; if (c.f) c.f.visible = false; if (c.bl && !c.akt) continue; if (!v.box(c.box, 0, 'stavby')) { v.pripis(c.n, c.t3); continue; }
      if (c.f) { c.dal = c.box.distanceToPoint(P) > this.q.dalka * (c.dal ? .94 : 1); if (c.dal) { vyber(c.f, c.fK, v, P, 'stavby'); continue; } }
      for (const o of c.o) vyber(o.e, o.K, v, P, 'stavby', o.e.material === this.mp ? -1 : 1, c.bl ? null : nech); }
    this.prazceVidet(P);
  }
  /** Pražce po pásech 16 m: do 190 m od kamery a jen ty, které nejsou mimo záběr ani schované. */
  prazceVidet(P) {
    const g = this.pg, v = this.W.vid, D = this.pd; if (!g) return; let n = 0, h = 0; const a = g.attributes.iP.array, V = this.pV ??= []; V.length = 0;
    for (const k of this.pK) { const b = k.box, x = Math.max(b.min.x - P.x, 0, P.x - b.max.x), z = Math.max(b.min.z - P.z, 0, P.z - b.max.z), t = k.L.length * this.pt; if (x * x + z * z > 36100) { v.daleko(t); continue; } if (v.box(b, t, 'pražce')) { k.d = x * x + z * z; V.push(k); } }
    V.sort((p, q) => p.d - q.d); for (const k of V) h = (h * 31 + k.id + 1) | 0; if (h === this.ph) return; this.ph = h;
    for (const k of V) for (const i of k.L) { if (n >= this.pmax) break; a[n * 4] = D[i]; a[n * 4 + 1] = D[i + 1]; a[n * 4 + 2] = D[i + 2]; a[n * 4 + 3] = D[i + 3]; n++; }
    g.instanceCount = n; g.attributes.iP.needsUpdate = true; this.pm.visible = n > 0;
  }
  // pražce s upevněním; kreslí se jen kolem kamery. Betonový se ke středu a ke koncům snižuje, dřevěný je rovný; štěrk leží až po hranu a místy přes ni
  prazce(D) {
    this.pd = D; { const K = new Map(); for (let i = 0; i < D.length; i += 4) { const k = Math.floor(D[i] / 16) + ',' + Math.floor(D[i + 2] / 16); let b = K.get(k); if (!b) K.set(k, b = { id: K.size, L: [], box: new THREE.Box3() }); b.L.push(i); b.box.expandByPoint(new THREE.Vector3(D[i], D[i + 1], D[i + 2])); } this.pK = [...K.values()]; for (const k of this.pK) { k.box.min.x -= 1.4; k.box.min.z -= 1.4; k.box.min.y -= .3; k.box.max.x += 1.4; k.box.max.z += 1.4; k.box.max.y += .2; } }
    const p = [], n = [], c = [], I = []; const plocha = (Q, col) => { const o = p.length / 3, u = Q[1].map((v, i) => v - Q[0][i]), v = Q[3].map((w, i) => w - Q[0][i]), N = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], L = Math.hypot(...N); for (const q of Q) { p.push(...q); n.push(...N.map(q => q / L)); c.push(...col); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); };
    const kv = (w, h, d, x, y, z, w2, col) => { const a = w / 2, b = w2 / 2, e = d / 2, Q = [[-a, y, e], [a, y, e], [a, y + h, b], [-a, y + h, b], [a, y, -e], [-a, y, -e], [-a, y + h, -b], [a, y + h, -b]].map(q => [q[0] + x, q[1], q[2] + z]); for (const f of [[0, 1, 2, 3], [4, 5, 6, 7], [1, 4, 7, 2], [5, 0, 3, 6], [3, 2, 7, 6]]) plocha(f.map(i => Q[i]), col); };
    const B = [-1.2, -.95, -.6, 0, .6, .95, 1.2], H = [-.205, -.172, -.170, -.196, -.170, -.172, -.205], S = [.085, .095, .095, .082, .095, .095, .085], G_ = [.228, .212, .174]; for (let i = 0; i < 6; i++) { const a = B[i], b = B[i + 1], ya = H[i], yb = H[i + 1], sa = S[i], sb = S[i + 1]; plocha([[a, ya, sa], [b, yb, sb], [b, yb, -sb], [a, ya, -sa]], G_); plocha([[a, -.30, sa + .055], [b, -.30, sb + .055], [b, yb, sb], [a, ya, sa]], G_); plocha([[b, -.30, -sb - .055], [a, -.30, -sa - .055], [a, ya, -sa], [b, yb, -sb]], G_); }
    for (const s of [1, -1]) plocha([[s * 1.2, -.30, s * .14], [s * 1.2, -.30, -s * .14], [s * 1.2, H[0], -s * S[0]], [s * 1.2, H[0], s * S[0]]], G_); for (const s of [-.7535, .7535]) for (const t of [-.11, .11]) kv(.09, .05, .12, s + t, -.17, 0, .08, [.12, .085, .065]);
    const g = this.pg = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(p), 3)); g.setAttribute('nn', new THREE.BufferAttribute(new Float32Array(n), 3)); g.setAttribute('col', new THREE.BufferAttribute(new Float32Array(c), 3)); g.setIndex(I); this.pt = I.length / 3; this.pmax = 1600; g.setAttribute('iP', new THREE.InstancedBufferAttribute(new Float32Array(this.pmax * 4), 4).setUsage(THREE.DynamicDrawUsage)); g.instanceCount = 0;
    const T = this.W.pov.T, m = mat(this.U, HGLSL + `in vec3 nn,col; in vec4 iP; out vec3 vP,vN,vC,vL; flat out vec2 vS; void main(){ float dr=step(50.,iP.w),w=iP.w-100.*dr,a=cos(w),b=sin(w); vec3 q=position; if(dr>.5&&q.y<-.165){ q.y=q.y<-.25?q.y:-.168; q.z=sign(q.z)*.115; } vec3 p=vec3(b*q.x-a*q.z,q.y,a*q.x+b*q.z)+iP.xyz; vP=p; vN=vec3(b*nn.x-a*nn.z,nn.y,a*nn.x+b*nn.z); vC=dr>.5&&col.x>.2?vec3(.078,.060,.046):col; vL=q; vS=vec2(fract(iP.x*7.3+iP.z*3.1),dr); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`, VZOR + WX + `in vec3 vP,vN,vC,vL; flat in vec2 vS; void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; Mat m; m.n=normalize(vN); vec2 q=vL.xz+vS.x*7.,x=dFdx(vL.xz),y=dFdy(vL.xz); vec3 b=pB(q,23.,1.3,x,y); m.a=vC*mix(vec3(1.),b,.8)*(.78+.40*vS.x); float vl=vn(vec2(vL.x*3.,vL.z*60.)+vS.x*31.); m.a*=mix(1.,.62+.76*vl,vS.y);
 m.a=mix(m.a,vec3(.13,.09,.065),.45*(1.-smoothstep(.0,.35,abs(abs(vL.x)-.75)))); vec3 kb=pB(vP.xz,6.,${STERK_M},dFdx(vP.xz),dFdy(vP.xz)); float kv=clamp((-.196-vL.y)/.05,0.,1.)*.9+smoothstep(.055,.125,abs(vL.z))*.42+smoothstep(.85,1.2,abs(vL.x))*.50,ks=smoothstep(.60,.68,kv+(vn(vP.xz*17.)-.5)*.55+(vn(vP.xz*5.)-.5)*.35); m.a=mix(m.a,${STERK_A}*kb,ks);      /* kameny přes hranu pražce */
 m.r=.9; m.f0=.04; m.ao=textureLod(tAO,heroUv(vP),0.).r*mix(.55,1.,smoothstep(-.26,-.19,vL.y)); m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=0.; float rf; wx(m,vP,.8,0.,0.,rf); fin(lit(m,vP,V,vP.y),vP,0.); }`, { tPB: T.tPB, tPN: T.tPN }, { defines: { SHQ: this.q.shq } });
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
