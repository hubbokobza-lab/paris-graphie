// Dégagements de la fiche HTML (static/fiche.html, fonction dgCT) : tableaux du Code du travail relus le 13/12/2026
// sur code.travail.gouv.fr, R. 4227-5 (lieux de travail existants) et R. 4216-8 avec R. 4216-5 (bâtiments neufs). node tests/degagements.mjs
import { readFileSync } from 'node:fs';
const src = readFileSync(new URL('../static/fiche.html', import.meta.url), 'utf8');
const a = src.indexOf('var upM='), b = src.indexOf('function rendDeg(');
if (a < 0 || b < a) throw new Error('fonction dgCT introuvable dans static/fiche.html');
const nf2 = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 }), DG_U = { ex: 'ex', nf: 'nf' };
const [dgCT, dgSan] = new Function('nf2', 'DG_U', src.slice(a, b) + '\nreturn [dgCT, dgSan];')(nf2, DG_U);
let n = 0, ko = 0;
const eq = (v, w, t) => { n++; if (JSON.stringify(v) !== JSON.stringify(w)) { ko++; console.log('ÉCHEC', t, ': obtenu', JSON.stringify(v), ', attendu', JSON.stringify(w)); } };
const ex = N => { const r = dgCT(N, 'ex'); return [r.nb, r.m]; }, nf = N => { const r = dgCT(N, 'nf'); return [r.nb, r.m == null ? null : Math.round(r.m * 100) / 100]; };
// R. 4227-5 : moins de 20 : 1 / 0,80 m ; 20 à 100 : 1 / 1,50 m ; 101 à 300 : 2 / 2 m ; 301 à 500 : 2 / 2,5 m ; au-delà : +1 par 500 ou fraction, +0,50 m par 100 ou fraction
eq(ex(19), [1, .8], 'existant, 19 personnes'); eq(ex(20), [1, 1.5], 'existant, 20'); eq(ex(100), [1, 1.5], 'existant, 100'); eq(ex(101), [2, 2], 'existant, 101');
eq(ex(300), [2, 2], 'existant, 300'); eq(ex(301), [2, 2.5], 'existant, 301'); eq(ex(500), [2, 2.5], 'existant, 500'); eq(ex(501), [3, 3], 'existant, 501'); eq(ex(1001), [4, 5.5], 'existant, 1001');
// R. 4216-8 : unités de passage 1, 2 (dégagement seul), 2, 3, 4, 5, 6 ; R. 4216-5 : 0,90 m pour une unité, 1,40 m pour deux, 0,60 m par unité au-delà
eq(nf(19), [1, .9], 'neuf, 19'); eq(nf(50), [1, 1.4], 'neuf, 50 (dégagement seul)'); eq(nf(51), [2, null], 'neuf, 51 : unités seulement'); eq(nf(150), [2, null], 'neuf, 150');
eq(nf(250), [2, null], 'neuf, 250'); eq(nf(350), [2, null], 'neuf, 350'); eq(nf(500), [2, null], 'neuf, 500');
eq([150, 250, 350, 500].map(N => dgCT(N, 'nf').upn), [3, 4, 5, 6], 'neuf : unités de passage du tableau'); eq(nf(501), [3, null], 'neuf, 501 : largeur renvoyée au texte');
eq(dgCT(0, 'ex'), null, 'effectif nul');
eq([dgCT(19, 'nf').upn, dgCT(50, 'nf').upn, dgCT(100, 'nf').upn, dgCT(501, 'nf').upn, dgCT(150, 'ex').upn], [1, 2, 2, null, null], 'unités de passage : neuf chiffré, existant sans unité');
// R. 4228-10 : 1 cabinet et 1 urinoir pour 20 hommes, 2 cabinets pour 20 femmes ; R. 4228-7 : 1 lavabo pour 10 travailleurs au plus
const san = (N, pf) => { const r = dgSan(N, pf); return r && [r.h, r.f, r.wch, r.ur, r.wcf, r.lav]; };
eq(san(40, 50), [20, 20, 1, 1, 2, 4], 'sanitaires, 40 personnes à parité'); eq(san(41, 50), [20, 21, 1, 1, 4, 5], 'sanitaires, 41 personnes : tranche entamée');
eq(san(30, 0), [30, 0, 2, 2, 0, 3], 'sanitaires, 30 hommes'); eq(san(10, 100), [0, 10, 0, 0, 2, 1], 'sanitaires, 10 femmes'); eq(san(0, 50), null, 'sanitaires, effectif nul');
console.log((n - ko) + '/' + n + ' contrôles des dégagements conformes');
process.exit(ko ? 1 : 0);
