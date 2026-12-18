"""Étapes propres aux cartes du Grand Paris (PG_CARTE=92|93|94), là où la source parisienne n'a pas d'équivalent direct.
Les sources brutes viennent de Grand-Paris/sources/ (voir territoire.py).

  base    emprise bâtie Apur petite couronne (et, à Argenteuil et en Essonne, le bâti cadastral que l'Apur n'a pas)
  relief  altitude du sol par bâtiment (al_med_mnt Apur) et grille mnt.json interpolée
  urba    permis de construire, d'aménager et de démolir (Sitadel, SDES) : le registre détaillé de la Ville de Paris n'existe pas ailleurs
  plu     zonage des PLU et PLUi en vigueur (Géoportail de l'urbanisme) et patrimoine protégé (Apur)
  usage   typologie du bâti (Apur)
"""
import glob, gzip, re, struct
import numpy as np, pandas as pd, shapely
from shapely.geometry import shape, Point, box
from core import *
import territoire as T

PER = [(1800, 1), (1850, 2), (1914, 3), (1939, 5), (1967, 6), (1975, 7), (1981, 8), (1989, 9), (1999, 10), (2007, 11), (9999, 12)]   # codes c_perconst de l'Apur


def per_code(an):
    if not an or an != an or an < 1000: return 13
    for lim, c in PER:
        if an <= lim: return c
    return 13      # année aberrante (saisie erronée)


def lignes_geojson(path):
    """Objets d'un GeoJSON écrit un objet par ligne (scripts/sources.py), sans tout charger en mémoire."""
    with open(path) as fh:
        for line in fh:
            line = line.strip().strip(',')
            if line.startswith('{"type":"Feature"'): yield json.loads(line)


def communes():
    """Contours des communes de la carte (WGS84) et arbre de recherche ; indice i -> unité i+1."""
    geoms = [shape(T._f[i]['geometry']) for i in T.INSEE]
    return geoms, shapely.STRtree(geoms)


def unite(lon, lat, geoms=None, tree=None):
    """Indice d'unité (1..n, 0 hors carte) de chaque point WGS84."""
    if geoms is None: geoms, tree = communes()
    pts = shapely.points(np.asarray(lon, float), np.asarray(lat, float)); r = np.zeros(len(pts), int)
    pi, gi = tree.query(pts, predicate='within'); r[pi] = gi + 1
    return r


# ---------------------------------------------------------------- base
def cadastre_hors_apur(cad, apur, centres):
    """Pour chaque géométrie du cadastre (GeoJSON), vrai si aucune emprise Apur ne contient son point intérieur.
    apur : géométries GeoJSON ; centres : (lon, lat) de chacune, pour ne garder que celles voisines du cadastre."""
    if not cad: return []
    C = [shapely.make_valid(shape(g)) for g in cad]
    pts = shapely.point_on_surface(np.array(C, dtype=object))
    x, y = shapely.get_x(pts), shapely.get_y(pts)
    x0, x1, y0, y1 = np.nanmin(x) - .002, np.nanmax(x) + .002, np.nanmin(y) - .002, np.nanmax(y) + .002
    A = [shapely.make_valid(shape(g)) for g, (cx, cy) in zip(apur, centres) if x0 <= cx <= x1 and y0 <= cy <= y1]
    if not A: return [True] * len(C)
    pris = np.zeros(len(C), bool)
    pris[shapely.STRtree(A).query(pts, predicate='intersects')[0]] = True
    return (~pris).tolist()


