// Spuštění: nastavení, volba kvality podle grafiky, načítání, hlavní smyčka
import * as THREE from 'three';
import { A as Data } from './spojka.js';
import { zOdkazu, dev } from './vyvoj.js';
import { Panel } from './vid/panel.js';
import { nacti, uloz, vychozi } from './nastaveni.js';
const $ = s => document.querySelector(s);
const mobil = matchMedia('(pointer:coarse)').matches && Math.min(screen.width, screen.height) < 1100;
function kvalita() { // odhad podle názvu grafiky
  let n = ''; try { const g = document.createElement('canvas').getContext('webgl2'), e = g?.getExtension('WEBGL_debug_renderer_info'); n = g ? String(g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER)) : ''; if (!g) return null; g.getExtension('WEBGL_lose_context')?.loseContext(); } catch { return null; } const s = n.toLowerCase();
  if (/swiftshader|llvmpipe|software|basic render/.test(s)) return 'usporna'; if (mobil) return /apple|adreno.*(7[3-9]\d|8\d\d)|xclipse/.test(s) ? 'stredni' : 'usporna'; if (/rtx\s?[2-9]0|rtx [2-9]\d{3}|radeon rx [6-9]\d{3}|rx 7|rx 9|arc.*(a7|b5)|apple m[1-9].*(pro|max|ultra)/.test(s)) return 'vysoka'; if (/gtx|rtx|radeon rx|geforce mx|quadro|radeon pro|apple m|arc|geforce/.test(s)) return 'stredni'; if (/iris|radeon.*graphics|vega|uhd|xe/.test(s)) return /hd graphics (4|5|6)\d\d\b/.test(s) ? 'usporna' : (/iris.*xe|780m|760m|680m|xe/.test(s) ? 'stredni' : 'usporna'); return /intel|mali|powervr|adreno/.test(s) ? 'usporna' : 'stredni'; }
