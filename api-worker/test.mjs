// Tests du worker, sans réseau : node api-worker/test.mjs (lancé par le robot avant chaque déploiement).
// Les fonctions internes sont lues en ajoutant une ligne d'export à une copie du fichier.
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'worker.js'), 'utf8');
const f = join(mkdtempSync(join(tmpdir(), 'pg-')), 'w.mjs');
writeFileSync(f, src + '\nexport { classer, valeurs, parcelle, OPENAPI, TOOLS, recherche, ficheV, ficheHash, F_PRE, F_SO, F_ENV, F_FV, F_NUM, F_LAB };\n');
const W = await import(pathToFileURL(f).href);
const feat = (street, city, citycode, postcode, score = .7, type = 'housenumber') => ({ properties: { street, city, citycode, postcode, score, type, label: street + ' ' + city } });

// 1. la commune écrite après la virgule l'emporte sur un nom de commune présent dans le nom de la voie
{ const F = [feat('Rue de Montreuil', 'Paris', '75111', '75011'), feat('Rue de Paris', 'Montreuil', '93048', '93100')];
  const C = W.classer('24 rue de Paris, Montreuil', F, '24 rue de Paris, Montreuil');
  assert.equal(C[0].p.city, 'Montreuil'); assert.ok(C[0].ville && C[0].voie); }
// 2. une voie étrangère à la saisie n'est pas acceptée
{ const C = W.classer('rue inventée 999', [feat('Avenue de Paris', 'Villejuif', '94076', '94800')], 'rue inventée 999');
  assert.equal(C[0].voie, false); }
// 3. valeurs chiffrées tirées des libellés
{ const v = W.valeurs({ 'Année de construction': 1889, 'Hauteur médiane (m)': '23,0', 'Niveaux': 8, 'Emprise au sol (m²)': 423, 'Surface de plancher estimée (m²)': '2 030 à 2 710', 'DPE, étiquette énergie': 'C', 'DPE, étiquette climat (GES)': 'Pas de DPE', lon: 2.33, lat: 48.87 });
  assert.deepEqual(v, { annee_construction: 1889, hauteur_mediane_m: 23, niveaux: 8, emprise_au_sol_m2: 423, surface_plancher_min_m2: 2030, surface_plancher_max_m2: 2710, dpe_energie: 'C', longitude: 2.33, latitude: 48.87 }); }
// 4. bilan de parcelle : somme des bâtiments, bâtiment de l'adresse signalé, ancien format sans parcelle toléré
{ const champs = ['Année de construction', 'Emprise au sol (m²)', 'Surface de plancher estimée (m²)', 'Hauteur maximale (m)', 'Niveaux', 'Parcelle cadastrale', 'Contenance de la parcelle (m²)'];
  const V = { champs, batiments: { 7: [1900, 400, '2 000 à 2 600', '26,6', 8, '75109000AU0129', 900], 9: [2002, 300, '1 600 à 2 100', '29,2', 9, '75109000AU0129', 900], 11: [1950, 100, '300 à 400', '9,0', 3, '75109000AU0130', 200] }, parcelles: { '75109000AU0129': [7, 9], '75109000AU0130': [11] } };
  const P = W.parcelle(V, '7');
  assert.equal(P.nombre_de_batiments, 2); assert.equal(P.emprise_batie_m2, 700); assert.equal(P.contenance_m2, 900); assert.equal(P.part_batie, 0.78);
  assert.equal(P.surface_plancher_min_m2, 3600); assert.equal(P.surface_plancher_max_m2, 4700); assert.equal(P.annee_construction_min, 1900); assert.equal(P.hauteur_maximale_m, 29.2);
  assert.equal(P.section, 'AU'); assert.equal(P.numero, '129'); assert.deepEqual(P.liste.map(x => x.a_l_adresse), [true, false]);
  assert.equal(W.parcelle({ champs: ['Niveaux'], batiments: { 1: [3] } }, '1'), null); }