def base(st):
    geoms, tree = communes(); bb = T.BBOX
    sans_apur = [i for i in T.INSEE if i[:2] in ('91', '95')]
    rows = []      # (anneaux lon/lat, attributs, unité)

    def add(rings_ll, attrs):
        r0 = np.asarray(rings_ll[0], float)
        if not len(r0): return
        x, y = r0[:, 0].mean(), r0[:, 1].mean()
        if not (bb[0] - .01 <= x <= bb[2] + .01 and bb[1] - .01 <= y <= bb[3] + .01): return
        rows.append((rings_ll, attrs, x, y))

    src = T.src('apur', 'emprise_batie_petite_couronne.geojson')
    geo_apur = []      # géométrie de chaque emprise Apur retenue, dans l'ordre de rows
    for f in lignes_geojson(src):
        g = f.get('geometry') or {}; c = g.get('coordinates') or []
        if not c or not c[0]: continue
        parts = [c] if g['type'] == 'Polygon' else c
        rings = [r for p in parts for r in p]
        n0 = len(rows); add(rings, f['properties'])
        if len(rows) > n0: geo_apur.append(g)
    log('  Apur petite couronne : %d emprises dans l\'emprise de la carte' % len(rows))
    cad = []
    for d in sorted({i[:2] for i in sans_apur}):
        for f in json.load(gzip.open(T.src(d, 'cadastre-%s-batiments.json.gz' % d)))['features']:
            q = f.get('properties') or {}
            if q.get('commune') not in sans_apur or not f.get('geometry'): continue
            cad.append((f['geometry'], {'dur_code': str(q.get('type') or '01').zfill(2), 'source_bati': 'cadastre'}))
    # L'Apur couvre désormais ces communes (Argenteuil, Essonne) : un bâtiment du cadastre déjà présent dans l'emprise Apur
    # serait compté deux fois, la seconde sans hauteur ni date. Seul le bâti cadastral que l'Apur n'a pas est ajouté.
    garde = cadastre_hors_apur([g for g, _ in cad], geo_apur, [(r[2], r[3]) for r in rows])
    for (g, a), ok in zip(cad, garde):
        if not ok: continue
        parts = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        add([r for p in parts for r in p], a)
    if cad: log('  cadastre des communes rattachées : %d bâtiments, dont %d déjà dans l\'emprise Apur (écartés)' % (len(cad), len(cad) - sum(garde)))
    un = unite([r[2] for r in rows], [r[3] for r in rows], geoms, tree)
    nr, rl, ab, dl = [], [], [], []
    keep = []; ar = []
    for (rings_ll, a, _, _), u in zip(rows, un):
        if u == 0: continue
        rings = []
        for r in rings_ll:
            q = np.round((np.asarray(r, float)[:, :2] - [LON0, LAT0]) / Q).astype(np.int64)
            if len(q) > 1 and (q[0] == q[-1]).all(): q = q[:-1]
            dd = np.diff(q, axis=0); m = np.r_[True, np.any(dd != 0, axis=1)]; q = q[m]
            if len(q) >= 3: rings.append(q)
        if not rings: continue
        def area2(q):
            b = (q - q[0]).astype(np.float64); c = np.roll(b, -1, axis=0)
            return abs(float(np.sum(b[:, 0] * c[:, 1] - c[:, 0] * b[:, 1])))
        rings.sort(key=lambda q: -area2(q))
        keep.append(a); ar.append(u); nr.append(min(255, len(rings)))
        for q in rings[:255]:
            assert q.min() >= 0 and q.max() < 65536, 'coordonnées hors du codage 16 bits'
            rl.append(len(q)); ab += [int(q[0, 0]), int(q[0, 1])]
            dl += np.clip(np.diff(q, axis=0), -32768, 32767).ravel().tolist()
    N = len(keep)
    st.__init__(); st.H['n'] = N
    def v(k, f=None):
        if f is not None: return np.array([f(a.get(k)) for a in keep])
        return pd.to_numeric(pd.Series([a.get(k) for a in keep], dtype=object), errors='coerce').fillna(0).to_numpy(float)
    st.put('nr', np.array(nr, np.uint8)); st.put('rl', np.array(rl, np.uint16)); st.put('ab', np.array(ab, np.uint16)); st.put('dl', np.array(dl, np.int16))
    an = v('an_const').astype(float)
    st.put('an_const', an.astype(np.uint16)); st.put('an_rehab', v('an_rehab').astype(np.uint16)); st.put('an_surel', v('an_surelevation').astype(np.uint16))
    st.put('h_med', np.clip(np.round(v('h_med').astype(float) * 10), 0, 65535).astype(np.uint16))
    st.put('h_max', np.clip(np.round(v('h_max').astype(float) * 10), 0, 65535).astype(np.uint16))
    st.zero('veg', 'H')
    st.put('per', np.array([per_code(int(x)) for x in an.tolist()], np.uint8))
    st.put('igh', (v('b_igh', lambda x: x or '') == 'O').astype(np.uint8)); st.zero('ter', 'B'); st.zero('sol', 'B')
    st.put('arr', np.array(ar, np.uint8))
    st.arr = {a: {} for a in range(NARR)}
    # altitude médiane du sol (Apur), pour l'étape relief
    st._alt = v('al_med_mnt').astype(float)
    st._sp = np.clip(np.round(v('m2_planchers').astype(float)), 0, 4e9)
    log('base Grand Paris (%s) : %d bâtiments, dont %d du cadastre (communes hors Apur), %d datés'
        % (T.NOM, N, sum(1 for a in keep if a.get('source_bati') == 'cadastre'), int((an > 0).sum())))


# ---------------------------------------------------------------- relief
def relief(st):
    """zg (dm NGF) par bâtiment depuis l'altitude médiane au sol de l'Apur ; mnt.json : grille de 10 m interpolée
    (plus proches voisins pondérés) à partir de ces mêmes points. Les bâtiments sans altitude Apur reçoivent la valeur de la grille."""
    from scipy.spatial import cKDTree
    g = st.geo(); rp = g.rp; px = shapely.get_x(rp); py = shapely.get_y(rp)
    alt = getattr(st, '_alt', None)
    if alt is None or len(alt) != st.N: raise RuntimeError('altitudes Apur absentes (étape base non exécutée)')
    ok = alt > 0
    P = np.c_[px[ok], py[ok]]; Z = alt[ok]; tr = cKDTree(P)
    x0, y0, x1, y1 = shapely.total_bounds(g.polys); r = 10.0
    x0 -= 200; y0 -= 200; nx = int((x1 + 200 - x0) / r) + 1; ny = int((y1 + 200 - y0) / r) + 1
    gx, gy = np.meshgrid(x0 + np.arange(nx) * r, y0 + np.arange(ny) * r)
    Gp = np.c_[gx.ravel(), gy.ravel()]
    q = np.zeros(len(Gp))
    for i in range(0, len(Gp), 500_000):
        d, j = tr.query(Gp[i:i + 500_000], k=8); w = 1 / np.maximum(d, 1) ** 2
        q[i:i + 500_000] = (Z[j] * w).sum(1) / w.sum(1)
    q = np.clip(np.round(q * 10), 0, 65535).astype('<u2').reshape(ny, nx)
    h = json.dumps({'x0': float(x0), 'y0': float(y0), 'r': r, 'nx': nx, 'ny': ny}).encode()
    st.files['mnt.json'] = gzip.compress(struct.pack('<I', len(h)) + h + q.tobytes(), 9)
    zg = np.where(ok, np.round(alt * 10), 0)
    ix = np.clip(((px - x0) / r).astype(int), 0, nx - 1); iy = np.clip(((py - y0) / r).astype(int), 0, ny - 1)
    zg[~ok] = q[iy[~ok], ix[~ok]]
    st.put('zg', zg.astype(np.uint16))
    log('relief : %d bâtiments avec altitude Apur, grille %d x %d au pas de %d m' % (ok.sum(), nx, ny, r))


def parcelles_points():
    """Point intérieur (WGS84) de chaque parcelle Etalab des communes de la carte, par identifiant (14 caractères)."""
    out = {}
    for d in T.DEPS:
        for f in json.load(gzip.open(T.src(d, 'cadastre-%s-parcelles.json.gz' % d)))['features']:
            q = f['properties']
            if q.get('commune') not in T.INSEE or not f.get('geometry'): continue
            try: r = shape(f['geometry']).representative_point()
            except Exception: continue
            out[q['id']] = (r.x, r.y)
    return out


# ---------------------------------------------------------------- urbanisme (Sitadel)
TYPS = {'PC': 0, 'PD': 1, 'PA': 2, 'DP': 3}
ETATS = {'2': 'Accordé', '4': 'Annulé', '5': 'Commencé', '6': 'Terminé'}


