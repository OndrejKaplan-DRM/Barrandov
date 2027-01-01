// Hlídač umlčeného kódu: poznámka // na konci řádku nesmí obsahovat kód (25. 12. 2026 tak zmizelo nastavení výšky chodců a lidé létali)
// node tools/komentare.mjs [soubory]; bez souborů projde src, test a tools
import fs from 'fs'; import path from 'path';
const VSE = process.argv.slice(2).filter(f => /\.(m?js|cjs)$/.test(f)), D = VSE.length ? VSE : ['src', 'test', 'tools'].flatMap(d => fs.readdirSync(d, { recursive: true }).map(f => path.join(d, f)).filter(f => /\.(m?js|cjs)$/.test(f)));
/** Začátek poznámky // mimo řetězce, šablony, regulární výrazy a poznámky s hvězdičkou; stav šablony a poznámky jde přes řádky. */
function poznamky(t) {
  const O = []; let i = 0, r = 1, p = ''; const n = t.length, sab = [];
  while (i < n) {
    const c = t[i], d = t[i + 1]; if (c === '\n') { r++; i++; continue; }
    if (c === '/' && d === '*') { const e = t.indexOf('*/', i + 2), k = e < 0 ? n : e + 2; r += t.slice(i, k).split('\n').length - 1; i = k; continue; }
    if (c === '/' && d === '/') { const e = t.indexOf('\n', i), k = e < 0 ? n : e, z = t.lastIndexOf('\n', i) + 1; O.push([r, t.slice(i + 2, k), t.slice(z, i).trim() !== '']); i = k; continue; }
    if (c === '"' || c === "'") { i++; while (i < n && t[i] !== c && t[i] !== '\n') i += t[i] === '\\' ? 2 : 1; i++; p = c; continue; }
    if (c === '`' || c === '}' && sab.length && sab[sab.length - 1] === 0) { if (c === '}') sab.pop(); i++; while (i < n && t[i] !== '`') { if (t[i] === '\\') { i += 2; continue; } if (t[i] === '$' && t[i + 1] === '{') { sab.push(0); i += 2; break; } if (t[i] === '\n') r++; i++; } if (t[i] === '`' && !(t[i - 1] === '{' && t[i - 2] === '$')) i++; p = '`'; continue; }
    if (sab.length) { if (c === '{') sab[sab.length - 1]++; else if (c === '}') sab[sab.length - 1]--; }
    if (c === '/' && /[(,=:[!&|?{};+\-*%<>~^]|^$/.test(p)) { i++; let v = false; while (i < n && (t[i] !== '/' || v) && t[i] !== '\n') { if (t[i] === '\\') i++; else if (t[i] === '[') v = true; else if (t[i] === ']') v = false; i++; } i++; p = '/'; continue; }
    if (!/\s/.test(c)) p = c; i++;
  }
  return O;
}
const KOD = /;\s*(const|let|var|return|if|for|while)\b.*[;{(]|;\s*[\w$.[\]]+\s*([-+*/|&]?=)[^=].*;|\bif \([^)]*(&&|[<>]=?|===)[^)]*\)\s*[\w{]|\)\s*;\s*\}\s*$|^\s*\}.*[;{]\s*$/; let zle = 0;
for (const f of D) for (const [r, k, zaKodem] of poznamky(fs.readFileSync(f, 'utf8'))) if (zaKodem && KOD.test(k)) { zle++; console.log('✗ ' + f + ':' + r + '  //' + k.slice(0, 150)); }
console.log(zle ? '✗ v poznámce je kód: ' + zle : '✓ žádný kód v poznámkách (' + D.length + ' souborů)'); process.exit(zle ? 1 : 0);
