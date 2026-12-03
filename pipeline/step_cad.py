"""Cadastre (Parcellaire Express IGN/DGFiP) : calque des parcelles et parcelles par bâtiment."""
import numpy as np, shapely
from shapely.geometry import shape
from core import *

WFS = ('https://data.geopf.fr/wfs/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=CADASTRALPARCELS.PARCELLAIRE_EXPRESS:parcelle'
       '&count=5000&startIndex={si}&outputFormat=application/json&bbox={a},{b},{c},{d},urn:ogc:def:crs:EPSG::4326')

ETALAB = 'https://cadastre.data.gouv.fr/data/etalab-cadastre/latest/geojson/departements/75/cadastre-75-parcelles.json.gz'

def _wfs_tile(url):
    for i in range(6):
        try:
            return json.loads(http(url, timeout=240))
        except Exception as e:
            log('  tuile cadastre, nouvel essai', i + 1, str(e)[:80]); time.sleep(15 * (i + 1))
    raise RuntimeError('cadastre IGN indisponible')

def parcelles():
    """Parcelles de Paris : fichier Etalab (un seul téléchargement), sinon service WFS de l'IGN par tuiles."""
    p = os.path.join(RAW, 'parcelles.json')
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < 20 * 3600: return json.load(open(p))
    if not T.PARIS: return parcelles_locales(p)
    L = None
    try:
        src = fetch(ETALAB, 'cadastre-75-parcelles.json', min_size=20_000_000)
        L = []
        for x in json.load(open(src))['features']:
            q = x['properties']; idu = q['id']
            x['properties'] = {'idu': idu, 'code_arr': q['commune'][-3:], 'section': q['section'], 'numero': q['numero'], 'contenance': int(q.get('contenance') or 0)}
            L.append(x)
        log('  cadastre Etalab :', len(L), 'parcelles')
    except Exception as e:
        log('  cadastre Etalab indisponible (%s), repli sur le service IGN' % str(e)[:120]); L = None
    if not L:
        P = {}
        for i in range(26):
            for j in range(11):
                lon = 2.22 + i * 0.01; lat = 48.81 + j * 0.01; si = 0
                while True:
                    d = _wfs_tile(WFS.format(si=si, a=lat, b=lon, c=lat + .01, d=lon + .01))
                    for x in d['features']:
                        if x['properties'].get('code_dep') == '75': P[x['properties']['idu']] = x
                    if len(d['features']) < 5000: break
                    si += 5000
        L = list(P.values()); log('  cadastre IGN :', len(L), 'parcelles')
    if len(L) < 60000: raise RuntimeError('cadastre incomplet (%d parcelles)' % len(L))
    json.dump(L, open(p, 'w')); return L

def parcelles_locales(p):
    """Grand Paris : parcelles Etalab des départements de la carte, communes de la carte seulement."""
    L = []
    for d in T.DEPS:
        for x in json.load(gzip.open(T.src(d, 'cadastre-%s-parcelles.json.gz' % d)))['features']:
            q = x['properties']
            if q.get('commune') not in T.INSEE: continue
            x['properties'] = {'idu': q['id'], 'code_arr': q['commune'], 'section': q['section'], 'numero': q['numero'], 'contenance': int(q.get('contenance') or 0)}
            L.append(x)
    log('  cadastre Etalab (%s) : %d parcelles' % (T.NOM, len(L)))
    if len(L) < 20000: raise RuntimeError('cadastre incomplet (%d parcelles)' % len(L))
    json.dump(L, open(p, 'w')); return L

BANDE = 18   # profondeur, en mètres, de la bande de constructibilité principale du PLU bioclimatique de Paris (UG.3.2.4)