def urba(st, ban):
    """Autorisations ayant créé ou démoli de la surface depuis 2013 (Sitadel : logements et locaux), rattachées par adresse BAN.
    Remplit les mêmes flux que le registre parisien ; la Commission du Vieux Paris n'a pas d'équivalent (flux à zéro)."""
    from step_urba import moa_public, clip
    g = st.geo(); N = st.N
    bk = {}; bk0 = {}
    for ins, vn, nu, sf, lo, la in zip(ban.commune_insee, ban.vn, ban.numero.astype(int), ban.sfn, ban.long, ban.lat):
        bk.setdefault((ins, vn, nu, sf), (lo, la)); bk0.setdefault((ins, vn, nu), (lo, la))
    frames = []
    for d in T.DEPS:
        for nom in ('logements', 'locaux'):
            p = T.src(d, 'sitadel_%s.csv' % nom)
            if os.path.exists(p):
                df = pd.read_csv(p, sep=';', dtype=str); df['_src'] = nom; frames.append(df)
    h = pd.concat(frames, ignore_index=True)
    h = h[h.COMM.isin(T.INSEE)].drop_duplicates('NUM_DAU').copy()
    log('Sitadel : %d autorisations dans la carte' % len(h))
    num = lambda c: pd.to_numeric(h[c], errors='coerce').fillna(0) if c in h else 0
    lon = np.full(len(h), np.nan); lat = np.full(len(h), np.nan)
    from step_urba import parse_num
    for i, (ins, nv, tv, lv) in enumerate(zip(h.COMM.values, h.get('ADR_NUM_TER', pd.Series([''] * len(h))).values,
                                             h.get('ADR_TYPEVOIE_TER', pd.Series([''] * len(h))).values, h.get('ADR_LIBVOIE_TER', pd.Series([''] * len(h))).values)):
        n, sf = parse_num(nv if isinstance(nv, str) else '')
        if n is None: continue
        v = norm(('%s %s' % (tv if isinstance(tv, str) else '', lv if isinstance(lv, str) else '')).strip())
        p = bk.get((ins, v, n, sf)) or bk0.get((ins, v, n))
        if p is None:
            v2 = norm(lv if isinstance(lv, str) else ''); p = bk.get((ins, v2, n, sf)) or bk0.get((ins, v2, n))
        if p is not None: lon[i], lat[i] = p
    # à défaut d'adresse : première parcelle cadastrale du dossier (point intérieur de la parcelle Etalab)
    na = int((~np.isnan(lon)).sum())
    if 'SEC_CADASTRE1' in h:
        pts = parcelles_points()
        for i, (ins, s_, n_) in enumerate(zip(h.COMM.values, h.SEC_CADASTRE1.values, h.NUM_CADASTRE1.values)):
            if not np.isnan(lon[i]) or not isinstance(s_, str) or not isinstance(n_, str): continue
            p = pts.get(ins + '000' + s_.strip().upper().rjust(2, '0') + n_.strip().rjust(4, '0')[-4:])
            if p is not None: lon[i], lat[i] = p
    log('Sitadel : %d localisées par adresse, %d par parcelle' % (na, int((~np.isnan(lon)).sum()) - na))
    ok = ~np.isnan(lon); sh = np.full(len(h), -1, int); sh[ok] = g.locate(lon[ok], lat[ok])
    h['sh'] = sh; log('Sitadel : %d rattachées à un bâtiment (%.0f %%)' % ((sh >= 0).sum(), 100 * np.mean(sh >= 0)))
    h = h[h.sh >= 0].copy()
    h['t'] = h.TYPE_DAU.fillna('PC').str.upper().str[:2]
    h['t'] = h.t.where(h.t.isin(TYPS), 'PC')
    h['dt'] = h.DATE_REELLE_AUTORISATION.fillna('')
    h['yd'] = pd.to_numeric(h.dt.str[:4], errors='coerce').fillna(0).astype(int)
    surf = (pd.to_numeric(h.get('SURF_HAB_CREEE'), errors='coerce').fillna(0) + pd.to_numeric(h.get('SURF_LOC_CREEE'), errors='coerce').fillna(0)
            if 'SURF_LOC_CREEE' in h else pd.to_numeric(h.get('SURF_HAB_CREEE'), errors='coerce').fillna(0))
    h['sc'] = surf.clip(0, 200000)
    n_tot = np.zeros(N, np.uint16); n_pc = np.zeros(N, np.uint8); last_pc = np.zeros(N, np.uint16); last_pd = np.zeros(N, np.uint16)
    surfc = np.zeros(N, np.uint32); n_acc = np.zeros(N, np.uint16)
    a = h.groupby('sh').size(); n_tot[a.index] = np.minimum(a.values, 65535); n_acc[a.index] = np.minimum(a.values, 65535)
    a = h[h.t == 'PC'].groupby('sh').size(); n_pc[a.index] = np.minimum(a.values, 255)
    a = h[h.t == 'PC'].groupby('sh').yd.max(); last_pc[a.index] = a.values
    a = h[h.t == 'PD'].groupby('sh').yd.max(); last_pd[a.index] = a.values
    a = h.groupby('sh').sc.sum(); surfc[a.index] = np.minimum(np.round(a.values), 4e9).astype(np.uint32)
    TL = ['PC', 'PD', 'PA', 'DP', 'DT', 'RV']; TI = {t: i for i, t in enumerate(TL)}
    DEC = ['Accordé']
    det = collections.defaultdict(list)
    for r in h.sort_values('dt', ascending=False).itertuples():
        nat = []
        for col, lab in (('NB_LGT_TOT_CREES', 'logements créés'), ('SURF_HAB_CREEE', 'm² d\'habitation créés'), ('SURF_LOC_CREEE', 'm² de locaux créés'),
                         ('SURF_HAB_DEMOLIE', 'm² d\'habitation démolis'), ('SURF_LOC_DEMOLIE', 'm² de locaux démolis')):
            x = pd.to_numeric(getattr(r, col, None), errors='coerce') if hasattr(r, col) else None
            if x and x == x and x > 0: nat.append('%s %s' % (format(int(x), ',').replace(',', ' '), lab))
        etat = ETATS.get(str(getattr(r, 'ETAT_DAU', '') or ''), '')
        desc = ('%s%s' % (', '.join(nat), (' · ' + etat.lower()) if etat and etat != 'Accordé' else '')) or 'Autorisation (Sitadel)'
        dem = moa_public(str(getattr(r, 'DENOM_DEM', '') or '')) if isinstance(getattr(r, 'DENOM_DEM', None), str) else ''
        det[int(r.sh)].append([r.NUM_DAU, r.dt, TI[r.t], 0, clip(desc, 260), dem, 0])
    st.set_arr('b', det)
    for a_ in range(NARR): st.arr[a_]['t'] = TL; st.arr[a_]['d'] = DEC; st.arr[a_]['med'] = {}
    st.put_file('cvp.json', {'b': {}})
    for k, a_ in [('n_tot', n_tot), ('n_pc', n_pc), ('last_pc', last_pc), ('last_pd', last_pd), ('surf', surfc), ('n_acc', n_acc)]: st.put(k, a_)
    for k in ('cvp_n', 'cvp_k', 'rec', 'tfo'): st.zero(k, 'B')
    log('urbanisme (Sitadel) : %d bâtiments avec au moins une autorisation' % (n_tot > 0).sum())


