// Technická mapa: ovládání výkresu. Vrstvy s ukázkou čáry, jistota jako filtr, pohledy, Rentgen, Pod povrch, razítko s měřítkem a souřadnicemi, karta vybraného místa
import { POHLEDY } from './kamera.js';
import { kartaDomu, kartaParcely } from './karta.js';
import { zdrojeHtml } from './zdroje.js';
import { Nastroje } from './nastroje.js';
import { Hledani } from './hledani.js';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), tis = n => Math.round(n).toString().replace(/\B(?=(\d{3})+$)/g, '\u00a0');
export const TONY = ['#0d1114', '#4b5258', '#868c91', '#b3b8bb'], JISTOTA = ['změřeno nebo z úřední evidence', 'dopočítáno z měření', 'přečteno z fotek a snímků', 'odhad podle zvyklostí'];
const ZDR = { dmr: 'výškopis ČÚZK', dtm: 'technická mapa Prahy', ruian: 'katastr a RÚIAN', pid: 'jízdní řády PID', orto: 'letecký snímek 5 cm', bud3d: '3D model Prahy', panoramax: 'uliční a letecké snímky', odhad: 'můj odhad', mosty: '3D model a technická mapa', osm: 'OpenStreetMap', jtsk: 'přepočet souřadnic' };
const ukazka = v => { const c = TONY[v.ji], d = v.ca ? `stroke-dasharray="${v.ca[0] >= 4 ? '9 3' : '4 2.4'}"` : ''; if (/^s(kan|vod|ply|ele|osv|sde|tep)$/.test(v.k)) return `<svg viewBox="0 0 34 14"><path d="M8 7H34" stroke="${TONY[3]}" stroke-dasharray="4 2.4"/><circle cx="7" cy="7" r="4" fill="none" stroke="${c}"/></svg>`; if (v.k === 'stro') return `<svg viewBox="0 0 34 14"><circle cx="10" cy="7" r="6" fill="none" stroke="${c}"/><circle cx="24" cy="7" r="6" fill="none" stroke="${TONY[2]}"/></svg>`; if (/^(pcis|ulna|cpco|zast|mist|vkot)$/.test(v.k)) return `<svg viewBox="0 0 34 14"><text x="1" y="12" font-size="13" fill="${c}">${{ pcis: '942/7', ulna: 'Ulice', cpco: '679', zast: 'Stop', mist: 'Aa', vkot: '312,4' }[v.k]}</text></svg>`; return `<svg viewBox="0 0 34 14"><path d="M1 7H33" stroke="${c}" stroke-width="${Math.max(1, v.w)}" ${d}/></svg>`; };