// 5. description OpenAPI et outils MCP cohérents
{ const O = W.OPENAPI('x.test'); assert.equal(O.openapi, '3.1.0'); for (const p of ['/adresse', '/adresses', '/voie', '/recherche', '/sources']) assert.ok(O.paths[p], p);
  assert.deepEqual(W.TOOLS.map(t => t.name), ['immeuble_paris', 'immeubles_paris', 'voie_paris_graphie', 'recherche_paris_graphie', 'fiche_paris_graphie', 'sources_paris_graphie']);
  for (const t of W.TOOLS) assert.equal(t.inputSchema.type, 'object'); }
// 6. recherche par critères (fichiers du site simulés)
{ const T = { zone: 'Paris 9e', champs: ['batiment', 'adresse', 'parcelle', 'annee', 'hauteur_max_m', 'niveaux', 'emprise_m2', 'surface_min_m2', 'surface_max_m2', 'dpe', 'vacance', 'lon', 'lat', 'usage', 'typologie', 'protection', 'proprietaire', 'zone_plu'],
    dico: { usage: ['Tertiaire', 'Résidentiel collectif'], typologie: ['Tertiaire ou industriel'], protection: ['Aucune protection connue', 'Protégé par le PLU'], proprietaire: ['Société civile (SCI, SCPI…)'], zone_plu: ['UG : urbaine générale'] },
    lignes: [[1, '40 Rue Laffitte', '75109000AU0129', 1880, 26, 8, 400, 2000, 2600, 'C', 4, 2.33, 48.87, 0, 0, 1, 0, 0], [2, '2 Rue X', null, 1975, 30, 9, 900, 6000, 8000, 'F', null, 2.34, 48.88, 0, 0, 0, 0, 0], [3, '3 Rue Y', null, 1890, 20, 6, 300, 1500, 1800, null, null, 2.35, 48.88, 1, 0, null, 0, 0]] };
  const F = { 'api/recherche/index.json': { 'paris-09': ['Paris 9e', 3] }, 'api/recherche/paris-09.json': T };
  const vrai = globalThis.fetch;
  globalThis.fetch = async u => { const k = String(u).replace('https://paris-graphie.bouchaudarchitectes.com/', ''); return F[k] ? new Response(JSON.stringify(F[k])) : new Response('', { status: 404 }); };
  let r = await W.recherche({ commune: '75009', annee_max: '1900', usage: 'tertiaire' }, 'x.test');
  assert.equal(r.statut, 'ok'); assert.equal(r.nombre_de_resultats, 1); assert.equal(r.resultats[0].adresse, '40 Rue Laffitte'); assert.equal(r.resultats[0].protection, 'Protégé par le PLU');
  r = await W.recherche({ commune: 'Paris 9e', tri: 'annee', ordre: 'croissant' }, 'x.test'); assert.deepEqual(r.resultats.map(x => x.annee_construction), [1880, 1890, 1975]);
  r = await W.recherche({ commune: 'Paris 9e', dpe: 'fg' }, 'x.test'); assert.equal(r.nombre_de_resultats, 1);
  r = await W.recherche({ commune: 'Paris 9e', protege: true }, 'x.test'); assert.equal(r.nombre_de_resultats, 1);
  r = await W.recherche({ commune: 'Paris 9e', vacance_min: 3 }, 'x.test'); assert.equal(r.nombre_de_resultats, 1);
  assert.equal((await W.recherche({ commune: 'Paris' }, 'x.test')).statut, 'préciser l\'arrondissement');
  assert.equal((await W.recherche({ commune: 'Lyon' }, 'x.test')).statut, 'commune inconnue');
  globalThis.fetch = vrai; }
