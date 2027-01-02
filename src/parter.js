// Obchodní parter: vlastní vrstva před stěnou domu – cihlové pilíře a překlady s hloubkou, ocelové rámy, nadsvětlíky, dveře a za sklem prodejna
// s regály, světly a podlahou (data píše tools/gen2/vylohy.py). Vlastní malý shader: fasáda domů by se s ním překládala několikrát déle.
import * as THREE from 'three';
import * as A from './assets.js';
import { mat, HGLSL, WX } from './spolecne.js';
import { OKNO } from './domy.js';

const PV = HGLSL + /* glsl */`in vec2 uf; in vec3 nn; in vec4 a0; in vec4 a1; in vec4 a2; in vec3 c0; in vec3 c1; out vec3 vP; out vec2 vF; out float vG; flat out vec3 vN; flat out vec4 v0; flat out vec4 v1; flat out vec4 v2; flat out vec3 k0; flat out vec3 k1;
void main(){ vP=position; vN=nn; vF=uf; v0=a0; v1=a1; v2=a2; k0=c0; k1=c1; vG=hAt(position.xz+nn.xz*1.2); gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }`;
// v0 = [x od, x do, horní hrana, dolní hrana], v1 = [druh (−1 zeď), sloupců, vodorovných dílů, výška nadsvětlíku], v2 = [sokl, podlaha, náhoda, vzor zdi]
const PF = WX + OKNO + /* glsl */`in vec3 vP; in vec2 vF; in float vG; flat in vec3 vN; flat in vec4 v0; flat in vec4 v1; flat in vec4 v2; flat in vec3 k0; flat in vec3 k1;
const vec3 ZB[8]=vec3[8](vec3(.62,.58,.50),vec3(.50,.36,.20),vec3(.62,.46,.12),vec3(.42,.07,.05),vec3(.10,.22,.10),vec3(.70,.68,.64),vec3(.10,.15,.30),vec3(.30,.16,.09));
/* zboží na regálu: u podél, v výška nad podlahou; kusy v řadách po 38 cm, z dálky splynou */
vec3 zbozi(vec2 q,float s,float px){ float r=floor(q.y/.38),w=.09+.11*hs(vec3(r,s,3.)),c=floor(q.x/w),g=floor(c/4.); vec3 b=ZB[int(hs(vec3(g,r,s))*7.99)]*(.55+.6*hs(vec3(c,r,s+5.))); b=mix(vec3(dot(b,vec3(.3,.6,.1)))*vec3(1.08,1.,.88),b,.58); b*=mix(1.,.55,step(.86+.1*hs(vec3(c,r,s+8.)),fract(q.x/w)))*mix(1.,.62,step(.50+.16*hs(vec3(c,r,s+9.)),fract(q.y/.38))); float l=fract(q.y/.38); b=mix(b,vec3(.30,.26,.21),smoothstep(.04,.2,px)*.75); return b*smoothstep(.0,.10,l)*mix(1.,.28,smoothstep(.66,.94,l)); }
/* zboží podle oboru: 1 květiny, 2 pečivo, 3 oděvy, 4 nářadí a elektro, 5 víno, 6 knihy; jinak pestré krabice */
vec3 oborove(vec2 q,float s,float px,int pt){
 if(pt==0||pt>6)return zbozi(q,s,px); float bl=smoothstep(.05,.16,px),l=fract(q.y/.38),r=floor(q.y/.38),pol=smoothstep(.0,.10,l)*mix(1.,.28,smoothstep(.66,.94,l)); vec3 b,pr;
 if(pt==4){ b=zbozi(q*vec2(.55,1.),s,px); return mix(vec3(dot(b,vec3(.3,.6,.1))),b,.45)*.85; }
 if(pt==5){ float w=.088,c=floor(q.x/w),fx=abs(fract(q.x/w)-.5),h=hs(vec3(c,r,s)); float t=max(step(fx,.37)*step(l,.52),step(fx,.13)*step(l,.84)); b=mix(vec3(.15,.09,.05),mix(vec3(.018,.045,.02),vec3(.11,.045,.018),step(.55,h)),t); b=mix(b,vec3(.60,.54,.40)*(.7+.5*fract(h*7.)),step(fx,.35)*step(.14,l)*step(l,.34)); pr=vec3(.14,.10,.07); }
 else if(pt==6){ float k=floor(q.x/.5),w=.028+.018*hs(vec3(k,r,s)),c=floor(q.x/w),h=hs(vec3(c,r,s+2.)); b=mix(vec3(.03),ZB[int(h*7.99)]*(.35+.45*fract(h*13.)),step(l,.60+.24*fract(h*5.))); b=mix(b,b*1.8+.05,step(.40,l)*step(l,.46)*step(.5,fract(h*3.))); pr=vec3(.15,.12,.10); }
 else if(pt==3){ float y=mod(q.y,1.02),k=floor(q.x/.9),c=floor(q.x/.052),h=hs(vec3(c,k,s)); vec3 u=ZB[int(fract(hs(vec3(k,floor(q.y/1.02),s))+h*.35)*7.99)]*(.5+.55*h); b=mix(vec3(.46,.44,.41),u*(.65+.5*fract(q.x/.052)),step(.10+.14*fract(h*9.),y)*step(y,.86)); b=mix(b,vec3(.40),step(.885,y)*step(y,.905)); pr=mix(vec3(.46,.44,.41),ZB[int(hs(vec3(k,1.,s))*7.99)],.45); return mix(b,pr,bl*.8); }
 else if(pt==2){ float w=.24,c=floor(q.x/w),h=hs(vec3(c,r,s)); vec2 e=vec2((fract(q.x/w)-.5)/.44,(l-.26)/(.20+.10*h)); float t=smoothstep(1.,.75,dot(e,e)); b=mix(vec3(.34,.23,.13),mix(vec3(.50,.27,.09),vec3(.24,.10,.035),h)*(1.-.35*dot(e,e)+.3*smoothstep(.0,.9,-e.x*e.y)),t); pr=vec3(.36,.22,.10); }
 else { vec2 g=q/vec2(.15,.17); g.x+=.5*mod(floor(g.y),2.); vec2 c=floor(g); float h=hs(vec3(c,s)),d=length(fract(g)-.5-.18*vec2(h-.5,fract(h*7.)-.5)); vec3 kv=h<.22?vec3(.60,.05,.07):h<.42?vec3(.72,.30,.42):h<.58?vec3(.74,.54,.06):h<.76?vec3(.72,.70,.64):vec3(.30,.12,.44); b=mix(vec3(.045,.11,.03)*(.6+.9*vn(q*23.)),kv,smoothstep(.36,.26,d)*step(.25,fract(h*3.7))); pr=vec3(.20,.17,.12); return mix(b,pr,bl*.7); }
 return mix(b,pr,bl*.8)*pol; }
/* vnitřek prodejny: bod na skle (x podél stěny, y dolů), směr sl na metr hloubky, podlaha yf, strop yc, druh; vrací světlo, které vyjde ven */
vec3 prodejna(vec2 q,vec2 sl,float yf,float yc,int dr,int pt,float sd,vec3 N,float ao,float px){
 float od=dr==1?10.5:dr==2?6.:7.,ot=smoothstep(od-.3,od,uHour)*(1.-smoothstep(dr==1?23.:dr==2?22.:21.,dr==1?23.3:dr==2?22.3:21.3,uHour));
 vec3 lc=dr==1||pt==5?vec3(1.,.72,.42):pt==2?vec3(1.,.77,.50):pt==4||pt==6?vec3(.97,.98,.94):dr==5?vec3(1.,.86,.68):dr==9?vec3(1.,.94,.84):vec3(.96,1.,.97); float D=dr==0?13.:dr==2?10.:dr==4||dr==9?(pt==7?11.:5.):7.5,sil=dr==6?.02:mix(.06,1.,ot); vec3 zv=amb(N)/PI; float noc=.0105*uExp,den=dot(zv,vec3(.3,.6,.1))*(1.-uNight); vec3 sv=lc*(noc*uNight+den*.42)*sil;
 float zs=D; int kam=0; if(sl.y<-1e-4){ float z=(yf-q.y)/-sl.y; if(z<zs){ zs=z; kam=1; } } if(sl.y>1e-4){ float z=(q.y-yc)/sl.y; if(z<zs){ zs=z; kam=2; } }
 vec3 Z=dr==0?vec3(1.1,3.6,7.2):dr==1?vec3(1.4,3.2,5.4):vec3(1.1,3.,5.4);
 for(int i=0;i<3;i++){ float z=Z[i]; if(z>zs)break; vec2 h=q-sl*z; float v=yf-h.y; if(v<0.)break; float bun=dr==0?3.4:2.1,lx=fract(h.x/bun+float(i)*.37)*bun,je=hs(vec3(floor(h.x/bun+float(i)*.37),float(i),sd)),d=1./(1.+.05*z*z),dx=abs(lx-1.05);
  if(dr==0||dr==3||dr==5){ float H=i==0?.95:dr==3?2.05:pt==6?2.1:1.75; if(v<H&&lx>.28&&je>(i==0?.45:.12)){ vec3 b=oborove(vec2(h.x,v),sd+float(i),px,pt); if(dr==3)b=mix(vec3(.80),b,.55); return b*(sv*(.55+.35*v/H)+zv*.22*d*ao); } }
  else if(dr==1){ if(v<.76&&v>.71&&dx<.62||v<.71&&dx<.05||v<.95&&abs(dx-.78)<.045||v<.48&&v>.42&&dx>.60&&dx<.98)return vec3(.20,.11,.06)*(sv*.9+zv*.2*d*ao); if(i==1&&v>1.75&&v<2.02&&dx<.17*(1.+2.2*(2.02-v)))return lc*(noc*uNight*4.+den*.8)*sil; }
  else if(dr==2){ if(je>.35&&(v<1.35&&abs(dx-.34)<.035||v<.22&&dx<.42||v>1.1&&v<1.38&&dx<.20))return vec3(.05)*(sv+zv*.2*d); }
  else if(dr==9&&i==1&&pt==0){ if(v<.62&&v>.45&&dx<.27||v>=.62&&v<1.12&&dx<.23||v<.45&&dx<.035||v<.05&&dx<.25)return vec3(.045,.042,.045)*(sv*1.1+zv*.3*d)+lc*.02*sv*step(.60,v); }
  else if(dr==4&&pt==7){ if(i<2&&je>.25){ float ax=(lx-1.05)*.62,st=v<.62?1.:smoothstep(.66,.58,abs(ax+.04)+(v-.62)*.55); if(v>.16&&v<1.40&&st>.5){ vec3 b=v>.80&&v<1.32?vec3(.035,.045,.055):ZB[int(je*7.99)]*.9+.04; if(v<.36&&abs(abs(ax)-.44)<.16)b=vec3(.03); return b*(sv*1.2+zv*.35*d*ao)+sv*.05*step(.60,v)*step(v,.66); } } }
  else if(dr==4&&i==1){ if(v<.76&&v>.70&&dx<.8)return vec3(.50,.42,.32)*(sv*.8+zv*.2*d*ao); if(v<1.18&&v>.80&&dx<.28)return vec3(.05,.07,.10)*(sv+zv*.2); } }
 vec2 h=q-sl*zs; float d=1./(1.+.03*zs*zs),rad=smoothstep(.07,.045,abs(fract(zs/2.7)-.35)*2.7)*(1.-smoothstep(.25,.9,px)); vec3 b;
 if(kam==2){ vec3 c=vec3(.72)*(sv*.45+zv*.10*d*ao); if(dr==1||dr==5||dr==9){ vec2 g=(fract(vec2(h.x,zs)/vec2(1.25,1.5))-.5)*vec2(1.25,1.5); return c+lc*(noc*uNight*9.+den*1.8)*sil*smoothstep(.075,.05,length(g))*(1.-smoothstep(.12,.5,px)); } return dr>5?c:mix(c,lc*(noc*uNight*3.2+den*1.05)*sil,rad*step(.05,fract(h.x/1.55))); }
 if(kam==1){ vec2 g=abs(fract(vec2(h.x,zs)/.45)-.5)*.45; b=dr==1?vec3(.20,.12,.07)*(.8+.4*hs(vec3(floor(h.x/.14),1.,sd))):dr==2?vec3(.07,.07,.075):vec3(.46,.44,.40)*(1.-.25*smoothstep(.214,.222,max(g.x,g.y))*(1.-smoothstep(.02,.12,px))); return b*(sv*.75+zv*.30*d*ao)+(dr==0||dr==3?sv*.10*rad:vec3(0)); }
 float vz=yf-h.y; if(dr==9){ vec3 st=mix(vec3(.62,.60,.56),ZB[int(fract(sd*3.1)*7.99)]+.25,.22); if(pt==1){ vec2 g=vec2(fract(h.x/.64)-.5,fract(vz/.90)-.5)*vec2(.64,.90); float rr=length(g-vec2(0.,-.04)); b=vz<1.8?(rr<.15?vec3(.035,.05,.06):rr<.19?vec3(.42):max(abs(g.x)-.30,abs(g.y)-.43)>0.?vec3(.16):vec3(.68)):st; return b*(sv*.75+zv*.12*d*ao); }
  float mx=abs(fract(h.x/1.55)-.5)*1.55; if(mx<.36&&vz>.80&&vz<1.90)return vec3(.50,.53,.54)*(sv*(.55+.5*vn(h*vec2(3.1,2.3)))+zv*.5*ao); if(mx<.40&&vz>1.92&&vz<1.99)return lc*(noc*uNight*5.+den*1.3)*sil; b=vz<.76&&vz>.70&&mx<.52?vec3(.10,.07,.05):vz>1.05&&vz<1.10&&mx>.50?vec3(.20):st; return b*(sv*.72+zv*.12*d*ao); }
 if(dr==1){ if(vz>1.10&&vz<2.15&&fract(h.x/6.2+sd)<.55)return oborove(vec2(h.x,vz),sd+4.,px,5)*(sv*1.3+zv*.12*d*ao)+lc*(noc*uNight*.55+den*.22)*sil*smoothstep(.34,.0,fract(vz/.38)); if(vz<1.10&&fract(h.x/6.2+sd)<.62)return mix(vec3(.10,.055,.03),vec3(.16,.16,.165),step(1.05,vz))*(sv*.9+zv*.14*d*ao); }
 b=dr==0||dr==5?mix(pt==5||pt==6?vec3(.30,.20,.12):vec3(.52,.42,.26),oborove(vec2(h.x,vz),sd+9.,px,pt),step(vz,2.1)*.85):dr==1?mix(vec3(.30,.18,.12),vec3(.34,.30,.22),fract(sd*5.3)):dr==2?vec3(.26,.27,.29):vec3(.58,.56,.51); return b*(sv*.62+zv*.10*d*ao); }
void main(){ vec3 V=uCam-vP; float dist=length(V); V/=dist; vec3 N=vN; gNg=N; vec3 T=normalize(vec3(N.z,1e-5,-N.x)); vec2 gx=dFdx(vF),gy=dFdy(vF),fw=abs(gx)+abs(gy); float px=max(fw.x,fw.y),w=fw.x+fw.y,ho=vP.y-vG,rf=0.; float aoG=textureLod(tAO,heroUv(vP+N*2.2),0.).r; if(ho<-.5)discard;
 Mat r; r.em=vec3(0); r.sh=1.; r.sss=0.; r.so=0.; r.f0=.05; r.r=.42; r.n=N; r.ao=(aoG*.85+.15)*mix(.72,1.,clamp(ho/1.6,0.,1.)); int dr=int(floor(v1.x+.5)); vec2 f=vF; vec3 c=vec3(0); float wl=1.,zne=0.,zast=1.;      // osvětlení se počítá jednou: wl = podíl matného povrchu, c = sklo pod ním (pětkrát vložené lit() nevešlo do registrů HD 520)
 if(dr<0){ // zeď parteru: cihlový obklad 25 × 7,5 cm s rozpitou spárou, nebo hladký kámen
  vec3 a=k0; float sm=smoothstep(.55,.85,vn(vec2(f.x*3.1,f.y*.35))); if(v2.w>1.5){ /* rezavý plech: tabule se spárou a nýty, skvrny a stékance rzi */ float n1=fbm(f*vec2(1.3,.9)+v2.z),n2=vn(f*vec2(9.,2.2)+v2.z*3.),n3=vn(f*31.); a*=mix(vec3(.66,.62,.68),vec3(1.38,1.26,1.02),smoothstep(.22,.80,n1*.70+n2*.20+n3*.10))*(.86+.28*n3); float ys=abs(fract((f.y-.35)/1.25+.5)-.5)*1.25; a*=1.-.72*(1.-smoothstep(.006,.006+w,ys)); vec2 ny=vec2(abs(fract(f.x/.42)-.5)*.42,abs(ys-.045)); a*=1.-.45*(1.-smoothstep(.008,.008+w,length(ny)))*(1.-smoothstep(.01,.05,px)); } else if(v2.w>.5){ float ra=floor(f.y/.075),cx=f.x/.255+.5*mod(ra,2.),cq=floor(cx); vec2 sp=vec2(min(fract(cx),1.-fract(cx))*.255,min(fract(f.y/.075),1.-fract(f.y/.075))*.075); a*=mix(1.,.74+.52*hs(vec3(cq,ra,floor(v2.z))),smoothstep(.12,.02,px)); a=mix(a,vec3(.25,.235,.21),(1.-smoothstep(.004,.008,min(sp.x,sp.y)))*.8*(1.-smoothstep(.006,.03,px))); } else { float e=min(fract(f.x/1.2),1.-fract(f.x/1.2))*1.2; a*=(.9+.16*hs(vec3(floor(f.x/1.2),floor(f.y/.6),v2.z)))*mix(1.,.55,(1.-smoothstep(.004,.008,e))*(1.-smoothstep(.01,.04,px))); }
  a*=mix(vec3(1.),vec3(.72,.70,.66),sm*.55)*mix(vec3(.62,.60,.56),vec3(1.),smoothstep(.0,.45+.5*vn(vec2(f.x*1.7,3.)),ho)); r.a=a; r.r=.86; r.f0=.04; zne=.9; }
 else { bool dve=dr>=10; if(dve)dr-=10; vec2 p=f-v0.xz,wh=vec2(v0.y-v0.x,v0.w-v0.z); float cn=max(v1.y,1.),rn=v1.z,tH=v1.w,nl=dot(N,uSun),shw=nl>0.?shadow(vP,N,nl):0.; vec3 rc=k0*(.92+.12*vn(f*vec2(5.,2.)));
 if(dr==7){ float e=min(min(p.x,wh.x-p.x),p.y),st=abs(p.x-wh.x*.5); r.a=rc*mix(1.,.55,(1.-smoothstep(.035,.035+w,abs(e-.07)))*.6+(1.-smoothstep(.004,.004+w,st))*step(1.3,wh.x)); zne=.6; }
 else { float bx=wh.x/cn,fx=abs(fract(p.x/bx+.5)-.5)*bx,fy=p.y; if(tH>.02)fy=min(fy,abs(p.y-tH)); if(rn>.5&&p.y>tH){ float ra=(wh.y-tH)/(rn+1.); fy=min(fy,abs(fract((p.y-tH)/ra+.5)-.5)*ra); } float sir=dve?.065:.042,v=v2.y-f.y; if(dve)fy=min(fy,abs(v-.98)); float fr=clamp((sir-min(fx,fy))/max(w*.5,.002)+.5,0.,1.)*min(1.,sir*2./max(w*.5,.002)),sok=1.-smoothstep(v2.x,v2.x+w,ho);
 vec3 vt=vec3(dot(V,T),-V.y,max(dot(V,N),.06)); vec2 sl=vt.xy/vt.z,sk=floor(vec2(p.x/bx,p.y>tH?1.:0.)); vec3 rm=rc*mix(1.,.72,sok*smoothstep(.10,.0,ho)); float mr=max(fr,sok);
 if(k1.x>=0.&&p.y<tH){ vec3 pa=k1*(.94+.1*hs(vec3(sk,v2.z))); r.a=mix(pa,rm,mr); r.r=mix(.30,.42,mr); r.em=pa*(uNight*.0016*uExp*(1.-mr)); }        // neprůhledný barevný pás nad výlohou
 else { vec3 zv=amb(N)/PI,in_=dr==8?vec3(.012)*zv:prodejna(f,sl,v2.y,min(v2.y-3.25,v0.z+.05),dr,int(v2.w+.5),v2.z,N,r.ao,px); float pl=hs(vec3(sk,v2.z+3.)),xx=fract(p.x/bx)*bx;
  if(!dve&&dr!=2&&dr<8&&pl<.14&&v>.9&&v<1.75&&xx>.25&&xx<min(.85,bx-.12))in_=mix(vec3(.62,.60,.55),ZB[int(pl*50.)],step(.35,fract(v*3.1+pl*9.)))*(zv*.45+uSunCol*max(nl,0.)*shw*.20);        // plakáty zevnitř na skle
  if(dr==4&&!dve&&pl>.30)in_=mix(in_,mix(vec3(.60,.66,.66),vec3(.42,.58,.60),smoothstep(1.9,.9,v))*(zv*.75+uSunCol*max(nl,0.)*shw*.22),step(.72,v)*step(v,1.95)*.72);        // mléčná fólie
  if(dr==2||dr==6)in_=mix(in_,(dr==2?vec3(.012,.012,.014):vec3(.36,.34,.30)*(.8+.3*vn(f*vec2(1.7,2.3))))*(zv*.8+uSunCol*max(nl,0.)*shw*.28),step(v,2.55)*.97);        // tmavá fólie, nebo papír přes prázdnou výlohu
  oknoP=vP.xz+sk*3.; c=glass(V,N,shw,in_,(hs(vec3(sk,v2.z+7.))-.5)*.018); c+=zrc(reflect(-V,N))*.055; r.a=rm; wl=mr; }
 if(dve&&v>.75&&v<1.45&&px<.05){ float kl=1.-smoothstep(.014,.014+w,abs(abs(p.x-wh.x*.5)-.11)); r.a=mix(r.a,vec3(.62),kl); r.r=mix(r.r,.25,kl); r.f0=mix(r.f0,.5,kl); wl=max(wl,kl); }
 zast=mix(.5,1.,smoothstep(0.,.14,p.y))*mix(.75,1.,smoothstep(0.,.07,min(p.x,wh.x-p.x))); } }
 if(zne>0.)wx(r,vP,zne,0.,0.,rf); if(wl>.002)c=mix(c,lit(r,vP,V,vG),wl); fin(c*zast,vP,0.); }`;        // překlad a pilíře vrhají na sklo úzký stín

