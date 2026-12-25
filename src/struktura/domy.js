// Technická mapa: domy. Plochy zakrývají, co je za nimi; hrany, podlahy pater, okna a balkony se rozepisují z tabulek stěn
import * as THREE from 'three';
import { BLOK, NX, X0, Y0, Z0, soucet } from './data.js';
import { BARVA, HL, OKRAJ, Sberac, sitBloku } from './cary.js';

const VP = HL + BARVA + /* glsl */`in vec3 position; in float ad; uniform vec3 uBlk; uniform vec4 uRozl; out vec3 vP; flat out float vI;
void main(){ vP=position*.02+uBlk; vI=ad; gl_Position=uVP*vec4(vP,1.); }`;
// bílá plocha s jemným tónem podle natočení; průhlednost dává posuvník Rentgen
const FP = HL + /* glsl */`in vec3 vP; flat in float vI; out vec4 o; void main(){ vec3 N=normalize(cross(dFdx(vP),dFdy(vP))); if(dot(N,uKam-vP)<0.)N=-N; float t=N.y>.35?1.:.935+.055*dot(N,normalize(vec3(-.55,.2,-.80))); if(uVyb>=0.&&abs(vI-uVyb)<.5)t+=.0; vec3 c=uPap*t; if(uVyb>=0.&&abs(vI-uVyb)<.5)c=mix(c,vec3(1.,.93,.92),.75); o=vec4(c,1.-uRtg*.93); }`;
const FI = HL + /* glsl */`in vec3 vP; flat in float vI; out vec4 o; void main(){ float i=floor(vI+.5); o=vec4(mod(i,256.)/255.,floor(i/256.)/255.,1.,1.); }`;

// obdélník na stěně: okno, lodžie, zábradlí balkonu; rámeček stálé tloušťky, dělení křídel zblízka
const VO = HL + BARVA + /* glsl */`in vec3 position; in vec4 ra; in vec4 rb; uniform vec3 uBlk; out vec2 vQ; flat out vec4 vR; out vec4 vC;
void main(){ gl_Position=vec4(2.,2.,2.,1.); vQ=vec2(0.); vR=vec4(0.); vC=vec4(0.); int q=int(rb.z+.5),l=q&255,j=(q>>8)&3,dr=q>>10; vec4 S=texelFetch(tVr,ivec2(l,0),0); if(S.x<.5||float(j)>uJist)return; float an=ra.w*1e-4-3.2,w=rb.x*.01,h=rb.y*.01; vec2 ex=vec2(cos(an),sin(an)); vec3 P=ra.xyz*.01+uBlk; vec2 k=vec2(position.x-.5,position.y*.5+.5); P.xz+=ex*k.x*w; P.y+=k.y*h; vec2 n=vec2(-ex.y,ex.x); P.xz+=n*.03;
 float D=distance(P,uKam),mpp=D*uK,dal=texelFetch(tVr,ivec2(l,1),0).a,al=1.-smoothstep(dal*.7,dal,mpp); if(mpp>dal*1.02)return; vec4 C=uVP*vec4(P,1.); float po=min(.06+D*.0012*uPred,D*.3); vec4 Q=uVP*vec4(P+(uKam-P)*(po/D),1.); C.z=Q.z/Q.w*C.w; gl_Position=C; vQ=k*vec2(w,h)+vec2(w*.5,0.); vR=vec4(w,h,float(dr),S.y*uDpr*clamp(pow(.12/mpp,.25),.7,1.5)); vC=vec4(inkoust(l,j,rb.w,D),al); }`;
const FO = HL + /* glsl */`in vec2 vQ; flat in vec4 vR; in vec4 vC; out vec4 o; float cr(float d,float e,float w){ return clamp(w*.5+.5-abs(d)/e,0.,1.); }
void main(){ vec2 e=max(fwidth(vQ),vec2(1e-5)); float w=vR.w,dr=vR.z; vec2 a=min(vQ,vR.xy-vQ); float k=max(clamp(w+.5-a.x/e.x,0.,1.),clamp(w+.5-a.y/e.y,0.,1.)); float bl=smoothstep(5.,14.,vR.x/e.x);
 if(dr<.5||dr>2.5&&dr<3.5){ float n=floor(vR.x/.95+.35); if(n>1.){ float f=vR.x/n,c=abs(fract(vQ.x/f+.5)-.5)*f; k=max(k,cr(c,e.x,w*.75)*bl*.75); } if(vR.x>1.2&&vR.y>1.8)k=max(k,cr(vQ.y-.9,e.y,w*.6)*bl*.5); }
 else if(dr<1.5){ k=max(k,cr(vQ.y-1.1,e.y,w)*smoothstep(3.,8.,vR.y/e.y)); float c=abs(fract((vQ.x+vQ.y)/.5)-.5)*.5; k=max(k,step(1.1,vQ.y)*cr(c,length(e),w*.45)*.4*smoothstep(3.,7.,.5/length(e))); }
 else if(dr>5.5){ float c=abs(fract((vQ.x-vQ.y)/.35)-.5)*.35; k=max(k,cr(c,length(e),w*.5)*.45*smoothstep(3.,7.,.35/length(e))); }
 float pl=dr>6.5?1.:0.; k*=vC.a; if(pl<.5&&k<.01)discard; o=mix(vec4(vC.rgb,k),vec4(mix(uPap,vC.rgb,k),vC.a*(1.-uRtg*.93)),pl); }`;

