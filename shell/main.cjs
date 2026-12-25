// Obal pro Windows (Electron): okno s aplikací z přibalené složky, bez internetu a bez instalace.
// F11 celá obrazovka, zavření oknem nebo Alt+F4. --okno = běžné okno, --software = kreslení bez grafické karty,
// --zkouska=<soubor.png> = načte svět, uloží snímek a zprávu (.json) a skončí (kód 0 = v pořádku); používá GitHub Actions.
const { app, BrowserWindow, ipcMain, net, protocol, shell } = require('electron');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);
const SVET = path.resolve(app.isPackaged ? path.join(process.resourcesPath, 'svet') : path.join(__dirname, '..', 'dist'));
const volba = (n) => { const a = process.argv.find((x) => x === `--${n}` || x.startsWith(`--${n}=`)); return a ? (a.includes('=') ? a.slice(a.indexOf('=') + 1) : true) : null; };
const zkouska = volba('zkouska');
const cekej = (ms) => new Promise((r) => setTimeout(r, ms));

app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
app.commandLine.appendSwitch('ignore-gpu-blocklist'); // starší ovladače mívají WebGL 2 zbytečně zakázané
app.commandLine.appendSwitch('force_high_performance_gpu'); // notebook se dvěma grafikami: vzít tu silnější
if (zkouska || volba('software')) {
  app.commandLine.appendSwitch('use-angle', 'swiftshader');
  app.commandLine.appendSwitch('enable-unsafe-swiftshader');
}

function podavej() {
  protocol.handle('app', (req) => {
    let rel = decodeURIComponent(new URL(req.url).pathname);
    if (rel === '/' || rel === '') rel = '/index.html';
    const f = path.normalize(path.join(SVET, rel));
    if (f !== SVET && !f.startsWith(SVET + path.sep)) return new Response('', { status: 403 });
    return net.fetch(pathToFileURL(f).toString());
  });
}

async function zkus(win, log) {
  const kam = path.resolve(String(zkouska)); const t0 = Date.now(); const js = (k) => win.webContents.executeJavaScript(k, true);
  while (!(await js('!!(window.__B && window.__B.ready && window.__B.kam && window.__B.ui)'))) { if (Date.now() - t0 > 420000) throw new Error('svět se nenačetl do 7 minut'); await cekej(1500); }
  const nacteno = Date.now() - t0;
  const stav = await js(`(async () => { const B = window.__B; B.step = () => {}; await new Promise(r => setTimeout(r, 1200));
    B.env.setLocal(2026, 5, 18, 17.2); B.env.jump = true; B.cam.position.set(-160, 75, 130); B.cam.lookAt(60, 5, -150); B.cam.updateMatrixWorld();
    for (let i = 0; i < 4; i++) { B.frame(.1, .1); await new Promise(r => setTimeout(r, 1500)); }
    B.frame(.1, .1); const p = B.r.domElement.toDataURL('image/jpeg', .9); // ve stejné úloze, dokud je obraz v paměti
    return { p, kvalita: B.q.id, volani: B.r.info.render.calls, trojuhelniku: B.r.info.render.triangles, obal: !!window.obal }; })()`);
  fs.writeFileSync(kam, Buffer.from(stav.p.split(',')[1], 'base64')); delete stav.p;
  if (fs.statSync(kam).size < 20000) log.push({ uroven: 'error', text: 'snímek je prázdný' });
  const chyby = log.filter((l) => l.uroven === 'error');
  fs.writeFileSync(kam.replace(/\.\w+$/, '') + '.json', JSON.stringify({ electron: process.versions.electron, nactenoMs: nacteno, stav, chyby, log: log.slice(-30) }, null, 1));
  app.exit(chyby.length ? 1 : 0);
}

app.whenReady().then(() => {
  podavej();
  const okno = !!volba('okno') || !!zkouska;
  const win = new BrowserWindow({ width: 1280, height: 720, useContentSize: true, show: false, title: 'Barrandov', backgroundColor: '#10151c', autoHideMenuBar: true, icon: path.join(__dirname, 'icon.png'),
    webPreferences: { preload: path.join(__dirname, 'preload.cjs'), contextIsolation: true, sandbox: true, backgroundThrottling: false } });
  win.setMenu(null);
  win.once('ready-to-show', () => { if (!okno) win.maximize(); win.show(); });
  const log = [];
  win.webContents.on('console-message', (e) => log.push({ uroven: e.level, text: String(e.message).slice(0, 400) }));
  win.webContents.on('render-process-gone', (_e, d) => { log.push({ uroven: 'error', text: `vykreslování: ${d.reason}` }); if (zkouska) app.exit(3); });
  win.webContents.on('before-input-event', (e, i) => { if (i.type === 'keyDown' && i.key === 'F11') { win.setFullScreen(!win.isFullScreen()); e.preventDefault(); } });
  win.webContents.setWindowOpenHandler(({ url }) => { if (/^https:\/\//.test(url)) shell.openExternal(url); return { action: 'deny' }; }); // odkazy na zdroje do prohlížeče
  win.webContents.on('will-navigate', (e, url) => { if (!url.startsWith('app://')) { e.preventDefault(); if (/^https:\/\//.test(url)) shell.openExternal(url); } });
  ipcMain.on('obal:konec', () => app.quit());
  ipcMain.on('obal:cela', () => win.setFullScreen(!win.isFullScreen()));
  win.loadURL('app://barrandov/index.html' + (zkouska ? '#zkouska' : ''));      // zkouška přeskočí rozcestník a jde rovnou do procházky
  if (zkouska) { win.webContents.once('did-finish-load', () => zkus(win, log).catch((e) => { fs.writeFileSync(path.resolve(String(zkouska)).replace(/\.\w+$/, '') + '.json', JSON.stringify({ chyba: String(e), log: log.slice(-40) }, null, 1)); app.exit(4); })); setTimeout(() => app.exit(2), 600000); }
});
app.on('window-all-closed', () => app.quit());
