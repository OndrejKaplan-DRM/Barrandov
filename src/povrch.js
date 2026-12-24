// Povrch ze zaměřených ploch: silnice, chodníky, obrubníky a zeleň jako síť se skutečnými hranami, tři úrovně podrobnosti
import { bloky, obal, pevna, slij } from './slij.js';
import * as THREE from 'three';
import * as A from './assets.js';
import { mat, WX } from './spolecne.js';
import { rozbalPovrch as rozbal } from './rozbal.js';

export const BUNKA = 128;
// materiály v pořadí tools/gen2/mat.py: albedo (lineární), drsnost | vrstva, velikost dlaždice m, kontrast, normála | podíl odstínu ze snímku, zpevněné, vozovka, prosvítání | druhá vrstva, její podíl, otočený vzorek, velké skvrny
const MT = [
  ['trava', .088, .112, .046, .95, 8, 2, .9, 1, 1, 0, 0, .5, 22, .45, 1, .5],
  ['louka', .118, .122, .056, .95, 9, 2, .8, 1, 1, 0, 0, .5, 8, .5, 1, .6],
  ['les', .108, .079, .046, .95, 10, 2, 1, 1.2, .22, 0, 0, .1, 11, .5, 1, .6], // listí: letní snímek ukazuje koruny, ne zem, proto skoro bez jeho odstínu
  ['pole', .16, .115, .07, .95, 19, 3, 1, 1.2, 1, 0, 0, .1, 9, .35, 1, .5],
  ['hlina', .17, .125, .08, .94, 19, 3, 1, 1, .7, .3, 0, 0, 7, .3, 1, .5],
  ['asfalt', .168, .166, .161, .79, 1, 4.04, .9, .5, .7, 1, 1, 0, 23, .22, 1, .3],
  ['chodnik', .216, .211, .201, .82, 1, 4.04, .8, .5, .7, 1, 0, 0, 23, .25, 1, .3],
  ['ikona', .235, .228, .212, .85, 2, 1.92, 1, 1, .5, 1, 0, 0, 2, 0, 0, .25],
  ['parketa', .235, .215, .195, .85, 3, 2.4, 1, 1, .6, 1, 0, 0, 3, 0, 0, .25],
  ['dlazdice', .27, .26, .24, .85, 4, 2, .8, .8, .5, 1, 0, 0, 4, 0, 0, .3],
  ['kostky', .20, .193, .183, .8, 5, 2, 1, 1.2, .5, 1, 0, 0, 5, 0, 0, .3],
  ['beton', .32, .31, .285, .87, 12, 2.7, .6, .45, .4, 1, 0, 0, 23, .25, 1, .4],
  ['mlat', .27, .235, .18, .93, 7, 2, .9, .9, .8, .8, 0, 0, 19, .4, 1, .4],
  ['sterk', .150, .141, .130, .92, 6, 2, 1.1, 1.3, .4, .4, 0, 0, 6, .3, 1, .3],
  ['pisek', .42, .34, .22, .94, 16, 2.07, .8, .8, .4, .3, 0, 0, 16, .3, 1, .3],
  ['tartan', .215, .092, .073, .9, 17, 2, .5, .5, .8, 1, 0, 0, 17, .3, 1, .2],
  ['umela', .075, .128, .060, .95, 22, 2, .4, .5, .6, .6, 0, .2, 22, .3, 1, .2],
  ['obrubnik', .33, .32, .295, .82, 23, 1, .6, .4, 0, 1, 0, 0, 12, .3, 1, .4],
  ['lem', .27, .26, .24, .85, 23, 1, .6, .4, 0, 1, 0, 0, 12, .3, 1, .4],
  ['bila', .60, .60, .57, .62, 1, 4.04, .3, .4, 0, 1, 1, 0, 1, .4, 1, .1],
  ['zluta', .58, .40, .05, .62, 1, 4.04, .3, .4, 0, 1, 1, 0, 1, .4, 1, .1],
  ['dno', .07, .07, .05, .9, 19, 3, .6, .6, .5, .3, 0, 0, 7, .5, 1, .4],
  ['travnata_trat', .055, .105, .022, .95, 8, 1.6, .9, 1, .3, 0, 0, .5, 22, .3, 1, .3],
  ['tvarnice', .18, .18, .13, .9, 4, 1.2, 1, 1, .5, .7, 0, 0, 8, .4, 0, .3],
  ['hmat', .36, .10, .06, .8, 23, 1, .5, .4, 0, 1, 0, 0, 12, .2, 1, .2],
  ['modra', .07, .17, .45, .62, 1, 4.04, .3, .4, 0, 1, 1, 0, 1, .4, 1, .1],
  ['trat_asfalt', .146, .144, .139, .84, 1, 4.04, .9, .5, .3, 1, 1, 0, 23, .22, 1, .3],
  ['antuka', .285, .132, .064, .94, 16, 2.07, .5, .5, .5, .6, 0, 0, 16, .3, 1, .3],
  ['koleje_panel', .22, .21, .19, .85, 23, 1.5, .8, .5, .3, 1, 1, 0, 12, .3, 1, .4],
  ['koleje_kostky', .17, .164, .156, .8, 5, 2, 1, 1.2, .3, 1, 0, 0, 5, 0, 0, .3],
  ['guma_modra', .14, .205, .26, .9, 17, 2, .4, .4, .5, 1, 0, 0, 17, .3, 1, .2],
  ['guma_okr', .38, .28, .175, .9, 17, 2, .4, .4, .5, 1, 0, 0, 17, .3, 1, .2],
  ['guma_zelena', .13, .21, .155, .9, 17, 2, .4, .4, .5, 1, 0, 0, 17, .3, 1, .2],
  ['ruzova', .262, .205, .172, .86, 3, 2.4, 1, 1, .6, 1, 0, 0, 3, 0, 0, .3],
  ['cervena', .225, .118, .088, .86, 3, 2.4, 1, 1, .6, 1, 0, 0, 3, 0, 0, .3],
  ['svetla', .285, .275, .255, .86, 3, 2.4, 1, 1, .6, 1, 0, 0, 3, 0, 0, .3],
];
export const TRIDA = Object.fromEntries(MT.map((m, i) => [m[0], i]));
export function tabulka() {
  const n = MT.length, d = new Float32Array(n * 4 * 4); MT.forEach((m, i) => { for (let k = 0; k < 16; k++) d[((k >> 2) * n + i) * 4 + (k & 3)] = m[k + 1]; });
  const t = new THREE.DataTexture(d, n, 4, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}
const PV = /* glsl */`in vec4 nr; out vec3 vP; out vec3 vN; flat out float vM; flat out float vA;
void main(){ vec4 w=modelMatrix*vec4(position.xyz,1.); vP=w.xyz; vec2 n=nr.xy; vN=vec3(n.x,sqrt(max(0.,1.-dot(n,n))),n.y); vM=nr.z*127.; vA=(nr.w*127.+128.)/256.*PI; gl_Position=projectionMatrix*viewMatrix*w; }`;
// vzorek povrchu: barva (průměr 1) a normála v rovině
export const VZOR = /* glsl */`uniform sampler2DArray tPB,tPN;
vec3 pB(vec2 p,float l,float s,vec2 x,vec2 y){ return textureGrad(tPB,vec3(p/s,l),x/s,y/s).rgb*5.5556; }
vec3 pNR(vec2 p,float l,float s,vec2 x,vec2 y){ vec3 t=textureGrad(tPN,vec3(p/s,l),x/s,y/s).rgb*2.-1.; return vec3(t.xy*uEfB.x,t.z*uEfA.w); }      // sklon povrchu a odchylka drsnosti
vec2 pN(vec2 p,float l,float s,vec2 x,vec2 y){ return pNR(p,l,s,x,y).xy; }
`;
// hranice nepravidelných buněk (Worley): malé číslo = trhlina
const TRHLINY = /* glsl */`float hrana(vec2 p){ vec2 i=floor(p),f=fract(p); float a=8.,b=8.; for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){ vec2 g=vec2(x,y),d=g+h22(i+g)-f; float l=dot(d,d); if(l<a){ b=a; a=l; } else if(l<b)b=l; } return sqrt(b)-sqrt(a); }
`;
const PF = VZOR + WX + TRHLINY + /* glsl */`in vec3 vP; in vec3 vN; flat in float vM; flat in float vA; uniform sampler2D tMT,tOd;
void main(){ int id=int(vM+.5); vec4 c0=texelFetch(tMT,ivec2(id,0),0),c1=texelFetch(tMT,ivec2(id,1),0),c2=texelFetch(tMT,ivec2(id,2),0),c3=texelFetch(tMT,ivec2(id,3),0);
 vec3 V=uCam-vP; float dist=length(V); V/=dist; vec3 N=normalize(vN); bool svis=N.y<.35; vec2 q=svis?vec2(dot(vP.xz,normalize(vec2(-N.z,N.x)+1e-5)),vP.y):vP.xz; float cs=cos(vA),sn=sin(vA); vec2 T=vec2(cs,sn); if(!svis)q=vec2(dot(q,T),dot(q,vec2(-sn,cs))); vec2 gx=dFdx(q),gy=dFdy(q);
 vec2 hu=heroUv(vP); vec3 od=texture(tOd,hu).rgb*2.; float ao=textureLod(tAO,hu,0.).r;
 vec3 b=pB(q,c1.x,c1.y,gx,gy),nn=pNR(q,c1.x,c1.y,gx,gy);
 { mat2 R=mat2(.80,.60,-.60,.80); vec2 q2=R*q*.61+3.7,x2=R*gx*.61,y2=R*gy*.61; vec3 b2=pB(q2,c3.x,c1.y,x2,y2),n2=pNR(q2,c3.x,c1.y,x2,y2); float mx=c3.y*mix(1.,smoothstep(.30,.70,vn(vP.xz*.23+c1.x*7.)),.8); b=mix(b,b2,mx); nn=mix(nn,vec3(transpose(R)*n2.xy,n2.z),mx); }
 float far=smoothstep(35.,170.,dist); b=mix(vec3(1.),b,c1.z*mix(1.,.45,far)*(c2.z>.5?mix(1.,.42,smoothstep(5.,38.,dist)):1.));          // vozovka je na uličních fotkách od pár metrů hladká
 float skv=fbm(vP.xz*.11)*.6+vn(vP.xz*.027+3.)*.4;
 vec3 a=c0.rgb*b*(1.+(skv-.5)*c3.w); a*=mix(vec3(1.),od,c2.x); float r=c0.a,pv=c2.y,road=c2.z; float k=smoothstep(60.,8.,dist);
 // vozovka: vyjeté stopy, záplaty a zalévané spáry
 if(road>.5&&id!=28){ a*=mix(vec3(1.),pB(q,7.,1.7,gx,gy),.62*k+.08); float sp=vn(vP.xz*vec2(.9,.9)); a*=1.-.06*smoothstep(.55,.9,sp); if(id==5||id==26){ float z=vn(vP.xz*.045+11.); a*=mix(1.,.93,smoothstep(.70,.74,z)); vec2 u=vP.xz*.16+vec2(vn(vP.xz*.5),vn(vP.xz*.5+7.))*.35; float tr=abs(vn(u*1.7)-.5),kde=smoothstep(.62,.74,vn(vP.xz*.031+5.)); a*=mix(1.,.80,smoothstep(.006,.001,tr)*smoothstep(45.,15.,dist)*kde); }
  if(id==19||id==20||id==25){ vec3 as=vec3(.150,.147,.141)*b; float od_=vn(vP.xz*7.3)*.5+vn(vP.xz*23.)*.3+vn(vP.xz*1.9)*.35; a=mix(a,as,smoothstep(.62,.80,od_)*.75); r=mix(r,.86,.4); } }
 if(!svis&&(id==5||id==6||id==26)){ float bd=length(gx)+length(gy);      // stáří asfaltu podle uličních fotek: skoro hladký, ojedinělé záplaty, podélná spára, krátké přerušované trhliny
  vec2 g=vec2(17.,3.3),qz=vec2(q.x+7.3*floor(q.y/3.3),q.y),iz=floor(qz/g),lz=(fract(qz/g)-.5)*g,rz=vec2(1.1+4.6*h21(iz+7.3),.45+.75*h21(iz+3.1)); float dz=max(abs(lz.x)-rz.x,abs(lz.y)-rz.y),zap=step(.90,h21(iz+.5)); a*=mix(1.,mix(.80,1.10,h21(iz+9.9)),smoothstep(.012+bd,-.012-bd,dz)*zap); a*=mix(1.,.62,(1.-smoothstep(.010,.010+bd*1.5,abs(dz)))*zap*smoothstep(.25,.03,bd));
  float sk1=vn(vP.xz*1.7+40.)*.7+vn(vP.xz*5.1)*.3; a*=1.-.10*smoothstep(.66,.88,sk1); a*=.965+.07*fbm(vP.xz*.33+2.);
#if SHQ>1
  float bl=smoothstep(.075,.010,bd); vec2 kz=vec2(vn(vP.xz*1.3),vn(vP.xz*1.3+17.))+.5*vec2(vn(vP.xz*4.7+3.),vn(vP.xz*4.7+31.)); float e1=hrana(vP.xz*.19+kz*.34),pr=smoothstep(.50,.62,vn(vP.xz*1.1+50.)),k1=smoothstep(.66,.74,vn(vP.xz*.031+5.)); a*=mix(1.,.66,(1.-smoothstep(.0014,.0014+bd*.19,e1))*pr*k1*bl);
#endif
 }
 if(!svis&&(id==9||id==8||id==7)){ float s_=id==9?.30:id==7?.50:.40,bd=length(gx)+length(gy),bl=smoothstep(.16,.02,bd); vec2 u=q/s_,iu=floor(u),fu=.5-abs(fract(u)-.5); float e=min(fu.x,fu.y)*s_,h=h21(iu+.5),moh=smoothstep(.52,.72,vn(vP.xz*.35+9.)); if(id==9)a*=mix(1.,.84+.28*h,bl); a*=1.-.22*smoothstep(.55,.85,vn(vP.xz*.9+13.)*.6+vn(vP.xz*3.7)*.4); if(id==9){ float sp=(1.-smoothstep(.003,.003+bd,e))*bl; a=mix(a,mix(a*.40,vec3(.060,.075,.030),moh*.7),sp); } }
// obrubníky: spára po metru
 if(id==17||id==18){ float w=fwidth(q.x),j=abs(fract(q.x/(id==17?1.:.5)+.5)-.5)*(id==17?1.:.5); a*=mix(1.,.45,(1.-smoothstep(.004,.004+w,j))*smoothstep(28.,12.,dist)); a*=.86+.28*vn(q*vec2(.9,3.)); }
 if(id==24&&!svis){ vec2 h=fract(q/.05)-.5; float w=fwidth(q.x)/.05; float dm=smoothstep(.34,.20,length(h)); a*=1.+(dm-.35)*.35*smoothstep(.9,.3,w); }
 if(id==13){ a*=mix(vec3(1.),vec3(1.12,.95,.80),smoothstep(.4,.8,skv)); }
 bool zel=id==0||id==1||id==2||id==22; if(zel&&id!=2)a=mix(a,seasonG(a,vP.xz),.75); if(id==2){ float f=dot(a,vec3(.3,.6,.1)); a=mix(f*vec3(1.30,1.0,.56),f*vec3(.85,1.20,.46),smoothstep(.40,.66,skv)*step(uSeason,2.6)); }
 if(id==22){ float z=vn(vP.xz*.8+3.)*.5+vn(vP.xz*2.9)*.3+vn(vP.xz*7.)*.2*k+.1*(1.-k),l=dot(a,vec3(.3,.6,.1)); a=mix(a,l*mix(vec3(1.42,1.02,.46),vec3(1.30,1.16,.42),smoothstep(.5,.7,vn(vP.xz*.5+8.)))*(.80+.45*z),smoothstep(.50,.74,z)*.55); }          // rozchodníky mezi kolejemi: zelená s rezavými polštáři
 vec3 nt=svis?vec3(nn.x*normalize(vec2(-N.z,N.x)+1e-5).x,nn.y,nn.x*normalize(vec2(-N.z,N.x)+1e-5).y):vec3(T.x*nn.x+sn*nn.y,0.,T.y*nn.x-cs*nn.y); N=normalize(N+nt*c1.w*k*.9);
 Mat m; m.a=max(a,vec3(.004)); m.n=N; m.r=r; m.f0=.04; m.ao=(ao*.94+.06)*mix(1.,clamp(dot(b,vec3(.33))*.5+.55,.6,1.),k); m.em=vec3(0); m.sh=1.; m.sss=c2.w; m.so=0.; float rf; wx(m,vP,pv,road,smoothstep(.985,.9995,normalize(vN).y),rf); m.r=clamp(m.r+nn.z*mix(.55,.95,pv)*k*(1.-min(rf*1.4,1.)),.05,1.); vec3 c=lit(m,vP,V,vP.y); fin(c,vP,rf); }`;

const S3 = new THREE.Vector3(1 / 500, 1 / 200, 1 / 500);
export function geom(g) { const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.BufferAttribute(g.P, 4)); b.setAttribute('nr', new THREE.BufferAttribute(g.N, 4, true)); b.setIndex(new THREE.BufferAttribute(g.I, 1)); b.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9); return b; }

