// Sdílené části shaderů: obloha, světlo, stíny, mlha, počasí
export const ATM = /* glsl */`
#define PI 3.14159265359
const float Rg=6360., Rt=6460.;                      // km
const vec3 bR=vec3(5.802,13.558,33.1)*1e-3;          // Rayleigh /km
const vec3 bO=vec3(.650,1.881,.085)*1e-3;            // ozon /km
uniform float mieK;                                  // zákal (1 = čistý vzduch)
void medium(float h,out vec3 sR,out float sM,out vec3 ex){
  float r=exp(-h/8.),m=exp(-h/1.2)*mieK,o=max(0.,1.-abs(h-25.)/15.);
  sR=bR*r; sM=3.996e-3*m; ex=sR+4.44e-3*m+bO*o;
}
float raySph(vec3 o,vec3 d,float R){ float b=dot(o,d),c=dot(o,o)-R*R,k=b*b-c; if(k<0.)return -1.; k=sqrt(k); float a=-b-k; return a>0.?a:-b+k; }
vec2 uvT(float h,float mu){ float H=sqrt(Rt*Rt-Rg*Rg),r=Rg+h,rho=sqrt(max(0.,r*r-Rg*Rg)),D=max(0.,-r*mu+sqrt(max(0.,r*r*(mu*mu-1.)+Rt*Rt))),a=Rt-r,b=rho+H; return vec2((D-a)/(b-a),rho/H); }
`;
export const NOISE = /* glsl */`
float h11(float p){ p=fract(p*.1031); p*=p+33.33; p*=p+p; return fract(p); }
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec2 h22(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ return vn(p)*.5+vn(p*2.03+7.1)*.27+vn(p*4.1+3.3)*.15+vn(p*8.3+1.7)*.08; }
`;
// Týž šum čtený z tabulky: uzly mřížky jsou v textuře a prokládá je grafika, místo čtyř výpočtů náhodného čísla jedno čtení; fbm je v tabulce už sečtené.
// Povrch volá šum asi čtyřicetkrát na bod a na grafice v procesoru (HD 520) to byla největší položka snímku (docs/vykon/SHADERY.md).
const SUM = `float vn(vec2 p){ if(uEfB.y<.5)return .5; vec2 i=floor(p),f=p-i; return textureLod(tVN,(i+f*f*(3.-2.*f)+.5)*.001953125,0.).r; }
vec3 vn3(vec2 p){ if(uEfB.y<.5)return vec3(.5); vec2 i=floor(p),f=p-i; return textureLod(tVN,(i+f*f*(3.-2.*f)+.5)*.001953125,0.).rba; }      // tři nezávislé šumy jedním čtením
float fbm(vec2 p){ if(uEfB.y<.5)return .5; return textureLod(tVN,p*.015625,0.).g; }`;
/** Tabulka k šumu 512 × 512: R, B, A = náhodné hodnoty v uzlech (R stejná jako výpočtem), G = součet čtyř oktáv po osmi bodech na uzel, opakuje se po 64 uzlech. */
export function sumTabulka() {
  const S = 512, d = new Uint8Array(S * S * 4), fr = v => v - Math.floor(v), h = (i, j) => { const a = fr(i * .1031), b = fr(j * .1031), q = a * (b + 33.33) + b * (a + 33.33) + a * (a + 33.33); return fr((a + q + b + q) * (a + q)); };
  for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { const o = (j * S + i) * 4, x = i < 256 ? i : i - S, y = j < 256 ? j : j - S; d[o] = h(x, y) * 255 + .5; d[o + 2] = h(x + 1871, y + 977) * 255 + .5; d[o + 3] = h(x + 3319, y + 2741) * 255 + .5; }
  const okt = (x, y, n, p) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v), g = (s, t) => h(((i + s) % p + p) % p + n * 131, ((j + t) % p + p) % p + n * 57); return (g(0, 0) * (1 - a) + g(1, 0) * a) * (1 - b) + (g(0, 1) * (1 - a) + g(1, 1) * a) * b; };
  for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { const x = (i + .5) / 8, y = (j + .5) / 8; d[(j * S + i) * 4 + 1] = (okt(x, y, 0, 64) * .5 + okt(x * 2, y * 2, 1, 128) * .27 + okt(x * 4, y * 4, 2, 256) * .15 + okt(x * 8, y * 8, 3, 512) * .08) * 255 + .5; }
  return d;
}
// proměnné společné všem materiálům světa
export const COMMON = /* glsl */`
precision highp float; precision highp int; precision highp sampler2DShadow; precision highp sampler2DArray; precision highp sampler3D;
#define PI 3.14159265359
uniform float uTime,uExp,uNight,uFogD,uFogH,uFogY,uWet,uPud,uSnow,uSeason,uLampK,uShadowOn,uCloudSh,uHour,uFlash,uVyp;
uniform float uAmbK,uSkyK; uniform vec4 uBat,uSvA[6],uSvB[6]; uniform int uSvN; uniform vec3 uSun,uSunCol,uFogCol,uCam,uLampA,uLampB; uniform vec2 uWind,uCloudOff;
uniform sampler2D tSky,tAmb,tLamp,tAO,tH,tCov,tVN; uniform vec4 uRect;    // x0,z0,šířka,hloubka hero oblasti
uniform vec4 uMlz; uniform vec4 uTuA[6],uTuB[6],uTuC[6]; uniform float uTuN; uniform sampler2DShadow tSh; uniform mat4 uShM[3]; uniform vec4 uShD; uniform vec3 uShB,uShT,uShK,uShU;
uniform vec4 uEfA,uEfB;     // techniky obrazu (0 = vypnuto): A = polostín, prosvítání, protisvětlo, mapa drsnosti; B = normály, šum, kaustika, zrcadlení
`;
export const LIGHT = /* glsl */`
${NOISE.replace(/float vn\(vec2 p\)[^]*/, SUM)}
vec3 skyLut(vec3 d){ float el=asin(clamp(d.y,-1.,1.)); float v=.5+.5*sign(el)*sqrt(abs(el)/(PI*.5)); return textureLod(tSky,vec2(atan(d.z,d.x)/(2.*PI)+.5,clamp(v,.004,.996)),0.).rgb*uSkyK; }
vec3 amb(vec3 n){ vec3 q=n*n*uAmbK; ivec3 s=ivec3(n.x<0.?1:0,n.y<0.?3:2,n.z<0.?5:4); return texelFetch(tAmb,ivec2(s.x,0),0).rgb*q.x+texelFetch(tAmb,ivec2(s.y,0),0).rgb*q.y+texelFetch(tAmb,ivec2(s.z,0),0).rgb*q.z; }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
float shC(vec3 P,vec3 N,int c,float r,vec2 rot,float tg){ vec4 q=uShM[c]*vec4(P+N*uShT[c],1.); vec3 s=q.xyz; vec2 o=vec2(c==1?.5:0.,c==2?.5:0.); if(any(lessThan(s.xy,vec2(.004)))||any(greaterThan(s.xy,vec2(.996)))||s.z>1.)return -1.; float z=s.z-uShB[c]; float a=0.; vec2 t=vec2(r*uShD.w);
#if SHQ>1
  const vec2 K[8]=vec2[8](vec2(-.33,-.94),vec2(.71,-.61),vec2(-.92,-.12),vec2(.18,-.22),vec2(.95,.24),vec2(-.42,.44),vec2(.38,.68),vec2(-.24,.95));
  if(uEfA.x>.5&&c<2){ // polostín: slunce má půl stupně, okraj stínu se proto rozšiřuje se vzdáleností od toho, co stíní; tu odhadne porovnání v pěti hloubkách
    const float D[5]=float[5](.4,1.8,5.5,15.,38.); float e=0.,o0=0.,p=0.; for(int i=0;i<5;i++){ vec2 k=vec2(K[i].x*rot.x-K[i].y*rot.y,K[i].x*rot.y+K[i].y*rot.x)*max(.0075*D[i]*uShU[c],t.x*.7); float zz=z-D[i]*uShK[c]; float w=1.-.5*(textureLod(tSh,vec3(o+clamp(s.xy+k,.003,.997)*.5,zz),0.)+textureLod(tSh,vec3(o+clamp(s.xy-k,.003,.997)*.5,zz),0.)); if(i==0)o0=w; o0=max(o0,w); e+=w*(D[i]-p); p=D[i]; }
    if(o0>.01){ float R=min(e/o0,40.)*.0075; t=max(t,vec2(R*uShU[c])); z-=R*tg*uShK[c]; }
    for(int i=0;i<14;i++){ float f=sqrt((float(i)+.5)/14.),h=float(i)*2.39996; vec2 k=vec2(cos(h),sin(h))*f; k=vec2(k.x*rot.x-k.y*rot.y,k.x*rot.y+k.y*rot.x); a+=textureLod(tSh,vec3(o+clamp(s.xy+k*t,.003,.997)*.5,z),0.); } return a/14.; }
  for(int i=0;i<8;i++){ vec2 k=vec2(K[i].x*rot.x-K[i].y*rot.y,K[i].x*rot.y+K[i].y*rot.x); a+=textureLod(tSh,vec3(o+clamp(s.xy+k*t,.003,.997)*.5,z),0.); } return a/8.;
#else
  a=textureLod(tSh,vec3(o+s.xy*.5,z),0.)+textureLod(tSh,vec3(o+clamp(s.xy+vec2(t.x,t.y*.4),.003,.997)*.5,z),0.)+textureLod(tSh,vec3(o+clamp(s.xy-vec2(t.x*.4,-t.y),.003,.997)*.5,z),0.); return a/3.;
#endif
}
float shadow(vec3 P,vec3 N,float nl){ float cs=1.;
  if(uCloudSh>0.){ vec2 q=(P.xz+uSun.xz/max(uSun.y,.12)*(1500.-P.y)+uCloudOff)/14000.; float c=textureLod(tCov,q,0.).r; cs=1.-uCloudSh*c; }
  if(uShadowOn<.5||nl<=0.)return cs; vec3 v=P-uCam; float d=length(v); N*=1.1+1.6*(1.-nl); float tg=min(sqrt(max(1.-nl*nl,0.))/max(nl,.05),4.); float a=ign(gl_FragCoord.xy)*6.2832; vec2 rot=vec2(cos(a),sin(a)); float s=-1.;
  if(d<uShD.x){ s=shC(P,N,0,1.5,rot,tg); if(s>=0.&&d>uShD.x*.8){ float s2=shC(P,N,1,1.2,rot,tg); if(s2>=0.)s=mix(s,s2,smoothstep(uShD.x*.8,uShD.x,d)); } }
  if(s<0.&&d<uShD.y)s=shC(P,N,1,1.2,rot,tg);
  if(s<0.)s=shC(P,N,2,1.,rot,tg);
  if(s<0.)return cs; return cs*mix(s,1.,smoothstep(uShD.z*.8,uShD.z,d)); }
vec2 heroUv(vec3 P){ return (P.xz-uRect.xy)/uRect.zw; }
bool inHero(vec2 u){ return all(greaterThan(u,vec2(.001)))&&all(lessThan(u,vec2(.999))); }
float groundY(vec2 u){ return textureLod(tH,u,0.).r; }
vec3 lampL(vec3 P,vec3 N,float gy){ if(uLampK<=0.)return vec3(0); vec2 u=heroUv(P+N*1.2); if(!inHero(u))return vec3(0); vec2 l=textureLod(tLamp,u,0.).rg; l*=l; float h=max(0.,P.y-gy); float f=h<4.?1.:exp(-(h-4.)*.17); f*=.55+.45*max(N.y,0.)+.25*(1.-abs(N.y)); return (uLampA*l.x+uLampB*l.y)*uLampK*f; }
vec3 fog(vec3 c,vec3 P){ vec3 v=P-uCam; float d=length(v); vec3 r=v/max(d,1e-3); float a=uFogD*d; float ky=r.y*uFogH; float e=exp(-max(0.,uCam.y-uFogY)*uFogH); float t=abs(ky*d)<1e-3?1.:(1.-exp(-ky*d))/(ky*d); a*=e*clamp(t,0.,30.); vec3 T=exp(-a*vec3(.84,1.,1.30)); /* modrá se rozptýlí nejvíc: vzdálené kopce modrají */ vec3 s=normalize(vec3(r.x,max(abs(r.y)*.6,.035),r.z)); vec3 f=mix(skyLut(s),uFogCol,.35); float mu=max(dot(r,uSun),0.); f+=uSunCol*(.018*pow(mu,6.)+.10*pow(mu,48.))*clamp(uSun.y*6.+.6,0.,1.)*(1.-T); c=c*T+f*(1.-T);
  if(uMlz.x>0.){ // ranní mlha v údolích: vrstva s rovnou, jen mírně zvlněnou hladinou; A = hustota, B = výška hladiny, C = měkkost, D = posun větrem
    float ry=abs(r.y)<1e-4?1e-4:r.y,tt=clamp((uMlz.y-uCam.y)/ry,0.,d); vec2 q=(uCam.xz+r.xz*tt)*.0042+uWind*uMlz.w; float n=(vn(q)+.5*vn(q*2.3+7.)+.28*vn(q*5.3+3.))/1.78,yt=uMlz.y+(n-.5)*30.,h=uMlz.z,f1=h*log(1.+exp(clamp((yt-uCam.y)/h,-40.,40.))),f2=h*log(1.+exp(clamp((yt-P.y)/h,-40.,40.)));
    float od=uMlz.x*(abs(r.y)<.004?d/(1.+exp(clamp((uCam.y-yt)/h,-40.,40.))):(f1-f2)/ry),Tm=exp(-max(od,0.)); vec3 mc=(uSunCol*max(uSun.y,0.)*1.15+amb(vec3(0,1,0)))/PI*(.72+.5*n)+uSunCol*(.012*pow(mu,5.)+.05*pow(mu,40.)); c=c*Tm+mc*(1.-Tm); }
  return c; }
float D_(float a,float nh){ float a2=a*a,d=nh*nh*(a2-1.)+1.; return a2/(PI*d*d); }
float G_(float a,float nl,float nv){ float k=a*.5; return .25/((nl*(1.-k)+k)*(nv*(1.-k)+k)); }
float tunel(vec3 P){ float r=1.; for(int i=0;i<6;i++){ vec2 a=uTuA[i].xy,b=uTuA[i].zw-a,q=P.xz-a; float L=length(b); vec2 d=b/L; float t=dot(q,d),e=abs(dot(q,vec2(-d.y,d.x))-uTuB[i].z); float y=mix(uTuB[i].x,uTuB[i].y,clamp(t/L,0.,1.)); if(t>-1.&&t<L+1.&&e<uTuB[i].w&&P.y<y+uTuC[i].x&&P.y>y-uTuC[i].z)r=exp(-max(0.,min(t,L-t))/uTuC[i].y); } return r; }
// světla v tunelu tramvaje (zářivky po 9 m na obou stěnách) a v podchodech (po 5 m pod stropem): svítí nezávisle na denní době, oko si na šero zvykne
vec3 tunelL(vec3 P,vec3 N){ for(int i=0;i<6;i++){ vec2 a=uTuA[i].xy,b=uTuA[i].zw-a,q=P.xz-a; float L=length(b); vec2 d=b/L; float t=dot(q,d),e=abs(dot(q,vec2(-d.y,d.x))-uTuB[i].z),y=P.y-mix(uTuB[i].x,uTuB[i].y,clamp(t/L,0.,1.)); if(t<-1.||t>L+1.||e>uTuB[i].w||y>uTuC[i].x||y<-uTuC[i].z)continue;
  if(i>1){ float dt=abs(mod(t,5.)-2.5),w=exp(-dt*dt*.30); return vec3(1.,.92,.78)*(.26+.42*w*(.55+.45*N.y)+.30*w*(1.-abs(N.y))*smoothstep(0.,2.4,y))*smoothstep(-.6,1.8,t)*smoothstep(-.6,1.8,L-t); }
  float u=abs(mod(t-4.,9.)-4.5),dt=4.5-u; float st=1.-abs(N.y),k=.30+.16*max(N.y,0.)+st*(1.15*exp(-dt*dt*.42)*exp(-(y-3.6)*(y-3.6)*.32)+.30*exp(-dt*dt*.10)*smoothstep(-.5,2.5,y))+.22*max(-N.y,0.)*exp(-dt*dt*.2)+.20*max(N.y,0.)*exp(-dt*dt*.08); return vec3(1.,.90,.74)*k*smoothstep(-.5,5.,t)*smoothstep(-.5,5.,L-t); } return vec3(0.); }
// tlumená světla vozů: ostrá vodorovná hranice, nejvíc světla těsně pod ní, do stran slábne; A = místo a svítivost, B = směr (x, z), sklon, dosah²
float svaz(int i,vec3 P,out vec3 l,out float d2){ l=P-uSvA[i].xyz; d2=dot(l,l); vec2 f=uSvB[i].xy; float al=dot(l.xz,f); if(al<.2||d2>uSvB[i].w)return 0.; float bo=(l.z*f.x-l.x*f.y)/al,vy=l.y/al-uSvB[i].z,k=1.-d2/uSvB[i].w; return uSvA[i].w*k*k*(exp(-bo*bo*6.)+.05*exp(-bo*bo))*(vy>0.?mix(1.,.014,smoothstep(0.,.025,vy)):exp(vy*14.)+.02)*smoothstep(.2,1.2,al)/(d2+.5); }
struct Mat{ vec3 a; vec3 n; float r; float f0; float ao; vec3 em; float sh; float sss; float so; };
float gSh=0.;      // stín posledního bodu z lit(), pro doplňky materiálů
vec3 gNg=vec3(0.);  // skutečná normála plochy, když ji materiál zdrsnil: stín se počítá podle ní, jinak by se na zrnech tvořila mřížka
vec3 lit(Mat m,vec3 P,vec3 V,float gy){ m.a=clamp(m.a,vec3(.02),vec3(.85)); /* odrazivost skutečných povrchů (docs/SPEC.md) */ vec3 L=uSun; float nl=dot(m.n,L),nv=clamp(dot(m.n,V),.04,1.),ss=m.sss*uEfA.y; vec3 ng=dot(gNg,m.n)>.55?gNg:m.n; float ngl=dot(ng,L),sh=nl>0.||ss>0.?shadow(P+L*m.so,ng,max(ngl,.1))*(ss>0.?1.:smoothstep(0.,.08,ngl)):0.; sh*=m.sh; gSh=sh; vec3 d=vec3(max(nl,0.));
  if(ss>0.){ // prosvítání: list, stéblo a sníh rozptýlí světlo pod povrchem a část ho propustí na odvrácenou stranu, sytější než odražené
    float bk=pow(max(dot(-V,L),0.),3.); d=mix(d,vec3(clamp(nl*.5+.5,0.,1.)*.62),ss); float mx=max(max(m.a.r,max(m.a.g,m.a.b)),1e-3); d+=ss*mix(pow(m.a/mx,vec3(.8)),vec3(1.18,1.,.42),clamp((m.a.g-max(m.a.r,m.a.b))/mx*2.5,0.,1.))*clamp(.35-.65*nl,0.,1.)*(.12+.95*bk)*m.ao*mix(1.,.72+1.5*(1.-nv)*(1.-nv),uEfA.z); }          // okraj koruny je tenký, proto proti slunci svítí nejvíc
  float tu=uTuN>.5?tunel(P):1.; m.ao*=tu; vec3 up=amb(vec3(0,1,0))*tu; vec3 bo=(uSunCol*max(L.y,0.)*.62*tu+up)*vec3(.36,.345,.31);          // světlo odražené od okolních ploch
  vec3 c=m.a/PI*(uSunCol*d*sh+amb(m.n)*m.ao+bo*(1.-m.ao)*.85+bo*(1.-abs(m.n.y))*.30+lampL(P,m.n,gy)+uFlash*vec3(.8,.85,1.)*(.35+.65*max(m.n.y,0.)));
  float F=(m.f0+(1.-m.f0)*pow(1.-nv,5.)*(1.-m.r*.75))*mix(1.,.22,smoothstep(.15,.44,m.sss)); vec3 R=reflect(-V,m.n); vec3 av=amb(R)/PI,e=av; if(m.r<.75){ /* drsnější povrch odráží jen průměr oblohy, dál by se přesný odraz stejně zahodil */ e=skyLut(normalize(vec3(R.x,max(R.y,.02),R.z)))*mix(.30,1.,smoothstep(-.05,.18,R.y)); e*=mix(1.,mix(.06,.85,smoothstep(.04,.60,R.y)),smoothstep(.92,.99,m.n.y)*smoothstep(.08,.25,m.r)); /* mokrá vozovka: oblohu u obzoru zakrývají domy a stromy */ e=mix(e,vec3(dot(e,vec3(.25,.6,.15))),.42); e=mix(e,av,smoothstep(.25,.75,m.r)); } c+=e*F*mix(m.ao,1.,.2)*(1.-m.r*.55)*tu;
  if(tu<.97)c+=m.a*tunelL(P,m.n)*max(.17,.0042*uExp)*mix(.6,1.,m.ao/max(tu,.01));
  if(nl>0.){ vec3 H=normalize(V+L); float a=max(m.r*m.r,.0025); c+=uSunCol*sh*nl*(m.sss>.4?.10:1.)*D_(a,max(dot(m.n,H),0.))*G_(a,nl,nv)*(m.f0+(1.-m.f0)*pow(clamp(1.-dot(V,H),0.,1.),5.)*mix(1.,.22,smoothstep(.87,.95,m.r))); }
  if(uBat.w>0.){ vec3 l=uCam+vec3(0.,-.18,0.)-P; float d2=dot(l,l); l/=sqrt(d2); float q=dot(-l,uBat.xyz),k=smoothstep(.885,.985,q)*(.7+.3*smoothstep(.985,.998,q))*uBat.w/(.35+d2); c+=(m.a+m.f0*pow(max(dot(reflect(l,m.n),-V),0.),24.)*.9)*max(dot(m.n,l),0.)*vec3(1.,.95,.86)*k; }          // baterka v ruce
  for(int i=0;i<uSvN;i++){ vec3 l; float d2,E=svaz(i,P,l,d2); if(E<=.001)continue; l/=-sqrt(d2); float n=dot(m.n,l); if(n<=0.)continue; vec3 H=normalize(V+l); float a=max(m.r*m.r,.012); c+=E*n*vec3(1.,.93,.80)*(m.a/PI+min(D_(a,max(dot(m.n,H),0.))*G_(a,n,nv)*(m.f0+(1.-m.f0)*pow(clamp(1.-dot(V,H),0.,1.),5.)),16.)); }
  return c+m.em; }
// protisvětlo na obrysu: vlákna látky a vlasy vracejí při pohledu podél povrchu víc světla, proti slunci je z toho světlý lem
vec3 lem(vec3 N,vec3 V,float ao){ float e=1.-clamp(dot(N,V),0.,1.),f=e*e*e*sqrt(e),bk=clamp(.5-.5*dot(V,uSun),0.,1.),st=clamp(.45+.75*dot(N,uSun),0.,1.); return uEfA.z*f*(uSunCol*gSh*bk*bk*st*.20+amb(N)*.035*ao); }
vec3 faceN(vec3 n,vec3 P,vec3 V){ vec3 g=cross(dFdx(P),dFdy(P)); if(dot(g,V)<0.)g=-g; return dot(n,g)<0.?-n:n; }
vec3 toLin(vec3 c){ return c*(c*(c*.305306011+.682171111)+.012522878); }
`;
export const OUT = /* glsl */`
layout(location=0) out vec4 oCol;
void fin(vec3 c,vec3 P,float refl){ c=fog(c*1.,P); if(!(c.r+c.g+c.b<400.))c=vec3(1.); c=clamp(c,vec3(0.),vec3(60.)); oCol=vec4(c,refl); }
`;
export const FSQ_V = /* glsl */`out vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,1.,1.); }`;
