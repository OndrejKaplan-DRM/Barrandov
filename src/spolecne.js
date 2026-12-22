// Společné pro všechny materiály světa: továrna na materiály, výška země v shaderu, období a počasí
import * as THREE from 'three';
import { COMMON, LIGHT, OUT } from './glsl.js';

export const mat = (U, vs, fs, extra = {}, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U, ...extra }, vertexShader: COMMON + vs, fragmentShader: COMMON + LIGHT + OUT + fs, defines: { SHQ: 1, ...(o.defines || {}) }, ...o.p });
const HT = /* glsl */`float hAt(vec2 p){ vec2 q=(p-uRect.xy)*.5; ivec2 s=textureSize(tH,0); q=clamp(q,vec2(0),vec2(s)-1.001); ivec2 i=ivec2(q); vec2 f=q-vec2(i); float a=texelFetch(tH,i,0).r,b=texelFetch(tH,i+ivec2(1,0),0).r,c=texelFetch(tH,i+ivec2(0,1),0).r,d=texelFetch(tH,i+ivec2(1,1),0).r; return mix(mix(a,b,f.x),mix(c,d,f.x),f.y); }\n`;
export const HGLSL = HT;
export const like = (m, uniforms) => { const o = new THREE.ShaderMaterial({ glslVersion: m.glslVersion, vertexShader: m.vertexShader, fragmentShader: m.fragmentShader, defines: { ...m.defines }, side: m.side }); o.uniforms = uniforms; return o; };
// sníh, voda a období na zemi a střechách
export const WX = /* glsl */`
vec3 seasonG(vec3 c,vec2 p){ float l=mix(dot(c,vec3(.3,.6,.1)),.115,.45),n=fbm(p*.045),s=uSeason,sk=smoothstep(.40,.72,n),n3=vn(p*.31+9.)*.6+vn(p*1.13+4.)*.4,su_=smoothstep(.50,.78,n*.62+n3*.38);          // trávník: jas ze snímku, odstín podle ročního období, suchá místa ve skvrnách
 vec3 su=mix(vec3(.84,1.17,.44),vec3(1.22,1.13,.64),su_*.85)*(.80+.24*n+.36*n3),au=mix(vec3(.94,1.15,.44),vec3(1.38,1.18,.56),sk)*(.84+.32*n3),wi=mix(vec3(1.02,1.10,.52),vec3(1.40,1.22,.72),sk)*(.84+.32*n3),sp=vec3(.80,1.22,.40)*(.84+.32*n3); vec4 w=clamp(1.-abs(vec4(min(s,4.-s),s-1.,s-2.,s-3.)),0.,1.);
 return mix(c,l*(sp*w.x+su*w.y+au*w.z+wi*w.w)/max(.001,dot(w,vec4(1.))),.86-.28*smoothstep(.5,.8,n)); }
void wx(inout Mat m,vec3 P,float paved,float road,float flat_,out float refl){ refl=0.; float n=fbm(P.xz*.21),n2=fbm(P.xz*1.7+3.); float up=clamp(m.n.y,0.,1.);
  if(uWet>0.){ float w=uWet*mix(.55,1.,paved)*smoothstep(.2,.8,up+.25); m.a*=mix(1.,mix(.80,.56,paved),w); m.r=mix(m.r,mix(.62,.34,paved),w); float pd=uPud*flat_*smoothstep(.60,.70,n*.75+n2*.25+uPud*.10)*paved*(1.-uSnow); if(pd>.01){ m.r=mix(m.r,.045,pd); m.f0=mix(m.f0,.02,pd); m.a*=mix(1.,.55,pd); m.n=normalize(mix(m.n,vec3(0,1,0),pd*.96)); refl=pd; } refl=max(refl,w*.22*paved*(1.-uSnow)); }
  if(uSnow>0.){ float th=mix(1.05,-.15,uSnow); float c=smoothstep(th,th+.22,n*.55+n2*.45+.10)*smoothstep(.45,.75,up); c*=mix(1.,mix(.95,.20+.75*smoothstep(.42,.6,n),road),smoothstep(.15,.6,uSnow)); m.a=mix(m.a,vec3(.80,.83,.88)*(.92+.08*n2),c); m.r=mix(m.r,.75,c); m.sss=mix(m.sss,.25,c); if(road>.5)m.a=mix(m.a,m.a*.75+vec3(.05),uSnow*(1.-c)*.5); } }
`;
