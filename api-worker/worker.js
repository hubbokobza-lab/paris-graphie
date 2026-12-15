// API Paris-graphie (Bouchaud Architectes) : lit les fichiers publiés du site (Paris à la racine, cartes du Grand Paris dans 92/ 93/ 94/).
// gp.json (racine) : cartes, origine des coordonnées de chacune et routage des adresses (code INSEE ou code postal → carte).
import { creer, EMPREINTE } from './fiche-calc.js';
const SITE = 'https://paris-graphie.bouchaudarchitectes.com/';
const KY = 110574;
const CORS = { 'access-control-allow-origin': '*', 'access-control-allow-methods': 'GET, POST, OPTIONS', 'access-control-allow-headers': 'content-type, mcp-session-id, mcp-protocol-version' };
const J = (o, st = 200, cache = true, joli = false) => new Response(JSON.stringify(o, null, joli ? 1 : 0), { status: st, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': cache && st === 200 ? 'public, max-age=3600' : 'no-store', ...CORS } });

async function site(path, ttl = 3600) {          // fichier publié (parfois compressé en gzip sans en-tête)
  const r = await fetch(SITE + path, { cf: { cacheTtl: ttl, cacheEverything: true } });
  if (!r.ok) return null;
  const b = new Uint8Array(await r.arrayBuffer());
  const txt = (b[0] === 0x1f && b[1] === 0x8b) ? await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).text() : new TextDecoder().decode(b);
  try { return JSON.parse(txt); } catch (e) { return null; }          // fichier absent : Pages rend la page d'accueil (HTML) au lieu d'une erreur 404
}
const slug = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const nz = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();

// mémoire de l'instance : seule une lecture réussie est gardée, 10 minutes (un échec passager ne fige pas « Paris seul »)
const MEM = {}, TTL = 600000;
async function memo(k, f) {
  const m = MEM[k]; if (m && Date.now() - m.t < TTL) return m.v;
  const v = await f(); if (v) MEM[k] = { t: Date.now(), v }; return v;
}
const GP0 = { cartes: { '75': { nom: 'Paris', dossier: '', lon0: 2.2255, lat0: 48.8162 } }, routage: { par_insee: {}, par_code_postal: {}, codes_postaux_ambigus: {} } };
const gp = async () => await memo('gp', () => site('gp.json')) || GP0;
function carteDe(J, p) {
  const R = J.routage, c = String(p.citycode || '');
  if (c.startsWith('751')) return '75';
  return R.par_insee[c] || (p.postcode && !R.codes_postaux_ambigus[p.postcode] && R.par_code_postal[p.postcode]) || null;
}
// ---------- géocodage (IGN) : classement des réponses, contrôle de la commune et du périmètre
const ABRV = { bd: 'boulevard', bld: 'boulevard', boul: 'boulevard', av: 'avenue', ave: 'avenue', r: 'rue', pl: 'place', fg: 'faubourg', fbg: 'faubourg', st: 'saint', ste: 'sainte', sq: 'square', imp: 'impasse', pass: 'passage', all: 'allee', che: 'chemin', rte: 'route' };
const VIDES = new Set(['de', 'du', 'des', 'la', 'le', 'les', 'd', 'l', 'a', 'au', 'aux', 'et', 'en', 'sur', 'sous']);
const NEUTRES = new Set(['paris', 'france', 'cedex', 'bis', 'ter', 'quater', 'arrondissement', 'arr', 'e', 'er', 'eme', 'ieme', 'ier']);
const mots = z => z.split(' ').filter(Boolean);
// Classe les réponses du géocodeur pour une saisie. La voie écrite telle quelle l'emporte, puis la commune écrite :
// la commune se lit après la dernière virgule, sinon dans ce qui reste une fois la voie retirée (« 5 rue de Paris, Montreuil »
// désigne Montreuil, pas la rue de Montreuil à Paris).
function classer(q, F, q0 = q) {
  const i = q.lastIndexOf(','), zq = ' ' + nz(q) + ' ', z0 = ' ' + nz(q0) + ' ', zh = i >= 0 ? ' ' + nz(q.slice(i + 1)) + ' ' : null;
  return F.map((f, k) => {
    const p = f.properties || {}, st = nz(p.street || (p.type === 'street' ? p.name : '') || ''), ci = nz(p.city || '#');
    const contig = !!st && zq.includes(' ' + st + ' ');
    const reste = zh || (contig ? zq.replace(' ' + st + ' ', ' ') : zq);
    const ville = reste.includes(' ' + ci + ' ') || (!!p.postcode && reste.includes(' ' + p.postcode + ' ')) || (String(p.citycode || '').startsWith('751') && reste.includes(' paris '));
    const sig = mots(st).slice(1).filter(w => w.length > 2 && !VIDES.has(w));          // mots propres de la voie (sans « rue », « avenue »…)
    const voie = !sig.length || sig.some(w => z0.includes(' ' + w + ' '));          // jugé sur la saisie d'origine
    return { f, p, k, st, ci, contig, ville, voie, reste, rang: 2 * contig + ville };
  }).sort((a, b) => b.rang - a.rang || a.k - b.k);
}
const ign = (t, plus = '') => fetch('https://data.geopf.fr/geocodage/search?limit=10&index=address' + plus + '&q=' + encodeURIComponent(t), { cf: { cacheTtl: 86400, cacheEverything: true } }).then(r => r.json()).catch(() => null);
// Renvoie { p, carte, score } ou { hors: libellé } (adresse reconnue hors du périmètre) ou null (introuvable).
async function geocode(q) {
  const J = await gp();
  const qa = q.replace(/[A-Za-zÀ-ÿ]+\.?/g, w => ABRV[nz(w)] || w);   // bd → boulevard, st → saint
  const essai = async t => {
    const r = await ign(t), C = classer(t, (r && r.features || []).slice(), qa);
    const tete = C[0];
    const c = C.find(x => x.voie && (x.p.score || 0) >= 0.35 && carteDe(J, x.p));
    if (tete && tete.ville && tete.voie && !carteDe(J, tete.p) && (!c || tete.rang > c.rang)) return { hors: tete.p.label };   // la commune écrite est hors périmètre
    if (!c) return null;
    if (!c.ville) {          // un nom de commune étranger au résultat traîne dans la saisie (« Lyon 1 rue de la République »)
      const pris = new Set([...(t.includes(',') ? [] : mots(c.st)), ...mots(c.ci)]);   // après une virgule, tout le reste est la commune (« 1 rue de Lyon, Lyon »)
      const L = mots(c.reste).filter(w => !/\d/.test(w) && w.length > 2 && !VIDES.has(w) && !NEUTRES.has(w) && !pris.has(w)).join(' ');
      if (L) {
        const m = await ign(L, '&type=municipality');
        const h = (m && m.features || []).find(f => nz(f.properties.city || f.properties.name || '') === L && (f.properties.score || 0) > 0.8);
        if (h && !carteDe(J, h.properties)) return { hors: h.properties.label || h.properties.city };
      }
    }
    const autres = c.ville ? [] : [...new Set(C.filter(x => x !== c && x.voie && x.rang === c.rang && x.st === c.st && x.ci !== c.ci && carteDe(J, x.p)).map(x => x.p.city))].slice(0, 6);
    return { p: c.p, carte: carteDe(J, c.p), score: c.p.score, autres };
  };
  const g = await essai(qa);
  return g || (/paris|750\d\d|\b9[1-5]\d{3}\b/i.test(q) ? null : await essai(qa + ', Paris'));
}
const base = (J, c) => SITE + J.cartes[c].dossier;
const INDEX = {};
async function voieSlug(street, c = '75', city = '') {
  const J = await gp();
  const I = INDEX[c] = await memo('voies' + c, () => site(J.cartes[c].dossier + 'api/voies.json'));
  const z = nz(street), cz = nz(city);
  const v = I && (I.voies.find(x => nz(x[0]) === z && (!x[2] || !cz || nz(x[2]) === cz)) || I.voies.find(x => nz(x[0]) === z));
  return v ? v[1] : (c === '75' ? slug(street) : slug(city) + '--' + slug(street));
}
// fichier d'une voie : à Paris api/voies/<id>.json ; dans les cartes du Grand Paris, la voie est dans un paquet api/lots/<paquet>.json
// (index : [voie, id, commune, paquet]), regroupement imposé par la limite de 20 000 fichiers de Cloudflare Pages
async function voieData(street, c = '75', city = '') {
  const J = await gp(), d = J.cartes[c].dossier, id = await voieSlug(street, c, city);
  if (c === '75') return await site(d + 'api/voies/' + id + '.json');
  const v = INDEX[c] && INDEX[c].voies.find(x => x[1] === id); if (!v || !v[3]) return null;
  const L = await site(d + 'api/lots/' + v[3] + '.json'), V = L && L.voies[id]; if (!V) return null;
  const { voies, ...meta } = L; return Object.assign({ voie: V.voie }, meta, V);
}
async function walk(lon, lat, c = '75') {
  const J = await gp(), K = J.cartes[c], LON0 = K.lon0, LAT0 = K.lat0, KX = 111320 * Math.cos(LAT0 * Math.PI / 180);
  const G = await site(K.dossier + 'gares.json'); if (!G) return [];
  const x = (lon - LON0) * KX, y = (lat - LAT0) * KY;
  const C = G.filter(g => /Métro|RER/.test(g[2])).map(g => [Math.hypot(g[0] - x, g[1] - y), g]).sort((a, b) => a[0] - b[0]).slice(0, 4);
  const R = await Promise.all(C.map(async ([d, g]) => {
    const glo = LON0 + g[0] / KX, gla = LAT0 + g[1] / KY;
    try {
      const r = await fetch(`https://data.geopf.fr/navigation/itineraire?resource=bdtopo-osrm&profile=pedestrian&optimization=shortest&start=${lon},${lat}&end=${glo.toFixed(6)},${gla.toFixed(6)}&distanceUnit=meter&timeUnit=minute&getSteps=false&geometryFormat=polyline`, { cf: { cacheTtl: 86400, cacheEverything: true } }).then(r => r.json());
      if (r && r.distance > 0) return { station: g[2], distance_a_pied_m: Math.round(r.distance), temps_a_pied_min: Math.max(1, Math.round(r.distance / 75)), calcul: 'itinéraire piéton IGN' };
    } catch (e) {}
    return { station: g[2], distance_a_pied_m: Math.round(d * 1.3), temps_a_pied_min: Math.max(1, Math.round(d * 1.3 / 75)), calcul: 'estimation (vol d\'oiseau × 1,3)' };
  }));
  return R.sort((a, b) => a.distance_a_pied_m - b.distance_a_pied_m).slice(0, 3);
}

// identifiant du Référentiel national des bâtiments (RNB) : bâtiment le plus proche du point, 10 m au plus
async function rnb(lon, lat) {
  try {
    const r = await fetch(`https://rnb-api.beta.gouv.fr/api/alpha/buildings/closest/?point=${lat},${lon}&radius=10`, { signal: AbortSignal.timeout(2500), cf: { cacheTtl: 604800, cacheEverything: true } }).then(r => r.ok ? r.json() : null);
    const b = r && r.results && (r.results.find(x => x.status === 'constructed') || r.results[0]);
    return b && b.rnb_id || null;
  } catch (e) { return null; }
}
async function adresse(q, opts = {}) {
  const G = await geocode(q), J = await gp();
  if (G && G.hors) return { saisie: q, statut: 'hors périmètre', adresse_reconnue: G.hors, perimetre: 'Paris et Métropole du Grand Paris (130 communes)' };
  if (!G || !(G.p.street || G.p.type === 'street')) return { saisie: q, statut: 'adresse introuvable à Paris et dans la Métropole du Grand Paris' };
  const g = Object.assign({}, G.p), c = G.carte, B = base(J, c);
  if (!g.street) g.street = g.name;
  if (!g.housenumber) {          // le géocodeur n'a rendu que la voie : le numéro saisi est cherché dans les données de la voie
    const m = nz(q).match(/^(\d+)\s*(bis|ter|quater|b|t|q)?\b/); if (m) { g.housenumber = m[1] + (m[2] ? ' ' + m[2] : ''); g.label = m[1] + (m[2] ? ' ' + ({ b: 'bis', t: 'ter', q: 'quater' }[m[2]] || m[2]) : '') + ' ' + g.label; }
  }
  const V = await voieData(g.street, c, g.city);
  if (!V) return { saisie: q, statut: 'voie absente des données', voie: g.street };
  const num = String(g.housenumber || '').toLowerCase().trim().replace(/^(\d+)\s*(bis|ter|quater|b|t|q)?$/, (m, n, s) => n + (s ? ' ' + ({ b: 'bis', t: 'ter', q: 'quater' }[s] || s) : ''));
  let k = V.numeros[num], approx = false;
  if (k == null && g.housenumber) {           // numéro absent : le plus proche du même côté
    const n0 = parseInt(g.housenumber); let bd = 1e9;
    for (const [n, b] of Object.entries(V.numeros)) { const d = Math.abs(parseInt(n) - n0); if ((parseInt(n) - n0) % 2 === 0 && d < bd) { bd = d; k = b; } }
    if (bd > 6) k = null; else approx = true;
  }
  if (k == null) { const n0 = parseInt(g.housenumber), P = isFinite(n0) ? Object.keys(V.numeros).sort((a, b) => Math.abs(parseInt(a) - n0) - Math.abs(parseInt(b) - n0)).slice(0, 4) : [];
    return { saisie: q, statut: 'aucun bâtiment rattaché à cette adresse', adresse: g.label, ...(P.length ? { numeros_les_plus_proches: P } : {}) }; }
  const row = Object.fromEntries(V.champs.map((c, i) => [c, V.batiments[k][i]]).filter(([, v]) => v !== null && v !== ''));
  const out = { saisie: q, statut: approx ? 'ok (numéro voisin)' : 'ok', adresse: g.label, commune: g.city, territoire: J.cartes[c].nom, geocodage: { score: Math.round((G.score || 0) * 100) / 100, source: 'IGN Géoplateforme' },
    batiment: Number(k), echelle: 'bâtiment', carte: B + '?b=' + row.lon + ',' + row.lat, indicateurs: row, valeurs: valeurs(row) };
  const par = parcelle(V, k);
  if (opts.calc) out._calc = V.calculs ? { p: V.calculs.parcelles[(par && par.reference) || 'b' + k] || V.calculs.parcelles['b' + k] || null, b: V.calculs.batiments[k] || null, gpx: c !== '75' } : null;
  if (par) { out.echelle = 'parcelle (« parcelle » réunit tous ses bâtiments ; « indicateurs » et « valeurs » décrivent le bâtiment situé à l\'adresse)'; out.parcelle = opts.court ? (({ liste, ...p }) => p)(par) : par; }
  else out.echelle = 'bâtiment (la carte présente par défaut la parcelle, qui peut réunir plusieurs bâtiments)';
  if (G.autres && G.autres.length) out.autres_communes_possibles = { note: 'Commune non précisée dans la saisie : cette voie existe aussi dans d\'autres communes. Préciser la commune après une virgule.', communes: G.autres };
  const [W, idr] = await Promise.all([opts.walk !== false && row.lon ? walk(row.lon, row.lat, c) : null, !opts.court && row.lon ? rnb(row.lon, row.lat) : null]);
  if (!opts.court) { const I = { rnb: idr, rnb_fiche: idr ? 'https://rnb.beta.gouv.fr/carte?q=' + idr : null, bdnb: out.valeurs.identifiant_bdnb || null, parcelle: par && par.reference || null }; if (I.rnb || I.bdnb || I.parcelle) out.identifiants = Object.fromEntries(Object.entries(I).filter(([, v]) => v)); }
  if (W) out.metro_rer_a_pied = W;
  out.sources = 'https://' + opts.host + '/sources';
  out.editeur = 'Paris-graphie, Bouchaud Architectes (https://www.bouchaudarchitectes.com/hors-piste/paris-graphie)';
  out.avertissement = 'Données ouvertes, rattachements approximatifs ; surface de plancher et indice de vacance sont des estimations. Vérifier sur les sources.';
  return out;
}

// parcelle cadastrale du bâtiment k et bilan de tous ses bâtiments, comme la fiche de la carte
// (un bâtiment est rattaché à la parcelle qui couvre la plus grande part de son emprise)
function parcelle(V, k) {
  const iP = V.champs.indexOf('Parcelle cadastrale'), id = iP >= 0 && V.batiments[k] ? V.batiments[k][iP] : null;
  if (!id) return null;
  const L = (V.parcelles && V.parcelles[id] || [k]).filter(b => V.batiments[b]);
  if (!L.some(b => String(b) === String(k))) L.unshift(k);
  const R = L.map(b => { const row = Object.fromEntries(V.champs.map((c, i) => [c, V.batiments[b][i]])); return { b, row, v: valeurs(row) }; });
  const som = f => { let t = 0, n = 0; for (const x of R) if (x.v[f] != null) { t += x.v[f]; n++; } return n ? Math.round(t) : null; };
  const ext = (f, g) => { const A = R.map(x => x.v[f]).filter(v => v != null); return A.length ? g(...A) : null; };
  const ct = Number(R[0].row['Contenance de la parcelle (m²)']) || null, emp = som('emprise_au_sol_m2');
  const P = {
    reference: id, section: id.slice(8, 10).replace(/^0/, ''), numero: id.slice(10).replace(/^0+/, ''), code_commune: id.slice(0, 5),
    contenance_m2: ct, nombre_de_batiments: R.length, emprise_batie_m2: emp, part_batie: ct && emp != null ? Math.min(1, Math.round(emp / ct * 100) / 100) : null,
    surface_plancher_min_m2: som('surface_plancher_min_m2'), surface_plancher_max_m2: som('surface_plancher_max_m2'),
    annee_construction_min: ext('annee_construction', Math.min), annee_construction_max: ext('annee_construction', Math.max),
    hauteur_maximale_m: ext('hauteur_maximale_m', Math.max), niveaux_max: ext('niveaux', Math.max),
    cadastre: 'https://cadastre.data.gouv.fr/parcelles/' + id,
    liste: R.slice(0, 40).map(x => ({ batiment: Number(x.b), a_l_adresse: String(x.b) === String(k), ...(x.row['Adresses du bâtiment'] ? { adresses: x.row['Adresses du bâtiment'] } : {}), ...(x.row['Usage principal (BDNB)'] ? { usage: x.row['Usage principal (BDNB)'] } : {}), valeurs: x.v }))
  };
  if (R.length > 40) P.note = 'Seuls les 40 plus grands bâtiments sont détaillés.';
  return Object.fromEntries(Object.entries(P).filter(([, v]) => v !== null));
}

// valeurs chiffrées, à clés stables, tirées des libellés (pour les programmes : tri, filtre, calcul)
function valeurs(r) {
  const num = v => { if (v == null || v === '') return null; const x = parseFloat(String(v).replace(/[\s  ]/g, '').replace(',', '.')); return isFinite(x) ? x : null; };
  const sp = String(r['Surface de plancher estimée (m²)'] || '').split('à').map(num);
  const ve = String(r['Valeur estimée des logements (€)'] || '').split('à').map(num);
  const V = {
    annee_construction: num(r['Année de construction']), hauteur_mediane_m: num(r['Hauteur médiane (m)']), hauteur_maximale_m: num(r['Hauteur maximale (m)']),
    niveaux: num(r['Niveaux']), emprise_au_sol_m2: num(r['Emprise au sol (m²)']), surface_plancher_min_m2: sp[0] ?? null, surface_plancher_max_m2: sp[1] ?? null,
    dpe_energie: /^[A-G]$/.test(r['DPE, étiquette énergie'] || '') ? r['DPE, étiquette énergie'] : null, dpe_climat: /^[A-G]$/.test(r['DPE, étiquette climat (GES)'] || '') ? r['DPE, étiquette climat (GES)'] : null,
    plafond_plu_m: num(r['Plafond de hauteur du PLU']), suspicion_vacance_sur_5: typeof r['Suspicion de vacance (sur 5)'] === 'number' ? r['Suspicion de vacance (sur 5)'] : null,
    siren_proprietaire: r['SIREN du propriétaire'] || null, identifiant_bdnb: r['Identifiant BDNB (groupe de bâtiments)'] || null, longitude: r.lon ?? null, latitude: r.lat ?? null,
    // contexte de l'immeuble (loyers, fiscalité, énergie réelle, sols, bruit, voisinage, projets) : données d'adresse, de commune ou de carreau, estimations dites comme telles
    loyer_reference_2p_eur_m2: num(r['Loyer de référence, 2 pièces non meublé (€/m²)']), loyer_reference_majore_2p_eur_m2: num(r['Loyer de référence majoré, 2 pièces non meublé (€/m²)']),
    loyer_annonce_commune_eur_m2: num(r['Loyer d\'annonce estimé de la commune ou de l\'arrondissement, appartements (€/m², charges comprises)']),
    taxe_fonciere_taux_pct: num(r['Taxe foncière, taux global (%)']), valeur_estimee_min_eur: ve[0] ?? null, valeur_estimee_max_eur: ve[1] ?? null, rendement_brut_indicatif_pct: num(r['Rendement locatif brut indicatif (%)']),
    consommation_energie_mwh_an: num(r['Consommation d\'énergie à l\'adresse (MWh par an)']), ensoleillement_toiture_kwh_m2_an: num(r['Ensoleillement moyen des toitures (kWh/m² par an)']), toiture_ensoleillee_m2: num(r['Toiture recevant plus de 900 kWh/m² par an (m²)']),
    sites_sols_installations_proches: num(r['Sols pollués, anciens sites industriels et installations classées à proximité (nombre)']),
    niveau_vie_carreau_eur: num(r['Niveau de vie moyen du carreau de 200 m (€ par personne et par an)']), habitants_carreau: num(r['Habitants du carreau de 200 m']), menages_pauvres_carreau_pct: num(r['Ménages pauvres du carreau (%)']),
    projets_proches: num(r['Projets de transport ou d\'aménagement à proximité (nombre)']), proprietaires_en_procedure_collective: num(r['Propriétaires visés par une procédure collective ou une conciliation (BODACC, 24 mois)'])
  };
  return Object.fromEntries(Object.entries(V).filter(([, v]) => v !== null));
}
const trouve = o => /^ok/.test(o.statut || '');

// ---------- recherche par critères dans un arrondissement ou une commune (tables api/recherche/<zone>.json du site)
const RC_NUM = { annee: 'annee', hauteur: 'hauteur_max_m', niveaux: 'niveaux', emprise: 'emprise_m2', surface: 'surface_max_m2', vacance: 'vacance' };
async function zones(liste) {
  const G = await gp(), out = [], inconnues = [];
  const I = {}; await Promise.all(Object.keys(G.cartes).map(async c => { I[c] = await memo('rc' + c, () => site(G.cartes[c].dossier + 'api/recherche/index.json')) || {}; }));
  for (const brut of liste) {
    const z = nz(String(brut)); let m;
    if ((m = z.match(/^(?:paris )?(?:75[01])?(\d{1,2})(?: ?(?:e|er|eme|ieme))?(?: arrondissement)?$/)) && +m[1] >= 1 && +m[1] <= 20) { out.push({ c: '75', z: 'paris-' + String(+m[1]).padStart(2, '0') }); continue; }
    const s = slug(String(brut)), c = Object.keys(I).find(c => c !== '75' && I[c][s]);
    if (c) out.push({ c, z: s }); else inconnues.push(String(brut));
  }
  return { out, inconnues };
}
async function recherche(a, host) {
  const L = (Array.isArray(a.commune) ? a.commune : String(a.commune || '').split(/[|;]/)).map(s => String(s).trim()).filter(Boolean);
  if (!L.length) return { statut: 'critère « commune » manquant', aide: 'Donner un arrondissement de Paris (« Paris 9e », « 75009 ») ou une commune de la Métropole du Grand Paris (« Montreuil »), 4 au plus, séparés par |.' };
  if (L.some(x => nz(x) === 'paris')) return { statut: 'préciser l\'arrondissement', aide: 'La recherche porte sur un arrondissement à la fois (4 au plus par appel) : « Paris 9e », « 75009 ». Pour tout Paris, utiliser l\'export complet ' + SITE + 'api/immeubles.csv.gz' };
  const { out: Z, inconnues } = await zones(L.slice(0, 4));
  if (!Z.length) return { statut: 'commune inconnue', communes_inconnues: inconnues, perimetre: 'Paris (par arrondissement) et Métropole du Grand Paris (130 communes)' };
  const G = await gp(), n = k => { const v = a[k]; if (v === undefined || v === null || v === '') return null; const x = Number(String(v).replace(',', '.')); return isFinite(x) ? x : null; };
  const txt = k => typeof a[k] === 'string' && a[k].trim() ? nz(a[k]) : null;
  const dpe = typeof a.dpe === 'string' ? a.dpe.toUpperCase().replace(/[^A-G]/g, '') : '';
  const prot = a.protege === true || a.protege === 'true' || a.protege === '1' || a.protege === 1;
  const tri = RC_NUM[a.tri] ? a.tri : 'surface', sens = a.ordre === 'croissant' ? 1 : -1, lim = Math.max(1, Math.min(100, n('limite') || 20));
  const R = []; let total = 0, examines = 0;
  for (const { c, z } of Z) {
    const T = await site(G.cartes[c].dossier + 'api/recherche/' + z + '.json'); if (!T) continue;
    const ix = Object.fromEntries(T.champs.map((k, i) => [k, i]));
    const okTxt = {}; for (const k of ['usage', 'typologie', 'proprietaire', 'zone_plu', 'protection']) { const q = txt(k); if (q) okTxt[k] = new Set(T.dico[k].map((v, i) => nz(v).includes(q) ? i : -1).filter(i => i >= 0)); }
    const sansProt = new Set(T.dico.protection.map((v, i) => /^aucun/i.test(v) ? i : -1));
    examines += T.lignes.length;
    for (const l of T.lignes) {
      let ok = true;
      for (const k in RC_NUM) { const v = l[ix[RC_NUM[k]]], lo = n(k + '_min'), hi = n(k + '_max'); if ((lo !== null && (v === null || v < lo)) || (hi !== null && (v === null || v > hi))) { ok = false; break; } }
      if (ok && dpe && !(l[ix.dpe] && dpe.includes(l[ix.dpe]))) ok = false;
      if (ok && prot && (l[ix.protection] === null || sansProt.has(l[ix.protection]))) ok = false;
      if (ok) for (const k in okTxt) if (l[ix[k]] === null || !okTxt[k].has(l[ix[k]])) { ok = false; break; }
      if (!ok) continue;
      total++; R.push({ l, T, ix, c });
    }
  }
  if (!examines) return { statut: 'données momentanément indisponibles', zones: Z.map(x => x.z) };
  const cle = x => x.l[x.ix[RC_NUM[tri]]];
  R.sort((x, y) => (cle(x) === null) - (cle(y) === null) || sens * ((cle(x) || 0) - (cle(y) || 0)));
  const lib = (x, k) => x.l[x.ix[k]] === null ? undefined : x.T.dico[k][x.l[x.ix[k]]];
  return {
    statut: 'ok', zones: Z.map(x => x.z), ...(inconnues.length ? { communes_inconnues: inconnues } : {}), batiments_examines: examines, nombre_de_resultats: total, tri: tri + (sens > 0 ? ' croissant' : ' décroissant'),
    resultats: R.slice(0, lim).map(x => { const g = k => x.l[x.ix[k]] ?? undefined; return JSON.parse(JSON.stringify({
      adresse: g('adresse'), zone: x.T.zone, parcelle: g('parcelle'), annee_construction: g('annee'), hauteur_maximale_m: g('hauteur_max_m'), niveaux: g('niveaux'), emprise_au_sol_m2: g('emprise_m2'),
      surface_plancher_min_m2: g('surface_min_m2'), surface_plancher_max_m2: g('surface_max_m2'), dpe_energie: g('dpe'), suspicion_vacance_sur_5: g('vacance'),
      usage: lib(x, 'usage'), typologie: lib(x, 'typologie'), protection: lib(x, 'protection'), proprietaire: lib(x, 'proprietaire'), zone_plu: lib(x, 'zone_plu'),
      carte: base(G, x.c) + '?b=' + g('lon') + ',' + g('lat') })); }),
    ...(total > lim ? { note: 'Seuls les ' + lim + ' premiers résultats sont listés (« limite » : 100 au plus). Le détail d\'un immeuble s\'obtient par son adresse.' } : {}),
    sources: 'https://' + host + '/sources',
    avertissement: 'Une ligne par bâtiment (pas par parcelle). Surface de plancher et indice de vacance sont des estimations ; rattachements approximatifs. Vérifier sur les sources.'
  };
}
const RC_ARGS = {
  commune: { type: 'string', description: 'Arrondissement de Paris (« Paris 9e », « 75009 ») ou commune de la Métropole du Grand Paris (« Montreuil »). Jusqu\'à 4, séparés par |.' },
  annee_min: { type: 'number', description: 'Année de construction, au plus tôt.' }, annee_max: { type: 'number', description: 'Année de construction, au plus tard.' },
  hauteur_min: { type: 'number', description: 'Hauteur maximale du bâtiment, en mètres.' }, hauteur_max: { type: 'number' }, niveaux_min: { type: 'number' }, niveaux_max: { type: 'number' },
  emprise_min: { type: 'number', description: 'Emprise au sol, en m².' }, emprise_max: { type: 'number' }, surface_min: { type: 'number', description: 'Surface de plancher estimée (borne haute), en m².' }, surface_max: { type: 'number' },
  dpe: { type: 'string', description: 'Étiquettes énergie retenues, par exemple « FG ».' }, vacance_min: { type: 'number', description: 'Suspicion de vacance des bureaux, de 1 à 5.' },
  usage: { type: 'string', description: 'Texte contenu dans l\'usage principal (BDNB) : « tertiaire », « résidentiel collectif »…' }, typologie: { type: 'string', description: 'Texte contenu dans la typologie Apur : « mixte », « logement individuel »…' },
  proprietaire: { type: 'string', description: 'Texte contenu dans le type de propriétaire personne morale : « société civile », « public », « copropriété »…' }, zone_plu: { type: 'string', description: 'Texte contenu dans la zone du PLU.' },
  protege: { type: 'boolean', description: 'Vrai : seulement les bâtiments protégés ou situés dans un périmètre de protection.' }, protection: { type: 'string', description: 'Texte contenu dans la protection patrimoniale : « monument historique », « PLU »…' },
  tri: { type: 'string', enum: Object.keys(RC_NUM), description: 'Critère de tri (défaut : surface).' }, ordre: { type: 'string', enum: ['decroissant', 'croissant'] }, limite: { type: 'number', description: 'Nombre de résultats listés (20 par défaut, 100 au plus).' }
};

const DOC = host => ({
  nom: 'API Paris-graphie (Bouchaud Architectes)',
  editeur: 'Bouchaud Architectes, Paris',
  presentation: 'https://www.bouchaudarchitectes.com/hors-piste/paris-graphie',
  contact: 'h.bokobza@bouchaudarchitectes.com (anomalie, réclamation, question)',
  description: 'Indicateurs des immeubles de Paris et de la Métropole du Grand Paris, 130 communes (âge, hauteur, niveaux, surface de plancher estimée, usages, DPE, patrimoine, PLU, autorisations d\'urbanisme, occupants, propriétaires personnes morales, suspicion de vacance des bureaux), mis à jour chaque semaine à partir de données ouvertes.',
  carte: SITE,
  cartes: { Paris: SITE, 'Hauts-de-Seine et Argenteuil': SITE + '92/', 'Seine-Saint-Denis': SITE + '93/', 'Val-de-Marne et 6 communes de l\'Essonne': SITE + '94/' },
  reponse: 'statut « ok » (HTTP 200) ; sinon « hors périmètre », « adresse introuvable… », « voie absente des données » ou « aucun bâtiment rattaché… » (HTTP 404 sur /adresse). « indicateurs » : libellés de la carte ; « valeurs » : les mêmes en nombres, à clés stables ; « geocodage.score » : confiance du géocodeur IGN (0 à 1) ; « parcelle » : la parcelle cadastrale de l\'immeuble et le bilan de tous ses bâtiments (contenance, emprise bâtie, surface de plancher, liste des bâtiments), comme la fiche de la carte.',
  limites: '120 requêtes par minute et par adresse IP ; réponses gardées en cache une heure.',
  hors_paris: 'Mêmes indicateurs, sauf les couches propres à la Ville de Paris (PLU bioclimatique chiffré, Commission du Vieux Paris) ; permis : Sitadel.',
  points_d_acces: {
    ['https://' + host + '/adresse?q=40 rue Laffitte']: 'un immeuble, avec distances à pied au métro et RER (ajouter &marche=0 pour les omettre)',
    ['https://' + host + '/adresses?q=12 rue de Rivoli|3 boulevard Haussmann']: 'jusqu\'à 10 adresses séparées par | (sans distances à pied)',
    ['https://' + host + '/voie?nom=rue Laffitte']: 'tous les bâtiments d\'une voie (Paris) ; hors Paris, ajouter la commune : /voie?nom=rue de Paris&commune=Montreuil',
    ['https://' + host + '/recherche?commune=Paris 9e&annee_max=1900&surface_min=3000&usage=tertiaire']: 'immeubles d\'un arrondissement ou d\'une commune répondant à des critères (année, hauteur, niveaux, emprise, surface, DPE, vacance, usage, typologie, propriétaire, zone du PLU, protection) ; paramètres décrits dans /openapi.json',
    [SITE + 'api/immeubles.csv.gz']: 'export complet de Paris, une ligne par bâtiment (CSV compressé) ; Grand Paris : ' + SITE + '92/api/immeubles.csv.gz, 93/…, 94/…',
    ['https://' + host + '/bilan?adresse=40 rue Laffitte&prix_achat_m2=12000']: 'bilan d\'opération calculé pour chaque scénario de travaux (coût, rendement, taux de rendement interne, retour, loyer d\'équilibre, carbone, alertes) et conseil du solveur ; mêmes calculs que la fiche en ligne, mêmes paramètres que l\'outil MCP bilan_paris_graphie (décrits dans /openapi.json). Le prix d\'achat est à fournir.',
    ['https://' + host + '/sources']: 'sources, producteur de chaque indicateur et dates d\'extraction',
    ['https://' + host + '/v1/adresse?q=40 rue Laffitte']: 'les mêmes points d\'accès sous /v1/ : adresse figée, à préférer dans un programme',
    ['https://' + host + '/openapi.json']: 'description OpenAPI 3.1 de cette API (pour générer un client ou la brancher à un outil)',
    ['https://' + host + '/mcp']: 'serveur MCP (outils pour assistants IA, transport HTTP)'
  },
  licence: 'Données ouvertes (ODbL ou Licence Ouverte selon le producteur). Citer les sources listées sur /sources.'
});

// ---------- description OpenAPI 3.1 (générée ici pour rester au plus près du code)
const OPENAPI = host => {
  const str = { type: 'string' }, num = { type: 'number' }, int = { type: 'integer' };
  const valeurs = { type: 'object', description: 'Indicateurs en nombres, à clés stables (une clé absente = valeur inconnue).', properties: {
    annee_construction: int, hauteur_mediane_m: num, hauteur_maximale_m: num, niveaux: int, emprise_au_sol_m2: num, surface_plancher_min_m2: num, surface_plancher_max_m2: num,
    dpe_energie: { type: 'string', enum: ['A', 'B', 'C', 'D', 'E', 'F', 'G'] }, dpe_climat: { type: 'string', enum: ['A', 'B', 'C', 'D', 'E', 'F', 'G'] }, plafond_plu_m: num,
    suspicion_vacance_sur_5: int, siren_proprietaire: str, identifiant_bdnb: { type: 'string', description: 'Identifiant du groupe de bâtiments dans la BDNB (CSTB).' }, longitude: num, latitude: num,
    loyer_reference_2p_eur_m2: { type: 'number', description: 'Encadrement des loyers (Paris, Plaine Commune, Est Ensemble) : loyer de référence d\'un 2 pièces non meublé pour l\'époque de construction de l\'immeuble, € par m² et par mois, hors charges.' },
    loyer_reference_majore_2p_eur_m2: { type: 'number', description: 'Loyer de référence majoré correspondant (plafond hors complément de loyer).' },
    loyer_annonce_commune_eur_m2: { type: 'number', description: 'Loyer d\'annonce estimé des appartements dans la commune ou l\'arrondissement, € par m², charges comprises (carte des loyers du ministère, estimation).' },
    taxe_fonciere_taux_pct: { type: 'number', description: 'Taux global de taxe foncière sur les propriétés bâties voté dans la commune.' },
    valeur_estimee_min_eur: { type: 'number', description: 'Estimation, immeubles d\'habitation seulement : surface de plancher estimée × prix médian au m² (ventes de l\'immeuble, à défaut de la commune). Ordre de grandeur, pas une expertise.' }, valeur_estimee_max_eur: num,
    rendement_brut_indicatif_pct: { type: 'number', description: 'Estimation : loyer d\'annonce de la commune × 12, rapporté au prix médian au m².' },
    consommation_energie_mwh_an: { type: 'number', description: 'Consommation publiée à l\'adresse par les gestionnaires de réseaux (électricité, gaz, chaleur), MWh par an.' },
    ensoleillement_toiture_kwh_m2_an: num, toiture_ensoleillee_m2: { type: 'number', description: 'Surface de toiture recevant plus de 900 kWh/m² par an (Apur).' },
    sites_sols_installations_proches: { type: 'integer', description: 'Anciens sites industriels (CASIAS, 30 m), sols pollués (5 m) et installations classées (100 m) recensés par Géorisques.' },
    niveau_vie_carreau_eur: { type: 'number', description: 'Niveau de vie moyen du carreau Insee de 200 m où se trouve l\'immeuble, € par personne et par an (Filosofi).' }, habitants_carreau: int, menages_pauvres_carreau_pct: num,
    projets_proches: { type: 'integer', description: 'Arrêts de transport en projet à moins de 800 m et opérations d\'aménagement à moins de 150 m.' },
    proprietaires_en_procedure_collective: { type: 'integer', description: 'Annonces BODACC de procédure collective ou de conciliation visant un propriétaire personne morale de l\'immeuble, sur 24 mois.' } } };
  const parcelle = { type: 'object', description: 'Parcelle cadastrale de l\'immeuble et bilan de tous ses bâtiments.', properties: {
    reference: { type: 'string', description: 'Identifiant cadastral à 14 caractères.' }, section: str, numero: str, code_commune: str, contenance_m2: num, nombre_de_batiments: int, emprise_batie_m2: num,
    part_batie: { type: 'number', description: 'Emprise bâtie rapportée à la contenance (0 à 1).' }, surface_plancher_min_m2: num, surface_plancher_max_m2: num, annee_construction_min: int, annee_construction_max: int,
    hauteur_maximale_m: num, niveaux_max: int, cadastre: { type: 'string', format: 'uri' },
    liste: { type: 'array', description: 'Les bâtiments de la parcelle, du plus grand au plus petit (40 au plus). Absente de /adresses.', items: { type: 'object', properties: { batiment: int, a_l_adresse: { type: 'boolean' }, adresses: str, usage: str, valeurs: { $ref: '#/components/schemas/Valeurs' } } } } } };
  const immeuble = { type: 'object', required: ['saisie', 'statut'], properties: {
    saisie: str, statut: { type: 'string', description: '« ok », « ok (numéro voisin) », « hors périmètre », « adresse introuvable… », « voie absente des données », « aucun bâtiment rattaché à cette adresse ».' },
    adresse: str, commune: str, territoire: str, identifiants: { type: 'object', description: 'Identifiants du bâtiment dans les référentiels nationaux, pour croiser avec d\'autres bases. Absent de /adresses.', properties: { rnb: { type: 'string', description: 'Référentiel national des bâtiments (bâtiment le plus proche du point, 10 m au plus).' }, rnb_fiche: { type: 'string', format: 'uri' }, bdnb: str, parcelle: str } }, geocodage: { type: 'object', properties: { score: num, source: str } }, batiment: int, echelle: str, carte: { type: 'string', format: 'uri' },
    indicateurs: { type: 'object', description: 'Libellés de la carte pour le bâtiment situé à l\'adresse.', additionalProperties: true }, valeurs: { $ref: '#/components/schemas/Valeurs' }, parcelle: { $ref: '#/components/schemas/Parcelle' },
    metro_rer_a_pied: { type: 'array', items: { type: 'object', properties: { station: str, distance_a_pied_m: int, temps_a_pied_min: int, calcul: str } } },
    numeros_les_plus_proches: { type: 'array', items: str }, autres_communes_possibles: { type: 'object', additionalProperties: true }, sources: { type: 'string', format: 'uri' }, editeur: str, avertissement: str } };
  const rep = (d, schema) => ({ description: d, content: { 'application/json': { schema } } });
  const err = { '429': rep('Trop de requêtes (120 par minute et par adresse IP).', { type: 'object', properties: { erreur: str } }) };
  const q = (name, description, required = true) => ({ name, in: 'query', required, description, schema: str });
  return {
    openapi: '3.1.0',
    info: { title: 'API Paris-graphie', version: '1.5', description: 'Indicateurs des immeubles de Paris et de la Métropole du Grand Paris (130 communes), à l\'échelle de la parcelle et du bâtiment, à partir de données ouvertes mises à jour chaque semaine. Sans clé.',
      contact: { name: 'Bouchaud Architectes', email: 'h.bokobza@bouchaudarchitectes.com', url: 'https://www.bouchaudarchitectes.com/hors-piste/paris-graphie' }, license: { name: 'Données ouvertes (ODbL ou Licence Ouverte selon le producteur)', url: 'https://' + host + '/sources' } },
    servers: [{ url: 'https://' + host + '/v1' }],
    paths: {
      '/adresse': { get: { operationId: 'immeuble', summary: 'Un immeuble par son adresse', parameters: [q('q', 'Adresse, par exemple « 40 rue Laffitte » ou « 24 rue de Paris, Montreuil ».'), q('marche', '0 pour omettre les distances à pied au métro et au RER.', false)],
        responses: { '200': rep('Immeuble trouvé.', { $ref: '#/components/schemas/Immeuble' }), '404': rep('Adresse hors périmètre, introuvable ou sans bâtiment rattaché (voir « statut »).', { $ref: '#/components/schemas/Immeuble' }), ...err } } },
      '/adresses': { get: { operationId: 'immeubles', summary: 'Jusqu\'à 10 adresses', parameters: [q('q', 'Adresses séparées par une barre verticale |.')],
        responses: { '200': rep('Un résultat par adresse, dans l\'ordre.', { type: 'object', properties: { resultats: { type: 'array', items: { $ref: '#/components/schemas/Immeuble' } }, note: str, sources: str } }), ...err } } },
      '/voie': { get: { operationId: 'voie', summary: 'Tous les bâtiments d\'une voie', parameters: [q('nom', 'Nom de la voie, par exemple « rue Laffitte ».'), q('commune', 'Commune, obligatoire hors de Paris.', false)],
        responses: { '200': rep('numeros : numéro → bâtiment ; champs : noms des colonnes ; batiments : une ligne par bâtiment ; parcelles : parcelle → ses bâtiments.', { type: 'object', additionalProperties: true }), '404': rep('Voie inconnue.', { type: 'object', additionalProperties: true }), ...err } } },
      '/recherche': { get: { operationId: 'recherche', summary: 'Immeubles d\'un arrondissement ou d\'une commune répondant à des critères', parameters: Object.entries(RC_ARGS).map(([name, s]) => ({ name, in: 'query', required: name === 'commune', description: s.description || '', schema: (({ description, ...r }) => r)(s) })),
        responses: { '200': rep('Nombre de résultats et liste triée.', { type: 'object', additionalProperties: true }), '400': rep('Critère « commune » manquant ou imprécis.', { type: 'object', additionalProperties: true }), '404': rep('Commune inconnue.', { type: 'object', additionalProperties: true }), ...err } } },
      '/bilan': { get: { operationId: 'bilan', summary: 'Bilan d\'opération par scénario de travaux et conseil du solveur (mêmes calculs que la fiche en ligne)', parameters: Object.entries(F_PROPS).map(([name, x]) => ({ name, in: 'query', required: name === 'adresse', description: x.description || '', schema: (({ description, ...r }) => r)(x) })),
        responses: { '200': rep('Hypothèses, résultat du réglage transmis, solveur, scénarios.', { type: 'object', additionalProperties: true }), '400': rep('Paramètre invalide.', { type: 'object', additionalProperties: true }), '503': rep('Valeurs de calcul de la parcelle non publiées.', { type: 'object', additionalProperties: true }), ...err } } },
      '/sources': { get: { operationId: 'sources', summary: 'Sources, producteurs et dates d\'extraction', responses: { '200': rep('Sources.', { type: 'object', additionalProperties: true }) } } }
    },
    components: { schemas: { Immeuble: immeuble, Parcelle: parcelle, Valeurs: valeurs } }
  };
};

// ---------- serveur MCP minimal (JSON-RPC sur HTTP, sans état)
const RO = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: true };
// ---------- fiche pré-remplie : lien vers la fiche HTML de l'immeuble, réglée sur un scénario et des hypothèses.
// Les clés sont celles de static/fiche.html (format FV) ; api-worker/test.mjs vérifie que les préréglages ci-dessous sont ceux de la fiche.
const F_FV = 2;
const F_TRAV = { rafraichir: 'reno', rehabiliter: 'rehab', demolir_reconstruire: 'demo' };
const F_PRE = { reno: { fon: 0, mur: 0, pla: 0, toi: 0, fac: 0, so: 50, pi: 0, pc: 0, pa: 100 }, rehab: { fon: 0, mur: 20, pla: 30, toi: 50, fac: 20, so: 100, pi: 100, pc: 100, pa: 100 }, demo: { fon: 100, mur: 100, pla: 100, toi: 100, fac: 100, so: 100, pi: 100, pc: 100, pa: 100 } };
const F_SO = ['pnp', 'hui', 'clo', 'san', 'ele', 'chf'];
const F_ENV = { entretien: { pi: 0, pc: 0, hui: 50 }, fenetres_toiture: { pi: 0, pc: 100, hui: 100 }, complete: { pi: 100, pc: 100, hui: 100 } };
const F_USG = { logements: 'log', bureaux: 'bur', commerce: 'com', activite: 'act', sans_loyer: 'nul' };
const F_NUM = { surface_m2: ['surf', 0, 1e7], prix_achat_m2: ['pm2', 0, 1e7], loyer_m2_mois: ['loy', 0, 1e4], annee_construction: ['annee', 1000, 2100], niveaux: ['niv', 1, 80],
  budget_max_eur: ['ob_bud', 0, 1e12], carbone_max_t: ['ob_co2', 0, 1e9], deperditions_max_kwh_m2: ['ob_ene', 0, 1e5], retour_max_ans: ['ob_ret', 0, 1000], conformite_erp_eur_m2: ['tv_erp', 0, 1e5],
  hausse_loyer_rafraichir_pct: ['sk_h_reno', 0, 300], hausse_loyer_rehabiliter_pct: ['sk_h_rehab', 0, 300], hausse_loyer_demolir_pct: ['sk_h_demo', 0, 300],
  hausse_revente_rafraichir_pct: ['sk_r_reno', 0, 300], hausse_revente_rehabiliter_pct: ['sk_r_rehab', 0, 300], hausse_revente_demolir_pct: ['sk_r_demo', 0, 300],
  taux_emprunt_pct: ['taux', 0, 30], duree_emprunt_ans: ['dur', 1, 50], apport_eur: ['app', 0, 1e12], duree_detention_ans: ['tv_hz', 5, 60], annee_derniers_travaux: ['tv_y0', 1000, 2100] };
