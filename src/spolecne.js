// Společné pro všechny materiály světa: továrna na materiály, výška země v shaderu, období a počasí
import * as THREE from 'three';
import { COMMON, LIGHT, OUT } from './glsl.js';

/** Úroveň kvality společná všem materiálům; nastaví ji main.js před prvním materiálem. */
export const uroven = { lite: false };
export const mat = (U, vs, fs, extra = {}, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U, ...extra }, vertexShader: COMMON + vs, fragmentShader: COMMON + LIGHT + OUT + fs, defines: { SHQ: 1, ...(uroven.lite ? { LITE: 1 } : {}), ...(o.defines || {}) }, ...o.p });
const HT = /* glsl */`float hAt(vec2 p){ vec2 q=(p-uRect.xy)*.5; ivec2 s=textureSize(tH,0); q=clamp(q,vec2(0),vec2(s)-1.001); ivec2 i=ivec2(q); vec2 f=q-vec2(i); float a=texelFetch(tH,i,0).r,b=texelFetch(tH,i+ivec2(1,0),0).r,c=texelFetch(tH,i+ivec2(0,1),0).r,d=texelFetch(tH,i+ivec2(1,1),0).r; return mix(mix(a,b,f.x),mix(c,d,f.x),f.y); }\n`;
export const HGLSL = HT;
export const like = (m, uniforms) => { const o = new THREE.ShaderMaterial({ glslVersion: m.glslVersion, vertexShader: m.vertexShader, fragmentShader: m.fragmentShader, defines: { ...m.defines }, side: m.side }); o.uniforms = uniforms; return o; };
// sníh, voda a období na zemi a střechách
export const WX = /* glsl */`
// trávník: jas ze snímku, odstín podle ročního období; suchá místa, trsy, jetel a prošlapaná hlína ve skvrnách různých velikostí
vec3 seasonG(vec3 c,vec2 p){
#ifdef LITE
 vec3 g1=vn3(p*.31+9.),g2=vn3(p*1.13+4.); float l=mix(dot(c,vec3(.3,.6,.1)),.118,.45),s=uSeason,n=fbm(p*.045),n3=g1.x*.6+g2.x*.4,bl=1.-smoothstep(14.,46.,distance(p,uCam.xz)),n4=mix(.5,g2.y,bl),m1_=g1.y,m2_=g1.z;
#else
 float l=mix(dot(c,vec3(.3,.6,.1)),.118,.45),s=uSeason,n=fbm(p*.045),n3=vn(p*.31+9.)*.6+vn(p*1.13+4.)*.4,bl=1.-smoothstep(14.,46.,distance(p,uCam.xz)),n4=mix(.5,vn(p*3.7+1.)*.55+vn(p*9.1)*.45,bl); float m1_=vn(p*.43+31.),m2_=vn(p*.17+17.);
#endif
 float sk=smoothstep(.40,.72,n),su_=smoothstep(.43,.68,n*.58+n3*.32+n4*.10),j=.62+.22*n+.42*n3+.30*n4;
 vec3 su=mix(vec3(.86,1.17,.40),vec3(1.48,1.24,.62),su_*.85)*j,au=mix(vec3(.98,1.15,.42),vec3(1.46,1.20,.56),sk)*j,wi=mix(vec3(1.06,1.10,.52),vec3(1.46,1.24,.72),sk)*j,sp=mix(vec3(.80,1.22,.36),vec3(1.10,1.20,.46),su_*.5)*j; vec4 w=clamp(1.-abs(vec4(min(s,4.-s),s-1.,s-2.,s-3.)),0.,1.);
 vec3 g=l*(sp*w.x+su*w.y+au*w.z+wi*w.w)/max(.001,dot(w,vec4(1.))); g*=mix(vec3(1.),vec3(.70,.92,.96),smoothstep(.57,.66,m1_*.8+n4*.2)*.75); g=mix(g,vec3(.150,.112,.074)*(.7+.6*n4),smoothstep(.735,.83,m2_*.72+n4*.28)*.75);
 return mix(c,g,.88); }
void wx(inout Mat m,vec3 P,float paved,float road,float flat_,out float refl){ refl=0.; if(uWet<=0.&&uSnow<=0.)return; /* za sucha není co počítat */ float n=fbm(P.xz*.21),n2=fbm(P.xz*1.7+3.); float up=clamp(m.n.y,0.,1.);
  if(uWet>0.){ float h_=n*.6+n2*.4,w=smoothstep(h_,h_+.35,uWet*1.35)*mix(.55,1.,paved)*smoothstep(.2,.8,up+.25); /* vlhne a schne po skvrnách */ m.a*=mix(1.,mix(.80,.50,paved),w); m.r=mix(m.r,mix(.62,.34,paved),w); float pd=uPud*flat_*smoothstep(.60,.70,n*.75+n2*.25+uPud*.10)*paved*(1.-uSnow); if(pd>.01){ m.r=mix(m.r,.045,pd); m.f0=mix(m.f0,.02,pd); m.a*=mix(1.,.55,pd); m.n=normalize(mix(m.n,vec3(0,1,0),pd*.96)); refl=pd; } refl=max(refl,w*.22*paved*(1.-uSnow)); }
  if(uSnow>0.){ float th=mix(1.05,-.15,uSnow); float c=smoothstep(th,th+.22,n*.55+n2*.45+.10)*smoothstep(.45,.75,up); c*=mix(1.,mix(.95,.20+.75*smoothstep(.42,.6,n),road),smoothstep(.15,.6,uSnow)); m.a=mix(m.a,vec3(.80,.83,.88)*(.92+.08*n2),c); m.r=mix(m.r,.75,c); m.sss=mix(m.sss,.25,c); if(road>.5)m.a=mix(m.a,m.a*.75+vec3(.05),uSnow*(1.-c)*.5); } }
`;
