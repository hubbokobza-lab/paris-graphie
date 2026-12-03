// Tests du worker, sans réseau : node api-worker/test.mjs (lancé par le robot avant chaque déploiement).
// Les fonctions internes sont lues en ajoutant une ligne d'export à une copie du fichier.
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'worker.js'), 'utf8');
const f = join(mkdtempSync(join(tmpdir(), 'pg-')), 'w.mjs');
writeFileSync(f, src + '\nexport { classer, valeurs, parcelle, OPENAPI, TOOLS };\n');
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
{ const O = W.OPENAPI('x.test'); assert.equal(O.openapi, '3.1.0'); for (const p of ['/adresse', '/adresses', '/voie', '/sources']) assert.ok(O.paths[p], p);
  assert.deepEqual(W.TOOLS.map(t => t.name), ['immeuble_paris', 'immeubles_paris', 'voie_paris_graphie', 'sources_paris_graphie']);
  for (const t of W.TOOLS) assert.equal(t.inputSchema.type, 'object'); }
console.log('worker : 5 groupes de tests passés');
