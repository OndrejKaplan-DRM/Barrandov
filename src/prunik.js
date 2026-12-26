// Průnik dvou útvarů v půdorysu metodou dělicích os: obdélník { x, z, a, l, w } nebo kruh { x, z, r }
const { hypot, sin, cos, abs, min } = Math;
const osy = q => q.l ? [[q.l / 2, cos(q.a), -sin(q.a)], [q.w / 2, sin(q.a), cos(q.a)]] : null;
const promit = (q, ux, uz) => { const p = osy(q); return p ? abs(p[0][0] * (p[0][1] * ux + p[0][2] * uz)) + abs(p[1][0] * (p[1][1] * ux + p[1][2] * uz)) : q.r; };
/** Hloubka průniku [m], 0 = nedotýkají se. */
export function prunik(a, b) {
  const dx = b.x - a.x, dz = b.z - a.z, d = hypot(dx, dz), L = [...(osy(a) || []), ...(osy(b) || [])].map(p => [p[1], p[2]]); if (!a.l || !b.l) L.push(d > 1e-3 ? [dx / d, dz / d] : [1, 0]);
  let m = 1e9; for (const [ux, uz] of L) { const p = promit(a, ux, uz) + promit(b, ux, uz) - abs(dx * ux + dz * uz); if (p <= 0) return 0; m = min(m, p); } return m;
}
