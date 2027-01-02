// Psi: sedm plemen z psi.bin (tools/gen2/psi.py), klipy z psi_pohyb.js, srst a zbarvení v shaderu, obojek nebo postroj a vodítko
import * as THREE from 'three';
import { mat, HGLSL, WX } from './world.js';
import * as A from './assets.js';
import { KLIP, KOSTI, klipy, kdyKlus } from './psi_pohyb.js';
export { KLIP };
const NB = KOSTI.length, SL = 8, SI = NB * 3, cl = (x, a, b) => Math.max(a, Math.min(b, x));
const SK = /* glsl */`in vec4 pos4; in vec4 nao; in vec4 jo; in vec4 we; in vec4 iP; in vec4 iQ; in vec4 iR; uniform sampler2D tB; uniform float uSc;
ivec2 cell(float row,int j){ int r=int(row+.5); return ivec2((r%${SL})*${SI}+j*3,r/${SL}); }
mat4x3 bone(float row,int j){ ivec2 c=cell(row,j); vec4 a=texelFetch(tB,c,0),b=texelFetch(tB,c+ivec2(1,0),0),d=texelFetch(tB,c+ivec2(2,0),0); return mat4x3(a.x,b.x,d.x,a.y,b.y,d.y,a.z,b.z,d.z,a.w,b.w,d.w); }
mat4x3 skin(){ mat4x3 m=mat4x3(0.); for(int i=0;i<NW;i++){ if(we[i]<.004)continue; int j=int(jo[i]+.5); m+=(bone(iQ.x,j)*(1.-iQ.z)+bone(iQ.y,j)*iQ.z)*we[i]; } return m; }
vec3 nat(vec3 p){ float c=cos(iR.x),s=sin(iR.x),a=cos(iP.w),b=sin(iP.w); p=vec3(p.x*c-p.y*s,p.x*s+p.y*c,p.z); return vec3(a*p.x+b*p.z,p.y,-b*p.x+a*p.z); }\n`;
const PV = HGLSL + SK + /* glsl */`out vec3 vP; out vec3 vN; out vec3 vR; out vec3 vW; out float vA; out float vH; flat out float vM; flat out vec4 vS; void main(){
  mat4x3 m=skin(); vR=pos4.xyz*uSc; vec3 p=(m*vec4(vR,1.))*iQ.w; vM=floor(pos4.w*32767.+.5); vA=nao.w; vN=nat(mat3(m)*nao.xyz); vH=p.y; vP=nat(p)+iP.xyz; vS=vec4(iR.yzw,iQ.w);
  vW=vec3(0.); for(int i=0;i<4;i++){ float j=jo[i]; if(j>4.5&&j<5.5||j>8.5&&j<10.5)vW.x+=we[i]; if(j>8.5&&j<10.5)vW.y+=we[i]; if(j>5.5&&j<8.5)vW.z+=we[i]; }
  gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const PF = WX + /* glsl */`in vec3 vP; in vec3 vN; in vec3 vR; in vec3 vW; in float vA; in float vH; flat in float vM; flat in vec4 vS; uniform float uPl,uSrst; uniform vec4 uHl,uHm,uHv,uKr;
