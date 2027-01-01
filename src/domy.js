// Domy: čistá geometrie, fasády počítané z tabulek (patra × sloupce oken, lodžie, barevná pole) – žádné fotografie
import { bloky, obal, pevna, slij } from './slij.js';
import * as THREE from 'three';
import * as A from './assets.js';
import { mat, HGLSL, WX } from './spolecne.js';
import { VZOR, BUNKA } from './povrch.js';

const DV = HGLSL + /* glsl */`in vec2 uf; in vec4 nk; in float pid; out vec3 vP; flat out vec3 vN; out vec2 vF; flat out float vK; flat out float vI; out float vG;
void main(){ vec4 w=modelMatrix*vec4(position.xyz,1.); vP=w.xyz; vN=normalize(nk.xyz); vK=floor(nk.w*127.+.5); vI=pid; vF=uf/250.; vG=hAt(vP.xz+vN.xz*1.5); gl_Position=projectionMatrix*viewMatrix*w; }`;

// společné pro fasády: okna s ostěním, rámy, sklem a pokojem za ním
export const OKNO = /* glsl */`
vec3 lampc(float s){ return s<.52?vec3(1.,.66,.34):s<.80?vec3(1.,.80,.56):s<.93?vec3(.92,.95,1.):vec3(.42,.58,1.); }
vec2 oknoP; // poloha okna, aby se v každém zrcadlilo něco jiného
vec3 zrc(vec3 R){ float az=atan(R.z,R.x)*3.2+floor(oknoP.x*.021)*1.7+floor(oknoP.y*.021)*2.3,i=floor(az*2.),e=R.y; float st=.02+.09*vn(vec2(az*7.,3.))*(.4+.6*vn(vec2(az*31.,5.))),h=max(.04+.24*h11(i*1.31+2.)*step(.35,h11(i*2.7)),st); vec3 s=skyLut(normalize(vec3(R.x,max(e,.0)+.02,R.z)))*.75+amb(vec3(0,1,0))/PI*.25; vec3 f=normalize(vec3(-R.x,.0,-R.z)); float sl=max(dot(f,uSun),0.); vec3 d=(amb(f)/PI+uSunCol*sl/PI*.75)*mix(.16,.46,h11(i*5.1)); d*=mix(1.,.5,step(.42,fract(az*13.))*step(.38,fract(e*31.))); vec3 z=vec3(.055,.075,.035)*(amb(vec3(0,1,0))/PI+uSunCol*max(uSun.y,0.)*.16); d=mix(z,d,smoothstep(st-.008,st+.008,e)); if(e<0.)d=(amb(vec3(0,1,0))+uSunCol*max(uSun.y,0.)*.6)*.13/PI; return mix(d,s,smoothstep(h-.010,h+.010,e)); }
vec3 glass(vec3 V,vec3 N,float sh,vec3 inside,float vln){ vec3 R=reflect(-V,normalize(N+vec3(vln,vln*.6,-vln))); float F=.045+.955*pow(clamp(1.-dot(V,N),0.,1.),5.); F=min(F*1.9,1.); vec3 e=zrc(R); vec3 H=normalize(V+uSun); float s=pow(max(dot(N,H),0.),1100.)*9.*step(0.,dot(N,uSun)); return inside*(1.-F)+e*F+min(uSunCol*s*sh*F,vec3(.95)); }
float hs(vec3 q){ q=fract(q*vec3(.1031,.1130,.0937)); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
// pokoj za sklem: paprsek od roviny skla (q, metry od levého horního rohu okna), směr sl; vrací barvu
vec3 pokoj(vec2 q,vec2 wh,vec2 sl,vec3 N,float sd,float lt,vec3 lc,float ao,float slun){
#ifdef LITE
 vec3 in_=vec3(.05,.047,.043)*amb(N)/PI*2.4+lc*.007*uExp*lt; float cs0=fract(sd*43.1); return cs0<.30?mix(in_,vec3(.8,.79,.75)*amb(N)/PI*.6*ao+lc*.0075*uExp*lt,.6):in_;
#else
 vec3 rd=vec3(-sl,-1.); vec2 rw=vec2(wh.x+1.4,2.55); vec2 rp=q+vec2(.7,wh.y<1.8?.25:.12); float zz=3.4+fract(sd*3.3)*1.6; vec3 inv=1./rd; vec3 tt=max((vec3(0,0,-zz)-vec3(rp,0.))*inv,(vec3(rw,0.)-vec3(rp,0.))*inv); float t=min(min(tt.x,tt.y),tt.z); vec3 hp=vec3(rp,0.)+rd*t;
 vec3 wcol=mix(vec3(.78,.74,.66),mix(vec3(.55,.66,.62),vec3(.80,.62,.50),fract(sd*17.)),fract(sd*9.1)*.8); vec3 ic=t==tt.z?wcol:t==tt.y?(rd.y>0.?vec3(.30,.20,.12):vec3(.85)):wcol*.85; if(t==tt.z){ vec2 fq=hp.xy/rw; float fu=step(.52,fq.y)*step(.12+.3*fract(sd*23.),fq.x)*step(fq.x,.55+.4*fract(sd*29.)); ic=mix(ic,mix(vec3(.16,.11,.08),vec3(.25,.27,.32),fract(sd*31.)),fu*.85); float ob=step(abs(fq.x-.3-.4*fract(sd*71.)),.09)*step(abs(fq.y-.3),.09); ic=mix(ic,vec3(.35,.28,.20)*(.6+fract(sd*37.)),ob); }
 float fall=1./(1.+t*t*.10); vec3 day=ic*amb(N)/PI*.17*fall; vec3 nig=ic*lc*mix(.006,.017,fract(sd*37.7))*uExp*(.45+.55*fall)*lt; vec3 in_=day+nig;
 float cs=fract(sd*43.1); vec2 cq=q-sl*.10; float fold=.5+.5*sin(cq.x*34.+sin(cq.x*9.)*2.); vec3 sv=amb(N)/PI*ao+uSunCol*slun*.09;
 if(cs<.26){ float s=.50+.14*fold+.12*smoothstep(.2,1.,cq.y/wh.y); vec3 cl=vec3(.80,.79,.75)*sv*.55+lc*.0075*uExp*lt; in_=mix(in_,cl*(.88+.12*fold),s); }
 else if(cs<.40){ float cw=wh.x*(.16+.2*fract(sd*51.)); float s=max(step(cq.x,cw),step(wh.x-cw,cq.x)); vec3 cc=mix(vec3(.55,.22,.16),mix(vec3(.30,.36,.46),vec3(.70,.62,.44),fract(sd*61.)),fract(sd*57.)); in_=mix(in_,cc*(sv*.55+lc*.007*uExp*lt)*(.72+.28*fold),s*.95); }
 else if(cs<.54){ float by=wh.y*fract(sd*67.)*1.1; if(cq.y<by){ float sl2=smoothstep(.35,.65,abs(fract(cq.y/.05)-.5)*2.); in_=mix(in_,vec3(.72,.71,.68)*(sv*.60+lc*.006*uExp*lt),mix(.93,.75,sl2)); } }
 if(cs>.20&&cs<.70){ float kv=wh.y-.02-cq.y; float n=vn(vec2(cq.x*9.+sd*50.,cq.y*9.)); float hh=.12+.16*vn(vec2(cq.x*3.1+sd*31.,1.)); in_=mix(in_,vec3(.05,.10,.03)*sv*2.,step(kv,hh)*step(.42,n)*step(.55,fract(sd*83.+floor(cq.x*2.5)*.37))); }
 return in_;
#endif
}`;

