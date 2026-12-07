"""Mobilier urbain et arrêts de bus.
- arrets()   : arrêts de bus du référentiel d'Île-de-France Mobilités (un point par poteau d'arrêt, avec son nom). Toutes les cartes.
- mobilier() : Paris seulement. Traits du Plan de voirie de la Ville de Paris (Direction de la voirie et des déplacements, ODbL), repris
  tels que dessinés : abris voyageurs et points d'arrêt ; jardinières, bancs et corbeilles de rue ; kiosques, toilettes publiques et
  panneaux publicitaires. Le plan ne dit pas, trait par trait, de quel objet il s'agit : chaque calque porte donc le nom du jeu entier.
  Les bornes, barrières et potelets (1,6 million de traits) ne sont pas repris : trop lourds pour un calque.
  Panneaux d'affichage : emplacements publiés par la Ville (affichage associatif et d'opinion, conseils de quartier)."""
from core import *
from shapely.ops import linemerge, unary_union
import step_transport

ODS = 'https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/%s/exports/geojson'
PLAN = [  # calque, jeu, nombre minimal de traits attendu, libellé
    ('mabri', 'plan-de-voirie-mobiliers-urbains-abris-voyageurs-points-darrets-bus', 60000, 'Abri voyageurs ou point d\'arrêt de bus (trait du plan de voirie)'),
    ('mbanc', 'plan-de-voirie-mobiliers-urbains-jardinieres-bancs-corbeilles-de-rue', 150000, 'Jardinière, banc ou corbeille de rue (trait du plan de voirie)'),
    ('mkio', 'plan-de-voirie-mobiliers-urbains-kiosques-toilettes-publiques-panneaux-publicita', 60000, 'Kiosque, toilettes publiques ou panneau publicitaire (trait du plan de voirie)'),
]
MAILLE = 100   # les traits (1 m en moyenne) sont réunis par maille de 100 m : 30 fois moins d'objets, même dessin

def arrets(st):
    Z = step_transport.zone()
    F = [(g, p) for g, p in load_geojson(step_transport.idfm('arrets', 2_000_000)) if str(p.get('arrtype') or '').lower() == 'bus' and g.intersects(Z)]
    if len(F) < (2000 if T.PARIS else 100): raise RuntimeError('arrêts de bus : %d seulement' % len(F))
    overlay(st, 'abus', F, 'pt', lambda p: 0, lambda p: 'Arrêt de bus : %s%s' % (p.get('arrname') or 'sans nom', (' (%s)' % p['arrtown']) if p.get('arrtown') else ''))

