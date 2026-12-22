// Svět: terén, budovy se skutečnými fasádami, okolní krajina; postupné načítání podrobností kolem kamery
import * as THREE from 'three';
import { COMMON, LIGHT, OUT } from './glsl.js';
import * as A from './assets.js';

const V3 = THREE.Vector3;
export const mat = (U, vs, fs, extra = {}, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U, ...extra }, vertexShader: COMMON + vs, fragmentShader: COMMON + LIGHT + OUT + fs, defines: { SHQ: 1, ...(o.defines || {}) }, ...o.p });
const HT = /* glsl */`float hAt(vec2 p){ vec2 q=(p-uRect.xy)*.5; ivec2 s=textureSize(tH,0); q=clamp(q,vec2(0),vec2(s)-1.001); ivec2 i=ivec2(q); vec2 f=q-vec2(i); float a=texelFetch(tH,i,0).r,b=texelFetch(tH,i+ivec2(1,0),0).r,c=texelFetch(tH,i+ivec2(0,1),0).r,d=texelFetch(tH,i+ivec2(1,1),0).r; return mix(mix(a,b,f.x),mix(c,d,f.x),f.y); }\n`;
export const HGLSL = HT;
export const like = (m, uniforms) => { const o = new THREE.ShaderMaterial({ glslVersion: m.glslVersion, vertexShader: m.vertexShader, fragmentShader: m.fragmentShader, defines: { ...m.defines }, side: m.side }); o.uniforms = uniforms; return o; };
const DET = /* glsl */`uniform sampler2DArray tD; vec4 det(vec2 p,float l,float s){ vec4 a=texture(tD,vec3(p/s,l)); vec4 b=texture(tD,vec3(vec2(p.y,-p.x)*.37/s+.31,l)); return mix(a,b,.38); }
vec4 detG(vec2 p,float l,float s,vec2 x,vec2 y){ x/=s; y/=s; return mix(textureGrad(tD,vec3(p/s,l),x,y),textureGrad(tD,vec3(vec2(p.y,-p.x)*.37/s+.31,l),vec2(x.y,-x.x)*.37,vec2(y.y,-y.x)*.37),.38); }\n`;
// sníh, voda a období na zemi a střechách
export const WX = /* glsl */`
vec3 seasonG(vec3 c,vec2 p){ float l=mix(dot(c,vec3(.3,.6,.1)),.115,.45),n=fbm(p*.045),s=uSeason,sk=smoothstep(.40,.72,n),n3=vn(p*.31+9.)*.6+vn(p*1.13+4.)*.4,su_=smoothstep(.50,.78,n*.62+n3*.38);          // trávník: jas ze snímku, odstín podle ročního období, suchá místa ve skvrnách
 vec3 su=mix(vec3(.75,1.27,.37),vec3(1.12,1.14,.52),su_*.85)*(.86+.22*n+.32*n3),au=mix(vec3(.90,1.24,.36),vec3(1.42,1.22,.44),sk),wi=mix(vec3(1.02,1.18,.47),vec3(1.42,1.25,.64),sk),sp=vec3(.72,1.34,.34); vec4 w=clamp(1.-abs(vec4(min(s,4.-s),s-1.,s-2.,s-3.)),0.,1.);
 return mix(c,l*(sp*w.x+su*w.y+au*w.z+wi*w.w)/max(.001,dot(w,vec4(1.))),.86-.28*smoothstep(.5,.8,n)); }
void wx(inout Mat m,vec3 P,float paved,float road,float flat_,out float refl){ refl=0.; float n=fbm(P.xz*.21),n2=fbm(P.xz*1.7+3.); float up=clamp(m.n.y,0.,1.);
  if(uWet>0.){ float w=uWet*mix(.55,1.,paved)*smoothstep(.2,.8,up+.25); m.a*=mix(1.,mix(.80,.56,paved),w); m.r=mix(m.r,mix(.62,.34,paved),w); float pd=uPud*flat_*smoothstep(.60,.70,n*.75+n2*.25+uPud*.10)*paved*(1.-uSnow); if(pd>.01){ m.r=mix(m.r,.045,pd); m.f0=mix(m.f0,.02,pd); m.a*=mix(1.,.55,pd); m.n=normalize(mix(m.n,vec3(0,1,0),pd*.96)); refl=pd; } refl=max(refl,w*.22*paved*(1.-uSnow)); }
  if(uSnow>0.){ float th=mix(1.05,-.15,uSnow); float c=smoothstep(th,th+.22,n*.55+n2*.45+.10)*smoothstep(.45,.75,up); c*=mix(1.,mix(.95,.20+.75*smoothstep(.42,.6,n),road),smoothstep(.15,.6,uSnow)); m.a=mix(m.a,vec3(.80,.83,.88)*(.92+.08*n2),c); m.r=mix(m.r,.75,c); m.sss=mix(m.sss,.25,c); if(road>.5)m.a=mix(m.a,m.a*.75+vec3(.05),uSnow*(1.-c)*.5); } }
`;
const TV = HT + /* glsl */`uniform vec4 uCell; out vec3 vP; out vec3 vN; void main(){ vec2 g=position.xz; vec2 w=uCell.xy+g*128.; float y=hAt(w); float e=uCell.z; float x1=hAt(w+vec2(e,0)),x0=hAt(w-vec2(e,0)),z1=hAt(w+vec2(0,e)),z0=hAt(w-vec2(0,e)); vN=normalize(vec3(x0-x1,2.*e,z0-z1)); vP=vec3(w.x,y+position.y*uCell.w,w.y); gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const TF = DET + WX + /* glsl */`in vec3 vP; in vec3 vN; uniform vec4 uCell; uniform sampler2D tA,tAm,tHero; 
#ifdef NEAR
uniform sampler2D tC,tK,tS;
#endif
void main(){ vec2 hu=heroUv(vP); float hs=texture(tHero,hu).r*2.-1.; if(hs>.12)discard;
 if(uTuN>.5)for(int i=0;i<2;i++)for(int k=0;k<2;k++){ vec2 a=k==0?uTuA[i].xy:uTuA[i].zw,b=k==0?uTuA[i].zw:uTuA[i].xy; vec2 d=normalize(b-a),q=vP.xz-a; float t=dot(q,d),e=dot(q,vec2(-d.y,d.x))*(k==0?1.:-1.)-uTuB[i].z,y=k==0?uTuB[i].x:uTuB[i].y; if(t>-2.6&&t<11.&&abs(e)<uTuB[i].w-.05&&vP.y<y+4.95&&vP.y>y+(t<.5?.5:.02))discard; }
 vec3 V=uCam-vP; float dist=length(V); V/=dist; vec4 am=texture(tAm,hu); float cls=floor(texture(tAm,(floor(hu*uRect.zw)+.5)/uRect.zw).g*255./20.+.5); float pv=am.b,road=step(.5,cls)*step(cls,2.5); vec3 a; vec3 N=normalize(vN); float r=.93; float fl=smoothstep(.985,.9995,N.y);
#ifdef NEAR
  vec2 u=(vP.xz-uCell.xy)/128.; a=toLin(texture(tC,u).rgb); vec2 us=(u*255.+.5)/256.; float sd=(texture(tS,us).r-.502)*2.55; float fsd=fwidth(sd),w=max(fsd,.02); pv=smoothstep(-w,w,sd); cls=floor(texture(tS,(floor(u*256.)+.5)/256.).g*255./20.+.5); road=step(.5,cls)*step(cls,2.5); float mk=texture(tK,u).r;
  float k=smoothstep(110.,18.,dist); bool dirt=cls>6.5&&cls<7.5,forest=cls>8.5&&cls<9.5,sand=cls>3.5&&cls<4.5,tram=cls>5.5&&cls<6.5; float lp=cls>2.5&&cls<3.5?1.:0.,lg=forest?3.:dirt||sand||tram?4.:2.; vec4 dp=det(vP.xz,lp,lp>.5?1.7:2.1),dg=det(vP.xz,lg,lg>3.5?2.6:2.4); vec4 d=mix(dg,dp,pv); vec2 nx=(d.bg*2.-1.)*vec2(1,-1); float l=(d.r-.5)*2.;
  a*=1.+l*k*mix(.70,.62,pv); if(abs(sd-.07)<.16&&dist<60.){ vec2 h=vec2(1.2/256.,0.); vec2 g=vec2(textureLod(tS,us+h,0.).r-textureLod(tS,us-h,0.).r,textureLod(tS,us+h.yx,0.).r-textureLod(tS,us-h.yx,0.).r); float gl=length(g); if(gl>.12){ float kc=floor(textureLod(tS,(floor((u+g/gl*.8/128.)*256.)+.5)/256.,0.).g*255./20.+.5); float fw=max(fsd,.004); float kb=smoothstep(-fw,fw,sd-.01)*smoothstep(fw,-fw,sd-.125)*smoothstep(60.,25.,dist)*step(kc,3.5)*step(.5,kc); float jo=abs(fract(dot(vP.xz,vec2(-g.y,g.x)/gl))-.5); a=mix(a,vec3(.235,.23,.215)*(1.+l*.5)*mix(1.,.6,smoothstep(.485,.495,jo)*smoothstep(25.,8.,dist)),kb*.85); } }
  { float lp_=dot(a,vec3(.3,.6,.1)); a=mix(a,lp_*vec3(1.02,.995,.95),pv*(road>.5?.80:.52)); }
  if(forest){ float fl_=dot(a,vec3(.3,.6,.1)); fl_=mix(fl_,.085,.6); a=mix(fl_*vec3(1.22,1.0,.58),fl_*vec3(.80,1.22,.42),smoothstep(.35,.62,fbm(vP.xz*.35))*step(uSeason,2.6)); } else { a=mix(a,seasonG(a,vP.xz),1.-pv);
   if(dist<17.&&uSeason<1.75&&sd<-.25&&uSnow<.1&&!(dirt||sand||tram)){ vec2 c=vP.xz/.115,ic=floor(c); float hh=h21(ic),pa=smoothstep(.46,.66,fbm(vP.xz*.21+40.)); if(hh<pa*.24){ float zl=step(h21(ic+31.),.22),R=mix(.0085,.0145,zl),dd=length((fract(c)-.5-(vec2(h21(ic+7.),h21(ic+13.))-.5)*.7)*.115),fw=max(dist*.0011,.0008); a=mix(a,mix(vec3(.70,.70,.66),vec3(.72,.50,.02),max(zl,smoothstep(.0036,.0024,dd))),smoothstep(R+fw,R-fw*.5,dd)*min(1.,R*1.6/fw)*smoothstep(17.,9.,dist)*.92); } } }
  a=mix(a,vec3(.60,.60,.57)*(1.+l*.5),smoothstep(.30,.62,mk)*(.72+.2*l)); N=normalize(N+vec3(nx.x,0,nx.y)*k*mix(1.1,.55,pv)); r=mix(.95,.86,pv);
#else
  a=toLin(texture(tA,hu).rgb); vec4 d=det(vP.xz,2.,9.); a*=1.+(d.r-.5)*.7*(1.-pv*.6)*smoothstep(900.,60.,dist); { float lp_=dot(a,vec3(.3,.6,.1)); a=mix(a,lp_*vec3(1.02,.995,.95),pv*(road>.5?.80:.52)); } if(cls<8.5||cls>9.5)a=mix(a,seasonG(a,vP.xz),1.-pv); else { float fl_=mix(dot(a,vec3(.3,.6,.1)),.085,.6); a=fl_*vec3(1.02,1.10,.5); }
#endif
  Mat m; m.a=a; m.n=N; m.r=r; m.f0=.04; m.ao=am.r*.94+.06; m.em=vec3(0); m.sh=1.; m.sss=(1.-pv)*.45; m.so=0.; float rf; wx(m,vP,pv,road,fl,rf); vec3 c=lit(m,vP,V,vP.y); fin(c,vP,rf); }`;

const BV = HT + /* glsl */`in vec2 uva; in vec2 uvb; in vec4 meta; out vec3 vP; flat out vec3 vN; out vec2 vA; out vec2 vB; flat out vec4 vM; out float vG; void main(){ vP=position; vN=normal; vA=uva; vB=uvb; vM=meta; vG=hAt(position.xz+normal.xz*1.5); gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }`;
const BF = DET + WX + /* glsl */`in vec3 vP; flat in vec3 vN; in vec2 vA; in vec2 vB; flat in vec4 vM; in float vG; uniform sampler2D tA,tFA,tFM; uniform float uLit; uniform vec4 uCell;
#ifdef NEAR
uniform sampler2D tC,tF; uniform vec2 uTs; uniform highp usampler2D tId; uniform highp sampler2D tBx;
#endif
vec3 lampc(float s){ return s<.52?vec3(1.,.66,.34):s<.80?vec3(1.,.80,.56):s<.93?vec3(.92,.95,1.):vec3(.42,.58,1.); }
vec3 glow(float s,float k){ float br=.35+1.1*fract(s*37.7); return lampc(fract(s*91.3))*br*k; }
vec3 glass(vec3 V,vec3 N,vec3 P,float sh,vec3 inside){ vec3 R=reflect(-V,N); float F=.04+.96*pow(clamp(1.-dot(V,N),0.,1.),5.); F=min(F*1.7,1.); vec3 e=R.y>0.?skyLut(normalize(vec3(R.x,R.y+.02,R.z)))*.62+amb(vec3(0,1,0))/PI*.38:amb(vec3(0,1,0))*.12/PI; float hz=smoothstep(.0,.16,R.y); e*=mix(.42,1.,hz); vec3 H=normalize(V+uSun); float s=pow(max(dot(N,H),0.),1100.)*9.*step(0.,dot(N,uSun)); return inside*(1.-F)+e*F+min(uSunCol*s*sh*F,vec3(.95)); }
void main(){ vec3 V=uCam-vP; float dist=length(V); V/=dist; vec3 N=normalize(vN); Mat m; m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=0.; m.f0=.04; m.r=.88; float rf=0.; float ty=vM.x; vec2 hu=heroUv(vP); float ho=vP.y-vG; float aoG=inHero(hu)?textureLod(tAO,heroUv(vP+vN*2.2),0.).r:1.; 
  vec2 gX=dFdx(vP.xz),gY=dFdy(vP.xz); vec3 fA=toLin(texture(tFA,vA).rgb); vec2 mm=texture(tFM,vA).rg; float lod=clamp(log2(max(fwidth(vA.x)*2560.,1e-4))*.5,0.,1.);
#ifdef NEAR
  vec2 ts=vec2(textureSize(tF,0)),vF=vB/uTs*ts,fb=fwidth(vF),fB=fwidth(vB)*.08; vec3 an=toLin(texture(tF,vB/uTs).rgb),T=normalize(vec3(N.z,1e-5,-N.x)); vec4 dO=det(vec2(dot(vP,T),vP.y),5.,1.6);
#endif
  if(ty>1.5){ vec3 a;
#ifdef NEAR
    vec2 u=(vP.xz-uCell.xy)/128.; a=all(greaterThan(u,vec2(0)))&&all(lessThan(u,vec2(1)))?toLin(textureGrad(tC,u,gX/128.,gY/128.).rgb):toLin(textureGrad(tA,hu,gX/uRect.zw,gY/uRect.zw).rgb); vec4 d=detG(vP.xz,7.,3.,gX,gY); a*=1.+(d.r-.5)*.8*smoothstep(90.,20.,dist);
#else
    a=toLin(textureGrad(tA,hu,gX/uRect.zw,gY/uRect.zw).rgb);
#endif
    a=mix(a,vec3(dot(a,vec3(.3,.6,.1))),.45); m.a=a*.92; m.n=N; m.ao=1.; wx(m,vP,1.,0.,smoothstep(.99,.9999,N.y),rf); fin(lit(m,vP,V,vG),vP,rf*.5); return; }
  m.ao=mix(aoG*.85+.15,1.,clamp(ho/26.,0.,1.))*mix(.72,1.,clamp(ho/1.6,0.,1.)); m.n=N;
  if(ty<.5){ m.a=toLin(vec3(floor(vB.x/256.),mod(vB.x,256.),vB.y)/255.); fin(lit(m,vP,V,vG),vP,0.); return; }
  vec3 a=fA; float rid=mm.g; float on=mix(step(rid,uLit),uLit,lod); vec3 em=glow(rid,.0085)*uExp*on*mm.r*uNight; float sh=1.;
#ifdef NEAR
  float kn=smoothstep(150.,105.,dist); if(kn>0.){ float mg=smoothstep(1.,.45,max(fb.x,fb.y)); /* zblízka hladké zvětšení místo kostiček po 8 cm */ if(mg>0.){ vec2 p=vF-.5,i=floor(p),f=p-i,g=1.-f,w0=g*g*g/6.,w1=(4.-6.*f*f+3.*f*f*f)/6.,w3=f*f*f/6.,w2=1.-w0-w1-w3,g0=w0+w1,g1=w2+w3,h0=(i-.5+w1/g0)/ts,h1=(i+1.5+w3/g1)/ts; vec3 b=(textureLod(tF,h0,0.).rgb*g0.x+textureLod(tF,vec2(h1.x,h0.y),0.).rgb*g1.x)*g0.y+(textureLod(tF,vec2(h0.x,h1.y),0.).rgb*g0.x+textureLod(tF,h1,0.).rgb*g1.x)*g1.y; an=mix(an,toLin(b),mg); } a=mix(a,an,kn); }
  float ko=smoothstep(95.,62.,dist); uint id=texelFetch(tId,ivec2(vB*.5),0).r;
  vec2 dw=vB*.08; if(ko>0.){ vec4 d=dO; float kk=smoothstep(45.,6.,dist); a*=1.+(d.r-.5)*.42*kk; m.n=normalize(N+(T*(d.b*2.-1.)+vec3(0,1,0)*(d.g*2.-1.))*.32*kk);
   if(id>0u){ int k=int(id-1u); ivec2 q=ivec2((k%512)*2,k/512); vec4 b=texelFetch(tBx,q,0),z=texelFetch(tBx,q+ivec2(1,0),0); vec2 p=(vB-b.xy)*.08,wh=(b.zw-b.xy)*.08; if(p.x>0.&&p.y>0.&&p.x<wh.x&&p.y<wh.y){ float tp=z.x,sd=z.y/255.; float fw=fB.x+fB.y; vec3 vt=vec3(dot(V,T),-V.y,max(dot(V,N),.05)); vec2 sl=vt.xy/vt.z; bool lo=tp>.5&&tp<1.5; float dep=lo?1.15:.17; vec2 h=p-sl*dep; vec3 c; float lt=step(sd,uLit)*uNight; if(tp>1.5)lt=step(sd,.34)*uNight; vec3 lc=lampc(fract(sd*91.3+.2*tp)); vec3 wall=a; 
      vec3 wc=mix(a,vec3(.62,.60,.56),.35);
      bool side=h.x<0.||h.y<0.||h.x>wh.x||h.y>wh.y;
      if(side){ vec2 t=vec2(sl.x>0.?p.x/sl.x:(p.x-wh.x)/sl.x,sl.y>0.?p.y/sl.y:(p.y-wh.y)/sl.y); t=mix(t,vec2(1e3),step(t,vec2(0))); bool hx=t.x<t.y; float dd=min(t.x,t.y); vec3 n2=hx?T*(sl.x>0.?1.:-1.):vec3(0,sl.y>0.?-1.:1.,0); Mat r=m; r.a=wc*(lo?.8:.95); r.n=n2; float ao=lo?mix(.75,.34,clamp(dd/1.15,0.,1.)):.72; r.ao=m.ao*ao; if(!lo&&!hx&&sl.y<0.)r.a=vec3(.42,.43,.44); r.em=lo?lc*.0016*uExp*lt*(.3+dd):vec3(0); c=lit(r,vP-N*dd*.6,V,vG); }
      else { vec2 q2=h; vec2 w2=wh; float x0=0.; 
        if(lo){ /* zadní stěna lodžie: okno a dveře */ float dx=w2.x*.60; vec2 qq=q2; bool door=qq.x>dx; float wx0=door?dx+.10:.18,wx1=door?min(dx+1.0,w2.x-.05):dx-.12,wy0=.22,wy1=door?9.:w2.y-.02; vec3 bw=mix(a*.9,vec3(.55,.54,.5),.45); Mat r=m; r.a=bw; r.ao=m.ao*.42; r.n=N; r.sh=1.; if(qq.x<wx0||qq.x>wx1||qq.y<wy0||qq.y>wy1){ r.em=lc*.0012*uExp*lt; c=lit(r,vP-N*1.1,V,vG); } else { float fx=min(qq.x-wx0,wx1-qq.x),fy=min(qq.y-wy0,wy1-qq.y); if(min(fx,fy)<.075){ r.a=vec3(.70); c=lit(r,vP-N*1.1,V,vG); } else { float cu=fract(sd*13.7); vec3 in_=vec3(.045,.043,.04)*(amb(N)/PI*3.)*(.4+.6*cu)+lc*mix(.0055,.012,cu)*uExp*lt; c=glass(V,N,vP,.15,in_); } }
          /* zasklení a zábradlí */ if(fract(sd*7.31)<.46){ float n=max(2.,floor(wh.x/.82+.5)),fx=abs(fract(p.x/wh.x*n+.5)-.5)*wh.x/n; float fr=1.-smoothstep(.022,.022+fw,min(fx,min(p.y,wh.y-p.y))); vec3 rf2=glass(V,N,vP,shadow(vP,N,max(dot(N,uSun),0.)),c*.86); c=mix(rf2,lit(m,vP,V,vG)*0.+amb(N)/PI*vec3(.62)+uSunCol*max(dot(N,uSun),0.)*.18*shadow(vP,N,max(dot(N,uSun),.1)),fr); }
        } else { float n=wh.x>2.3?3.:wh.x>1.05?2.:1.; float sx=q2.x/wh.x*n; float fx=abs(fract(sx+.5)-.5)*wh.x/n; fx=min(fx,min(q2.x,wh.x-q2.x)+.02); float fy=min(q2.y,wh.y-q2.y); float fr=1.-smoothstep(.062,.062+fw,min(fx,fy)); vec3 frc=fract(sd*5.77)<.86?vec3(.74,.74,.72):vec3(.20,.11,.06); 
          /* pokoj za sklem */ vec3 rd=vec3(-sl,-1.); vec2 rw=vec2(wh.x+1.4,2.55); vec2 rp=q2+vec2(.7,wh.y<1.8?.45:.2); float zz=3.4+fract(sd*3.3)*1.6; vec3 inv=1./rd; vec3 tt=max((vec3(0,0,-zz)-vec3(rp,0.))*inv,(vec3(rw,0.)-vec3(rp,0.))*inv); float t=min(min(tt.x,tt.y),tt.z); vec3 hp=vec3(rp,0.)+rd*t; vec3 wcol=mix(vec3(.78,.74,.66),mix(vec3(.55,.66,.62),vec3(.80,.62,.50),fract(sd*17.)),fract(sd*9.1)*.8); vec3 ic=t==tt.z?wcol:t==tt.y?(rd.y>0.?vec3(.30,.20,.12):vec3(.85)):wcol*.85; if(t==tt.z){ vec2 fq=hp.xy/rw; float fu=step(.52,fq.y)*step(.12+.3*fract(sd*23.),fq.x)*step(fq.x,.55+.4*fract(sd*29.)); ic=mix(ic,mix(vec3(.16,.11,.08),vec3(.25,.27,.32),fract(sd*31.)),fu*.85); } float fall=1./(1.+t*t*.10); vec3 day=ic*amb(N)/PI*.17*fall; vec3 nig=ic*lc*mix(.006,.017,fract(sd*37.7))*uExp*(.45+.55*fall)*lt; vec3 in_=day+nig;
          /* záclony, závěsy, žaluzie */ float cs=fract(sd*43.1); vec2 cq=q2-sl*.10; float fold=.5+.5*sin(cq.x*34.+sin(cq.x*9.)*2.); if(cs<.44){ float s=.55+.25*fold; vec3 cl=vec3(.80,.79,.75)*(amb(N)/PI*.62*m.ao+uSunCol*max(dot(N,uSun),0.)*.05)+lc*.0075*uExp*lt; in_=mix(in_,cl*(.75+.25*fold),s); } else if(cs<.66){ float cw=wh.x*(.16+.2*fract(sd*51.)); float s=max(step(cq.x,cw),step(wh.x-cw,cq.x)); vec3 cc=mix(vec3(.55,.22,.16),mix(vec3(.30,.36,.46),vec3(.70,.62,.44),fract(sd*61.)),fract(sd*57.)); in_=mix(in_,cc*(amb(N)/PI*.55*m.ao+lc*.007*uExp*lt)*(.55+.45*fold),s*.95); } else if(cs<.80){ float by=wh.y*fract(sd*67.)*1.1; if(cq.y<by){ float sl2=smoothstep(.35,.65,abs(fract(cq.y/.05)-.5)*2.); in_=mix(in_,vec3(.72,.71,.68)*(amb(N)/PI*.60*m.ao+lc*.006*uExp*lt),mix(.93,.75,sl2)); } }
          float shd=shadow(vP,N,max(dot(N,uSun),0.)); c=glass(V,N,vP,shd,in_); Mat r=m; r.a=frc; r.n=N; r.r=.4; r.ao=m.ao*.85; if(fr>0.)c=mix(c,lit(r,vP-N*.12,V,vG),fr); } }
      if(uSnow>.2&&p.y>wh.y-.05&&!lo)c=mix(c,vec3(.8)*(amb(vec3(0,1,0))/PI+uSunCol*.1),.8); 
      if(ko<1.){ m.a=a; m.em=em; c=mix(lit(m,vP,V,vG)+glass(V,N,vP,0.,vec3(0))*mm.r*.55,c,ko); } fin(c,vP,0.); return; } } em*=1.-ko*.0; }
#endif
  m.a=a; m.em=em; if(uWet>0.){ float st=smoothstep(.35,.9,fbm(vec2(dot(vP.xz,vec2(.7,.71))*.9,vP.y*.08)))*uWet; m.a*=1.-.22*st; }
  vec3 c=lit(m,vP,V,vG); if(mm.r>.01){ vec3 g=glass(V,N,vP,1.,vec3(0)); c=mix(c,c*.72+g,mm.r*.9); } fin(c,vP,0.); }`;

const RV = /* glsl */`
#include <batching_pars_vertex>
in vec4 pos4; in vec3 nor; in vec2 uv2; uniform float uSc,uLift; out vec3 vP; out vec3 vN; out vec3 vT;
void main(){
#include <batching_vertex>
 vec3 p=(batchingMatrix*vec4(pos4.xyz*uSc,1.)).xyz; p.y+=uLift; vP=p; vN=nor; vT=vec3(uv2,pos4.w); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`;
const RF = WX + /* glsl */`uniform float uLit,uVm; in vec3 vP; in vec3 vN; in vec3 vT; uniform sampler2DArray tR; void main(){ vec3 a=toLin(texture(tR,vT).rgb); vec3 V=uCam-vP,dPx=dFdx(vP),dPy=dFdy(vP); float d=length(V); V/=d; vec3 N=normalize(vN); if(dot(N,V)<-.35)N=-N; float g=smoothstep(.02,.10,(2.*a.g-a.r-a.b)/max(a.r+a.g+a.b,.02)); float l=dot(a,vec3(.3,.6,.1)); float n=fbm(vP.xz*.03); { float vm=smoothstep(1.06,1.42,a.g/max(a.r,.002))*smoothstep(.98,1.16,a.g/max(a.b,.002))*smoothstep(-.35,.25,N.y); vm=max(vm,uVm*smoothstep(.065,.025,l)*smoothstep(1.08,.98,a.b/max(a.g,.002))*smoothstep(-.1,.35,N.y)); float l2=l*mix(2.0,1.05,smoothstep(.03,.20,l))+.006; l2=mix(l2,max(l2,.042+.035*n),vm); vec3 fo=l2*mix(vec3(.80,1.15,.44),vec3(1.0,1.06,.52),n*.7); a=mix(a*(l2/max(l,.004)),fo,vm*.85); g=max(g*.5,vm*.9); l=l2; } vec3 as=a; float s=uSeason; as=mix(as,l*vec3(.78,1.32,.36),g*clamp(1.-abs(s),0.,1.)*.5); as=mix(as,l*mix(vec3(2.1,1.25,.32),vec3(1.9,.85,.28),n),g*clamp(1.-abs(s-2.),0.,1.)*(.30+.35*n)); as=mix(as,l*vec3(1.5,1.28,1.0),g*clamp(1.-abs(s-3.),0.,1.)*.85); as=mix(as,l*vec3(1.,1.2,.45)*1.05,(1.-g)*smoothstep(.35,.15,a.b/max(a.r,.01))*.35*clamp(1.-abs(s-1.),0.,1.));
  Mat m; m.a=as*1.22; m.n=N; m.r=.93; m.f0=.04; m.ao=mix(.72,1.,smoothstep(-.2,.8,N.y)); m.em=vec3(0); m.sh=1.; m.sss=.55; m.so=0.; float rf; wx(m,vP,1.-g,0.,0.,rf); if(uSnow>0.)m.a=mix(m.a,vec3(.75,.78,.83),g*uSnow*.42*smoothstep(-.1,.7,N.y)); if(uNight>.02&&g<.35&&abs(N.y)<.35){ vec2 td=normalize(vec2(-N.z,N.x)+1e-4); float t=dot(vP.xz,td); vec2 q=vec2(t/3.1,vP.y/2.85),i=floor(q),f=abs(fract(q)-.5); float fw=max((abs(dot(dPx.xz,td))+abs(dot(dPy.xz,td)))/3.1,(abs(dPx.y)+abs(dPy.y))/2.85); float on=step(h21(i+floor(N.xz*3.)*17.),uLit*.55); float w=smoothstep(.30,.26,f.x)*smoothstep(.27,.23,f.y); w=mix(w*on,uLit*.55*.28,smoothstep(.45,1.1,fw)); m.em+=mix(vec3(1.,.70,.40),vec3(.95,.92,.86),h21(i+7.))*.0085*uExp*uNight*w*(1.-g*2.8); } vec3 c=lit(m,vP,V,vP.y-1.); fin(c,vP,0.); }`;

export class World {
  constructor(U, q, r) { this.U = U; this.q = q; this.r = r; this.scene = new THREE.Scene(); this.cells = new Map(); this.shadowObjs = []; this.near = new Set(); this.budget = 0; }
  async load(prog) {
    const [zem, th, bj, bb, rg, rn, rf] = await Promise.all([A.json('zem.json'), A.bin('teren.bin'), A.json('budovy.json'), A.bin('budovy.bin'), A.json('ring.json'), A.bin('ringN.bin'), A.bin('ringF.bin')]);
    this.zem = zem; this.bj = bj; const U = this.U, W = zem.tw, H = zem.th, d = new Int16Array(th), h = new Float32Array(W * H); let row = 0;
    for (let j = 0; j < H; j++) { row += d[j * W]; let v = row; h[j * W] = v * .005 - 150; for (let i = 1; i < W; i++) { v += d[j * W + i]; h[j * W + i] = v * .005 - 150; } }
    this.h = h; this.X0 = zem.I0 * 128; this.Z0 = -(zem.J1 + 1) * 128; U.uRect.value.set(this.X0, this.Z0, zem.NX * 128, zem.NY * 128);
    const ht = new THREE.DataTexture(h, W, H, THREE.RedFormat, THREE.FloatType); ht.needsUpdate = true; U.tH.value = ht;
    this.heroSdf(); const half = this.q.tex < 1 ? 1 : 0;
    const [tA, am, det, fa] = await Promise.all([A.tex('zemA.webp', { aniso: this.q.aniso, half }), A.raw('zemA_m.webp'), this.detail(), A.tex('fasA.webp', { aniso: this.q.aniso, half })]);
    const amt = new THREE.DataTexture(am.d, am.w, am.h, THREE.RGBAFormat); amt.magFilter = amt.minFilter = THREE.LinearFilter; amt.needsUpdate = true; U.tAO.value = amt; this.am = am;
    this.T = { tA: { value: tA }, tAm: { value: amt }, tHero: { value: this.heroT }, tD: { value: det }, tFA: { value: fa }, uLit: U.uLit };
    this.terrain(); this.buildings(bb); this.ring(rg, rn, rf); A.json('strop.json').then(s => { s.D = Uint8Array.from(atob(s.d), c => c.charCodeAt(0)); this.strop = s; }).catch(() => {}); return this;
  }
  hAt(x, z) { const W = this.zem.tw, H = this.zem.th; let a = (x - this.X0) / 2, b = (z - this.Z0) / 2; a = Math.max(0, Math.min(W - 1.001, a)); b = Math.max(0, Math.min(H - 1.001, b)); const i = a | 0, j = b | 0, f = a - i, g = b - j, h = this.h, k = j * W + i; return (h[k] * (1 - f) + h[k + 1] * f) * (1 - g) + (h[k + W] * (1 - f) + h[k + W + 1] * f) * g; }
  cls(x, z) { const a = this.am, i = Math.floor((x - this.X0) / (this.zem.NX * 128) * a.w), j = Math.floor((z - this.Z0) / (this.zem.NY * 128) * a.h); return i < 0 || j < 0 || i >= a.w || j >= a.h ? 0 : Math.round(a.d[(j * a.w + i) * 4 + 1] / 20); }
  // hrubá výška povrchu i s korunami a domy (celé okolí), vzdálenost od sídliště a nejbližší místo uvnitř
  top(x, z) { const s = this.strop; if (!s) return -1e9; const a = Math.max(0, Math.min(s.w - 1.001, (x - s.x0) / s.s - .5)), b = Math.max(0, Math.min(s.h - 1.001, (z - s.z0) / s.s - .5)), i = a | 0, j = b | 0, f = a - i, g = b - j, d = s.D, k = j * s.w + i; return ((d[k] * (1 - f) + d[k + 1] * f) * (1 - g) + (d[k + s.w] * (1 - f) + d[k + s.w + 1] * f) * g) * s.k + s.o; }
  okraj(x, z) { const P = this.zem.hero, n = -z; let m = 1e9, r = null; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const ax = P[j][0], ay = P[j][1], bx = P[i][0] - ax, by = P[i][1] - ay, t = Math.max(0, Math.min(1, ((x - ax) * bx + (n - ay) * by) / (bx * bx + by * by))), u = ax + bx * t, v = ay + by * t, d = Math.hypot(x - u, n - v); if (d < m) { m = d; r = [u, -v]; } } return [m, r]; }
  mimo(x, z) { return this.inHero(x, z) ? 0 : this.okraj(x, z)[0]; }
  dovnitr(x, z) { if (this.inHero(x, z)) return [x, z]; const [d, r] = this.okraj(x, z), k = 1 + 6 / Math.max(.5, d); for (const q of [k, 1 + 20 / Math.max(.5, d)]) { const u = x + (r[0] - x) * q, v = z + (r[1] - z) * q; if (this.inHero(u, v)) return [u, v]; } for (let a = 0; a < 6.28; a += .4) { const u = r[0] + Math.cos(a) * 8, v = r[1] + Math.sin(a) * 8; if (this.inHero(u, v)) return [u, v]; } return [0, 0]; }
  inHero(x, z) { const P = this.zem.hero, n = -z; let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const a = P[i], b = P[j]; if ((a[1] > n) !== (b[1] > n) && x < (b[0] - a[0]) * (n - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; }
  heroSdf() {
    const w = 768, h = 448, d = new Uint8Array(w * h), P = this.zem.hero, sx = this.zem.NX * 128 / w, sz = this.zem.NY * 128 / h;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = this.X0 + (i + .5) * sx, z = this.Z0 + (j + .5) * sz, n = -z; let m = 1e9; for (let k = 0, l = P.length - 1; k < P.length; l = k++) { const ax = P[l][0], ay = P[l][1], bx = P[k][0] - ax, by = P[k][1] - ay, t = Math.max(0, Math.min(1, ((x - ax) * bx + (n - ay) * by) / (bx * bx + by * by))), u = x - ax - bx * t, v = n - ay - by * t, q = u * u + v * v; if (q < m) m = q; } m = Math.sqrt(m) * (this.inHero(x, z) ? -1 : 1); d[j * w + i] = Math.max(0, Math.min(255, 128 + m * 2)); }
    const t = this.heroT = new THREE.DataTexture(d, w, h, THREE.RedFormat); t.unpackAlignment = 1; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
  }
  async detail() { const o = await A.raw('detail.webp', this.q.tex < 1 ? 1 : 0), s = o.w, t = new THREE.DataArrayTexture(o.d, s, s, o.h / s); t.format = THREE.RGBAFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = this.q.aniso; t.needsUpdate = true; return A.uvolni(t); }
  grid(n) { const v = [], ix = []; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) v.push(i / n, 0, j / n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i, b = a + 1, c = a + n + 1, d = c + 1; (i + j) & 1 ? ix.push(a, c, b, b, c, d) : ix.push(a, c, d, a, d, b); }
    const e = (f, flip) => { let p = -1; for (let i = 0; i <= n; i++) { const [x, z] = f(i / n), k = v.length / 3; v.push(x, 0, z, x, -1, z); if (p >= 0) flip ? ix.push(p, k, p + 1, k, k + 1, p + 1) : ix.push(p, p + 1, k, k, p + 1, k + 1); p = k; } }; e(t => [t, 0], true); e(t => [t, 1], false); e(t => [0, t], false); e(t => [1, t], true);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(v), 3)); g.setIndex(ix); g.boundingSphere = new THREE.Sphere(new V3(.5, 0, .5), 1e4); return g; }
  terrain() {
    this.G = [64, 32, 16, 8].map(n => this.grid(n)); const has = new Set(this.zem.cells.map(c => c.join())); this.mTF = mat(this.U, TV, TF, { ...this.T, uCell: { value: new THREE.Vector4() } }, { defines: { SHQ: this.q.shq } });
    for (const [i, j] of this.zem.cells) { const x = i * 128, z = -(j + 1) * 128, u = { value: new THREE.Vector4(x, z, 2, 6) }, m = new THREE.Mesh(this.G[2], like(this.mTF, this.bind({ uCell: u }))); m.frustumCulled = false; m.matrixAutoUpdate = false; let a = 1e9, b = -1e9; for (let q = 0; q <= 64; q += 4) for (let p = 0; p <= 64; p += 4) { const y = this.hAt(x + p * 2, z + q * 2); a = Math.min(a, y); b = Math.max(b, y); } const c = { i, j, x, z, m, u, box: new THREE.Box3(new V3(x, a - 6, z), new V3(x + 128, b + 1, z + 128)), cx: x + 64, cz: z + 64, cy: (a + b) / 2, state: 0, b: null }; m.renderOrder = 5; this.scene.add(m); this.cells.set(i + ',' + j, c); }
  }
  bind(x) { return { ...this.U, ...this.T, ...x }; }
  buildings(buf) {
    const [wA, hA] = this.bj.atlasA, W = wA >> 1, H = hA >> 1, M = new Uint8Array(W * H * 2); this.geoB = []; let tot = 0;
    for (const c of this.bj.cells) {
      const n = c.v; let o = c.o; const g = new THREE.BufferGeometry(), at = (k, T, s, z, nr) => { const a = new T(buf, o, n * s); o += n * s * T.BYTES_PER_ELEMENT; g.setAttribute(k, new THREE.BufferAttribute(a, z, nr)); return a; };
      const p = new Float32Array(buf.slice(o, o + n * 12)); o += n * 12; g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(buf, o, n * 4), 4, true)); o += n * 4; g.setAttribute('uva', new THREE.BufferAttribute(new Uint16Array(buf.slice(o, o + n * 4)), 2, true)); o += n * 4; g.setAttribute('uvb', new THREE.BufferAttribute(new Uint16Array(buf.slice(o, o + n * 4)), 2)); o += n * 4; g.setAttribute('meta', new THREE.BufferAttribute(new Uint8Array(buf, o, n * 4), 4)); o += n * 4;
      const bx = new Uint16Array(buf.slice(o, o + c.b * 12)); o += c.b * 12; const low = k => { const f = this.bj.info[bx[k * 6 + 5]]; return f && f[4] - f[3] < 8.5; }; const bA = new Uint16Array(buf.slice(o, o + c.b * 8)); tot += c.b;
      for (let k = 0; k < c.b; k++) { if (low(k)) { bx[k * 6 + 2] = bx[k * 6]; bx[k * 6 + 3] = bx[k * 6 + 1]; continue; } const x0 = bA[k * 4] / 8, y0 = bA[k * 4 + 1] / 8, x1 = bA[k * 4 + 2] / 8, y1 = bA[k * 4 + 3] / 8, s = 1 + (Math.imul(k + c.o, 2654435761) >>> 24) * .99 | 0; for (let y = Math.max(0, y0 | 0); y < y1 && y < H; y++) for (let x = Math.max(0, x0 | 0); x < x1 && x < W; x++) { const a = Math.max(0, Math.min(x + 1, x1) - Math.max(x, x0)) * Math.max(0, Math.min(y + 1, y1) - Math.max(y, y0)), i = (y * W + x) * 2; if (a * 255 > M[i]) { M[i] = a * 255; M[i + 1] = s; } } }
      g.boundingBox = new THREE.Box3(new V3(c.bb[0], c.bb[1], c.bb[2]), new V3(c.bb[3], c.bb[4], c.bb[5])); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
      const m = new THREE.Mesh(g, null); m.matrixAutoUpdate = false; m.renderOrder = 1; const key = c.c.join(); let cell = this.cells.get(key); const e = { c, m, g, bx, x: c.c[0] * 128, z: -(c.c[1] + 1) * 128, box: g.boundingBox, state: 0, cx: c.c[0] * 128 + 64, cz: -(c.c[1] + 1) * 128 + 64 }; e.cell = cell; if (cell) cell.b = e; this.geoB.push(e); this.scene.add(m);
    }
    const t = new THREE.DataTexture(M, W, H, THREE.RGFormat); t.unpackAlignment = 1; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.NearestFilter; t.needsUpdate = true; this.T.tFM = { value: t }; this.windows = tot;
    this.mBF = mat(this.U, BV, BF, this.bind({ uCell: { value: new THREE.Vector4() } }), { defines: { SHQ: this.q.shq }, p: { side: THREE.DoubleSide } }); for (const e of this.geoB) e.m.material = this.mBF;
    this.mBN = mat(this.U, BV, BF, this.bind({}), { defines: { SHQ: this.q.shq, NEAR: 1 }, p: { side: THREE.DoubleSide } }); this.mTN = mat(this.U, TV, TF, this.bind({}), { defines: { SHQ: this.q.shq, NEAR: 1 } });
  }
  batch(j, buf, tr, lift) {
    const T = j.tiles; let nv = 0, ni = 0; for (const t of T) { nv += t[2]; ni += t[3]; } const m = mat(this.U, RV, RF, { ...this.U, tR: { value: tr }, uSc: { value: j.scale }, uLift: { value: lift }, uVm: { value: j.scale > .3 ? .12 : 1 } }, { defines: { SHQ: this.q.shq }, p: { side: THREE.DoubleSide } });
    const b = new THREE.BatchedMesh(T.length, nv, ni, m); b.sortObjects = false; b.perObjectFrustumCulled = true; b.frustumCulled = false; const M = new THREE.Matrix4(); const ids = [];
    for (const t of T) { const [i, o, v, n, wide, cx, cz, layer, d, yy, rr] = t, P = new Int16Array(buf.slice(o, o + v * 8)); for (let k = 3; k < P.length; k += 4) P[k] = layer; const N = new Int8Array(buf.slice(o + v * 8, o + v * 12)), Q = new Uint16Array(buf.slice(o + v * 12, o + v * 16)), I = wide ? new Uint32Array(buf.slice(o + v * 16, o + v * 16 + n * 4)) : new Uint16Array(buf.slice(o + v * 16, o + v * 16 + n * 2)); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * v), 3)); g.setAttribute('pos4', new THREE.BufferAttribute(P, 4)); g.setAttribute('nor', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('uv2', new THREE.BufferAttribute(Q, 2, true)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingBox = new THREE.Box3(new V3(-rr[0], yy[0], -rr[1]), new V3(rr[0], yy[1], rr[1])); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere()); const gi = b.addGeometry(g), id = b.addInstance(gi); M.makeTranslation(cx, 0, cz); b.setMatrixAt(id, M); ids.push(id); }
    b.geometry.deleteAttribute('position'); const pp = new THREE.BufferAttribute(new Float32Array(3), 3); b.geometry.setAttribute('position', b.geometry.getAttribute('pos4')); b.renderOrder = 8; b.ids = ids; b.tiles = T; return b;
  }
  async ring(rg, rn, rf) {
    this.rg = rg; const half = this.q.tex < 1 ? 1 : 0; const [tn, tf] = await Promise.all([A.pages('ringN', rg.near.pages, 512, half, rg.near.tiles.length), A.pages('ringF', rg.far.pages, 512, half, rg.far.tiles.length)]);
    this.rN = this.batch(rg.near, rn, tn, 0); this.rF = this.batch(rg.far, rf, tf, 0); this.scene.add(this.rN, this.rF);
    if (this.q.ringFine) { const [b, t] = await Promise.all([A.bin('ringD.bin'), A.pages('ringD', rg.fine.pages, 512, 0, rg.fine.tiles.length)]); this.rD = this.batch(rg.fine, b, t, 0); this.scene.add(this.rD); this.parOf = rg.fine.tiles.map(t => rg.par[t[0]]); this.nearIdx = new Map(rg.near.tiles.map((t, i) => [t[0], i])); this.fineState = new Map(rg.full.map(p => [p, false])); for (const id of this.rD.ids) this.rD.setVisibleAt(id, false); }
  }
  // zjemnění okolí podle vzdálenosti kamery
  ringLod(cam) { if (!this.rD) return; const P = cam.position; for (const [p, on] of this.fineState) { const i = this.nearIdx.get(p); if (i === undefined) continue; const t = this.rg.near.tiles[i], d = Math.hypot(Math.max(0, Math.abs(P.x - t[5]) - t[10][0]), Math.max(0, Math.abs(P.z - t[6]) - t[10][1]), Math.max(0, P.y - t[9][1])), w = d < (on ? 760 : 640); if (w !== on) { this.fineState.set(p, w); this.rN.setVisibleAt(this.rN.ids[i], !w); this.rg.fine.tiles.forEach((f, k) => { if (this.parOf[k] === p) this.rD.setVisibleAt(this.rD.ids[k], w); }); } } }
  // výběr úrovní a dotahování podrobných buněk
  update(cam) {
    const P = cam.position, q = this.q; this.ringLod(cam); const want = [];
    for (const c of this.cells.values()) { const dx = Math.max(0, Math.abs(P.x - c.cx) - 64), dz = Math.max(0, Math.abs(P.z - c.cz) - 64), dy = Math.max(0, P.y - c.cy - 10), d = Math.hypot(dx, dz, dy); c.d = d; const l = d < 130 ? 0 : d < 330 ? 1 : d < 900 ? 2 : 3; if (c.m.geometry !== this.G[l]) { c.m.geometry = this.G[l]; c.u.value.z = [2, 2, 4, 8][l]; } if (d < q.near && c.state === 0) want.push(c); if (c.state === 2 && d > q.near * 1.7) this.drop(c); }
    for (const e of this.geoB) if (!e.cell) { e.d = Math.hypot(P.x - e.cx, P.z - e.cz); }
    if (this.loading === undefined) this.loading = 0; want.sort((a, b) => a.d - b.d); while (this.loading < q.par && want.length) this.fetchCell(want.shift());
  }
  async fetchCell(c) {
    c.state = 1; this.loading++; const k = c.i + '_' + c.j, lo = this.q.tex < 1 ? 1 : 0;
    try {
      const jobs = [A.tex(`c_${k}.webp`, { aniso: this.q.aniso, half: lo }), A.job({ kind: 'mask', url: `m_${k}.webp` })]; if (c.b?.c.f) jobs.push(A.tex(`f_${k}.webp`, { aniso: this.q.aniso, half: lo, max: 5 })); const [tc, mk, tf] = await Promise.all(jobs);
      const K = new THREE.DataTexture(mk.mark[0], 1024, 1024, THREE.RedFormat); K.mipmaps = mk.mark.map((d, i) => ({ data: d, width: 1024 >> i, height: 1024 >> i })); K.unpackAlignment = 1; A.setTex(K, { aniso: this.q.aniso }); const S = new THREE.DataTexture(mk.sdf, 256, 256, THREE.RGFormat); S.unpackAlignment = 1; A.setTex(S, { aniso: 1 });
      const m = like(this.mTN, this.bind({ uCell: c.u, tC: { value: tc }, tK: { value: K }, tS: { value: S } })); c.old = c.m.material; c.m.material = m; c.tx = [tc, K, S];
      if (tf) { const e = c.b, [w, h] = e.c.f, iw = w >> 1, ih = h >> 1, id = new Uint16Array(iw * ih), n = e.c.b, bt = new Float32Array(1024 * Math.max(1, Math.ceil(n / 512)) * 4); for (let i = 0; i < n; i++) { if (e.bx[i * 6 + 2] <= e.bx[i * 6]) continue; const x0 = e.bx[i * 6], y0 = e.bx[i * 6 + 1], x1 = e.bx[i * 6 + 2], y1 = e.bx[i * 6 + 3], o = ((i / 512 | 0) * 1024 + (i % 512) * 2) * 4; bt[o] = x0; bt[o + 1] = y0; bt[o + 2] = x1; bt[o + 3] = y1; bt[o + 4] = e.bx[i * 6 + 4]; bt[o + 5] = Math.imul(i * 7919 + e.c.o, 2654435761) >>> 24; for (let y = y0 >> 1; y <= y1 >> 1 && y < ih; y++) for (let x = x0 >> 1; x <= x1 >> 1 && x < iw; x++) id[y * iw + x] = i + 1; }
        const I = new THREE.DataTexture(id, iw, ih, THREE.RedIntegerFormat, THREE.UnsignedShortType); I.internalFormat = 'R16UI'; I.unpackAlignment = 2; I.needsUpdate = true; const B = new THREE.DataTexture(bt, 1024, bt.length / 4096, THREE.RGBAFormat, THREE.FloatType); B.needsUpdate = true; const mb = like(this.mBN, this.bind({ uCell: c.u, tC: { value: tc }, tF: { value: tf }, uTs: { value: new THREE.Vector2(w, h) }, tId: { value: I }, tBx: { value: B } })); e.m.material = mb; c.tx.push(tf, I, B); }
      c.state = 2; this.near.add(c); this.onCell?.(c, true);
    } catch (e) { console.warn('buňka', k, e); c.state = 3; } finally { this.loading--; }
  }
  drop(c) { c.m.material.dispose(); c.m.material = c.old; if (c.b && c.b.m.material !== this.mBF) { c.b.m.material.dispose(); c.b.m.material = this.mBF; } c.tx.forEach(t => t.dispose()); c.tx = null; c.state = 0; this.near.delete(c); this.onCell?.(c, false); }
  cull(fr) { for (const c of this.cells.values()) c.m.visible = fr.intersectsBox(c.box); for (const e of this.geoB) e.m.visible = fr.intersectsBox(e.box); }
}