const VSTUP = /* glsl */`in vec3 vP; flat in vec3 vN; in vec2 vF; flat in float vK; flat in float vI; in float vG; uniform float uLit,uBal; uniform highp sampler2D tTP,tTI,tPal; uniform highp usampler2D tBn,tCi;
vec4 tp(int i,int k){ return texelFetch(tTP,ivec2((i&255)*4+k,i>>8),0); }
vec3 pal(int i){ return texelFetch(tPal,ivec2(i&63,i>>6),0).rgb; }
`;
// rub stěn a atik: spárou mezi střechami dvou sekcí by jinak bylo vidět skrz dům; barva panelu bez oken
const RF = WX + VSTUP + /* glsl */`void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; Mat m; m.a=(vK>.5?pal(int(vI+.5)):tp(int(vI+.5),3).rgb)*.92; m.n=-vN; m.r=.9; m.f0=.04; m.ao=.62; m.sh=1.; m.em=vec3(0); m.sss=0.; m.so=0.; float rf; wx(m,vP,.8,0.,0.,rf); fin(lit(m,vP,V,vG),vP,0.); }`;
const DF = VZOR + WX + OKNO + VSTUP + /* glsl */`vec4 ti(int i,int k){ return texelFetch(tTI,ivec2((i&511)*3+k,i>>9),0); }
int bn(int i){ return int(texelFetch(tBn,ivec2(i&4095,i>>12),0).r); }
vec3 pole(int o,int nx,int x,int y){ int i=o+y*nx+x; return pal(int(texelFetch(tCi,ivec2(i&2047,i>>11),0).r)); }
void main(){ vec3 V=uCam-vP; float dist=length(V); V/=dist; vec3 N=vN; gNg=normalize(vN); Mat m; m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=0.; m.f0=.04; m.r=.88; float rf=0.; vec2 hu=heroUv(vP); float ho=vP.y-vG; vec2 gx=dFdx(vF),gy=dFdy(vF),fw=abs(gx)+abs(gy); float px=max(fw.x,fw.y); float aoG=textureLod(tAO,heroUv(vP+vN*2.2),0.).r; int I=int(vI+.5); float kn=smoothstep(60.,8.,dist);
 vec3 T=normalize(vec3(N.z,1e-5,-N.x));
 if(vK>.5){ // střechy, atiky, plechy
  if(vK>5.5){ vec3 b=pB(vP.xz,8.,2.,dFdx(vP.xz),dFdy(vP.xz)); vec2 nn=pN(vP.xz,8.,2.,dFdx(vP.xz),dFdy(vP.xz)); float s1=fbm(vP.xz*.31),s2=fbm(vP.xz*.07+9.); m.a=pal(I)*mix(vec3(1.),b,.85*smoothstep(120.,30.,dist))*(.62+.76*s1)*mix(vec3(1.22,1.,.86),vec3(.92,1.02,.95),s2); m.n=normalize(N+vec3(nn.x,0.,nn.y)*.8*kn); m.r=.95; m.f0=.02; m.ao=1.; wx(m,vP,1.,0.,1.,rf); fin(lit(m,vP,V,vG),vP,0.); return; } // trávník na střeše
  vec3 c=pal(I); float l=vK<1.5?14.:vK<2.5?15.:vK<3.5?20.:23.,s=vK<1.5?20.:vK<2.5?2.5:vK<3.5?2.:2.; vec3 b=pB(vF,l,s,gx,gy); vec2 nn=pN(vF,l,s,gx,gy); vec3 b2=pB(vP.xz*.61+3.,23.,2.,dFdx(vP.xz)*.61,dFdy(vP.xz)*.61); float far=smoothstep(40.,160.,dist);
  float sk=fbm(vP.xz*.16); c*=mix(mix(vec3(1.),b,vK<1.5?.35:.8),vec3(1.),far*.6); if(vK<1.5)c*=mix(1.,b2.g,.35*(1.-far))*(.76+.30*sk); if(vK>3.5)c*=.92+.16*sk;
  if(vK>1.5&&vK<2.5){ vec2 tq=floor(vF/vec2(.205,.345)); float tr=hs(vec3(tq,3.)),bl=1.-smoothstep(.06,.22,px); c*=mix(1.,.74+.50*tr,bl)*(.84+.32*fbm(vF*vec2(.5,.9)+4.)); if(tr>.988)c=mix(c,vec3(.42,.155,.075),bl*.8);
   float sev=smoothstep(.1,-.5,N.z),mc=smoothstep(.52,.80,fbm(vF*vec2(1.1,.8)+11.)*.75+.25*vn(vF*7.)+.16*sev-.05); c=mix(c,vec3(.085,.088,.046),mc*(.25+.55*sev)); }      /* tašky: každá jiná, tu a tam vyměněná, mech na severní straně */
  m.a=c; vec3 t2=abs(N.y)>.98?vec3(1,0,0):normalize(vec3(N.z,0,-N.x)); vec3 b3=cross(N,t2); m.n=normalize(N+(t2*nn.x+b3*nn.y)*.7*kn*(vK<3.5?1.:.3)); m.r=vK>2.5&&vK<4.5?.52:.9; m.f0=vK>2.5&&vK<4.5?.06:.04; m.ao=vK>4.5?.75:1.; wx(m,vP,1.,0.,vK<1.5?1.:0.,rf); fin(lit(m,vP,V,vG),vP,rf*.4); return; }
 vec4 p0=tp(I,0),p1=tp(I,1),p2=tp(I,2),p3=tp(I,3); float P=p0.x,yp=p0.y,W=p0.z,sty=p2.w; int nk=int(p1.w+.5); vec2 f=clamp(vF,vec2(0.),vec2(W,p0.w));
 float kf=ceil((f.y-yp)/P); float hF=yp+kf*P-f.y; int k=int(kf); vec3 a=p3.rgb; float gfar=smoothstep(.9,2.2,px);
 if(p2.y>.5&&px<2.2){ int nx=int(p2.y+.5),nr=int(p2.z+.5),o=int(p2.x+.5); float pas=hF<.9?1.:0.; int x=clamp(int(f.x/.3),0,nx-1),y=clamp(2*k+int(pas),0,nr-1); vec3 c=pole(o,nx,x,y); float fx=f.x/.3-float(x),dx=(fx>.5?1.-fx:fx)*.3,w=clamp(.5-dx/max(fw.x,.004),0.,.5); if(w>0.)c=mix(c,pole(o,nx,clamp(x+(fx>.5?1:-1),0,nx-1),y),w);
  float dyU=pas>.5?.9-hF:P-hF,dyD=pas>.5?hF:hF-.9; float dy=min(dyU,dyD); w=clamp(.5-dy/max(fw.y,.004),0.,.5); if(w>0.)c=mix(c,pole(o,nx,x,clamp(y+(dyU<dyD?-1:1),0,nr-1)),w); a=mix(c,a,gfar); }
 float zem_=clamp(ho/.02,0.,1.); m.ao=mix(aoG*.85+.15,1.,clamp(ho/26.,0.,1.))*mix(.70,1.,clamp(ho/1.6,0.,1.)); m.n=N; bool raw=sty>.5&&sty<1.5; float cista=raw?0.:sty<.1?clamp(sty*7.5,0.,.7):sty<.45?.86:0.,sp1=1.-cista; /* nátěr: 0 zašlý, 1 čerstvý */ if(sty>7.5&&sty<8.5){ float mo=vn(f*vec2(2.9,3.1)+vI)*.55+vn(f*vec2(6.3,5.7)+9.)*.45; a=mix(a,mix(mix(vec3(.44,.085,.028),vec3(.68,.25,.075),smoothstep(.56,.63,mo)),vec3(.27,.042,.018),smoothstep(.36,.30,mo)),1.-smoothstep(.25,.9,px)); } /* skvrnitý plášť haly ateliérů */
 // povrch zdi: omítka nebo beton ve dvou natočených měřítkách, aby se vzor neopakoval
 oknoP=vP.xz; int bi=int(p1.z+.5)+clamp(int(f.x/.1),0,int(W/.1)); int it=px<1.6?bn(bi):0; float sever=smoothstep(.1,.8,-N.z);
 { float l=raw?12.:sty>1.5&&sty<2.5?18.:sty>2.5&&sty<3.5?20.:13.,q=raw?2.71:sty>1.5&&sty<2.5?1.9:sty>2.5&&sty<3.5?2.:1.7; vec3 b=pB(f,l,q,gx,gy),nr=pNR(f,l,q,gx,gy); vec2 nn=nr.xy; bool dve=raw||sty<.5||sty>3.5; mat2 R2=mat2(.8,.6,-.6,.8); vec2 f2=R2*f*.73+vI*.37,x2=R2*gx*.73,y2=R2*gy*.73; vec3 b2=pB(f2,l,q,x2,y2),r2=pNR(f2,l,q,x2,y2); vec2 n2=transpose(R2)*r2.xy; if(dve){ b=mix(b,b2,.5); nn=mix(nn,n2,.5)*1.3; nr.z=mix(nr.z,r2.z,.5)*1.3; } m.r=clamp(m.r+nr.z*.5*kn,.2,1.); a*=mix(1.,dot(b,vec3(.3,.5,.2)),(raw?.75:.50)*kn); m.n=normalize(N+(T*nn.x-vec3(0,1,0)*nn.y)*(raw?1.45:1.15)*kn);
  // každý panel má trochu jiný odstín; hrana panelu z tabulky spár
  if(raw&&px<.6){ int c0=clamp(int(f.x/.1),0,int(W/.1)),L=c0; for(int g=0;g<42;g++){ if(L<=0||bn(bi-(c0-L))==255)break; L--; } float t1=hs(vec3(vI,float(L)+.5,kf)),t2=hs(vec3(vI+3.,float(L)+.5,kf)); m.n=normalize(m.n+(T*(t1-.5)+vec3(0,1,0)*(t2-.5))*.035); a*=mix(vec3(1.),(.80+.32*t1)*mix(vec3(1.05,1.,.93),vec3(.97,1.,1.03),t2),1.-smoothstep(.3,.6,px)); } else if(!raw)a*=1.-.045*sp1+.08*sp1*hs(vec3(vI,floor(f.x/7.),floor(kf/3.)));
  // velké skvrny, svislé šmouhy a zatékání od střechy
  if(raw)a*=1.17; if(raw&&p1.w>2.5&&p0.w>12.)a=mix(a,vec3(.180,.116,.112),1.-smoothstep(1.02,1.02+fw.y,f.y));      /* hnědá atika panelového domu, na všech uličních fotkách */
  float sp=fbm(vec2(f.x*.19+vI*7.,f.y*.21)); a*=mix(1.,.84+.28*sp,.35+.65*sp1); float s1=smoothstep(.50,.92,vn(vec2(f.x*2.3+vI*7.,f.y*.055+vI*3.))*.7+vn(vec2(f.x*9.1,f.y*.11+vI))*.3); a*=1.-(raw?.13:.12*sp1)*s1; float s2=smoothstep(.48,.86,vn(vec2(f.x*4.7+vI*11.,.5))*.55+vn(vec2(f.x*17.3+vI*5.,1.5))*.45); a=mix(a,a*vec3(.56,.54,.50),(raw?.40:.30*sp1)*s2*smoothstep(raw?7.:6.,0.,f.y)*(1.-.35*smoothstep(.4,1.6,px))); { float y0=mod(hF+.02,P),st=smoothstep(.50,.80,vn(vec2(f.x*7.3+vI*3.,kf*3.7))); a*=1.-(raw?.20:.10*sp1)*st*smoothstep(1.7,.0,P-y0)*(1.-smoothstep(.35,1.2,px)); }      /* z vodorovných spár a říms zatéká */ { float l=dot(a,vec3(.3,.6,.1)); a=mix(a,vec3(l)*vec3(1.03,1.,.95),.13*sp1)*mix(1.,mix(.96,.88,sp1),smoothstep(.35,.75,l)); }      /* léta na vzduchu: méně syté, bílá zešedlá */
  // řasy na severu a při zemi, prach u paty
  float rs=smoothstep(.55,.85,fbm(vec2(f.x*.33+vI,f.y*.12+9.)))*sever; a=mix(a,a*(raw?vec3(.76,.775,.70):vec3(.70,.74,.66)),rs*(raw?.45:.08+.30*sp1)); float pata=smoothstep(.0,.55+1.4*vn(vec2(f.x*.9+vI*3.,2.)),ho); a*=mix(vec3(.55,.53,.49),vec3(1.),pata); a*=1.-.10*(1.-smoothstep(.6,3.4,ho+1.6*vn(vec2(f.x*.6+vI,4.))));
  // slunce vybělí nátěr na jihozápadě, na severu zůstane sytější a zašlejší
  if(!raw){ float jz=smoothstep(-.15,.95,dot(N.xz,vec2(-.40,.917))),l=dot(a,vec3(.3,.6,.1)); a=mix(a,mix(vec3(l),a,.70)*1.07,jz*(.22+.50*sp1)*(.55+.45*vn(f*.23+vI))); }
  if(sty>8.5){ // stará vápenná omítka: vzlínající vlhkost se solným okrajem, prosvítající starší nátěr, opadaná místa s cihlou nebo lomovým kamenem, římsa
   float n1=fbm(f*vec2(.50,.62)+vI*3.7),n2=vn(f*vec2(5.1,6.3)+vI),hp=.45+1.0*vn(vec2(f.x*.35+vI*5.,1.))+.25*vn(vec2(f.x*2.3,7.)); a*=mix(vec3(1.06,1.03,.98),vec3(.84,.82,.78),smoothstep(.40,.64,fbm(f*vec2(.21,.33)+vI*9.+4.)));
   a=mix(a,a*vec3(.66,.63,.55),smoothstep(hp+.10,hp-.25,ho)*.8); a=mix(a,vec3(.58,.56,.52),.35*smoothstep(.11,.0,abs(ho-hp-.02))*n2);
   float o=n1+.20*(n2-.5)+.15*smoothstep(1.9,.1,ho)+.06*smoothstep(.9,.0,f.y),op=smoothstep(.645,.645+.012+px*.3,o); a*=1.-.30*smoothstep(.612,.645,o)*(1.-op);
   if(op>0.){ bool kam=fract(vI*.319)<.5; vec2 sk=kam?vec2(.38,.21):vec2(.27,.077),q=f/sk; q.x+=.5*mod(floor(q.y),2.)+(kam?.4*h11(floor(q.y)*3.1+vI):0.); vec2 i=floor(q),g=min(fract(q),1.-fract(q))*sk; float sp=(1.-smoothstep(.006,.008+px,min(g.x,g.y)))*(1.-smoothstep(.03,.14,px)),h=hs(vec3(i,vI)); vec3 pod=kam?mix(vec3(.24,.215,.17),vec3(.38,.35,.29),h):mix(vec3(.22,.085,.050),vec3(.34,.155,.090),h); a=mix(a,mix(pod,vec3(.28,.26,.22),sp*.8)*(.72+.45*n2),op); m.r=mix(m.r,.95,op); }
   float ri=1.-smoothstep(.24,.24+fw.y,f.y); a=mix(a*mix(.60,1.,smoothstep(.24,.58,f.y)),a*1.10+.03,ri*.9);
   if(px<.35){ int ic=it; if(ic==0||ic==255){ int a1=bn(bi+1),a0=bn(bi-1); ic=a1>0&&a1<255?a1:a0; } if(ic>0&&ic<255){ int q=int(p1.x+.5)+ic-1; vec4 i0=ti(q,0),i1=ti(q,1),i2=ti(q,2); float k2=ceil((f.y-yp-i1.w)/P),h2=yp+i1.w+k2*P-f.y; int k_=int(k2); vec2 wh=vec2(i0.y-i0.x,i0.w),p=vec2(f.x-i0.x,i0.z+i0.w-h2); bool je=i1.x<.5&&k_>=0&&k_<31&&((k_<16?int(i2.x+.5)>>k_:int(i2.y+.5)>>(k_-16))&1)==1; if(je){ float d=max(max(-p.x,p.x-wh.x),max(-p.y,p.y-wh.y)),w=px; a=mix(a,a*.45+vec3(.33,.325,.31),.85*(1.-smoothstep(.12,.12+w,d))); a*=1.-.25*(1.-smoothstep(.012,.012+w,abs(d-.135)))*min(1.,.03/w); } } }      // šambrána kolem okna
  }
  // oplechování atiky, stín pod ním a větrací otvory střechy
  if(p1.w>2.5&&px<.7){ float w=fw.y; float pl=1.-smoothstep(.10,.10+w,f.y); a=mix(a*mix(.70,1.,smoothstep(.10,.30,f.y)),raw?vec3(.27,.265,.255):vec3(.36,.36,.365),pl); if(pl>.5){ m.r=.42; m.f0=.14; } if(p1.w>5.5&&fract(vI*.113)<.5&&(raw||sty<.1)){ vec2 o=vec2((fract(f.x/1.5)-.5)*1.5,f.y-.52); float d=length(o),wv=fw.x+fw.y; float rr=1.-smoothstep(.060,.060+wv,d); a=mix(a,vec3(.50),rr); a=mix(a,vec3(.05),(1.-smoothstep(.040,.040+wv,d))*.85); } }
  // bleskosvod: drát na podpěrách se stínem
  if(p1.w>5.5&&W>9.&&px<.06){ float bx=W*(.12+.76*fract(vI*.733)),d=abs(f.x-bx),wv=max(fw.x,.003); int bb=int(p1.z+.5)+int(bx/.1); if(bn(bb)==0&&bn(bb-1)==0&&bn(bb+1)==0){ float hk=step(abs(fract(f.y/1.3)-.5)*1.3,.03); a=mix(a,a*.45+.05,(1.-smoothstep(.005+hk*.010,.005+hk*.010+wv,d))*min(1.,.02/wv)); a*=1.-.22*(1.-smoothstep(.008,.008+wv*1.5,abs(f.x-bx-.05*sign(dot(uSun,T)))))*min(1.,.02/wv); } }
 }

 // spáry panelů: hrana panelu je zkosená, proto se nahoře zableskne a dole ztmavne
 if(raw&&px<.4){ float sv=min(hF,P-hF),js=1.-smoothstep(.012,.012+fw.y,sv),hr=uEfB.x*smoothstep(.10,.012,px); m.n=normalize(m.n+vec3(0,hF<P-hF?-1.:1.,0)*smoothstep(.036,.010,sv)*1.1*hr); if(it==255){ float rx=f.x-(floor(f.x/.1)+.5)*.1; m.n=normalize(m.n+T*(rx<0.?1.:-1.)*smoothstep(.034,.008,abs(rx))*.95*hr); } if(it==255){ float cx=(floor(f.x/.1)+.5)*.1; js=max(js,1.-smoothstep(.010,.010+fw.x,abs(f.x-cx))); } a*=mix(1.,.62,js*(1.-smoothstep(.08,.4,px))*.8);
  // spáry dodatečně přetmelené: světlý nepravidelný pruh kolem spáry
  float n1=vn(vec2(f.x*1.7+vI,kf*3.1)),n2=vn(vec2(f.y*1.5+vI*2.,floor(f.x/.1)*.7)),w1=.030+.026*n1,cv=clamp((w1-sv)/fw.y+.5,0.,1.)*min(1.,2.2*w1/fw.y)*smoothstep(.06,.22,n1); if(it==255){ float w2=.030+.026*n2; cv=max(cv,clamp((w2-abs(f.x-(floor(f.x/.1)+.5)*.1))/fw.x+.5,0.,1.)*min(1.,2.2*w2/fw.x)*smoothstep(.05,.20,n2)); } a=mix(a,vec3(.50,.478,.43)*(.84+.28*vn(f*5.3)),cv*.80); }
 // sokl
 { float sk=1.-smoothstep(.55,.55+fw.y,ho); vec3 sc=raw?pal(6):a*vec3(.55,.54,.53); if(sty>8.5){ vec2 q=f/vec2(.46,.24); q.x+=.5*mod(floor(q.y),2.)+.3*h11(floor(q.y)+vI); vec2 g=min(fract(q),1.-fract(q))*vec2(.46,.24); sc=mix(vec3(.22,.20,.165),vec3(.37,.34,.28),hs(vec3(floor(q),vI)))*mix(1.,.5,(1.-smoothstep(.008,.010+px,min(g.x,g.y)))*(1.-smoothstep(.04,.2,px))); }      /* sokl z lomového vápence */ if(sk>0.){ vec3 b=pB(f*vec2(1.,1.)*1.4,raw?18.:23.,1.9,gx*1.4,gy*1.4); sc*=mix(vec3(1.),b,.7*kn); } a=mix(a,sc,sk); }
 vec3 em=vec3(0); float seed=0.;
 if(it>0&&it<255){ int q=int(p1.x+.5)+it-1; vec4 i0=ti(q,0),i1=ti(q,1),i2=ti(q,2); float typ=i1.x,dep=i1.y,sh_=i1.w; float kf2=ceil((f.y-yp-sh_)/P),h2=yp+sh_+kf2*P-f.y; int k2=int(kf2); bool je=k2>=0&&k2<31&&((k2<16?int(i2.x+.5)>>k2:int(i2.y+.5)>>(k2-16))&1)==1; vec2 wh=vec2(i0.y-i0.x,i0.w),p=vec2(f.x-i0.x,i0.z+i0.w-h2);
  if(!je&&k2==nk&&typ<.5&&nk>3){ float vz=yp+(kf2-1.)*P; float vys=(vG+.0); float dolu=f.y-vz; float hz=vP.y-vG; float vyska_=hz+dolu; if(vyska_>1.25){ p=vec2(f.x-i0.x-.25,dolu-.55); wh=vec2(max(.5,wh.x-.5),.42); je=true; typ=4.; dep=.12; } }
  if(je&&typ>5.5){ // barevná výplň mezi okny: hladká deska s tenkou spárou kolem
   vec2 lo=max(p-fw*.5,vec2(0)),hi=min(p+fw*.5,wh),cv=clamp((hi-lo)/max(fw,vec2(.003)),0.,1.); float e=min(min(p.x,wh.x-p.x),min(p.y,wh.y-p.y)); vec3 pc=pal(int(i2.w+.5))*(.93+.14*hs(vec3(vI,float(k2)+.5,float(it))))*mix(1.,.5,(1.-smoothstep(.012,.012+fw.x+fw.y,e))*(1.-smoothstep(.08,.35,px))); a=mix(a,pc,cv.x*cv.y); m.r=.6; je=false; }
  if(je){ // pokrytí pixelu obdélníkem okna
   vec2 lo=max(p-fw*.5,vec2(0)),hi=min(p+fw*.5,wh); vec2 cv=clamp((hi-lo)/max(fw,vec2(.003)),0.,1.); float cov=cv.x*cv.y; seed=hs(vec3(vI,float(k2)+.5,float(it))); bool lo_=typ>.5&&typ<1.5;
   vec3 rc=pal(int(i2.z+.5)); if(min(rc.r,rc.b)>.45&&(typ<.5||lo_)){ float by=hs(vec3(floor(f.x/7.2)+.5,float(k2)+.5,vI+3.)); rc=by<.055?vec3(.235,.125,.062):by<.085?vec3(.105,.11,.118):by<.30?rc*vec3(.90,.855,.75):by<.45?rc*vec3(.93,.935,.95):rc; }      /* rámy vyměněné po bytech: hnědé, antracitové, zažloutlé */
   float lt=step(typ>2.5&&typ<3.5?fract(seed*7.1)*.8:seed,uLit)*uNight; if(typ>2.5&&typ<3.5)lt=step(fract(floor(uTime*.01)*.37+vI*.1),.5)*uNight; vec3 lc=lampc(fract(seed*91.3));
   // parapetní plech a stín pod ním
   if(!lo_&&p.y>wh.y){ float dy=p.y-wh.y,e=min(p.x,wh.x-p.x),g=exp(-max(e,0.)*11.)*(.7+.3*sin(seed*40.))+.55*smoothstep(.58,.9,vn(vec2(f.x*13.+seed*9.,f.y*.15))); a=mix(a,a*vec3(.55,.53,.49),(raw?.80:.14+.44*sp1)*clamp(g,0.,1.)*smoothstep(1.55+seed*.6,.04,dy)); }
   if(!lo_&&px<.25){ float py=p.y-wh.y; if(py>0.&&py<.16&&p.x>-.05&&p.x<wh.x+.05){ float pl=1.-smoothstep(.028,.028+fw.y,py); vec3 pc=vec3(.50,.505,.51); a=mix(a*mix(.72,1.,smoothstep(.03,.16,py)),pc,pl); if(pl>.5){ m.r=.4; m.f0=.2; } } }
   if(cov>0.){ vec2 pp=clamp(p,vec2(.0),wh); vec3 vt=vec3(dot(V,T),-V.y,max(dot(V,N),.05)); vec2 sl=vt.xy/vt.z; vec2 h=pp-sl*dep; vec3 c; vec3 wall=a; float nl=dot(N,uSun),shw=nl>0.?shadow(vP,N,nl):0.; vec2 ss=vec2(dot(uSun,T),-uSun.y)/max(nl,.05);
    if(px>.45||dist>420.){ vec3 in_=vec3(.045,.043,.04)*amb(N)/PI*2.6+lc*.0075*uExp*lt; if(lo_){ bool par=h2<1.05; Mat r=m; r.a=par?pal(int(i2.w+.5)):vec3(.20,.195,.185); r.ao=par?m.ao:m.ao*.42; r.sh=par?1.:.35; c=lit(r,vP,V,vG)+(par?vec3(0):lc*.002*uExp*lt); } else { float zv=mix(.35,1.5,fract(seed*5.3)); vec3 zc=fract(seed*43.1)<.34?vec3(.34,.33,.31)*(amb(N)/PI*.55+uSunCol*nl*shw*.10):vec3(0); c=glass(V,N,shw,in_*zv+zc,(fract(seed*13.)-.5)*.03); Mat r=m; r.a=rc; vec2 zs=clamp(dep*abs(ss)/wh,0.,1.); r.sh=nl>0.?(1.-zs.x)*(1.-zs.y):0.; r.ao=m.ao*.8; c=mix(c,lit(r,vP,V,vG),.17); c*=mix(1.,.62,clamp(dep/wh.y*1.6,0.,.5)*2.); } }
    else {
     bool side=h.x<0.||h.y<0.||h.x>wh.x||h.y>wh.y;
     if(side){ vec2 t=vec2(sl.x>0.?pp.x/sl.x:(pp.x-wh.x)/sl.x,sl.y>0.?pp.y/sl.y:(pp.y-wh.y)/sl.y); t=mix(t,vec2(1e3),step(t,vec2(0))); bool hx=t.x<t.y; float dd=min(t.x,t.y); vec3 n2=hx?T*(sl.x>0.?1.:-1.):vec3(0,sl.y>0.?-1.:1.,0); Mat r=m; r.a=mix(wall,vec3(.62,.60,.56),lo_?.5:.25); r.n=n2; r.ao=m.ao*(lo_?mix(.78,.34,clamp(dd/1.25,0.,1.)):.74); r.f0=.03; vec2 hq=pp-sl*dd; if(nl>0.){ vec2 e=hq+ss*dd; r.sh=step(0.,e.x)*step(0.,e.y)*step(e.x,wh.x)*step(e.y,wh.y); } if(!lo_&&!hx&&sl.y<0.)r.a=vec3(.48,.485,.49); if(lo_&&!hx&&sl.y<0.)r.a=vec3(.36,.34,.31); r.em=lo_?lc*.0014*uExp*lt*(.3+dd):vec3(0); c=lit(r,vP,V,vG); }
     else { float slun=0.; if(nl>0.){ vec2 e=h+ss*dep; vec2 q_=smoothstep(vec2(-.01),vec2(.02),e)*smoothstep(vec2(-.01),vec2(.02),wh-e); slun=q_.x*q_.y*shw*nl; }
      if(lo_){ // zadní stěna lodžie: dveře a okno
       float zr=step(.5,fract(seed*3.17)); float hx=zr>.5?wh.x-h.x:h.x; float dv=.88,ok0=1.02,ok1=min(wh.x-.18,ok0+min(1.6,wh.x-1.3)); bool door=hx<.10+dv&&hx>.10&&h.y>.30,win=hx>ok0&&hx<ok1&&h.y>.30&&h.y<1.66; Mat r=m; r.a=mix(wall,vec3(.60,.585,.55),.45); r.ao=m.ao*mix(.36,.52,smoothstep(0.,wh.y,h.y)); r.sh=shw>0.?slun/max(shw*nl,1e-3):0.;
       if(door||win){ vec2 q2=door?vec2(hx-.10,h.y-.30):vec2(hx-ok0,h.y-.30),w2=door?vec2(dv,wh.y-.30):vec2(ok1-ok0,1.36); float nx=door?1.:w2.x>1.25?2.:1.; float fx=min(min(q2.x,w2.x-q2.x),abs(fract(q2.x/w2.x*nx+.5)-.5)*w2.x/nx+(nx<1.5?9.:0.)),fy=min(q2.y,w2.y-q2.y); if(door)fy=min(fy,abs(q2.y-1.35)-.01); if(min(fx,fy)<.072){ r.a=rc; c=lit(r,vP,V,vG); } else { vec3 in_=vec3(.05,.047,.043)*amb(N)/PI*1.5*(.4+.9*fract(seed*13.7))+lc*mix(.0055,.012,fract(seed*13.7))*uExp*lt; c=glass(V,N,0.,in_,0.); } }
       else { r.em=lc*.0012*uExp*lt; c=lit(r,vP,V,vG); if(h.y>wh.y-.62&&fract(seed*19.)<.6&&abs(hx-1.6-fract(seed*29.))<.34){ r.a=mix(vec3(.30,.20,.11),mix(vec3(.10,.16,.08),vec3(.55,.54,.5),fract(seed*41.)),fract(seed*37.)); c=lit(r,vP,V,vG); } }
       if(fract(seed*7.31)<.34){ float n=max(3.,floor(wh.x/.72+.5)),fx=abs(fract(p.x/wh.x*n+.5)-.5)*wh.x/n,fr=1.-smoothstep(.010,.010+fw.x+fw.y,min(fx,min(p.y,abs(p.y-(wh.y-1.05))))); if(h2>1.02){ vec3 g=glass(V,N,shw,c*.88,.004*sin(seed*50.+floor(p.x/wh.x*n)*3.)); Mat r2=m; r2.a=vec3(.60); c=mix(g,lit(r2,vP,V,vG),fr); } }
       if(dist>uBal&&h2<1.05){ Mat r2=m; r2.a=pal(int(i2.w+.5)); c=lit(r2,vP,V,vG); }
      } else { float n=i1.z; float sx=h.x/wh.x,b1=n<1.5?9.:n<2.5?(fract(vI*.37)<.5?.5:.36):n<3.5?.24:.25,b2=n<2.5?9.:n<3.5?.62:.5,b3=n<3.5?9.:.75; float fx=min(min(abs(sx-b1),abs(sx-b2)),abs(sx-b3))*wh.x; fx=min(fx,min(h.x,wh.x-h.x)+.012); float fy=min(h.y,wh.y-h.y)+.012; if(typ>3.5)fx=min(fx,abs(sx-.5)*wh.x+.02); float d=min(fx,fy),w=fw.x+fw.y; float fr=clamp((.066-d)/w+.5,0.,1.)*min(1.,.105/w),tes=(1.-smoothstep(.004,.004+w,abs(d-.036)))*(1.-smoothstep(.02,.08,w)); vec2 hs_=h-sl*.02; vec3 in_=typ>3.5?vec3(.02)*amb(N)/PI*2.:pokoj(hs_,wh,sl,N,seed,lt,lc,m.ao,slun); if(typ>2.5&&typ<3.5)in_=vec3(.24,.23,.21)*amb(N)/PI*.5+lc*.012*uExp*lt; float kr=floor(sx*max(1.,n)); bool vyk=typ<.5&&fract(seed*(23.+kr*7.))<.11&&uSeason<2.6; c=glass(V,N,slun/max(nl,.05),in_,vyk?-.16:(fract(seed*(13.+kr))-.5)*.026); if(vyk){ float sv=smoothstep(.13,.02,h.y)*step(.05,h.y); c=mix(c,vec3(.004)*amb(N),sv*.85); } if(fr>0.){ Mat r=m; r.a=rc*(1.-.75*tes); r.n=N; r.r=.35; r.f0=.05; r.ao=m.ao*.85; r.sh=nl>0.?slun/max(nl*max(shw,.01),.001):0.; c=mix(c,lit(r,vP,V,vG),fr); }
       if(ho-wh.y+pp.y<2.&&typ<.5&&fract(vI*.171)<.30&&abs(i2.z-2.)>.5){ vec2 mr=vec2(abs(fract(pp.x/.11)-.5)*.11,min(abs(pp.y-.12),abs(wh.y-.12-pp.y))); float mz=1.-smoothstep(.006,.006+w,min(mr.x,mr.y)); Mat r=m; r.a=vec3(.72); c=mix(c,lit(r,vP,V,vG),mz*(1.-smoothstep(.05,.2,w))); } }
     } }
    if(uSnow>.2&&!lo_&&p.y>wh.y-.05)c=mix(c,vec3(.8)*(amb(vec3(0,1,0))/PI+uSunCol*.1),.8);
    if(cov<.999){ m.a=a; c=mix(lit(m,vP,V,vG),c,cov); } fin(c,vP,0.); return; } } }
 if(px>=1.6||gfar>0.){ float g=p3.a*max(gfar,px>=1.6?1.:0.); a=mix(a,vec3(.075,.08,.09),g*.85); em=lampc(fract(vI*.31))*.0045*uExp*uNight*uLit*g; }
 m.a=a; m.em=em; if(uWet>0.){ float st=smoothstep(.35,.9,fbm(vec2(f.x*.9,f.y*.08)))*uWet; m.a*=1.-.22*st; } fin(lit(m,vP,V,vG),vP,0.); }`;

