// Ladicí pohled: obaly toho, co se v tomhle snímku kreslí (zeleně), co odpadlo zakrytím (červeně), a obrys zmrazeného záběru (žlutě). Jedno kreslení, čáry po instancích.
import * as THREE from 'three';
const MAX = 12000,
  H = [0, 1, 1, 3, 3, 2, 2, 0, 4, 5, 5, 7, 7, 6, 6, 4, 0, 4, 1, 5, 2, 6, 3, 7];
export class Ramecky {
  constructor(scena) {
    const g = (this.g = new THREE.InstancedBufferGeometry()),
      u = H.flatMap(i => [i & 1, (i >> 1) & 1, (i >> 2) & 1]);
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(u), 3));
    for (const [k, n] of [
      ['iA', 4],
      ['iB', 3]
    ]) {
      const a = (this[k] = new THREE.InstancedBufferAttribute(new Float32Array(MAX * n), n));
      a.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute(k, a);
    }
    g.instanceCount = 0;
    const mat = (vs, fs) =>
      new THREE.ShaderMaterial({
        glslVersion: THREE.GLSL3,
        transparent: true,
        depthTest: false,
        depthWrite: false,
        vertexShader: vs,
        fragmentShader: 'precision highp float; layout(location=0) out vec4 o; ' + fs
      });
    this.m = new THREE.LineSegments(
      g,
      mat(
        'in vec4 iA; in vec3 iB; flat out float d; void main(){ d=iA.w; gl_Position=projectionMatrix*viewMatrix*vec4(mix(iA.xyz,iB,position),1.); }',
        'flat in float d; void main(){ o=d<.5?vec4(.05,.9,.25,.55):vec4(1.,.10,.06,.30); }'
      )
    );
    this.z = new THREE.LineSegments(
      new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(24 * 3), 3)),
      mat('void main(){ gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }', 'void main(){ o=vec4(1.,.75,.05,1.); }')
    );
    for (const m of [this.m, this.z]) {
      m.frustumCulled = false;
      m.renderOrder = 95;
      m.visible = false;
      scena.add(m);
    }
    this.n = 0;
    this.pres = 0;
    this.zap = false;
  }
  zacni() {
    this.n = 0;
    this.pres = 0;
  }
  /** druh 0 = kreslí se, 1 = zakryté. Nad limit se rámečky zahazují a panel to řekne. */
  pridej(x0, y0, z0, x1, y1, z1, druh) {
    if (this.n >= MAX) {
      this.pres++;
      return;
    }
    const i = this.n++,
      a = this.iA.array,
      b = this.iB.array;
    a[i * 4] = x0;
    a[i * 4 + 1] = y0;
    a[i * 4 + 2] = z0;
    a[i * 4 + 3] = druh;
    b[i * 3] = x1;
    b[i * 3 + 1] = y1;
    b[i * 3 + 2] = z1;
  }
  konec() {
    this.g.instanceCount = this.n;
    this.m.visible = this.zap && this.n > 0;
    if (this.m.visible)
      for (const [q, k] of [
        [this.iA, 4],
        [this.iB, 3]
      ]) {
        q.clearUpdateRanges();
        q.addUpdateRange(0, this.n * k);
        q.needsUpdate = true;
      }
  }
  /** Obrys záběru zmrazené kamery do vzdálenosti `dal` metrů. */
  zaber(cam, dal = 260) {
    this.z.visible = !!cam;
    if (!cam) return;
    const ty = Math.tan((cam.fov * Math.PI) / 360),
      tx = ty * cam.aspect,
      v = new THREE.Vector3(),
      a = this.z.geometry.attributes.position;
    H.forEach((i, q) => {
      const d = (i >> 2) & 1 ? dal : 1;
      v.set((i & 1 ? 1 : -1) * tx * d, ((i >> 1) & 1 ? 1 : -1) * ty * d, -d).applyMatrix4(cam.matrixWorld);
      a.setXYZ(q, v.x, v.y, v.z);
    });
    a.needsUpdate = true;
  }
}
