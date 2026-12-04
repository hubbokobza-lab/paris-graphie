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

def ilots(gs):
    """Îlots : réunion des parcelles, interstices de dessin fermés. Ce qui reste hors îlot est compté comme voie, comme dans l'outil Coupe."""
    U = shapely.union_all(gs)
    return shapely.buffer(shapely.buffer(U, .5), -.5)

def bande(U, polys, areas, rattaches):
    """Part de l'emprise de chaque bâtiment située à moins de BANDE mètres d'une limite de voie.
    0 = non mesuré (bâtiment hors de toute parcelle), sinon 1 + pourcentage (1 à 101).
    Limites : un jardin ou une place cadastrés ne comptent pas comme voie ; le bord de la carte compte comme une voie."""
    fond = shapely.get_parts(shapely.buffer(U, -BANDE)); fond = fond[~shapely.is_empty(fond)]
    loin = np.zeros(len(polys)); out = np.zeros(len(polys), np.uint8)
    if len(fond):
        bi, fi = shapely.STRtree(fond).query(polys, predicate='intersects')
        np.add.at(loin, bi, shapely.area(shapely.intersection(polys[bi], fond[fi])))
    for b in rattaches:
        if areas[b] > 0: out[b] = 1 + int(round(100 * (1 - min(1.0, loin[b] / areas[b]))))
    return out

# gabarit-enveloppe sur voie du PLU bioclimatique de Paris (UG.3.2.4), mêmes valeurs que l'outil Coupe (static/src/13-coupe.js)
FIL_H = {'K': 7, 'V': 10, 'O': 12, 'P': 15, 'B': 18, 'N': 20, 'G': 23, 'L': 25}      # verticale selon la couleur du filet ; 'M' (marron foncé) : façade existante
FIL_C = {'P': 0, 'H': 2, 'C': 3, 'L': 4.5, 'M': 4.5}                                  # hauteur du couronnement selon le trait ; 'X' (continu) : quart de cercle selon la voie
c10 = lambda v: math.ceil(v * 10 - 1e-9) / 10

def gabarit(U, polys, bp, hmed, filets):
    """Sommet du gabarit-enveloppe sur voie de chaque bâtiment sur rue, en décimètres (0 = non calculé), et présence d'un filet (1) ou non (0).
    Pour chaque bâtiment dont la moitié au moins de l'emprise est dans la bande : le tronçon de limite d'îlot qui lui fait face est échantillonné tous les 4 m ;
    en chaque point, P est la distance à l'îlot d'en face ; avec un filet à moins de 2,5 m : verticale de la couleur + couronnement du trait ;
    sans filet : verticale 1,25 × P (28 m au plus) + quart de cercle de rayon 0,25 × P (3 à 7 m). Le bâtiment garde le sommet médian de ses points (le plus bas des deux du milieu) : sur un angle, c'est la voie de la plus longue façade.
    Limites : P est mesurée au plus court et non perpendiculairement ; une voie de moins de 3 m est ignorée (interstice de dessin) ; au-delà de 60 m, P vaut 60 m ;
    le sommet est celui de l'enveloppe en fond de bande, pas la verticale à l'alignement ; la surface de nivellement n'est pas prise en compte."""
    N = len(polys); gv = np.zeros(N, np.uint16); gf = np.zeros(N, np.uint8)
    blocs = shapely.get_parts(U); blocs = blocs[shapely.area(blocs) > 1]
    if not len(blocs): return gv, gf
    rings = shapely.get_exterior_ring(blocs); tb = shapely.STRtree(blocs)
    fg = np.array([g for g, p in filets], dtype=object); fp = [p for g, p in filets]; tf = shapely.STRtree(fg) if len(fg) else None
    idx = np.nonzero(bp > 50)[0]
    bi, ki = tb.query(polys[idx], predicate='intersects')
    ar = shapely.area(shapely.intersection(polys[idx][bi], blocs[ki])); own = {}
    for b, k, a in zip(bi, ki, ar):
        if a > own.get(int(b), (0, -1))[0]: own[int(b)] = (a, int(k))
    P_b, P_k, P_g = [], [], []                                  # points d'échantillonnage : bâtiment, îlot, point
    for j, (a, k) in own.items():
        poly = polys[idx[j]]; d0 = shapely.distance(poly, rings[k])
        if d0 > BANDE: continue
        front = shapely.intersection(rings[k], shapely.buffer(poly, d0 + 1.5))
        for ln in shapely.get_parts(front):
            L = shapely.length(ln)
            if L <= 0: continue
            n = max(1, int(L // 4)); 
            for q in shapely.line_interpolate_point(ln, (np.arange(n) + .5) * L / n):
                P_b.append(int(idx[j])); P_k.append(k); P_g.append(q)
    if not P_g: return gv, gf
    P_b = np.array(P_b); P_k = np.array(P_k); P_g = np.array(P_g, dtype=object)
    Pw = np.full(len(P_g), 60.0)                               # largeur de voie : distance à l'îlot d'en face
    pi, ki = tb.query(P_g, predicate='dwithin', distance=60)
    m = ki != P_k[pi]; pi, ki = pi[m], ki[m]
    np.minimum.at(Pw, pi, shapely.distance(P_g[pi], blocs[ki]))
    fil = np.full(len(P_g), -1)
    if tf is not None:
        pi, fi = tf.query_nearest(P_g, max_distance=2.5, all_matches=False)
        fil[pi] = fi
    top = {}
    for i in range(len(P_g)):
        P = Pw[i]
        if P < 3: continue
        r = min(7, max(3, c10(.25 * P))); b = int(P_b[i])
        if fil[i] >= 0:
            p = fp[fil[i]]; c = p.get('haut'); H = FIL_H.get(c)
            if c == 'M': H = hmed[b] / 10 if hmed[b] > 0 else None
            h = r if p.get('cour') == 'X' else FIL_C.get(p.get('cour'))
            if H is None or h is None: continue
            v = (H + h, 1)
        else:
            v = (min(28, c10(1.25 * P)) + r, 0)
        top.setdefault(b, []).append(v)
    for b, L in top.items():
        L.sort(); v, f = L[(len(L) - 1) // 2]         # point médian de la façade (le plus bas des deux du milieu)
        gv[b] = int(round(v * 10)); gf[b] = f
    return gv, gf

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
    U = ilots(gs)
    bp = bande(U, polys, areas, acc); st.put('bp', bp, 'B')
    log('bande de %d m : %d bâtiments mesurés, %d pour moitié au moins dans la bande' % (BANDE, int((bp > 0).sum()), int((bp > 50).sum())))
    if T.PARIS:
        gv, gf = gabarit(U, polys, bp, st.s('h_med'), load_geojson(ods('plub_filet')))
        st.put('gv', gv, 'H'); st.put('gf', gf, 'B')
        log('gabarit sur voie : %d bâtiments, dont %d le long d\'un filet' % (int((gv > 0).sum()), int(gf.sum())))
    else: st.zero('gv', 'H'); st.zero('gf', 'B')      # hors Paris : pas de gabarit calculé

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
