// API Paris-graphie (Bouchaud Architectes) : lit les fichiers publiés du site (Paris à la racine, cartes du Grand Paris dans 92/ 93/ 94/).
// gp.json (racine) : cartes, origine des coordonnées de chacune et routage des adresses (code INSEE ou code postal → carte).
const SITE = 'https://paris-graphie.bouchaudarchitectes.com/';
const KY = 110574;
const CORS = { 'access-control-allow-origin': '*', 'access-control-allow-methods': 'GET, POST, OPTIONS', 'access-control-allow-headers': 'content-type, mcp-session-id, mcp-protocol-version' };
const J = (o, st = 200, cache = true) => new Response(JSON.stringify(o, null, 1), { status: st, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': cache ? 'public, max-age=600' : 'no-store', ...CORS } });

async function site(path, ttl = 3600) {          // fichier publié (parfois compressé en gzip sans en-tête)
  const r = await fetch(SITE + path, { cf: { cacheTtl: ttl, cacheEverything: true } });
  if (!r.ok) return null;
  const b = new Uint8Array(await r.arrayBuffer());
  const txt = (b[0] === 0x1f && b[1] === 0x8b) ? await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).text() : new TextDecoder().decode(b);
  return JSON.parse(txt);
}
const slug = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const nz = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();

let GPJ = null;
const gp = async () => GPJ || (GPJ = await site('gp.json') || { cartes: { '75': { nom: 'Paris', dossier: '', lon0: 2.2255, lat0: 48.8162 } }, routage: { par_insee: {}, par_code_postal: {}, codes_postaux_ambigus: {} } });
function carteDe(J, p) {
  const R = J.routage, c = String(p.citycode || '');
  if (c.startsWith('751')) return '75';
  return R.par_insee[c] || (p.postcode && !R.codes_postaux_ambigus[p.postcode] && R.par_code_postal[p.postcode]) || null;
}
async function geocode(q) {          // adresse dans Paris ou la Métropole du Grand Paris : { p: propriétés IGN, carte }
  const J = await gp();
  const essai = async t => {
    const r = await fetch('https://data.geopf.fr/geocodage/search?limit=10&index=address&q=' + encodeURIComponent(t)).then(r => r.json()).catch(() => null);
    const tz = ' ' + nz(t) + ' ', F = (r && r.features || []).slice();
    F.sort((a, b) => tz.includes(' ' + nz(b.properties.city || '#') + ' ') - tz.includes(' ' + nz(a.properties.city || '#') + ' '));   // la commune écrite l'emporte
    for (const f of F) { const c = carteDe(J, f.properties); if (c) return { p: f.properties, carte: c }; }
    return null;
  };
  return await essai(q) || (/paris|750\d\d|\b9[1-5]\d{3}\b/i.test(q) ? null : await essai(q + ' Paris'));
}
const base = (J, c) => SITE + J.cartes[c].dossier;
const INDEX = {};
async function voieSlug(street, c = '75', city = '') {
  const J = await gp();
  INDEX[c] = INDEX[c] || await site(J.cartes[c].dossier + 'api/voies.json');
  const z = nz(street), cz = nz(city), I = INDEX[c];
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
      const r = await fetch(`https://data.geopf.fr/navigation/itineraire?resource=bdtopo-osrm&profile=pedestrian&optimization=shortest&start=${lon},${lat}&end=${glo.toFixed(6)},${gla.toFixed(6)}&distanceUnit=meter&timeUnit=minute&getSteps=false&geometryFormat=polyline`).then(r => r.json());
      if (r && r.distance > 0) return { station: g[2], distance_a_pied_m: Math.round(r.distance), temps_a_pied_min: Math.max(1, Math.round(r.distance / 75)), calcul: 'itinéraire piéton IGN' };
    } catch (e) {}
    return { station: g[2], distance_a_pied_m: Math.round(d * 1.3), temps_a_pied_min: Math.max(1, Math.round(d * 1.3 / 75)), calcul: 'estimation (vol d\'oiseau × 1,3)' };
  }));
  return R.sort((a, b) => a.distance_a_pied_m - b.distance_a_pied_m).slice(0, 3);
}