const vec3 OBO[8]=vec3[8](vec3(.30,.020,.022),vec3(.022,.022,.024),vec3(.030,.075,.26),vec3(.028,.15,.060),vec3(.46,.16,.018),vec3(.16,.085,.045),vec3(.26,.045,.16),vec3(.020,.17,.19));
float hr(float a,float b,float x){ return smoothstep(a,b,x); }
/* zbarvení podle místa v klidovém postoji: h = místo na hlavě (podél čenichu, nahoru, do strany), n = neklid hranic barev */
vec3 barva(vec3 R,vec3 h,float n,float s){
  float bri=1.-hr(uHv.w+.02,uHv.w+.30,R.y),az=abs(R.z),ucho=vW.y,hl=vW.x,ce=hr(uHm.x+.01,uHm.x+.09,h.x)*hl,zada=hr(.80,.97,R.y)*(1.-hl);
  if(uPl<.5){ if(s<.48){ vec3 c=mix(vec3(.50,.345,.180),vec3(.68,.55,.375),bri*.8); c=mix(c,vec3(.43,.27,.125),ucho*.75+zada*.35); return c*(.92+.16*n); } if(s<.86)return vec3(.0165,.0155,.0155)*(1.+.3*n); return mix(vec3(.078,.036,.018),vec3(.10,.050,.026),bri); }
  if(uPl<1.5){ float sed=hr(-.05,.05,R.y-(.665+.10*(n-.5))-.10*hr(.05,.35,abs(R.x+.05)))*(1.-hl); sed=max(sed,hr(.62,.80,R.y+.12*(n-.5))*hr(uHv.y+.02,uHv.y-.10,R.x)*(1.-hl)); float cr=max(max(sed,ce*hr(.35,.62,n*.4+ce*.6)),max(ucho*.92,vW.z*hr(.30,.62,n*.3+hr(.0,.05,h.y+.4)*.4))); vec3 pal=mix(vec3(.335,.175,.070),vec3(.50,.335,.185),max(bri*.8,hr(.36,.10,R.y))); return mix(pal,vec3(.021,.0185,.017),clamp(cr,0.,1.)); }
  if(uPl<2.5){ if(s<.55)return mix(vec3(.235,.080,.027),vec3(.155,.048,.018),clamp(zada+ucho*.6,0.,1.))*(.9+.2*n); float t=max(ce*hr(.015,.05,az-.01*n),max(hr(.30,.20,R.y+.06*(n-.5)),hr(uHv.y+.12,uHv.y+.22,R.x)*hr(.62,.52,R.y)*(1.-hl))); t=max(t,hl*(1.-hr(.018,.030,distance(vec3(h.xy,az),vec3(uHm.x*1.0,uHm.z+uHv.x*1.9,uHm.y*.52))))); return mix(vec3(.019,.0165,.0155),vec3(.285,.115,.036),t); }
  if(uPl<3.5){ vec3 bi=vec3(.72,.685,.62)*(.94+.08*n),hn=s<.62?vec3(.315,.135,.045):vec3(.026,.021,.018); float lys=hr(.030,.050,az+.022*(n-.5)-.02*hr(.0,.10,h.x-uHm.x)),t=max(ucho,hl*lys*(1.-hr(uHm.x+.06,uHm.x+.12,h.x+.05*(n-.5)))*hr(-.10,-.02,h.x+.04*n)); float k=hr(.02,-.02,distance(R,vec3(uHv.z+.10,.93,.05))-.155-.05*(n-.5)); if(s>.30)t=max(t,k*(1.-hl)); if(s>.55)t=max(t,(1.-hl)*hr(.02,-.02,distance(R,vec3(.06,.86,-.12))-.15-.06*(n-.5))); return mix(bi,hn,t); }
  if(uPl<4.5){ float kt=dot(R.xy-uKr.xy,normalize(uKr.zw-uKr.xy)); float t=hr(.02,.07,kt+.06*(n-.5))*hr(.30,.25,kt+.05*(n-.5))*(1.-hl); t=max(t,hr(.30,.24,R.y+.07*(n-.5)+.13*step(R.x,0.))*(1.-vW.z)); t=max(t,hr(uHv.y+.10,uHv.y+.20,R.x)*hr(.74,.62,R.y)*(1.-hl)); t=max(t,hl*max(ce*hr(.40,.58,n*.35+ce*.5),1.-hr(.013,.028,az+.008*n)));
    t=max(t,vW.z*hr(uHv.z-.20,uHv.z-.26,R.x)); return mix(vec3(.0155,.0150,.0155),vec3(.70,.675,.63),clamp(t,0.,1.)); }
  if(uPl<5.5){ vec3 pl=mix(vec3(.40,.245,.120),vec3(.55,.42,.27),bri); if(s<.42)return mix(pl,vec3(.020,.017,.016),clamp(ce*1.1+hl*hr(.10,.02,abs(h.y-uHm.z))*hr(uHm.x*.6,uHm.x,h.x)*.7+ucho*.5,0.,1.)); float zi=hr(.42,.60,vn(vec2(R.x*17.+R.y*9.,az*7.+R.y*21.))); if(s<.75)return mix(vec3(.030,.021,.016),vec3(.135,.070,.030),zi*.7*(1.-ce)); return mix(vec3(.0165,.0155,.0155),vec3(.68,.65,.60),max(hr(uHv.y+.06,uHv.y+.17,R.x)*hr(.80,.66,R.y)*(1.-hl),hl*(1.-hr(.020,.040,az))*hr(.3,.5,h.x/uHl.w))); }
  if(s<.32)return mix(vec3(.30,.165,.070),vec3(.46,.31,.165),bri)*mix(1.,.45,max(ce*.8,ucho*.6)); if(s<.56)return mix(vec3(.105,.098,.090),vec3(.25,.235,.21),hr(.3,.8,n)*.6+bri*.4); if(s<.80)return mix(vec3(.0175,.0160,.0155),vec3(.235,.105,.038),max(hr(.32,.22,R.y+.06*(n-.5)),ce*hr(.02,.05,az))); return mix(vec3(.66,.62,.545),vec3(.070,.050,.036),max(hr(.45,.60,vn(R.xz*3.1+s*40.+R.y*2.)),max(ucho,hl*hr(.03,.05,az)*(1.-ce)))); }