# ---------------------------------------------------------------- PLU (GPU) et patrimoine (Apur)
ZT = {'U': 1, 'AU': 2, 'AUc': 2, 'AUs': 2, 'A': 3, 'N': 4}


PLU_WFS = ('https://data.geopf.fr/wfs/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=wfs_du:zone_urba&outputFormat=application/json'
           '&count=1000&startIndex=%d&sortBy=gid&bbox=%f,%f,%f,%f,urn:ogc:def:crs:EPSG::4326')


def plu_wfs():
    """Zones des PLU et PLUi de la carte, lues sur le Géoportail de l'urbanisme (flux WFS wfs_du:zone_urba), en coordonnées de la carte.
    Une zone est gardée si elle appartient à la carte : son point intérieur dans le contour des communes, ou la carte couvre plus de sa moitié
    (les documents des communes voisines débordent sur l'emprise)."""
    from shapely.geometry import shape
    Z0 = T.zone_ll(); x0, y0, x1, y1 = Z0.bounds
    F, si = [], 0
    while True:
        P = json.loads(http(PLU_WFS % (si, y0, x0, y1, x1), timeout=300))['features']
        F += P; si += len(P)
        if len(P) < 1000: break
    assert F, 'Géoportail de l\'urbanisme : aucune zone reçue'
    out, vus = [], set()
    for f in F:
        q = f.get('properties') or {}
        if not f.get('geometry') or q.get('gid') in vus: continue
        vus.add(q.get('gid'))
        g = shapely.make_valid(shape(f['geometry']))
        if g.is_empty or not g.intersects(Z0): continue
        if not (g.representative_point().within(Z0) or g.intersection(Z0).area > .5 * g.area): continue
        out.append((proj(g), dict(q, _doc=q.get('idurba') or q.get('partition') or '?')))
    return out