const st = nacti(); let app, ui, kam;
const save = place => { const p = kam?.p; uloz(st, place && app ? { p: [p.x, p.y, p.z], y: kam.yaw, i: kam.pitch, m: kam.mode === 'pesky' ? 'pesky' : 'let', ms: app.env.ms, t: Date.now() } : null); };
const chyba = t => { $('#uvod').classList.add('chyba'); $('#uvod').classList.remove('pryc'); $('#krok').textContent = t; $('#procent').textContent = ''; };
const KR = [[0, 'Stahuji terén a ulice'], [.18, 'Stavím přes 4\u00a0000 domů'], [.42, 'Rozkládám okolí až k Vltavě'], [.64, 'Sázím 97\u00a0tisíc stromů'], [.78, 'Rozjíždím tramvaje a auta'], [.87, 'Vypouštím lidi do ulic'], [.935, 'Připravuji obraz pro tvoji grafiku']];
let stoji = false, odkud = null, bezi = null;
async function go() {
  const q0 = kvalita(); if (!q0) return chyba('Prohlížeč nemá zapnutou 3D grafiku (WebGL 2). Zkus jiný prohlížeč nebo v něm povol hardwarovou akceleraci.'); const q = st.kval || q0; st.kval = q;
  fetch(Data.BASE + 'silueta.txt').then(r => r.text()).then(p => { $('#sil').innerHTML = `<defs><clipPath id="po"><rect x="0" y="-20" width="0" height="140"/></clipPath></defs><path class="p" d="${p}"/><path class="h" clip-path="url(#po)" d="${p} V92 H0Z"/>`; }).catch(() => {});
  let pr = 0, tg = 0; const kr = () => { if (!$('#procent')) return; pr += (tg - pr) * .12; const r = $('#po rect'); r?.setAttribute('width', 1330 * pr); $('#procent').textContent = Math.round(pr * 100) + ' %'; let t = KR[0][1]; for (const [a, n] of KR) if (pr >= a) t = n; if (!$('#uvod').classList.contains('chyba') && $('#krok').textContent !== t) $('#krok').textContent = t; if (pr < .995) requestAnimationFrame(kr); }; requestAnimationFrame(kr);
  Data.st.onprog = s => { tg = Math.max(tg, Math.min(.93, s.done / 82)); }; const { UI } = await import('./ui.js'), { Kamera } = await import('./kamera.js'), { Zvuk } = await import('./zvuk.js'), { ZABERY } = await import('./prohlidka.js'); app = window.__B; app.onProg = Data.st.onprog; app.onPrekl = f => { tg = Math.max(tg, .94 + .055 * f); }; await app.boot({ q }); tg = 1;
  kam = app.kam = new Kamera(app, $('#c')); kam.shots = ZABERY; app.zvuk = new Zvuk(app); app.onThunder = d => app.zvuk.thunder(d); const m = st.misto, e = app.env; delete st.misto; e.set(st.poc in { jasno: 1, polojasno: 1, oblacno: 1, zatazeno: 1, dest: 1, podesti: 1, bourka: 1, mlha: 1, snih: 1 } ? st.poc : 'polojasno', true); e.season = st.obd === 'auto' ? null : +st.obd; const odk = zOdkazu(); if (odk) { kam.p.set(...odk.p); kam.yaw = odk.y; kam.pitch = odk.i; } else if (m && Date.now() - m.t < 36e5) { e.ms = m.ms; } else { const y = new Date().getFullYear(); e.setLocal(y, 5, 18, 17.45); } e.jump = true; app.autoRozl = mobil ? .8 : 1; app.scale = st.rozl / 100;
  $('#hud').hidden = false; ui = app.ui = new UI(app, st, save); if (odk) kam.set(odk.p[1] < app.world.hAt(odk.p[0], odk.p[2]) + 4 ? 'pesky' : 'let'); else if (odkud) naMisto(odkud); else if (m && Date.now() - m.t < 36e5) { kam.p.set(...m.p); kam.yaw = m.y; kam.pitch = m.i; kam.set(m.m); } else { kam.p.set(640, 200, 330); kam.set(location.hash === '#let' ? 'let' : 'film'); kam.update(.001); }
  for (let i = 0; i < 3; i++) app.frame(.016, .016); let last = performance.now(), ac = 0, n = 0, fps = 0, cd = 2, low = 0; app.mereni = new Panel(app, kam); app.mereni.zapni(st.mer || dev()); app.skipFade = false; $('#uvod').classList.add('pryc'); setTimeout(() => $('#uvod')?.remove(), 1300); setTimeout(() => kam.mode === 'film' && ui.msg(document.body.classList.contains('dotyk') ? 'Dotykem převezmeš řízení.' : 'Prohlídka běží sama. Kliknutím nebo klávesou převezmeš řízení.', null, null, 6000), 4200); if (window.__TEST) { app.ui = ui; return; }
  let hid = false; // ovladač grafiky může kreslení zrušit (dlouhý snímek, uspání): uložit místo a nabídnout nové načtení
  app.r.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); hid = true; save(true); ui.msg('Grafická karta přerušila kreslení.', 'Načíst znovu', () => location.reload(), 6e5); });
  document.addEventListener('visibilitychange', () => { hid = document.hidden; last = performance.now(); if (hid) app.zvuk.ctx?.suspend(); else app.zvuk.ctx?.resume(); });
  setInterval(() => { if (!document.hidden && kam.mode !== 'film') save(true); }, 6000); addEventListener('pagehide', () => { if (kam.mode !== 'film') save(true); });
  const loop = now => { requestAnimationFrame(loop); if (hid || stoji) { last = now; return; } const raw = Math.min(.25, (now - last) / 1000), dt = Math.min(.1, raw); last = now; ac += raw; n++; cd -= raw; app.step(dt);
    if (ac > .8) { fps = n / ac; const ms = ac / n * 1000; ac = 0; n = 0; if (st.dyn && !app.meri && cd < 0 && !app.world.loading) { const mx = st.rozl / 100, mn = Math.min(mx, .5); let s = app.scale; if (ms > 25 && s > mn) { s = Math.max(mn, s * (ms > 40 ? .78 : .88)); low = 0; } else if (ms < 14.2 && s < mx) s = Math.min(mx, s * 1.08); else if (ms > 42 && s <= mn + .01 && ++low === 6 && app.q.id !== 'usporna') { const D = ['usporna', 'stredni', 'vysoka', 'ultra'], lo = D[D.indexOf(app.q.id) - 1]; ui.msg('Obraz se trhá i v nízkém rozlišení.', `Přepnout na kvalitu ${app.KVALITA[lo].name}`, () => ui.pick('kval', lo), 14000); } if (Math.abs(s - app.scale) > .01) { app.scale = s; app.size(); cd = 1.6; } } } ui.update(dt, fps); ui.mapa.tick(now); app.zvuk.update(dt, st.pauza); }; requestAnimationFrame(loop);
}
export const krok = dt => { const v = st.pauza ? 0 : dt * st.rych; app.env.ms += v * 1000; app.autosim = false; app.mereni?.zacni(); app.simulate(dt, v); app.trasa?.(); kam.update(dt); app.frame(dt, v); app.mereni?.konec(); if (app.chciFoto) { const f = app.chciFoto; app.chciFoto = null; app.r.domElement.toBlob(b => b && f(b), 'image/jpeg', .93); } };
// místo z technické mapy: ke vchodu nebo do volna vedle něj, pěšky; z větší výšky letem se stejným záběrem
function naMisto(o) {
  const w = app.world, az = o.az ?? 0; if ((o.roz ?? 0) > 260) { const d = o.roz * .83, e = Math.min(o.sk ?? .6, 1.1), c = Math.cos(e) * d; kam.set('let'); kam.p.set(o.x + Math.sin(az) * c, w.hAt(o.x, o.z) + Math.sin(e) * d, o.z + Math.cos(az) * c); kam.yaw = Math.atan2(Math.cos(az), -Math.sin(az)); kam.pitch = -e; return; }
  const p = kam.free(...w.dovnitr(o.x + (o.uhel === undefined ? 0 : Math.sin(o.uhel) * 9), o.z + (o.uhel === undefined ? 0 : Math.cos(o.uhel) * 9))); if (kam.mode === 'pesky') kam.goto(p[0], p[1], 1.7); else kam.set('pesky', { misto: p }); kam.yaw = Math.hypot(o.x - p[0], o.z - p[1]) > 1.5 ? Math.atan2(p[1] - o.z, o.x - p[0]) : Math.atan2(Math.cos(az), -Math.sin(az)); kam.pitch = .04;
}
// místo pro technickou mapu: kam se v procházce dívám
function zMista() {
  const p = kam.p, h = Math.max(1.6, p.y - app.world.hAt(p.x, p.z)), az = Math.atan2(-Math.cos(kam.yaw), Math.sin(kam.yaw)), d = kam.mode === 'pesky' ? 12 : Math.min(900, h / Math.tan(Math.min(1.4, Math.max(.12, -kam.pitch)))); return { x: p.x + Math.cos(kam.yaw) * d, z: p.z - Math.sin(kam.yaw) * d, roz: Math.min(1500, Math.max(70, Math.hypot(h, d) * 1.2)), az, sk: Math.min(1.2, Math.max(.45, -kam.pitch)) };
}
const wait = () => new Promise((ok, zle) => { const f = () => { if (!window.__B) return setTimeout(f, 20); window.__B.step = krok; window.__B.stav = st; window.__B.vychozi = vychozi(); go().then(ok, e => { console.error(e); chyba('Načtení se nepovedlo. Zkus stránku obnovit. (' + String(e.message || e).slice(0, 120) + ')'); zle(e); }); }; f(); });