void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; vec3 N=normalize(vN); N=faceN(N,vP,V); vec3 R=vR; float s=vS.x;
  vec2 q=R.xy-uHl.xy; float ca=cos(uHl.z),sa=sin(uHl.z); vec3 h=vec3(q.x*ca+q.y*sa,-q.x*sa+q.y*ca,R.z);
  /* srst: prameny podél těla, na nohou dolů; v dálce se sleje */ float noha=hr(uHv.w+.10,uHv.w-.04,R.y)*(1.-vW.z),uh=atan(R.z,R.y-.72); vec2 st=mix(vec2(R.x*15.,uh*21.+R.y*7.),vec2(R.y*15.,(R.x+R.z*sign(R.z)*1.3)*58.),noha); st=mix(st,vec2(h.x*22.,uh*17.+h.y*64.),vW.x*.8); float fw=max(fwidth(st.x),fwidth(st.y)); float j1=1.-hr(.25,.8,fw),j2=1.-hr(.10,.32,fw);
  float n1=vn(st*vec2(1.,1.)+s*19.),n2=vn(st*vec2(1.7,3.1)+7.),n3=vn(R.xy*11.+R.z*7.+s*31.); float pr=(n1-.5)*j1*.6+(n2-.5)*j2*.55,dl=.55+uSrst*22.;
  vec3 c=barva(R,h,n3*.6+n1*.4,s); c*=1.+pr*dl*.62; c+=.010*max(pr,0.)*dl;
  Mat m; m.r=mix(.60,.80,min(uSrst*40.,1.)); m.f0=.030; m.sss=.10+uSrst*3.; vec3 vz=normalize(vec3(N.z,0.,-N.x)+1e-4); N=normalize(N+vz*pr*.34*dl+vec3(0.,pr*.20*dl,0.));
  /* víčka, pysky */ vec3 ok=vec3(uHm.x*1.03,uHm.z+uHm.w*.62,uHm.y*.57); float eo=distance(vec3(h.xy,abs(h.z)),ok)/uHl.w; float tm=(1.-hr(.052,.088,eo))*vW.x; float yp=uHm.z-mix(uHm.w,uHv.x,hr(uHm.x,uHl.w,h.x))*.60; tm=max(tm,hr(uHm.x+.02,uHm.x+.07,h.x)*(1.-hr(.010,.026,abs(h.y-yp)/uHl.w))*.8*vW.x); c=mix(c,vec3(.014,.011,.010),tm*.85);
  /* obojek nebo postroj */ float kt=dot(R.xy-uKr.xy,normalize(uKr.zw-uKr.xy)),kl=distance(uKr.xy,uKr.zw),sir=.0125/vS.w,ob=(1.-hr(sir,sir+.006,abs(kt-kl*.60)))*(1.-vW.x)*step(.55,R.y);
  float x1=uHv.y-.17,po=max((1.-hr(sir,sir+.006,abs(R.x-x1)))*step(uHv.w-.12,R.y),(1.-hr(sir,sir+.006,abs(R.y-.74-.35*(R.x-x1))))*step(x1,R.x)*step(R.x,uHv.y+.40)*step(kt,kl*.30))*(1.-vW.x)*(1.-vW.z); ob=mix(ob,po,vS.y); vec3 co=OBO[int(vS.z*7.99)]; c=mix(c,co*(.85+.3*n2),ob); m.r=mix(m.r,.62,ob);
  if(vM>1.5){ c=vec3(.016,.0085,.005); m.r=.09; m.f0=.045; m.sss=0.; N=normalize(vN); } else if(vM>.5){ c=vec3(.0135,.0115,.011)*(1.+.6*n2); m.r=.36; m.f0=.04; m.sss=0.; N=normalize(vN); }
  m.a=c*(1.-.38*uWet*step(vM,.5)); m.r=mix(m.r,.42,uWet*.6*step(vM,.5)); m.n=N; vec2 u=heroUv(vP); m.ao=(inHero(u)?textureLod(tAO,u,0.).r*.8+.2:1.)*vA; m.em=vec3(0.); m.sh=1.; m.so=.03; m.a*=mix(.72,1.,vA);
  vec3 o=lit(m,vP,V,vP.y-vH)+lem(N,V,m.ao)*mix(vec3(1.),m.a*3.,.4)*(.8+uSrst*18.)*step(vM,.5); fin(o,vP,0.); }`;
// vodítko: prověšená páska otočená ke kameře, v dálce nejméně půl bodu široká
const VV = HGLSL + /* glsl */`in vec2 tu; in vec4 iA; in vec4 iB; in vec3 iC; uniform float uPx; out vec3 vP; out vec3 vN; out vec3 vC; out float vK; void main(){ float t=tu.x; vec3 a=iA.xyz,b=iB.xyz,p=mix(a,b,t); p.y-=iA.w*4.*t*(1.-t); vec3 e=b-a; e.y-=iA.w*4.*(1.-2.*t); vec3 V=uCam-p; float d=length(V); vec3 s=normalize(cross(e,V)+1e-6); float w=.0062,mi=.42*d/uPx; vK=min(1.,w/mi); vP=p+s*tu.y*max(w,mi); vN=normalize(cross(s,e)); if(dot(vN,V)<0.)vN=-vN; vC=iC; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const VF = WX + /* glsl */`in vec3 vP; in vec3 vN; in vec3 vC; in float vK; void main(){ vec3 V=normalize(uCam-vP); if(ign(gl_FragCoord.xy)>vK*1.6)discard; Mat m; m.a=vC; m.n=normalize(vN); m.r=.7; m.f0=.035; m.ao=1.; m.em=vec3(0.); m.sh=1.; m.sss=0.; m.so=.02; fin(lit(m,vP,V,vP.y-.6),vP,0.); }`;
export class Psi {
  constructor(B) { this.B = B; }
  async load() {
    const { B } = this, U = B.U, q = B.q, [M, bin] = await Promise.all([A.json('psi.json'), A.bin('psi.bin')]); this.M = M.plemena; let rows = 0;
    for (const p of this.M) { p.K = klipy(p); p.row = []; for (const k of p.K) { p.row.push(rows); rows += k.N; } p.kk = kdyKlus(p.H); }
    const W = SL * SI, H = Math.ceil(rows / SL), T = new Float32Array(W * H * 4), uv = this.uvaz = [new Float32Array(rows * 3), new Float32Array(rows * 3)]; let r = 0;
    for (const p of this.M) {
      const J = p.klouby, xf = J.loket[0] + .012, a = J.krk, b = J.hlava, l = Math.hypot(b[0] - a[0], b[1] - a[1]), u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l], ob = [a[0] + u[0] * l * .6 - u[1] * .11, a[1] + u[1] * l * .6 + u[0] * .11, 0], po = [xf - .17, 1.0, 0];     // kde drží vodítko: obojek, postroj
      for (const k of p.K) for (const M of k.M) { for (let i = 0; i < NB; i++) T.set(M[i], ((r / SL | 0) * W + r % SL * SI + i * 3) * 4); for (const [o, i, v] of [[ob, 4, uv[0]], [po, 2, uv[1]]]) { const m = M[i]; for (let c = 0; c < 3; c++) v[r * 3 + c] = m[c * 4] * o[0] + m[c * 4 + 1] * o[1] + m[c * 4 + 2] * o[2] + m[c * 4 + 3]; } r++; }
      for (const k of p.K) k.M = null;
    }
    const tb = new THREE.DataTexture(T, W, H, THREE.RGBAFormat, THREE.FloatType); tb.needsUpdate = true; const cap = [10, 16, 24];
    this.P = this.M.map((p, i) => {
      const h = p.hlava, J = p.klouby, v4 = (...a) => ({ value: new THREE.Vector4(...a) }), X = { tB: { value: tb }, uSc: { value: p.s }, uPl: { value: i }, uSrst: { value: p.srst }, uHl: v4(J.hlava[0], J.hlava[1], h.a, h.h), uHm: v4(h.lb, h.sw, h.y0, h.v0), uHv: v4(h.v1, J.loket[0] + .012, J.kycel[0] - .115, J.loket[1]), uKr: v4(J.krk[0], J.krk[1], J.hlava[0], J.hlava[1]) };
      const G = p.lod.map(([o, n, ni]) => { const g = {}, I = (a, st, c, of, nr) => new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(a, st), c, of, nr); g.pos4 = I(new Int16Array(bin, o, n * 10), 10, 4, 0, true); g.nao = I(new Int8Array(bin, o, n * 20), 20, 4, 8, true); g.jo = I(new Uint8Array(bin, o, n * 20), 20, 4, 12, false); g.we = I(new Uint8Array(bin, o, n * 20), 20, 4, 16, true); g.position = g.pos4; g.index = new THREE.BufferAttribute(new Uint16Array(bin, o + n * 20, ni), 1); return g; });
      const inst = (g, n, m, sc) => { const b = new THREE.InstancedBufferGeometry(), a = {}; b.index = g.index; for (const k in g) if (k !== 'index') b.setAttribute(k, g[k]); for (const k of ['iP', 'iQ', 'iR']) { a[k] = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); a[k].setUsage(THREE.DynamicDrawUsage); b.setAttribute(k, a[k]); } b.instanceCount = 0; const e = { G: b, a, n: 0, cap: n, m: new THREE.Mesh(b, m) }; e.m.frustumCulled = false; e.m.renderOrder = 3; e.m.visible = false; sc.add(e.m); return e; };
      const L = G.map((g, l) => inst(g, cap[l], mat(U, PV, PF, X, { defines: { SHQ: q.shq, NW: [4, 3, 2][l] } }), B.world.scene));
      const DV = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: X, defines: { NW: 2 }, side: THREE.DoubleSide, vertexShader: 'precision highp float;' + SK + 'void main(){ gl_Position=projectionMatrix*viewMatrix*vec4(nat(skin()*vec4(pos4.xyz*uSc,1.)*iQ.w)+iP.xyz,1.); }', fragmentShader: 'precision highp float; out vec4 o; void main(){ o=vec4(1.); }' });
      return { L, S: inst(G[1], 16, DV, B.sh.scene) };
    });
    // vodítka
    const n = 14, g = new THREE.InstancedBufferGeometry(), t = new Float32Array((n + 1) * 4), ix = []; for (let i = 0; i <= n; i++) { t.set([i / n, -1, i / n, 1], i * 4); if (i < n) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 2, i * 2 + 1, i * 2 + 3); }
    g.setAttribute('tu', new THREE.BufferAttribute(t, 2)); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array((n + 1) * 6), 3)); g.setIndex(ix); const a = {}; for (const [k, c] of [['iA', 4], ['iB', 4], ['iC', 3]]) { a[k] = new THREE.InstancedBufferAttribute(new Float32Array(60 * c), c); a[k].setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a[k]); }
    this.vo = { G: g, a, n: 0, cap: 60, px: { value: 900 } }; this.vo.m = new THREE.Mesh(g, mat(U, VV, VF, { uPx: this.vo.px }, { defines: { SHQ: q.shq }, p: { side: THREE.DoubleSide } })); this.vo.m.frustumCulled = false; this.vo.m.renderOrder = 3; B.world.scene.add(this.vo.m); return this;
  }
  begin(cam) { this.cam = cam.position; for (const p of this.P) { for (const l of p.L) l.n = 0; p.S.n = 0; } this.vo.n = 0; const q = this.B.q.veg; this.d = [9 * q, 34 * q, 210 * Math.max(.6, q)]; this.vo.px.value = (this.B.post?.h || 1080) / (2 * Math.tan(cam.fov * Math.PI / 360)); }
  /** Řádky textury kostí pro psa w: běžný snímek, nebo přechod z předešlého klipu. Vrací [r0, r1, podíl]. */
  radky(w) { const p = this.M[w.b], k = p.K[w.kl], f = ((w.t % 1) + 1) % 1 * k.N, i = Math.floor(f) % k.N, r = p.row[w.kl]; return w.pk > 0 ? [w.pr, r + (i + 1) % k.N, 1 - w.pk] : [r + i, r + (i + 1) % k.N, f - Math.floor(f)]; }
  /** Místo, kde je připnuté vodítko (ve světě). */
  uchyt(w, out) { const [a, b, k] = this.radky(w), u = this.uvaz[w.po ? 1 : 0], s = w.vel, x = (u[a * 3] * (1 - k) + u[b * 3] * k) * s, y = (u[a * 3 + 1] * (1 - k) + u[b * 3 + 1] * k) * s, z = (u[a * 3 + 2] * (1 - k) + u[b * 3 + 2] * k) * s, c = Math.cos(w.sk || 0), e = Math.sin(w.sk || 0), X = x * c - y * e, Y = x * e + y * c, ca = Math.cos(w.a), sa = Math.sin(w.a); out[0] = w.x + ca * X + sa * z; out[1] = w.y + Y; out[2] = w.z - sa * X + ca * z; return out; }
  // w: { b plemeno, x, y, z, a, kl klip, t část klipu, vel výška v kohoutku, sk sklon, s náhodné číslo, po postroj, bo barva }
  add(w, vis = true) {
    const d = Math.hypot(w.x - this.cam.x, w.y - this.cam.y, w.z - this.cam.z); if (d > this.d[2]) return; const [r0, r1, k] = this.radky(w), P = this.P[w.b];
    const put = e => { if (e.n >= e.cap) return false; const o = e.n++ * 4, p = e.a.iP.array, q = e.a.iQ.array, r = e.a.iR.array; p[o] = w.x; p[o + 1] = w.y; p[o + 2] = w.z; p[o + 3] = w.a; q[o] = r0; q[o + 1] = r1; q[o + 2] = k; q[o + 3] = w.vel; r[o] = w.sk || 0; r[o + 1] = w.s; r[o + 2] = w.po ? 1 : 0; r[o + 3] = w.bo; return true; };
    if (d < 45 && vis) this.B.people?.kon?.add(w.x, w.y, w.z, w.a, .44 * w.s, .20 * w.s, .5 * Math.min(1, (45 - d) / 12));
    if (d < 70) put(P.S); if (vis) { const m = j => w.lod <= j ? 1.1 : 1; let l = d < this.d[0] * m(0) ? 0 : d < this.d[1] * m(1) ? 1 : 2; w.lod = l; if (!this.B.vid.kvadr(w.x - 1.2, w.y - .3, w.z - 1.2, w.x + 1.2, w.y + 1.3, w.z + 1.2, P.L[l].G.index.count / 3, 'pes')) return; while (l < 3 && !put(P.L[l])) l++; }
  }
  /** Vodítko z ruky (hx, hy, hz) k obojku: délka l se prověsí, ale ne pod zem. */
  voditko(hx, hy, hz, c, l, zem, col) {
    const e = this.vo; if (e.n >= e.cap || Math.hypot(hx - this.cam.x, hz - this.cam.z) > 90) return; const D = Math.hypot(hx - c[0], hy - c[1], hz - c[2]), i = e.n++; let s = l > D ? Math.sqrt(3 * D * (l - D) / 8) : 0; s = cl(s, .01, Math.max(.01, (hy + c[1]) / 2 - zem - .05));
    e.a.iA.array.set([hx, hy, hz, s], i * 4); e.a.iB.array.set([c[0], c[1], c[2], 0], i * 4); e.a.iC.array.set(col, i * 3);
  }
  stiny(on) { for (const p of this.P) p.S.m.visible = on && p.S.n > 0; }
  end() { const fl = e => { e.G.instanceCount = e.n; e.m.visible = e.n > 0; if (e.n) for (const k in e.a) { const a = e.a[k]; a.clearUpdateRanges(); a.addUpdateRange(0, e.n * a.itemSize); a.needsUpdate = true; } }; for (const p of this.P) { for (const l of p.L) fl(l); fl(p.S); } fl(this.vo); }
}