def plu(st):
    g = st.geo(); polys, areas, rp, N = g.polys, g.areas, g.rp, st.N
    Z = proj(T.zone_ll(0.003))
    mp = os.path.join(T.GP, 'manifeste.json')
    zones = []
    if os.path.exists(mp):          # poste de l'agence : documents d'urbanisme téléchargés (PLU-Grand-Paris/)
        man = json.load(open(mp)); docs = man['cartes'][T.CODE]['plu']
        for d in docs:
            p = os.path.join(os.path.dirname(T.GP), man['plu'][d]['chemin'], 'sig', 'zone_urba.geojson')
            for gg, q in load_geojson(p):
                gg = shapely.make_valid(gg)
                if gg.intersects(Z): zones.append((gg, dict(q, _doc=d)))
    else:                           # robot : zonage lu en ligne sur le Géoportail de l'urbanisme
        zones = plu_wfs(); docs = sorted({q['_doc'] for _, q in zones})
    log('PLU : %d zones dans %d documents' % (len(zones), len(docs)))
    lab = lambda q: '%s%s (%s)' % (q.get('libelle') or '?', (' : ' + q['libelong']) if q.get('libelong') else '', q['_doc'].split('_')[0])
    overlay(st, 'zonage', zones, 'poly', lambda q: {1: 0, 2: 1, 3: 3, 4: 3}.get(ZT.get(q.get('typezone') or '', 1), 5), lab, tol=1.0)
    arrz = np.array([gg for gg, _ in zones], dtype=object)
    zi = np.full(N, -1, int); pi, gj = shapely.STRtree(arrz).query(rp, predicate='within'); zi[pi] = gj
    zo = np.array([min(6, ZT.get(zones[i][1].get('typezone') or '', 6)) if i >= 0 else 0 for i in zi], np.uint8)
    det = collections.defaultdict(dict)
    for b in np.where(zi >= 0)[0]:
        q = zones[zi[b]][1]; det[int(b)]['z'] = q.get('libelle') or ''; det[int(b)]['zl'] = (q.get('libelong') or '')[:120]; det[int(b)]['doc'] = q['_doc']
    # patrimoine (Apur, couches métropolitaines). L'Apur a servi ces champs en majuscules puis en minuscules
    # (décembre 2026) : les noms sont ramenés en majuscules pour lire les deux.
    MAJ = lambda p: {k.upper(): v for k, v in (p or {}).items()}
    mh = [(gg, p) for gg, p in ((shapely.make_valid(g0), MAJ(p0)) for g0, p0 in load_geojson(T.src('apur', 'patrimoine_immeuble_protege.geojson'))) if gg.intersects(Z) and p.get('C_IMP_NIV2') != 'PLU']
    overlay(st, 'mh', mh, 'poly', lambda p: {'MH': 0, 'ACR': 1, 'ACRR': 1}.get(p.get('C_IMP_NIV2'), 2),
            lambda p: '%s%s%s' % (p.get('L_IMP') or 'Immeuble protégé', (' (protégé en %s)' % p['AN_PROT']) if p.get('AN_PROT') else '', (' · Mérimée ' + p['C_MERIMEE']) if p.get('C_MERIMEE') else ''), tol=0.3)
    pp = [(gg, p) for gg, p in ((shapely.make_valid(g0), MAJ(p0)) for g0, p0 in load_geojson(T.src('apur', 'patrimoine_perimetre_protection.geojson'))) if gg.intersects(Z)]
    from shapely.ops import unary_union
    PPN = {'MH': 0, 'ACR': 0, 'ACRR': 0, 'SPR': 1, 'SC': 2, 'SI': 3, 'CJI': 4, 'CJ': 4, 'BU': 4, 'ZT': 4}
    byc = collections.defaultdict(list)
    for gg, p in pp: byc[PPN.get(p.get('C_PP_NIV2'), 4)].append(gg)
    overlay(st, 'pp', [(unary_union(v).buffer(0), {'c': k}) for k, v in sorted(byc.items())], 'poly', lambda p: p['c'], tol=1.5)
    pf = np.zeros(N, np.uint16)
    if mh:
        mg = np.array([gg for gg, _ in mh], dtype=object); bi, gj = shapely.STRtree(mg).query(polys, predicate='intersects')
        inter = shapely.area(shapely.intersection(polys[bi], mg[gj])); okm = inter >= np.minimum(0.25 * areas[bi], 25)
        for b, j in zip(bi[okm], gj[okm]):
            p = mh[j][1]; pf[b] |= 1 if p.get('C_IMP_NIV2') == 'MH' else 2
            det[int(b)].setdefault('mh', []).append([p.get('L_IMP') or '', p.get('AN_PROT') or 0, p.get('C_MERIMEE') or '', p.get('C_IMP_NIV2') or ''])
    PPL = {'MH': 'Abords de monument historique', 'ACR': 'Abords de monument historique', 'ACRR': 'Abords de monument historique', 'SPR': 'Site patrimonial remarquable',
           'SC': 'Site classé', 'SI': 'Site inscrit', 'CJI': 'Bien inscrit / jardin', 'CJ': 'Jardin / site', 'BU': 'Périmètre de protection', 'ZT': 'Zone tampon'}
    if pp:
        pg = np.array([gg for gg, _ in pp], dtype=object); pi, gj = shapely.STRtree(pg).query(rp, predicate='within')
        for b, j in zip(pi, gj):
            pf[b] |= 8; p = pp[j][1]
            nm = PPL.get(p.get('C_PP_NIV2'), 'Périmètre de protection') + (' : ' + p['L_PP'][:70] if p.get('L_PP') and p.get('C_PP_NIV2') not in ('MH', 'ACR', 'ACRR') else '')
            Lp = det[int(b)].setdefault('pp', [])
            if nm not in Lp and len(Lp) < 4: Lp.append(nm)
    st.set_arr('u', dict(det))
    for k, a_ in [('zo', zo), ('pf', pf)]: st.put(k, a_)
    for k in ('hp', 'rs', 'ar_n'): st.zero(k, 'B')
    log('PLU et patrimoine : %d bâtiments zonés, MH %d, périmètres %d' % ((zo > 0).sum(), ((pf & 1) > 0).sum(), ((pf & 8) > 0).sum()))


# ---------------------------------------------------------------- typologie (Apur)
def usage(st):
    g = st.geo(); N = st.N
    TY = {'logement collectif': 1, 'bâtiment mixte': 2, 'batiment tertiaire ou industriel': 3, 'logement individuel': 4, 'Non déterminée': 5}
    lon, lat, cod, ar, pc = [], [], [], [], []
    bb = T.BBOX
    src = T.src('apur', 'typologie_bati_hors_paris.geojson')
    if not os.path.exists(src):
        if os.environ.get('PG_STRICT', '1') == '1': raise RuntimeError('typologie Apur absente : lancer scripts/sources.py apur')
        log('  typologie Apur absente (téléchargement en cours) : flux ty à zéro'); st.zero('ty', 'B'); st.zero('nc', 'H'); st.set_arr('k', {}); return
    for f in lignes_geojson(src):
        gm = f.get('geometry') or {}; c = gm.get('coordinates') or []
        if not c or not c[0]: continue
        ring = np.asarray(c[0] if gm['type'] == 'Polygon' else c[0][0], float)
        x, y = ring[:, 0].mean(), ring[:, 1].mean()
        if not (bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3]): continue
        try:
            from shapely.geometry import Polygon
            p = Polygon(ring).buffer(0)
            if p.is_empty: continue
            r = p.representative_point()
        except Exception: continue
        lon.append(r.x); lat.append(r.y); cod.append(TY.get(f['properties'].get('Typologie_apur'), 5)); ar.append(p.area)
        pc.append(f['properties'].get('C_PERCONST_APUR') or 0)
    res = g.locate(np.array(lon), np.array(lat), maxd=3)
    ty = np.zeros(N, np.uint8); best = np.zeros(N); pcb = np.zeros(N, np.uint8)
    for r, c, a, k in zip(res, cod, ar, pc):
        if r >= 0 and a > best[r]: best[r] = a; ty[r] = c; pcb[r] = k if k in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12) else 0
    st.put('ty', ty)
    # période de construction : la typologie Apur date aussi des bâtiments sans année (an_const vide dans l'emprise bâtie)
    per = st.s('per').copy(); m = (per == 13) & (pcb > 0); per[m] = pcb[m]; st.put('per', per)
    log('  période complétée par la typologie Apur pour %d bâtiments' % m.sum()); st.zero('nc', 'H'); st.set_arr('k', {})
    log('typologie rattachée :', int((ty > 0).sum()), '/', N)


