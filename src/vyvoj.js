// Odkaz na místo (klávesa J) a vývojářský režim (#dev): souřadnice, směr, snímky za sekundu, počty kreslení
const $ = s => document.querySelector(s), z = v => Math.round(v * 10) / 10;
export const odkaz = kam => `#m=${[kam.p.x, kam.p.y, kam.p.z, kam.yaw * 180 / Math.PI, kam.pitch * 180 / Math.PI].map(z).join(',')}`;
/** Místo z adresy (#m=x,y,z,směr,sklon) nebo null. */
export function zOdkazu() {
  const m = /[#&]m=([-\d.,]+)/.exec(location.hash), a = m && m[1].split(',').map(Number);
  return a && a.length >= 5 && a.slice(0, 5).every(Number.isFinite) ? { p: a.slice(0, 3), y: a[3] * Math.PI / 180, i: a[4] * Math.PI / 180 } : null;
}
export function kopiruj(ui, kam) {
  const t = odkaz(kam); ui.msg('Místo ' + t.slice(3), 'Kopírovat', () => ui.msg('Odkaz na místo: ' + t), 6000);
  try { navigator.clipboard.writeText(t).then(() => ui.msg('Odkaz na místo zkopírován: ' + t), () => {}); } catch { /* schránka v rámu nemusí být povolená */ }
}
export const dev = () => /[?#&]dev\b/.test(location.href);
/** Rámeček s čísly pro vývoj; vrací funkci, kterou volá smyčka s počtem snímků za sekundu. */
export function ramecek(app, kam) {
  if (!dev()) return () => {};
  const e = document.createElement('pre'); e.id = 'dev'; e.style.cssText = 'position:fixed;left:10px;top:64px;z-index:9;margin:0;padding:8px 10px;font:12px/1.45 ui-monospace,monospace;color:#fff;background:#000a;border-radius:6px;pointer-events:none'; $('#hud').append(e);
  return fps => { const i = app.r.info.render; e.textContent = `${odkaz(kam)}\nsnímků/s ${Math.round(fps)}  kreslení ${i.calls}  trojúhelníků ${(i.triangles / 1e6).toFixed(2)} M\nkvalita ${app.q.id}  rozlišení ${Math.round((app.scale || 1) * 100)} %`; };
}
