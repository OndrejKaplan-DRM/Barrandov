// Dvanáct technik obrazu, které jde v nastavení jednotlivě vypnout a porovnat, co která dělá
export const TECHNIKY = {
  gSum: ['Procedural Noise', 'skvrny, praskliny a stékance, kraje cest zarostlé trávou, prach u obrubníku a na podzim listí'],
  gNorm: ['Normal Mapping', 'sklon zrn, spár a hran panelů; dlažba a kostky mají skutečnou hloubku spár'],
  gDrsn: ['Roughness Map', 'drsná a ohlazená místa téhož povrchu, znát proti nízkému slunci a za mokra'],
  gAo: ['Ambient Occlusion', 'zastínění koutů, pod auty, u obrubníků a pat zdí'],
  gStin: ['Soft Shadows', 'okraj stínu se rozšiřuje se vzdáleností od toho, co stíní (kvalita Vysoká a Ultra)'],
  gSss: ['Subsurface Scattering', 'listí, tráva, sníh a kůže propouštějí světlo'],
  gZrc: ['Planar Reflection', 'přesný odraz břehů a domů na hladině (od kvality Střední)'],
  gKaus: ['Water Caustics', 'světelná síť na dně bazénů, kanálu a potoků'],
  gLem: ['Fresnel Rim Light', 'světlý obrys lidí a okrajů korun proti slunci'],
  gMlha: ['Volumetric Fog', 'paprsky mezi domy, prach ve slunci, kužele lamp, ranní mlha v údolí (od kvality Střední)'],
  gZare: ['Emissive Bloom', 'záře lamp, oken, světlometů a slunce, za deště a v mlze větší'],
  gAces: ['ACES Tone Mapping', 'filmové převedení jasů; vypnuté = křivka fotoaparátu'],
  gAgx: ['AgX Tone Mapping', 'jemnější přechod do světel a klidnější barvy; zapnuté má přednost před ACES', false]
};
/** Přenese volby (chybějící = zapnuto) do shaderů a závěrečného zpracování obrazu. */
export function pouzij(B, st = {}) {
  const z = k => (st[k] === false ? 0 : 1), U = B.U; U.uEfA.value.set(z('gStin'), z('gSss'), z('gLem'), z('gDrsn')); U.uEfB.value.set(z('gNorm'), z('gSum'), z('gKaus'), z('gZrc')); B.post.tech = { aces: st.gAgx === true ? 2 : z('gAces'), zare: z('gZare'), ao: z('gAo'), mlha: z('gMlha') }; if (B.env) B.env.mlhaVyp = !z('gMlha'); if (B.props?.bodyLamp) B.props.bodyLamp.material.uniforms.uZar.value = z('gZare');
}