export class Domy {
  constructor(U, V, sc, B, idv) {
    this.U = U; this.V = V; this.sc = sc; this.B = B; this.id = idv; this.site = []; this.data = B;
    for (const k of ['vx', 'vy', 'vz', 'vd', 'wx', 'wz', 'wy', 'wd', 'wg', 'bx', 'bz', 'by', 'hd', 'sd']) soucet(B[k]);
    this.MP = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VP, fragmentShader: FP, uniforms: { ...U, uBlk: { value: new THREE.Vector3() } }, side: THREE.DoubleSide });
    this.MI = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VP, fragmentShader: FI, uniforms: { ...U, uBlk: { value: new THREE.Vector3() } }, side: THREE.DoubleSide });
    this.MO = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VO, fragmentShader: FO, uniforms: { ...U, uBlk: { value: new THREE.Vector3() } }, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    this.MB = this.MO.clone(); this.MB.uniforms = { ...U, uBlk: { value: new THREE.Vector3() } }; this.MB.depthWrite = true;
    this.plochy();
  }
  plochy() {
    const B = this.B; let v = 0, t = 0; const T = B.ti; this.pl = [];
    for (const [i, k, nv, nt] of B.u.bloky) {
      const p = new Uint16Array(nv * 4), d = new Uint16Array(nv); let y0 = 65535, y1 = 0; for (let q = 0; q < nv; q++) { p[q * 4] = B.vx[v + q]; const y = p[q * 4 + 1] = B.vy[v + q]; p[q * 4 + 2] = B.vz[v + q]; d[q] = B.vd[v + q]; if (y < y0) y0 = y; if (y > y1) y1 = y; }
      const I = new (nv > 65535 ? Uint32Array : Uint16Array)(nt * 3); let a = 0; for (let q = 0; q < nt; q++) { a = (a + T[t + q]) >>> 0; I[q * 3] = a; I[q * 3 + 1] = (a + T[t + nt + q]) >>> 0; I[q * 3 + 2] = (a + T[t + nt * 2 + q]) >>> 0; }
      v += nv; t += nt * 3; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 4)); g.setAttribute('ad', new THREE.BufferAttribute(d, 1)); g.setIndex(new THREE.BufferAttribute(I, 1));
      const m = sitBloku(g, this.MP, { i, k, y0: Y0 + y0 * .02, y1: Y0 + y1 * .02 }, 1e9, 1); this.sc.add(m); this.site.push(m); this.pl.push(m);
    } B.vx = B.vy = B.vz = B.vd = B.ti = null;
  }
  hrany() {
    const B = this.B, { id, V } = this, S = new Sberac(), S2 = new Sberac(), un = (p, q, d, S, l) => { const n = d.length, k = .02; for (let m = 0; m < 3; m++) soucet(p, m * n, n); for (let i = 0; i < n; i++) { const x = X0 + p[i] * k, y = Y0 + p[n + i] * k, z = Z0 + p[n * 2 + i] * k; S.usecka(x, y, z, x + q[i] * k, y + q[n + i] * k, z + q[n * 2 + i] * k, l, 0, d[i]); } };
    un(B.hp, B.hq, B.hd, S, id.get('dobr')); un(B.sp, B.sq, B.sd, S2, id.get('dstr'));
    // paty stěn na terénu
    { const n = B.z.length / 4, z = B.z, l = id.get('dobr'); for (let m = 0; m < 4; m++) soucet(z, m * n, n); for (let i = 0; i < n; i++) { const a = X0 + z[i] * .1, b = Z0 + z[n + i] * .1, c = X0 + z[n * 2 + i] * .1, d = Z0 + z[n * 3 + i] * .1; const m = Math.max(1, Math.ceil(Math.hypot(c - a, d - b) / 6)); for (let q = 0; q < m; q++) { const f = q / m, g = (q + 1) / m, xa = a + (c - a) * f, za = b + (d - b) * f, xb = a + (c - a) * g, zb = b + (d - b) * g; S.usecka(xa, V.at(xa, za) + .03, za, xb, V.at(xb, zb) + .03, zb, l, 0, 65535); } } }
    this.site.push(...S.hotovo(this.sc, this.MD, this.dal('dobr'), 6), ...S2.hotovo(this.sc, this.MD, this.dal('dstr'), 6)); B.hp = B.hq = B.hd = B.sp = B.sq = B.sd = B.z = null;
  }
  /** Podlahy pater jako čáry na stěnách, okna a lodžie jako obdélníky. */
  patra() {
    const B = this.B, id = this.id, S = new Sberac(), n = B.wn.length, lp = id.get('dpat'), lo = id.get('dokn'), lb = id.get('dbal'), O = new Array(NX * 11), O2 = new Array(NX * 11); let o = 0; this.sten = n;
    for (let i = 0; i < n; i++) {
      const x = X0 + B.wx[i] * .02, z = Z0 + B.wz[i] * .02, y1 = Y0 + B.wy[i] * .01, a = B.wa[i] * 1e-4, c = Math.cos(a), s = Math.sin(a), W = B.ww[i] * .01, p0 = B.wp0[i] * .01, P = B.wp[i] * .001, nk = B.wn[i], g = Y0 + B.wg[i] * .01, d = B.wd[i], j = B.wj[i];
      if (W > .5) for (let k = 0; k < nk; k++) { const y = y1 - p0 - k * P; if (y < g + .2) break; if (p0 + k * P > .5) S.usecka(x, y, z, x + c * W, y, z + s * W, lp, j === 2 ? 1 : 2, d); }
      for (let q = 0; q < B.wo[i]; q++, o++) {
        const u0 = B.ox0[o] * .01, u1 = B.ox1[o] * .01, m = (B.on[o] * 65536 + B.om[o]) >>> 0, dr = B.ot[o], w = u1 - u0, v = B.ov[o] * .01, xm = x + c * (u0 + u1) / 2, zm = z + s * (u0 + u1) / 2;
        for (let k = 0; k < 32; k++) if (m >>> k & 1) { const y = y1 - p0 - B.op[o] * .01 - k * P + B.oy[o] * .01; this.obd(O, xm, y, zm, a, w, v, dr === 1 ? lb : lo, dr === 1 ? 2 : j, dr, d); }
      }
    }
    // vysazené balkony: čelo a boky zábradlí, deska
    const L = B.bx.length; for (let i = 0; i < L; i++) { const h = B.bh[i] * .01; if (h < .05) continue; const x = X0 + B.bx[i] * .02, z = Z0 + B.bz[i] * .02, y = Y0 + B.by[i] * .01, f = B.ba[i] * 1e-4, w = B.bw[i] * .01, nx = Math.sin(f), nz = Math.cos(f), a = Math.atan2(-nx, nz), ex = Math.cos(a), ez = Math.sin(a); this.obd(O2, x + nx * h, y - .18, z + nz * h, a, w, 1.28, lb, 2, 7, 65535); for (const t of [-1, 1]) this.obd(O2, x + ex * w / 2 * t + nx * h / 2, y - .18, z + ez * w / 2 * t + nz * h / 2, a + Math.PI / 2 * -t, h, 1.28, lb, 2, 7, 65535); }
    this.site.push(...S.hotovo(this.sc, this.MD, this.dal('dpat'), 6)); this.oken = 0;
    for (const [q, mat, por] of [...O2.filter(Boolean).map(q => [q, this.MB, 4]), ...O.filter(Boolean).map(q => [q, this.MO, 5])]) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 0, 1, 0, 1, 1, 0]), 3)); g.setIndex([0, 1, 2, 2, 1, 3]); const ib = new THREE.InstancedInterleavedBuffer(q.d.slice(0, q.n), 8, 1); g.setAttribute('ra', new THREE.InterleavedBufferAttribute(ib, 4, 0)); g.setAttribute('rb', new THREE.InterleavedBufferAttribute(ib, 4, 4)); g.instanceCount = q.n / 8; this.oken += q.n / 8; ib.onUpload(function () { this.array = null; }); const m = sitBloku(g, mat, q, Math.max(this.dal('dokn'), this.dal('dbal')), por); this.sc.add(m); this.site.push(m); }
    for (const k of ['ox0', 'ox1', 'oy', 'ov', 'ot', 'op', 'om', 'on', 'oc']) B[k] = null;
  }
  obd(O, x, y, z, a, w, h, l, j, dr, d) {
    const i = Math.floor((x - X0) / BLOK), k = Math.floor((z - Z0) / BLOK); if (i < 0 || k < 0 || i >= NX || k >= 11) return; const n = k * NX + i, B = O[n] ??= { d: new Uint16Array(8192), n: 0, y0: 1e9, y1: -1e9, i, k }; if (B.n + 8 > B.d.length) { const e = new Uint16Array(B.d.length * 2); e.set(B.d); B.d = e; }
    while (a > 3.2) a -= 6.283185; while (a < -3.2) a += 6.283185; const D = B.d; let m = B.n; D[m++] = (x - X0 - i * BLOK + OKRAJ) * 100 + .5; D[m++] = (y - Y0) * 100 + .5; D[m++] = (z - Z0 - k * BLOK + OKRAJ) * 100 + .5; D[m++] = (a + 3.2) * 1e4 + .5; D[m++] = w * 100 + .5; D[m++] = h * 100 + .5; D[m++] = l | j << 8 | dr << 10; D[m++] = d; B.n = m; if (y < B.y0) B.y0 = y; if (y + h > B.y1) B.y1 = y + h;
  }
  dal(k) { return this.vr.sez[this.id.get(k)].dal; }
  rentgen(r) { const t = r > .004; if (this.MP.transparent !== t) { this.MP.transparent = t; this.MP.depthWrite = !t; this.MP.needsUpdate = true; this.MO.needsUpdate = true; } }
}