const F_PRI = { equilibre: 0, rentabilite: 1, retour: 2, cout: 3 };
const F_LAB = { label_breeam: ['bre', ['pass', 'good', 'very_good', 'excellent', 'outstanding']], label_hqe: ['hqe', ['performant', 'tres_performant', 'excellent', 'exceptionnel']], label_wiredscore: ['wir', ['certified', 'silver', 'gold', 'platinum']] };
// Réglages de la fiche (objet V) d'après les arguments ; { V } ou { erreurs: [...] }.
function ficheV(a) {
  const V = {}, E = [], choix = (k, T) => { if (a[k] == null || a[k] === '') return null; const v = T[String(a[k]).toLowerCase().trim()]; if (v == null) E.push('« ' + k + ' » : attendu ' + Object.keys(T).join(', ')); return v || null; };
  const sc = choix('travaux', F_TRAV), env = choix('enveloppe', F_ENV), act = choix('programme_actuel', F_USG), fut = choix('programme_futur', F_USG), rdc = choix('programme_rez_de_chaussee', F_USG);
  if (act === 'nul') E.push('« programme_actuel » : logements, bureaux, commerce ou activite'); if (fut === 'nul') E.push('« programme_futur » : logements, bureaux, commerce ou activite (sans_loyer ne vaut que pour le rez-de-chaussée)');
  if (sc) { const p = F_PRE[sc]; for (const k of ['fon', 'mur', 'pla', 'toi', 'fac', 'pi', 'pc', 'pa']) V['tv_' + k] = p[k]; for (const k of F_SO) V['tv_' + k] = p.so; }
  if (sc === 'reno' && !env) Object.assign(V, { tv_pi: 0, tv_pc: 0, tv_hui: 50 });
  if (env && sc !== 'demo') { V.tv_pi = env.pi; V.tv_pc = env.pc; V.tv_hui = env.hui; }          // en démolition-reconstruction, l'enveloppe est complète
  if (act) V.pg_act = act; if (fut) V.pg_et = fut; if (rdc) V.pg_rdc = rdc;
  for (const [k, [c, lo, hi]] of Object.entries(F_NUM)) { if (a[k] == null || a[k] === '') continue; const x = Number(a[k]); if (!isFinite(x) || x < lo || x > hi) E.push('« ' + k + ' » : un nombre entre ' + lo + ' et ' + hi); else V[c] = x; }
  for (const [k, [c, N]] of Object.entries(F_LAB)) { if (a[k] == null || a[k] === '') continue; const i = N.indexOf(String(a[k]).toLowerCase().trim().replace(/[ -]/g, '_')); if (i < 0) E.push('« ' + k + ' » : attendu ' + N.join(', ')); else V['ob_l_' + c] = i + 1; }
  if (a.hausse_loyer_pct != null && a.hausse_loyer_pct !== '') { const x = Number(a.hausse_loyer_pct); if (!isFinite(x) || x < 0 || x > 300) E.push('« hausse_loyer_pct » : un nombre entre 0 et 300'); else if (!sc) E.push('« hausse_loyer_pct » demande « travaux » : la hausse vaut pour un scénario de travaux'); else V['sk_h_' + sc] = x; }
  if (a.priorite != null && a.priorite !== '') { const x = F_PRI[String(a.priorite).toLowerCase().trim()]; if (x == null) E.push('« priorite » : attendu ' + Object.keys(F_PRI).join(', ')); else if (x) V.sk_pri = x; }
  return E.length ? { erreurs: E } : { V };
}
const b64u = t => btoa(String.fromCharCode(...new TextEncoder().encode(t))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const ficheHash = V => '#h=' + b64u(JSON.stringify({ v: F_FV, V, O: {} }));
async function ficheLien(a, host) {
  const R = ficheV(a); if (R.erreurs) return { statut: 'arguments invalides', erreurs: R.erreurs };
  const A = await adresse(a.adresse, { host, walk: false, court: true }); if (!/^ok/.test(A.statut)) return A;
  const n = Object.keys(R.V).length;
  return { statut: A.statut, adresse: A.adresse, commune: A.commune, fiche: A.carte + '&fiche=1' + (n ? ficheHash(R.V) : ''), reglages_transmis: R.V,
    a_savoir: ['Le lien ouvre la carte, qui prépare la fiche de la parcelle puis l\'affiche : compter quelques secondes.', 'Les calculs (coût, rendement, planning, dégagements, alertes) se font dans le navigateur, à l\'ouverture : ce lien ne renvoie pas de résultat chiffré.',
      ...(n ? ['Les réglages du lien remplacent ceux que la personne avait déjà enregistrés pour cet immeuble dans son navigateur.'] : []), 'Ce qui n\'est pas transmis garde la valeur proposée par la fiche.'] };
}

// ---------- bilan calculé : le code de calcul de la fiche (fiche-calc.js, fabriqué à partir de static/fiche.html) tourne ici sur les valeurs
// de départ publiées avec l'accès par voie (api/voies/*.json, « calculs » : surfaces et géométrie de la parcelle, calculées par la carte).
// Aucune donnée de vente : le prix d'achat vient de l'appelant, jamais des ventes passées de l'immeuble.
const F_SCN = { reno: 'rafraichir', rehab: 'rehabiliter', demo: 'demolir_reconstruire' }, F_ENVN = { e0: 'entretien', e1: 'fenetres_toiture', e2: 'complete' };
const loyersRef = u => fetch(u, { signal: AbortSignal.timeout(4000), cf: { cacheTtl: 86400, cacheEverything: true } });
function ficheP(A, C) {
  const [lon, lat, an, niv, nivFF, usage, com, zo, ds] = C.b, q = C.p, u = A.carte;
  return { v: 1, lourd: 0, lid: 0, t: Date.now(), date: '', carte: '', gpx: !!C.gpx, carteUrl: u, siteUrl: u, title: A.adresse || '', sub: A.commune || '', pg: null, sec: [], fam: [], sect: '', sne: 0, cta: '', img: null, hist: [], coup: [], coupNote: '', srcK: [],
    calc: { lon, lat, com: com || '', zo: zo || '', ds: ds && ds.length ? ds : null, an: an || 0, niv, nivFF: !!nivFF, usage: usage || '', sdp: q.sdp, sdp0: q.sdp0, sdp1: q.sdp1, nb: q.nb, nlog: q.nlog, pm2: 0, dvfN: 0, struct: Object.assign({}, q.struct, { fp: null, toit: null, sol: null, ete: null, res: null }) } };
}
async function bilanCalc(P, V, lit) {
  const T = creer(); await T.ouvre(P, Object.keys(V).length ? ficheHash(V) : '', lit); const S = T.solveur();
  if (!S) return { statut: 'calcul indisponible', motif: 'Le contour du bâtiment est inconnu : la fiche ne chiffre pas les travaux de cet immeuble.' };
  const k = x => x == null || isNaN(x) ? null : Math.round(x / 1000) * 1000, p1 = x => x == null || isNaN(x) ? null : Math.round(x * 1000) / 10, r1 = x => x == null || isNaN(x) ? null : Math.round(x * 10) / 10, net = o => Object.fromEntries(Object.entries(o).filter(([, v]) => v != null && !(Array.isArray(v) && !v.length)));
  const sc = (r, long) => net({ travaux: F_SCN[r.sc], enveloppe: F_ENVN[r.th], programme: r.pgl, cout_operation_eur: k(r.op), dont_couches_echues_a_remplacer_eur: r.rt > 0 ? k(r.rt) : null,
    rendement_net_pct: p1(r.rn), tri_pct: p1(r.ti), ...(r.BI && r.BI.emp > 0 ? { tri_sans_emprunt_pct: p1(r.BI.ti0), emprunt_eur: k(r.BI.emp), fonds_propres_eur: k(r.BI.fp) } : {}),
    retour_de_la_mise_ans: r.ret > 0 ? r.ret : null, retour_de_la_mise: r.ret === 0 ? 'non remboursée par les loyers sur ' + r.N + ' ans' : null, duree_de_detention_ans: r.N,
    loyer_retenu_m2_mois: r.BI ? r1(r.BI.l1) : null, decote_loyer_enveloppe_pct: r.vd > 0 ? p1(r.vd) : null, carbone_structure_refaite_t: r.co2 == null ? null : Math.round(r.co2), deperditions_kwh_m2: r.ene == null ? null : Math.round(r.ene), duree_operation_mois: T.plTot(r.sc),
    non_calcule_il_manque: r.man && r.man.join ? r.man : null,
    ...(long ? { loyers_d_equilibre: T.SKS.filter(st => st[3] === r.sc).map(st => { const tc = S.cible(st[0]), e = S.leq(r, tc); return e ? { strategie: st[1], tri_vise_pct: tc, loyer_m2_mois: r1(e.l), ecart_avec_le_loyer_de_depart_pct: Math.round(e.h), atteint: r.ti != null && r.ti * 100 >= tc } : null; }).filter(Boolean),
      alertes: r.al.map(a => ({ alerte: a[0], source: a[1] })) } : {}) });
  const cur = S.E.R.find(r => S.E.cur === r.sc + ':' + r.pg + ':' + r.th), g = T.reglage(), o = id => { const x = T.origine(id); return net({ valeur: x.saisi ? T.num(id) : x.valeur, origine: x.saisi ? 'transmis par l\'appelant' : x.origine }); };
  const pick = i => S.SV[i].r ? sc(S.SV[i].r, true) : null, b = S.best, w = b ? S.SV.filter(x => x.r === b).map(x => x.n.toLowerCase()) : [];
  return net({ statut: 'ok',
    hypotheses: { surface_louable_m2: o('surf'), prix_achat_m2: T.num('pm2') == null ? { origine: 'Non transmis : à fournir dans « prix_achat_m2 ». Le connecteur ne propose aucun prix.' } : o('pm2'), loyer_m2_mois: o('loy'), annee_construction: o('annee'), niveaux: o('niv') },
    reglage: net({ travaux: F_SCN[g.sc] || 'personnalisé', enveloppe: F_ENVN[g.th] || null, resultat: cur ? sc(cur, true) : null }),
    solveur: net({ priorite: ['equilibre', 'rentabilite', 'retour', 'cout'][S.pri || 0], scenarios_chiffres: S.nT, scenarios_respectant_les_objectifs: S.nA,
      plus_rentable: pick(0), plus_rapide_a_etre_rentable: pick(1), moins_cher: pick(2),
      conseil: b ? net({ ...sc(b, true), pourquoi: b.ti == null ? 'le moins cher, seul critère calculable sans prix d\'achat ni loyer' : w.length ? 'il est ' + w.join(' et ') : 'premier sur aucun critère, mais le mieux classé sur les trois réunis' }) : null }),
    scenarios: S.E.R.map(r => sc(r, false)) });
}
async function bilan(a, host) {
  const R = ficheV(a); if (R.erreurs) return { statut: 'arguments invalides', erreurs: R.erreurs };
  const A = await adresse(a.adresse, { host, walk: false, court: true, calc: true }); if (!/^ok/.test(A.statut)) return A;
  const C = A._calc, lien = A.carte + '&fiche=1' + (Object.keys(R.V).length ? ficheHash(R.V) : ''), tete = { statut: A.statut, adresse: A.adresse, commune: A.commune, fiche: lien };
  if (!C || !C.p || !C.b) return { ...tete, statut: 'calcul indisponible', motif: 'Les valeurs de calcul de cette parcelle (surfaces, géométrie) ne sont pas encore publiées : elles le sont à la mise à jour hebdomadaire des données. Le lien « fiche » ouvre la fiche, qui fait le calcul dans le navigateur.' };
  const B = await bilanCalc(ficheP(A, C), R.V, C.gpx ? null : loyersRef);
  return { ...tete, ...B, statut: B.statut === 'ok' ? A.statut : B.statut, reglages_transmis: R.V,
    a_savoir: ['Mêmes calculs que la fiche en ligne (code de la fiche, empreinte ' + EMPREINTE + ') : le lien « fiche » ouvre la fiche réglée de la même façon.',
      'Aucun prix d\'achat n\'est proposé : sans « prix_achat_m2 », rendement, taux de rendement interne et retour ne sont pas calculés.',
      'Loyers : pour les logements à Paris, loyer de référence de l\'encadrement (Open Data de la Ville de Paris), qui est un plafond légal et non un loyer de marché ; pour les autres usages, un ordre de grandeur de l\'outil, à remplacer par « loyer_m2_mois ».',
      'Sans hausse de loyer après travaux transmise, loyers et revente sont les mêmes dans tous les scénarios : le classement ne tient alors qu\'aux coûts et avantage les travaux légers.',
      'Sans « annee_derniers_travaux », chaque couche du bâtiment est datée de la construction : celles qui ont dépassé leur durée de vie sont remplacées dès le départ, dans tous les scénarios.',
      'Déperditions : la fiche lit en plus un relevé de toiture et l\'ensoleillement des façades ; le chiffre peut différer d\'un ou deux kWh/m².',
      'Ordres de grandeur pour décider de lancer une étude, pas pour la remplacer ; aucune conclusion de conformité réglementaire.'] };
}
const VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const F_PLUS = {
  hausse_loyer_rafraichir_pct: { type: 'number', description: 'Hausse de loyer attendue après le scénario « rafraichir », en %.' }, hausse_loyer_rehabiliter_pct: { type: 'number', description: 'Hausse de loyer attendue après une réhabilitation lourde, en %.' }, hausse_loyer_demolir_pct: { type: 'number', description: 'Hausse de loyer attendue après démolition-reconstruction, en %.' },
  hausse_revente_rafraichir_pct: { type: 'number', description: 'Hausse de la valeur de revente après « rafraichir », en % ; sans elle, la revente suit la hausse du loyer.' }, hausse_revente_rehabiliter_pct: { type: 'number', description: 'Hausse de la valeur de revente après une réhabilitation lourde, en %.' }, hausse_revente_demolir_pct: { type: 'number', description: 'Hausse de la valeur de revente après démolition-reconstruction, en %.' },
  taux_emprunt_pct: { type: 'number', description: 'Taux d\'emprunt, en % par an ; avec « duree_emprunt_ans ». Sans lui : achat comptant.' }, duree_emprunt_ans: { type: 'number', description: 'Durée de l\'emprunt, en années.' }, apport_eur: { type: 'number', description: 'Apport, en euros ; l\'emprunt couvre l\'achat, les frais et les travaux, moins l\'apport.' },
  duree_detention_ans: { type: 'number', description: 'Durée de détention, en années (5 à 60, 30 par défaut) : horizon du bilan, revente à cette échéance.' },
  annee_derniers_travaux: { type: 'number', description: 'Année des derniers travaux d\'ensemble connus. Sans elle, chaque couche est datée de la construction.' },
  priorite: { type: 'string', enum: Object.keys(F_PRI), description: 'Critère que le solveur privilégie : equilibre (défaut, meilleur rang sur les trois critères réunis), rentabilite (taux de rendement interne), retour (mise remboursée le plus tôt), cout (coût de l\'opération le plus bas).' } };
const F_PROPS = { adresse: { type: 'string', description: 'Adresse à Paris ou dans le Grand Paris, avec la commune hors Paris.' },
    travaux: { type: 'string', enum: Object.keys(F_TRAV), description: 'Scénario de travaux : rafraichir (structure, façades et toiture gardées), rehabiliter (réhabilitation lourde), demolir_reconstruire.' },
    enveloppe: { type: 'string', enum: Object.keys(F_ENV), description: 'Niveau d\'intervention thermique sur l\'enveloppe : entretien, fenetres_toiture, complete. Toujours complète en démolition-reconstruction.' },
    programme_actuel: { type: 'string', enum: ['logements', 'bureaux', 'commerce', 'activite'], description: 'Programme actuel de l\'immeuble, pour corriger celui des données.' },
    programme_futur: { type: 'string', enum: ['logements', 'bureaux', 'commerce', 'activite'], description: 'Programme futur des étages. S\'il diffère du programme actuel, la fiche compte les travaux minimaux d\'une conversion.' },
    programme_rez_de_chaussee: { type: 'string', enum: Object.keys(F_USG), description: 'Programme futur du rez-de-chaussée, s\'il diffère des étages. Un commerce ajoute une mise en conformité d\'établissement recevant du public.' },
    surface_m2: { type: 'number', description: 'Surface louable, en m².' }, prix_achat_m2: { type: 'number', description: 'Prix d\'achat, en euros par m².' }, loyer_m2_mois: { type: 'number', description: 'Loyer hors charges, en euros par m² et par mois.' },
    hausse_loyer_pct: { type: 'number', description: 'Hausse de loyer attendue après travaux, en % ; demande « travaux ».' }, annee_construction: { type: 'number' }, niveaux: { type: 'number' },
    budget_max_eur: { type: 'number', description: 'Objectif : coût de l\'opération au plus, en euros HT.' }, carbone_max_t: { type: 'number', description: 'Objectif : carbone de la structure refaite au plus, en tonnes de CO2 équivalent.' },
    deperditions_max_kwh_m2: { type: 'number', description: 'Objectif : déperditions au plus, en kWh/m²/an.' }, retour_max_ans: { type: 'number', description: 'Objectif : retour de la mise au plus, en années.' },
    label_breeam: { type: 'string', enum: F_LAB.label_breeam[1], description: 'Objectif : niveau BREEAM visé. La fiche ne calcule pas de score ; elle écarte les scénarios sous un minimum de travaux retenu par convention.' }, label_hqe: { type: 'string', enum: F_LAB.label_hqe[1], description: 'Objectif : niveau HQE Bâtiment Durable visé (même principe).' }, label_wiredscore: { type: 'string', enum: F_LAB.label_wiredscore[1], description: 'Objectif : niveau WiredScore visé (même principe).' },
    conformite_erp_eur_m2: { type: 'number', description: 'Forfait de mise en conformité ERP, en euros HT par m² de commerce (150 proposés par la fiche, sans source).' } };
Object.assign(F_PROPS, F_PLUS);
const TOOLS = [
  { name: 'immeuble_paris', title: 'Immeuble (Paris et Grand Paris)', annotations: RO, description: 'Indicateurs d\'un immeuble de Paris ou de la Métropole du Grand Paris (130 communes) à partir de son adresse, à l\'échelle de la parcelle cadastrale (tous les bâtiments de la parcelle, bilan des surfaces) et du bâtiment situé à l\'adresse : année, hauteur, niveaux, surface de plancher estimée, usages, DPE, patrimoine, PLU, permis, occupants, propriétaires personnes morales, suspicion de vacance, métro et RER à pied. Avec les sources.', inputSchema: { type: 'object', properties: { adresse: { type: 'string', description: 'Adresse à Paris ou dans le Grand Paris, avec la commune hors Paris, ex. 40 rue Laffitte ou 24 rue de Paris, Montreuil' } }, required: ['adresse'] } },
  { name: 'immeubles_paris', title: 'Liste d\'immeubles (Paris et Grand Paris)', annotations: RO, description: 'Mêmes indicateurs pour une liste d\'adresses à Paris et dans le Grand Paris, mêlées (10 au plus par appel), sans distances à pied.', inputSchema: { type: 'object', properties: { adresses: { type: 'array', items: { type: 'string' } } }, required: ['adresses'] } },
  { name: 'voie_paris_graphie', title: 'Voie (Paris et Grand Paris)', annotations: RO, description: 'Tous les bâtiments d\'une voie de Paris ou d\'une commune de la Métropole du Grand Paris : numéros, indicateurs de chaque bâtiment (colonnes dans « champs ») et parcelles. Hors de Paris, donner la commune.', inputSchema: { type: 'object', properties: { voie: { type: 'string', description: 'Nom de la voie, par exemple « rue Laffitte ».' }, commune: { type: 'string', description: 'Commune, obligatoire hors de Paris.' } }, required: ['voie'] } },
  { name: 'recherche_paris_graphie', title: 'Recherche d\'immeubles par critères', annotations: RO, description: 'Liste les bâtiments d\'un arrondissement de Paris ou d\'une commune de la Métropole du Grand Paris qui répondent à des critères : année de construction, hauteur, niveaux, emprise, surface de plancher estimée, étiquette DPE, suspicion de vacance des bureaux, usage, typologie, type de propriétaire, zone du PLU, protection patrimoniale. Renvoie le nombre de résultats et les premiers, triés. Le détail d\'un immeuble s\'obtient ensuite avec immeuble_paris.', inputSchema: { type: 'object', properties: RC_ARGS, required: ['commune'] } },
  { name: 'fiche_paris_graphie', title: 'Fiche d\'immeuble pré-remplie', annotations: RO, description: 'Fabrique le lien vers la fiche complète d\'un immeuble (tableau de bord de la décision, bilan de l\'opération, chiffrage des travaux, planning, dégagements, estimation thermique), déjà réglée sur un scénario de travaux, un programme et des hypothèses financières. Ne renvoie pas de résultat chiffré : les calculs se font dans le navigateur à l\'ouverture du lien. Les indicateurs de l\'immeuble s\'obtiennent avec immeuble_paris.', inputSchema: { type: 'object', properties: F_PROPS, required: ['adresse'] } },
  { name: 'bilan_paris_graphie', title: 'Bilan d\'opération et solveur', annotations: RO, description: 'Calcule, pour un immeuble de Paris ou du Grand Paris, le bilan de chaque scénario (rafraîchir, réhabiliter lourdement, démolir et reconstruire, avec ou sans conversion en logements ou en bureaux) : coût de l\'opération, couches échues à remplacer, rendement net, taux de rendement interne, retour de la mise, loyer d\'équilibre, carbone de la structure refaite, déperditions, durée de l\'opération, alertes réglementaires. Le solveur désigne le plus rentable, le plus rapide à être rentable et le moins cher, et conseille un chemin. Mêmes calculs que la fiche en ligne, dont le lien est joint. Le prix d\'achat (« prix_achat_m2 ») doit être fourni : aucun n\'est proposé.', inputSchema: { type: 'object', properties: F_PROPS, required: ['adresse'] } },
  { name: 'sources_paris_graphie', title: 'Sources de Paris-graphie', annotations: RO, description: 'Liste des sources de données, producteur de chaque indicateur et dates d\'extraction.', inputSchema: { type: 'object', properties: {} } }
];
async function mcp(req, host) {
  const m = await req.json().catch(() => undefined);
  if (m === undefined || m === null || typeof m !== 'object') return J({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'JSON illisible' } }, 400, false);
  const one = async r => {
    if (!r || r.id === undefined) return null;   // notification
    const ok = result => ({ jsonrpc: '2.0', id: r.id, result });
    if (r.method === 'initialize') return ok({ protocolVersion: VERSIONS.includes(r.params && r.params.protocolVersion) ? r.params.protocolVersion : VERSIONS[0], capabilities: { tools: {} }, serverInfo: { name: 'paris-graphie', title: 'Paris-graphie (Bouchaud Architectes)', version: '1.5' }, instructions: 'Paris-graphie, outil de Bouchaud Architectes : données ouvertes sur les immeubles de Paris et de la Métropole du Grand Paris (130 communes). Toujours citer les sources renvoyées. Contact : h.bokobza@bouchaudarchitectes.com' });
    if (r.method === 'ping') return ok({});
    if (r.method === 'resources/list') return ok({ resources: [] });
    if (r.method === 'resources/templates/list') return ok({ resourceTemplates: [] });
    if (r.method === 'prompts/list') return ok({ prompts: [] });
    if (r.method === 'tools/list') return ok({ tools: TOOLS });
    if (r.method === 'tools/call') {
      const P = r.params || {}, a = P.arguments || {}; let res;
      const refus = t => ok({ content: [{ type: 'text', text: t }], isError: true });
      try {
        if (P.name === 'immeuble_paris') {
          if (typeof a.adresse !== 'string' || !a.adresse.trim()) return refus('Argument « adresse » manquant : une adresse en texte, par exemple « 40 rue Laffitte » ou « 24 rue de Paris, Montreuil ».');
          res = await adresse(a.adresse, { host });
        } else if (P.name === 'immeubles_paris') {
          const L = typeof a.adresses === 'string' ? a.adresses.split(/[|\n]/) : a.adresses;
          if (!Array.isArray(L) || !L.length) return refus('Argument « adresses » manquant : un tableau d\'adresses en texte (10 au plus).');
          res = { resultats: await Promise.all(L.map(q => String(q).trim()).filter(Boolean).slice(0, 10).map(q => adresse(q, { host, walk: false, court: true }))) };
          if (L.length > 10) res.note = 'Seules les 10 premières adresses ont été traitées.';
        } else if (P.name === 'voie_paris_graphie') {
          if (typeof a.voie !== 'string' || !a.voie.trim()) return refus('Argument « voie » manquant : le nom d\'une voie, par exemple « rue Laffitte ».');
          res = await voie(a.voie, typeof a.commune === 'string' ? a.commune : '');
          if (!res) return refus('Voie introuvable. Hors de Paris, préciser la commune.');
        } else if (P.name === 'recherche_paris_graphie') {
          res = await recherche(a, host);
          if (res.statut !== 'ok') return refus(JSON.stringify(res));
        } else if (P.name === 'fiche_paris_graphie') {
          if (typeof a.adresse !== 'string' || !a.adresse.trim()) return refus('Argument « adresse » manquant : une adresse en texte, par exemple « 40 rue Laffitte ».');
          res = await ficheLien(a, host);
          if (res.statut === 'arguments invalides') return refus(JSON.stringify(res));
        } else if (P.name === 'bilan_paris_graphie') {
          if (typeof a.adresse !== 'string' || !a.adresse.trim()) return refus('Argument « adresse » manquant : une adresse en texte, par exemple « 40 rue Laffitte ».');
          res = await bilan(a, host);
          if (res.statut === 'arguments invalides') return refus(JSON.stringify(res));
        } else if (P.name === 'sources_paris_graphie') res = await site('api/sources.json');
        else return { jsonrpc: '2.0', id: r.id, error: { code: -32602, message: 'outil inconnu' } };
      } catch (e) { return refus('Erreur : ' + String(e && e.message || e)); }
      if (!res) return refus('Données momentanément indisponibles.');
      return ok({ content: [{ type: 'text', text: JSON.stringify(res) }], structuredContent: res });
    }
    return { jsonrpc: '2.0', id: r.id, error: { code: -32601, message: 'méthode non prise en charge' } };
  };
  const out = Array.isArray(m) ? (await Promise.all(m.map(one))).filter(Boolean) : await one(m);
  if (!out || (Array.isArray(out) && !out.length)) return new Response(null, { status: 202, headers: CORS });
  return J(out, 200, false);
}