async function adresse(q, opts = {}) {
  const G = await geocode(q), J = await gp();
  if (!G || !G.p.street) return { saisie: q, statut: 'adresse introuvable à Paris et dans la Métropole du Grand Paris' };
  const g = G.p, c = G.carte, B = base(J, c);
  const V = await voieData(g.street, c, g.city);
  if (!V) return { saisie: q, statut: 'voie absente des données', voie: g.street };
  const num = String(g.housenumber || '').toLowerCase().replace(/^(\d+)\s*(bis|ter|quater|b|t|q)?$/, (m, n, s) => n + (s ? ' ' + ({ b: 'bis', t: 'ter', q: 'quater' }[s] || s) : ''));
  let k = V.numeros[num], approx = false;
  if (k == null && g.housenumber) {           // numéro absent : le plus proche du même côté
    const n0 = parseInt(g.housenumber); let bd = 1e9;
    for (const [n, b] of Object.entries(V.numeros)) { const d = Math.abs(parseInt(n) - n0); if ((parseInt(n) - n0) % 2 === 0 && d < bd) { bd = d; k = b; } }
    if (bd > 6) k = null; else approx = true;
  }
  if (k == null) return { saisie: q, statut: 'aucun bâtiment rattaché à cette adresse', adresse: g.label };
  const row = Object.fromEntries(V.champs.map((c, i) => [c, V.batiments[k][i]]).filter(([, v]) => v !== null && v !== ''));
  const out = { saisie: q, statut: approx ? 'ok (numéro voisin)' : 'ok', adresse: g.label, commune: g.city, territoire: J.cartes[c].nom, batiment: Number(k), carte: B + '?b=' + row.lon + ',' + row.lat, indicateurs: row };
  if (opts.walk !== false && row.lon) out.metro_rer_a_pied = await walk(row.lon, row.lat, c);
  out.sources = 'https://' + opts.host + '/sources';
  out.editeur = 'Paris-graphie, Bouchaud Architectes (https://www.bouchaudarchitectes.com/hors-piste/paris-graphie)';
  out.avertissement = 'Données ouvertes, rattachements approximatifs ; surface de plancher et indice de vacance sont des estimations. Vérifier sur les sources.';
  return out;
}

const DOC = host => ({
  nom: 'API Paris-graphie (Bouchaud Architectes)',
  editeur: 'Bouchaud Architectes, Paris',
  presentation: 'https://www.bouchaudarchitectes.com/hors-piste/paris-graphie',
  contact: 'h.bokobza@bouchaudarchitectes.com (anomalie, réclamation, question)',
  description: 'Indicateurs des immeubles de Paris et de la Métropole du Grand Paris, 130 communes (âge, hauteur, niveaux, surface de plancher estimée, usages, DPE, patrimoine, PLU, autorisations d\'urbanisme, occupants, propriétaires personnes morales, suspicion de vacance des bureaux), mis à jour chaque semaine à partir de données ouvertes.',
  carte: SITE,
  cartes: { Paris: SITE, 'Hauts-de-Seine et Argenteuil': SITE + '92/', 'Seine-Saint-Denis': SITE + '93/', 'Val-de-Marne et 6 communes de l\'Essonne': SITE + '94/' },
  hors_paris: 'Mêmes indicateurs, sauf les couches propres à la Ville de Paris (PLU bioclimatique chiffré, Commission du Vieux Paris) ; permis : Sitadel.',
  points_d_acces: {
    ['https://' + host + '/adresse?q=40 rue Laffitte']: 'un immeuble, avec distances à pied au métro et RER (ajouter &marche=0 pour les omettre)',
    ['https://' + host + '/adresses?q=12 rue de Rivoli|3 boulevard Haussmann']: 'jusqu\'à 10 adresses séparées par | (sans distances à pied)',
    ['https://' + host + '/voie?nom=rue Laffitte']: 'tous les bâtiments d\'une voie (Paris) ; hors Paris, ajouter la commune : /voie?nom=rue de Paris&commune=Montreuil',
    ['https://' + host + '/sources']: 'sources, producteur de chaque indicateur et dates d\'extraction',
    ['https://' + host + '/mcp']: 'serveur MCP (outils pour assistants IA, transport HTTP)'
  },
  licence: 'Données ouvertes (ODbL ou Licence Ouverte selon le producteur). Citer les sources listées sur /sources.'
});

