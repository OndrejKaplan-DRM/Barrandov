// Technická mapa: z čeho výkres vznikl. Každý podklad jde rozsvítit samostatně
const tis = n => Math.round(n).toString().replace(/\B(?=(\d{3})+$)/g, '\u00a0');
export function zdrojeHtml(S) {
  const B = S.znaky?.B, M = S.T.mapa.pocty, car = ['vozo', 'chod', 'scho', 'plot', 'oper', 'zabr', 'voda', 'drob', 'dtmo', 'svah', 'kole', 'most'].reduce((a, k) => a + (M[k]?.[0] ?? 0), 0), km = ['vozo', 'chod', 'scho', 'plot', 'oper', 'zabr', 'voda', 'drob', 'dtmo', 'kole', 'most'].reduce((a, k) => a + (M[k]?.[1] ?? 0), 0);
  const Z = [
    ['dtm', 'Digitální technická mapa Prahy', 'IPR Praha, CC BY 4.0', `${tis(car)} zaměřených čar (${tis(km)} km), ${tis(B?.zl.length ?? 0)} znaků inženýrských sítí, stromy, koleje, šrafy svahů.`],
    ['ruian', 'Katastr a registr RÚIAN', 'ČÚZK, CC BY 4.0', `${tis(S.T.mapa.parcely.length)} parcel, ${tis(S.R.obj.length)} staveb s rokem, konstrukcí a počtem bytů, čísla domů, ulice, chráněná území, měřické body.`],
    ['dmr', 'Výškopis DMR 5G', 'ČÚZK, CC BY 4.0', `Výšky po 1 m, ve výkresu po 2 m; vrstevnice ${tis((M.vrs1?.[1] ?? 0) + (M.vrs5?.[1] ?? 0))} km. Tam, kde se od měření stavělo, jsem terén upravila; vrstevnice jsou tam světlejší.`],
    ['bud3d', '3D model Prahy', 'IPR Praha, CC BY 4.0', `Tvary a výšky ${tis(S.R.domy.length)} domů. Novostavby, které v něm chybějí, jsou složené z technické mapy a výškových dat.`],
    ['panoramax', 'Uliční a letecké snímky', 'Panoramax CC BY-SA 4.0, IPR Praha CC BY 4.0', `${tis(B?.fx.length ?? 0)} míst uličních fotek a letecké snímky 5 až 10 cm na bod: okna, balkony, vchody.`],
    ['orto', 'Letecký snímek 5 cm', 'IPR Praha, CC BY 4.0', 'Vodorovné značení, druhy povrchu, sluneční panely.'], ['osm', 'OpenStreetMap', '© přispěvatelé, ODbL', 'Turistické značky, cyklotrasy, obchody a služby.'], ['pid', 'Jízdní řády PID', 'ROPID, CC BY 4.0', 'Zastávky tramvají a autobusů.'],
    ['odhad', 'Můj odhad', '', `Dispozice ${tis(S.vni?.bytu ?? 0)} bytů, schodiště, výtahy, sklepy, garáže a spojnice mezi poklopy. Vychází z registru (počet bytů a pater), z vchodů, oken, norem a inzerátů bytů na Barrandově. Skutečný průběh potrubí a kabelů ve volně dostupných datech není.`]];
  return `<h2>Z čeho jsem vycházela</h2><p>Každý podklad jde ukázat samostatně, ostatní čáry zmizí.</p><ol class="zdr">${Z.map(([k, j, l, t]) => `<li><h3>${j}</h3>${l ? `<small>${l}</small>` : ''}<p>${t}</p><button data-va="jen" data-zd="${k}" aria-pressed="${S.jen === k}">${S.jen === k ? 'Vrátit všechny vrstvy' : 'Ukázat jen tohle'}</button></li>`).join('')}</ol><p class="poz">Vlastníky pozemků ani bytů mapa neukazuje. Google Maps, Street View ani Mapy.cz jsem jako podklad nepoužila, jejich podmínky to nedovolují.</p>`;
}
