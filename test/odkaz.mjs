// Zkouška odkazu na místo: adresa #m=x,y,z,směr,sklon postaví chodce přesně tam, klávesa J ten odkaz zase vyrobí, #dev otevře panel měření s čísly.
// node odkaz.mjs [kvalita]
import { open } from './h.mjs';
const M = [-263.4, 0, 61.2, 75, -6], q = process.argv[2] || 'usporna', naz = [], zk = (jm, ok, d = '') => { naz.push(ok); console.log(ok ? '✓' : '✗ CHYBA', jm, d); };
const o = await open({ w: 900, h: 560, page: 'index.html', q, iarg: M, init: M => { history.replaceState(null, '', location.pathname + location.search + '#dev&m=' + M.join(',')); window.requestAnimationFrame = f => { window.__dal = f; return 1; }; }, cekej: () => window.__B?.ready && window.__dal });
const krok = n => o.pg.evaluate(n => { const B = window.__B, R = B.r, r = R.render; R.render = () => {}; let t = performance.now(); for (let i = 0; i < n; i++) { t += 16; const f = window.__dal; window.__dal = null; f && f(t); } R.render = r; }, n);
await krok(70);                                         // panel měření se obnovuje po 0,25 s
const a = await o.pg.evaluate(() => { const K = window.__B.kam; return [K.p.x, K.p.y, K.p.z, K.yaw * 57.2958, K.pitch * 57.2958]; });
zk('odkaz postaví chodce na místo', Math.hypot(a[0] - M[0], a[2] - M[2]) < 1.5, a.map(v => v.toFixed(1)).join(' '));
zk('směr a sklon pohledu', Math.abs(((a[3] - M[3]) % 360 + 540) % 360 - 180) < 1 && Math.abs(a[4] - M[4]) < 1);
zk('#dev otevře panel měření', await o.pg.evaluate(() => { const e = document.querySelector('#mereni'); return !!e && !e.hidden && /draw_calls +\d/.test(e.textContent); }));
await o.pg.evaluate(() => { for (const t of ['keydown', 'keyup']) document.dispatchEvent(new KeyboardEvent(t, { code: 'KeyJ', key: 'j', bubbles: true })); });
await krok(2); const zpr = await o.pg.evaluate(() => document.body.innerText);
zk('klávesa J vyrobí odkaz', new RegExp(`${M[0]},.*,${M[2]}`).test(zpr) || /Místo -?\d/.test(zpr) || /zkopírován/.test(zpr), (/(Místo|Odkaz na místo)[^\n]*/.exec(zpr) || [''])[0]);
const er = [...new Set(o.errs)]; zk('bez chyb v konzoli', !er.length, er.slice(0, 3).join('\n').slice(0, 800));
console.log(naz.filter(x => x).length + ' / ' + naz.length); await o.close(); process.exit(naz.every(x => x) ? 0 : 1);