const CIHLA_VEN = .15, SKLO_VEN = .045, POD = 1.4;                           // jak daleko před zdí leží obklad a sklo; kolik metrů pod zem sahá vrstva
/** Večer padá z výloh světlo na chodník: pruh před sklem v mapě osvětlení (lampy.js), teplé provozovny do prvního kanálu, studené do druhého. */
function rozsvit(B, J) {
  const T = B.U.tLamp.value, W = B.world; if (!T?.image) return null; const d = T.image.data, tma = d.slice(), w = T.image.width, h = T.image.height;
  for (const s of J) {
    const [x, , z, ex, ez, nx, nz] = s.r;
    for (const [a, b, , , dr0, , , , , , , , , , , , , obor = 0] of s.p) {
      const dr = dr0 >= 10 ? dr0 - 10 : dr0; if (dr === 2 || dr >= 6 && dr <= 8) continue; const ch = dr === 1 || obor === 2 || obor === 5 ? 0 : 1, I = dr === 0 || dr === 3 ? 1.5 : 1.05, n = Math.max(1, Math.round((b - a) / 1.5)), R = 6.5;
      for (let k = 0; k < n; k++) {
        const u = a + (b - a) * (k + .5) / n, cx = (x + ex * u + nx * .9 - W.X0) / 2, cz = (z + ez * u + nz * .9 - W.Z0) / 2;
        for (let j = Math.max(0, Math.floor(cz - R / 2)); j <= Math.min(h - 1, cz + R / 2); j++) for (let i = Math.max(0, Math.floor(cx - R / 2)); i <= Math.min(w - 1, cx + R / 2); i++) {
          const dx = (i + .5 - cx) * 2, dz = (j + .5 - cz) * 2, r2 = dx * dx + dz * dz; if (r2 > R * R || dx * nx + dz * nz < -1.6) continue;
          const q = (j * w + i) * 2 + ch, l = d[q] / 255; d[q] = Math.min(255, Math.sqrt(l * l + I * (1 - r2 / (R * R)) ** 2 / (1 + r2 * .22) / 2.2 / Math.sqrt(n) * 1.3) * 255);
        }
      }
    }
  }
  const sviti = d.slice(); let bylo = true; T.needsUpdate = true;
  /* po zavření obchodů chodník zhasne */ return hod => { const ma = hod > 6.5 && hod < 22.2; if (ma === bylo) return; bylo = ma; d.set(ma ? sviti : tma); T.needsUpdate = true; };
}
/** Načte výlohy a postaví z nich jednu síť. */
export async function parter(B) {
  const J = await A.json('vylohy.json').catch(() => null); if (!J?.length) return null; const S = [], W = B.world;
  const at = { position: 3, uf: 2, nn: 3, a0: 4, a1: 4, a2: 4, c0: 3, c1: 3 }, D = Object.fromEntries(Object.keys(at).map(k => [k, []])), I = []; let n = 0;
  for (const s of J) {
    const [x, y, z, ex, ez, nx, nz] = s.r, bod = (f, h, v) => [x + ex * f + nx * v, y - h, z + ez * f + nz * v], zem = f => y - W.hAt(x + ex * f + nx, z + ez * f + nz) + POD;
    const ctyr = (P, F, N, R) => { for (let i = 0; i < 4; i++) { D.position.push(...P[i]); D.uf.push(...F[i]); D.nn.push(...N); for (const k of ['a0', 'a1', 'a2', 'c0', 'c1']) D[k].push(...R[k]); } I.push(n, n + 1, n + 2, n, n + 2, n + 3); n += 4; };
    for (const [a, b, t, d0] of s.zdi) { // obklad: čelo, boky, spodek nebo vršek
      const d = d0 < 0 ? Math.max(zem(a), zem(b)) : d0, v = CIHLA_VEN, R = { a0: [a, b, t, d], a1: [-1, 0, 0, 0], a2: [0, 0, s.d[1] * 3.7, s.vzor], c0: s.zed, c1: [0, 0, 0] };
      ctyr([bod(a, t, v), bod(a, d, v), bod(b, d, v), bod(b, t, v)], [[a, t], [a, d], [b, d], [b, t]], [nx, 0, nz], R); ctyr([bod(a, t, 0), bod(a, d, 0), bod(a, d, v), bod(a, t, v)], [[a, t], [a, d], [a + v, d], [a + v, t]], [-ex, 0, -ez], R); ctyr([bod(b, t, v), bod(b, d, v), bod(b, d, 0), bod(b, t, 0)], [[b, t], [b, d], [b + v, d], [b + v, t]], [ex, 0, ez], R);
      ctyr([bod(a, t, 0), bod(a, t, v), bod(b, t, v), bod(b, t, 0)], [[a, t], [a, t + v], [b, t + v], [b, t]], [0, 1, 0], R); if (d0 >= 0) ctyr([bod(a, d, v), bod(a, d, 0), bod(b, d, 0), bod(b, d, v)], [[a, d], [a, d - v], [b, d - v], [b, d]], [0, -1, 0], R);
    }
    for (const [a, b, t, d0, dr, sl, ra, pas, sokl, pod, nah, r, g, m, pr, pg, pb, obor = 0] of s.p) { const d = d0 < 0 ? Math.max(zem(a), zem(b)) : d0, v = dr >= 10 || dr === 7 ? SKLO_VEN - .02 : SKLO_VEN; ctyr([bod(a, t, v), bod(a, d, v), bod(b, d, v), bod(b, t, v)], [[a, t], [a, d], [b, d], [b, t]], [nx, 0, nz], { a0: [a, b, t, d], a1: [dr, sl, ra, pas], a2: [sokl, pod, nah, obor], c0: [r, g, m], c1: [pr, pg, pb] }); }
    S.push(s.d);
  }
  const update = rozsvit(B, J);
  const g = new THREE.BufferGeometry(); for (const k in at) g.setAttribute(k, new THREE.Float32BufferAttribute(D[k], at[k])); g.setIndex(I); g.computeBoundingSphere();
  const m = new THREE.Mesh(g, mat(B.U, PV, PF, { uLit: B.U.uLit }, { defines: { SHQ: B.q.shq, ...(B.q.id === 'usporna' ? { LITE: 1 } : {}) }, p: { side: THREE.DoubleSide } })); m.matrixAutoUpdate = false; m.renderOrder = 1; W.scene.add(m); return { m, update, steny: S, poli: J.reduce((a, s) => a + s.p.length, 0) };
}
