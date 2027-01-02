// Povrch ze zaměřených ploch: silnice, chodníky, obrubníky a zeleň jako síť se skutečnými hranami, tři úrovně podrobnosti
import { bloky, obal, slij } from './slij.js';
import { naKusy, rozdel, sitKusu, vyber } from './vid/kusy.js';
import * as THREE from 'three';
import * as A from './assets.js';
import { mat, WX } from './spolecne.js';
import { rozbalPovrch as rozbal } from './rozbal.js';
import { SKALA } from './skaly.js';

export const BUNKA = 128;
// materiály v pořadí tools/gen2/mat.py: albedo (lineární), drsnost | vrstva, velikost dlaždice m, kontrast, normála | podíl odstínu ze snímku, zpevněné, vozovka, prosvítání | druhá vrstva, její podíl, otočený vzorek, velké skvrny
const MT = [
  ['trava', .088, .112, .046, .95, 8, 2, .9, 1, 1, 0, 0, .5, 22, .45, 1, .5],
  ['louka', .118, .122, .056, .95, 9, 2, .8, 1, 1, 0, 0, .5, 8, .5, 1, .6],
  ['les', .108, .079, .046, .95, 10, 2, 1, 1.2, .22, 0, 0, .1, 11, .5, 1, .6], // listí: letní snímek ukazuje koruny, ne zem, proto skoro bez jeho odstínu
  ['pole', .16, .115, .07, .95, 19, 3, 1, 1.2, 1, 0, 0, .1, 9, .35, 1, .5],
  ['hlina', .17, .125, .08, .94, 19, 3, 1, 1, .7, .3, 0, 0, 7, .3, 1, .5],
  ['asfalt', .222, .224, .226, .79, 1, 4.04, .9, .5, .5, 1, 1, 0, 23, .22, 1, .16],
  ['chodnik', .216, .211, .201, .82, 1, 4.04, .8, .5, .7, 1, 0, 0, 23, .25, 1, .3],
  ['ikona', .240, .228, .211, .85, 2, 1.92, 1, 1, .5, 1, 0, 0, 2, 0, 0, .25],
  ['parketa', .235, .215, .195, .85, 3, 2.4, 1, 1, .6, 1, 0, 0, 3, 0, 0, .25],
  ['dlazdice', .27, .26, .24, .85, 4, 2, .8, .8, .5, 1, 0, 0, 4, 0, 0, .3],
  ['kostky', .20, .193, .183, .8, 5, 2, 1, 1.2, .5, 1, 0, 0, 5, 0, 0, .3],
  ['beton', .315, .31, .293, .87, 12, 2.7, .6, .45, .4, 1, 0, 0, 23, .25, 1, .4],
  ['mlat', .27, .235, .18, .93, 7, 2, .9, .9, .8, .8, 0, 0, 19, .4, 1, .4],
  ['sterk', .101, .097, .090, .92, 6, 3, 1.25, 1.5, .25, .4, 0, 0, 6, .3, 1, .3],
  ['pisek', .42, .34, .22, .94, 16, 2.07, .8, .8, .4, .3, 0, 0, 16, .3, 1, .3],
  ['tartan', .215, .092, .073, .9, 17, 2, .5, .5, .8, 1, 0, 0, 17, .3, 1, .2],
  ['umela', .075, .128, .060, .95, 22, 2, .4, .5, .6, .6, 0, .2, 22, .3, 1, .2],
  ['obrubnik', .264, .240, .216, .82, 23, 1, .6, .4, 0, 1, 0, 0, 12, .3, 1, .4],
  ['lem', .27, .26, .24, .85, 23, 1, .6, .4, 0, 1, 0, 0, 12, .3, 1, .4],
  ['bila', .60, .60, .57, .62, 1, 4.04, .3, .4, 0, 1, 1, 0, 1, .4, 1, .1],
  ['zluta', .58, .40, .05, .62, 1, 4.04, .3, .4, 0, 1, 1, 0, 1, .4, 1, .1],
  ['dno', .07, .07, .05, .9, 19, 3, .6, .6, .5, .3, 0, 0, 7, .5, 1, .4],
  ['travnata_trat', .064, .105, .026, .95, 8, 1.6, .9, 1, .3, 0, 0, .5, 22, .3, 1, .3],
  ['tvarnice', .18, .18, .13, .9, 4, 1.2, 1, 1, .5, .7, 0, 0, 8, .4, 0, .3],
  ['hmat', .36, .10, .06, .8, 23, 1, .5, .4, 0, 1, 0, 0, 12, .2, 1, .2],
  ['modra', .07, .17, .45, .62, 1, 4.04, .3, .4, 0, 1, 1, 0, 1, .4, 1, .1],
  ['trat_asfalt', .158, .158, .157, .84, 1, 4.04, .9, .5, .3, 1, 1, 0, 23, .22, 1, .3],
  ['antuka', .285, .132, .064, .94, 16, 2.07, .5, .5, .5, .6, 0, 0, 16, .3, 1, .3],
  ['koleje_panel', .22, .21, .19, .85, 23, 1.5, .8, .5, .3, 1, 1, 0, 12, .3, 1, .4],
  ['koleje_kostky', .17, .164, .156, .8, 5, 2, 1, 1.2, .3, 1, 0, 0, 5, 0, 0, .3],
  ['guma_modra', .14, .205, .26, .9, 17, 2, .4, .4, .5, 1, 0, 0, 17, .3, 1, .2],
  ['guma_okr', .38, .28, .175, .9, 17, 2, .4, .4, .5, 1, 0, 0, 17, .3, 1, .2],
  ['guma_zelena', .13, .21, .155, .9, 17, 2, .4, .4, .5, 1, 0, 0, 17, .3, 1, .2],
  ['ruzova', .262, .205, .172, .86, 3, 2.4, 1, 1, .6, 1, 0, 0, 3, 0, 0, .3],
  ['cervena', .225, .118, .088, .86, 3, 2.4, 1, 1, .6, 1, 0, 0, 3, 0, 0, .3],
  ['svetla', .285, .275, .255, .86, 3, 2.4, 1, 1, .6, 1, 0, 0, 3, 0, 0, .3],
  ['koleje_cihla', .112, .103, .083, .86, 3, 2.4, 1.1, 1.1, .3, 1, 0, 0, 3, 0, 0, .45],
  ['zlab', .118, .108, .088, .92, 12, 2.7, .9, .7, .2, 1, 0, 0, 7, .4, 1, .55], // starý beton podél trati, zanesený hlínou a mechem
];
// reliéf zblízka: hloubka spár v m (výšky povH.webp), zesílení sklonu, ztmavení prohlubní
const RELIEF = { ikona: [.011, 1.5, .35], parketa: [.008, 1.7, .4], dlazdice: [.009, 1.5, .4], kostky: [.017, 1.7, .55], koleje_kostky: [.017, 1.7, .55], ruzova: [.008, 1.7, .4], cervena: [.008, 1.7, .4], svetla: [.008, 1.7, .4], koleje_cihla: [.008, 1.7, .5], sterk: [.022, 1.5, .55], mlat: [.01, 1.4, .4], tvarnice: [.016, 1.5, .55], asfalt: [0, 1.5, .06], chodnik: [0, 1.5, .08], trat_asfalt: [0, 1.5, .08], beton: [0, 1.4, .2], hlina: [.008, 1.3, .35], pole: [.012, 1.3, .4], les: [.012, 1.2, .4], pisek: [.01, 1.2, .3], antuka: [.004, 1.2, .2], dno: [.01, 1.2, .4] };
/** Štěrk trati pro pražce a estakády (stavby.js): barva a velikost dlaždice vzorku. */
export const STERK_A = `vec3(${MT.find(m => m[0] === 'sterk').slice(1, 4)})`, STERK_M = MT.find(m => m[0] === 'sterk')[6].toFixed(1);
export const TRIDA = Object.fromEntries(MT.map((m, i) => [m[0], i]));
export function tabulka() {
  const n = MT.length, d = new Float32Array(n * 4 * 5); MT.forEach((m, i) => { for (let k = 0; k < 16; k++) d[((k >> 2) * n + i) * 4 + (k & 3)] = m[k + 1]; d.set(RELIEF[m[0]] || [0, 1.15, .2], (4 * n + i) * 4); });
  const t = new THREE.DataTexture(d, n, 5, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}
// okolí hráče: podíl trávníku a obrubníku v okruhu asi 40 cm (plní trava.js); než je hotové, prázdné
const prazdna = () => { const t = new THREE.DataTexture(new Uint8Array(4), 1, 1); t.needsUpdate = true; return t; };
// vSE u asfaltu: staničení v ulici a odstup od její osy v metrech (tools/gen2/tin.py podel_vozovky), vO = ulice osu má
const PV = /* glsl */`in vec4 nr; in float st; out vec3 vP; out vec3 vN; out vec2 vSE; flat out float vM; flat out float vA; flat out float vO;
void main(){ vec4 w=modelMatrix*vec4(position.xyz,1.); vP=w.xyz; vec2 n=nr.xy; vN=vec3(n.x,sqrt(max(0.,1.-dot(n,n))),n.y); vM=nr.z*127.; float an=nr.w*127.; bool as=abs(vM-5.)<.5||abs(vM-26.)<.5; vO=as&&an>-126.5?1.:0.; vA=as?0.:(an+128.)/256.*PI; vSE=vec2(st,an)*.125; gl_Position=projectionMatrix*viewMatrix*w; }`;
// vzorek povrchu: barva (průměr 1) a normála v rovině
export const VZOR = /* glsl */`uniform sampler2DArray tPB,tPN;
vec3 pB(vec2 p,float l,float s,vec2 x,vec2 y){ return textureGrad(tPB,vec3(p/s,l),x/s,y/s).rgb*5.5556; }
vec3 pNR(vec2 p,float l,float s,vec2 x,vec2 y){ vec3 t=textureGrad(tPN,vec3(p/s,l),x/s,y/s).rgb*2.-1.; return vec3(t.xy*uEfB.x,t.z*uEfA.w); }      // sklon povrchu a odchylka drsnosti
vec2 pN(vec2 p,float l,float s,vec2 x,vec2 y){ return pNR(p,l,s,x,y).xy; }
`;
// hranice nepravidelných buněk (Worley): malé číslo = trhlina
const TRHLINY = /* glsl */`float hrana(vec2 p){ vec2 i=floor(p),f=fract(p); float a=8.,b=8.; for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){ vec2 g=vec2(x,y),d=g+h22(i+g)-f; float l=dot(d,d); if(l<a){ b=a; a=l; } else if(l<b)b=l; } return sqrt(b)-sqrt(a); }
`;
const PF = VZOR + WX + TRHLINY + SKALA + /* glsl */`in vec3 vP; in vec3 vN; in vec2 vSE; flat in float vM; flat in float vA; flat in float vO; uniform sampler2D tMT,tOd,tHr; uniform vec4 uHr;
void main(){ int id=int(vM+.5); vec4 c0=texelFetch(tMT,ivec2(id,0),0),c1=texelFetch(tMT,ivec2(id,1),0),c2=texelFetch(tMT,ivec2(id,2),0),c3=texelFetch(tMT,ivec2(id,3),0),c4=texelFetch(tMT,ivec2(id,4),0);
 vec3 V=uCam-vP; float dist=length(V); V/=dist; vec3 N=normalize(vN); bool svis=N.y<.35; vec2 q=svis?vec2(dot(vP.xz,normalize(vec2(-N.z,N.x)+1e-5)),vP.y):vP.xz; float cs=cos(vA),sn=sin(vA); vec2 T=vec2(cs,sn); if(!svis)q=vec2(dot(q,T),dot(q,vec2(-sn,cs))); vec2 gx=dFdx(q),gy=dFdy(q),dFx=dFdx(vP.xz),dFy=dFdy(vP.xz);
 vec2 hu=heroUv(vP); vec3 od=texture(tOd,hu).rgb*2.; float ao=textureLod(tAO,hu,0.).r;
 float hv=textureGrad(tPN,vec3(q/c1.y,c1.x),gx/c1.y,gy/c1.y).a,sst=1.;
#if SHQ>1
 if(!svis&&c4.x>0.&&dist<18.&&uEfB.x>.5){ // hloubka spár: paprsek se po krocích zanořuje do reliéfu, dokud nenarazí na kámen; vyšší kámen pak stíní nižší
  float A=c4.x*smoothstep(18.,8.,dist),n_=10.,z=0.,s1=1.,z0=0.; vec2 vt=vec2(dot(V.xz,T),dot(V.xz,vec2(-sn,cs)))/max(V.y,.14),x1=gx/c1.y,y1=gy/c1.y; float z1=A; bool dole=false;
  for(int i=0;i<10;i++){ float zi=A*(float(i)+1.)/n_,h=textureGrad(tPN,vec3((q-vt*zi)/c1.y,c1.x),x1,y1).a,s_=A*(1.-h); if(!dole){ if(zi>=s_){ float a_=s1-z0,b_=zi-s_; z1=mix(z0,zi,clamp(a_/max(a_+b_,1e-6),0.,1.)); dole=true; } else { z0=zi; s1=s_; } } }
  q-=vt*z1; hv=1.-z1/max(A,1e-5); vec2 lt=vec2(dot(uSun.xz,T),dot(uSun.xz,vec2(-sn,cs)))/max(uSun.y,.10); float st=0.; for(int i=1;i<6;i++){ float zi=z1*(1.-float(i)/6.),h=textureGrad(tPN,vec3((q+lt*(z1-zi))/c1.y,c1.x),x1,y1).a; st=max(st,(zi-A*(1.-h))/A*(1.3-float(i)*.15)); } sst=1.-clamp(st*5.,0.,1.)*smoothstep(18.,9.,dist);
 }
#endif
 vec3 b=pB(q,c1.x,c1.y,gx,gy),nn=pNR(q,c1.x,c1.y,gx,gy);
 { mat2 R=mat2(.80,.60,-.60,.80); vec2 q2=R*q*.61+3.7,x2=R*gx*.61,y2=R*gy*.61; vec3 b2=pB(q2,c3.x,c1.y,x2,y2),n2=pNR(q2,c3.x,c1.y,x2,y2); float mx=c3.y*mix(1.,smoothstep(.30,.70,vn(vP.xz*.23+c1.x*7.)),.8); b=mix(b,b2,mx); nn=mix(nn,vec3(transpose(R)*n2.xy,n2.z),mx); }
 if(c2.z>.5&&id!=28||id==6){ vec3 hl=pB(q,c1.x,c1.y,vec2(c1.y*.07,0.),vec2(0.,c1.y*.07)); b=mix(b,b/max(hl,vec3(.3)),.75); b=mix(vec3(dot(b,vec3(.3,.6,.1))),b,.25); }      /* ze vzorku asfaltu jen zrno, skvrny přidává stáří ulice */
 float far=smoothstep(35.,170.,dist); b=mix(vec3(1.),b,c1.z*mix(1.,.45,far)*(c2.z>.5?mix(1.,.42,smoothstep(5.,38.,dist)):1.));          // vozovka je na uličních fotkách od pár metrů hladká
 float skv=fbm(vP.xz*.11)*.6+vn(vP.xz*.027+3.)*.4;
 vec3 a=c0.rgb*b*(1.+(skv-.5)*c3.w); if(c2.z>.5&&id!=28||id==6)od=mix(vec3(1.),mix(vec3(dot(od,vec3(.3,.6,.1))),od,.4),.55); a*=mix(vec3(1.),od,c2.x); float r=c0.a,pv=c2.y,road=c2.z; float k=smoothstep(75.,10.,dist);
 // vozovka: vyjeté stopy, záplaty a zalévané spáry
 if(road>.5&&id!=28){ { vec3 hr=pB(q,7.,1.7,gx,gy); a*=mix(vec3(1.),vec3(dot(hr,vec3(.3,.6,.1))),.30*k+.05); } float sp=vn(vP.xz*vec2(.9,.9)); a*=1.-.06*smoothstep(.55,.9,sp); if(id==5||id==26){ float z=vn(vP.xz*.045+11.); a*=mix(1.,.93,smoothstep(.70,.74,z)); vec2 u=vP.xz*.16+vec2(vn(vP.xz*.5),vn(vP.xz*.5+7.))*.35; float tr=abs(vn(u*1.7)-.5),kde=smoothstep(.62,.74,vn(vP.xz*.031+5.)); a*=mix(1.,.80,smoothstep(.006,.001,tr)*smoothstep(45.,15.,dist)*kde); }
  if(id==19||id==20||id==25){ vec3 as=vec3(.150,.147,.141)*b; float od_=vn(vP.xz*7.3)*.5+vn(vP.xz*23.)*.3+vn(vP.xz*1.9)*.35; a=mix(a,as,smoothstep(.62,.80,od_)*.75); r=mix(r,.86,.4); } }
 if(!svis&&(id==5||id==6||id==26)){ float bd=length(gx)+length(gy);      // stáří asfaltu podle uličních fotek: skoro hladký, ojedinělé záplaty, podélná spára, krátké přerušované trhliny
  vec2 qo=vO>.5?vSE+vec2(0.,40.):q,g=vec2(17.,3.3),qz=vec2(qo.x+7.3*floor(qo.y/3.3),qo.y),iz=floor(qz/g),lz=(fract(qz/g)-.5)*g,rz=vec2(1.1+4.6*h21(iz+7.3),.45+.75*h21(iz+3.1)); float dz=max(abs(lz.x)-rz.x,abs(lz.y)-rz.y),zap=step(.90,h21(iz+.5)); a*=mix(1.,mix(.76,1.12,h21(iz+9.9)),smoothstep(.012+bd,-.012-bd,dz)*zap); a*=mix(1.,.62,(1.-smoothstep(.010,.010+bd*1.5,abs(dz)))*zap*smoothstep(.25,.03,bd));
  if(vO>.5){ float s=vSE.x,e=vSE.y,t=abs(e),d=abs(mod(t,1.6)-.8),n1=vn(vec2(s*.055,floor(t/1.6)*3.+sign(e)+20.)),vl=(vn(vP.xz*3.1)-.5)*.05,kr=smoothstep(7.5,5.5,t);
   a*=1.+(.055*smoothstep(.46,.10,d)-.075*smoothstep(.42,.78,d)*(.6+.8*vn(vec2(s*1.7,e*2.+9.))))*(.25+1.1*n1)*kr; r=mix(r,r*.90,smoothstep(.46,.10,d)*kr*.7);      /* stopy kol vyhlazené, mezi nimi tmavší pruh od oleje */
   float j=floor(s/47.),h=h21(vec2(j,3.7)),c=(j+.18+.64*h21(vec2(j,9.1)))*47.,hw=.45+.95*h21(vec2(j,5.3)),pul=h21(vec2(j,7.7)),m1=(hw-abs(s-c+vl*.4))*step(h,.36); m1=min(m1,pul<.45?e+.1:pul<.7?-e+.1:9.);      // překop napříč ulicí, někdy jen v jednom pruhu
   float i=floor(s/61.+.37),h2=h21(vec2(i,13.1)),c2_=(i-.37+.25+.5*h21(vec2(i,15.9)))*61.,b2=3.+17.*h21(vec2(i,17.3)),e2=(h21(vec2(i,19.9))-.5)*7.,w2=.22+.42*h21(vec2(i,23.3)),m2=min(b2-abs(s-c2_),w2-abs(e-e2+vl*.5))*step(h2,.44);      // podélný výkop kolem sítě
   float z1=smoothstep(-bd*.6-.004,bd*.6+.004,m1),z2=smoothstep(-bd*.6-.004,bd*.6+.004,m2),t1=mix(.70,.95,h21(vec2(j,25.))),t2=mix(.74,1.10,h21(vec2(i,27.))); a=mix(a,mix(a,c0.rgb*(.86+.14*dot(b,vec3(.33))),.55)*t1,z1); a=mix(a,mix(a,c0.rgb*(.86+.14*dot(b,vec3(.33))),.55)*t2,z2);
   float l1=max(.016+.016*vn(vP.xz*6.),.0),hl=min(step(h,.36)>.5?abs(m1):9.,step(h2,.44)>.5?abs(m2):9.),za=(1.-smoothstep(l1,l1+bd,hl))*min(1.,l1*2.4/bd);      // zalitá hrana záplaty
#if SHQ>1
   float o1=(h21(vec2(floor(s/83.),31.))-.5)*.5,pr1=step(h21(vec2(floor(s/83.),33.)),.55),w1=.012+.030*vn(vec2(s*.9,3.)); float hs=abs(e-o1-(vn(vec2(s*.35,7.))-.5)*.10); za=max(za,(1.-smoothstep(w1,w1+bd,hs))*min(1.,w1*2./bd)*pr1);      // pracovní spára uprostřed vozovky
   float y=floor(s/13.),hy=h21(vec2(y,41.)),cy=(y+.2+.6*h21(vec2(y,43.)))*13.,eb=(h21(vec2(y,47.))-.5)*6.,wy=.010+.028*vn(vec2(e*1.3,y)); float hp=abs(s-cy-(vn(vec2(e*.55,y*3.1))-.5)*1.1-(vn(vec2(e*2.3,y*5.7))-.5)*.25); za=max(za,(1.-smoothstep(wy,wy+bd,hp))*min(1.,wy*2./bd)*step(hy,.34)*smoothstep(3.4,2.6,abs(e-eb)));      // příčná trhlina zalitá asfaltem
#endif
   a=mix(a,vec3(.052,.052,.053),za*.72); r=mix(r,.62,za*.8); }
  float sk1=vn(vP.xz*1.7+40.)*.7+vn(vP.xz*5.1)*.3; a*=1.-.07*smoothstep(.66,.88,sk1); a*=.98+.04*fbm(vP.xz*.33+2.);
#if SHQ>1
  float bl=smoothstep(.075,.010,bd); vec2 kz=vec2(vn(vP.xz*1.3),vn(vP.xz*1.3+17.))+.5*vec2(vn(vP.xz*4.7+3.),vn(vP.xz*4.7+31.)); float e1=hrana(vP.xz*.19+kz*.34),pr=smoothstep(.50,.62,vn(vP.xz*1.1+50.)),k1=smoothstep(.66,.74,vn(vP.xz*.031+5.)); a*=mix(1.,.66,(1.-smoothstep(.0014,.0014+bd*.19,e1))*pr*k1*bl);
#endif
 }
 if(!svis&&(id==9||id==8||id==7)){ float s_=id==9?.30:id==7?.50:.40,bd=length(gx)+length(gy),bl=smoothstep(.16,.02,bd); vec2 u=q/s_,iu=floor(u),fu=.5-abs(fract(u)-.5); float e=min(fu.x,fu.y)*s_,h=h21(iu+.5),moh=smoothstep(.52,.72,vn(vP.xz*.35+9.)); if(id==9)a*=mix(1.,.84+.28*h,bl); a*=1.-.22*smoothstep(.55,.85,vn(vP.xz*.9+13.)*.6+vn(vP.xz*3.7)*.4); if(id==9){ float sp=(1.-smoothstep(.003,.003+bd,e))*bl; a=mix(a,mix(a*.40,vec3(.060,.075,.030),moh*.7),sp); } }
// kraje: tráva přerůstá přes hranu cesty, podél ní je nanesená hlína, u obrubníku prach a na podzim listí; na trávě u kraje holá místa
 bool zel=id==0||id==1||id==2||id==22; float hol=0.; if(uEfB.y>.5&&!svis){ vec2 e=(vP.xz-uHr.xy)/uHr.w; float w=smoothstep(1.,.76,max(abs(e.x),abs(e.y))); vec4 t=textureLod(tHr,e*.5+.5,0.)*w; float n1=vn(vP.xz*9.3)*.5+vn(vP.xz*27.)*.5-.5,n2=vn(vP.xz*1.37+5.)*.6+vn(vP.xz*3.9)*.4-.5;
  if(!zel&&id!=19&&id!=20&&id!=25){ float hl=smoothstep(.03,.44,t.r+n1*.24+n2*.34)*step(.004,t.r); a=mix(a,vec3(.112,.090,.062)*(.75+.9*(n1+.5)*b.g),hl*mix(.75,.55,road)); float tv=smoothstep(.36,.45,t.r+n1*.34+n2*.26)*step(.01,t.r); a=mix(a,seasonG(vec3(.088,.112,.046),vP.xz)*(.55+.9*(n1+.5)),tv); r=mix(r,.95,max(hl,tv));
   float pr=smoothstep(.02,.40,t.g+n1*.16+n2*.30)*step(.004,t.g); a=mix(a,mix(vec3(.150,.136,.112),vec3(.262,.226,.184),road)*(.8+.4*b.g),pr*mix(.28,.55,road)); r=mix(r,.95,pr*.7);
   if(road>.5){ float pb=smoothstep(.01,.13,t.b+(n2*.05+n1*.02)*step(.004,t.b)); a=mix(a,vec3(.262,.222,.176)*(.82+.36*b.g)*(.9+.2*(n1+.5)),pb*.50); r=mix(r,.95,pb*.5); }      /* prach, který auta nevyjedou */
    }
  else if(id<2&&t.r>.01){ float sl=smoothstep(.80,.56,t.r+n1*.26+n2*.50)*w; a=mix(a,mix(vec3(.128,.102,.068),a*vec3(1.15,1.0,.72),.35)*(.8+.4*(n1+.5)),sl*.72); hol=sl*.6; }
  if(zel&&t.a>.01){ float hl=smoothstep(.16,.52,t.a+n1*.26+n2*.16); a=mix(a,mix(vec3(.118,.094,.064),vec3(.205,.172,.125),smoothstep(-.25,.35,n2+n1*.6))*(id==2?.62:1.)*(.72+.5*b.g),hl*(id==2?.6:.94)); r=mix(r,.96,hl); hol=max(hol,hl); }      /* vyšlapaná hlína: pěšinky a okolí kmenů */
  float li=smoothstep(1.30,1.95,uSeason)*smoothstep(3.3,2.7,uSeason)*smoothstep(.12,.66,(zel?.0:max(t.g*1.5,t.r*1.25)*w)+n1*.50+n2*.85+.04+.55*(1.-ao)); if(li>.01){ vec3 lb=textureGrad(tPB,vec3(vP.xz/1.7,11.),dFx/1.7,dFy/1.7).rgb*5.5556; a=mix(a,mix(vec3(.265,.150,.045),vec3(.150,.078,.034),smoothstep(-.2,.3,n2+n1))*lb,li*smoothstep(.50,1.10,lb.g+n1*.9)*smoothstep(90.,30.,dist)); } }      // spadané listí: u obrubníků a pod korunami, na podzim
 // skvrny od oleje a vody, žvýkačky na chodníku
 if(uEfB.y>.5&&!svis&&dist<45.&&(road>.5&&id!=28&&id!=19&&id!=20||id>=6&&id<=9||id>=33)){ float jem=smoothstep(45.,18.,dist); vec2 g=vP.xz/2.7,i=floor(g); float h=h21(i+17.); if(h<.34){ vec2 c=.2+.6*h22(i+3.),d=(fract(g)-c)*2.7; float R=.05+.20*h21(i+9.)*h21(i+9.),l=length(d)+(vn(vP.xz*11.)-.5)*R*.9; float sk=smoothstep(R,R*.45,l)*jem; a*=1.-sk*(road>.5?.38:.20); r=mix(r,.55,sk*step(.5,road)); }
  if(road<.5||id==6){ vec2 g2=vP.xz/.62,j=floor(g2); float h2=h21(j+31.); if(h2<.17){ vec2 d=(fract(g2)-(.15+.7*h22(j+7.)))*.62; float R=.011+.012*h21(j+2.); a*=1.-.42*smoothstep(R+.004,R-.003,length(d))*smoothstep(16.,7.,dist); } } }
// obrubníky: spára po metru
 if(id==17||id==18){ float w=fwidth(q.x),j=abs(fract(q.x/(id==17?1.:.5)+.5)-.5)*(id==17?1.:.5); a*=mix(1.,.45,(1.-smoothstep(.004,.004+w,j))*smoothstep(28.,12.,dist)); a*=.86+.28*vn(q*vec2(.9,3.));
  if(id==17&&dist<60.){ float u1=vn(vec2(q.x*3.7,5.)+floor(q.x)*1.3),u2=vn(vP.xz*23.),bz=smoothstep(60.,25.,dist); if(svis)a*=1.-.42*bz*smoothstep(.42,.72,vn(vec2(q.x*.8,3.))*.62+vn(vec2(q.x*5.,q.y*15.))*.38); /* šmouhy od pneumatik */ else { float us=smoothstep(.17,.02,j)*smoothstep(.55,.72,u1*.6+u2*.4); a=mix(a,vec3(.36,.335,.29)*(.75+.5*u2),us*bz*.8); a=mix(a,vec3(.075,.085,.040),(1.-smoothstep(.012,.030,j))*smoothstep(.45,.65,vn(vP.xz*2.1+9.))*bz*.7); } } }
 if(id==24&&!svis){ vec2 h=fract(q/.05)-.5; float w=fwidth(q.x)/.05; float dm=smoothstep(.34,.20,length(h)); a*=1.+(dm-.35)*.35*smoothstep(.9,.3,w); }
 if(id==13){ a*=mix(vec3(1.),vec3(1.12,.95,.80),smoothstep(.4,.8,skv)); }
 if(zel&&id!=2)a=mix(a,seasonG(a,vP.xz),.75*(1.-hol)); if(id==2){ float f=dot(a,vec3(.3,.6,.1)); a=mix(f*vec3(1.30,1.0,.56),f*vec3(.85,1.20,.46),smoothstep(.40,.66,skv)*step(uSeason,2.6)); }
 if(id==22){ float z=vn(vP.xz*.8+3.)*.5+vn(vP.xz*2.9)*.3+vn(vP.xz*7.)*.2*k+.1*(1.-k),l=dot(a,vec3(.3,.6,.1)); a=mix(a,l*mix(vec3(1.42,1.02,.46),vec3(1.30,1.16,.42),smoothstep(.5,.7,vn(vP.xz*.5+8.)))*(.80+.45*z),smoothstep(.50,.74,z)*.55); }          // rozchodníky mezi kolejemi: zelená s rezavými polštáři
 if(id<4||id==12){ float ny=normalize(vN).y,k_=smoothstep(.69,.57,ny+(vn(vP.xz*.21)-.5)*.14+(vn(vP.xz*.9)-.5)*.14+(vn(vP.xz*3.1)-.5)*.08); if(k_>.0){ vec2 su=skU(vP),sk_; float sp_,px_=dist*.0014; vec3 sa=skD(skB(vP,su,px_),vP,su,px_,sk_,sp_)*(.82+.36*fbm(vP.xy*.35+vP.z*.3))*(1.+clamp(sk_.x*.30+sk_.y*.16,-.4,.4)); a=mix(a,sa,k_); r=mix(r,.93,k_); hol=max(hol,k_); } }      // strmý svah: holá skála
 vec3 nt=svis?vec3(nn.x*normalize(vec2(-N.z,N.x)+1e-5).x,nn.y,nn.x*normalize(vec2(-N.z,N.x)+1e-5).y):vec3(T.x*nn.x+sn*nn.y,0.,T.y*nn.x-cs*nn.y); gNg=N; N=normalize(N+nt*c1.w*k*.9*c4.y); a*=1.-uEfB.x*c4.z*k*smoothstep(.55,.0,hv);
 Mat m; m.a=max(a,vec3(.004)); m.n=N; m.r=r; m.f0=.04; m.ao=(ao*.94+.06)*mix(1.,clamp(dot(b,vec3(.33))*.5+.55,.6,1.),k); m.em=vec3(0); m.sh=sst; m.sss=c2.w; m.so=0.; float rf; wx(m,vP,pv,road,smoothstep(.985,.9995,normalize(vN).y),rf); m.r=clamp(m.r+nn.z*mix(.55,.95,pv)*k*(1.-min(rf*1.4,1.)),.05,1.); vec3 c=lit(m,vP,V,vP.y); fin(c,vP,zel&&rf<.02?-.6:rf); }`;      // tráva se závěrečným zastíněním koutů tmaví méně (stébla by dělala fleky)

// Úsporná podoba téhož povrchu (HD 520 a podobné): stejné barvy, hrany, záplaty, stopy kol, obrubníky a roční období, ale šum se čte třikrát až šestkrát místo čtyřicetkrát
// a odpadá, co ve sníženém rozlišení není vidět: trhlinky, žvýkačky, kapky oleje, mech ve spárách. Takty hlídá tools/shader/takty.py.
const PFL = VZOR + WX + SKALA + /* glsl */`in vec3 vP; in vec3 vN; in vec2 vSE; flat in float vM; flat in float vA; flat in float vO; uniform sampler2D tMT,tOd,tHr; uniform vec4 uHr;
void main(){ int id=int(vM+.5); vec4 c0=texelFetch(tMT,ivec2(id,0),0),c1=texelFetch(tMT,ivec2(id,1),0),c2=texelFetch(tMT,ivec2(id,2),0),c3=texelFetch(tMT,ivec2(id,3),0);
 vec3 V=uCam-vP; float dist=length(V); V/=dist; vec3 N=normalize(vN); float ny=N.y; bool svis=ny<.35; vec2 Ns=normalize(vec2(-N.z,N.x)+1e-5),q=svis?vec2(dot(vP.xz,Ns),vP.y):vP.xz; float cs=cos(vA),sn=sin(vA); vec2 T=vec2(cs,sn); if(!svis)q=vec2(dot(q,T),dot(q,vec2(-sn,cs))); vec2 gx=dFdx(q),gy=dFdy(q); float bd=length(gx)+length(gy);
 vec2 hu=heroUv(vP); vec3 od=texture(tOd,hu).rgb*2.; float ao=textureLod(tAO,hu,0.).r; vec3 b=pB(q,c1.x,c1.y,gx,gy),nn=pNR(q,c1.x,c1.y,gx,gy);
 float far=smoothstep(35.,170.,dist),k=smoothstep(75.,10.,dist),road=c2.z,pv=c2.y,r=c0.a; bool asf=id==5||id==6||id==26,voz=road>.5&&id!=28;
 vec3 s1=vn3(vP.xz*.23+c1.x*7.),s2=vn3(vP.xz*9.3),s3=vn3(vP.xz*1.37+5.); /* šumy po 4,3 m, 73 cm a 11 cm */ float skv=fbm(vP.xz*.11)*.6+.4*vn(vP.xz*.027+3.),n1=(s2.y+s2.z)*.5-.5,n2=s3.x*.6+s2.x*.4-.5;
 { mat2 R=mat2(.80,.60,-.60,.80); vec2 q2=R*q*.61+3.7; b=mix(b,pB(q2,c3.x,c1.y,R*gx*.61,R*gy*.61),c3.y*mix(1.,smoothstep(.30,.70,s1.x),.8)); }      // druhá vrstva natočená, ať se dlaždice neopakují
 if(voz||id==6){ vec3 hl=pB(q,c1.x,c1.y,vec2(c1.y*.07,0.),vec2(0.,c1.y*.07)); b=mix(b,b/max(hl,vec3(.3)),.75); b=mix(vec3(dot(b,vec3(.3,.6,.1))),b,.25); od=mix(vec3(1.),mix(vec3(dot(od,vec3(.3,.6,.1))),od,.4),.55); }
 b=mix(vec3(1.),b,c1.z*mix(1.,.45,far)*(road>.5?mix(1.,.42,smoothstep(5.,38.,dist)):1.)); vec3 a=c0.rgb*b*(1.+(skv-.5)*c3.w); a*=mix(vec3(1.),od,c2.x);
 if(voz){ a*=1.-.06*smoothstep(.55,.9,s1.x); if(id==19||id==20||id==25){ a=mix(a,vec3(.150,.147,.141)*b,smoothstep(.62,.80,s2.x*.5+s2.y*.3+s3.z*.35)*.75); r=mix(r,.86,.4); } }
 if(!svis&&asf){ vec2 qo=vO>.5?vSE+vec2(0.,40.):q,g=vec2(17.,3.3),qz=vec2(qo.x+7.3*floor(qo.y/3.3),qo.y),iz=floor(qz/g); float hz=h21(iz+.5); if(hz>.90){ vec2 lz=(fract(qz/g)-.5)*g,rz=vec2(1.1+4.6*h21(iz+7.3),.45+.75*h21(iz+3.1)); float dz=max(abs(lz.x)-rz.x,abs(lz.y)-rz.y); a*=mix(1.,.76+.36*fract(hz*37.),smoothstep(.012+bd,-.012-bd,dz)); a*=mix(1.,.62,(1.-smoothstep(.010,.010+bd*1.5,abs(dz)))*smoothstep(.25,.03,bd)); }
  if(vO>.5){ float s=vSE.x,e=vSE.y,t=abs(e),d=abs(mod(t,1.6)-.8),vl=(s2.x-.5)*.05,kr=smoothstep(7.5,5.5,t); a*=1.+(.055*smoothstep(.46,.10,d)-.075*smoothstep(.42,.78,d)*(.6+.8*s1.z))*(.25+1.1*s1.y)*kr; r=mix(r,r*.90,smoothstep(.46,.10,d)*kr*.7);      // vyhlazené stopy kol, mezi nimi tmavší pruh
   float j=floor(s/47.),h=h21(vec2(j,3.7)),i=floor(s/61.+.37),h2=h21(vec2(i,13.1)),hl=9.; vec3 zb=c0.rgb*(.86+.14*b.g);
   if(h<.36){ float c=(j+.18+.64*h21(vec2(j,9.1)))*47.,pul=h21(vec2(j,7.7)),m1=(.45+.95*fract(pul*7.))-abs(s-c+vl*.4); m1=min(m1,pul<.45?e+.1:pul<.7?-e+.1:9.); a=mix(a,mix(a,zb,.55)*mix(.70,.95,fract(pul*13.)),smoothstep(-bd*.6-.004,bd*.6+.004,m1)); hl=abs(m1); }      // překop napříč
   if(h2<.44){ float c2_=(i-.37+.25+.5*h21(vec2(i,15.9)))*61.,h3=h21(vec2(i,17.3)),m2=min(3.+17.*h3-abs(s-c2_),.22+.42*fract(h3*11.)-abs(e-(fract(h3*29.)-.5)*7.+vl*.5)); a=mix(a,mix(a,zb,.55)*mix(.74,1.10,fract(h3*17.)),smoothstep(-bd*.6-.004,bd*.6+.004,m2)); hl=min(hl,abs(m2)); }      // podélný výkop
   float l1=.016+.016*s2.z,za=(1.-smoothstep(l1,l1+bd,hl))*min(1.,l1*2.4/bd); a=mix(a,vec3(.052,.052,.053),za*.72); r=mix(r,.62,za*.8); }
  a*=1.-.07*smoothstep(.66,.88,s3.y*.7+s2.x*.3); }
 if(!svis&&(id==9||id==8||id==7)){ float s_=id==9?.30:id==7?.50:.40,bl=smoothstep(.16,.02,bd); vec2 u=q/s_,fu=.5-abs(fract(u)-.5); a*=1.-.22*smoothstep(.55,.85,s3.y*.6+s2.x*.4); if(id==9){ float e=min(fu.x,fu.y)*s_; a*=mix(1.,.84+.28*h21(floor(u)+.5),bl); a=mix(a,a*.40,(1.-smoothstep(.003,.003+bd,e))*bl); } }
 bool zel=id==0||id==1||id==2||id==22; float hol=0.; if(!svis){ vec2 e=(vP.xz-uHr.xy)/uHr.w; float w=smoothstep(1.,.76,max(abs(e.x),abs(e.y))); vec4 t=w>0.?textureLod(tHr,e*.5+.5,0.)*w:vec4(0.);      // kraje cest, prach u obrubníku, vyšlapaná místa
  if(w>0.){ if(!zel){ if(id!=19&&id!=20&&id!=25){ float hl=smoothstep(.03,.44,t.r+n1*.24+n2*.34)*step(.004,t.r),tv=smoothstep(.36,.45,t.r+n1*.34+n2*.26)*step(.01,t.r),pr=smoothstep(.02,.40,t.g+n1*.16+n2*.30)*step(.004,t.g); a=mix(a,vec3(.112,.090,.062)*(.75+.9*(n1+.5)*b.g),hl*mix(.75,.55,road)); a=mix(a,vec3(.085,.100,.045)*(.55+.9*(n1+.5)),tv); a=mix(a,mix(vec3(.150,.136,.112),vec3(.262,.226,.184),road)*(.8+.4*b.g),pr*mix(.28,.55,road)); if(road>.5)a=mix(a,vec3(.262,.222,.176)*(.82+.36*b.g),smoothstep(.01,.13,t.b+n2*.05*step(.004,t.b))*.50); r=mix(r,.95,max(max(hl,tv),pr*.7)); } }
   else { if(id<2&&t.r>.01){ float sl=smoothstep(.80,.56,t.r+n1*.26+n2*.50)*w; a=mix(a,mix(vec3(.128,.102,.068),a*vec3(1.15,1.0,.72),.35)*(.8+.4*(n1+.5)),sl*.72); hol=sl*.6; } if(t.a>.01){ float hl=smoothstep(.16,.52,t.a+n1*.26+n2*.16); a=mix(a,mix(vec3(.118,.094,.064),vec3(.205,.172,.125),smoothstep(-.25,.35,n2+n1*.6))*(id==2?.62:1.)*(.72+.5*b.g),hl*(id==2?.6:.94)); hol=max(hol,hl); } } }
  if(uSeason>1.3&&uSeason<3.3){ float li=smoothstep(1.30,1.95,uSeason)*smoothstep(3.3,2.7,uSeason)*smoothstep(.12,.66,(zel?.0:max(t.g*1.5,t.r*1.25)*w)+n1*.50+n2*.85+.04+.55*(1.-ao)); if(li>.01){ vec3 lb=textureGrad(tPB,vec3(vP.xz/1.7,11.),gx/1.7,gy/1.7).rgb*5.5556; a=mix(a,mix(vec3(.265,.150,.045),vec3(.150,.078,.034),smoothstep(-.2,.3,n2+n1))*lb,li*smoothstep(.50,1.10,lb.g+n1*.9)*smoothstep(90.,30.,dist)); } } }
 if(id==17||id==18){ float w=bd,m_=id==17?1.:.5,j=abs(fract(q.x/m_+.5)-.5)*m_; a*=mix(1.,.45,(1.-smoothstep(.004,.004+w,j))*smoothstep(28.,12.,dist))*(.86+.28*s2.x); if(svis)a*=1.-.30*smoothstep(.45,.70,s1.y*.6+s2.y*.4)*smoothstep(60.,25.,dist); }
 if(id==13)a*=mix(vec3(1.),vec3(1.12,.95,.80),smoothstep(.4,.8,skv));
 if(zel&&id!=2)a=mix(a,seasonG(a,vP.xz),.75*(1.-hol)); if(id==2){ float f=dot(a,vec3(.3,.6,.1)); a=mix(f*vec3(1.30,1.0,.56),f*vec3(.85,1.20,.46),smoothstep(.40,.66,skv)*step(uSeason,2.6)); }
 if(id==22){ float l=dot(a,vec3(.3,.6,.1)),z=s1.x*.5+s2.x*.3+.1; a=mix(a,l*mix(vec3(1.42,1.02,.46),vec3(1.30,1.16,.42),smoothstep(.5,.7,s1.z))*(.80+.45*z),smoothstep(.46,.72,z)*.55); }
 if((id<4||id==12)&&ny<.80){ float k_=smoothstep(.69,.57,ny+(s1.x-.5)*.20+(s2.x-.5)*.14); if(k_>.0){ vec2 su=skU(vP),sk_; float sp_,px_=dist*.0014; vec3 sa=skD(skB(vP,su,px_),vP,su,px_,sk_,sp_)*(.82+.36*fbm(vP.xy*.35+vP.z*.3))*(1.+clamp(sk_.x*.30+sk_.y*.16,-.4,.4)); a=mix(a,sa,k_); r=mix(r,.93,k_); } }
 vec3 nt=svis?vec3(nn.x*Ns.x,nn.y,nn.x*Ns.y):vec3(T.x*nn.x+sn*nn.y,0.,T.y*nn.x-cs*nn.y); gNg=N; N=normalize(N+nt*c1.w*k*.9);
 Mat m; m.a=max(a,vec3(.004)); m.n=N; m.r=clamp(r+nn.z*mix(.55,.95,pv)*k,.05,1.); m.f0=.04; m.ao=(ao*.94+.06)*mix(1.,clamp(dot(b,vec3(.33))*.5+.55,.6,1.),k); m.em=vec3(0); m.sh=1.; m.sss=c2.w; m.so=0.; float rf; wx(m,vP,pv,road,smoothstep(.985,.9995,ny),rf); fin(lit(m,vP,V,vP.y),vP,zel&&rf<.02?-.6:rf); }`;

const KUS = 32;      // strana kusu povrchu v metrech
const S3 = new THREE.Vector3(1 / 500, 1 / 200, 1 / 500);
export function geom(g) { const b = new THREE.BufferGeometry(); const ib = new THREE.InterleavedBuffer(g.P, 4); b.setAttribute('position', new THREE.InterleavedBufferAttribute(ib, 3, 0)); b.setAttribute('st', new THREE.InterleavedBufferAttribute(ib, 1, 3)); b.setAttribute('nr', new THREE.BufferAttribute(g.N, 4, true)); b.setIndex(new THREE.BufferAttribute(g.I, 1)); b.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9); return b; }

