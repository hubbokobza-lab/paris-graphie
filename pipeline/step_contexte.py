"""Contexte d'un immeuble, tiré de jeux de données ouverts qui ne décrivent pas le bâtiment lui-même mais son adresse ou ses abords.
Une fonction par sujet, une étape chacune dans run.py : une source en panne n'arrête pas les autres.

  energie   consommations annuelles d'électricité, de gaz, de chaleur et de froid à l'adresse (SDES, Licence Ouverte)
  risques   anciens sites industriels (CASIAS), secteurs d'information sur les sols, sites pollués suivis par l'État,
            installations classées, retrait-gonflement des argiles (Géorisques, BRGM et ministère chargé de l'environnement)
  bruit     cartes de bruit stratégiques des grandes infrastructures (État, DRIEAT, 4e échéance, 2022)
  insee     revenus et population au carreau de 200 m (Insee, Filosofi)
  projets   projets de transport (Île-de-France Mobilités) et opérations d'aménagement (Apur)
  solaire   gisement solaire brut des toitures (Apur)
  signaux   procédures collectives et conciliations publiées au BODACC sur les propriétaires personnes morales

Chaque fonction écrit des flux par bâtiment (lus par la fiche, l'API et la recherche), le détail par bâtiment dans les arr_XX
et, quand le sujet s'y prête, un calque."""
import csv, io, datetime, urllib.parse, zipfile, collections, glob
import shapely
from shapely.geometry import shape, Point, box
from core import *

def _zone(marge=0):
    return proj(T.zone_ll()).buffer(marge) if not T.PARIS else proj(box(*T.BBOX)).buffer(marge)

def _proche(st, geoms, R):
    """Couples (objet, bâtiment, distance en m) pour les bâtiments à moins de R mètres de chaque objet."""
    G = st.geo(); A = np.array(list(geoms), dtype=object)
    if not len(A): return np.zeros(0, int), np.zeros(0, int), np.zeros(0, int)
    gi, bi = G.tree.query(A, predicate='dwithin', distance=R)
    return gi, bi, np.round(shapely.distance(A[gi], G.polys[bi])).astype(int)

def _dans(st, geoms):
    """Pour chaque bâtiment, rang du premier objet qui contient son point intérieur (-1 : aucun)."""
    G = st.geo(); res = np.full(st.N, -1, int)
    if len(geoms):
        tree = shapely.STRtree(np.array(list(geoms), dtype=object)); pi, zi = tree.query(G.rp, predicate='intersects')
        res[pi[::-1]] = zi[::-1]
    return res

def _fr(v, d=1): return ('%%.%df' % d % v).rstrip('0').rstrip('.').replace('.', ',') if '.' in '%%.%df' % d % v else '%d' % v
def _ent(v):
    try: return int(float(v))
    except (TypeError, ValueError): return 0

# ---------------------------------------------------------------- énergie
DIDO = 'https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/'
FIL = {'électricité': 'E', 'gaz naturel': 'G', 'réseaux de chaleur et froid': 'C'}