export class Panel {
  constructor(S, el, akce) {
    this.S = S; this.el = el; this.akce = akce; const T = S.T, sk = T.skupiny.map(([k, n]) => [k, n, T.vrstvy.filter(v => v.sk === k)]);
    el.innerHTML = `<div class="ram" aria-hidden="true"></div>
<aside class="vrstvy" aria-label="Vrstvy výkresu"><header><b>Barrandov</b><h1>Architektonická 3D struktura</h1></header>
<div class="hled"><input type="search" placeholder="Ulice a číslo, parcela, zastávka" aria-label="Hledat v mapě" autocomplete="off"><ul></ul></div>
<div class="jist" role="group" aria-label="Jistota údajů"><p>Čím tmavší, tím jistější</p>${JISTOTA.map((j, i) => `<button data-vj="${i}" aria-pressed="true"><i style="background:${TONY[i]}"></i>${j}</button>`).join('')}</div>
<div class="sez"><label class="bar"><input type="checkbox" data-vb="1">Barvy sítí a turistických značek</label>${sk.map(([k, n, L]) => `<details data-vs="${k}"${/^(kat|dom)$/.test(k) ? ' open' : ''}><summary><span>${n}</span><button class="vse" data-vse="${k}" title="Zapnout nebo vypnout celou skupinu">vše</button></summary>${L.map(v => `<button class="vr" data-vv="${v.k}" aria-pressed="${!!v.zap}" title="${esc((v.po ? v.po + ' ' : '') + 'Zdroj: ' + ZDR[v.zd] + '.')}">${ukazka(v)}<span>${v.jm}</span><em data-vn="${v.k}"></em></button>`).join('')}</details>`).join('')}</div>
<footer><button data-va="zdroje">Z čeho jsem vycházela</button></footer></aside>
<div class="horni"><button class="men" data-va="vrstvy" aria-expanded="false">Vrstvy</button><button class="men" data-va="nastroje" aria-expanded="false">Nástroje</button><div class="poh" role="group" aria-label="Pohled">${Object.entries(POHLEDY).map(([k, p]) => `<button data-vp="${k}" aria-pressed="${k === 'persp'}">${p.jm}</button>`).join('')}</div>
<label class="na">Rentgen<input type="range" min="0" max="100" value="0" data-vr="rtg" aria-label="Rentgen: co je za stěnami"></label><label class="na">Pod povrch<input type="range" min="0" max="100" value="0" data-vr="pod" aria-label="Pod povrch: tunely, garáže a sítě v hloubce"></label><div class="poh na" role="group" aria-label="Nástroje"><button data-vt="mer" aria-pressed="false">Měřit</button><button data-vt="rez" aria-pressed="false">Řez</button></div><button class="jdi" data-va="prochazka">Virtuální procházka odsud</button></div>
<svg class="kresba" aria-hidden="true"></svg><section class="profil" aria-label="Svislý řez" hidden></section>
<section class="karta" hidden aria-live="polite"></section>
<div class="razitko"><div class="mer"><i></i><span></span></div><dl><div><dt>Měřítko</dt><dd data-vz="mer"></dd></div><div><dt>Y (S-JTSK)</dt><dd data-vz="y"></dd></div><div><dt>X (S-JTSK)</dt><dd data-vz="x"></dd></div><div><dt>Výška</dt><dd data-vz="h"></dd></div></dl><svg class="sever" viewBox="-12 -12 24 24" aria-label="Sever"><path d="M0-10L4 6L0 3L-4 6Z"/><text y="-2" x="6" font-size="7">S</text></svg></div>
<p class="stav" role="status"></p>`;
    this.q = s => el.querySelector(s); el.addEventListener('click', e => this.klik(e)); el.addEventListener('input', e => { if (e.target.dataset?.vb) { S.U.uBar.value = e.target.checked ? 1 : 0; S.zmena = true; return; } const r = e.target.dataset?.vr; if (r) { S.U[r === 'rtg' ? 'uRtg' : 'uPod'].value = e.target.value / 100; S.zmena = true; } });
    const K = S.kam; this.N = new Nastroje(S, el); this.H = new Hledani(S, el, v => v ? this.ukaz(v) : this.zavri()); K.klik = (x, y) => { el.parentNode.classList.remove('otevreno'); if (this.N.klik(x, y)) { this.stav(this.N.napoveda()); return; } this.vyber(x, y); }; el.parentNode.addEventListener('keydown', e => { if (e.key === 'Escape') { if (this.N.m) this.nastroj(this.N.m); else this.zavri(); } }); K.nad = (x, y) => { S.mys = [x, y]; this.N.pohyb(x, y); if (S.U.uRtg.value > .01) S.zmena = true; }; K.pri = () => this.pohledy(); S.priKresleni = () => { this.razitko(); this.N.kresli(); }; this.razitko();
  }
  klik(e) {
    const b = e.target.closest('button'), S = this.S; if (!b || !this.el.contains(b)) return; const d = b.dataset;
    if (d.vse) { e.preventDefault(); const L = S.T.vrstvy.filter(v => v.sk === d.vse), z = !L.every(v => S.vr.vid(v.k)); for (const v of L) this.vrstva(v.k, z); } else if (d.vv) this.vrstva(d.vv, !S.vr.vid(d.vv));
    else if (d.vj !== undefined) { const j = +d.vj, m = S.U.uJist.value === j ? 3 : j; S.U.uJist.value = m; this.el.querySelectorAll('[data-vj]').forEach(q => q.setAttribute('aria-pressed', q.dataset.vj <= m)); S.zmena = true; } else if (d.vp) S.kam.pohled(d.vp); else if (d.vt) this.nastroj(d.vt); else if (d.va === 'konec') this.nastroj(this.N.m);
    else if (d.va === 'vrstvy' || d.va === 'nastroje') { const z = this.el.parentNode.classList.toggle(d.va === 'vrstvy' ? 'otevreno' : 'nast'); b.setAttribute('aria-expanded', z); } else if (d.va === 'zavri') this.zavri(); else if (d.va === 'rozloz') { S.rozloz(+d.d); this.karta(this.co); } else if (d.va === 'prochazka') { const c = S.kam.s; this.akce.prochazka(d.vx ? { x: +d.vx, z: +d.vz, uhel: d.vu ? +d.vu : undefined } : { x: c.x, z: c.z, roz: c.roz, az: c.az, sk: c.sk }); } else if (d.va === 'zdroje') this.zdroje(); else if (d.va === 'jen') this.jen(d.zd);
  }
  vrstva(k, z) { this.S.vr.ukaz(k, z); this.q(`[data-vv="${k}"]`)?.setAttribute('aria-pressed', z); this.S.zmena = true; }
  pohledy() { this.el.querySelectorAll('[data-vp]').forEach(b => b.setAttribute('aria-pressed', b.dataset.vp === this.S.kam.m)); }
  pocty() { const P = this.S.pocty(); for (const [k, t] of Object.entries(P)) { const e = this.q(`[data-vn="${k}"]`); if (e) e.textContent = t; } }
  stav(t) { this.q('.stav').textContent = t || ''; }
  razitko() {
    const S = this.S, K = S.kam, m = K.mpp, z = s => this.q(`[data-vz="${s}"]`), mer = m / .000264583, r = 10 ** Math.floor(Math.log10(mer)) / 20, [y, x] = S.jtsk(K.s.x, K.s.z); z('mer').textContent = '1 : ' + tis(Math.round(mer / r) * r); z('y').textContent = tis(y); z('x').textContent = tis(x); z('h').textContent = (S.V.at(K.s.x, K.s.z) + 300).toFixed(1).replace('.', ',') + ' m';
    let d = 1; for (const q of [2, 5, 10, 20, 50, 100, 200, 500, 1000]) if (q / m < 150) d = q; this.q('.mer i').style.width = d / m + 'px'; this.q('.mer span').textContent = d >= 1000 ? d / 1000 + ' km' : d + ' m'; this.q('.sever').style.transform = `rotate(${K.s.az}rad)`;
  }
  nastroj(t) { const m = this.N.zapni(t); this.el.querySelectorAll('[data-vt]').forEach(b => b.setAttribute('aria-pressed', b.dataset.vt === m)); this.stav(this.N.napoveda()); }
  vyber(x, y) { this.ukaz(this.S.vyber(x, y)); }
  ukaz(v) { this.co = v; this.karta(v); }
  karta(v) { const k = this.q('.karta'), S = this.S; if (!v || v.dum < 0 && !v.parcela) { this.zavri(); return; } S.oznac(v); k.innerHTML = '<button class="zav" data-va="zavri" aria-label="Zavřít">×</button>' + (v.dum >= 0 ? kartaDomu(S, v) : '') + (v.parcela ? kartaParcely(S, v, v.dum >= 0) : ''); k.classList.toggle('mala', S.rozkl?.cil > 0); k.hidden = false; k.scrollTop = 0; }
  zavri() { this.q('.karta').hidden = true; this.S.rozloz(-1); this.S.oznac(null); }
  zdroje() { const k = this.q('.karta'); k.innerHTML = '<button class="zav" data-va="zavri" aria-label="Zavřít">×</button>' + zdrojeHtml(this.S); k.hidden = false; }
  /** Jen vrstvy z jednoho podkladu; druhé klepnutí vrátí původní výběr. */
  jen(zd) { const S = this.S; if (S.jen === zd) { S.jen = null; for (const [k, z] of this.pred) this.vrstva(k, z); } else { if (!S.jen) this.pred = S.T.vrstvy.map(v => [v.k, S.vr.vid(v.k)]); S.jen = zd; for (const v of S.T.vrstvy) this.vrstva(v.k, v.zd === zd || zd === 'odhad' && /^s(kan|vod|ply|ele|osv|sde|tep)$/.test(v.k) || zd === 'bud3d' && v.k === 'dobr' || zd === 'panoramax' && /^(dobr|dpat)$/.test(v.k)); } const t = this.q('.karta').scrollTop; this.zdroje(); this.q('.karta').scrollTop = t; }
}
