// Rovinné zrcadlení: svět se podruhé nakreslí z pohledu převráceného pod hladinu a voda z toho obrázku bere odraz. Zapíná se jen u vody, která je vidět a je blízko.
import * as THREE from 'three';

const N = new THREE.Vector3(0, 1, 0), VC = new THREE.Vector3(), DROBNE = 55;      // od tohoto pořadí kreslení: řídký závoj korun, proutky keřů, zábradlí a pletivo, kapky
export class Zrcadlo {
  /** V = vodní plochy [{ box, y, A }] z voda.js */
  constructor(B, V) {
    this.B = B; this.V = V; this.cam = new THREE.PerspectiveCamera(); this.rovina = new THREE.Plane(); this.k = B.q.zrc; const v = x => ({ value: x }); this.u = { tZr: v(null), uZrM: v(new THREE.Matrix4()), uZr: v(new THREE.Vector4()) }; this.kreslilo = 0; this.PM = new THREE.Matrix4(); this.M4 = new THREE.Matrix4(); this.fr = new THREE.Frustum(); this.w = null;
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true }); this.u.tZr.value = this.rt.texture;
  }
  /** Hladina, která na obraze zabírá nejvíc: velikost proti vzdálenosti, jen v záběru a pod očima. */
  /* Je hladina opravdu vidět, nebo ji kryje terén? Síť paprsků obrazem a pár bodů hladiny, po každém pár kroků výškovým polem; platí, dokud se pohled skoro nehne. */
  videt(w, cam) {
    const P = cam.position, q = cam.quaternion, z = w.z; if (z && Math.hypot(P.x - z.x, P.y - z.y, P.z - z.z) < 1.5 && Math.abs(q.dot(z.q)) > .9995) return z.v; const W = this.B.world, b = w.box;
    const volno = (x, zz) => { if (x < b.min.x || x > b.max.x || zz < b.min.z || zz > b.max.z || W.hAt(x, zz) > w.y + .35) return false; for (let i = 1; i < 30; i++) { const t = i / 30, k = t * t * (3 - 2 * t); if (W.hAt(P.x + (x - P.x) * k, P.z + (zz - P.z) * k) > P.y + (w.y - P.y) * k + .25) return false; } return true; };
    let v = false; for (let j = 0; j < 7 && !v; j++) for (let i = 0; i < 13 && !v; i++) { const d = VC.set(i / 6 - 1, j / 3.5 - 1, .5).unproject(cam).sub(P); if (d.y > -1e-4) continue; const t = (w.y - P.y) / d.y; v = volno(P.x + d.x * t, P.z + d.z * t); }
    for (let i = 0; i < 25 && !v; i++) { const x = b.min.x + (b.max.x - b.min.x) * (i % 5 + .5) / 5, zz = b.min.z + (b.max.z - b.min.z) * ((i / 5 | 0) + .5) / 5; VC.set(x, w.y, zz).project(cam); if (Math.abs(VC.x) < 1 && Math.abs(VC.y) < 1 && VC.z < 1) v = volno(x, zz); }
    w.z = { x: P.x, y: P.y, z: P.z, q: q.clone(), v }; return v;
  }
  vyber(cam, fr) { let n = null, m = .012; const P = cam.position; for (const w of this.V) { if (P.y < w.y + .02) continue; const d = Math.max(w.box.distanceToPoint(P), 2.5), s = Math.min(w.A, 9e4) / (d * d) * Math.min(1, (P.y - w.y) / d * 6 + .15); if (s > m && fr.intersectsBox(w.box) && this.videt(w, cam)) { m = s; n = w; } } return n; }
  /** Před ořezem scény: která hladina se bude zrcadlit a co uvidí kamera převrácená pod ni. Vrací její záběr, nebo null. */
  priprav(cam, fr) {
    const { B, u, cam: c } = this, w = this.w = this.k && B.U.uEfB.value.w > .5 ? this.vyber(cam, fr) : null; u.uZr.value.y = w ? 1 : 0; if (!w) return null;
    // kamera převrácená podle hladiny: obraz je stranově obrácený, proto se čte projekcí bodu hladiny, ne souřadnicí obrazovky
    const y = w.y, P = cam.position, f = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion), h = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion); c.position.set(P.x, 2 * y - P.y, P.z); c.up.set(h.x, -h.y, h.z); c.lookAt(P.x + f.x, 2 * y - P.y - f.y, P.z + f.z); c.near = cam.near; c.far = cam.far; c.updateMatrixWorld(true); c.projectionMatrix.copy(cam.projectionMatrix); c.projectionMatrix.elements[0] /= 1.12; c.projectionMatrix.elements[5] /= 1.12;      // o osminu širší záběr: vlnky ohýbají odraz i za kraj obrazu
    u.uZrM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse); u.uZr.value.x = y;
    this.PM.copy(c.projectionMatrix); return this.fr.setFromProjectionMatrix(this.M4.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse));
  }
  render() {
    const { B, cam: c, w, PM } = this, { r, U, world, sky } = B; if (!w) return; const y = w.y; this.kreslilo++;
    const W = Math.max(4, B.post.w * this.k | 0), H = Math.max(4, B.post.h * this.k | 0); if (this.rt.width !== W || this.rt.height !== H) this.rt.setSize(W, H);
    // šikmá blízká rovina: co je pod hladinou, do odrazu nepatří (Lengyel 2005)
    const R = this.rovina.setFromNormalAndCoplanarPoint(N, new THREE.Vector3(0, y - .03, 0)).applyMatrix4(c.matrixWorldInverse), M = c.projectionMatrix.elements, q = new THREE.Vector4((Math.sign(R.normal.x) + M[8]) / M[0], (Math.sign(R.normal.y) + M[9]) / M[5], -1, (1 + M[10]) / M[14]), a = new THREE.Vector4(R.normal.x, R.normal.y, R.normal.z, R.constant); a.multiplyScalar(2 / a.dot(q)); M[2] = a.x; M[6] = a.y; M[10] = a.z + 1; M[14] = a.w; c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    const uCam = U.uCam.value.clone(), useC = sky.su.useC.value, inv = sky.cu.inv.value.clone(), skryte = [B.voda, B.trava?.e, B.weather?.mesh].filter(o => o?.isObject3D && o.visible); for (const o of world.scene.children) if (o.visible && o.renderOrder >= DROBNE) skryte.push(o); for (const o of skryte) o.visible = false;
    U.uCam.value.copy(c.position); sky.su.useC.value = 0; sky.cu.inv.value.copy(new THREE.Matrix4().makeRotationFromQuaternion(c.quaternion).invert().premultiply(PM)).invert(); const old = r.getRenderTarget(); r.setRenderTarget(this.rt); r.setClearColor(0, 0); r.clear(true, true, false); r.render(world.scene, c); r.setRenderTarget(old);
    for (const o of skryte) o.visible = true; U.uCam.value.copy(uCam); sky.su.useC.value = useC; sky.cu.inv.value.copy(inv);
  }
}