def mobilier(st):
    for oid, jeu, mini, lib in PLAN:
        F = load_geojson(fetch(ODS % jeu + '?select=geo_shape', jeu + '.geojson', min_size=10_000_000))
        if len(F) < mini: raise RuntimeError('%s : %d traits seulement' % (jeu, len(F)))
        G = {}
        for g, p in F:
            if g.is_empty: continue
            c = g.centroid; G.setdefault((int(c.x // MAILLE), int(c.y // MAILLE)), []).append(g)
        overlay(st, oid, [(linemerge(unary_union(v)) if len(v) > 1 else v[0], None) for v in G.values()], 'line', lambda p: 0, lambda p: lib, tol=0.05)
    P = []
    for g, p in load_geojson(fetch(ODS % 'panneaux_d_affichage_associatifs', 'panneaux_asso.geojson', min_size=20_000)):
        f = [t for t, k in (('grand format', 'grand_format'), ('petit format', 'petit_format')) if p.get(k)]
        P.append((g, (0, ' · '.join(x for x in ['Affichage associatif et d\'opinion', p.get('localisation'), p.get('precisions'), ', '.join(f)] if x))))
    for g, p in load_geojson(fetch(ODS % 'adresses_des_panneaux_cq', 'panneaux_cq.geojson', min_size=20_000)):
        P.append((g, (1, ' · '.join(x for x in ['Panneau du conseil de quartier ' + (p.get('conseil_de_quartier_concerne') or ''), p.get('adresse'), p.get('precision'), p.get('type_de_panneau_vitre_ou_sans_vitre')] if x))))
    if len(P) < 300: raise RuntimeError('panneaux d\'affichage : %d seulement' % len(P))
    overlay(st, 'paff', P, 'pt', lambda p: p[0], lambda p: p[1])

# ---------- poteaux : éclairage public et signalisation lumineuse (Ville de Paris, Direction de la voirie et des déplacements, ODbL) ----------
ECL_HORS = {'Galerie', 'Plafond', 'Eclairage Poste et Galeries de service', 'Porte LAC RATP'}   # ouvrages en souterrain ou en galerie
ECL_SOL = {'Candélabre', 'Mât'}; ECL_FAC = {'Console', 'Applique', 'Lanterne'}

def _haut(v):
    try: h = float(v)
    except (TypeError, ValueError): return ''
    return ('%g m' % h).replace('.', ',') if h > 0 else ''

def poteaux(st):
    """Un point par ouvrage (les jeux ont une ligne par lampe). L'éclairage en souterrain ou en galerie est écarté."""
    E = {}
    for g, p in load_geojson(fetch(ODS % 'eclairage-public' + '?select=cod_ouvrag,lib_ouvrag,voie_categorie,support_libelle,support_hauteur,geo_point_2d', 'eclairage_public.geojson', min_size=10_000_000)):
        if p.get('lib_ouvrag') in ECL_HORS or p.get('voie_categorie') == 'SOUTERRAINS': continue
        E.setdefault(p.get('cod_ouvrag'), (g, p))
    if len(E) < 60000: raise RuntimeError('éclairage public : %d ouvrages seulement' % len(E))
    overlay(st, 'ecl', list(E.values()), 'pt', lambda p: 0 if p.get('lib_ouvrag') in ECL_SOL else 1 if p.get('lib_ouvrag') in ECL_FAC else 2,
            lambda p: ' · '.join(x for x in [p.get('lib_ouvrag') or 'Éclairage', p.get('support_libelle'), _haut(p.get('support_hauteur'))] if x))
    F = {}
    for g, p in load_geojson(fetch(ODS % 'signalisation-tricolore' + '?select=cod_ouvrag,lib_ouvrag,lib_suppor,geo_point_2d', 'signalisation_tricolore.geojson', min_size=10_000_000)):
        F.setdefault(p.get('cod_ouvrag'), (g, p))
    if len(F) < 15000: raise RuntimeError('signalisation tricolore : %d ouvrages seulement' % len(F))
    overlay(st, 'feux', list(F.values()), 'pt', lambda p: 0 if str(p.get('lib_ouvrag') or '').startswith('Feux') else 1,
            lambda p: ' · '.join(x for x in [p.get('lib_ouvrag') or 'Signalisation', p.get('lib_suppor')] if x))
    # fontaines à boire (Eau de Paris) et toilettes publiques
    FT = {'FONTNE_WALLACE': 'Fontaine Wallace', 'FONTAINE_BOIS': 'Fontaine des bois, parcs et jardins', 'FONTAINE_2EN1': 'Fontaine et brumisateur', 'FONTAINE_ARCEAU': 'Fontaine Arceau',
          'BORNE_FONTAINE': 'Borne-fontaine', 'FTNE_PETILLANTE': 'Fontaine d\'eau pétillante', 'FONTAINE_TOTEM': 'Fontaine Totem', 'FTNE_POING_EAU': 'Fontaine Poing d\'eau',
          'FONTAINE_ALBIEN': 'Fontaine de l\'Albien (puits artésien)', 'FTNE_MILLENAIRE': 'Fontaine du Millénaire'}
    P = []
    for g, p in load_geojson(fetch(ODS % 'fontaines-a-boire', 'fontaines.geojson', min_size=100_000)):
        t = p.get('type_objet')
        P.append((g, (0 if t == 'FONTNE_WALLACE' else 1, ' · '.join(x for x in [FT.get(t) or 'Fontaine à boire', p.get('modele') if p.get('modele') not in (None, 'Particulier') else None,
                                                                      'hors service à la date du relevé' if p.get('dispo') == 'NON' else None] if x))))
    nf = len(P)
    for g, p in load_geojson(fetch(ODS % 'sanisettesparis', 'sanisettes.geojson', min_size=50_000)):
        P.append((g, (2, ' · '.join(x for x in [p.get('type') or 'Toilettes publiques', p.get('adresse'), p.get('horaire'), 'accessible PMR' if p.get('acces_pmr') == 'Oui' else None,
                                              p.get('statut') if p.get('statut') not in (None, 'En service') else None] if x))))
    if nf < 800 or len(P) - nf < 300: raise RuntimeError('fontaines et toilettes : %d et %d seulement' % (nf, len(P) - nf))
    overlay(st, 'feau', P, 'pt', lambda p: p[0], lambda p: p[1])

# ---------- Grand Paris : relevé OpenStreetMap (ODbL) et, dans les Hauts-de-Seine, relevés du Département sur ses routes ----------
OSM_Q = ('[out:json][timeout:300];(nwr["amenity"~"^(bench|waste_basket|drinking_water|toilets|shelter)$"](%(b)s);'
         'node["highway"~"^(street_lamp|traffic_signals)$"](%(b)s);node["highway"="bus_stop"]["shelter"="yes"](%(b)s););out tags center;')
# Lampadaires, bancs et corbeilles : OpenStreetMap ne les relève de façon dense que dans quelques communes. Une commune n'est montrée
# que si le relevé y dépasse ce nombre d'objets au km² ; ailleurs, rien n'est affiché plutôt qu'un semis trompeur.
SEUIL = {'street_lamp': 300, 'bench': 60, 'waste_basket': 40}
CD92 = 'https://opendata.hauts-de-seine.fr/api/explore/v2.1/catalog/datasets/%s/exports/geojson'

def _osm_type(t):
    a = t.get('amenity'); h = t.get('highway')
    if a == 'shelter': return 'abri' if t.get('shelter_type') == 'public_transport' else None
    if h == 'bus_stop': return 'arret_abrite'
    if a == 'toilets': return None if t.get('access') in ('private', 'customers', 'no') else a
    return a if a in ('bench', 'waste_basket', 'drinking_water') else h if h in ('street_lamp', 'traffic_signals') else None

def _calque(st, oid, feats, lab):
    """Calque de points dont la légende est écrite par la chaîne (elle dépend de la carte)."""
    out = [[c, l, int(round(g.x * 10)), int(round(g.y * 10))] for g, c, l in feats]
    if not out: log('  calque %-9s aucun objet, non écrit' % oid); return
    st.put_file('ov_%s.json' % oid, {'k': 'pt', 'f': out, 'lab': lab})
    log('  calque %-9s %6d objets' % (oid, len(out)))

def _liste(noms):
    return ', '.join(sorted(noms)) if noms else 'aucune'

def mobilier_gp(st):
    import shapely, step_osm_metro
    from shapely.geometry import Point, shape
    E = None; err = None
    for k in range(12):
        u = step_osm_metro.EP[k % len(step_osm_metro.EP)]
        try:
            req = urllib.request.Request(u, data=urllib.parse.urlencode({'data': OSM_Q % {'b': step_osm_metro.BB}}).encode(), headers=dict(UA, **{'Content-Type': 'application/x-www-form-urlencoded'}))
            with urllib.request.urlopen(req, timeout=330) as r: d = json.loads(r.read())
            if len(d.get('elements', [])) >= 5000: E = d['elements']; break
            err = 'réponse trop courte (%d éléments)' % len(d.get('elements', []))
        except Exception as e: err = str(e)
        log('  Overpass', u, 'échec :', err[:120]); time.sleep(40)
    if E is None: raise RuntimeError('Overpass indisponible : %s' % err)
    noms = [T._f[i]['properties']['nom'] for i in T.INSEE]
    G = [proj(shape(T._f[i]['geometry'])) for i in T.INSEE]; tree = shapely.STRtree(G); km2 = [g.area / 1e6 for g in G]
    P = {}; vu = set()
    for e in E:
        c = e if 'lat' in e else e.get('center'); ty = _osm_type(e.get('tags', {}))
        if not c or not ty or (e['type'], e['id']) in vu: continue
        vu.add((e['type'], e['id'])); p = proj(Point(c['lon'], c['lat']))
        i = next((int(j) for j in tree.query(p) if G[j].contains(p)), None)
        if i is not None: P.setdefault(ty, []).append((p, i, e.get('tags', {})))
    log('  OSM mobilier :', {t: len(v) for t, v in P.items()})
    # abris voyageurs : l'abri lui-même, sinon l'arrêt décrit comme abrité ; dans les Hauts-de-Seine, le relevé du Département d'abord
    A = []; src_dep = []
    if T.CODE == '92':
        for g, p in load_geojson(fetch(CD92 % 'abribus-sur-la-voirie-departementale', 'cd92_abribus.geojson', min_size=50_000)):
            lg = p.get('ligne'); lg = ', '.join(lg) if isinstance(lg, list) else (lg or '')
            src_dep.append((g, 1, ' · '.join(x for x in ['Abri voyageurs (relevé du Département)', p.get('nom_rd'), (p.get('adresse') or '').title(), ('lignes ' + lg) if lg else None] if x)))
        if len(src_dep) < 500: raise RuntimeError('abribus du Département : %d seulement' % len(src_dep))
    pris = [g for g, _, _ in src_dep]; tr = shapely.STRtree(pris) if pris else None
    for ty in ('abri', 'arret_abrite'):
        for p, i, t in P.get(ty, []):
            if tr is not None and tr.query(p.buffer(20 if ty == 'abri' else 30)).size: continue
            A.append((p, 0, 'Abri voyageurs%s (relevé OpenStreetMap)' % ((' : ' + t['name']) if t.get('name') else '')))
        pris = pris + [g for g, _, _ in A]; tr = shapely.STRtree(pris) if pris else None
    if len(A) < 300: raise RuntimeError('abris voyageurs : %d seulement' % len(A))
    _calque(st, 'gabri', A + src_dep, ['Abri voyageurs relevé dans OpenStreetMap (relevé bénévole, peut être incomplet)'] +
            (['Abri voyageurs relevé par le Département sur ses routes'] if src_dep else []))
    F = P.get('traffic_signals', [])
    if len(F) < 300: raise RuntimeError('feux tricolores : %d seulement' % len(F))
    _calque(st, 'gfeux', [(p, 0, 'Feu tricolore (relevé OpenStreetMap)') for p, i, t in F],
            ['Feu tricolore, placé sur la chaussée et non au pied du poteau (relevé OpenStreetMap, peut être incomplet)'])
    W = [(p, 0, 'Point d\'eau potable%s (relevé OpenStreetMap)' % ((' : ' + t['name']) if t.get('name') else '')) for p, i, t in P.get('drinking_water', [])]
    W += [(p, 1, ' · '.join(x for x in ['Toilettes publiques (relevé OpenStreetMap)', t.get('name'), 'payantes' if t.get('fee') == 'yes' else 'gratuites' if t.get('fee') == 'no' else None,
                                         'accessibles en fauteuil' if t.get('wheelchair') == 'yes' else None, t.get('opening_hours')] if x)) for p, i, t in P.get('toilets', [])]
    if len(W) < 100: raise RuntimeError('points d\'eau et toilettes : %d seulement' % len(W))
    _calque(st, 'geau', W, ['Point d\'eau potable (relevé OpenStreetMap, peut être incomplet)', 'Toilettes publiques (relevé OpenStreetMap, peut être incomplet)'])
    # lampadaires, bancs, corbeilles : seulement les communes où le relevé est dense
    def releve(ty):
        n = [0] * len(G)
        for p, i, t in P.get(ty, []): n[i] += 1
        return {i for i in range(len(G)) if n[i] / km2[i] >= SEUIL[ty]}
    ok = {ty: releve(ty) for ty in SEUIL}
    for ty in SEUIL: log('  %s : %d communes relevées (%s)' % (ty, len(ok[ty]), _liste(noms[i] for i in ok[ty])))
    L = [(p, 0, ' · '.join(x for x in ['Lampadaire (relevé OpenStreetMap)', {'bracket': 'sur console', 'wall_mounted': 'en façade', 'straight_mast': 'sur mât', 'bent_mast': 'sur crosse'}.get(t.get('lamp_mount') or ''),
                                      _haut(t.get('height'))] if x)) for p, i, t in P.get('street_lamp', []) if i in ok['street_lamp']]
    _calque(st, 'gecl', L, ['Lampadaire (relevé OpenStreetMap). Communes où le relevé est assez dense pour être montré : %s.' % _liste(noms[i] for i in ok['street_lamp'])])
    B = [(p, 0, 'Banc (relevé OpenStreetMap)') for p, i, t in P.get('bench', []) if i in ok['bench']]
    B += [(p, 1, 'Corbeille de rue (relevé OpenStreetMap)') for p, i, t in P.get('waste_basket', []) if i in ok['waste_basket']]
    _calque(st, 'gbanc', B, ['Banc (relevé OpenStreetMap). Communes où le relevé est assez dense pour être montré : %s.' % _liste(noms[i] for i in ok['bench']),
                             'Corbeille de rue (relevé OpenStreetMap). Communes où le relevé est assez dense pour être montré : %s.' % _liste(noms[i] for i in ok['waste_basket'])])
    if T.CODE == '92':
        Q = [(g, 0, ' · '.join(x for x in ['Affichage publicitaire', p.get('type_affichage'), p.get('surf_affichage'), p.get('nom_rd'), (p.get('adresse') or '').title()] if x))
             for g, p in load_geojson(fetch(CD92 % 'affichages-publicitaires-sur-la-voirie-departementale', 'cd92_affichages.geojson', min_size=100_000))]
        if len(Q) < 2000: raise RuntimeError('affichages publicitaires du Département : %d seulement' % len(Q))
        _calque(st, 'gpub', Q, ['Affichage publicitaire sur une route départementale (relevé du Département, 2023)'])