// tous les bâtiments d'une voie ; hors de Paris, la commune donne la carte
async function voie(n, cm = '') {
  const G = await gp(), gc = cm && !/^paris\b/i.test(cm) ? await geocode(n + ', ' + cm) : null;
  const cartes = !cm || /^paris\b/i.test(cm) ? ['75'] : gc && gc.carte && gc.carte !== '75' ? [gc.carte] : Object.keys(G.cartes).filter(c => c !== '75');
  for (const c of cartes) { const V = await voieData(n, c, cm); if (V) { const { calculs, ...R } = V; return R; } }          // « calculs » ne sert qu'à l'outil de bilan
  return null;
}
async function route(req, u, host, p) {
  if (p === '/') return J(DOC(host), 200, true, true);
  if (p === '/sources') { const S = await site('api/sources.json'); return S ? J(S) : J({ erreur: 'sources momentanément indisponibles' }, 503, false); }
  if (p === '/adresse') { const q = u.searchParams.get('q'); if (!q) return J({ erreur: 'paramètre q manquant' }, 400); const o = await adresse(q, { host, walk: u.searchParams.get('marche') !== '0' }); return J(o, trouve(o) ? 200 : 404); }
  if (p === '/adresses') { const L = (u.searchParams.get('q') || '').split('|').map(s => s.trim()).filter(Boolean); if (!L.length) return J({ erreur: 'paramètre q manquant (adresses séparées par |)' }, 400); return J({ resultats: await Promise.all(L.slice(0, 10).map(q => adresse(q, { host, walk: false, court: true }))), ...(L.length > 10 ? { note: 'Seules les 10 premières adresses ont été traitées.' } : {}), sources: 'https://' + host + '/sources' }); }
  if (p === '/voie') {
    const n = u.searchParams.get('nom'), cm = u.searchParams.get('commune') || ''; if (!n) return J({ erreur: 'paramètre nom manquant' }, 400);
    const V = await voie(n, cm); return V ? J(V) : J({ erreur: 'voie introuvable' }, 404);
  }
  if (p === '/recherche') { const o = await recherche(Object.fromEntries(u.searchParams), host); return J(o, o.statut === 'ok' ? 200 : o.statut === 'commune inconnue' ? 404 : /indisponibles/.test(o.statut) ? 503 : 400, o.statut === 'ok'); }
  if (p === '/bilan') { const a = Object.fromEntries(u.searchParams); a.adresse = a.adresse || a.q; if (!a.adresse) return J({ erreur: 'paramètre adresse manquant' }, 400);
    const o = await bilan(a, host); return J(o, /^ok/.test(o.statut) ? 200 : o.statut === 'arguments invalides' ? 400 : o.statut === 'calcul indisponible' ? 503 : 404, false); }
  if (p === '/openapi.json') return J(OPENAPI(host));
  return J({ erreur: 'point d\'accès inconnu', aide: 'https://' + host + '/' }, 404);
}