// fiche pré-remplie : les préréglages du worker sont ceux de static/fiche.html, et les clés transmises sont des clés que la fiche accepte
{ const fiche = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'static', 'fiche.html'), 'utf8');
  const lit = re => { const m = re.exec(fiche); assert.ok(m, 'introuvable dans la fiche : ' + re); return new Function('return ' + m[1])(); };
  assert.deepEqual(W.F_PRE, lit(/var TV_PRE=(\{.*?\}\});/));
  assert.deepEqual(W.F_SO, lit(/var TV_SO=(\[\[.*?\]\]);/).map(x => x[0]));
  const SKT = lit(/var SKT=(\[\[.*?\]\]),SKTN/); assert.deepEqual([W.F_ENV.entretien, W.F_ENV.fenetres_toiture, W.F_ENV.complete], SKT.map(x => x[3]));
  assert.equal(W.F_FV, lit(/var FV=(\d+);/));
  const KU = lit(/KU=('[^']*')/), KS = lit(/KS=('[^']*')/), KC = lit(/KC=('[^']*')/);
  const KV = new Function('KU', 'KS', 'KC', 'return ' + /var KV=(new RegExp\([\s\S]*?\$'\)),/.exec(fiche)[1])(KU, KS, KC);
  const tout = W.ficheV({ travaux: 'rehabiliter', enveloppe: 'fenetres_toiture', programme_actuel: 'logements', programme_futur: 'bureaux', programme_rez_de_chaussee: 'commerce', surface_m2: 1200, prix_achat_m2: 9000, loyer_m2_mois: 40, hausse_loyer_pct: 15, annee_construction: 1900, niveaux: 6, budget_max_eur: 3e6, carbone_max_t: 200, deperditions_max_kwh_m2: 80, retour_max_ans: 25, conformite_erp_eur_m2: 200 });
  assert.ok(tout.V); for (const k of Object.keys(tout.V)) assert.ok(KV.test(k), 'clé refusée par la fiche : ' + k);
  assert.equal(Object.values(W.F_NUM).length, 10);
  assert.deepEqual([tout.V.tv_mur, tout.V.tv_pi, tout.V.tv_pc, tout.V.tv_hui, tout.V.tv_clo, tout.V.pg_act, tout.V.pg_et, tout.V.pg_rdc, tout.V.sk_h_rehab, tout.V.tv_erp], [20, 0, 100, 100, 100, 'log', 'bur', 'com', 15, 200]);
  const demo = W.ficheV({ travaux: 'demolir_reconstruire', enveloppe: 'entretien' }).V; assert.deepEqual([demo.tv_pi, demo.tv_pc, demo.tv_hui], [100, 100, 100]);          // enveloppe complète imposée
  const reno = W.ficheV({ travaux: 'rafraichir' }).V; assert.deepEqual([reno.tv_pi, reno.tv_pc, reno.tv_hui, reno.tv_clo], [0, 0, 50, 50]);
  assert.ok(W.ficheV({ travaux: 'tout casser' }).erreurs); assert.ok(W.ficheV({ hausse_loyer_pct: 10 }).erreurs); assert.ok(W.ficheV({ surface_m2: -5 }).erreurs); assert.ok(W.ficheV({ programme_futur: 'sans_loyer' }).erreurs);
  assert.deepEqual(W.ficheV({}).V, {});
  const h = W.ficheHash({ pg_et: 'bur', surf: 1200 }); assert.match(h, /^#h=[\w-]+$/);
  assert.deepEqual(JSON.parse(Buffer.from(h.slice(3).replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('utf8')), { v: 2, V: { pg_et: 'bur', surf: 1200 }, O: {} });
  const LAB = lit(/var LAB=(\[\[[\s\S]*?\]\]),LAB_E/); assert.deepEqual(Object.values(W.F_LAB).map(x => [x[0], x[1].length]), LAB.map(L => [L[0], L[2].length]));
  const lb = W.ficheV({ label_breeam: 'Very Good', label_hqe: 'excellent', label_wiredscore: 'platinum' }).V; assert.deepEqual([lb.ob_l_bre, lb.ob_l_hqe, lb.ob_l_wir], [3, 3, 4]); for (const k of Object.keys(lb)) assert.ok(KV.test(k), k); assert.ok(W.ficheV({ label_breeam: 'or' }).erreurs);
  assert.ok(W.TOOLS.some(t => t.name === 'fiche_paris_graphie')); }

console.log('worker : 7 groupes de tests passés');