export class Domy {
  constructor(W) { this.W = W; this.U = W.U; this.q = W.q; this.b = []; }
  async load() {
    const [j, buf] = await Promise.all([A.json('domy.json'), A.bin('domy.bin')]); this.j = j; const t = j.t, F = (k, T) => new T(buf, t[k][0], t[k][1]);
    const tex = (d, w, f, ty, inf, ch) => { const n = d.length / ch, h = Math.max(1, Math.ceil(n / w)), a = new d.constructor(w * h * ch); a.set(d); const x = new THREE.DataTexture(a, w, h, f, ty); if (inf) x.internalFormat = inf; x.unpackAlignment = ty === THREE.UnsignedByteType ? 1 : 4; if (ty === THREE.UnsignedShortType) x.unpackAlignment = 2; x.minFilter = x.magFilter = THREE.NearestFilter; x.needsUpdate = true; return { value: x }; };
    const pal = F('pal', Float32Array), p4 = new Float32Array(pal.length / 3 * 4); for (let i = 0; i < pal.length / 3; i++) { p4[i * 4] = pal[i * 3]; p4[i * 4 + 1] = pal[i * 3 + 1]; p4[i * 4 + 2] = pal[i * 3 + 2]; p4[i * 4 + 3] = 1; } this.pal = p4; this.P = F('P', Float32Array); this.I = F('I', Float32Array); this.L = F('L', Float32Array);
    this.T = { tTP: tex(this.P, 1024, THREE.RGBAFormat, THREE.FloatType, null, 4), tTI: tex(this.I, 1536, THREE.RGBAFormat, THREE.FloatType, null, 4), tPal: tex(p4, 64, THREE.RGBAFormat, THREE.FloatType, null, 4), tBn: tex(F('B', Uint8Array), 4096, THREE.RedIntegerFormat, THREE.UnsignedByteType, 'R8UI', 1), tCi: tex(F('C', Uint16Array), 2048, THREE.RedIntegerFormat, THREE.UnsignedShortType, 'R16UI', 1), uBal: { value: 150 }, uLit: this.U.uLit, tPB: this.W.pov.T.tPB, tPN: this.W.pov.T.tPN };
    const df = { SHQ: this.q.shq }; if (this.q.id === 'usporna') df.LITE = 1; this.m = mat(this.U, DV, DF, this.T, { defines: df }); this.mr = mat(this.U, DV, RF, this.T, { defines: df, p: { side: THREE.BackSide, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 8 } });
    for (const [i, jj, o, nv, ni, wide, x0, y0, z0, x1, y1, z1] of j.bunky) {
      const g = new THREE.BufferGeometry(); let p = o; const P = new Uint16Array(buf, p, nv * 4); p += nv * 8; const f = new Uint16Array(buf, p, nv * 2); p += nv * 4; const n = new Int8Array(buf, p, nv * 4); p += nv * 4; const I = wide ? new Uint32Array(buf.slice(p, p + ni * 4)) : new Uint16Array(buf, p, ni);
      const ib = new THREE.InterleavedBuffer(P, 4); g.setAttribute('position', new THREE.InterleavedBufferAttribute(ib, 3, 0)); g.setAttribute('pid', new THREE.InterleavedBufferAttribute(ib, 1, 3)); g.setAttribute('uf', new THREE.BufferAttribute(f, 2)); g.setAttribute('nk', new THREE.BufferAttribute(n, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1)); { const c = new THREE.Vector3((x0 + x1) / 2 - i * BUNKA + 100, (y0 + y1) / 2 + 163.84, (z0 + z1) / 2 - jj * BUNKA + 100).multiplyScalar(200); g.boundingSphere = new THREE.Sphere(c, Math.hypot(x1 - x0, y1 - y0, z1 - z0) * 100); }
      const m = new THREE.Mesh(g, this.m); m.matrixAutoUpdate = false; m.matrix.makeScale(1 / 200, 1 / 200, 1 / 200).setPosition(i * BUNKA - 100, -163.84, jj * BUNKA - 100); m.matrixWorld.copy(m.matrix); m.frustumCulled = false; m.renderOrder = 1; this.W.scene.add(m); this.b.push({ i, j: jj, m, g, box: new THREE.Box3(new THREE.Vector3(x0, y0, z0), new THREE.Vector3(x1, y1, z1)) });
    }
    this.b = bloky(this.b, 2).map(L => { const o = new THREE.Vector3(L[0].i * BUNKA, 0, L[0].j * BUNKA), box = obal(L), g = slij(L.map(e => ({ g: e.g, M: e.m.matrix })), o); g.boundingSphere = box.getBoundingSphere(new THREE.Sphere()); g.boundingSphere.center.sub(o); const m = pevna(g, this.m, o, 1); for (const e of L) { this.W.scene.remove(e.m); e.g.dispose(); } this.W.scene.add(m); const r = pevna(g, this.mr, o, 1.5); this.W.scene.add(r); return { i: L[0].i, j: L[0].j, m, r, g, box }; }); this.dr = { usporna: 260, stredni: 500 }[this.q.id] || 900;
    return this;
  }
  cull(fr, P) { for (const e of this.b) { const v = e.m.visible = fr.intersectsBox(e.box); e.r.visible = v && e.box.distanceToPoint(P) < this.dr; } }
}
