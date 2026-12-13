// Planning prévisionnel de la fiche HTML (static/fiche.html, fonction plCalc) : durées de convention ; APS, APD, puis instruction et recours
// en parallèle de PRO, DCE et ACT ; le chantier attend la plus longue des deux files. node tests/planning.mjs
import { readFileSync } from 'node:fs';
const src = readFileSync(new URL('../static/fiche.html', import.meta.url), 'utf8');
const a = src.indexOf('var PL=['), b = src.indexOf('function plGet(');
if (a < 0 || b < a) throw new Error('fonction plCalc introuvable dans static/fiche.html');
const plCalc = new Function(src.slice(a, b) + '\nreturn plCalc;')();
let n = 0, ko = 0;
const eq = (v, w, t) => { n++; if (JSON.stringify(v) !== JSON.stringify(w)) { ko++; console.log('ÉCHEC', t, ': obtenu', JSON.stringify(v), ', attendu', JSON.stringify(w)); } };
const T = (c, s, g) => { const r = plCalc(c, s, g); return [r.deb, r.ch, r.mg, r.tot]; };
eq(T(0, 1000), [12, 8, 2, 22], 'travaux légers, 1 000 m²');
eq(T(1, 1000), [21, 22, 5, 48], 'réhabilitation lourde, 1 000 m²');
eq(T(2, 1000), [26, 33, 6, 65], 'démolition et reconstruction, 1 000 m²');
eq(T(1, 6000), [21, 33, 6, 60], 'réhabilitation lourde, 6 000 m² : chantier × 1,5, réception inchangée');
const r = plCalc(1, 1000), I = r.I, fin = k => I[k].s + I[k].d;
eq(r.R.map(p => p.k), ['dia', 'aps', 'apd', 'ins', 'rec', 'pro', 'dce', 'act', 'prep', 'cur', 'str', 'clo', 'lot', 'opr'], 'quatorze phases, dont APS, APD, PRO, DCE, ACT');
eq([I.aps.s, I.apd.s], [fin('dia'), fin('aps')], 'diagnostic, APS, APD enchaînés');
eq([I.ins.s, I.pro.s], [fin('apd'), fin('apd')], 'instruction et PRO partent ensemble, à la fin de l\'APD');
eq([I.rec.s, I.dce.s, I.act.s], [fin('ins'), fin('pro'), fin('dce')], 'chaque file enchaîne ses phases');
eq(I.prep.s, Math.max(fin('rec'), fin('act')), 'la préparation de chantier attend la plus longue des deux files');
let t = fin('prep'), suite = true; ['cur', 'str', 'clo', 'lot', 'opr'].forEach(k => { if (I[k].s !== t) suite = false; t += I[k].d; });
eq(suite, true, 'chantier enchaîné sans recouvrement');
eq([0, 1, 2].map(c => plCalc(c, 1000).tot).every((x, i, A) => !i || x > A[i - 1]), true, 'plus les travaux sont lourds, plus c\'est long');
const g = (k, d) => k === 'ins' ? 12 : k === 'al' ? 0 : d, r2 = plCalc(1, 1000, g);
eq([r2.deb, r2.ch, r2.mg, r2.tot, r2.att], [27, 22, 0, 49, 'a'], 'instruction portée à 12 mois, sans marge : l\'autorisation fixe la date');
eq(plCalc(1, 1000, (k, d) => k === 'pro' ? 12 : d).att, 'p', 'études longues : ce sont elles qui fixent la date');
eq(plCalc(1, 1000, (k, d) => k === 'str' ? -5 : d).I.str.d, 0, 'durée négative ramenée à zéro');
console.log((n - ko) + '/' + n + ' contrôles du planning conformes');
process.exit(ko ? 1 : 0);