def bande(gs, polys, areas, rattaches):
    """Part de l'emprise de chaque bâtiment située à moins de BANDE mètres d'une limite de voie.
    0 = non mesuré (bâtiment hors de toute parcelle), sinon 1 + pourcentage (1 à 101).
    Les voies sont l'espace non cadastré : la réunion des parcelles donne les îlots, comme dans l'outil Coupe.
    Limites : un jardin ou une place cadastrés ne comptent pas comme voie ; le bord de la carte compte comme une voie."""
    U = shapely.union_all(gs)
    U = shapely.buffer(shapely.buffer(U, .5), -.5)      # ferme les interstices de dessin entre parcelles voisines
    fond = shapely.get_parts(shapely.buffer(U, -BANDE)); fond = fond[~shapely.is_empty(fond)]
    loin = np.zeros(len(polys)); out = np.zeros(len(polys), np.uint8)
    if len(fond):
        bi, fi = shapely.STRtree(fond).query(polys, predicate='intersects')
        np.add.at(loin, bi, shapely.area(shapely.intersection(polys[bi], fond[fi])))
    for b in rattaches:
        if areas[b] > 0: out[b] = 1 + int(round(100 * (1 - min(1.0, loin[b] / areas[b]))))
    return out

def run(st):
    g = st.geo(); polys, areas, N = g.polys, g.areas, st.N
    feats = []; geo = []
    for x in parcelles():
        gg = proj(shape(x['geometry'])); p = x['properties']
        lab = 'Parcelle %s %s %s, %s m²' % (p['code_arr'], p['section'], p['numero'].lstrip('0'), f"{p['contenance']:,}".replace(',', ' '))
        feats.append((gg, lab)); geo.append((gg, p['idu'], p['contenance']))
    overlay(st, 'cad', feats, 'poly', lambda p: 0, lambda p: p, tol=0.15)
    gs = np.array([x[0] for x in geo], dtype=object); bad = ~shapely.is_valid(gs); gs[bad] = shapely.make_valid(gs[bad])
    bi, pi = shapely.STRtree(gs).query(polys, predicate='intersects')
    inter = shapely.area(shapely.intersection(polys[bi], gs[pi]))
    acc = collections.defaultdict(list)
    for b, p_, a in zip(bi, pi, inter):
        if a > 0.5 and a > 0.05 * areas[b]: acc[int(b)].append((a, p_))
    st.set_arr('c', {b: [[geo[p_][1], int(geo[p_][2])] for a, p_ in sorted(L, reverse=True)[:4]] for b, L in acc.items()})
    log('cadastre : %d bâtiments rattachés' % len(acc))
    bp = bande(gs, polys, areas, acc); st.put('bp', bp, 'B')
    log('bande de %d m : %d bâtiments mesurés, %d pour moitié au moins dans la bande' % (BANDE, int((bp > 0).sum()), int((bp > 50).sum())))

ETALAB_BAT = 'https://cadastre.data.gouv.fr/data/etalab-cadastre/latest/geojson/departements/75/cadastre-75-batiments.json.gz'
BAT_TYPE = {'01': 0, '02': 1}       # bâti dur, bâti léger (codes du plan cadastral)

def batiments(st):
    """Bâti cadastral (DGFiP, diffusé par Etalab) : calque de contours, à côté des emprises Apur qui portent les données de la carte."""
    if T.PARIS:
        F = json.load(open(fetch(ETALAB_BAT, 'cadastre-75-batiments.json', min_size=10_000_000)))['features']
    else:
        F = [x for d in T.DEPS for x in json.load(gzip.open(T.src(d, 'cadastre-%s-batiments.json.gz' % d)))['features'] if (x.get('properties') or {}).get('commune') in T.INSEE]
    feats = []
    for x in F:
        q = x.get('properties') or {}
        if not x.get('geometry'): continue
        t = str(q.get('type') or '01').zfill(2)
        feats.append((proj(shape(x['geometry'])), (BAT_TYPE.get(t, 0), 'Bâti cadastral %s' % ('léger' if t == '02' else 'en dur'))))
    log('  bâti cadastral Etalab :', len(feats), 'bâtiments')
    if len(feats) < 50000: raise RuntimeError('bâti cadastral incomplet (%d bâtiments)' % len(feats))
    overlay(st, 'cadb', feats, 'poly', lambda p: p[0], lambda p: p[1], tol=0.15)

def voirie(st):
    """Trottoirs, terre-pleins et passages piétons (plan de voirie de la Ville de Paris)."""
    for oid, ds in [('trot', 'plan-de-voirie-trottoirs-emprises'), ('tpl', 'plan-de-voirie-terre-pleins'), ('ppi', 'plan-de-voirie-passages-pietons')]:
        overlay(st, oid, load_geojson(ods(ds)), 'poly', tol=0.15)