export class Povrch {
  constructor(W) { this.W = W; this.q = W.q; this.U = W.U; this.cells = new Map(); this.bl = new Map(); this.nacita = 0; }
  async load() {
    const [j, b, vj] = await Promise.all([A.json('povrch.json'), A.bin('povrch2.bin'), A.json('povrchy.json')]); this.j = j; const S = vj.S, n = vj.vrstvy.length, half = this.q.tex < 1 ? 1 : 0;
    const [tb, tod, nm, rm] = await Promise.all([A.pages('povB', Math.ceil(n / 4), S, half, n), A.raw('odstin.webp'), A.raw('povN.webp', half), A.raw('povR.webp', half)]);
    tb.wrapS = tb.wrapT = THREE.RepeatWrapping; tb.anisotropy = this.q.aniso; const N = vj.N >> half, L = new Uint8Array(N * N * 4 * n).fill(255), vrstva = (im, k, l) => { const ox = (k % 8) * N, oy = (k >> 3) * N, w = im.w; for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) L[l + (y * N + x) * 4] = im.d[((oy + y) * w + ox + x) * 4]; }; for (let k = 0; k < n; k++) { const l = k * N * N * 4; vrstva(nm, k * 2, l); vrstva(nm, k * 2 + 1, l + 1); vrstva(rm, k, l + 2); }      // sklon X, sklon Y, drsnost
    const tn = new THREE.DataArrayTexture(L, N, N, n); tn.format = THREE.RGBAFormat; tn.wrapS = tn.wrapT = THREE.RepeatWrapping; tn.generateMipmaps = true; tn.minFilter = THREE.LinearMipmapLinearFilter; tn.magFilter = THREE.LinearFilter; tn.anisotropy = this.q.aniso; tn.needsUpdate = true; A.uvolni(tn);
    const od = new THREE.DataTexture(tod.d, tod.w, tod.h, THREE.RGBAFormat); od.generateMipmaps = true; od.minFilter = THREE.LinearMipmapLinearFilter; od.magFilter = THREE.LinearFilter; od.needsUpdate = true;
    this.T = { tPB: { value: tb }, tPN: { value: tn }, tOd: { value: od }, tMT: { value: tabulka() } }; this.m = mat(this.U, PV, PF, this.T, { defines: { SHQ: this.q.shq } });
    const u8 = new Uint8Array(b); for (const [i, jj, o, y0, y1] of j.bunky) { const g = rozbal(u8, o), x = i * BUNKA, z = jj * BUNKA, m = new THREE.Mesh(geom(g), this.m); m.matrixAutoUpdate = false; m.matrix.makeScale(S3.x, S3.y, S3.z).setPosition(x, -32768 / 200, z); m.matrixWorld.copy(m.matrix); m.frustumCulled = false; m.renderOrder = 5; this.W.scene.add(m);
      const c = { i, j: jj, x, z, m, g: [null, null, m.geometry], l: 2, box: new THREE.Box3(new THREE.Vector3(x, y0 - 1.5, z), new THREE.Vector3(x + BUNKA, y1 + .5, z + BUNKA)), cx: x + 64, cz: z + 64, cy: (y0 + y1) / 2, d: 1e9 }; this.cells.set(i + ',' + jj, c); }
    // vzdálená krajina: bloky 4 × 4 buněk v jedné dávce, dokud je celý blok v hrubé úrovni
    this.dalka = bloky([...this.cells.values()], 4).map(L => { const box = obal(L), o = new THREE.Vector3(L[0].x, 0, L[0].z), m = pevna(slij(L.map(c => ({ g: c.g[2], M: c.m.matrix })), o), this.m, o, 5); m.visible = false; this.W.scene.add(m); return { L, box, m }; });
    this.nejdal().catch(e => console.warn('dálka povrchu', e)); return this;
  }
  // ještě hrubší bloky pro velkou vzdálenost (tools/gen2/daleko.mjs, odchylka do 1 m)
  async nejdal() {
    const s = await A.sklad('p_dalka'); for (const b of this.dalka) {
      const a = Math.floor(b.L[0].i / 4), c = Math.floor(b.L[0].j / 4), e = await A.zeSkladu(s, a + '_' + c); if (!e) continue; const m = b.f = new THREE.Mesh(geom(rozbal(e)), this.m);
      m.matrixAutoUpdate = false; m.matrix.makeScale(1 / 100, 1 / 200, 1 / 100).setPosition(a * 4 * BUNKA, -32768 / 200, c * 4 * BUNKA); m.matrixWorld.copy(m.matrix); m.frustumCulled = false; m.renderOrder = 5; m.visible = false; this.W.scene.add(m);
    }
  }
  // blok 2×2 buněk: podrobnější úrovně se stahují podle vzdálenosti
  async blok(k) { const [a, b] = k.split(',').map(Number); this.nacita++; try { const s = await A.sklad(`p_${a}_${b}`); const o = { s, h: 0 }; this.bl.set(k, o); for (const c of this.cells.values()) if (c.i >> 1 === a && c.j >> 1 === b) { const e = await A.zeSkladu(s, `t1_${c.i}_${c.j}`); if (e) c.g[1] = geom(rozbal(e)); c.b = o; } } catch (e) { console.warn('povrch', k, e); this.bl.set(k, null); } finally { this.nacita--; } }
  async jemna(c) { c.r = 1; try { const e = await A.zeSkladu(c.b.s, `t0_${c.i}_${c.j}`); if (e) { const g = rozbal(e); c.g[0] = geom(g); c.tin = g; c.gr = null; this.onJemna?.(c, true); } } catch (e) { console.warn('povrch', c.i, c.j, e); } }
  update(P) {
    const q = this.q, D0 = q.near, D1 = q.near * 2.6 + 160; let n = this.nacita; const chce = [];
    for (const c of this.cells.values()) { const dx = Math.max(0, Math.abs(P.x - c.cx) - 64), dz = Math.max(0, Math.abs(P.z - c.cz) - 64), dy = Math.max(0, P.y - c.cy - 12), d = c.d = Math.hypot(dx, dz, dy); if (d < D1 + 60 && !c.b) { const k = (c.i >> 1) + ',' + (c.j >> 1); if (!this.bl.has(k)) chce.push([d, k]); }
      if (c.b && d < D0 + 25 && !c.r) this.jemna(c); if (c.r && d > D0 * 1.6 + 60) { c.g[0]?.dispose(); c.g[0] = null; c.tin = c.gr = null; c.r = 0; this.onJemna?.(c, false); } const l = d < D0 && c.g[0] ? 0 : d < D1 && c.g[1] ? 1 : 2; if (l !== c.l) { c.l = l; c.m.geometry = c.g[l]; } }
    chce.sort((a, b) => a[0] - b[0]); for (const [, k] of chce) { if (n >= q.par + 1) break; if (this.bl.has(k)) continue; this.bl.set(k, undefined); n++; this.blok(k); }
  }
  cull(fr, P) { for (const b of this.dalka) { const v = fr.intersectsBox(b.box), celek = v && b.L.every(c => c.l === 2), dal = celek && !!b.f && b.box.distanceToPoint(P) > this.q.dalka; if (b.f) b.f.visible = dal; b.m.visible = celek && !dal; for (const c of b.L) c.m.visible = v && !celek && fr.intersectsBox(c.box); } }
  // přesná výška na síti; bez podrobné úrovně null
  presne(x, z) {
    const c = this.cells.get(Math.floor(x / BUNKA) + ',' + Math.floor(z / BUNKA)); if (!c?.tin) return null; const g = c.tin, P = g.P, I = g.I, K = 32, u = (x - c.x) * 500, v = (z - c.z) * 500, s = BUNKA * 500 / K;
    if (!c.gr) { const H = Array.from({ length: K * K }, () => []); for (let t = 0; t < g.t; t++) { const a = I[t * 3] * 4, b = I[t * 3 + 1] * 4, d = I[t * 3 + 2] * 4, D = (P[b] - P[a]) * (P[d + 2] - P[a + 2]) - (P[d] - P[a]) * (P[b + 2] - P[a + 2]); if (Math.abs(D) < 40) continue; const x0 = Math.min(P[a], P[b], P[d]) / s | 0, x1 = Math.min(K - 1, Math.max(P[a], P[b], P[d]) / s | 0), z0 = Math.min(P[a + 2], P[b + 2], P[d + 2]) / s | 0, z1 = Math.min(K - 1, Math.max(P[a + 2], P[b + 2], P[d + 2]) / s | 0); for (let j = z0; j <= z1; j++) for (let i = x0; i <= x1; i++) H[j * K + i].push(t); } c.gr = H.map(h => Uint16Array.from(h)); }
    const h = c.gr[Math.min(K - 1, v / s | 0) * K + Math.min(K - 1, u / s | 0)]; let best = null, m = -1; for (const t of h) { const a = I[t * 3] * 4, b = I[t * 3 + 1] * 4, d = I[t * 3 + 2] * 4, bx = P[b] - P[a], bz = P[b + 2] - P[a + 2], cx = P[d] - P[a], cz = P[d + 2] - P[a + 2], D = bx * cz - cx * bz, px = u - P[a], pz = v - P[a + 2], e = (px * cz - cx * pz) / D, f = (bx * pz - px * bz) / D; if (e < -.0005 || f < -.0005 || e + f > 1.0005) continue; const y = (P[a + 1] + e * (P[b + 1] - P[a + 1]) + f * (P[d + 1] - P[a + 1])) / 200 - 32768 / 200; if (best === null || y > best) { best = y; m = g.N[a + 2]; } }
    this.mat = m; return best;
  }
}
