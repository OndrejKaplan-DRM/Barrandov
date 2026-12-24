// Obloha: poloha Slunce a Měsíce pro Prahu, fyzikální atmosféra (LUT podle Hillaire 2020), objemové mraky, hvězdy
import * as THREE from 'three';
import { ATM, NOISE, FSQ_V } from './glsl.js';

export const LAT = 50.0315, LON = 14.3690, CONV = -0.0084;     // konvergence sítě UTM (rad)
const R = Math.PI / 180;
// letní čas EU: poslední neděle března 1:00 UTC – poslední neděle října 1:00 UTC
export function pragueOffset(y, m, d, h) {
  const last = mo => { const t = new Date(Date.UTC(y, mo + 1, 0)); return t.getUTCDate() - t.getUTCDay(); };
  const a = Date.UTC(y, 2, last(2), 2), b = Date.UTC(y, 9, last(9), 3), t = Date.UTC(y, m, d, h);
  return t >= a && t < b ? 2 : 1;
}
export function jd(ms) { return ms / 86400000 + 2440587.5; }
function toLocal(ra, dec, T, lst) {                              // rovníkové → směr ve scéně (x východ, y nahoru, z jih)
  const H = lst - ra, sl = Math.sin(LAT * R), cl = Math.cos(LAT * R), sd = Math.sin(dec), cd = Math.cos(dec);
  const up = sl * sd + cl * cd * Math.cos(H), e = -cd * Math.sin(H), n = cl * sd - sl * cd * Math.cos(H);
  const c = Math.cos(CONV), s = Math.sin(CONV); return new THREE.Vector3(e * c - n * s, up, -(e * s + n * c));
}
export function astro(ms) {
  const J = jd(ms), T = (J - 2451545) / 36525, d = J - 2451545, eps = (23.4393 - 0.0130 * T) * R;
  const lst = ((280.46062 + 360.98564737 * d + LON) % 360) * R;
  const M = (357.5291 + 35999.0503 * T) * R, L = 280.4665 + 36000.7698 * T;
  const lam = (L + (1.9146 - .0048 * T) * Math.sin(M) + .02 * Math.sin(2 * M) - .0057) * R;
  const eq = (l, b) => [Math.atan2(Math.sin(l) * Math.cos(eps) - Math.tan(b) * Math.sin(eps), Math.cos(l)), Math.asin(Math.sin(b) * Math.cos(eps) + Math.cos(b) * Math.sin(eps) * Math.sin(l))];
  const [ra, dec] = eq(lam, 0), sun = toLocal(ra, dec, T, lst);
  const e0 = Math.asin(sun.y) / R, ref = e0 > -1 ? 1.02 / Math.tan((e0 + 10.3 / (e0 + 5.11)) * R) / 60 : 0; { const e = (e0 + ref) * R, k = Math.cos(e) / Math.max(1e-6, Math.hypot(sun.x, sun.z)); sun.x *= k; sun.z *= k; sun.y = Math.sin(e); }
  const Lm = (218.316 + 481267.8813 * T) * R, Mm = (134.963 + 477198.8676 * T) * R, F = (93.272 + 483202.0175 * T) * R, D = (297.850 + 445267.1115 * T) * R;
  const lm = Lm + (6.289 * Math.sin(Mm) + 1.274 * Math.sin(2 * D - Mm) + .658 * Math.sin(2 * D) + .214 * Math.sin(2 * Mm) - .186 * Math.sin(M)) * R, bm = (5.128 * Math.sin(F) + .281 * Math.sin(Mm + F) + .278 * Math.sin(Mm - F)) * R;
  const [ram, decm] = eq(lm, bm), moon = toLocal(ram, decm, T, lst); moon.y -= .0166; moon.normalize();
  const el = Math.acos(Math.max(-1, Math.min(1, Math.cos(bm) * Math.cos(lm - lam)))), phase = (1 - Math.cos(el)) / 2;   // osvětlená část
  return { sun, moon, phase, lst, waxing: Math.sin(lm - lam) > 0 };
}
// útlum přímého světla v JS (stejný model jako v shaderu)
export function transmit(mu, h, mie) {
  const Rg = 6360, Rt = 6460, r = Rg + h; const disc = r * r * (mu * mu - 1) + Rg * Rg; if (mu < 0 && disc > 0) { const k = -r * mu - Math.sqrt(disc); if (k > 0) return [0, 0, 0]; }
  const D = -r * mu + Math.sqrt(Math.max(0, r * r * (mu * mu - 1) + Rt * Rt)), n = 40; const o = [0, 0, 0];
  for (let i = 0; i < n; i++) { const a = (i + .5) / n, t = D * a * a, dt = D * (((i + 1) / n) ** 2 - (i / n) ** 2), y = Math.sqrt(r * r + t * t + 2 * r * mu * t) - Rg, ra = Math.exp(-y / 8), m = Math.exp(-y / 1.2) * mie, oz = Math.max(0, 1 - Math.abs(y - 25) / 15); o[0] += (5.802e-3 * ra + 4.44e-3 * m + .65e-3 * oz) * dt; o[1] += (13.558e-3 * ra + 4.44e-3 * m + 1.881e-3 * oz) * dt; o[2] += (33.1e-3 * ra + 4.44e-3 * m + .085e-3 * oz) * dt; }
  return o.map(v => Math.exp(-v));
}
const F16 = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false };
export class Pass {                                               // celoobrazovkový průchod
  constructor(frag, uniforms, defines = {}) {
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FSQ_V, fragmentShader: 'precision highp float;precision highp int;precision highp sampler3D;precision highp sampler2DShadow;in vec2 vUv;\n' + frag, uniforms, defines, depthTest: false, depthWrite: false, toneMapped: false });
    Pass.scene ??= new THREE.Scene(); Pass.cam ??= new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); Pass.geo ??= (() => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 2, 0, 0, 2]), 2)); return g; })();
    this.mesh = new THREE.Mesh(Pass.geo, this.mat); this.mesh.frustumCulled = false; (Pass.vse ??= []).push(this.mesh);
  }
  render(r, rt) { Pass.scene.children.length = 0; Pass.scene.children.push(this.mesh); r.setRenderTarget(rt); r.render(Pass.scene, Pass.cam); }
}
export class Sky {
  constructor(r, U, q) {
    this.r = r; this.U = U; this.q = q; const rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { ...F16, ...o });
    this.rtT = rt(256, 64); this.rtM = rt(32, 32); this.rtS = rt(256, 144); this.rtS.texture.wrapS = THREE.RepeatWrapping; this.rtA = rt(6, 1, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.rtC = new THREE.WebGLRenderTarget(512, 512, { depthBuffer: false, format: THREE.RGBAFormat, type: THREE.UnsignedByteType, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping });
    const u = this.u = { mieK: { value: 1 }, tT: { value: this.rtT.texture }, tM: { value: this.rtM.texture }, sun: U.uSunTrue, moon: { value: new THREE.Vector3(0, 1, 0) }, E: { value: 1 }, moonE: { value: 0 }, glow: { value: new THREE.Vector3() }, cov: { value: .3 }, covS: { value: 0 }, tC: { value: this.rtC.texture }, over: { value: 0 }, ovc: { value: new THREE.Vector3() } };
    const T = 'uniform sampler2D tT;vec3 tr(float h,float mu){return textureLod(tT,uvT(h,mu),0.).rgb;}\n';
    this.pT = new Pass(ATM + /* glsl */`out vec4 o; void main(){ float H=sqrt(Rt*Rt-Rg*Rg),rho=H*vUv.y,r=sqrt(rho*rho+Rg*Rg),a=Rt-r,b=rho+H,D=a+vUv.x*(b-a),mu=D==0.?1.:(H*H-rho*rho-D*D)/(2.*r*D); mu=clamp(mu,-1.,1.); vec3 s=vec3(0); const int N=40; for(int i=0;i<N;i++){ float t=D*(float(i)+.5)/float(N),h=sqrt(r*r+t*t+2.*r*mu*t)-Rg; vec3 sR,ex; float sM; medium(h,sR,sM,ex); s+=ex; } o=vec4(exp(-s*D/float(N)),1.); }`, u);
    this.pM = new Pass(ATM + T + /* glsl */`out vec4 o; void main(){ float mu=vUv.x*2.-1.,h=max(.01,vUv.y*(Rt-Rg)); vec3 p=vec3(0,Rg+h,0),sd=vec3(sqrt(1.-mu*mu),mu,0),L=vec3(0),f=vec3(0); const int SQ=8; for(int i=0;i<SQ;i++)for(int j=0;j<SQ;j++){ float th=PI*(float(i)+.5)/float(SQ),ph=acos(1.-2.*(float(j)+.5)/float(SQ)); vec3 d=vec3(cos(th)*sin(ph),cos(ph),sin(th)*sin(ph)); float g=raySph(p,d,Rg),t=g>0.?g:raySph(p,d,Rt),dt=t/20.; vec3 T=vec3(1),l=vec3(0),ms=vec3(0); for(int k=0;k<20;k++){ vec3 q=p+d*dt*(float(k)+.33); float r=length(q),hh=r-Rg; vec3 sR,ex; float sM; medium(hh,sR,sM,ex); vec3 st=exp(-ex*dt),s=sR+sM,ts=tr(hh,dot(q/r,sd))*(raySph(q,sd,Rg)>0.?0.:1.); vec3 I=(1.-st)/ex; l+=T*s*I*ts/(4.*PI); ms+=T*s*I; T*=st; } if(g>0.){ vec3 q=normalize(p+d*g); l+=T*tr(0.,dot(q,sd))*max(dot(q,sd),0.)*.3/PI; } L+=l;f+=ms; } L/=64.; f/=64.; o=vec4(L*4.*PI/(1.-f)/(4.*PI)*1.,1.); }`, u);
    this.pS = new Pass(ATM + T + /* glsl */`uniform sampler2D tM; uniform vec3 sun,moon,glow; uniform float E,moonE,over; uniform vec3 ovc; out vec4 o;
      vec3 one(vec3 d,vec3 s,float t){ vec3 p=vec3(0,Rg+.32,0),T=vec3(1),L=vec3(0); float c=dot(d,s),pr=3./(16.*PI)*(1.+c*c),g=.8,pm=3./(8.*PI)*((1.-g*g)*(1.+c*c))/((2.+g*g)*pow(1.+g*g-2.*g*c,1.5)); const int N=28; float a=0.; for(int i=0;i<N;i++){ float b=t*pow((float(i)+1.)/float(N),2.),dt=b-a; vec3 q=p+d*(a+dt*.4); a=b; float r=length(q),h=max(r-Rg,0.); vec3 sR,ex; float sM; medium(h,sR,sM,ex); float mu=dot(q/r,s); vec3 st=exp(-ex*dt),ts=tr(h,mu)*(raySph(q,s,Rg)>0.?0.:1.); vec3 S=ts*(sR*pr+sM*pm)+textureLod(tM,vec2(mu*.5+.5,h/(Rt-Rg)),0.).rgb*(sR+sM); L+=T*S*(1.-st)/ex; T*=st; } return L; }
      void main(){ float az=(vUv.x-.5)*2.*PI,w=vUv.y*2.-1.,el=sign(w)*w*w*PI*.5; vec3 d=vec3(cos(el)*cos(az),sin(el),cos(el)*sin(az)),p=vec3(0,Rg+.32,0); float g=raySph(p,d,Rg),t=g>0.?g:raySph(p,d,Rt); vec3 c=one(d,sun,t)*20.*1.75; if(moonE>0.)c+=one(d,moon,t)*moonE; float h=exp(-max(d.y,0.)*5.5); c+=glow*(h*.85+.15)*vec3(1.)+vec3(.35,.5,1.)*1.1e-6;
        if(d.y<0.){ c=mix(c,vec3(dot(c,vec3(.33)))*vec3(.5,.48,.42),clamp(-d.y*5.,0.,.8)); }
        if(over>0.)c=mix(c,ovc*(d.y<0.?.34*mix(1.,.45,clamp(-d.y*5.,0.,1.)):(1.+2.*d.y)/3.),1.-(1.-over)*(1.-over)); o=vec4(c*E,1.); }`, u);
    this.pA = new Pass(NOISE + /* glsl */`uniform sampler2D tK; uniform float over,E,cov; uniform vec3 sunC,gnd; out vec4 o; const float PI=3.14159265; void main(){ int f=int(vUv.x*6.); vec3 n=f==0?vec3(1,0,0):f==1?vec3(-1,0,0):f==2?vec3(0,1,0):f==3?vec3(0,-1,0):f==4?vec3(0,0,1):vec3(0,0,-1); vec3 s=vec3(0); float w=0.; const int N=96; for(int i=0;i<N;i++){ float y=1.-2.*(float(i)+.5)/float(N),r=sqrt(1.-y*y),a=float(i)*2.39996; vec3 d=vec3(cos(a)*r,y,sin(a)*r); float c=dot(d,n); if(c<=0.)continue; float el=asin(d.y),v=.5+.5*sign(el)*sqrt(abs(el)/(PI*.5)); vec3 q=d.y<0.?gnd:mix(textureLod(tK,vec2(atan(d.z,d.x)/(2.*PI)+.5,clamp(v,.004,.996)),0.).rgb,sunC,cov*(1.-over)*smoothstep(.0,.3,d.y)*.75); s+=q*c; w+=c; } s=s/w*PI; float l=dot(s,vec3(.25,.6,.15)); s=mix(s,vec3(l)*vec3(1.03,1.,.97),.58); o=vec4(s,1.); }`, { tK: { value: this.rtS.texture }, over: u.over, E: u.E, cov: u.cov, sunC: { value: new THREE.Vector3() }, gnd: { value: new THREE.Vector3() } });
    // mapa oblačnosti (dlaždice 14 km): R hustota, G jemná hrana
    this.pC = new Pass(/* glsl */`uniform float cov,covS; out vec4 o; float H(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); } float V(vec2 p,float n){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(H(mod(i,n)+covS),H(mod(i+vec2(1,0),n)+covS),f.x),mix(H(mod(i+vec2(0,1),n)+covS),H(mod(i+vec2(1,1),n)+covS),f.x),f.y); } float W(vec2 p,float n){ vec2 i=floor(p),f=fract(p); float m=9.; for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){ vec2 g=vec2(x,y),c=mod(i+g,n); vec2 q=g+vec2(H(c+covS),H(c+covS+17.))-f; m=min(m,dot(q,q)); } return 1.-sqrt(m); }
      void main(){ vec2 p=vUv; float a=V(p*5.,5.)*.40+V(p*11.,11.)*.20+W(p*8.,8.)*.24+W(p*17.,17.)*.16+(V(p*3.+.7,3.)-.5)*.30; float b=W(p*23.,23.)*.6+V(p*47.,47.)*.4; float t=mix(.98,.18,pow(cov,.95)); float d=smoothstep(t,t+mix(.16,.42,cov),a+b*.11); o=vec4(d,b,a,1.); }`, u);
    this.build3D(); this.cloudPass(); this.skyMesh(); this.first = true;
  }
  build3D() {                                                     // 3D šum pro mraky (Perlin–Worley, opakující se)
    const n = this.q.clouds > 1 ? 64 : 48, d = new Uint8Array(n * n * n * 2), rnd = (() => { let s = 7; return () => (s = Math.imul(s ^ s >>> 15, 2246822519) + 1 | 0, ((s ^ s >>> 13) >>> 0) / 4294967296); })();
    const lay = k => { const p = new Float32Array(k * k * k * 3); for (let i = 0; i < p.length; i++) p[i] = rnd(); return (x, y, z) => { x *= k; y *= k; z *= k; const a = Math.floor(x), b = Math.floor(y), c = Math.floor(z); let m = 9; for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (let l = -1; l < 2; l++) { const q = 3 * (((a + i + k) % k) + k * (((b + j + k) % k) + k * ((c + l + k) % k))), u = a + i + p[q] - x, v = b + j + p[q + 1] - y, w = c + l + p[q + 2] - z, t = u * u + v * v + w * w; if (t < m) m = t; } return 1 - Math.sqrt(m); }; };
    const A = lay(4), B = lay(8), C = lay(16); let i = 0;
    for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const X = x / n, Y = y / n, Z = z / n, a = A(X, Y, Z), b = B(X, Y, Z), c = C(X, Y, Z); d[i++] = Math.max(0, Math.min(255, (a * .62 + b * .27 + c * .11) * 255)); d[i++] = Math.max(0, Math.min(255, (b * .55 + c * .45) * 255)); }
    const t = this.t3 = new THREE.Data3DTexture(d, n, n, n); t.format = THREE.RGFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true;
  }
  cloudPass() {
    const U = this.U; this.cu = { t3: { value: this.t3 }, tC: { value: this.rtC.texture }, tSky: U.tSky, tAmb: U.tAmb, uSun: U.uSun, sunC: { value: new THREE.Vector3() }, off: U.uCloudOff, inv: { value: new THREE.Matrix4() }, prev: { value: new THREE.Matrix4() }, tP: { value: null }, uCam: U.uCam, fr: { value: 0 }, base: { value: 1300 }, top: { value: 2600 }, dens: { value: 1 }, blend: { value: .9 }, uFlash: U.uFlash, dark: { value: 0 }, cov: this.u.cov, over: this.u.over };
    this.pCl = new Pass(/* glsl */`uniform sampler3D t3; uniform sampler2D tC,tP,tAmb,tSky; uniform vec3 uSun,sunC,uCam; uniform vec2 off; uniform mat4 inv,prev; uniform float fr,base,top,dens,blend,uFlash,dark,cov,over; out vec4 o; const float PI=3.14159265;
      float D(vec3 p,bool hi){ float h=(p.y-base)/(top-base); if(h<0.||h>1.)return 0.; vec2 w=(p.xz+off)/14000.; vec4 c=textureLod(tC,w,hi?0.:2.); float tp=mix(.22,.98,smoothstep(.15,.95,c.b*1.05-.12+c.r*.25)); float g=smoothstep(0.,.07,h)*smoothstep(tp,tp*.45,h); float d=c.r*g; if(d<=.01)return 0.; vec3 q=vec3(p.x+off.x*1.0,p.y*1.25,p.z+off.y*1.0)/1500.; vec2 n=textureLod(t3,q,0.).rg; d=clamp((d-(1.-n.r)*.62)/(1.-(1.-n.r)*.62),0.,1.); if(hi&&d>0.){ float e=textureLod(t3,q*3.7,0.).g*.48+textureLod(t3,q*9.1+.37,0.).g*.30+textureLod(t3,q*23.+.71,0.).g*.22; e=mix(e,1.-e,smoothstep(.0,.22,.22-h)*.6); d=clamp((d-(1.-e)*.78*(1.-d*.42))*4.2,0.,1.); } return d*dens; }
      float hg(float c,float g){ return (1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*c,1.5)); }
      void main(){ vec4 q=inv*vec4(vUv*2.-1.,1.,1.); vec3 d=normalize(q.xyz/q.w); o=vec4(0,0,0,1); if(d.y>.012){ float a=(base-uCam.y)/d.y,b=(top-uCam.y)/d.y; if(a<42000.){ b=min(b,a+9000.); const int N=STEPS; float dt=(b-a)/float(N); float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+fr*.61803399); float t=a+dt*j,T=1.; vec3 L=vec3(0); float c=dot(d,uSun),ph=mix(hg(c,.62),hg(c,-.18),.32)+hg(c,.93)*.10; vec3 up=texelFetch(tAmb,ivec2(2,0),0).rgb/PI,dn=texelFetch(tAmb,ivec2(3,0),0).rgb/PI; float w=0.,wt=0.;
        for(int i=0;i<N;i++){ vec3 p=uCam+d*t; float k=D(p,true); if(k>.004){ float s=0.,l=55.; vec3 lp=p; for(int m=0;m<4;m++){ lp+=uSun*l; s+=D(lp,m<2)*l; l*=1.9; } float od=s*.030; float be=max(exp(-od),exp(-od*.22)*.42)*(1.-exp(-k*9.)*.16); float h=(p.y-base)/(top-base); vec3 S=sunC*(be*ph*3.1+.10*exp(-od*.10)*(.35+.65*h))+mix(dn*.55,up,.30+.70*h)*mix(.85,.42,dark)*(.65+.35*h)+uFlash*vec3(.75,.8,1.)*.7*exp(-abs(h-.4)*2.); float e=k*.042*dt,st=exp(-e); L+=T*S*(1.-st); w+=t*T*(1.-st); wt+=T*(1.-st); T*=st; if(T<.02)break; } t+=dt; }
        float far=wt>0.?w/wt:a; float fg=exp(-far*mix(3.4e-5,6.5e-5,cov)); float el=asin(d.y),v=.5+.5*sqrt(abs(el)/(PI*.5)); vec3 sk=textureLod(tSky,vec2(atan(d.z,d.x)/(2.*PI)+.5,v),0.).rgb; if(over>0.){ vec2 w=(uCam.xz+d.xz*a+off)/14000.; float v=textureLod(tC,w,1.).b*.40+textureLod(tC,w*2.7+.3,0.).b*.33+textureLod(tC,w*7.9+.71,0.).b*.27; float g2=textureLod(t3,vec3(w*5.2,.31),0.).r*.5+textureLod(t3,vec3(w*17.,.63),0.).g*.5; v=clamp((v*.72+g2*.38-.30)*1.55,0.,1.); v*=v*(3.-2.*v); L=mix(L,sk*(1.-T)*mix(vec3(.40,.405,.42),vec3(1.62,1.61,1.59),v),over*.94); } L=mix(sk*(1.-T),L,fg); float hz=smoothstep(.012,.06,d.y); o=vec4(L*hz,mix(1.,T,hz)); } }
        vec4 pc=prev*vec4(d*1000.+uCam*0.,0.); vec2 pu=pc.xy/pc.w*.5+.5; if(blend>0.&&pc.w>0.&&all(greaterThan(pu,vec2(0)))&&all(lessThan(pu,vec2(1)))){ vec4 h=textureLod(tP,pu,0.); o=mix(o,h,blend); } }`, this.cu, { STEPS: this.q.clouds > 1 ? 40 : 22 });
  }
  setSize(w, h) { const k = this.q.clouds > 1 ? 2 : 3; w = Math.max(2, Math.ceil(w / k)); h = Math.max(2, Math.ceil(h / k)); this.c0?.dispose(); this.c1?.dispose(); this.c0 = new THREE.WebGLRenderTarget(w, h, F16); this.c1 = this.c0.clone(); this.reset = 3; }
  skyMesh() {
    const U = this.U; this.su = { cov: this.u.cov, over: this.u.over, tCv: U.tCov, tAmb: U.tAmb, uCloudOff: U.uCloudOff, uSunCol: U.uSunCol, uSun: U.uSun, tSky: U.tSky, tCl: { value: null }, uSunTrue: U.uSunTrue, sunD: { value: new THREE.Vector3() }, inv: this.cu.inv, moon: this.u.moon, moonC: { value: 0 }, eqm: { value: new THREE.Matrix3() }, star: { value: 0 }, uTime: U.uTime, uFogD: U.uFogD, uFogCol: U.uFogCol, uCam: U.uCam, uFlash: U.uFlash, useC: { value: 1 }, uFogY: U.uFogY, uFogH: U.uFogH, uSkyK: U.uSkyK, res: { value: new THREE.Vector2() } };
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: this.su, depthWrite: false, depthFunc: THREE.LessEqualDepth, vertexShader: `out vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,.9999999,1.); }`,
      fragmentShader: NOISE + /* glsl */`precision highp float; in vec2 vUv; layout(location=0) out vec4 o; uniform sampler2D tSky,tCl,tCv,tAmb; uniform vec2 uCloudOff; uniform vec3 uSunCol,uSun; uniform vec3 uSunTrue,sunD,moon,uFogCol,uCam; uniform mat4 inv; uniform mat3 eqm; uniform float moonC,star,uTime,uFogD,uFlash,useC,uFogY,uFogH,over,cov,uSkyK; const float PI=3.14159265;
      vec3 sk(vec3 d){ float el=asin(clamp(d.y,-1.,1.)),v=.5+.5*sign(el)*sqrt(abs(el)/(PI*.5)); return textureLod(tSky,vec2(atan(d.z,d.x)/(2.*PI)+.5,clamp(v,.004,.996)),0.).rgb; }
      vec3 stars(vec3 d){ vec3 e=eqm*d; vec3 c=vec3(0); for(int k=0;k<2;k++){ float n=k==0?90.:190.; vec3 a=abs(e); vec2 p; float f; if(a.x>a.y&&a.x>a.z){p=e.yz/a.x;f=e.x>0.?1.:2.;}else if(a.y>a.z){p=e.xz/a.y;f=e.y>0.?3.:4.;}else{p=e.xy/a.z;f=e.z>0.?5.:6.;} p*=n*.5; vec2 i=floor(p),q=fract(p); float h=h21(i+f*131.+float(k)*57.); if(h>(k==0?.93:.90)){ vec2 s=.2+.6*h22(i+f*31.); float m=pow(h21(i*1.7+f*7.),k==0?5.:3.)*(k==0?1.:.28)+.03; float r=length(q-s)/fwidth(p.x); float tw=.75+.25*sin(uTime*(3.+5.*h)+h*90.); vec3 t=mix(vec3(1.,.82,.62),vec3(.72,.82,1.),h21(i+3.3)); c+=t*m*tw*exp(-r*r*.9); } } return c; }
      void main(){ vec4 q=inv*vec4(vUv*2.-1.,1.,1.); vec3 d=normalize(q.xyz/q.w); vec3 c=sk(d); vec4 cl=vec4(0,0,0,1); if(useC>.5){ vec2 e=1./vec2(textureSize(tCl,0)); cl=textureLod(tCl,vUv,0.)*.28; for(int i=0;i<4;i++){ vec2 k=vec2(i<2?-1.:1.,(i&1)==0?-1.:1.); cl+=textureLod(tCl,vUv+k*e*.9,0.)*.11+textureLod(tCl,vUv+vec2(k.x*2.1,0.)*e*float(i&1)+vec2(0.,k.y*2.1)*e*float(1-(i&1)),0.)*.07; } } float hz=smoothstep(-.01,.03,d.y); if(useC<.5&&cov>.02&&d.y>.015){ /* levná oblačnost pro slabé grafiky */ vec2 w=(uCam.xz+d.xz*(1500.-uCam.y)/max(d.y,.015)+uCloudOff)/14000.; float g=smoothstep(.02,.16,d.y),k=smoothstep(.05,.75,texture(tCv,w,-1.).r)*g, k2=smoothstep(.05,.8,texture(tCv,w+uSun.xz*.022).r); vec3 up=texelFetch(tAmb,ivec2(2,0),0).rgb/PI,dn=texelFetch(tAmb,ivec2(3,0),0).rgb/PI; vec3 cc=uSunCol*mix(.23,.07,k2*k)+mix(up,dn,.35)*.75; if(over>0.)cc=mix(cc,sk(d)*(.66+.72*texture(tCv,w*1.7).b),over*.94); cl=vec4(mix(sk(vec3(d.x,.05,d.z)),cc,g)*k*.94,1.-k*.94); } vec3 b=vec3(0); if(star>0.)b+=stars(d)*star*hz*smoothstep(0.,.35,d.y+.05); float mu=dot(d,uSunTrue); float r=acos(clamp(mu,-1.,1.))/.00465; if(r<1.25){ float l=sqrt(max(0.,1.-min(r,1.)*min(r,1.))); b+=sunD*(.35+.65*l)*smoothstep(1.12,.92,r); }
        float mm=dot(d,moon); if(mm>.99985&&moonC>0.){ vec3 z=moon,x=normalize(cross(vec3(0,1,0),z)),y=cross(z,x); vec2 p=vec2(dot(d,x),dot(d,y))/.0052; float rr=dot(p,p); if(rr<1.){ vec3 n=normalize(x*p.x+y*p.y-z*sqrt(1.-rr)); float li=max(dot(n,uSunTrue),0.); float m=.62+.38*smoothstep(.35,.6,fbm(p*2.2+5.)); c=mix(c,vec3(0),smoothstep(1.,.9,rr)*.6*clamp(star,0.,1.)); b+=vec3(1.,.96,.9)*moonC*(li*m+.004)*smoothstep(1.,.93,rr); } }
        c+=b*hz; c=c*cl.a+cl.rgb; float dn=max(uFogD-6e-5,0.)*exp(-max(0.,uCam.y-uFogY)*uFogH); float a=1.-exp(-dn/max(uFogH*max(d.y,.0)+1e-5,2e-5)); c=mix(c,mix(sk(normalize(vec3(d.x,.06,d.z))),uFogCol,.35),clamp(a,0.,1.)); c+=uFlash*vec3(.5,.55,.75)*.05; if(d.y<0.)c=mix(c,sk(vec3(d.x,.03,d.z)),smoothstep(0.,-.02,d.y)*.9); c*=uSkyK; o=vec4(min(c,vec3(60.)),0.); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 50; this.mesh.name = 'obloha';
  }
  // s: {ms, exp, mie, cov, over, dark, glow, base, top}; vrací osvit
  update(s, cam) {
    const { U, u, r } = this, A = s.astro; const key = [s.mie.toFixed(2)].join(); const old = r.getRenderTarget();
    if (this.key !== key) { u.mieK.value = s.mie; this.pT.render(r, this.rtT); this.pM.render(r, this.rtM); this.key = key; }
    const ck = Math.round(s.cov * 200); if (this.ck !== ck) { u.cov.value = s.cov; this.pC.render(r, this.rtC); this.ck = ck; }
    u.E.value = s.exp; u.moon.value.copy(A.moon); u.moonE.value = s.moonE; u.over.value = s.over; u.glow.value.set(1, .80, .60).multiplyScalar(s.glow); u.ovc.value.fromArray(s.ovc);
    const sk = [A.sun.x, A.sun.y, s.exp, s.over, s.moonE, s.glow, s.ovc[1]].map(v => v.toPrecision(4)).join(); if (this.sk !== sk || this.first) { const a = this.pA.mat.uniforms; a.sunC.value.fromArray(s.cloudL); a.gnd.value.fromArray(s.gndL); this.pS.render(r, this.rtS); this.pA.render(r, this.rtA); this.sk = sk; }
    this.first = false; r.setRenderTarget(old);
  }
  clouds(cam, s) {
    if (!this.q.clouds || s.cov < .02) { this.su.useC.value = 0; this.invOnly(cam); return; } this.su.useC.value = 1;
    const c = this.cu, V = new THREE.Matrix4().makeRotationFromQuaternion(cam.quaternion).invert(), P = cam.projectionMatrix, VP = new THREE.Matrix4().multiplyMatrices(P, V); this.cu.inv.value.copy(VP).invert(); c.base.value = s.base; c.top.value = s.top; c.dens.value = s.dens ?? 1; c.dark.value = Math.max(s.dark, (s.night || 0) * .9); c.fr.value = (c.fr.value + 1) % 64;
    c.blend.value = this.reset > 0 ? (this.reset--, 0) : .9; c.tP.value = this.c1.texture; c.prev.value.copy(this.pvp ?? VP); const old = this.r.getRenderTarget(); this.pCl.render(this.r, this.c0); this.r.setRenderTarget(old); [this.c0, this.c1] = [this.c1, this.c0]; this.su.tCl.value = this.c1.texture; this.pvp = VP;
  }
  invOnly(cam) { const V = new THREE.Matrix4().makeRotationFromQuaternion(cam.quaternion).invert(); this.cu.inv.value.multiplyMatrices(cam.projectionMatrix, V).invert(); }
}