// ---------- serveur MCP minimal (JSON-RPC sur HTTP, sans état)
const TOOLS = [
  { name: 'immeuble_paris', description: 'Indicateurs d\'un immeuble de Paris ou de la Métropole du Grand Paris (130 communes) à partir de son adresse : année, hauteur, niveaux, surface de plancher estimée, usages, DPE, patrimoine, PLU, permis, occupants, propriétaires personnes morales, suspicion de vacance, métro et RER à pied. Avec les sources.', inputSchema: { type: 'object', properties: { adresse: { type: 'string', description: 'Adresse à Paris ou dans le Grand Paris, avec la commune hors Paris, ex. 40 rue Laffitte ou 5 rue de Paris, Montreuil' } }, required: ['adresse'] } },
  { name: 'immeubles_paris', description: 'Mêmes indicateurs pour une liste d\'adresses à Paris et dans le Grand Paris, mêlées (10 au plus par appel), sans distances à pied.', inputSchema: { type: 'object', properties: { adresses: { type: 'array', items: { type: 'string' } } }, required: ['adresses'] } },
  { name: 'sources_paris_graphie', description: 'Liste des sources de données, producteur de chaque indicateur et dates d\'extraction.', inputSchema: { type: 'object', properties: {} } }
];
async function mcp(req, host) {
  const m = await req.json().catch(() => null);
  const one = async r => {
    if (!r || r.id === undefined) return null;   // notification
    const ok = result => ({ jsonrpc: '2.0', id: r.id, result });
    if (r.method === 'initialize') return ok({ protocolVersion: (r.params && r.params.protocolVersion) || '2025-03-26', capabilities: { tools: {} }, serverInfo: { name: 'paris-graphie', version: '1.0' }, instructions: 'Paris-graphie, outil de Bouchaud Architectes : données ouvertes sur les immeubles de Paris et de la Métropole du Grand Paris (130 communes). Toujours citer les sources renvoyées. Contact : h.bokobza@bouchaudarchitectes.com' });
    if (r.method === 'ping') return ok({});
    if (r.method === 'resources/list') return ok({ resources: [] });
    if (r.method === 'resources/templates/list') return ok({ resourceTemplates: [] });
    if (r.method === 'prompts/list') return ok({ prompts: [] });
    if (r.method === 'tools/list') return ok({ tools: TOOLS });
    if (r.method === 'tools/call') {
      const a = (r.params && r.params.arguments) || {}; let res;
      try {
      if (r.params.name === 'immeuble_paris') res = await adresse(String(a.adresse || ''), { host });
      else if (r.params.name === 'immeubles_paris') res = await Promise.all((a.adresses || []).slice(0, 10).map(q => adresse(String(q), { host, walk: false })));
      else if (r.params.name === 'sources_paris_graphie') res = await site('api/sources.json');
      else return { jsonrpc: '2.0', id: r.id, error: { code: -32602, message: 'outil inconnu' } };
      } catch (e) { return ok({ content: [{ type: 'text', text: 'Erreur : ' + String(e && e.message || e) }], isError: true }); }
      return ok({ content: [{ type: 'text', text: JSON.stringify(res) }] });
    }
    return { jsonrpc: '2.0', id: r.id, error: { code: -32601, message: 'méthode non prise en charge' } };
  };
  const out = Array.isArray(m) ? (await Promise.all(m.map(one))).filter(Boolean) : await one(m);
  if (!out || (Array.isArray(out) && !out.length)) return new Response(null, { status: 202, headers: CORS });
  return J(out, 200, false);
}

export default {
  async fetch(req) {
    const u = new URL(req.url), host = u.host, p = u.pathname.replace(/\/+$/, '') || '/';
    if (req.method === 'OPTIONS') return new Response(null, { headers: CORS });
    try {
      if (req.method === 'POST' && (p === '/mcp' || p === '/' || p === '/sse')) return mcp(req, host);   // MCP, y compris si l'adresse saisie est la racine
      if (p === '/mcp') return new Response(null, { status: 405, headers: { allow: 'POST', ...CORS } });
      if (p === '/') return J(DOC(host));
      if (p === '/sources') return J(await site('api/sources.json'));
      if (p === '/adresse') { const q = u.searchParams.get('q'); if (!q) return J({ erreur: 'paramètre q manquant' }, 400); return J(await adresse(q, { host, walk: u.searchParams.get('marche') !== '0' })); }
      if (p === '/adresses') { const L = (u.searchParams.get('q') || '').split('|').map(s => s.trim()).filter(Boolean).slice(0, 10); return J({ resultats: await Promise.all(L.map(q => adresse(q, { host, walk: false }))), sources: 'https://' + host + '/sources' }); }
      if (p === '/voie') {
        const n = u.searchParams.get('nom'), cm = u.searchParams.get('commune') || ''; if (!n) return J({ erreur: 'paramètre nom manquant' }, 400);
        const G = await gp(), gc = cm && !/^paris\b/i.test(cm) ? await geocode(n + ', ' + cm) : null;   // la commune donne la carte
        const cartes = !cm || /^paris\b/i.test(cm) ? ['75'] : gc && gc.carte !== '75' ? [gc.carte] : Object.keys(G.cartes).filter(c => c !== '75');
        for (const c of cartes) { const V = await voieData(n, c, cm); if (V) return J(V); }
        return J({ erreur: 'voie introuvable' }, 404);
      }
      return J({ erreur: 'point d\'accès inconnu', aide: 'https://' + host + '/' }, 404);
    } catch (e) { return J({ erreur: String(e && e.message || e) }, 500); }
  }
};
