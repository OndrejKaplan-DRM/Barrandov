// Objemová mlha: světlo rozptýlené ve vzduchu se počítá po krocích paprsku. Kde slunce stíní dům nebo koruna, zůstane vzduch tmavší a vzniknou paprsky;
// v noci vzduch svítí kolem lamp, po ránu a v mlze leží nad zemí nepravidelné chuchvalce.
import * as THREE from 'three';
import { COMMON, LIGHT, FSQ_V } from './glsl.js';
import { Pass } from './sky.js';

const DOSAH = 230;                                                       // m, dál už stačí plynulý závoj z glsl.js
const FS = COMMON + LIGHT + /* glsl */`in vec2 vUv; layout(location=0) out vec4 o; uniform sampler2D tZ; uniform vec4 pr,uV; uniform mat4 iv;      // uV = hustota u země, podíl plynulé složky, výška vrstvy, čas chuchvalců
float lz(vec2 u){ float z=textureLod(tZ,u,0.).r*2.-1.; return pr.y/(pr.x-z); }
float vidi(vec3 P,float d){ int c=d<uShD.x*.96?0:d<uShD.y?1:2; vec4 q=uShM[c]*vec4(P,1.); vec3 s=q.xyz; if(any(lessThan(s.xy,vec2(.004)))||any(greaterThan(s.xy,vec2(.996)))||s.z>1.)return 1.; return textureLod(tSh,vec3(vec2(c==1?.5:0.,c==2?.5:0.)+s.xy*.5,s.z-uShB[c]),0.); }
float hg(float m,float g){ return (1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*m,1.5)); }
void main(){ float z=min(lz(vUv),${DOSAH * 4}.); vec3 q=vec3((vUv*2.-1.)*pr.zw,-1.),d=mat3(iv)*q; float k=length(d); d/=k; float D=min(z*k,${DOSAH}.); vec3 c0=iv[3].xyz; float mu=dot(d,uSun),fz=mix(hg(mu,.62),hg(mu,-.18),.22),T=1.,j=ign(gl_FragCoord.xy); vec3 S=vec3(0),nebe=(amb(vec3(0,1,0))+amb(vec3(0,-1,0))*.6)/(2.*PI); float cs=1.; if(uCloudSh>0.){ vec2 w=(c0.xz+uSun.xz/max(uSun.y,.12)*(1500.-c0.y)+uCloudOff)/14000.; cs=1.-uCloudSh*textureLod(tCov,w,0.).r; }
 float a=0.; for(int i=0;i<KROKU;i++){ float t=D*pow((float(i)+j)/float(KROKU),1.55),b=D*pow((float(i)+1.)/float(KROKU),1.55),ds=b-a; a=b; vec3 P=c0+d*t; vec2 u=heroUv(P); bool in_=inHero(u); float gy=in_?groundY(u):P.y,h=max(P.y-gy,0.);
  vec2 w=P.xz*.021+uWind*uV.w*.02; float n=textureLod(tCov,w*.11,0.).b*.45+vn(w*1.3+P.y*.05)*.55; float ro=uV.x*(uV.y+(1.-uV.y)*exp(-h/uV.z)*smoothstep(.30,.72,n)*2.2); if(ro<1e-6)continue;
  vec3 L=uSunCol*(uShadowOn>.5?vidi(P,t):1.)*cs*fz+nebe*(in_?mix(.45,1.,textureLod(tAO,u,0.).r):1.); if(uLampK>0.&&in_){ vec2 l=textureLod(tLamp,u,0.).rg; l*=l; float q=clamp(h/9.,0.,1.3); l=pow(l*1.6,vec2(1.+3.2*q))*(1.+2.4*q); L+=(uLampA*l.x+uLampB*l.y)*uLampK*.085*smoothstep(12.5,9.,h); }      // světlo pod lampou se směrem vzhůru zužuje do kužele
  for(int k=0;k<min(uSvN,3);k++){ vec3 l; float d2,E=svaz(k,P,l,d2); L+=E*vec3(1.,.93,.80)*hg(-dot(l/sqrt(d2),d),.55)*.8; }
   if(uTuN>.5)L*=tunel(P); float e=exp(-ro*ds); S+=T*L*(1.-e); T*=e; if(T<.01)break; }
 o=vec4(S,T); }`;

export class Objem {
  constructor(r, U, q, z) {                                              // z = hloubka obrazu z post.js
    this.r = r; this.q = q; this.zap = true; const V = () => ({ value: new THREE.Vector2() }), u = this.u = { ...U, ...z, uV: { value: new THREE.Vector4(4e-4, .5, 9, 0) }, iv: { value: new THREE.Matrix4() } };
    this.m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FSQ_V, fragmentShader: FS, uniforms: u, defines: { SHQ: 1, KROKU: q.objem }, depthTest: false, depthWrite: false }); this.p = new Pass('out vec4 o; void main(){ o=vec4(0); }', {}); this.p.mat = this.p.mesh.material = this.m;
    // rozostření přes 4 × 4 body (perioda šumu kroků), s ohledem na hloubku
    this.uB = { ...z, t: { value: null }, e: V() }; this.pB = new Pass(/* glsl */`uniform sampler2D t,tZ; uniform vec4 pr; uniform vec2 e; out vec4 o; float lz(vec2 u){ float z=textureLod(tZ,u,0.).r*2.-1.; return pr.y/(pr.x-z); } void main(){ float z=lz(vUv),w=0.; vec4 s=vec4(0); for(int y=-2;y<2;y++)for(int x=-2;x<2;x++){ vec2 u=vUv+(vec2(x,y)+.5)*e; float k=exp(-abs(lz(u)-z)*6./(z*.10+.5))+1e-4; s+=textureLod(t,u,0.)*k; w+=k; } o=s/w; }`, this.uB);
  }
  setSize(w, h) { const k = this.q.objem > 16 ? 2 : 3, o = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }; this.a?.dispose(); this.b?.dispose(); this.a = new THREE.WebGLRenderTarget(Math.max(1, w / k | 0), Math.max(1, h / k | 0), o); this.b = this.a.clone(); }
  /** Hustota podle počasí, hodiny a ročního období: čistý vzduch skoro nic, ranní opar a mlha leží při zemi. */
  nastav(env, cas) { const w = env.w, h = this.u.uHour.value, rano = Math.max(0, 1 - Math.abs(h - 6.6) / 2.6), podzim = env.season > 1.4 && env.season < 3.4 ? 1 : .45, mlha = w.fogH > .005 ? 1 : 0; const nizko = Math.max(0, Math.min(1, (.42 - env.A.sun.y) / .30)) * (env.A.sun.y > -.02 ? 1 : 0) * (1 - w.over); this.u.uV.value.set(3.6e-4 + 1.5e-4 * w.cov + 1.25e-3 * nizko + 1.5e-3 * rano * podzim * (1 - w.rain) + 2.2e-3 * w.rain + 2e-3 * w.snow + .012 * mlha, mlha ? .35 : .5 - .22 * rano, mlha ? 16 : 7, cas); }
  render(cam) { this.u.iv.value.copy(cam.matrixWorld); this.p.render(this.r, this.a); this.uB.t.value = this.a.texture; this.uB.e.value.set(1 / this.a.width, 1 / this.a.height); this.pB.render(this.r, this.b); return this.b.texture; }
}
