// Panel měření: čísla vykreslování v reálném čase, vypínače vrstev zahazování, rámečky, zmrazený záběr a změření rychlosti na pevných trasách.
// Zapíná se v Nastavení (Měření vykreslování) nebo adresou #dev. Čas grafiky dává rozšíření EXT_disjoint_timer_query_webgl2; kde není, panel to napíše a neodhaduje ho.
import { BUILD_INFO } from '../sestaveni.js';
import { odkaz } from '../vyvoj.js';
import { Ramecky } from './ramecky.js';
import { TRASY } from './trasy.js';
const tis = n => (n >= 1e6 ? (n / 1e6).toFixed(2).replace('.', ',') + ' mil.' : n >= 1e4 ? Math.round(n / 1e3) + ' tis.' : String(Math.round(n))),
  ms = v => (v == null ? 'není k dispozici' : v.toFixed(1).replace('.', ',') + ' ms'),
  kv = (L, p) => (L.length ? [...L].sort((a, b) => a - b)[Math.min(L.length - 1, Math.floor(L.length * p))] : null);

/** Čas grafiky: jednou za pár snímků se celý snímek zabalí do dotazu a výsledek se vyzvedne, až je hotový (nikdy se na něj nečeká). */
class Hodiny {
  constructor(gl) {
    this.gl = gl;
    this.e = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    this.q = null;
    this.otevren = false;
    this.v = null;
    this.L = [];
  }
  zacni() {
    if (!this.e || this.q) return;
    this.q = this.gl.createQuery();
    this.gl.beginQuery(this.e.TIME_ELAPSED_EXT, this.q);
    this.otevren = true;
  }
  konec() {
    const { gl, e } = this;
    if (this.otevren) {
      gl.endQuery(e.TIME_ELAPSED_EXT);
      this.otevren = false;
      return;
    }
    if (this.q && gl.getQueryParameter(this.q, gl.QUERY_RESULT_AVAILABLE)) {
      if (!gl.getParameter(e.GPU_DISJOINT_EXT)) {
        this.v = gl.getQueryParameter(this.q, gl.QUERY_RESULT) / 1e6;
        this.L.push(this.v);
      }
      gl.deleteQuery(this.q);
      this.q = null;
    }
  }
}
export class Panel {
  constructor(app, kam) {
    this.B = app;
    this.kam = kam;
    this.h = new Hodiny(app.r.getContext());
    this.S = [];
    this.P = [];
    this.t = 0;
    this.bezi = false;
    this.zap = false;
    const e = (this.el = document.createElement('div'));
    e.id = 'mereni';
    e.hidden = true;
    this.pre = document.createElement('pre');
    const rada = T => {
      const d = document.createElement('div');
      d.className = 'vp';
      d.append(
        ...T.map(([v, text, stisk]) => {
          const b = document.createElement('button');
          b.dataset.v = v;
          b.textContent = text;
          if (stisk != null) b.setAttribute('aria-pressed', stisk);
          return b;
        })
      );
      return d;
    };
    e.append(
      this.pre,
      rada([
        ['zakryto', 'Zakrývání', true],
        ['bod', 'Drobnosti', true],
        ['ramecky', 'Rámečky', false],
        ['zmraz', 'Zmrazit záběr', false]
      ]),
      rada([
        ['zmer', 'Změřit rychlost (45 s)'],
        ['kopie', 'Kopírovat výsledek']
      ])
    );
    e.querySelector('[data-v=kopie]').hidden = true;
    document.querySelector('#hud').append(e);
    e.addEventListener('pointerdown', x => x.stopPropagation());
    e.addEventListener('click', x => {
      const b = x.target.closest('[data-v]');
      if (b) this.klik(b.dataset.v, b);
    });
  }
  zapni(ano) {
    this.zap = ano;
    this.el.hidden = !ano;
    if (!ano) {
      this.ramecky(false);
      this.zmraz(false);
    }
  }
  klik(k, b) {
    const V = this.B.vid,
      tl = v => b.setAttribute('aria-pressed', v);
    if (k === 'zakryto' || k === 'bod') tl((V.vrstvy[k] = !V.vrstvy[k]));
    else if (k === 'ramecky') tl(this.ramecky(!this.R?.zap));
    else if (k === 'zmraz') tl(this.zmraz(!this.B.zmraz));
    else if (k === 'zmer') this.zmer();
    else if (k === 'kopie') this.kopie();
  }
  ramecky(ano) {
    const V = this.B.vid;
    if (ano) {
      this.R ??= new Ramecky(this.B.world.scene);
      this.R.zap = true;
      V.boxy = this.R;
    } else if (this.R) {
      this.R.zap = false;
      this.R.m.visible = false;
      V.boxy = null;
    }
    return ano;
  }
  /** Zmrazený záběr: vybírá se dál podle kamery z tohoto okamžiku, ale dívat se dá odjinud. Je pak vidět, co se doopravdy kreslí. */
  zmraz(ano) {
    const B = this.B;
    B.zmraz = ano ? B.cam.clone() : null;
    if (B.zmraz) {
      B.zmraz.matrixWorldInverse.copy(B.cam.matrixWorldInverse);
      B.zmraz.projectionMatrix.copy(B.cam.projectionMatrix);
      B.zmraz.matrixWorld.copy(B.cam.matrixWorld);
      this.ramecky(true);
      this.el.querySelector('[data-v=ramecky]').setAttribute('aria-pressed', true);
      this.kam.set('let');
    }
    this.R?.zaber(B.zmraz);
    return ano;
  }
  zacni() {
    if (!this.zap) return;
    this.t0 = performance.now();
    this.h.zacni();
  }
  konec() {
    if (!this.zap) return;
    this.h.konec();
    this.R?.konec();
    const n = performance.now(),
      d = n - (this.posl ?? n);
    this.posl = n;
    this.P.push(n - this.t0);
    if (d > 0 && d < 1000) this.S.push(d);
    this.M?.snimek(d, n - this.t0);
    if (n - this.t < 250) return;
    this.t = n;
    const B = this.B,
      V = B.vid,
      s = V.stat,
      i = B.r.info.render,
      st = kv(this.S, 0.5) ?? 0,
      z = ([a, t]) => `${String(a).padStart(6)} kusů  ${tis(t)} △`;
    if (this.S.length > 90) this.S.length = 0;
    if (this.P.length > 90) this.P.length = 0;
    if (!this.M)
      this.pre.textContent = `${odkaz(this.kam)}   ${B.q.name}, rozlišení ${Math.round((B.scale || 1) * 100)} %
fps                ${st ? Math.round(1000 / st) : 0}
frame_time_ms      ${ms(st)}   procesor ${ms(kv(this.P, 0.5))}   grafika ${ms(this.h.v)}
visible_triangles  ${tis(s.visible_triangles)}   se stíny a odrazem ${tis(i.triangles)}
draw_calls         ${s.draw_calls}   se stíny, odrazem a závěrem ${i.calls}
culled_frustum    ${z(s.culled_frustum)}
culled_occlusion  ${z(s.culled_occlusion)}${V.kryje ? '' : '   (vypnuté)'}
culled_distance   ${z(s.culled_distance)}
culled_subpixel   ${z(s.culled_subpixel)}${V.vrstvy.bod ? '' : '   (vypnuté)'}
obzor              ${V.obzor ? ms(s.ms) : V.chyba}${s.vadne_boxy ? `\nVADNÉ OBALY ${s.vadne_boxy}: ${[...V.vady].join(', ')}` : ''}${this.R?.pres ? `\nrámečků nad limit ${this.R.pres}` : ''}`;
  }
  async zmer(jen = Object.keys(TRASY)) {
    if (this.M) return;
    const { B, kam } = this,
      V = B.vid,
      e = B.env,
      p0 = { p: [kam.p.x, kam.p.y, kam.p.z], y: kam.yaw, i: kam.pitch, m: kam.mode, ms: e.ms, w: e.name, fov: kam.fov, s: B.scale },
      VY = [];
    const puv = B.stav?.rozl ? B.stav.rozl / 100 : 1;
    this.zmraz(false);
    this.ramecky(false);
    this.zapni(true);
    B.meri = true;
    B.scale = puv;
    B.size();
    const M = (this.M = {
      D: [],
      C: [],
      T: [],
      K: [],
      g: false,
      snimek(d, c) {
        if (this.g) {
          this.D.push(d);
          this.C.push(c);
          this.T.push(B.r.info.render.triangles);
          this.K.push(B.r.info.render.calls);
        }
      }
    });
    const pauza = t => new Promise(r => setTimeout(r, t)),
      jed = (P, a, f) => {
        const i = Math.min(P.length - 2, Math.floor(a)),
          g = Math.min(1, a - i),
          q = P[i],
          w = P[i + 1];
        let y = w[3] - q[3];
        y -= Math.round(y / 2 / Math.PI) * 2 * Math.PI;
        kam.p.set(q[0] + (w[0] - q[0]) * g, q[1] + (w[1] - q[1]) * g, q[2] + (w[2] - q[2]) * g);
        kam.yaw = q[3] + y * g;
        kam.pitch = q[4] + (w[4] - q[4]) * g;
        kam.fov = f;
      };
    try {
      for (const k of jen)
        for (const zap of k === 'bloky' ? [false, true] : [true]) {
          // mezi bloky se měří dvakrát: bez zahazování schovaného a s ním
          const t = TRASY[k],
            [od, po, s] = t.mer;
          this.pre.textContent = `Měřím: ${t.jm}${zap ? '' : ' bez zakrývání'} (${VY.length + 1}. z ${jen.length + jen.includes('bloky')})\nNech okno v popředí a na nic nesahej.`;
          V.zap = zap;
          e.setLocal(...t.cas);
          e.set(t.w, true);
          e.jump = true;
          kam.set('let');
          let a = od;
          B.trasa = () => jed(t.P, a, t.fov);
          for (let i = 0; i < 40 && (i < 6 || B.world.loading || B.skaly?.pr); i++) await pauza(200);
          Object.assign(M, { D: [], C: [], T: [], K: [], g: true });
          this.h.L.length = 0;
          const t0 = performance.now();
          await new Promise(r => {
            B.trasa = () => {
              const c = (performance.now() - t0) / 1000 / s;
              a = od + (po - od) * Math.min(1, c);
              jed(t.P, a, t.fov);
              if (c >= 1) {
                M.g = false;
                r();
              }
            };
          });
          const su = M.D.reduce((x, y) => x + y, 0),
            pr = L => L.reduce((x, y) => x + y, 0) / Math.max(1, L.length);
          VY.push({
            k,
            jm: t.jm + (zap ? '' : ', bez zakrývání'),
            fps: (1000 * M.D.length) / su,
            nej: 1000 / kv(M.D, 0.99),
            g: kv(this.h.L, 0.5),
            c: kv(M.C, 0.5),
            troj: pr(M.T),
            vol: pr(M.K)
          });
        }
    } finally {
      V.zap = true;
      B.trasa = null;
      B.meri = false;
      this.M = null;
      e.ms = p0.ms;
      e.set(p0.w, true);
      e.jump = true;
      kam.fov = p0.fov;
      kam.p.set(...p0.p);
      kam.yaw = p0.y;
      kam.pitch = p0.i;
      kam.set(p0.m === 'pesky' ? 'pesky' : 'let');
      B.scale = p0.s;
      B.size();
    }
    const gl = B.r.getContext(),
      x = gl.getExtension('WEBGL_debug_renderer_info'),
      c = gl.canvas;
    this.vysledek =
      `Barrandov ${BUILD_INFO.verze}, ${B.q.name}, ${c.width} × ${c.height} bodů, ${x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : 'grafika neznámá'}\n` +
      VY.map(
        v =>
          `${v.jm}: ${v.fps.toFixed(0)} snímků/s (nejhorší procento ${v.nej.toFixed(0)}), grafika ${ms(v.g)}, procesor ${ms(v.c)}, ${tis(v.troj)} △, ${v.vol.toFixed(0)} kreslení`
      ).join('\n');
    this.pre.textContent = this.vysledek;
    this.t = performance.now() + 6e4;
    this.el.querySelector('[data-v=kopie]').hidden = false;
    return { text: this.vysledek, VY };
  }
  kopie() {
    const t = this.vysledek;
    const nejde = () => {
      const r = document.createRange();
      r.selectNodeContents(this.pre);
      getSelection().removeAllRanges();
      getSelection().addRange(r);
      this.B.ui?.msg('Text je označený, zkopíruj ho klávesami Ctrl+C.');
    };
    this.pre.textContent = t;
    try {
      navigator.clipboard.writeText(t).then(() => this.B.ui?.msg('Výsledek měření je zkopírovaný.'), nejde);
    } catch {
      nejde();
    }
  }
}
