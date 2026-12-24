// Rovinné zrcadlení: svět se podruhé nakreslí z pohledu převráceného pod hladinu a voda z toho obrázku bere odraz. Zapíná se jen u vody, která je vidět a je blízko.
import * as THREE from 'three';

const N = new THREE.Vector3(0, 1, 0);
export class Zrcadlo {
  /** V = vodní plochy [{ box, y, A }] z voda.js */
  constructor(B, V) {
    this.B = B; this.V = V; this.cam = new THREE.PerspectiveCamera(); this.rovina = new THREE.Plane(); this.k = B.q.zrc; const v = x => ({ value: x }); this.u = { tZr: v(null), uZrM: v(new THREE.Matrix4()), uZr: v(new THREE.Vector4()) }; this.kreslilo = 0;
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true }); this.u.tZr.value = this.rt.texture;
  }
  /** Hladina, která na obraze zabírá nejvíc: velikost proti vzdálenosti, jen v záběru a pod očima. */
  vyber(cam, fr) { let n = null, m = .012; const P = cam.position; for (const w of this.V) { if (P.y < w.y + .02) continue; const d = Math.max(w.box.distanceToPoint(P), 2.5), s = Math.min(w.A, 9e4) / (d * d) * Math.min(1, (P.y - w.y) / d * 6 + .15); if (s > m && fr.intersectsBox(w.box)) { m = s; n = w; } } return n; }
  render(cam, fr) {
    const { B, u, cam: c } = this, { r, U, world, sky } = B, w = this.k && U.uEfB.value.w > .5 ? this.vyber(cam, fr) : null; u.uZr.value.y = w ? 1 : 0; if (!w) return; this.kreslilo++;
    const W = Math.max(4, B.post.w * this.k | 0), H = Math.max(4, B.post.h * this.k | 0); if (this.rt.width !== W || this.rt.height !== H) this.rt.setSize(W, H);
    // kamera převrácená podle hladiny: obraz je stranově obrácený, proto se čte projekcí bodu hladiny, ne souřadnicí obrazovky
    const y = w.y, P = cam.position, f = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion), h = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion); c.position.set(P.x, 2 * y - P.y, P.z); c.up.set(h.x, -h.y, h.z); c.lookAt(P.x + f.x, 2 * y - P.y - f.y, P.z + f.z); c.near = cam.near; c.far = cam.far; c.updateMatrixWorld(true); c.projectionMatrix.copy(cam.projectionMatrix); c.projectionMatrix.elements[0] /= 1.12; c.projectionMatrix.elements[5] /= 1.12;      // o osminu širší záběr: vlnky ohýbají odraz i za kraj obrazu
    u.uZrM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse); u.uZr.value.x = y;
    const PM = c.projectionMatrix.clone();
    // šikmá blízká rovina: co je pod hladinou, do odrazu nepatří (Lengyel 2005)
    const R = this.rovina.setFromNormalAndCoplanarPoint(N, new THREE.Vector3(0, y - .03, 0)).applyMatrix4(c.matrixWorldInverse), M = c.projectionMatrix.elements, q = new THREE.Vector4((Math.sign(R.normal.x) + M[8]) / M[0], (Math.sign(R.normal.y) + M[9]) / M[5], -1, (1 + M[10]) / M[14]), a = new THREE.Vector4(R.normal.x, R.normal.y, R.normal.z, R.constant); a.multiplyScalar(2 / a.dot(q)); M[2] = a.x; M[6] = a.y; M[10] = a.z + 1; M[14] = a.w; c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    const uCam = U.uCam.value.clone(), useC = sky.su.useC.value, inv = sky.cu.inv.value.clone(), skryte = [B.voda, B.trava?.e, B.weather?.mesh].filter(o => o?.isObject3D && o.visible); for (const o of skryte) o.visible = false;
    U.uCam.value.copy(c.position); sky.su.useC.value = 0; sky.cu.inv.value.copy(new THREE.Matrix4().makeRotationFromQuaternion(c.quaternion).invert().premultiply(PM)).invert(); const old = r.getRenderTarget(); r.setRenderTarget(this.rt); r.setClearColor(0, 0); r.clear(true, true, false); r.render(world.scene, c); r.setRenderTarget(old);
    for (const o of skryte) o.visible = true; U.uCam.value.copy(uCam); sky.su.useC.value = useC; sky.cu.inv.value.copy(inv);
  }
}
