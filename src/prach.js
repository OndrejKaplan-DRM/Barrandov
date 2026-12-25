// Prach, pyl a na jaře chmýří ve vzduchu kolem hráče: zrnka jsou vidět jen v paprsku slunce a hlavně proti němu, ve stínu domů a korun mizí
import * as THREE from 'three';
import { COMMON, LIGHT } from './glsl.js';

const DOSAH = [13, 5, 13];                                               // m, kvádr kolem kamery, ve kterém zrnka poletují
const VS = COMMON + LIGHT.replace(/ign\(gl_FragCoord\.xy\)/g, '.5').replace(/vec3 faceN[^\n]*\n/, '') + /* glsl */`in vec4 iS; uniform vec4 uP; out vec3 vC; out float vR;    // uP = výška obrazu v bodech, čas, síla, podíl chmýří
float vidi(vec3 P,float d){ int c=d<uShD.x*.96?0:1; vec4 q=uShM[c]*vec4(P,1.); vec3 s=q.xyz; if(any(lessThan(s.xy,vec2(.004)))||any(greaterThan(s.xy,vec2(.996)))||s.z>1.)return 1.; return textureLod(tSh,vec3(vec2(c==1?.5:0.,0.)+s.xy*.5,s.z-uShB[c]),0.); }
void main(){ vec3 K=vec3(${DOSAH.map(v => v.toFixed(1))}); float t=uP.y,h=iS.w; bool ch=fract(h*37.1)<uP.w; vec3 w=vec3(uWind.x,-.35,uWind.y)*(ch?.16:.07)*(.6+.8*fract(h*5.3));
 vec3 q=iS.xyz*K+w*t+vec3(sin(t*(.31+.4*h)+h*41.),.6*sin(t*(.23+.3*h)+h*17.),cos(t*(.27+.5*h)+h*29.))*(ch?.7:.35); vec3 S=uCam+vec3(0.,1.1,0.),P=S+mod(q-S,K)-K*.5; float d=distance(P,uCam); vec2 u=heroUv(P); float gy=inHero(u)?groundY(u):-1e3;
 vec3 v=(P-uCam)/max(d,1e-3); float mu=dot(v,uSun),g=.72,f=(1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*mu,1.5)); float R=(ch?.012:.0042)*(.7+.7*fract(h*11.7)),px=R*uP.x/max(d,.05),r=clamp(px*(1.+1.6*smoothstep(1.6,.4,d)),.9,ch?9.:6.);
 float vid=P.y>gy+.03?vidi(P,d):0.; vR=r; vC=uSunCol*f*vid*uP.z*(ch?.75:.62)*min(1.,px*px/(r*r)*2.4)*smoothstep(.25,.6,d)*smoothstep(6.4,4.2,d); gl_Position=vid*uP.z>0.?projectionMatrix*viewMatrix*vec4(P,1.):vec4(2.,2.,2.,1.); gl_PointSize=r*2.; }`;
const FS = /* glsl */`precision highp float; in vec3 vC; in float vR; layout(location=0) out vec4 o; void main(){ float r=length(gl_PointCoord*2.-1.); if(r>1.)discard; o=vec4(vC*(vR<1.6?1.:smoothstep(1.,.55,r)*(.65+.35*r*r)),0.); }`;

export class Prach {
  constructor(B) {
    this.B = B; const n = { stredni: 1200, vysoka: 2400, ultra: 4000 }[B.q.id] || 0, a = new Float32Array(n * 4); for (let i = 0; i < n * 4; i++) a[i] = Math.random();
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('iS', new THREE.BufferAttribute(a, 4));
    const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...B.U, uP: { value: this.p = new THREE.Vector4() } }, vertexShader: VS, fragmentShader: FS, defines: { SHQ: 1 }, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    this.e = new THREE.Points(g, m); this.e.frustumCulled = false; this.e.renderOrder = 61; B.world.scene.add(this.e);
  }
  update(cam, vyska) {
    const { B } = this, U = B.U, w = B.env.w, s = U.uSunTrue.value.y, o = U.uSeason.value, sucho = Math.max(0, 1 - 4 * w.rain) * Math.max(0, 1 - 3 * w.snow) * (1 - .8 * B.env.wet) * (1 - U.uSnow.value), sila = s > .01 && U.uShadowOn.value > .5 && B.post.tech.mlha ? sucho * (1 - w.over) * (o > 2.6 ? .25 : o > 1.6 ? .7 : 1) : 0;
    this.e.visible = sila > .02; if (!this.e.visible) return; const L = B.env.local(), jaro = L.m === 4 && L.d > 8 || L.m === 5 && L.d < 20 ? .16 : 0; this.p.set(vyska / (2 * Math.tan(cam.fov * Math.PI / 360)), U.uTime.value % 7200, sila, jaro);      // topoly pouštějí chmýří od poloviny května do půlky června
  }
}
