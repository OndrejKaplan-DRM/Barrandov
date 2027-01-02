// Odjezdy ze zastávky podle jízdního řádu a závěsné odjezdové tabule s hodinami, které je ukazují přímo na nástupišti
import * as THREE from 'three';
import { mat } from './spolecne.js';
import { DEN } from './trams.js';

/** Nejbližší odjezdy: [za kolik sekund, linka, cíl, 1 = autobus]; smer 'A' nebo 'B' vybere jen tramvaje z jednoho nástupiště. */
export function odjezdy(B, nm, n = 3, smer = null) {
  const l = B.env.local(),
    t = l.h * 3600,
    O = [],
    T = B.trams,
    J = B.traffic.J;
  for (const tr of T.day[DEN(l)].tr) {
    if (smer && tr.p !== smer) continue;
    const P = T.P[tr.p],
      i = P.names.indexOf(nm);
    if (i < 0 || i === P.names.length - 1) continue;
    const d = tr.t0 + tr.o[i] - t;
    if (d > -5 && d < 5400) O.push([d, tr.l, T.T.cile[tr.h], 0]);
  }
  if (!smer)
    for (const b of J.jr[DEN(l)]) {
      const p = J.trasy[b[1]],
        i = p.n.indexOf(nm);
      if (i < 0 || i === p.n.length - 1) continue;
      const d = b[2] + b[3][i] - t;
      if (d > -5 && d < 5400) O.push([d, b[0], J.cile[b[4]], 1]);
    }
  return O.sort((a, b) => a[0] - b[0]).slice(0, n);
}

const W = 768,
  H = 136,
  JANTAR = '#ffb23c';
function hodiny(g, x, h) {
  const r = H * 0.44,
    y = H / 2,
    ruka = (a, d, w) => {
      g.lineWidth = w;
      g.beginPath();
      g.moveTo(x - Math.sin(a) * d * 0.18, y + Math.cos(a) * d * 0.18);
      g.lineTo(x + Math.sin(a) * d, y - Math.cos(a) * d);
      g.stroke();
    };
  g.fillStyle = '#e4eaee';
  g.beginPath();
  g.arc(x, y, r, 0, 7);
  g.fill();
  g.strokeStyle = '#15171a';
  g.lineCap = 'butt';
  for (let i = 0; i < 12; i++) {
    const a = (i * Math.PI) / 6,
      s = Math.sin(a),
      c = Math.cos(a),
      q = i % 3 ? 0.82 : 0.72;
    g.lineWidth = i % 3 ? 3 : 6;
    g.beginPath();
    g.moveTo(x + s * r * q, y - c * r * q);
    g.lineTo(x + s * r * 0.94, y - c * r * 0.94);
    g.stroke();
  }
  ruka(((h % 12) / 12) * 2 * Math.PI, r * 0.52, 8);
  ruka((h % 1) * 2 * Math.PI, r * 0.8, 5);
}
export class Odjezdy {
  constructor(B, L) {
    this.B = B;
    this.L = L || [];
    this.t = 0;
    this.klic = '';
    if (!this.L.length) return;
    const c = (this.c = document.createElement('canvas'));
    c.width = W;
    c.height = H * 2 * this.L.length;
    this.g = c.getContext('2d');
    const T = (this.T = new THREE.CanvasTexture(c));
    T.minFilter = THREE.LinearMipmapLinearFilter;
    T.anisotropy = 4;
    T.flipY = false;
    const p = [],
      n = [],
      u = [],
      I = [],
      R = this.L.length * 2;
    this.L.forEach((q, i) =>
      [-1, 1].forEach((s, j) => {
        const N = [Math.sin(q.a) * s, Math.cos(q.a) * s],
          X = [N[1], -N[0]],
          o = p.length / 3,
          r = i * 2 + (s < 0 === q.strana > 0 ? 0 : 1); // řádek 0 má hodiny vlevo; patří vždy na stranu ke koleji
        for (const [a, b] of [
          [0, 0],
          [1, 0],
          [1, 1],
          [0, 1]
        ]) {
          p.push(q.p[0] + X[0] * (a - 0.5) * q.w + N[0] * q.d, q.p[1] + (b - 0.5) * q.h, q.p[2] + X[1] * (a - 0.5) * q.w + N[1] * q.d);
          n.push(N[0], 0, N[1]);
          u.push(a, (r + 1 - b) / R);
        }
        I.push(o, o + 1, o + 2, o, o + 2, o + 3);
      })
    );
    const G = new THREE.BufferGeometry();
    G.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    G.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
    G.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2));
    G.setIndex(I);
    const m = mat(
      B.U,
      'out vec3 vP,vN; out vec2 vU; void main(){ vP=position; vN=normal; vU=uv; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
      /* glsl */ `in vec3 vP,vN; in vec2 vU; uniform sampler2D tC; void main(){ vec3 V=normalize(uCam-vP); vec3 a=texture(tC,vU).rgb; a*=a; float led=step(.02,a.r-a.b)*a.r; /* jantarové znaky svítí, ciferník je jen bílý */ Mat m; m.a=mix(a*.8,vec3(.02),step(.01,led)); m.n=vN; m.r=.35; m.f0=.04; m.ao=1.; m.em=vec3(1.,.42,.06)*led*max(.55,.10*uExp)*1.5+step(led,.01)*a*.012*uExp*uLampK; m.sh=1.; m.sss=0.; m.so=0.; fin(lit(m,vP,V,vP.y-3.),vP,0.); }`,
      { tC: { value: T } },
      { defines: { SHQ: B.q.shq } }
    );
    this.m = new THREE.Mesh(G, m);
    this.m.frustumCulled = false;
    this.m.renderOrder = 6;
    this.m.visible = false;
    B.world.scene.add(this.m);
  }
  update(P, dt) {
    if (!this.L.length) return;
    this.t -= dt;
    if (this.t > 0 && !this.B.env.jump) return;
    this.t = 0.5;
    const d = Math.min(...this.L.map(q => Math.hypot(q.p[0] - P.x, q.p[2] - P.z)));
    this.m.visible = d < 140;
    if (d > 90) return;
    const h = this.B.env.local().h,
      R = this.L.map(q =>
        odjezdy(this.B, q.t, 3, q.strana > 0 ? 'A' : 'B').map(([s, l, c]) => [
          String(l),
          c,
          s < 30 ? 'jede' : s < 3600 ? Math.round(s / 60) + ' min' : ''
        ])
      ),
      k = JSON.stringify([Math.floor(h * 60), R]);
    if (k === this.klic) return;
    this.klic = k;
    const g = this.g;
    g.fillStyle = '#060708';
    g.fillRect(0, 0, W, this.c.height);
    g.textBaseline = 'middle';
    R.forEach((r, i) => {
      for (const j of [0, 1]) {
        g.save();
        g.translate(0, (i * 2 + j) * H);
        hodiny(g, j ? W - H / 2 : H / 2, h);
        const x = j ? 14 : H + 18,
          w = W - H - 32;
        g.fillStyle = JANTAR;
        g.font = '700 34px "Barlow Semi Condensed",Arial,sans-serif';
        r.forEach(([l, c, s], q) => {
          const y = 25 + q * 43;
          g.textAlign = 'left';
          g.fillText(l, x, y);
          g.fillText(c, x + 62, y, w - 190);
          g.textAlign = 'right';
          g.fillText(s, x + w, y);
        });
        if (!r.length) {
          g.textAlign = 'left';
          g.fillText('Provoz začíná ráno', x, 68);
        }
        g.restore();
      }
    });
    this.T.needsUpdate = true;
  }
}