export class Povrch {
  constructor(W) { this.W = W; this.q = W.q; this.U = W.U; this.cells = new Map(); this.bl = new Map(); this.nacita = 0; }
  async load() {
    const [j, b, vj] = await Promise.all([A.json('povrch.json'), A.bin('povrch2.bin'), A.json('povrchy.json')]); this.j = j; const S = vj.S, n = vj.vrstvy.length, half = this.q.tex < 1 ? 1 : 0;
    const [tb, tod, nm, rm, hm] = await Promise.all([A.pages('povB', Math.ceil(n / 4), S, half, n), A.raw('odstin.webp'), A.raw('povN.webp', half), A.raw('povR.webp', half), A.raw('povH.webp', half)]);
    tb.wrapS = tb.wrapT = THREE.RepeatWrapping; tb.anisotropy = this.q.aniso; const N = vj.N >> half, L = new Uint8Array(N * N * 4 * n).fill(255), vrstva = (im, k, l) => { const ox = (k % 8) * N, oy = (k >> 3) * N, w = im.w; for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) L[l + (y * N + x) * 4] = im.d[((oy + y) * w + ox + x) * 4]; }; for (let k = 0; k < n; k++) { const l = k * N * N * 4; vrstva(nm, k * 2, l); vrstva(nm, k * 2 + 1, l + 1); vrstva(rm, k, l + 2); vrstva(hm, k, l + 3); }      // sklon X, sklon Y, drsnost, výška
    const tn = new THREE.DataArrayTexture(L, N, N, n); tn.format = THREE.RGBAFormat; tn.wrapS = tn.wrapT = THREE.RepeatWrapping; tn.generateMipmaps = true; tn.minFilter = THREE.LinearMipmapLinearFilter; tn.magFilter = THREE.LinearFilter; tn.anisotropy = this.q.aniso; tn.needsUpdate = true; A.uvolni(tn);
    const od = new THREE.DataTexture(tod.d, tod.w, tod.h, THREE.RGBAFormat); od.generateMipmaps = true; od.minFilter = THREE.LinearMipmapLinearFilter; od.magFilter = THREE.LinearFilter; od.needsUpdate = true;
    this.T = { tPB: { value: tb }, tPN: { value: tn }, tOd: { value: od }, tMT: { value: tabulka() }, tHr: { value: prazdna() }, uHr: { value: new THREE.Vector4(1e9, 0, 0, 25) } }; this.m = mat(this.U, PV, this.q.lite ? PFL : PF, this.T, { defines: { SHQ: this.q.shq } });
    const u8 = new Uint8Array(b); for (const [i, jj, o, y0, y1] of j.bunky) { const g = rozbal(u8, o), x = i * BUNKA, z = jj * BUNKA, m = naKusy(new THREE.Mesh(geom(g), this.m), 32); m.matrixAutoUpdate = false; m.matrix.makeScale(S3.x, S3.y, S3.z).setPosition(x, -32768 / 200, z); m.matrixWorld.copy(m.matrix); m.frustumCulled = false; m.renderOrder = 5; this.W.scene.add(m); m.geometry.K = rozdel(m.geometry, null, KUS, 0, undefined, m.matrix);
      const c = { i, j: jj, x, z, m, g: [null, null, m.geometry], l: 2, box: new THREE.Box3(new THREE.Vector3(x, y0 - 1.5, z), new THREE.Vector3(x + BUNKA, y1 + .5, z + BUNKA)), cx: x + 64, cz: z + 64, cy: (y0 + y1) / 2, d: 1e9 }; this.cells.set(i + ',' + jj, c); }
    // vzdálená krajina: bloky 4 × 4 buněk v jedné dávce, dokud je celý blok v hrubé úrovni
    this.dalka = bloky([...this.cells.values()], 4).map(L => { const box = obal(L), o = new THREE.Vector3(L[0].x, 0, L[0].z), m = sitKusu(slij(L.map(c => ({ g: c.g[2], M: c.m.matrix })), o), this.m, o, 5, 96); this.W.scene.add(m); return { L, box, m, K: rozdel(m.geometry, o, 64), t: L.reduce((n, c) => n + c.g[2].index.count / 3, 0) }; });
    this.nejdal().catch(e => console.warn('dálka povrchu', e)); return this;
  }
  // ještě hrubší bloky pro velkou vzdálenost (tools/gen2/daleko.mjs, odchylka do 1 m)
  async nejdal() {
    const s = await A.sklad('p_dalka'); for (const b of this.dalka) {
      const a = Math.floor(b.L[0].i / 4), c = Math.floor(b.L[0].j / 4), e = await A.zeSkladu(s, a + '_' + c); if (!e) continue; const m = b.f = naKusy(new THREE.Mesh(geom(rozbal(e)), this.m), 40);
      m.matrixAutoUpdate = false; m.matrix.makeScale(1 / 100, 1 / 200, 1 / 100).setPosition(a * 4 * BUNKA, -32768 / 200, c * 4 * BUNKA); m.matrixWorld.copy(m.matrix); m.frustumCulled = false; m.renderOrder = 5; this.W.scene.add(m); b.fK = rozdel(m.geometry, null, 128, 0, undefined, m.matrix);
    }
  }
  // blok 2×2 buněk: podrobnější úrovně se stahují podle vzdálenosti
  async blok(k) { const [a, b] = k.split(',').map(Number); this.nacita++; try { const s = await A.sklad(`p_${a}_${b}`); const o = { s, h: 0 }; this.bl.set(k, o); for (const c of this.cells.values()) if (c.i >> 1 === a && c.j >> 1 === b) { const e = await A.zeSkladu(s, `t1_${c.i}_${c.j}`); if (e) c.g[1] = this.kusy(c, rozbal(e)); c.b = o; } } catch (e) { console.warn('povrch', k, e); this.bl.set(k, null); } finally { this.nacita--; } }
  kusy(c, g) { const G = geom(g); G.K = rozdel(G, null, KUS, 0, undefined, c.m.matrix); return G; }
  async jemna(c) { c.r = 1; try { const e = await A.zeSkladu(c.b.s, `t0_${c.i}_${c.j}`); if (e) { const g = rozbal(e); c.g[0] = this.kusy(c, g); c.tin = g; c.gr = null; this.onJemna?.(c, true); } } catch (e) { console.warn('povrch', c.i, c.j, e); } }
  update(P) {
    const q = this.q, D0 = q.near, D1 = q.near * 2.6 + 160; let n = this.nacita; const chce = [];
    for (const c of this.cells.values()) { const dx = Math.max(0, Math.abs(P.x - c.cx) - 64), dz = Math.max(0, Math.abs(P.z - c.cz) - 64), dy = Math.max(0, P.y - c.cy - 12), d = c.d = Math.hypot(dx, dz, dy); if (d < D1 + 60 && !c.b) { const k = (c.i >> 1) + ',' + (c.j >> 1); if (!this.bl.has(k)) chce.push([d, k]); }
      if (c.b && d < D0 + 25 && !c.r) this.jemna(c); if (c.r && d > D0 * 1.6 + 60) { c.g[0]?.dispose(); c.g[0] = null; c.tin = c.gr = null; c.r = 0; this.onJemna?.(c, false); } const l = d < (c.l === 0 ? D0 * 1.12 : D0) && c.g[0] ? 0 : d < (c.l === 1 ? D1 * 1.06 : D1) && c.g[1] ? 1 : 2;      /* mrtvá zóna: zpět na hrubší až o kus dál, ať se na hranici nepřepíná tam a sem */
       if (l !== c.l) { c.l = l; c.m.geometry = c.g[l]; } }
    chce.sort((a, b) => a[0] - b[0]); for (const [, k] of chce) { if (n >= q.par + 1) break; if (this.bl.has(k)) continue; this.bl.set(k, undefined); n++; this.blok(k); }
  }
  // blok 512 m → buňka 128 m → kus 32 m: každý stupeň se ptá viditelnosti, kreslí se jen kusy, které prošly, od nejbližšího
  cull(P) {
    const v = this.W.vid; for (const b of this.dalka) {
      if (b.f) b.f.visible = false; b.m.visible = false; for (const c of b.L) c.m.visible = false; if (!v.box(b.box, 0, 'povrch')) { v.pripis(b.L.length, b.t); continue; }
      if (b.L.every(c => c.l === 2)) { b.dal = !!b.f && b.box.distanceToPoint(P) > this.q.dalka * (b.dal ? .94 : 1); if (b.dal) vyber(b.f, b.fK, v, P, 'povrch'); else vyber(b.m, b.K, v, P, 'povrch'); continue; }
      for (const c of b.L) { const G = c.m.geometry; if (!v.box(c.box, 0, 'povrch')) { v.pripis(G.K.length, G.index.count / 3); continue; } vyber(c.m, G.K, v, P, 'povrch'); } } }
  // přesná výška na síti; bez podrobné úrovně null
  presne(x, z) {
    const c = this.cells.get(Math.floor(x / BUNKA) + ',' + Math.floor(z / BUNKA)); if (!c?.tin) return null; const g = c.tin, P = g.P, I = g.I, K = 32, u = (x - c.x) * 500, v = (z - c.z) * 500, s = BUNKA * 500 / K;
    if (!c.gr) { const H = Array.from({ length: K * K }, () => []); for (let t = 0; t < g.t; t++) { const a = I[t * 3] * 4, b = I[t * 3 + 1] * 4, d = I[t * 3 + 2] * 4, D = (P[b] - P[a]) * (P[d + 2] - P[a + 2]) - (P[d] - P[a]) * (P[b + 2] - P[a + 2]); if (Math.abs(D) < 40) continue; const x0 = Math.min(P[a], P[b], P[d]) / s | 0, x1 = Math.min(K - 1, Math.max(P[a], P[b], P[d]) / s | 0), z0 = Math.min(P[a + 2], P[b + 2], P[d + 2]) / s | 0, z1 = Math.min(K - 1, Math.max(P[a + 2], P[b + 2], P[d + 2]) / s | 0); for (let j = z0; j <= z1; j++) for (let i = x0; i <= x1; i++) H[j * K + i].push(t); } c.gr = H.map(h => Uint16Array.from(h)); }
    const h = c.gr[Math.min(K - 1, v / s | 0) * K + Math.min(K - 1, u / s | 0)]; let best = null, m = -1; for (const t of h) { const a = I[t * 3] * 4, b = I[t * 3 + 1] * 4, d = I[t * 3 + 2] * 4, bx = P[b] - P[a], bz = P[b + 2] - P[a + 2], cx = P[d] - P[a], cz = P[d + 2] - P[a + 2], D = bx * cz - cx * bz, px = u - P[a], pz = v - P[a + 2], e = (px * cz - cx * pz) / D, f = (bx * pz - px * bz) / D; if (e < -.0005 || f < -.0005 || e + f > 1.0005) continue; const y = (P[a + 1] + e * (P[b + 1] - P[a + 1]) + f * (P[d + 1] - P[a + 1])) / 200 - 32768 / 200; if (best === null || y > best) { best = y; m = g.N[a + 2]; } }
    this.mat = m; return best;
  }
}
