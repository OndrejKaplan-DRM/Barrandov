// Odkaz na místo (klávesa J) a vývojářský režim (#dev)
const z = v => Math.round(v * 10) / 10;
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
/** Vývojářský režim: adresa s #dev zapne panel měření (vid/panel.js). */
export const dev = () => /[?#&]dev\b/.test(location.href);