def energie(st):
    D = get_json(DIDO + 'datasets/6102466697d9291fc5ce2d70'); dern = {}
    for f in D['datafiles']:
        m = re.search(r'- (électricité|gaz naturel|réseaux de chaleur et froid) - année\s+(\d{4})', f['title'])
        if m and int(m.group(2)) > dern.get(FIL[m.group(1)], (0,))[0]: dern[FIL[m.group(1)]] = (int(m.group(2)), f['rid'])
    if 'E' not in dern: raise RuntimeError('SDES : fichier électricité introuvable')
    ins = set(T.INSEE); deps = sorted({i[:2] for i in ins}); rows = []; warns = []
    import pyproj
    l93 = pyproj.Transformer.from_crs(2154, 4326, always_xy=True)
    for fil, (an, rid) in sorted(dern.items()):
        for d in deps:
            try:      # le fichier des réseaux de chaleur et de froid a ses propres colonnes (IRIS, coordonnées Lambert 93, valeurs « secret »)
                p = fetch(DIDO + 'datafiles/%s/csv?withColumnName=true&withColumnDescription=false&withColumnUnit=false&%s=startsWith:%s' % (rid, 'IRIS' if fil == 'C' else 'CODE_IRIS', d),
                          'sdes_%s_%s_%d.csv' % (fil, d, an), max_age_h=24 * 20, min_size=1000 if fil == 'C' else 100_000)
            except Exception as e:
                if fil == 'E': raise
                warns.append('énergie %s %s : %s' % (fil, d, e)); continue
            for r in csv.DictReader(open(p, encoding='utf-8'), delimiter=';'):
                if (r.get('BAN_ID') or '')[:5] not in ins or r.get('BAN_NIVEAU') != 'housenumber': continue
                try:
                    if fil == 'C': lo, la = l93.transform(float(r['LAMBERT_93_X']), float(r['LAMBERT_93_Y']))
                    else: lo, la = float(r['BAN_LONGITUDE']), float(r['BAN_LATITUDE'])
                    try: co = float(r['CONSO'])
                    except ValueError: co = -1.0      # valeur sous secret statistique : l'adresse est raccordée, la consommation n'est pas publiée
                    rows.append((lo, la, fil, an, r.get('CODE_GRAND_SECTEUR') or 'X', co, _ent(r.get('PDL')), r.get('CODE_SECTEUR_NAF2_LIBELLE') or '', r.get('OPERATEUR') or ''))
                except (TypeError, ValueError, KeyError): continue
    b = st.geo().locate([r[0] for r in rows], [r[1] for r in rows], 15)
    per = collections.defaultdict(list); tot = np.zeros(st.N, np.float64)
    for s, r in zip(b, rows):
        if s < 0: continue
        per[int(s)].append([r[2], r[4], round(r[5], 1), r[6], r[7], r[8] if r[8] not in ('Enedis', 'ENEDIS', 'GRDF') else '', r[3]])
        if r[8] != 'RTE' and r[5] > 0: tot[s] += r[5]        # clients du réseau de transport (traction ferroviaire...) : hors du total de l'immeuble
    st.put('e_mwh', np.clip(np.round(tot), 0, 4e9).astype(np.uint32), 'I')
    st.set_arr('e', {s: sorted(v, key=lambda x: -x[2])[:14] for s, v in per.items()})
    st.H['an_e'] = dern['E'][0]
    log('  énergie : %d lignes, %d bâtiments, années %s' % (len(rows), len(per), {k: v[0] for k, v in dern.items()}))
    if len(per) < 5000: raise RuntimeError('énergie : trop peu de bâtiments rattachés (%d)' % len(per))
    return warns

# ---------------------------------------------------------------- risques
GEOR = 'https://georisques.gouv.fr/api/v1/'
WFS = 'https://mapsref.brgm.fr/wxs/georisques/risques?service=WFS&version=2.0.0&request=GetFeature&outputFormat=geojson&srsName=EPSG:4326&typeNames=%s&bbox=%f,%f,%f,%f,urn:ogc:def:crs:EPSG::4326'

def _geor(path, insee):
    out = []; p = 1
    while True:
        d = get_json(GEOR + path + '?code_insee=%s&page=%d&page_size=1000' % (insee, p)); out += d.get('data') or []
        if p >= int(d.get('total_pages') or 1): return out
        p += 1

def _wfs(layer):
    x0, y0, x1, y1 = T.BBOX
    return load_geojson(get_json(WFS % (layer, y0, x0, y1, x1))['features'])

