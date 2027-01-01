// Tráva kolem kamery: povrch se vykreslí shora do malé mapy (druh a výška), stébla vyrostou jen tam, kde opravdu je trávník, louka nebo les
import * as THREE from 'three';
import { mat, WX } from './spolecne.js';
import { Pass } from './sky.js';

const N = 512, R = 25;
const MV = /* glsl */`in vec4 nr; uniform vec4 uG; out float vH; flat out float vM; void main(){ vec4 w=modelMatrix*vec4(position.xyz,1.); vM=floor(nr.z*127.+.5); vH=w.y-uG.z; gl_Position=vec4((w.xz-uG.xy)/uG.w,clamp(-vH/80.,-.99,.99),1.); }`;
const MF = /* glsl */`in float vH; flat in float vM; layout(location=0) out vec4 o; void main(){ o=vec4(vM,vH,0.,1.); }`;
const RV = /* glsl */`in vec2 iG; uniform vec4 uG; uniform sampler2D tG,tOd,tMT; out vec3 vP; out vec4 vG; out float vK; flat out float vL;
void main(){ float sel=fract(iG.x*977.31+iG.y*313.7),Q=sel<.66?15.:44.; vec2 w=iG*Q; w-=floor((w-uCam.xz)/Q+.5)*Q; vec2 u=(w-uG.xy)/uG.w*.5+.5; float h=0.; vG=vec4(0); vK=0.; vL=0.; vP=vec3(w.x,-500.,w.y);
 if(all(greaterThan(u,vec2(.004)))&&all(lessThan(u,vec2(.996)))){ vec4 g=texelFetch(tG,ivec2(u*float(${N})),0); int id=int(g.r+.5); float ds=distance(w,uCam.xz);
  if(g.a>.5&&(id==0||id==1||id==2||id==22)){ float r=h21(floor(w*37.)),b=position.z,r2=fract(r*57.3+b*.371),kl=vn(w*1.3),k2=vn(w*.31+5.); vec3 gc=id==2?vec3(.060,.088,.030):texelFetch(tMT,ivec2(id,0),0).rgb*mix(vec3(1.),textureLod(tOd,heroUv(vec3(w.x,0.,w.y)),0.).rgb*2.,.8);
   float zakl=id==1?mix(.12,.42,r2*r2)*mix(.6,1.5,k2):id==2?mix(.05,.20,r2)*step(.60,kl):mix(.030,.075,r2)*mix(.65,1.75,kl*kl)*mix(1.,.8+1.1*step(.64,kl),k2);
   h=zakl*smoothstep(Q*.5,Q*.33,ds)*(1.-uSnow*.92); float a=(b*1.257+r*6.283),lk=h*mix(.35,1.05,r2); vec2 dr=vec2(cos(a),sin(a)),sr=vec2(-dr.y,dr.x),wd=uWind*(.010+.010*sin(uTime*2.3+w.x*.8+w.y*.6)+.006*sin(uTime*5.1+r*40.));
   float sir=max(.0024+.0022*r,ds*.00085)*(sel<.66?1.:1.5)*(id==1?1.3:1.); float kv=b>3.5&&fract(r*91.7)<(id==1?.10:.020)*step(uSeason,1.7)*step(.35,k2)?1.:0.; if(kv>.5){ h*=id==1?1.1:1.35; lk*=.3; sir*=1.+position.y*(id==1?3.2:2.6); vL=fract(r*7.7)<.55?1.:2.; }
   vec3 p=vec3(w.x,uG.z+g.g,w.y); p.xz+=dr*(.010+.035*fract(r2*7.7))+sr*position.x*sir+(dr*lk+wd*h*9.)*position.y*position.y; p.y+=h*position.y*(1.-.22*position.y)-.004; vP=p; vG=vec4(gc,position.y); vK=mix(.80,1.22,fract(r2*13.3))*mix(.88,1.14,vn(w*.6)); } }
 gl_Position=h<=.004?vec4(2,2,2,1):projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const SUM = /* glsl */`float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); } float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); } vec2 heroUv(vec3 p){ return (p.xz-uRect.xy)/uRect.zw; }\n`;
const RF = WX + /* glsl */`in vec3 vP; in vec4 vG; in float vK; flat in float vL; void main(){ vec3 V=normalize(uCam-vP); Mat m; vec3 a=seasonG(vG.rgb,vP.xz)*mix(.62,1.42,vG.a)*vK*vec3(1.02,1.,.86); if(vL>.5&&vG.a>.72)a=mix(a,vL<1.5?vec3(.66,.65,.60):vec3(.66,.46,.03),min(1.,pow(4.5/max(distance(uCam,vP),.1),1.5)));      // květ se do dálky zvětšuje, aby neproblikával, a stejnou měrou splývá s trávou
  m.a=a; m.n=normalize(vec3(0,1,0)+V*.12); m.r=.75; m.f0=.04; m.ao=mix(.62,1.,vG.a)*textureLod(tAO,heroUv(vP),0.).r; m.em=vec3(0); m.sh=1.; m.sss=.55; m.so=.08; m.a*=1.-.2*uWet; fin(lit(m,vP,V,vP.y),vP,-.8); }`;

// podíl trávníku a obrubníku v okruhu asi 40 cm, v modrém kanálu obrubník do metru a půl (pás prachu): povrch podle něj zjemní kraje (povrch.js)
const OK1 = /* glsl */`uniform sampler2D t; uniform float d; out vec4 o; void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec3 s=vec3(0.); float w=0.; for(int i=-5;i<=5;i++){ float k=exp(-float(i*i)*.11); vec4 g=texelFetch(t,clamp(p+(d>.5?ivec2(0,i):ivec2(i,0)),ivec2(0),ivec2(${N - 1})),0); if(d<.5){ int id=int(g.r+.5); bool je=g.a>.5; g=vec4(je&&(id==0||id==1||id==2||id==22)?1.:0.,je&&(id==17||id==18)?1.:0.,0.,1.); } vec4 h=texelFetch(t,clamp(p+(d>.5?ivec2(0,i*3):ivec2(i*3,0)),ivec2(0),ivec2(${N - 1})),0); if(d<.5)h.b=h.a>.5&&int(h.r+.5)==17?1.:0.; g.b=h.b; s+=g.rgb*k; w+=k; } o=vec4(s/w,1.); }`;
export class Trava {
  constructor(B) {
    this.B = B; const q = B.q, W = B.world; if (!q.grass) return; this.uG = { value: new THREE.Vector4(1e9, 0, 0, R) };
    this.rt = new THREE.WebGLRenderTarget(N, N, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, generateMipmaps: false });
    this.mm = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { uG: this.uG }, vertexShader: MV, fragmentShader: MF, side: THREE.DoubleSide }); this.sc = new THREE.Scene(); this.sc.matrixWorldAutoUpdate = false; this.kam = new THREE.Camera();
    const g = new THREE.InstancedBufferGeometry(), P = [], I = [], q3 = q.grass > .9; for (let b = 0; b < 5; b++) { const o = P.length / 3; P.push(-1, 0, b, 1, 0, b); if (q3) { P.push(-.72, .5, b, .72, .5, b, -.12, 1, b, .12, 1, b); I.push(o, o + 1, o + 2, o + 2, o + 1, o + 3, o + 2, o + 3, o + 4, o + 4, o + 3, o + 5); } else { P.push(-.16, 1, b, .16, 1, b); I.push(o, o + 1, o + 2, o + 2, o + 1, o + 3); } } g.setIndex(I); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); const n = Math.round(48000 * q.grass), a = new Float32Array(n * 2); for (let i = 0; i < n; i++) { a[i * 2] = (i * .7548776662) % 1; a[i * 2 + 1] = (i * .5698402910) % 1; } g.setAttribute('iG', new THREE.InstancedBufferAttribute(a, 2)); g.instanceCount = n;
    const T = W.pov.T; this.kr = [0, 1].map(() => new THREE.WebGLRenderTarget(N, N, { type: THREE.UnsignedByteType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false })); this.uK = { t: { value: null }, d: { value: 0 } }; this.pK = new Pass(OK1, this.uK); T.uHr.value = this.uG.value; T.tHr.value = this.kr[1].texture;
    this.m = mat(B.U, SUM + RV, RF, { uG: this.uG, tG: { value: this.rt.texture }, tOd: T.tOd, tMT: T.tMT }, { defines: { SHQ: q.shq }, p: { side: THREE.DoubleSide } }); this.e = new THREE.Mesh(g, this.m); this.e.frustumCulled = false; this.e.renderOrder = 6; W.scene.add(this.e); W.pov.onJemna = () => { this.stara = true; };
  }
  update(cam) {
    if (!this.m) return; const P = cam.position, W = this.B.world, r = this.B.r, y = W.hAt(P.x, P.z), on = P.y - y < 24 && (W.inHero(P.x, P.z) || !!W.pov.cells.get(Math.floor(P.x / 128) + ',' + Math.floor(P.z / 128))?.g[0]); this.e.visible = on; if (!on) return; const u = this.uG.value; if (!this.stara && Math.abs(P.x - u.x) < 2.5 && Math.abs(P.z - u.y) < 2.5) return; this.stara = false; u.set(Math.round(P.x), Math.round(P.z), y, R);
    const L = []; for (const c of W.pov.cells.values()) if (c.g[0] && Math.abs(c.cx - P.x) < 64 + R && Math.abs(c.cz - P.z) < 64 + R) L.push(c); const S = this.sc; while (S.children.length) S.remove(S.children[0]); for (const c of L) { const m = c.gm ??= new THREE.Mesh(c.g[0], this.mm); m.geometry = c.g[0]; m.matrixAutoUpdate = false; m.matrix.copy(c.m.matrix); m.matrixWorld.copy(c.m.matrix); m.frustumCulled = false; S.add(m); }
    const o = r.getRenderTarget(), ac = r.autoClear; r.setRenderTarget(this.rt); r.setClearColor(0, 0); r.autoClear = true; r.clear(); r.render(S, this.kam); this.uK.t.value = this.rt.texture; this.uK.d.value = 0; this.pK.render(r, this.kr[0]); this.uK.t.value = this.kr[0].texture; this.uK.d.value = 1; this.pK.render(r, this.kr[1]); r.autoClear = ac; r.setRenderTarget(o);
  }
}
