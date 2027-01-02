// Barrandov – vstupní bod: sestavení scény, smyčka, úrovně kvality
import * as THREE from 'three';
import { Sky, Pass } from './sky.js';
import { Env, POCASI } from './env.js';
import { World } from './world.js';
import { Shadows } from './shadow.js';
import { Post } from './post.js';
import { Objem } from './objem.js';
import { Veg } from './veg.js';
import { Trava } from './trava.js';
import { Interier } from './interier.js';
import { Props } from './props.js';
import { vchody } from './vchody.js';
import { znacky } from './znacky.js';
import { tabule } from './tabule.js';
import { semafory } from './semafory.js';
import { Odjezdy } from './odjezdy.js';
import { Fleet } from './vehicles.js';
import { Parked } from './parked.js'; import { srovnej } from './srovnani.js';
import { People } from './people.js';
import { Psi } from './psi.js';
import { Kocarky } from './kocarky.js';
import { vyskySite } from './vyskysite.js';
import { parter } from './parter.js';
import { Skaly } from './skaly.js';
import { Sut } from './sut.js';
import { Venceni } from './venceni.js';
import { Trams } from './trams.js';
import { Vlaky } from './vlaky.js';
import { Traffic } from './traffic.js';
import { Walkers } from './walkers.js';
import { Weather } from './pocasi.js';
import { voda } from './voda.js';
import { Viditelnost } from './vid/viditelnost.js';
import { Pevne } from './vid/pevne.js';
import { Kolize } from './kolize.js';
import { Svetla } from './svetla.js';
import { Prach } from './prach.js';
import { Srazky } from './srazky.js';
import { zivot } from './zivot.js';
import { sumTabulka } from './glsl.js';
import { uroven } from './spolecne.js';
import * as A from './assets.js';
const $ = s => document.querySelector(s);
export const KVALITA = {
  usporna: { name: 'Úsporná', lite: 1, tex: .5, aniso: 2, near: 60, dalka: 450, par: 1, shadow: 1024, casc: [42, 170, 900], shEvery: [4, 60], shStav: 45, shq: 1, clouds: 0, msaa: 0, ao: 0, ssr: 0, ringFine: false, dpr: .85, veg: .45, people: 120, cars: 60, grass: 0, objem: 0, zrc: 0 },
  stredni: { name: 'Střední', tex: 1, aniso: 4, near: 170, dalka: 1000, par: 2, shadow: 1536, casc: [45, 190, 1100], shEvery: [2, 30], shq: 1, clouds: 1, msaa: 2, ao: 1, ssr: 0, ringFine: true, dpr: 1, veg: .75, people: 260, cars: 110, grass: .5, objem: 10, zrc: .35 },
  vysoka: { name: 'Vysoká', tex: 1, aniso: 8, near: 260, dalka: 1900, par: 3, shadow: 2048, casc: [45, 200, 1200], shEvery: [1, 16], shq: 2, clouds: 2, msaa: 4, ao: 1, ssr: 1, ringFine: true, dpr: 1.25, veg: 1, people: 420, cars: 160, grass: 1, objem: 18, zrc: .5 },
  ultra: { name: 'Ultra', tex: 1, aniso: 16, near: 380, dalka: 3000, par: 4, shadow: 3072, casc: [50, 230, 1400], shEvery: [1, 8], shq: 2, clouds: 2, msaa: 4, ao: 2, ssr: 1, ringFine: true, dpr: 1.75, veg: 1.35, people: 640, cars: 220, grass: 1.6, objem: 28, zrc: .75 },
};
const app = window.__B = { ready: false, KVALITA, THREE };
async function boot(opt = {}) {
  const canvas = $('#c'), r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false }); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.info.autoReset = false; r.shadowMap.enabled = false;
  const qn = opt.q || new URLSearchParams(location.search).get('q') || 'stredni', q = { ...KVALITA[qn], id: qn }; Object.assign(q, opt.qx || {}); uroven.lite = !!q.lite;
  const v = x => ({ value: x }), U = { uTime: v(0), uExp: v(1), uSkyK: v(1), uNight: v(0), uFogD: v(1e-4), uFogH: v(.0016), uFogY: v(20), uWet: v(0), uPud: v(0), uSnow: v(0), uSeason: v(1), uLampK: v(0), uShadowOn: v(0), uCloudSh: v(0), uHour: v(12), uVyp: v(720), uFlash: v(0), uAmbK: v(1), uBat: v(new THREE.Vector4()), uMlz: v(new THREE.Vector4(0, -88, 5, 0)), uSvN: v(0), uSvA: v(Array.from({ length: 6 }, () => new THREE.Vector4())), uSvB: v(Array.from({ length: 6 }, () => new THREE.Vector4())), uSun: v(new THREE.Vector3(0, 1, 0)), uSunTrue: v(new THREE.Vector3(0, 1, 0)), uSunCol: v(new THREE.Vector3()), uFogCol: v(new THREE.Vector3()), uCam: v(new THREE.Vector3()), uLampA: v(new THREE.Vector3(1, .60, .27)), uLampB: v(new THREE.Vector3(1, .86, .68)), uWind: v(new THREE.Vector2()), uCloudOff: v(new THREE.Vector2(2300, 900)), tSky: v(null), tAmb: v(null), tLamp: v(null), tAO: v(null), tH: v(null), tCov: v(null), tVN: v(null), uRect: v(new THREE.Vector4()), tSh: v(null), uShM: v([new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4()]), uShD: v(new THREE.Vector4()), uShB: v(new THREE.Vector3()), uShT: v(new THREE.Vector3()), uShK: v(new THREE.Vector3()), uShU: v(new THREE.Vector3()), uEfA: v(new THREE.Vector4(1, 1, 1, 1)), uEfB: v(new THREE.Vector4(1, 1, 1, 1)), uTuA: v([0, 1, 2, 3, 4, 5].map(() => new THREE.Vector4(1e6, 1e6, 1e6 + 1, 1e6))), uTuB: v([0, 1, 2, 3, 4, 5].map(() => new THREE.Vector4())), uTuC: v([0, 1, 2, 3, 4, 5].map(() => new THREE.Vector4(6, 7, 2, 0))), uTuN: v(0), uLit: v(.4) };
  const s3 = await A.initWorkers(r, Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 2) - 1))); if (!s3 && q.tex === 1) q.tex = .5;
  const cam = new THREE.PerspectiveCamera(58, 1, .3, 30000); cam.position.set(-120, 95, 190); cam.lookAt(80, 10, -120);
  const sky = new Sky(r, U, q); U.tSky.value = sky.rtS.texture; U.tAmb.value = sky.rtA.texture; U.tCov.value = sky.rtC.texture; const env = new Env(U), world = new World(U, q, r), sh = new Shadows(r, U, q), post = new Post(r, q); post.objem = q.objem ? new Objem(r, U, q, post.z) : null; const lt = new THREE.DataTexture(new Uint8Array(8), 2, 2, THREE.RGFormat); lt.needsUpdate = true; U.tLamp.value = lt; { const t = U.tVN.value = new THREE.DataTexture(sumTabulka(), 512, 512, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; }
  Object.assign(app, { r, q, U, cam, sky, env, world, sh, post, A }); A.st.onprog = app.onProg || null;
  // zkušební režim: jen země a domy, bez předmětů, zeleně a provozu
  app.lehky = () => { const nic = new Proxy(() => nic, { get: (t, k) => k === Symbol.toPrimitive ? () => 0 : k === 'then' ? undefined : nic, apply: () => nic }); for (const k of ['props', 'veg', 'fleet', 'parked', 'people', 'psi', 'kocarky', 'venceni', 'trams', 'vlaky', 'traffic', 'walkers', 'weather', 'vchody']) app[k] = nic; };
  // shadery se překládají souběžně na pozadí už během stahování, první snímek pak na ně nečeká (ve Windows by to byly desítky sekund)
  const zname = new Set(), prekl = (...Z) => { const L = [], d = o => { const m = o.material; if (m && !Array.isArray(m) && !zname.has(m)) { zname.add(m); L.push(o); } }; for (const z of Z) z.traverse(d); if (!L.length) return; const g = new THREE.Group(); g.traverse = f => L.forEach(f); g.traverseVisible = () => {}; r.compile(g, cam); };
  const prelozeno = async () => { if (!r.extensions.has('KHR_parallel_shader_compile')) return; for (const t = performance.now(); ;) { const P = r.info.programs, k = P.filter(p => p.isReady()).length; app.onPrekl?.(k / Math.max(1, P.length)); if (k >= P.length || performance.now() - t > 150000) return; await new Promise(q => setTimeout(q, 25)); } };
  prekl(...Pass.vse); const vid = app.vid = world.vid = new Viditelnost(q); await world.load(); await vid.load(world.ob); world.scene.add(sky.mesh); prekl(world.scene);
  const dm = app.depthMat = new THREE.ShaderMaterial({ vertexShader: 'void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position.xyz,1.);}', fragmentShader: 'void main(){gl_FragColor=vec4(1.);}', side: THREE.DoubleSide }); world.domy.stiny(sh, app.domyD = dm.clone()); world.balkony.stiny(sh); world.stavby.stiny(sh);
  const jen = opt.jen || new URLSearchParams(location.search).get('jen'); if (jen === 'svet') app.lehky(); else { app.pevne = new Pevne(app); app.kolize = await new Kolize().load(); app.props = await new Props(app).load(); app.skaly = await new Skaly(app).load(); app.sut = new Sut(app); app.veg = await new Veg(app).load(); app.kolize.kruhy(app.veg.T.map(t => ({ x: t.x, z: t.z, r: .10 + t.h * .016 })), 'strom'); app.fleet = new Fleet(app, ...await Promise.all([A.json('auta2.json'), A.bin('auta2.bin')])); app.parked = await new Parked(app).load(); app.people = await new People(app).load(); app.psi = await new Psi(app).load(); app.kocarky = new Kocarky(app); app.venceni = new Venceni(app); app.trams = new Trams(app); app.vlaky = await new Vlaky(app).load(); app.traffic = await new Traffic(app).load(); app.hustota = await A.json('hustota.json').catch(() => null); app.walkers = new Walkers(app).load(); app.srazky = new Srazky(app); app.svetla = new Svetla(app); app.prach = q.objem ? new Prach(app) : null; app.weather = new Weather(app); app.voda = await voda(app); app.vchody = await vchody(app); app.parter = await parter(app); app.znacky = znacky(app); app.tabule = tabule(app); app.zivot = await zivot(app); app.semafory = semafory(app); app.odjezdy = new Odjezdy(app, world.stavby.odjezdy); app.srovnano = srovnej(app); app.vysky = vyskySite(app, app.walkers); env.onFlash = d => { if (Math.random() < .55) app.weather.strike(d); app.onThunder?.(d); }; } app.trava = new Trava(app); app.interier = new Interier(app); await app.after?.(app);
  sh.before = c => { for (const k of ['fleet', 'people', 'psi', 'kocarky']) app[k]?.stiny?.(c.i < 2); }; const size = () => { const w = innerWidth, h = innerHeight, d = Math.min(q.dpr, devicePixelRatio || 1) * (app.scale || 1); r.setPixelRatio(d); r.setSize(w, h, false); const W = Math.max(2, Math.floor(w * d)), H = Math.max(2, Math.floor(h * d)); post.setSize(W, H); sky.setSize(W, H); U.uVyp.value = H; cam.aspect = w / h; cam.updateProjectionMatrix(); }; app.size = size; size(); addEventListener('resize', size);
  const fr = new THREE.Frustum(), pm = new THREE.Matrix4();
  // zrychlený čas: provoz i chodci se počítají po krátkých krocích, takže se zrychlí se vším ostatním; na co nezbude čas snímku, to se přeskočí
  app.simulate = (dt, vdt) => {
    const { trams, traffic, walkers } = app; trams.update(vdt); app.vlaky.update(vdt);
    if (vdt <= .1) { traffic.update(vdt, vdt); walkers.update(vdt, vdt); app.rychle = 1; }
    else {
      const h = vdt > .5 ? .2 : .1, celk = Math.min(vdt, 12), lim = q.id === 'usporna' ? 7 : 11, t0 = performance.now(); let z = celk - h, n = 0;
      traffic.update(h, h); walkers.update(h, h);
      while (z > 1e-3) { const e = Math.min(h, z); traffic.step(e); walkers.step(e); walkers.stops(e); z -= e; if ((++n & 1) === 0 && performance.now() - t0 > lim) break; }
      app.rychle = (celk - Math.max(0, z)) / vdt;
    }
    app.semafory?.update(); app.odjezdy?.update(cam.position, dt); app.parter?.update?.(U.uHour.value); app.srazky?.krok(dt, vdt); app.svetla?.update(cam); app.prach?.update(cam, U.uVyp.value);
  };
  app.frame = (dt, vdt = dt) => {
    post.skok = env.jump; app.pre?.(dt, vdt); const g = Math.max(cam.position.y - world.hAt(cam.position.x, cam.position.z), .5); cam.near = Math.max(.12, Math.min(4, g * .06)); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true); U.uCam.value.copy(cam.position); if (env.jump && (Math.abs(env.ms - (app.msP ?? 0)) > 6e5 || env.name !== app.jmP)) sky.reset = 2; app.msP = env.ms; app.jmP = env.name; env.update(dt, vdt, cam); sky.update(env.skyIn, cam); world.update(cam); if (app.autosim !== false) app.simulate(dt, vdt); app.weather.update(dt, vdt); app.mid?.(dt, vdt); r.info.reset(); const ck = app.zmraz || cam; /* zmrazený záběr z ladicího panelu: vybírá se podle něj, kreslí se odjinud */ fr.setFromProjectionMatrix(pm.multiplyMatrices(ck.projectionMatrix, ck.matrixWorldInverse)); app.frustum = fr; vid.zacni(ck, fr, post.h, app.zrcadlo?.priprav(cam, fr)); world.cull(fr, ck.position); app.pevne?.cull(vid, ck.position); app.skaly.update(cam.position); app.skaly.cull(); app.sut.update(cam.position); app.veg.update(ck); app.trava.update(ck); app.props.update(ck, dt); app.zivot?.update(ck, dt); app.fleet.begin(ck); app.parked.draw(app.fleet, fr, q.id === 'usporna' ? 260 : 700); app.people.begin(ck); app.psi.begin?.(ck); app.kocarky.begin?.(ck); app.fleet.uIn.value = env.lamps(); app.interier?.konec?.(); app.trams.draw(app.fleet); app.vlaky.draw(app.fleet); app.traffic.draw(app.fleet); app.walkers.draw(app.people); app.venceni?.draw(app.psi, app.kocarky); app.kam?.telo(app.people, vdt); app.cars?.(dt, vdt); app.fleet.end(); app.people.end(); app.psi.end?.(); app.kocarky.end?.(); app.cull?.(fr); sh.update(ck, U.uSun.value, app.forceSh); sky.cu.sunC.value.fromArray(env.cloudSun); if (q.clouds) sky.clouds(cam, env.skyIn); else { sky.invOnly(cam); sky.su.useC.value = 0; }
    const S = sky.su; S.sunD.value.set(...env.sunTrue).multiplyScalar(env.exp * Math.pow(1 - env.w.over, 3) * 900 / 20); S.moonC.value = env.A.moon.y > -.01 ? env.exp * .0011 * (1 - env.w.over) : 0; S.star.value = env.exp * 9e-5 * Math.max(0, 1 - Math.max(0, (env.A.sun.y + .14) / .10)) * (1 - env.w.over) * (env.night); const l = env.A.lst, la = 50.03 * Math.PI / 180; S.eqm.value.set(-Math.sin(l), Math.cos(l) * Math.cos(la), Math.cos(l) * Math.sin(la), Math.cos(l), Math.sin(l) * Math.cos(la), Math.sin(l) * Math.sin(la), 0, Math.sin(la), -Math.cos(la));
    r.autoClear = false; app.zrcadlo?.render(); r.setRenderTarget(post.main); r.setClearColor(0, 0); r.clear(true, true, false); { const i = r.info.render, c = i.calls, t = i.triangles; r.render(world.scene, cam); vid.konec(i.calls - c, i.triangles - t); } post.objem?.nastav(env, U.uTime.value); const C = post.uC; C.time.value = U.uTime.value; C.night.value = post.noc = env.night; C.aeO.value = 1 - .45 * env.night;      /* otevření clony ve tmě: v noci méně než ve dne, ať zůstane noc */ post.vlh = Math.min(1, env.w.rain * 1.5 + env.w.snow + (env.w.fogH > .005 ? 1 : 0)); if (C.ssr) C.ssr.value = q.ssr ? Math.max(env.wet, 0) * (1 - env.snowC) : 0; app.prePost?.(); post.render(cam, null);
  };
  app.skip = (sec, d = .1) => { for (let i = 0; i < sec / d; i++) { env.ms += d * 1000; app.trams.update(d); app.vlaky.update(d); app.traffic.update(d, d); app.walkers.update(d, d); app.srazky?.krok(d, d); } };
  prekl(world.scene, sh.scene, ...Pass.vse, ...[]); await prelozeno(); app.ready = true; document.body.classList.add('ready'); return app;
}
app.boot = boot; if (!window.__NOBOOT) boot().then(() => { if (window.__TEST) return; let t = performance.now(); r_(); function r_() { const n = performance.now(), dt = Math.min(.1, (n - t) / 1000); t = n; app.frame(dt); requestAnimationFrame(r_); } }).catch(e => { console.error(e); $('#err') && ($('#err').textContent = String(e)); });