def risques(st):
    Z = _zone(50); warns = []; det = collections.defaultdict(list)
    def ajoute(geoms, R, fiche):
        gi, bi, d = _proche(st, geoms, R)
        for g, s, m in zip(gi, bi, d): det[int(s)].append(fiche(int(g)) + [int(m)])
    # anciens sites industriels et activités de service (inventaire historique : la présence d'une pollution n'est pas établie)
    cas = []
    for i in T.INSEE:
        for r in _geor('ssp/casias', i):
            g = r.get('geom') or {}
            if g.get('type') == 'Point': cas.append((proj(Point(g['coordinates'])), r))
    cas = [(g, r) for g, r in cas if Z.contains(g)]
    overlay(st, 'casias', cas, 'pt', lambda r: 0, lambda r: '%s%s (inventaire historique CASIAS, statut : %s)' % (r.get('nom_etablissement') or 'Ancien site', ', ' + r['adresse'] if r.get('adresse') else '', (r.get('statut') or 'non précisé').lower()))
    ajoute([g for g, _ in cas], 30, lambda k: ['c', cas[k][1].get('nom_etablissement') or 'Ancien site industriel ou de service', cas[k][1].get('fiche_risque') or ''])
    # secteurs d'information sur les sols (pollution connue, étude de sols obligatoire) et sites suivis par l'État
    ssp = []
    for layer, c in (('ms:SSP_CLASSIF_SIS_GE', 0), ('ms:SSP_INSTR_GE_POLYGON', 1)):
        try: ssp += [(g if g.is_valid else shapely.make_valid(g), dict(p, _c=c)) for g, p in _wfs(layer) if Z.intersects(g)]
        except Exception as e: warns.append('sols pollués (%s) : %s' % (layer, e))
    nom = lambda p: (p.get('nom_site') or p.get('nom_etablissement') or 'Site') + (', ' + p['adresse'].title() if p.get('adresse') else '')
    overlay(st, 'ssp', ssp, 'poly', lambda p: p['_c'], lambda p: ('Secteur d\'information sur les sols : ' if p['_c'] == 0 else 'Site pollué ou potentiellement pollué suivi par l\'État : ') + nom(p), tol=0.5)
    ajoute([g for g, _ in ssp], 5, lambda k: ['s' if ssp[k][1]['_c'] == 0 else 'i', nom(ssp[k][1]), 'https://www.georisques.gouv.fr/risques/sites-et-sols-pollues/donnees#/'])
    # installations classées soumises à autorisation ou à enregistrement
    icpe = []
    try:
        for i in (['75056'] if T.PARIS else T.INSEE):
            for r in _geor('installations_classees', i):
                if r.get('regime') not in ('Autorisation', 'Enregistrement') or str(r.get('codePostal'))[:2] != i[:2]: continue
                try: g = proj(Point(float(r['longitude']), float(r['latitude'])))
                except (TypeError, ValueError): continue
                if Z.contains(g): icpe.append((g, r))
        sev = lambda r: 'Seveso' in str(r.get('statutSeveso')) and 'Non' not in str(r.get('statutSeveso'))
        lab = lambda r: '%s%s : installation classée, %s%s%s' % (str(r.get('raisonSociale')).title(), ', ' + str(r['adresse1']).title() if r.get('adresse1') not in (None, 'None') else '', r['regime'].lower(),
                                                              ', ' + r['statutSeveso'] if sev(r) else '', ', ' + r['etatActivite'].lower() if r.get('etatActivite') else '')
        overlay(st, 'icpe', icpe, 'pt', lambda r: 2 if sev(r) else 0 if r['regime'] == 'Autorisation' else 1, lab)
        ajoute([g for g, _ in icpe], 100, lambda k: ['p', lab(icpe[k][1]), 'https://www.georisques.gouv.fr/risques/installations/donnees/details/' + str(icpe[k][1].get('codeAIOT') or '')])
    except Exception as e: warns.append('installations classées : %s' % e)
    # retrait-gonflement des argiles (zones d'exposition moyenne et forte ; Paris intra-muros n'est pas cartographié)
    rga = np.zeros(st.N, np.uint8)
    if not T.PARIS:
        try:
            arg = [(g if g.is_valid else shapely.make_valid(g), _ent(p.get('id'))) for g, p in _wfs('ms:ALEARG_REALISE')]
            arg = [(g, c) for g, c in arg if c in (1, 2, 3) and Z.intersects(g)]
            ok = 0      # recoupement : le code du zonage doit être celui que l'API rend au même point
            for g, c in arg[:: max(1, len(arg) // 6)][:6]:
                pt = g.representative_point(); lo, la = pt.x / KX + LON0, pt.y / KY + LAT0
                ok += str(get_json(GEOR + 'rga?latlon=%.6f,%.6f' % (lo, la)).get('codeExposition')) == str(c)
            if ok < 5: raise RuntimeError('codes du zonage non confirmés par l\'API (%d sur 6)' % ok)
            for c in (2, 3):
                k = _dans(st, [g for g, x in arg if x == c]); rga[(k >= 0) & (rga < c)] = c
            overlay(st, 'arg', [(g.intersection(Z), c) for g, c in arg], 'poly', lambda c: c - 1, lambda c: 'Retrait-gonflement des argiles : exposition ' + ['', 'faible', 'moyenne', 'forte'][c], tol=2.0)
        except Exception as e: warns.append('argiles : %s' % e)
    st.put('rga', rga)
    n = np.zeros(st.N, np.uint8)
    for s, v in det.items(): n[s] = min(255, len(v))
    st.put('rq', n); st.set_arr('r', {s: sorted(v, key=lambda x: (x[3], x[0]))[:10] for s, v in det.items()})
    log('  risques : %d CASIAS, %d sols pollués, %d installations classées, %d bâtiments concernés, %d en zone argileuse' % (len(cas), len(ssp), len(icpe), len(det), int((rga > 0).sum())))
    if len(cas) < 50: raise RuntimeError('risques : inventaire CASIAS presque vide')
    return warns

# ---------------------------------------------------------------- bruit
CBS = {'75': '63989501-bf01-4322-b948-5cd1b8b03e05', '92': '9fefedd4-54ef-4693-9e99-ef08280ef134', '93': 'a87ab20c-d686-4b3a-af87-49b97a8a1f6f', '94': '142e9f08-6a20-4cd8-946f-14a9825d54d6'}
ATOM = 'https://atom.geo-ide.developpement-durable.gouv.fr/atomArchive/GetResource?id=fr-120066022-orphan-%s&dataType=datasetAggregate'

def bruit(st):
    import duckdb, pyproj
    tr = pyproj.Transformer.from_crs(2154, 4326, always_xy=True)
    con = duckdb.connect(); con.execute('INSTALL spatial'); con.execute('LOAD spatial')
    Z = _zone(100); cl = {'R': {}, 'F': {}}
    for d in sorted({i[:2] for i in T.INSEE} & set(CBS)):
        zp = fetch(ATOM % CBS[d], 'cbs_%s.zip' % d, max_age_h=24 * 60, min_size=1_000_000); dd = os.path.join(RAW, 'cbs_%s' % d)
        zipfile.ZipFile(zp).extractall(dd)
        for shp in glob.glob(os.path.join(dd, '**', '*.shp'), recursive=True):
            m = re.search(r'INFRA_(R|RATP_F|SNCF_F)_A_LD_', os.path.basename(shp).upper())      # isophones (type A) en Lden
            if not m: continue
            src = 'R' if m.group(1) == 'R' else 'F'
            cols = {c[0].lower(): c[0] for c in con.execute("DESCRIBE SELECT * FROM ST_Read(?)", [shp]).fetchall()}      # noms de colonnes : casse et schéma varient selon le producteur
            col = cols.get('legende') or cols.get('db_lo')
            if not col: log('  bruit : %s sans classe de niveau (%s), ignoré' % (os.path.basename(shp), ', '.join(cols))); continue
            for wkb, leg in con.execute('SELECT ST_AsWKB(geom), CAST("%s" AS VARCHAR) FROM ST_Read(?)' % col, [shp]).fetchall():
                g = shapely.from_wkb(bytes(wkb)); lv = _ent(leg)
                if g is None or g.is_empty or lv < 55: continue
                g = proj(shapely.transform(g, lambda a: np.c_[tr.transform(a[:, 0], a[:, 1])]))
                if Z.intersects(g): cl[src].setdefault(min(lv, 75), []).append(g if g.is_valid else shapely.make_valid(g))
    if not cl['R']: raise RuntimeError('cartes de bruit : aucune zone routière lue')
    for src, oid, nom in (('R', 'brr', 'Bruit routier'), ('F', 'brf', 'Bruit ferroviaire')):
        v = np.zeros(st.N, np.uint8); feats = []
        if not cl[src]: st.put('br_' + src.lower(), v); log('  %s : aucune zone dans la carte' % nom.lower()); continue
        for lv in sorted(cl[src]):
            u = shapely.union_all(cl[src][lv]).intersection(Z); k = _dans(st, [u]); v[(k >= 0) & (v < lv)] = lv
            feats.append((u, lv))
        st.put('br_' + src.lower(), v)
        overlay(st, oid, feats, 'poly', lambda lv: (lv - 55) // 5, lambda lv: '%s : niveau Lden %s dB(A) (moyenne sur 24 h, grandes infrastructures, carte de 2022)' % (nom, 'de %d à %d' % (lv, lv + 5) if lv < 75 else 'de 75 et plus'), tol=3.0)
        log('  %s : %d classes, %d bâtiments exposés à 55 dB(A) ou plus' % (nom.lower(), len(feats), int((v > 0).sum())))

# ---------------------------------------------------------------- Insee
FILO = 'https://www.insee.fr/fr/statistiques/fichier/8735162/Filosofi2021_carreaux_200m_csv.zip'
FILO_AN = 2021

def insee(st):
    import duckdb, pyproj
    zp = fetch(FILO, 'filosofi_200m.zip', max_age_h=24 * 300, min_size=50_000_000); p = os.path.join(RAW, 'carreaux_200m_met.csv')
    if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(zp): zipfile.ZipFile(zp).extract('carreaux_200m_met.csv', RAW)
    deps = sorted({i[:2] for i in T.INSEE})
    R = duckdb.connect().execute("SELECT idcar_200m, i_est_200, lcog_geo, ind, men, men_pauv, ind_snv, log_soc, men_prop FROM read_csv(?, all_varchar=true) WHERE regexp_matches(lcog_geo, ?)",
                                 [p, '(^|[0-9]{5})*(%s)[0-9]{3}' % '|'.join(deps)]).fetchall()
    tr = pyproj.Transformer.from_crs(3035, 4326, always_xy=True); ins = set(T.INSEE); Z = _zone(200); C = []
    for idc, est, lcog, ind, men, pauv, snv, soc, prop in R:
        if not ({lcog[i:i + 5] for i in range(0, len(lcog), 5)} & ins): continue
        m = re.search(r'N(\d+)E(\d+)$', idc)
        if not m: continue
        y, x = int(m.group(1)), int(m.group(2)); xs, ys = tr.transform([x, x + 200, x + 200, x], [y, y, y + 200, y + 200])
        g = proj(shapely.Polygon(list(zip(xs, ys))))
        ind, men = float(ind), float(men)
        if ind <= 0 or men <= 0 or not Z.intersects(g): continue
        C.append((g, {'nv': float(snv) / ind, 'ind': ind, 'men': men, 'pv': 100 * float(pauv) / men, 'ls': 100 * float(soc) / men, 'pr': 100 * float(prop) / men, 'est': est == '1'}))
    if len(C) < 300: raise RuntimeError('Filosofi : trop peu de carreaux (%d)' % len(C))
    k = _dans(st, [g for g, _ in C]); ok = k >= 0; A = lambda f: np.array([f(c) for _, c in C])
    def flux(nom, vals, t, dt):
        v = np.zeros(st.N, dt); v[ok] = vals[k[ok]]; st.put(nom, v, t)
    flux('f_nv', np.clip(np.round(A(lambda c: c['nv']) / 10), 1, 65535).astype(np.uint16), 'H', np.uint16)       # niveau de vie moyen par personne, en dizaines d'euros par an
    flux('f_ind', np.clip(np.round(A(lambda c: c['ind'])), 1, 65535).astype(np.uint16), 'H', np.uint16)           # habitants du carreau
    flux('f_pv', np.clip(np.round(A(lambda c: c['pv'])) + 1, 1, 101).astype(np.uint8), 'B', np.uint8)             # 1 + part des ménages pauvres (%)
    flux('f_ls', np.clip(np.round(A(lambda c: c['ls'])) + 1, 1, 101).astype(np.uint8), 'B', np.uint8)             # 1 + logements sociaux pour 100 ménages
    flux('f_pr', np.clip(np.round(A(lambda c: c['pr'])) + 1, 1, 101).astype(np.uint8), 'B', np.uint8)             # 1 + part des ménages propriétaires (%)
    flux('f_est', A(lambda c: 2 if c['est'] else 1).astype(np.uint8), 'B', np.uint8)                              # 2 : valeurs imputées par l'Insee (moins de 11 ménages)
    overlay(st, 'filo', C, 'poly', lambda c: int(np.searchsorted([18000, 22000, 27000, 35000], c['nv'], side='right')),
            lambda c: 'Carreau de 200 m : niveau de vie moyen %s € par personne et par an, %d habitants, %d %% de ménages pauvres (%d)%s' % (
                '{:,}'.format(int(round(c['nv'], -2))).replace(',', ' '), round(c['ind']), round(c['pv']), FILO_AN, ' ; valeurs imputées par l\'Insee (moins de 11 ménages)' if c['est'] else ''), tol=0)
    st.H['an_f'] = FILO_AN
    log('  Filosofi : %d carreaux, %d bâtiments dans un carreau habité' % (len(C), int(ok.sum())))

# ---------------------------------------------------------------- projets
IDFM = 'https://data.iledefrance-mobilites.fr/api/explore/v2.1/catalog/datasets/%s/exports/geojson'
MODE = {'métro': 0, 'metro': 0, 'train': 1, 'rer': 1, 'tram': 2, 'bus': 3}
NS = {'ZAC': 'ZAC', 'PRU': 'Renouvellement urbain (ANRU)', 'PNR': 'Requalification de quartier ancien (PNRQAD)', 'AP': 'Appel à projets', 'PUP': 'Projet urbain partenarial',
      'AUT': 'Périmètre d\'aménagement', 'PATT': 'Périmètre d\'attente', 'PETUD': 'Périmètre d\'étude', 'SREF': 'Secteur de réflexion'}
AV = {1: 'à l\'étude', 2: 'en cours', 5: 'en révision'}

def projets(st):
    Z = _zone(1500); warns = []; det = collections.defaultdict(list)
    an = lambda p: (p.get('mes_estime') or '')[:4]
    L = [(g, p) for g, p in load_geojson(fetch(IDFM % 'projets_lignes_idf', 'idfm_projets_lignes.geojson', min_size=20_000)) if Z.intersects(g)]
    mes = {p.get('id_operati'): an(p) for _, p in L}
    llab = lambda p: '%s : %s%s' % (p.get('operation') or p.get('nom_projet'), (p.get('statut') or '').lower(), ', mise en service annoncée en %s' % an(p) if an(p) else '')
    overlay(st, 'pjl', [(g.intersection(Z), p) for g, p in L], 'line', lambda p: MODE.get(norm(p.get('mode') or ''), MODE.get(p.get('mode'), 3)), llab, tol=1.0)
    Zs = _zone(800)
    Ar = [(g, p) for g, p in load_geojson(fetch(IDFM % 'projets_arrets_idf', 'idfm_projets_arrets.geojson', min_size=20_000)) if Zs.contains(g) and p.get('nom_arret')]
    alab = lambda p: '%s : %s, %s%s' % (p['nom_arret'], p.get('operation') or p.get('nom_projet'), (p.get('statut') or '').lower(), ', mise en service annoncée en %s' % mes[p.get('id_operati')] if mes.get(p.get('id_operati')) else '')
    overlay(st, 'pja', Ar, 'pt', lambda p: MODE.get(p.get('mode'), 3), alab)
    fer = [(g, p) for g, p in Ar if MODE.get(p.get('mode'), 3) < 3]
    gi, bi, d = _proche(st, [g for g, _ in fer], 800)
    for g, s, m in zip(gi, bi, d): det[int(s)].append(['g', alab(fer[g][1]), int(round(m, -1))])
    try:
        b = 'https://carto2.apur.org/apur/rest/services/BD_PROJETS/SECTEURS/MapServer/1/query?where=%s&outFields=*&outSR=4326&orderByFields=OBJECTID&resultRecordCount=1000&f=geojson&resultOffset=' % urllib.parse.quote('c_av in (1,2,5)')
        F = []; off = 0
        while True:
            f = get_json(b + str(off)).get('features', []); F += f; off += len(f)
            if len(f) < 1000: break
        Zo = _zone(200); O = [(g if g.is_valid else shapely.make_valid(g), p) for g, p in load_geojson(F)]; O = [(g, p) for g, p in O if Zo.intersects(g)]
        nf = lambda v: '{:,}'.format(int(v)).replace(',', ' ')
        def olab(p):
            o = ['%s (%s) : %s, %s' % (p.get('l_nom_se_min') or 'Secteur', p.get('l_co') or '', NS.get(p.get('c_ns'), 'secteur de projet').lower() if p.get('c_ns') != 'ZAC' else 'ZAC', AV.get(p.get('c_av'), ''))]
            if p.get('an_p_r_achev'): o.append('achèvement prévu en %d' % p['an_p_r_achev'])
            if p.get('nb_log'): o.append('%s logements' % nf(p['nb_log']))
            if p.get('m2_bur'): o.append('%s m² de bureaux' % nf(p['m2_bur']))
            if p.get('m2_tot'): o.append('%s m² au total' % nf(p['m2_tot']))
            if p.get('l_moa'): o.append('aménageur ou maître d\'ouvrage : %s' % p['l_moa'])
            return ', '.join(o)
        overlay(st, 'ops', O, 'poly', lambda p: {'ZAC': 0, 'PRU': 1, 'PNR': 1, 'AP': 2}.get(p.get('c_ns'), 3), olab, tol=1.0)
        gi, bi, d = _proche(st, [g for g, _ in O], 150)
        for g, s, m in zip(gi, bi, d): det[int(s)].append(['o', olab(O[g][1]), int(m)])
        log('  opérations d\'aménagement : %d secteurs' % len(O))
    except Exception as e: warns.append('opérations d\'aménagement (Apur) : %s' % e)
    n = np.zeros(st.N, np.uint8)
    for s, v in det.items(): n[s] = min(255, len(v))
    st.put('pj', n); st.set_arr('pj', {s: sorted(v, key=lambda x: (x[0] != 'o', x[2]))[:8] for s, v in det.items()})
    log('  projets : %d tracés, %d arrêts futurs, %d bâtiments concernés' % (len(L), len(Ar), len(det)))
    return warns

# ---------------------------------------------------------------- solaire
def solaire(st):
    b = 'https://carto2.apur.org/apur/rest/services/OPENDATA/POTENTIEL_GISEMENT_SOLAIRE_BRUT_BATI/MapServer/0/query'
    q = 'where=1%%3D1&geometry=%s&geometryType=esriGeometryEnvelope&inSR=4326&spatialRel=esriSpatialRelIntersects' % urllib.parse.quote(T.env())
    cache = os.path.join(RAW, 'apur_solaire.json')
    if os.path.exists(cache) and time.time() - os.path.getmtime(cache) < 20 * 3600: F = json.load(open(cache))
    else:
        n = get_json(b + '?' + q + '&returnCountOnly=true&f=json')['count']; F = []; off = 0
        while off < n:
            f = get_json(b + '?' + q + '&outFields=M2_E_90_10,M2_E_S1000,M2_E_TOT,C_ENS_MOY&returnGeometry=true&outSR=4326&maxAllowableOffset=0.00002&geometryPrecision=6&orderByFields=OBJECTID&resultRecordCount=2000&f=json&resultOffset=%d' % off).get('features', [])
            if not f: break
            F += f; off += len(f)
        log('  Apur gisement solaire', len(F), '/', n)
        if len(F) < 0.98 * n: raise RuntimeError('gisement solaire incomplet (%d / %d)' % (len(F), n))
        os.makedirs(RAW, exist_ok=True); json.dump(F, open(cache, 'w'))
    def pt(f):      # un point à l'intérieur du contour (le service ne rend pas de centroïde)
        r = (f.get('geometry') or {}).get('rings') or []
        if not r or len(r[0]) < 4: return None
        try: q = shapely.Polygon(r[0]).buffer(0).representative_point(); return q.x, q.y
        except Exception: return None
    F = [(f['attributes'], pt(f)) for f in F if (f['attributes'].get('M2_E_TOT') or 0) > 0]; F = [(a, q) for a, q in F if q]
    s = st.geo().locate([q[0] for _, q in F], [q[1] for _, q in F], 3)
    tot = np.zeros(st.N); bon = np.zeros(st.N); moy = np.zeros(st.N)
    for i, (a, _) in zip(s, F):
        if i < 0: continue
        t = float(a['M2_E_TOT']); tot[i] += t; bon[i] += float(a.get('M2_E_90_10') or 0) + float(a.get('M2_E_S1000') or 0); moy[i] += t * float(a.get('C_ENS_MOY') or 0)
    ok = tot > 0; m = np.zeros(st.N); m[ok] = moy[ok] / tot[ok]
    st.put('gs_m', np.clip(np.round(m), 0, 65535).astype(np.uint16)); st.put('gs_b', np.clip(np.round(bon), 0, 65535).astype(np.uint16)); st.put('gs_t', np.clip(np.round(tot), 0, 65535).astype(np.uint16))
    log('  gisement solaire : %d bâtiments, dont %d avec plus de 50 m² de toiture à plus de 900 kWh/m²/an' % (int(ok.sum()), int((bon > 50).sum())))
    if ok.sum() < 0.5 * st.N: raise RuntimeError('gisement solaire : trop peu de bâtiments rattachés')

# ---------------------------------------------------------------- BODACC
BOD = 'https://bodacc-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/annonces-commerciales/exports/csv?'

def signaux(st):
    """Annonces des 24 derniers mois (procédures collectives, conciliations) visant un propriétaire personne morale du bâtiment."""
    prop = collections.defaultdict(set); nom = {}
    for a, D in st.arr.items():
        for s, O in (D.get('o') or {}).items():
            for o in O:
                if len(o) > 2 and re.fullmatch(r'\d{9}', str(o[2] or '')) and str(o[1] or '').upper() not in ('ETAT', 'COMMUNE', 'DEPARTEMENT', 'REGION'): prop[str(o[2])].add(int(s)); nom[str(o[2])] = o[0]
    if not prop: raise RuntimeError('BODACC : aucun propriétaire avec SIREN (étape propriétaires absente)')
    dep = (datetime.date.today() - datetime.timedelta(days=730)).isoformat()
    p = fetch(BOD + urllib.parse.urlencode({'where': 'familleavis in ("collective","conciliation") and dateparution>="%s"' % dep,
                                            'select': 'id,dateparution,familleavis_lib,typeavis,registre,commercant,jugement,url_complete', 'delimiter': ';'}), 'bodacc_24mois.csv', max_age_h=24 * 6, min_size=1_000_000)
    det = collections.defaultdict(list); n = 0
    csv.field_size_limit(10 ** 8)
    for r in csv.DictReader(open(p, encoding='utf-8-sig'), delimiter=';'):
        n += 1
        if r.get('typeavis') == 'annulation': continue
        for sir in set(re.findall(r'\b\d{9}\b', (r.get('registre') or '').replace(' ', ''))) & prop.keys():
            try: j = json.loads(r.get('jugement') or '{}')
            except ValueError: j = {}
            for s in prop[sir]: det[s].append([r['dateparution'], nom[sir], sir, r.get('familleavis_lib') or '', (j.get('nature') or '')[:120], r.get('url_complete') or ''])
    v = np.zeros(st.N, np.uint8)
    for s, L in det.items(): v[s] = min(255, len({x[2] for x in L}))
    st.put('bo_n', v); st.set_arr('bo', {s: sorted(L, reverse=True)[:6] for s, L in det.items()})
    log('  BODACC : %d annonces lues, %d propriétaires suivis, %d bâtiments avec un signal' % (n, len(prop), len(det)))
    if n < 50000: raise RuntimeError('BODACC : export incomplet (%d annonces)' % n)