# ---------------------------------------------------------------- fond de plan (base.json)
def fond(st):
    """base.json, comme à Paris : eau (w), unités (a : ici les communes, avec leur nom), quartiers (q : aucun)."""
    Z = T.zone_ll(0.01)
    r6 = lambda ring: [[round(x, 6), round(y, 6)] for x, y in list(ring.coords)]
    def polys(g):
        return [[r6(p.exterior)] + [r6(i) for i in p.interiors] for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g]) if p.geom_type == 'Polygon']
    w = []
    for f in json.load(open(T.src('apur', 'plan_eau.geojson')))['features']:
        if not f.get('geometry'): continue
        g = shapely.make_valid(shape(f['geometry'])).intersection(Z)
        if g.is_empty or g.area < 2e-8: continue
        g = g.simplify(0.00002)
        w += polys(g) if g.geom_type in ('Polygon', 'MultiPolygon') else [x for gg in getattr(g, 'geoms', []) if gg.geom_type in ('Polygon', 'MultiPolygon') for x in polys(gg)]
    a = []
    for i, c in enumerate(T.COMMUNES):
        g = shape(T._f[c['insee']]['geometry']).simplify(0.00005); r = g.representative_point()
        a.append([c['nom'], [[r6(p.exterior)] for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g])], [round(r.x, 6), round(r.y, 6)]])
    st.put_file('base.json', {'w': w, 'a': a, 'q': []})
    log('fond de plan : %d surfaces en eau, %d communes' % (len(w), len(a)))


# ---------- végétation : hauteur de la végétation 2021 de l'Apur (raster au pas de 1 m, Paris et petite couronne) ----------
VEG_URL = 'https://carto2.apur.org/apur/rest/services/OPENDATA/HAUTEUR_VEGETATION_2021/ImageServer/exportImage'
VEG_PAS, VEG_TUILE = 2, 4000      # même recette que le calque de Paris : grille de 2 m, taches de 12 m² au moins


def veg_classes(a):
    """Valeur du pixel -> classe du calque (1 à 6 ; 0 : pas de végétation). Domaine privé : hauteur = valeur ;
    domaine public : hauteur = valeur - 100 ; hors Métropole : valeur - 1000 (rangé avec le domaine privé)."""
    a = np.where(a >= 1000, a - 1000, a); pub = a >= 100; h = np.where(pub, a - 100, a); v = a > 0
    c = np.zeros(a.shape, np.uint8)
    c[v & (h < 1)] = 1; c[v & (h >= 1) & (h < 10)] = 2; c[v & (h >= 10)] = 3; c[pub] += 3
    return c


def veg_tuile(bx, by, cote, n):
    """Raster n × n d'un carré de `cote` mètres ; en cas d'erreur du serveur, le carré est coupé en quatre."""
    import io, rasterio
    u = VEG_URL + '?bbox=%d,%d,%d,%d&bboxSR=2154&imageSR=2154&size=%d,%d&format=tiff&pixelType=F32&compression=LZW&interpolation=RSP_NearestNeighbor&f=image' % (bx, by, bx + cote, by + cote, n, n)
    try:
        with rasterio.open(io.BytesIO(http(u, tries=2))) as r: a = r.read(1)
        assert a.shape == (n, n), a.shape
        return a
    except Exception as e:
        if n <= 500: raise
        h = n // 2; c = cote // 2; a = np.zeros((n, n), np.float32)
        a[h:, :h] = veg_tuile(bx, by, c, h); a[h:, h:] = veg_tuile(bx + c, by, c, h)
        a[:h, :h] = veg_tuile(bx, by + c, c, h); a[:h, h:] = veg_tuile(bx + c, by + c, c, h)
        return a


def veg_objets():
    """Objets du calque ov_veg (classe 0 à 5, comme à Paris : privé < 1 m, 1 à 10 m, > 10 m ; public idem), coordonnées locales."""
    import io, pyproj, rasterio
    from rasterio import features
    to93 = pyproj.Transformer.from_crs(4326, 2154, always_xy=True); to84 = pyproj.Transformer.from_crs(2154, 4326, always_xy=True)
    Z = shapely.transform(T.zone_ll(), lambda a: np.c_[to93.transform(a[:, 0], a[:, 1])])
    x0, y0, x1, y1 = Z.bounds; pas = VEG_PAS; cote = VEG_TUILE * pas
    x0, y0 = math.floor(x0 / cote) * cote, math.floor(y0 / cote) * cote
    nx, ny = math.ceil((x1 - x0) / cote), math.ceil((y1 - y0) / cote)
    M = np.zeros((ny * VEG_TUILE, nx * VEG_TUILE), np.uint8)       # mosaïque des classes, nord en haut
    cache = T.src('apur', 'vegetation_2021'); os.makedirs(cache, exist_ok=True)
    for i in range(nx):
        for j in range(ny):
            bx, by = x0 + i * cote, y0 + j * cote
            if not Z.intersects(box(bx, by, bx + cote, by + cote)): continue
            f = os.path.join(cache, 'classes_%d_%d.npz' % (bx, by))
            if not os.path.exists(f):
                a = veg_tuile(bx, by, cote, VEG_TUILE)
                assert a.shape == (VEG_TUILE, VEG_TUILE), a.shape
                np.savez_compressed(f, c=veg_classes(a)); log('  végétation : tuile', bx, by)
            r0 = (ny - 1 - j) * VEG_TUILE
            M[r0:r0 + VEG_TUILE, i * VEG_TUILE:(i + 1) * VEG_TUILE] = np.load(f)['c']
    tr = rasterio.Affine(pas, 0, x0, 0, -pas, y0 + ny * cote)
    M[features.rasterize([Z], out_shape=M.shape, transform=tr, dtype='uint8') == 0] = 0      # limité aux communes de la carte
    M = features.sieve(M, 3, connectivity=4)
    G, C = [], []
    for g, v in features.shapes(M, mask=M > 0, transform=tr, connectivity=4): G.append(shape(g)); C.append(int(v) - 1)
    G = shapely.simplify(np.array(G, dtype=object), 1.0)
    G = shapely.transform(G, lambda a: (lambda lo, la: np.c_[(lo - LON0) * KX, (la - LAT0) * KY])(*to84.transform(a[:, 0], a[:, 1])))
    out = []
    for g, c in zip(G, C):
        ps = paths(g, 0)
        if ps: out.append([c, 0, ps])
    log('  calque veg       %6d objets' % len(out))
    return out


