// Réglages de la fiche HTML (static/fiche.html) : format versionné, migrations, lien partagé, fichier CSV.
// Lit le bloc <reglages> de la fiche tel quel, sans navigateur ni réseau : node tests/reglages.mjs
import { readFileSync } from 'node:fs';
const src = readFileSync(new URL('../static/fiche.html', import.meta.url), 'utf8');
const a = src.indexOf('/* <reglages>'), b = src.indexOf('/* </reglages> */');
if (a < 0 || b < a) throw new Error('bloc <reglages> introuvable dans static/fiche.html');
const R = new Function(src.slice(a, b) + '\nreturn {FV,MIG,KV,KO,migre,lienDe,lienLit,csvDe,csvLit};')();
let n = 0, ko = 0;
const eq = (v, w, t) => { n++; if (JSON.stringify(v) !== JSON.stringify(w)) { ko++; console.log('ÉCHEC', t, ': obtenu', JSON.stringify(v), ', attendu', JSON.stringify(w)); } };
const tri = o => Object.fromEntries(Object.keys(o).sort().map(k => [k, o[k]]));

// 1. lien réel « Copier le lien avec mes hypothèses », relevé le 13/12/2026 sur la fiche d'avant la version 2 (commit 38c9b19),
//    5 rue du Faubourg Saint-Antoine : scénario de réhabilitation lourde, mitoyens à 35 %, prix 9 000 €/m², frais 8 %, logements sur commerce,
//    honoraires 12 %, section « Rendement locatif » masquée. Coût de l'opération affiché ce jour-là : 5 845 000 € HT.
const LIEN0 = '#h=eyJWIjp7InR2X2ZvbiI6MCwidHZfbXVyIjozNSwidHZfcGxhIjozMCwidHZfdG9pIjo1MCwidHZfZmFjIjoyMCwidHZfcGkiOjEwMCwidHZfcGMiOjEwMCwidHZfcGEiOjEwMCwidHZfcG5wIjoxMDAsInR2X2h1aSI6MTAwLCJ0dl9jbG8iOjEwMCwidHZfc2FuIjoxMDAsInR2X2VsZSI6MTAwLCJ0dl9jaGYiOjEwMCwicG0yIjo5MDAwLCJmcmFpcyI6OCwicGdfZXQiOiJsb2ciLCJwZ19yZGMiOiJjb20iLCJ0dl9tb2UiOjEyfSwiTyI6eyJwaSI6NH0sIlMiOlsicmVuZCJdfQ';
const V0 = { tv_fon: 0, tv_mur: 35, tv_pla: 30, tv_toi: 50, tv_fac: 20, tv_pi: 100, tv_pc: 100, tv_pa: 100, tv_pnp: 100, tv_hui: 100, tv_clo: 100, tv_san: 100, tv_ele: 100, tv_chf: 100, pm2: 9000, frais: 8, pg_et: 'log', pg_rdc: 'com', tv_moe: 12 };
let r = R.lienLit(LIEN0);
eq(tri(r.V), tri(V0), 'lien de la version 1 : toutes les valeurs reviennent intactes');
eq(r.O, { pi: 4 }, 'lien de la version 1 : options du loyer de référence');
eq([r.v, r.abandon, r.perdus, r.futur], [1, ['S'], [], false], 'lien de la version 1 : lu comme version d\'origine, liste de sections abandonnée');
// 2. enregistrement local de la version 1 (sans numéro)
r = R.migre({ V: { frais: 9, pg_av: 1, pg_p_bur: 60, pg_p_com: 40, tv_u_st: 1200 }, O: { me: 'm', nv: 2 } });
eq([r.V, r.O, r.perdus], [{ frais: 9, pg_av: 1, pg_p_bur: 60, pg_p_com: 40 }, { me: 'm', nv: 2 }, ['tv_u_st']], 'enregistrement de la version 1');
r = R.migre({ V: { tv_ust: 1200, tv_dfa: 35, tv_yfe: 1998 } });
eq(r.V, { tv_ust: 1200, tv_dfa: 35, tv_yfe: 1998 }, 'coût, durée et année de couche');
// 3. clés inconnues ou valeurs invalides : écartées sans faire perdre les autres
r = R.migre({ v: 2, V: { frais: 7, ancienne: 3, niv: 'sept', tv_facs: '02', pg_et: 5 }, O: { pi: 3, zz: 1 } });
eq([r.V, r.O, r.perdus.sort()], [{ frais: 7, tv_facs: '02' }, { pi: 3 }, ['O.zz', 'ancienne', 'niv', 'pg_et']], 'clés inconnues et valeurs invalides');
eq(R.migre(null).V, {}, 'rien à lire');
eq(R.lienLit('#h=@@@'), null, 'fragment qui n\'est pas un lien de réglages');
eq(R.lienLit('#h=bm9uLWpzb24').illisible, true, 'lien illisible');
// 4. aller-retour du lien à la version courante
r = R.lienLit('#h=' + R.lienDe(V0, { pi: 4, ep: 'Avant 1946' }));
eq([r.v, tri(r.V), r.O, r.abandon, r.perdus], [R.FV, tri(V0), { pi: 4, ep: 'Avant 1946' }, [], []], 'lien de la version courante');
eq(R.lienLit('#h=' + Buffer.from(JSON.stringify({ v: R.FV + 1, V: { frais: 7 } })).toString('base64url')).futur, true, 'lien d\'une version plus récente');
// 5. fichier CSV : séparateur point-virgule, BOM, virgule décimale ; relu avec virgule ou point
const lib = k => [k === 'frais' ? 'Frais d\'acquisition ; notaire "compris"' : 'libellé de ' + k, '%'];
const csv = R.csvDe({ frais: 7.5, tv_facs: '02', pg_et: 'bur', vac: 0 }, { pi: 2 }, { immeuble: '5 Rue du Faubourg Saint-Antoine', position: '2.370938,48.853245', date: '2026-12-13' }, lib);
eq(csv.charCodeAt(0), 0xfeff, 'CSV : BOM UTF-8 en tête');
eq(csv.split('\r\n')[1], 'format;' + R.FV, 'CSV : version du format en tête');
eq(csv.includes('frais;"Frais d\'acquisition ; notaire ""compris""";7,5;%'), true, 'CSV : libellé entre guillemets, virgule décimale');
r = R.csvLit(csv);
eq([r.V, r.O, r.perdus, r.meta.position], [{ frais: 7.5, pg_et: 'bur', tv_facs: '02', vac: 0 }, { pi: 2 }, [], '2.370938,48.853245'], 'CSV : aller-retour');
r = R.csvLit('Paris-graphie;réglages\nformat;2\n\nclé;libellé;valeur;unité\nfrais;x;7.5;%\nloy;x;1 234,5;€\ninconnue;x;3;\nhor;x;;ans\nO.me;x;nm;\n');
eq([r.V, r.O, r.perdus], [{ frais: 7.5, loy: 1234.5, hor: null }, { me: 'nm' }, ['inconnue']], 'CSV : point décimal, espaces, ligne inconnue ; une valeur vide reste « vidée par moi »');
r = R.migre({ v: 2, V: { pm2: null, pg_et: 'bureaux', niv: 6 }, O: {} });
eq([r.V, r.perdus], [{ pm2: null, niv: 6 }, ['pg_et']], 'champ vidé conservé, usage hors liste écarté');
r = R.csvLit('Paris-graphie;r\nformat;2\ncl\uFFFD;lib;valeur;u\nfrais;x;7;%\n');
eq(r.V, { frais: 7 }, 'CSV : en-tête à l\'accent abîmé reconnu');
r = R.csvLit('Paris-graphie;réglages\n\nclé;libellé;valeur;unité\ntv_mur;x;35;%\n');
eq([r.v, r.V], [1, { tv_mur: 35 }], 'CSV sans numéro de format : version d\'origine');
eq(!!R.csvLit('Nom;Prénom\nA;B\n').err, true, 'fichier qui n\'est pas un export Paris-graphie');
eq(!!R.csvLit('Paris-graphie;réglages\nformat;2\n').err, true, 'fichier sans ligne d\'en-tête');
// 6. toute clé écrite en clair par la fiche est déclarée dans le format (sinon un lien la perdrait)
const lit = new Set();
for (const m of src.matchAll(/\bV\.([a-z][a-zA-Z0-9_]*)/g)) lit.add(m[1]);
for (const m of src.matchAll(/\bV\['([a-z][a-zA-Z0-9_]*)'\]/g)) lit.add(m[1]);
for (const m of src.matchAll(/id="(tv_[a-zA-Z0-9]+)"/g)) if (m[1] !== 'tv_hz2' && m[1] !== 'tv_r') lit.add(m[1]);
const non = [...lit].filter(k => !k.endsWith('_') && !R.KV.test(k));   // « V.tv_* » des commentaires : préfixes, pas des clés
eq(non, [], 'clés de V écrites par la fiche, toutes déclarées dans KV');
// valeurs hors bornes écartées à la lecture (lien ou fichier), lien suivi d'un caractère parasite encore lu
{ const m = R.migre({ v: R.FV, V: { tv_pi: 500, pl_d0: 999901, sk_h_reno: -5, pl_ins: 12, annee: 1900, niv: 1000 }, O: {} });
  eq(Object.keys(m.V).sort(), ['annee', 'pl_ins'], 'valeurs hors bornes écartées'); eq(m.perdus.sort(), ['niv', 'pl_d0', 'sk_h_reno', 'tv_pi'], 'valeurs hors bornes signalées');
  const l = R.lienLit('#h=' + R.lienDe({ pl_ins: 12 }, {}) + ').'); eq(l && l.V, { pl_ins: 12 }, 'lien suivi de « ). » encore lu'); }
console.log((n - ko) + '/' + n + ' contrôles des réglages conformes');
process.exit(ko ? 1 : 0);