export default {
  async fetch(req, env, ctx) {
    const u = new URL(req.url), host = u.host, p = u.pathname.replace(/^\/v1(?=\/|$)/, '').replace(/\/+$/, '') || '/';   // /v1/… : même API, adresse figée pour les programmes
    if (req.method === 'OPTIONS') return new Response(null, { headers: CORS });
    try {
      if (env && env.LIMITE && p !== '/') {          // limite de débit par adresse IP (liaison « ratelimits » de wrangler.toml)
        const { success } = await env.LIMITE.limit({ key: req.headers.get('cf-connecting-ip') || 'anonyme' });
        if (!success) return new Response(JSON.stringify({ erreur: 'trop de requêtes : 120 par minute au plus, réessayer dans une minute' }), { status: 429, headers: { 'content-type': 'application/json; charset=utf-8', 'retry-after': '60', ...CORS } });
      }
      if (req.method === 'POST' && (p === '/mcp' || p === '/' || p === '/sse')) return await mcp(req, host);   // MCP, y compris si l'adresse saisie est la racine
      if (p === '/mcp') return new Response(null, { status: 405, headers: { allow: 'POST', ...CORS } });
      if (req.method !== 'GET' && req.method !== 'HEAD') return J({ erreur: 'méthode non prise en charge' }, 405, false);
      const cle = new Request(u.toString(), { method: 'GET' }), C = typeof caches !== 'undefined' && caches.default;
      const deja = C && await C.match(cle); if (deja) return deja;
      const R = await route(req, u, host, p);
      if (C && R.status === 200 && ctx) ctx.waitUntil(C.put(cle, R.clone()));
      return R;
    } catch (e) { return J({ erreur: String(e && e.message || e) }, 500, false); }
  }
};