def veg(st):
    st.put_file('ov_veg.json', {'k': 'poly', 'f': veg_objets()})


def ajouter_calque(site, oid, objets, kind='poly'):
    """Ajoute un calque à une carte déjà calculée, sans relancer la chaîne : écrit ov_<oid>.json et l'inscrit dans l'en-tête de data.json (H.ov)."""
    open(os.path.join(site, 'ov_%s.json' % oid), 'wb').write(gzip.compress(json.dumps({'k': kind, 'f': objets}, ensure_ascii=False, separators=(',', ':')).encode(), 9))
    p = os.path.join(site, 'data.json'); b = gzip.decompress(open(p, 'rb').read()); n = struct.unpack('<I', b[:4])[0]
    H = json.loads(b[4:4 + n]); assert H.get('carte') == T.CODE, 'PG_CARTE ne correspond pas à ' + site
    H['ov'] = sorted(set(H.get('ov', [])) | {oid}); hj = json.dumps(H).encode()
    open(p, 'wb').write(gzip.compress(struct.pack('<I', len(hj)) + hj + b[4 + n:], 9))
    import core; core.split(site)      # d1.json porte le même en-tête


# ---------- trottoirs estimés : domaine non cadastré, moins la chaussée de la BD TOPO, à 10 m au plus du bord de chaussée ----------
TROT_WFS = ('https://data.geopf.fr/wfs/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=BDTOPO_V3:troncon_de_route&count=5000&startIndex=%d'
            '&outputFormat=application/json&propertyName=nature,largeur_de_chaussee,position_par_rapport_au_sol,geometrie&bbox=%f,%f,%f,%f,urn:ogc:def:crs:EPSG::4326')
TROT_MAX, TROT_PAS = 10.0, 0.03

def trot_routes():
    """Tronçons de route de la BD TOPO (IGN) sur la carte : [géométrie WGS84, largeur de chaussée, nature], mis en cache."""
    import gzip as gz
    from shapely.geometry import shape
    f = T.src('ign', 'bdtopo_routes_%s.json.gz' % T.CODE)
    if os.path.exists(f): return json.load(gz.open(f))
    os.makedirs(os.path.dirname(f), exist_ok=True)
    Z = T.zone_ll(0.001); x0, y0, x1, y1 = Z.bounds; R = {}
    x = x0
    while x < x1:
        y = y0
        while y < y1:
            if Z.intersects(box(x, y, x + TROT_PAS, y + TROT_PAS)):
                si = 0
                while True:
                    F = json.loads(http(TROT_WFS % (si, y, x, y + TROT_PAS, x + TROT_PAS), timeout=240))['features']
                    for t in F:
                        q = t['properties']
                        if str(q.get('position_par_rapport_au_sol') or '0') != '0' or not t.get('geometry'): continue
                        R[t['id']] = [t['geometry'], q.get('largeur_de_chaussee'), q.get('nature')]
                    if len(F) < 5000: break
                    si += 5000
            y += TROT_PAS
        x += TROT_PAS
    L = list(R.values()); json.dump(L, gz.open(f, 'wt')); log('  BD TOPO : %d tronçons de route' % len(L))
    return L


def trot_objets():
    """Objets du calque ov_trot : espace public hors chaussée, le long des voies (estimation, voir le journal des modifications)."""
    import pyproj
    from shapely.geometry import shape
    from shapely import STRtree
    to93 = pyproj.Transformer.from_crs(4326, 2154, always_xy=True); to84 = pyproj.Transformer.from_crs(2154, 4326, always_xy=True)
    L93 = lambda g: shapely.transform(g, lambda a: np.c_[to93.transform(a[:, 0], a[:, 1])])
    Z = L93(T.zone_ll())
    P = []
    for d in T.DEPS:
        for x in json.load(gzip.open(T.src(d, 'cadastre-%s-parcelles.json.gz' % d)))['features']:
            if x['properties'].get('commune') in T.INSEE and x.get('geometry'): P.append(shape(x['geometry']))
    P = shapely.make_valid(L93(np.array(P, dtype=object))); tp = STRtree(P); log('  trottoirs : %d parcelles' % len(P))
    SANS = {'Sentier', 'Escalier', 'Piste cyclable', 'Chemin', 'Bac ou liaison maritime'}
    C = []
    for g, w, nat in trot_routes():
        if nat in SANS: continue
        w = float(w) if w else (3.0 if nat == 'Route empierrée' else 5.0)
        C.append((shape(g), w))
    CL = L93(np.array([c[0] for c in C], dtype=object)); CW = np.array([c[1] for c in C])
    CH = shapely.buffer(CL, CW / 2, cap_style='flat', join_style='round'); tc = STRtree(CH); log('  trottoirs : %d tronçons de chaussée' % len(C))
    E = [shapely.make_valid(shape(f['geometry'])) for f in json.load(open(T.src('apur', 'plan_eau.geojson')))['features'] if f.get('geometry')]
    E = L93(np.array(E, dtype=object)) if E else np.array([], dtype=object); te = STRtree(E) if len(E) else None
    x0, y0, x1, y1 = Z.bounds; pas = 500; G = []
    for bx in np.arange(math.floor(x0 / pas) * pas, x1, pas):
        for by in np.arange(math.floor(y0 / pas) * pas, y1, pas):
            b = box(bx, by, bx + pas, by + pas); t = b.intersection(Z)
            if t.is_empty: continue
            ic = tc.query(b.buffer(TROT_MAX + 2))
            if not len(ic): continue
            ch = shapely.union_all(CH[ic]); ch = ch.buffer(1.5, join_style='round').buffer(-1.5, join_style='round')       # carrefours comblés
            g = t.intersection(ch.buffer(TROT_MAX)).difference(ch)
            ip = tp.query(b)
            if len(ip): g = g.difference(shapely.union_all(P[ip]))
            if te is not None:
                ie = te.query(b)
                if len(ie): g = g.difference(shapely.union_all(E[ie]))
            g = g.buffer(-0.35).buffer(0.35)                                   # éclats entre parcelles et chaussée
            for q in getattr(g, 'geoms', [g]):
                if q.geom_type == 'Polygon' and q.area >= 4: G.append(q)
    G = shapely.simplify(np.array(G, dtype=object), 0.15)
    G = shapely.transform(G, lambda a: (lambda lo, la: np.c_[(lo - LON0) * KX, (la - LAT0) * KY])(*to84.transform(a[:, 0], a[:, 1])))
    out = []
    for g in G:
        ps = paths(g, 0)
        if ps: out.append([0, 0, ps])
    log('  calque trot      %6d objets' % len(out))
    return out


