// Tests du worker, sans réseau : node api-worker/test.mjs (lancé par le robot avant chaque déploiement).
// Les fonctions internes sont lues en ajoutant une ligne d'export à une copie du fichier.
import { readFileSync, writeFileSync, mkdtempSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'worker.js'), 'utf8');
const ICI = dirname(fileURLToPath(import.meta.url)), f = join(mkdtempSync(join(tmpdir(), 'pg-')), 'w.mjs');
copyFileSync(join(ICI, 'fiche-calc.js'), join(dirname(f), 'fiche-calc.js'));
writeFileSync(f, src + '\nexport { classer, valeurs, parcelle, OPENAPI, TOOLS, recherche, ficheV, ficheHash, F_PRE, F_SO, F_ENV, F_FV, F_NUM, F_LAB, F_PRI, bilanCalc, ficheP };\n');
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
  assert.deepEqual(W.TOOLS.map(t => t.name), ['immeuble_paris', 'immeubles_paris', 'voie_paris_graphie', 'recherche_paris_graphie', 'fiche_paris_graphie', 'bilan_paris_graphie', 'sources_paris_graphie']);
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
  assert.equal(Object.values(W.F_NUM).length, 21); for (const x of Object.values(W.F_NUM)) assert.ok(KV.test(x[0]), 'clé refusée par la fiche : ' + x[0]); assert.ok(KV.test('sk_pri'));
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

