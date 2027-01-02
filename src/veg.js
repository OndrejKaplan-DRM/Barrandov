// Vegetace: 15 tisíc skutečných stromů (poloha, výška, koruna) – zblízka geometrie, dál snímky z 24 směrů; keře a tráva
import * as THREE from 'three';
import { mat, HGLSL, WX, like, TRIDA } from './world.js';
import * as A from './assets.js';
import { Proutky } from './proutky.js';
import { druhy } from './druhy.js';
const DLAZBA = new Set([TRIDA.vozovka, TRIDA.chodnik, TRIDA.parkoviste, TRIDA.zpevnena]), OKOLI = 2.5, SKUPINA = 6, SIDLISTE = [-1300, -700, 900, 900];     // x0, z0, x1, z1 [m]: tady jsou plochy zatříděné přesně
/** Keř nesmí růst z dlažby ani vozovky. Větší skupina na „zpevněné“ ploše zůstane: tam bývá zeleň skutečná a plocha jen hrubě zatříděná. */
function bezDlazby(K, W) {
  const G = new Map(), kl = (x, z) => Math.floor(x / OKOLI) * 8192 + Math.floor(z / OKOLI); for (const k of K) { const q = kl(k.x, k.z); G.set(q, (G.get(q) || 0) + 1); }
  return K.filter(k => {
    const t = W.trida(k.x, k.z), r = Math.min(.9, k.r); if (!DLAZBA.has(t)) return true;
    for (const [a, b] of [[r, 0], [-r, 0], [0, r], [0, -r]]) if (!DLAZBA.has(W.trida(k.x + a, k.z + b))) return true;     // na kraji plochy smí přesahovat
    if (t !== TRIDA.zpevnena || k.x > SIDLISTE[0] && k.z > SIDLISTE[1] && k.x < SIDLISTE[2] && k.z < SIDLISTE[3]) return false; let n = 0; for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) n += G.get(kl(k.x + i * OKOLI, k.z + j * OKOLI)) || 0; return n > SKUPINA;
  });
}
/** Druh modelu a v setinách druh pro podzim (0–4) a barva květů (0–3); v shaderu je rozbalí leafCol. */
const kod = t => t.k + .01 * ((t.d || 0) + 5 * (t.kv || 0)) + (t.br ? .4 : 0);      // br = bříza (bílá kůra)
/** Keře ve skupinách po osmi metrech: stálezelené, červené a hnědé; zlatice podle snímku. */
const KER = (x, z, t, kv) => { if (kv) return { d: 3, kv }; const v = Math.sin(Math.floor(x / 8) * 41.3 + Math.floor(z / 8) * 17.9) * 9173.7, u = (v - Math.floor(v)) * .8 + t * .2; return { d: u < .24 ? 1 : u < .62 ? 4 : u < .78 ? 2 : 3, con: u > .80 ? 1 : 0 }; };
const V = 8;                                                      // druhů stromů (9. = keř)
// barvy listí podle období; k = druh
const LEAF = /* glsl */`
// podzim po druzích: javor mléč, červený javor a třešeň, lípa a bříza, jasan, dub a habr (násobky jasu; dva odstíny v koruně)
vec3 podzim(float d,float u){ return d<.5?mix(vec3(2.65,1.72,.32),vec3(2.55,1.28,.28),u):d<1.5?mix(vec3(2.55,1.02,.30),vec3(2.35,.66,.26),u):d<2.5?mix(vec3(2.35,1.95,.38),vec3(2.20,1.66,.36),u):d<3.5?mix(vec3(1.72,1.72,.42),vec3(2.05,1.72,.40),u):mix(vec3(2.05,1.22,.42),vec3(1.72,.98,.40),u); }
/* q = druh + 5 × barva květů; od konce března do začátku května jsou kvetoucí stromy obalené květem dřív než listím */
vec3 leafCol(vec3 c,float rnd,float con,float s,vec2 p,float q){ float kv=floor(q*.2+.01),dr=q-5.*kv; if(kv>.5){ float j=s>2.5?smoothstep(3.55,3.9,s):1.-smoothstep(.02,.22,s),l=dot(c,vec3(.3,.6,.1)); if(j>fract(rnd*9.1)*.25+.02)return mix(c,(kv<1.5?vec3(.58,.35,.395):kv<2.5?vec3(.62,.61,.52):vec3(.66,.45,.035))*(.35+5.2*l),j); } if(s>3.2)s-=4.; if(con<.5&&s>2.05&&fract(rnd*13.7)<.8){ float l0=dot(c,vec3(.3,.6,.1)); c=mix(c,l0*vec3(1.35,1.02,.74),smoothstep(2.05,2.6,s)); return c; } float l=dot(c,vec3(.3,.6,.1)); float st_=(max(c.r,max(c.g,c.b))-min(c.r,min(c.g,c.b)))/max(max(c.r,max(c.g,c.b)),.01); c=mix(c,l*vec3(.71,1.18,.49),mix(.90,.50,smoothstep(.25,.6,st_))); c*=mix(vec3(.74,.84,.80),vec3(1.24,1.20,1.),rnd); if(con<.5){ float a=clamp(1.-abs(s-2.),0.,1.); a=smoothstep(.0,.8,a+(fract(rnd*7.3)-.5)*.5)*step(.02,a); vec3 y=l*podzim(dr,fract(rnd*5.1)); c=mix(c,y,a*.9); float sp=clamp(1.-abs(s),0.,1.); c=mix(c,l*vec3(1.05,1.55,.42)*1.15,sp*.7); return c*vec3(1.58,1.52,1.95); } return c*vec3(1.32,1.30,1.45); }          // jas a sytost korun podle letních fotek pod mrakem (strom : asfalt 0,5)
`;
const VETV = /* glsl */`float hv(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec3 valec(vec3 V){ float c=clamp(dot(V,uSun),-1.,1.),f=acos(c),d=.785*(sin(f)+(3.14159-f)*c)/3.14159; vec3 T=V-uSun*c; return normalize(uSun*d+T/max(length(T),.001)*sqrt(1.-d*d)); }   // tenký prut osvětlený jako válec: proti světlu je tmavý
`;
const IV = HGLSL + /* glsl */`
#ifdef OKOLI
in float iY; uniform float uCut;
#endif
in vec4 iA; in vec4 iB; uniform vec4 uVar[9]; uniform float uBare; uniform vec2 uAt; out vec3 vP; out vec4 vU; out vec4 vU2; out vec4 vW; flat out vec4 vR; out vec2 vQ; flat out float vW2; flat out float vGn; out vec2 vL; flat out vec3 vUl;
uniform vec3 uView; uniform float uOrtho;
void main(){ int k=int(iB.x+.5); vec4 vr=uVar[k]; float H=iA.z,R=iA.w; float rad=vr.y*H; float sx=clamp(R/(vr.x*H),.72,1.75); vUl=vec3(floor(mod(fract(iB.x+.004),.4)*100.+.1),iB.z>50.?min(2.15+.5*fract(iB.w*31.),H*.45):0.,(.03*H+.06)/rad);
#ifdef OKOLI

 float gy=iY; if(uCut>0.&&distance(uCam,vec3(iA.x,clamp(uCam.y,gy,gy+H),iA.y))<uCut){ gl_Position=vec4(2.,2.,2.,1.); vP=vec3(0); vU=vU2=vW=vec4(0); vR=vec4(0); vQ=vL=vec2(0); vW2=vGn=0.; return; }
#else
 float gy=hAt(iA.xy);
#endif
 vec3 c=vec3(iA.x,gy+H*.5-.05*H,iA.y); vec3 d=uOrtho>.5?uView:normalize(uCam-c); float ds=distance(uCam,c); float el=asin(clamp(d.y,-1.,1.)); vec3 r=normalize(vec3(-d.z,0,d.x)*-1.),u=cross(d,r); u=normalize(u); if(u.y<0.)u=-u; vec2 q=position.xy; float sway=sin(uTime*1.3+iA.x*.13+iA.y*.17)*length(uWind)*.0022*H*max(q.y,0.); vP=c+r*(q.x*rad*sx+sway)+u*q.y*rad; 
 float az=atan(d.z,d.x)-iB.z; float a=az/(PI*.25); a=a-8.*floor(a/8.); float a0=floor(a),fa=a-a0; float bare=(iB.y<.5&&uBare>iB.w&&(uSeason<3.5||mod(fract(iB.x+.004),.4)<.05))?1.:0.; if(k==8)bare=0.; float e=degrees(el); float er=e<20.?clamp((e-6.)/28.,0.,1.):e<51.?clamp((e-6.)/28.,0.,2.):clamp(1.+(e-34.)/34.,0.,2.); float e0=min(floor(er),1.),fe=er-e0; float base=float(k)*6.+bare*3.; 
 vec2 g=vec2(q.x*.5+.5,q.y*.5+.5); vec2 cs=vec2(1./16.,1./uAt.y); 
 #define CELL(aa,ee) ((vec2(mod(aa,8.)+(base+ee>=uAt.x?8.:0.),(base+ee>=uAt.x?base+ee-uAt.x:base+ee))+vec2(g.x,1.-g.y)*.985+.0075)*cs)
 { base-=bare*3.; float ar=floor(a+.5),ee=floor(er+.5); vL=CELL(ar,ee); base+=bare*3.; } vU=vec4(CELL(a0,e0),CELL(a0+1.,e0)); vU2=vec4(CELL(a0,e0+1.),CELL(a0+1.,e0+1.)); vW=vec4((1.-fa)*(1.-fe),fa*(1.-fe),(1.-fa)*fe,fa*fe); vQ=q; vGn=vr.w; vW2=rad*(k>5?.55:.80); vR=vec4(fract(iB.w*7.77),iB.y,gy,bare+float(k)*2.); gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const IF = WX + LEAF + VETV + /* glsl */`in vec2 vL; flat in vec3 vUl; in vec3 vP; in vec4 vU; in vec4 vU2; in vec4 vW; flat in vec4 vR; in vec2 vQ; flat in float vW2; flat in float vGn; uniform sampler2D tI; uniform float uFade; void main(){ vec4 w=vW; 
#ifdef LITE
 vec4 c=texture(tI,w.x+w.z>w.y+w.w?(w.x+w.y>w.z+w.w?vU.xy:vU2.xy):(w.x+w.y>w.z+w.w?vU.zw:vU2.zw));
#else
 vec4 a=texture(tI,vU.xy),b=texture(tI,vU.zw),c2=texture(tI,vU2.xy),d=texture(tI,vU2.zw); float al=a.a*w.x+b.a*w.y+c2.a*w.z+d.a*w.w; vec4 c=vec4((a.rgb*a.a*w.x+b.rgb*b.a*w.y+c2.rgb*c2.a*w.z+d.rgb*d.a*w.w)/max(al,.001),al);
#endif
 float lod=max(0.,log2(max(fwidth(vU.x)*2560.,1e-4))); float al2=c.a*(1.+lod*.28); bool bare=mod(vR.w,2.)>.5; vec3 a3=toLin(c.rgb);
#ifdef ZAVOJ
 if(!bare||c.a>=.55||c.a<.02)discard;
#else
 if(bare?c.a<.55:al2<.40)discard;
#endif
 if(vP.y-vR.z<vUl.y+.16*sin(vP.x*5.+vP.z*3.)&&abs(vQ.x)>vUl.z)discard;      /* koruna nad chodníkem je vyvětvená */
 vec3 V=normalize(uCam-vP); vec3 rt=normalize(vec3(V.z,0,-V.x)); vec3 N=normalize(V*sqrt(max(.05,1.-dot(vQ,vQ)*.9))*.75+rt*-vQ.x*1.1+vec3(0,1,0)*(vQ.y*.95+.32)); if(!bare)a3=leafCol(a3*vGn,vR.x,vR.y,uSeason,vP.xz,vUl.x); else { a3=a3*1.15+.006; N=normalize(mix(N,valec(V),.8)); } float ho=vP.y-vR.z; Mat m; m.a=a3; m.n=N; m.r=.82; m.f0=.03; float les=fract(vR.y)*2.5,sp=mix(1.,mix(.26,1.,smoothstep(-.8,.45,vQ.y)),les); m.ao=mix(.42,1.,clamp(vQ.y*.5+.62,0.,1.))*sp; m.em=vec3(0); m.sh=mix(.72,1.,clamp(vQ.y+.6,0.,1.))*mix(1.,sp,.7); m.sss=bare?.25:.85; m.so=vW2; float sn=uSnow*smoothstep(-.1,.75,N.y+(c.g-.3)); m.a=mix(m.a,vec3(.82,.85,.9),sn*(bare?.45:.78)); m.a*=1.-.25*uWet; vec3 col=lit(m,vP,V,vR.z); fin(col,vP,-.55);
#ifdef ZAVOJ
 oCol.a=c.a;
#endif
}`;
const GV = HGLSL + /* glsl */`
#ifdef VYSKA
in float iY;
#endif
in vec4 pos4; in vec3 nor; in vec2 uv2; in vec4 iA; in vec4 iB; uniform vec4 uVar[9]; uniform float uBare; out vec3 vP; out vec3 vN; out vec2 vU; flat out vec4 vR; out float vAO; out vec2 vK; flat out float vSo; flat out float vKh; flat out vec4 vUl; flat out float vBr; void main(){ int k=int(iB.x+.5); vBr=step(.4,fract(iB.x+.004)); vUl=vec4(floor(mod(fract(iB.x+.004),.4)*100.+.1),iB.z>50.?min(2.15+.5*fract(iB.w*31.),iA.z*.45):0.,iA.xy); float leaf=step(.0001,pos4.w); float bare=(iB.y<.5&&uBare>iB.w&&k<8&&(uSeason<3.5||mod(fract(iB.x+.004),.4)<.05))?1.:0.; float H=iA.z; float sx=clamp(iA.w/(uVar[k].x*H),.72,1.75); vec3 p=pos4.xyz*2.; float tr=leaf>.5?sx:mix(.72,sx,smoothstep(.030,.12,length(p.xz))); p*=H*vec3(tr,1.,tr); float ca=cos(iB.z),sa=sin(iB.z); p.xz=mat2(ca,sa,-sa,ca)*p.xz; vec3 n=nor; n.xz=mat2(ca,sa,-sa,ca)*n.xz; 
#ifdef VYSKA
 float gy=iY;
#else
 float gy=hAt(iA.xy);
#endif
 float w=length(uWind),h=p.y/H; float ph=iA.x*.13+iA.y*.17; p.xz+=uWind*.0042*H*h*h*(1.+.6*sin(uTime*1.25+ph)+.25*sin(uTime*2.9+ph*2.)); { float rv=length(p.xz),ky=sin(uTime*(1.45+.5*fract(ph))+ph+dot(pos4.xyz,vec3(11.,6.,9.)))*(.4+w)*.0052*max(rv-.05*H,0.); p+=vec3(-p.z/max(rv,.01),.8,p.x/max(rv,.01))*ky; }      /* kmen stojí, větve se kývou tím víc, čím dál od něj jsou */
 if(leaf>.5){ float f=sin(uTime*(4.+w*.5)+pos4.x*90.+pos4.z*70.)*(.008+.006*w); p+=n*f*(1.-.7*bare); } vKh=fract(sin(dot(nor,vec3(127.1,311.7,74.7))+pos4.w*51.)*43758.5453); if(leaf*bare>.5)p=vec3(0,-9.,0); vP=vec3(iA.x,gy-.06,iA.y)+p; vN=n; vU=uv2; vAO=leaf>.5?pos4.w*2.*.5:1.; vR=vec4(fract(iB.w*7.77),iB.y,gy,uVar[k].z); vK=vec2(leaf*(1.+bare),h); vSo=iA.w*.75; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const GF = WX + LEAF + VETV + /* glsl */`in vec3 vP; in vec3 vN; in vec2 vU; flat in vec4 vR; in float vAO; in vec2 vK; flat in float vSo; flat in float vKh; flat in vec4 vUl; flat in float vBr; uniform sampler2D tL;
/* borka: svislé klikaté hřebeny po 4 cm přetržené příčnými spárami; q = (po obvodu, výška) v metrech */
float borka(vec2 q){ float w=vn(q*vec2(7.,2.3))*1.6+vn(q*vec2(19.,6.))*.8,r=abs(fract(q.x*19.+w)-.5)*2.,c=vn(vec2(q.x*23.,q.y*11.)+w); return smoothstep(.05,.62,r)*(.55+.45*smoothstep(.22,.42,c)); }
void main(){ vec2 gx=dFdx(vU),gy=dFdy(vU); if(vP.y-vR.z<vUl.y+.16*sin(vP.x*5.+vP.z*3.)&&distance(vP.xz,vUl.zw)>.16+.25*step(vK.x,.5))discard; vec3 a; vec3 N=normalize(vN); float ny=-1.; vec3 V=uCam-vP; float d=length(V); V/=d; if(vK.x>.5&&d<45.){ float h=abs(dot(normalize(cross(dFdx(vP),dFdy(vP))),V)),r=fract(vKh*7.31); if(d<mix(1.,1.9,r)||h<mix(.13,.27,r))discard; } Mat m;    // karta listí viděná z hrany by byla roztažená čmouha
 m.em=vec3(0); m.so=vSo; m.f0=.04; if(vK.x>.5){ vec2 u=clamp(vU,.004,.996); float lt=floor(vR.w),lg=(vR.w-lt)*10.; vec4 t=textureGrad(tL,vec2((lt+u.x)*.25,(1.-u.y)*.5),gx*vec2(.25,-.5),gy*vec2(.25,-.5)); if(t.a<.42)discard; a=leafCol(toLin(t.rgb)*lg,vR.x,vR.y,uSeason,vP.xz,vUl.x); m.sss=.8; m.r=.80; m.ao=mix(.30,1.,vAO); m.sh=mix(.55,1.,vAO); if(!gl_FrontFacing)N=normalize(mix(N,-N,.12)); }
 else { float lt=floor(vR.w); vec2 u=vU*vec2(2.,3.6); vec2 g=vec2(fract(u.x),fract(u.y)); vec2 dx=gx*vec2(.5,1.8),dy=gy*vec2(.5,1.8); vec4 t=textureGrad(tL,vec2((lt+clamp(g.x,.01,.99))*.25,.5+clamp(g.y,.01,.99)*.5),dx,dy); a=toLin(t.rgb); { float l_=dot(a,vec3(.3,.6,.1)); a=mix(a,l_*vec3(1.08,.98,.86),.62)*.78+.006; } m.sss=0.; m.r=.95; m.ao=mix(.5,1.,clamp(vK.y*3.+.3,0.,1.))*.8; m.sh=1.;
  float bl=smoothstep(26.,9.,d),hz=vP.y-vR.z,od=length(vP.xz-vUl.zw),sl=step(abs(N.z),abs(N.x)); vec3 T=normalize(vec3(N.z,0.,-N.x)+1e-4); vec2 q=vec2(mix(vP.x,vP.z,sl),hz);
  if(bl>.01&&vBr<.5){ float h=borka(q),hx=borka(q+vec2(.008,0.)),hy=borka(q+vec2(0.,.012)); vec3 X=mix(vec3(1.,0.,0.),vec3(0.,0.,1.),sl); N=normalize(N-(X*(hx-h)+vec3(0.,1.,0.)*(hy-h)*.7)*1.1*bl); a*=mix(1.,.42+.86*h,bl*(1.-.5*smoothstep(.6,2.,od))); m.ao*=mix(1.,.55+.45*h,bl); }
  float li=smoothstep(.35,.8,vn(q*5.)*.6+vn(q*21.)*.4+.22*N.z*-1.+.25*smoothstep(1.2,0.,hz))*smoothstep(4.5,1.,hz)*(1.-vBr*.7); a=mix(a,vec3(.088,.100,.052)*(.7+.6*vn(q*60.)),li*.62);
  if(vBr>.5){ float tv=1.-smoothstep(.35,1.1,od),ca=smoothstep(.70,.80,vn(vec2(q.x*7.+floor(hz*23.)*.37,hz*46.)))*smoothstep(.35,.6,vn(vec2(q.x*9.,hz*23.))),ro=smoothstep(.56,.74,vn(q*vec2(6.,3.1)+3.)+.55*smoothstep(1.1,0.,hz)-.06),sk=vn(q*vec2(31.,90.)); vec3 b=mix(vec3(.60,.585,.545)*(.84+.2*sk),vec3(.050,.045,.040),max(ca*.9,ro*(.75+.25*sk))); a=mix(vec3(.060,.045,.038),b,tv); m.r=mix(.95,.7,tv); } }
 { float les=fract(vR.y)*2.5,sp=mix(1.,mix(.28,1.,smoothstep(.8,9.,vP.y-vR.z)),les); m.ao*=sp; m.sh*=mix(1.,sp,.6); } m.a=a*(1.-.25*uWet); m.n=N; float sn=uSnow*smoothstep(.35,.8,ny<0.?N.y:ny); m.a=mix(m.a,vec3(.82,.85,.9),sn*.8); fin(lit(m,vP,V,vR.z),vP,-.55); }`;
export class Veg {
  constructor(B) { this.B = B; }
  async load() {
    const { B } = this, q = B.q, U = B.U, W = B.world; const [kv, bs, bk, meta, geo, ti, tl] = await Promise.all([A.json('kvety.json'), A.bin('stromy.bin'), A.bin('kere.bin'), A.json('strom.json'), A.bin('strom.bin'), this.rgba('impostor.webp', q.tex < 1 ? 1 : 0), this.rgba('listi.webp', q.tex < 1 ? 1 : 0)]);
    const kvet = s => { const m = new Map(); ['r', 'b', 'z'].forEach((c, j) => { for (const i of kv[s][c]) m.set(i, j + 1); }); return m; }; this.kv = { s: kvet('s'), k: kvet('k'), o: kvet('o') };      /* co na jaře kvete: 1 růžově, 2 bíle, 3 žlutě */
    const dv = new DataView(bs), n0 = bs.byteLength / 8, T = this.T = []; const rn = i => { const x = Math.sin(i * 127.1 + 3.7) * 43758.5453; return x - Math.floor(x); };
    for (let i = 0; i < n0; i++) { const o = i * 8, x = dv.getInt16(o, true) / 10, z = -dv.getInt16(o + 2, true) / 10, h = dv.getUint8(o + 4) / 8; if (B.props.onTrack(x, z, 2.6) || W.uzly.zakaz(x, z) || W.uzly.podMostem(x, z)) continue; const sk = B.skaly?.je(x, z) || 0; if (sk > .2 && rn(i + .9) < .5 + .5 * sk) continue; /* na skalní stěně se udrží jen pár stromů */ const r = dv.getUint8(o + 5) / 20, con = dv.getUint8(o + 6), t = dv.getUint8(o + 7) / 255, a = rn(i), sl = r / h; let k = con ? (a < .55 ? 6 : 7) : h < 5.2 ? (a < .5 ? 3 : 5) : sl < .24 ? (a < .55 ? 4 : 0) : sl > .40 ? (a < .5 ? 2 : 1) : [0, 1, 2, 0, 1, 4, 5][Math.floor(a * 7)]; if (!con && t < .10 && h > 7 && rn(i + .3) < .5) k = 6; T.push({ x, z, h, r: Math.max(r, h * .13), k, con: k > 5 ? 1 : 0, a: rn(i + .7) * 2 * Math.PI, s: rn(i + .1) * .98 + .01, y: W.hAt(x, z), t, kv: this.kv.s.get(i) || 0 }); }
    const n = T.length; this.vars = meta.map(m => new THREE.Vector4(m.R, m.rad, m.lt + m.g[0] * .1, m.g[1])); const vu = { uVar: { value: this.vars }, uBare: { value: 0 }, tI: { value: ti }, tL: { value: tl }, uAt: { value: new THREE.Vector2(26, 26) }, uFade: { value: 1 }, uView: { value: new THREE.Vector3(0, 0, 1) }, uOrtho: { value: 0 } }; this.vu = vu; this.near = [40, 95].map(v => v * q.veg);
    // buňky 64 m
    this.cells = new Map(); T.forEach((t, i) => { const c = Math.floor(t.x / 64), d = Math.floor(t.z / 64), k = c * 4096 + d; let e = this.cells.get(k); if (!e) this.cells.set(k, e = { i: [], x: c * 64 + 32, z: d * 64 + 32, lo: 1e9, hi: -1e9 }); e.i.push(i); e.lo = Math.min(e.lo, t.y); e.hi = Math.max(e.hi, t.y + t.h); });
    for (const e of this.cells.values()) e.box = new THREE.Box3(new THREE.Vector3(e.x - 40, e.lo - 1, e.z - 40), new THREE.Vector3(e.x + 40, e.hi + 1, e.z + 40));
    const qg = new THREE.InstancedBufferGeometry(); qg.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); qg.setIndex([0, 1, 2, 0, 2, 3]); this.kmax = { usporna: 5000, stredni: 9000, vysoka: 14000, ultra: 20000 }[q.id] || 9000; const fa = new Float32Array(this.kmax * 4), fb = new Float32Array(this.kmax * 4); this.ia = new THREE.InstancedBufferAttribute(fa, 4); this.ib = new THREE.InstancedBufferAttribute(fb, 4); this.ia.setUsage(THREE.DynamicDrawUsage); this.ib.setUsage(THREE.DynamicDrawUsage); qg.setAttribute('iA', this.ia); qg.setAttribute('iB', this.ib); qg.instanceCount = 0;
    const D = { SHQ: q.shq, ...(q.id === 'usporna' ? { LITE: 1 } : {}) }; this.mI = mat(U, IV, IF, vu, { defines: D, p: { side: THREE.DoubleSide } }); this.imp = new THREE.Mesh(qg, this.mI); this.imp.frustumCulled = false; this.imp.renderOrder = 10; W.scene.add(this.imp);
    // geometrie zblízka
    this.mG = mat(U, GV, GF, vu, { defines: D, p: { side: THREE.DoubleSide } }); this.lod = [0, 1].map(l => meta.map((m, k) => { const [o, nv, ni] = m.lod[l], g = new THREE.InstancedBufferGeometry(); const s = new Int16Array(geo.slice(o, o + nv * 16)), b = new Int8Array(geo.slice(o, o + nv * 16)); const P = new THREE.InterleavedBuffer(s, 8), Q = new THREE.InterleavedBuffer(b, 16); g.setAttribute('pos4', new THREE.InterleavedBufferAttribute(P, 4, 0, true)); g.setAttribute('nor', new THREE.InterleavedBufferAttribute(Q, 3, 8, true)); const uv = new Float32Array(nv * 2); for (let i = 0; i < nv; i++) { const lf = s[i * 8 + 3] !== 0; uv[i * 2] = s[i * 8 + 6] / (lf ? 16384 : 256); uv[i * 2 + 1] = s[i * 8 + 7] / (lf ? 16384 : 256); } g.setAttribute('uv2', new THREE.BufferAttribute(uv, 2)); const p4 = new Float32Array(nv * 4); for (let i = 0; i < nv; i++) { p4[i * 4] = s[i * 8] / 32768; p4[i * 4 + 1] = s[i * 8 + 1] / 32768; p4[i * 4 + 2] = s[i * 8 + 2] / 32768; p4[i * 4 + 3] = s[i * 8 + 3] / 1000; } g.setAttribute('pos4', new THREE.BufferAttribute(p4, 4)); g.setAttribute('position', g.getAttribute('pos4')); g.setIndex(new THREE.BufferAttribute(new Uint16Array(geo.slice(o + nv * 16, o + nv * 16 + ni * 2)), 1)); const cap = l ? 700 : 160; const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4), c = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); a.setUsage(THREE.DynamicDrawUsage); c.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iA', a); g.setAttribute('iB', c); g.instanceCount = 0; const me = new THREE.Mesh(g, this.mG); me.frustumCulled = false; me.renderOrder = 2; W.scene.add(me); return { me, g, a, c, n: 0, cap, tri: ni / 3 }; }));
    this.pr = new Proutky(B, this.lod, meta, vu); this.bushes(bk); this.shadow(vu, D); this.zahrada(kv.zahrada || [], vu, D); this.last = new THREE.Vector3(1e9, 0, 0); await this.ringTrees(vu, D); return this;
  }
  /** Rostliny střešní zahrady u rotundy: stojí na střeše, proto mají vlastní výšku. Dvě kreslení, jen do 260 m. */
  zahrada(Z, vu, D) {
    this.zah = []; if (!Z.length) return; const m = mat(this.B.U, GV, GF, vu, { defines: { ...D, VYSKA: 1 }, p: { side: THREE.DoubleSide } }); for (const [k, L] of [[1, Z.filter(z => z[3] > 2.5)], [8, Z.filter(z => z[3] <= 2.5)]]) {
      const n = L.length, a = new Float32Array(n * 4), b = new Float32Array(n * 4), y = new Float32Array(n), g0 = this.lod[1][k].g, g = new THREE.InstancedBufferGeometry(); L.forEach(([x, yy, z, h, r], i) => { this.put(a, b, i, { x, z, h, r, k, con: 0, a: i * 2.1, s: (i * .37) % .9 + .05, d: k === 1 ? 0 : [4, 1, 3, 4][i % 4] }); y[i] = yy; });
      for (const q of ['pos4', 'nor', 'uv2', 'position']) g.setAttribute(q, g0.getAttribute(q)); g.setIndex(g0.index); g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(b, 4)); g.setAttribute('iY', new THREE.InstancedBufferAttribute(y, 1)); g.instanceCount = n; const me = new THREE.Mesh(g, m); me.frustumCulled = false; me.visible = false; me.renderOrder = 9; this.B.world.scene.add(me); this.zah.push(me);
    }
    this.zs = new THREE.Vector3(Z[0][0], Z[0][1], Z[0][2]);
  }
  /** Jak hustým křovím bod prochází (0–1): podle nejbližšího vysokého keře. */
  houstina(x, z) { let w = 0; const a0 = Math.floor((x - 2) / 64), a1 = Math.floor((x + 2) / 64), b0 = Math.floor((z - 2) / 64), b1 = Math.floor((z + 2) / 64); for (let a = a0; a <= a1; a++) for (let b = b0; b <= b1; b++) { const c = this.kc.get(a * 4096 + b); if (c) for (const i of c.i) { const t = this.K[i], dx = t.x - x, dz = t.z - z, R = t.r * .75 + .2; if (t.h > .9 && dx * dx + dz * dz < R * R) w = Math.max(w, Math.min(1, (1 - Math.hypot(dx, dz) / R) * 1.8) * Math.min(1, t.h / 1.7)); } } return w; }
  // hustota kmenů v okolí 9 m: v lese je pod korunami tma, osamělý strom má spodek osvětlený
  stinLesa(L) { const S = 6, A = 748, C = 470, g = new Uint8Array(A * C), kde = t => [Math.max(1, Math.min(A - 2, Math.floor((t.x + 2048) / S))), Math.max(1, Math.min(C - 2, Math.floor((t.z + 1536) / S)))]; for (const t of L) if (t.k < 8) { const [a, b] = kde(t); if (g[b * A + a] < 255) g[b * A + a]++; } for (const t of [...L, ...this.K]) { const [a, b] = kde(t); let n = 0; for (let d = -1; d < 2; d++) for (let e = -1; e < 2; e++) n += g[(b + d) * A + a + e]; t.les = Math.max(0, Math.min(1, (n - 5) / 8)); } this.hust = { g, S, A, C }; }
  doBunky(t) { const c = Math.floor(t.x / 64), d = Math.floor(t.z / 64), k = c * 4096 + d; let e = this.cells.get(k); if (!e) { this.cells.set(k, e = { i: [], x: c * 64 + 32, z: d * 64 + 32, lo: t.y, hi: t.y + t.h }); e.box = new THREE.Box3(new THREE.Vector3(e.x - 40, 0, e.z - 40), new THREE.Vector3(e.x + 40, 0, e.z + 40)); } e.i.push(this.T.length); this.T.push(t); e.lo = Math.min(e.lo, t.y); e.hi = Math.max(e.hi, t.y + t.h); e.box.min.y = e.lo - 1; e.box.max.y = e.hi + 1; }
  // pevné dávky stromů jako natáčené snímky; blízké stromy obce v nich mizí a kreslí se geometrií
  davky(L, krok, m, z) { const C = new Map(), base = this.imp.geometry; for (const t of L) { const k = Math.floor(t.x / krok) * 512 + Math.floor(t.z / krok); (C.get(k) || C.set(k, []).get(k)).push(t); }
    const out = []; for (const L of C.values()) { const c = L.length, a = new Float32Array(c * 4), b = new Float32Array(c * 4), y = new Float32Array(c), bx = new THREE.Box3(); L.forEach((t, j) => { a.set([t.x, t.z, t.h, t.r], j * 4); b.set([kod(t), t.con + .4 * (t.les || 0), t.a + (t.ul ? 62.8318 : 0), t.s], j * 4); y[j] = t.y; bx.expandByPoint(new THREE.Vector3(t.x, t.y - 2, t.z)); bx.expandByPoint(new THREE.Vector3(t.x, t.y + t.h + 1, t.z)); }); bx.expandByScalar(6); const G = new THREE.InstancedBufferGeometry(); G.setAttribute('position', base.getAttribute('position')); G.setIndex(base.index); G.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); G.setAttribute('iB', new THREE.InstancedBufferAttribute(b, 4)); G.setAttribute('iY', new THREE.InstancedBufferAttribute(y, 1)); G.instanceCount = c; const me = new THREE.Mesh(G, m); me.frustumCulled = false; me.renderOrder = 11; me.box = bx; this.B.world.scene.add(me); out.push(me); if (z) { const h = me.zavoj = new THREE.Mesh(G, z); h.frustumCulled = false; h.renderOrder = 55; h.visible = false; this.B.world.scene.add(h); } } return out; }
  async ringTrees(vu, D) {
    const q = this.B.q, dv = new DataView(await A.bin('okolni.bin')), n = dv.byteLength / 8, L = [], rn = i => { const x = Math.sin(i * 61.7 + 2.1) * 24634.63; return x - Math.floor(x); }, W = this.B.world; for (let i = 0; i < n; i++) { const o = i * 8, x = dv.getInt16(o, true) / 10, z = -dv.getInt16(o + 2, true) / 10; if (q.id === 'usporna' && i % 3 || q.id === 'stredni' && i % 6 > 4 && !W.inHero(x, z)) continue; if (this.B.props.onTrack(x, z, 3.2)) continue; const hh = dv.getUint8(o + 6), h = (hh & 254) / 6, r = dv.getUint8(o + 7) / 20, con = hh & 1, u = rn(i), ker = !con && r / h > .75; L.push({ x, z, h, r: ker ? h * .6 : Math.max(r, h * .16), y: dv.getInt16(o + 4, true) / 50 - (ker ? .05 : .3), k: ker ? 8 : con ? (u < .6 ? 6 : 7) : r / h > .34 ? (u < .5 ? 1 : 2) : [0, 1, 4, 5, 0][Math.floor(u * 5)], con, a: u * 2 * Math.PI, s: rn(i + .8) * .97 + .01, kv: this.kv.o.get(i) || 0 }); }
    const P = { side: THREE.DoubleSide }, uvnitr = L.filter(t => W.inHero(t.x, t.z)), venku = L.filter(t => !W.inHero(t.x, t.z)); for (const t of uvnitr) t.y = W.hAt(t.x, t.z); this.stinLesa(this.T.concat(uvnitr)); this.druhy = druhy(this.T.concat(uvnitr), W); for (const t of venku) t.d = [0, 2, 2, 3, 4, 4, 4][Math.floor(t.s * 41) % 7];
    const M = (cut, d, p = P) => mat(this.B.U, IV, IF, { ...vu, uCut: { value: cut } }, { defines: { ...D, OKOLI: 1, ...d }, p }), Z = { ...P, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
    this.rt = this.davky(venku, 640, M(0, { LITE: 1 }), M(0, { LITE: 1, ZAVOJ: 1 }, Z)); this.mt = this.davky(this.T.concat(uvnitr), 256, M(this.near[1], {}), M(this.near[1], { ZAVOJ: 1 }, Z));
    for (const t of uvnitr) if (t.k < 8) this.doBunky(t); // i lesní stromy se zblízka kreslí geometrií a vrhají stín
  }
  async rgba(u, half) { const o = await A.raw(u, half), t = new THREE.DataTexture(o.d, o.w, o.h, THREE.RGBAFormat); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return A.uvolni(t); }
  bushes(buf) { const dv = new DataView(buf), n = buf.byteLength / 6; this.K = []; const W = this.B.world; for (let i = 0; i < n; i++) { const o = i * 6, x = dv.getInt16(o, true) / 10, z = -dv.getInt16(o + 2, true) / 10, h = dv.getUint8(o + 4) / 100, t = dv.getUint8(o + 5) / 255; if (this.B.props.onTrack(x, z, 2.4) || W.uzly.zakaz(x, z)) continue; this.K.push({ x, z, h: Math.max(.5, h * 1.25), r: Math.max(.55, h * .75), k: 8, con: 0, a: t * 2 * Math.PI, s: (t * 7.3) % 1 * .9 + .05, y: 0, ...KER(x, z, t, this.kv.k.get(i)) }); } this.K = bezDlazby(this.K, W); this.kc = new Map(); this.K.forEach((t, i) => { const c = Math.floor(t.x / 64), d = Math.floor(t.z / 64), k = c * 4096 + d; let e = this.kc.get(k); if (!e) this.kc.set(k, e = { i: [], x: c * 64 + 32, z: d * 64 + 32 }); e.i.push(i); }); }
  shadow(vu, D) { // stíny: blízké stromy geometrií, ostatní snímkem otočeným ke slunci
    const S = this.B.sh.scene, U = this.B.U; const su = { ...vu, uOrtho: { value: 1 }, uView: U.uSun }; const FS = /* glsl */`in vec4 vU; in vec4 vU2; in vec4 vW; flat in vec4 vR; uniform sampler2D tI; void main(){ vec4 w=vW; float a=max(w.x+w.z>.5?texture(tI,w.x+w.y>.5?vU.xy:vU2.xy).a:0.,w.x+w.z>.5?0.:texture(tI,w.x+w.y>.5?vU.zw:vU2.zw).a); if(a<(mod(vR.w,2.)>.5?.24:.38))discard; oCol=vec4(1); }`; const n = this.smax = Math.min(16000, this.T.length); this.sG = [0, 1, 2].map(() => { const g = this.imp.geometry.clone(), a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), b = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); g.setAttribute('iA', a); g.setAttribute('iB', b); g.instanceCount = 0; return { g, a, b, klic: -1 }; }); this.sm = new THREE.Mesh(this.sG[0].g, mat(U, IV, FS, su, { p: { side: THREE.DoubleSide } })); this.sm.frustumCulled = false; S.add(this.sm); this.B.sh.plni.push((c, F) => this.stin(c, F));
  }
  obalKeru(c) { const b = new THREE.Box3(), W = this.B.world; for (const i of c.i) { const t = this.K[i], r = Math.max(t.r * 1.45, t.h * .3) + .5; t.yt = W.hAt(t.x, t.z); b.expandByPoint(new THREE.Vector3(t.x - r, t.yt - .6, t.z - r)); b.expandByPoint(new THREE.Vector3(t.x + r, t.yt + t.h * 1.2 + .6, t.z + r)); } return b; }
  put(a, b, i, t) { const o = i * 4; a[o] = t.x; a[o + 1] = t.z; a[o + 2] = t.h; a[o + 3] = t.r; b[o] = kod(t); b[o + 1] = t.con + .4 * (t.les || 0); b[o + 2] = t.a + (t.ul ? 62.8318 : 0); b[o + 3] = t.s; }
  /**
   * Stín stromů: do každé kaskády jen buňky, které v ní leží, do 700 m od oka. Každá kaskáda má vlastní seznam a plní ho, jen když se změní výběr buněk
   * (ty jsou po 64 m, kaskáda se hýbe po centimetrech, takže většina snímků nepočítá ani nenahrává nic).
   */
  stin(c, F) {
    const P = this.P, s = this.sG[c.i], L = []; let h = this.T.length; if (P) for (const e of this.cells.values()) if (Math.hypot(P.x - e.x, P.z - e.z) <= 745 && F.intersectsBox(e.box)) { L.push(e); h = (h * 31 + e.i[0]) | 0; }
    if (h !== s.klic) { s.klic = h; const a = s.a.array, b = s.b.array; let n = 0; for (const e of L) { const m = e.i.length; if (n + m > this.smax) break; if (e.sa?.length !== m * 4) { e.sa = new Float32Array(m * 4); e.sb = new Float32Array(m * 4); e.i.forEach((i, k) => this.put(e.sa, e.sb, k, this.T[i])); } a.set(e.sa, n * 4); b.set(e.sb, n * 4); n += m; } s.g.instanceCount = n; if (n) for (const q of [s.a, s.b]) { q.clearUpdateRanges(); q.addUpdateRange(0, n * 4); q.needsUpdate = true; } }
    this.sm.geometry = s.g; this.sm.visible = s.g.instanceCount > 0;
  }
  /** Obal stromu nebo keře: koruna smí být o něco širší, než říká poloměr, a ve větru se kývá. */
  videt(t, y, v, troj, jm) { const r = Math.max(t.r * 1.45, t.h * .3) + .4; return v.kvadr(t.x - r, y - .5, t.z - r, t.x + r, y + t.h * 1.12 + .4, t.z + r, troj, jm); }
  update(cam) {
    const P = this.P = cam.position, v = this.B.vid, q = this.B.q, far = q.id === 'usporna' ? 1100 : 3200; this.vu.uOrtho.value = 0;
    if (this.rt) { const hole = this.vu.uBare.value > 0; for (const L of [this.rt, this.mt]) for (const m of L) { const t = m.geometry.instanceCount * 2; m.visible = false; if (m.box.distanceToPoint(P) > far) v.daleko(t); else m.visible = v.box(m.box, t, 'stromy'); m.zavoj.visible = hole && m.visible; } }
    if (this.zs) { const o = this.zs.distanceTo(P) < 260; for (const m of this.zah) m.visible = o; }
    const s = this.B.U.uSeason.value; this.vu.uBare.value = s > 3 ? 1 - Math.max(0, Math.min(1, (s - 3.45) / .5)) : s > 2 ? Math.min(1, (s - 2) * 1.25) : 0;      /* na jaře raší postupně */
    const [n0, n1] = this.near, L = this.lod, ia = this.ia.array, ib = this.ib.array, S = this.S ??= []; let ni = 0; for (const l of L) for (const e of l) e.n = 0;
    // stromy geometrií: buňky od nejbližší, ve viditelné buňce strom po stromu; bližší podobu si strom drží o kus dál, než ji dostal (mrtvá zóna)
    S.length = 0; for (const c of this.cells.values()) { c.d = Math.hypot(P.x - c.x, P.z - c.z, Math.max(0, P.y - c.hi)); if (c.d < n1 + 50) S.push(c); } S.sort((a, b) => a.d - b.d);
    for (const c of S) { const vid = v.box(c.box, 0, 'stromy'); if (!vid) v.pripis(c.i.length, 0); else for (const i of c.i) { const t = this.T[i], e = Math.hypot(P.x - t.x, P.y - Math.max(t.y, Math.min(t.y + t.h, P.y)), P.z - t.z); if (e >= n1) { t.bl = 0; continue; } t.bl = e < (t.bl ? n0 * 1.1 : n0) ? 1 : 0; const m = L[t.bl ? 0 : 1][t.k]; if (m.n < m.cap && this.videt(t, t.y, v, m.tri, 'strom')) this.put(m.a.array, m.c.array, m.n++, t); } }
    const kd = 95 * q.veg; if (P.y < 140) for (const c of this.kc.values()) { const d = Math.hypot(P.x - c.x, P.z - c.z); if (d > kd + 46) continue; if (!v.box(c.box ??= this.obalKeru(c), 0, 'keře')) { v.pripis(c.i.length, c.i.length * 2); continue; } for (const i of c.i) { const t = this.K[i], e = Math.hypot(P.x - t.x, P.z - t.z); if (e > kd) continue; t.bl = e < (t.bl ? 17.6 : 16) ? 1 : 0; const m = L[t.bl ? 0 : 1][8], blizko = e < 34 && m.n < m.cap; if (!this.videt(t, t.yt, v, blizko ? m.tri : 2, 'keř')) continue; if (blizko) this.put(m.a.array, m.c.array, m.n++, t); else if (ni < this.kmax) this.put(ia, ib, ni++, t); } }
    this.imp.geometry.instanceCount = ni; this.imp.visible = ni > 0; const posli = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n * 4); a.needsUpdate = true; }; if (ni) { posli(this.ia, ni); posli(this.ib, ni); } for (const l of L) for (const m of l) { m.g.instanceCount = m.n; m.me.visible = m.n > 0; if (m.n) { posli(m.a, m.n); posli(m.c, m.n); } } this.pr.update(cam, this.vu.uBare.value); this.stat = { imp: ni, geo: L.map(l => l.reduce((a, b) => a + b.n, 0)) };
  }
}