def trot(st):
    st.put_file('ov_trot.json', {'k': 'poly', 'f': trot_objets()})


GPU_PAR_ID = re.compile(r'(https://www\.geoportail-urbanisme\.gouv\.fr/api/document)/[0-9a-f]{32}/files/((\d+)_[^/?#]+\.pdf)$')


def url_reglement(u):
    """Adresse stable du règlement sur le Géoportail de l'urbanisme. L'identifiant de « /api/document/<id>/files/<fichier> »
    change à chaque republication du document, même sous le même nom, et l'ancienne adresse finit en 404 (GPSO, 12/2026).
    « /download-by-partition/DU_<siren ou insee>/file/<fichier> » sert le fichier du document en vigueur de ce territoire :
    elle reste valable tant que le document garde son nom (un nouveau nom est signalé par la veille des PLU)."""
    m = GPU_PAR_ID.match(u or '')
    return '%s/download-by-partition/DU_%s/file/%s' % (m.group(1), m.group(3), m.group(2)) if m else u


def regh_fichier():
    """ov_regh.json : règles de hauteur des PLU et PLUi transcrites (PLU-Grand-Paris/<document>/regles_hauteur/regles_*_zones.json),
    pour les gabarits de l'outil Coupe. Une règle qui porte « nt » (réserve sur sa valeur) n'est pas tracée : la coupe en donne le texte et le lien. « r » : les règles ; « f » : [indice de règle, '', contours] par secteur du zonage, les
    périmètres de hauteur spécifique en tête (ils priment sur l'indice du secteur). Ce n'est pas un calque du menu (pas dans H.ov)."""
    from shapely.geometry import shape
    Z = T.zone_ll(); R, F, docs = [], [], []
    loc = lambda g: shapely.transform(g, lambda a: np.c_[(a[:, 0] - LON0) * KX, (a[:, 1] - LAT0) * KY])
    # transcriptions : celles du dossier de travail (PLU-Grand-Paris/, à côté des règlements) priment ; sinon la copie du dépôt (gp/regles), lue par le robot
    L = {os.path.basename(f): f for f in glob.glob(os.path.join(T.ROOT, 'gp', 'regles', 'regles_*_zones.json'))}
    L.update({os.path.basename(f): f for f in glob.glob(os.path.join(os.path.dirname(T.SRC), '..', 'PLU-Grand-Paris', '*', 'regles_hauteur', 'regles_*_zones.json'))})
    for f in sorted(L.values()):
        J = json.load(open(f)); n0 = len(R); n = 0; per = []
        u = {'u': url_reglement(J['url'])} if J.get('url') else {}      # règlement écrit sur le Géoportail de l'urbanisme : la coupe y renvoie, à la page de la règle
        for r in J['regles']: R.append(dict(r, d=J['nom'], **u))
        for q in J.get('perimetres', []):
            g = shape(q['g'])
            if not Z.contains(g.representative_point()): continue      # secteur de cette carte (pas un simple contact en limite)
            pl_ = J.get('plan', 'règlement graphique')
            if 'ht' in q: R.append(dict({'n': 'Périmètre de hauteur spécifique', 'ht': q['ht'], 't': '%g m (périmètre de hauteur spécifique du %s)' % (q['ht'], pl_), 'd': J['nom'], 'per': 1}, **u))
            else: R.append(dict({'n': 'Périmètre du %s' % pl_, 't': q['nt'], 'nt': q['nt'], 'd': J['nom'], 'per': 1}, **u))      # valeur non chiffrée : rien n'est tracé à l'intérieur
            ps = paths(loc(g), 0.3)
            if ps: per.append([len(R) - 1, '', ps])
        zs = []
        for q in J['zones']:
            g = shape(q['g'])
            if not Z.contains(g.representative_point()): continue      # secteur de cette carte (pas un simple contact en limite)
            ps = paths(loc(g), 0.3)
            if ps: zs.append([n0 + q['r'], '', ps]); n += 1
        if n: F[0:0] = per; F.extend(zs); docs.append('%s (%s)' % (J['nom'], J.get('version', '')))
        log('  règles de hauteur %-32s %4d secteurs, %d périmètres' % (J['nom'], n, len(per)))
    used = sorted({f[0] for f in F}); m = {o: i for i, o in enumerate(used)}
    return {'k': 'poly', 'docs': docs, 'r': [R[o] for o in used], 'f': [[m[f[0]], f[1], f[2]] for f in F]} if F else None


def regh(st):
    j = regh_fichier()
    if j: st.put_file('ov_regh.json', j)


if __name__ == '__main__':      # PG_CARTE=92 python pipeline/step_gp.py veg ../site/92
    import sys
    if sys.argv[1] == 'veg': ajouter_calque(sys.argv[2], 'veg', veg_objets())
    if sys.argv[1] == 'trot': ajouter_calque(sys.argv[2], 'trot', trot_objets())      # PG_CARTE=92 python pipeline/step_gp.py trot ../site/92
    if sys.argv[1] == 'regh':      # PG_CARTE=92 python pipeline/step_gp.py regh ../site/92
        j = regh_fichier()
        if j: open(os.path.join(sys.argv[2], 'ov_regh.json'), 'wb').write(gzip.compress(json.dumps(j, ensure_ascii=False, separators=(',', ':')).encode(), 9))