// 8. bilan calculé : le module fabriqué est à jour avec la fiche, et rend les chiffres de la fiche
{ const { fabrique } = await import(pathToFileURL(join(ICI, 'build-calc.mjs')).href);
  assert.equal(readFileSync(join(ICI, 'fiche-calc.js'), 'utf8'), fabrique(), 'api-worker/fiche-calc.js n\'est plus à jour avec static/fiche.html : relancer node api-worker/build-calc.mjs');
  const { creer } = await import(pathToFileURL(join(dirname(f), 'fiche-calc.js')).href);
  // immeuble d'essai : 300 m² d'emprise, 6 niveaux, 1900, 14 logements ; loyers de référence simulés (28 €/m²)
  const st = { per: 80, lib: 50, emp: 300, pl: 1800, h: 18, hmax: 21, ep: 7.5, epr: 10, hb: 21, lon: 30, ori: [15, 10, 15, 0], gsm: 1100 };
  const A = { carte: 'https://x.test/?b=2.370000,48.850000', adresse: '5 rue d\'Essai', commune: 'Paris' }, C = { p: { sdp: 1260, sdp0: 1080, sdp1: 1440, nb: 1, nlog: 14, struct: st }, b: [2.37, 48.85, 1900, 6, 1, 'Résidentiel', 'Paris 11e'], gpx: false };
  const lit = u => Promise.resolve({ ok: true, json: () => Promise.resolve({ results: /select=annee/.test(u) ? [{ annee: 2026 }] : ['Avant 1946', '1946-1970', '1971-1990', 'Apres 1990'].flatMap(ep => [1, 2, 3, 4].flatMap(pi => ['meublé', 'non meublé'].map(m => ({ nom_quartier: 'Essai', piece: pi, epoque: ep, meuble_txt: m, ref: 28, max: 33.6, min: 19.6 })))) }) });
  // l'ouverture sans affichage rend ce que rend la fiche entière, avec et sans réglages
  const cle = S => JSON.stringify(S.E.R.map(r => [r.sc, r.pg, r.th, Math.round(r.op), r.ti, r.ret, r.co2, r.ene, r.rn]));
  for (const h of ['', W.ficheHash({ pm2: 9000, sk_h_rehab: 40, taux: 4, dur: 20, app: 6e6 })]) { const a = creer(), b = creer(); await a.ouvre(W.ficheP(A, C), h, lit); await b.ouvreComplet(W.ficheP(A, C), h, lit); assert.equal(cle(a.solveur()), cle(b.solveur())); }
  // sans prix d'achat : coûts seulement, aucun prix proposé (jamais de donnée de vente)
  const R0 = await W.bilanCalc(W.ficheP(A, C), {}, lit); assert.equal(R0.statut, 'ok'); assert.equal(R0.hypotheses.prix_achat_m2.valeur, undefined); assert.equal(R0.solveur.plus_rentable, undefined);
  assert.equal(R0.solveur.moins_cher.cout_operation_eur, 2519000); assert.equal(R0.solveur.moins_cher.dont_couches_echues_a_remplacer_eur, 1372000); assert.deepEqual(R0.solveur.moins_cher.non_calcule_il_manque, ['le prix d\'achat au m²']);
  assert.ok(!/dvf|mutation/i.test(JSON.stringify(R0)));
  // avec un prix d'achat : chiffres relevés sur la fiche à l'écran pour le même immeuble
  const R1 = await W.bilanCalc(W.ficheP(A, C), W.ficheV({ prix_achat_m2: 10500 }).V, lit); assert.equal(R1.hypotheses.loyer_m2_mois.valeur, 28);
  assert.deepEqual([R1.reglage.resultat.cout_operation_eur, R1.reglage.resultat.tri_pct, R1.reglage.resultat.rendement_net_pct], [2519000, 1.7, 1.9]);
  assert.deepEqual([R1.solveur.plus_rentable.programme, R1.solveur.plus_rentable.tri_pct, R1.solveur.plus_rentable.loyer_retenu_m2_mois], ['Programme actuel (logements), entretien seul', 1.7, 28]);
  assert.equal(R1.solveur.conseil.travaux, 'rafraichir'); assert.equal(R1.solveur.plus_rentable.loyers_d_equilibre[0].loyer_m2_mois, 43.1);
  // PLU de Paris, zone UG, art. UG.1.4.1 : la surface d'habitation d'un terrain ne peut pas diminuer. Un immeuble de logements ne se voit donc pas proposer
  // de conversion en bureaux ; si l'appelant la règle lui-même, elle est chiffrée, signalée et écartée du solveur. Hors Paris et pour un immeuble de bureaux, rien ne change.
  const pgs = R => [...new Set(R.scenarios.map(x => x.programme.split(',')[0]))];
  assert.equal(R1.scenarios.length, 7); assert.deepEqual(pgs(R1), ['Programme actuel (logements)']);
  const Rb = await W.bilanCalc(W.ficheP(A, C), W.ficheV({ prix_achat_m2: 10500, programme_futur: 'bureaux' }).V, lit); assert.deepEqual(pgs(Rb), ['Programme actuel (logements)', 'Conversion en bureaux']);
  assert.match(Rb.reglage.resultat.programme, /^Conversion en bureaux/); assert.ok(Rb.reglage.resultat.alertes.some(a => /UG\.1\.4\.1/.test(a.alerte) && /regles-urbanisme\.paris\.fr/.test(a.source)));
  for (const k of ['plus_rentable', 'plus_rapide_a_etre_rentable', 'moins_cher', 'conseil']) if (Rb.solveur[k]) assert.match(Rb.solveur[k].programme, /^Programme actuel/, k);
  assert.equal((await W.bilanCalc(W.ficheP(A, { ...C, gpx: true }), { pm2: 10500 }, lit)).scenarios.length, 14);
  assert.deepEqual(pgs(await W.bilanCalc(W.ficheP(A, { ...C, p: { ...C.p, nlog: 0 }, b: [2.37, 48.85, 1900, 6, 1, 'Tertiaire', 'Paris 11e'] }), { pm2: 10500 }, lit)), ['Programme actuel (bureaux)', 'Conversion en logements']);
  // autres prescriptions du PLU de Paris sur les destinations, rattachées à l'immeuble par la carte (C.b[7] zone, C.b[8] codes)
  { const im = (usage, nlog, ds, zo = 'UG') => W.ficheP(A, { ...C, p: { ...C.p, nlog }, b: [2.37, 48.85, 1900, 6, 1, usage, 'Paris 11e', zo, ds] });
    const bil = async (usage, nlog, ds, a = {}, zo) => W.bilanCalc(im(usage, nlog, ds, zo), W.ficheV({ prix_achat_m2: 10500, ...a }).V, lit), al = R => R.reglage.resultat.alertes.map(x => x.alerte).join(' | ');
    // secteur non soumis à UG.1.4.1 : la protection de l'habitation ne s'y applique pas ; hors zone UG non plus
    assert.deepEqual(pgs(await bil('Résidentiel', 14, ['x141'])), ['Programme actuel (logements)', 'Conversion en bureaux']);
    assert.deepEqual(pgs(await bil('Résidentiel', 14, [], {}, 'UGSU')), ['Programme actuel (logements)', 'Conversion en bureaux']);
    // maisons et villas : pas de bureaux, même là où UG.1.4.1 ne s'applique pas ; réglés à la main, ils sont signalés et écartés
    assert.deepEqual(pgs(await bil('Résidentiel', 14, ['x141', 'smv'])), ['Programme actuel (logements)']);
    const Rs = await bil('Résidentiel', 14, ['x141', 'smv'], { programme_futur: 'bureaux' }); assert.match(al(Rs), /UG\.1\.1\.2/); assert.match(Rs.solveur.conseil.programme, /^Programme actuel/);
    // voie à protection du commerce, immeuble de commerce : les conversions gardent le rez-de-chaussée commercial
    assert.deepEqual(pgs(await bil('Commerce', 0, ['pca'])), ['Programme actuel (commerce)', 'Conversion en logements', 'Conversion en bureaux']);
    assert.ok((await bil('Commerce', 0, ['pca'])).scenarios.filter(x => /^Conversion/.test(x.programme)).every(x => /rez-de-chaussée commercial gardé/.test(x.programme)));
    const Rl = await bil('Commerce', 0, ['pca'], { programme_futur: 'logements' }); assert.match(al(Rl), /UG\.1\.4\.2, 1°\) : un local/); assert.match(Rl.solveur.conseil.programme, /^Programme actuel|gardé/);
    // immeuble de logements sur une voie protégée, reconstruit : le rez-de-chaussée sur rue doit être commercial (alerte, sans exclusion)
    assert.match(al(await bil('Résidentiel', 14, ['pca'], { travaux: 'demolir_reconstruire' })), /UG\.1\.4\.2, 1°, a\)/);
    // grand magasin, sites protégés : pas de conversion
    assert.deepEqual(pgs(await bil('Commerce', 0, ['gdm'])), ['Programme actuel (commerce)']);
    // grand magasin classé en bureaux par les données d'usage : aucune conversion non plus ; réglée à la main, elle est signalée et écartée. Vers le commerce, rien à signaler
    assert.deepEqual(pgs(await bil('Tertiaire', 0, ['gdm'])), ['Programme actuel (bureaux)']);
    assert.deepEqual(pgs(await bil('Résidentiel', 14, ['x141', 'gdm'])), ['Programme actuel (logements)']);
    const Rg = await bil('Tertiaire', 0, ['gdm'], { programme_futur: 'logements' }); assert.match(al(Rg), /UG\.1\.4\.2, 2°.*par prudence/); assert.match(Rg.solveur.conseil.programme, /^Programme actuel/);
    assert.doesNotMatch(al(await bil('Tertiaire', 0, ['gdm'], { programme_futur: 'commerce' })), /UG\.1\.4\.2, 2°/);
    for (const c of ['pai', 'pep', 'ess']) assert.deepEqual(pgs(await bil('Tertiaire', 0, [c])), ['Programme actuel (bureaux)'], c);
    // mixité sociale : la conversion de bureaux en logements reste proposée, avec la part de logement social à compter
    const Rz = await bil('Tertiaire', 0, ['zh'], { programme_futur: 'logements' }); assert.match(al(Rz), /UG\.1\.5\.1\), zone d'hyper-déficit en logement social : 50 %/);
    assert.match(al(await bil('Tertiaire', 0, ['zd'], { programme_futur: 'logements' })), /35 %/); assert.match(al(await bil('Résidentiel', 14, ['zn'], { travaux: 'demolir_reconstruire' })), /30 %.*bail réel solidaire/);
    assert.doesNotMatch(al(await bil('Résidentiel', 14, ['zh'])), /UG\.1\.5\.1/);                    // travaux légers, sans conversion : rien à signaler
    // emplacement réservé pour logements : l'obligation propre à l'emplacement remplace la règle générale
    const Rr = al(await bil('Tertiaire', 0, ['zd', 'rl:LS 100-60'], { programme_futur: 'logements' })); assert.match(Rr, /« LS 100-60 » \(art\. UG\.1\.5\.2\).*100 % au moins.*60 % au moins.*logement locatif social/); assert.doesNotMatch(Rr, /UG\.1\.5\.1/);
    assert.match(al(await bil('Tertiaire', 0, ['rl:LS *'], { programme_futur: 'logements' })), /annexe V/);
    // secteur de développement de l'habitation : grande restructuration de bureaux sans logement
    assert.match(al(await bil('Tertiaire', 0, ['sdh'], { travaux: 'rehabiliter', surface_m2: 6000 })), /UG\.1\.4\.1, 3°/);
    assert.doesNotMatch(al(await bil('Tertiaire', 0, ['sdh'], { travaux: 'rehabiliter', surface_m2: 3000 })), /UG\.1\.4\.1, 3°/);
    assert.doesNotMatch(al(await bil('Tertiaire', 0, ['sdh'], { surface_m2: 6000 })), /UG\.1\.4\.1, 3°/);
    // hors Paris, les codes éventuels sont ignorés
    assert.equal((await W.bilanCalc(W.ficheP(A, { ...C, gpx: true, b: [2.37, 48.85, 1900, 6, 1, 'Résidentiel', 'Montreuil', '', ['smv']] }), { pm2: 10500 }, lit)).scenarios.length, 14); }
  // emprunt, hausse de loyer et priorité passent par les mêmes clés que la fiche
  const v2 = W.ficheV({ prix_achat_m2: 10500, hausse_loyer_rehabiliter_pct: 60, taux_emprunt_pct: 4, duree_emprunt_ans: 20, apport_eur: 6e6, duree_detention_ans: 15, priorite: 'rentabilite' }).V;
  assert.deepEqual(v2, { pm2: 10500, sk_h_rehab: 60, taux: 4, dur: 20, app: 6e6, tv_hz: 15, sk_pri: 1 });
  const R2 = await W.bilanCalc(W.ficheP(A, C), v2, lit); assert.equal(R2.solveur.priorite, 'rentabilite'); assert.equal(R2.reglage.resultat.duree_de_detention_ans, 15); assert.ok(R2.reglage.resultat.emprunt_eur > 0 && R2.reglage.resultat.tri_sans_emprunt_pct != null);
  assert.ok(W.ficheV({ priorite: 'vitesse' }).erreurs); assert.ok(W.ficheV({ taux_emprunt_pct: 80 }).erreurs);
  // hors Paris, ou loyers de référence injoignables : le calcul rend les coûts et dit ce qui manque
  const R3 = await W.bilanCalc(W.ficheP(A, C), { pm2: 10500 }, () => Promise.reject(new Error('hors ligne'))); assert.equal(R3.statut, 'ok'); assert.equal(R3.hypotheses.loyer_m2_mois.valeur, undefined); assert.ok(R3.reglage.resultat.non_calcule_il_manque.includes('le loyer')); }

// 9. adresse empilée (liens relatifs ajoutés les uns aux autres, Search Console déc. 2026) : 404, jamais une page
for (const p of ['/__archicad/paris-2e/paris-12e/94/92/', '/api/93/paris-15e/', '/v1/adresse/paris-2e/', '/sources/93/']) {
  const r = await W.default.fetch(new Request('https://x.test' + p), undefined, undefined);
  assert.equal(r.status, 404, p); assert.match(r.headers.get('content-type'), /json/, p); }
console.log('worker : 9 groupes de tests passés');
