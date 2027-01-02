// Kaskádové stíny v jednom atlasu; vzdálené kaskády se překreslují jen občas
import * as THREE from 'three';
export class Shadows {
  constructor(r, U, q) {
    this.r = r; this.U = U; this.q = q; const N = this.N = q.shadow; const d = new THREE.DepthTexture(N * 2, N * 2, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter;
    this.rt = new THREE.WebGLRenderTarget(N * 2, N * 2, { depthTexture: d, depthBuffer: true, format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }); this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = true; { const o = r.getRenderTarget(); r.initRenderTarget(this.rt); r.setRenderTarget(this.rt); r.clear(false, true, false); r.setRenderTarget(o); } // hloubka musí existovat i při spuštění v noci, jinak se nevykreslí nic
    this.c = [0, 1, 2].map(i => ({ i, r: q.casc[i], cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), key: '', t: -99, n: 0 })); U.tSh.value = d; U.uShD.value.set(q.casc[0] * .92, q.casc[1] * .9, q.casc[2] * .95, 1 / N); U.uShT.value.set(...q.casc.map(r => 2 * r / N * .9 + .015)); U.uShU.value.set(...q.casc.map(r => 1 / (2 * r))); this.f = 0; this.on = true; this.plni = []; this.F = new THREE.Frustum(); this.PM = new THREE.Matrix4();      // plni = funkce (kaskáda, záběr slunce), které do stínové scény dají jen to, co do kaskády patří
  }
  update(cam, sun, force) {
    const { r, U, N } = this; this.f++; if (sun.y < .012) { U.uShadowOn.value = 0; return 0; } U.uShadowOn.value = 1; const fw = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion), P = cam.position; let drawn = 0; const old = r.getRenderTarget(), ac = r.autoClear; 
    for (const c of this.c) {
      const R = c.r, k = c.i === 2 ? .35 : .62, ctr = P.clone().addScaledVector(fw, R * k); if (c.i === 2) { ctr.y = Math.max(ctr.y, 0); }
      const up = Math.abs(sun.y) > .99 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0), M = new THREE.Matrix4().lookAt(sun, new THREE.Vector3(), up), I = M.clone().invert(), q = ctr.clone().applyMatrix4(I), tx = 2 * R / N, snap = c.i === 2 ? 48 : c.i === 1 ? Math.max(tx, 6 * tx) : tx; q.x = Math.round(q.x / snap) * snap; q.y = Math.round(q.y / snap) * snap; q.z = Math.round(q.z / 20) * 20;
      const key = [q.x, q.y, q.z, (sun.x * (c.i === 2 ? 700 : 2500)) | 0, (sun.y * (c.i === 2 ? 700 : 2500)) | 0].join(); const per = [1, this.q.shEvery[0], this.q.shEvery[1]][c.i]; const age = this.f - c.t; if (!force && c.i > 0 && age < per && (c.key === key || age < per * .5)) continue; if (c.i === 2 && c.key === key && age < 400 && !force) continue; if (!force && drawn > 1 && c.i === 2 && c.key) continue;
      c.key = key; c.t = this.f; drawn++; const D = R + 520, w = q.clone().applyMatrix4(M); c.cam.position.copy(w).addScaledVector(sun, D); c.cam.quaternion.setFromRotationMatrix(M); c.cam.left = -R; c.cam.right = R; c.cam.top = R; c.cam.bottom = -R; c.cam.near = 0; c.cam.far = 2 * D; c.cam.updateProjectionMatrix(); c.cam.updateMatrixWorld(true);
      const x = (c.i === 1 ? N : 0), y = (c.i === 2 ? N : 0); this.rt.viewport.set(x, y, N, N); this.rt.scissor.set(x, y, N, N); this.rt.scissorTest = true; r.setRenderTarget(this.rt); r.autoClear = false; r.clear(false, true, false); this.before?.(c); this.F.setFromProjectionMatrix(this.PM.multiplyMatrices(c.cam.projectionMatrix, c.cam.matrixWorldInverse)); for (const f of this.plni) f(c, this.F); r.render(this.scene, c.cam); U.uShM.value[c.i].set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(c.cam.projectionMatrix).multiply(c.cam.matrixWorldInverse); U.uShB.value.setComponent(c.i, (tx * 1.1 + .02) / (2 * D)); U.uShK.value.setComponent(c.i, 1 / (2 * D));
    }
    this.rt.scissorTest = false; r.autoClear = ac; r.setRenderTarget(old); return drawn;
  }
}
