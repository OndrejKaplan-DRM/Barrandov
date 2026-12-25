// Dvanáct technik obrazu, které jde v nastavení jednotlivě vypnout a porovnat, co která dělá
export const TECHNIKY = {
  gSum: ['Procedural Noise', 'skvrny, praskliny, stékance a nerovnosti, které se neopakují'],
  gNorm: ['Normal Mapping', 'sklon zrn, spár a omítky ze skenovaných povrchů'],
  gDrsn: ['Roughness Map', 'drsná a ohlazená místa téhož povrchu, znát proti nízkému slunci a za mokra'],
  gAo: ['Ambient Occlusion', 'zastínění koutů, zdola i mezi domy'],
  gStin: ['Soft Shadows', 'okraj stínu se rozšiřuje se vzdáleností od toho, co stíní (kvalita Vysoká a Ultra)'],
  gSss: ['Subsurface Scattering', 'listí, tráva, sníh a kůže propouštějí světlo'],
  gZrc: ['Planar Reflection', 'přesný odraz břehů a domů na hladině (od kvality Střední)'],
  gKaus: ['Water Caustics', 'světelná síť na dně bazénů, kanálu a potoků'],
  gLem: ['Fresnel Rim Light', 'světlý obrys postav proti slunci'],
  gMlha: ['Volumetric Fog', 'paprsky mezi domy a korunami, záře lamp, přízemní mlha (od kvality Střední)'],
  gZare: ['Emissive Bloom', 'záře kolem lamp, oken a slunce'],
  gAces: ['ACES Tone Mapping', 'filmové převedení jasů; vypnuté = křivka fotoaparátu']
};
/** Přenese volby (chybějící = zapnuto) do shaderů a závěrečného zpracování obrazu. */
export function pouzij(B, st = {}) {
  const z = k => (st[k] === false ? 0 : 1), U = B.U; U.uEfA.value.set(z('gStin'), z('gSss'), z('gLem'), z('gDrsn')); U.uEfB.value.set(z('gNorm'), z('gSum'), z('gKaus'), z('gZrc')); B.post.tech = { aces: z('gAces'), zare: z('gZare'), ao: z('gAo'), mlha: z('gMlha') }; if (B.env) B.env.mlhaVyp = !z('gMlha'); if (B.props?.bodyLamp) B.props.bodyLamp.material.uniforms.uZar.value = z('gZare');
}