// --- dva režimy: technická mapa a procházka; přepnutí zachová místo a druhý režim stojí
let S = null, panel = null;
export async function prochazka(o) {
  $('#rozcesti').hidden = true; if ($('#vykres')) { if (S) S.zivo = false; $('#vykres').hidden = true; } document.body.classList.remove('vykres'); odkud = o ?? null; stoji = false;
  if (!bezi) { $('#uvod').hidden = false; bezi = wait().then(() => { app.doVykresu = () => struktura(zMista()); }, () => {}); return bezi; } await bezi; if (o) naMisto(o); app.zvuk?.ctx?.resume?.();
}
export async function struktura(o) {
  $('#rozcesti').hidden = true; stoji = true; document.body.classList.add('vykres'); document.exitPointerLock?.(); app?.zvuk?.ctx?.suspend?.(); if (S) { $('#vykres').hidden = false; S.zivo = true; if (o) S.kam.leť(o); S.velikost(); S.smycka(); return S; }
  const el = document.createElement('div'); el.id = 'vykres'; el.innerHTML = '<canvas tabindex="0" aria-label="Technická 3D mapa Barrandova"></canvas><div class="ovl"></div>'; document.body.append(el); const [{ Struktura }, { Panel }] = await Promise.all([import('./struktura/hlavni.js'), import('./struktura/panel.js')]);
  try {
    S = window.__S = new Struktura(el.querySelector('canvas')); const KR = { teren: 'Rýsuji terén', mapa: 'Rýsuji parcely a ulice', domy: 'Rýsuji domy, patra a okna', stavby: 'Rýsuji mosty, koleje a stanice', popisky: 'Popisuji ulice, parcely a domy', znaky: 'Zakresluji stromy a sítě', hotovo: '' };
    await S.nacti(k => { if (S.kam && S.T && !panel) { panel = new Panel(S, el.querySelector('.ovl'), { prochazka }); if (o) { Object.assign(S.kam.c, o); S.kam.skoc(); } if (!$('#vykres').hidden) S.smycka(); } panel?.stav(KR[k]); }); panel.pocty(); addEventListener('resize', () => S.velikost()); S.ready = true; S.el.focus({ preventScroll: true });
  } catch (e) { console.error(e); el.querySelector('.ovl').innerHTML = `<p class="stav">Technickou mapu se nepovedlo načíst. Zkus stránku obnovit. (${String(e.message || e).slice(0, 120)})</p>`; }
  return S;
}
{ const h = location.hash; if (/^#struktura/.test(h)) { $('#uvod').hidden = true; struktura(); } else if (h.length > 1 || location.search.length > 1 || window.__TEST) prochazka(); else { $('#uvod').hidden = true; const r = $('#rozcesti'); r.hidden = false; r.addEventListener('click', e => { const b = e.target.closest('[data-rezim]'); if (b) (b.dataset.rezim === 'struktura' ? struktura : prochazka)(); }); } }
