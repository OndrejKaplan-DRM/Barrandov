// Pořadí spuštění: nejdřív jádro (bez samočinného startu), potom rozhraní
import * as A0 from './assets.js';
window.__NOBOOT = 1; export const A = A0; await import('./main.js');
