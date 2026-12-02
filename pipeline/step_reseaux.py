"""Réseaux de chaleur et de froid (France Chaleur Urbaine, data.gouv.fr, Licence Ouverte) :
tracés du réseau de chaleur parisien (CPCU jusqu'au 31/12/2026, puis Énergies du Grand Paris), du réseau de froid
Fraîcheur de Paris, des autres réseaux qui entrent dans Paris, des réseaux en construction, et zone de développement
prioritaire (obligation de raccordement). Les tracés sont découpés à l'emprise de Paris (avec une marge de 300 m)."""
import json, zipfile, shapely
from shapely.geometry import shape
from core import *

FCU = 'https://www.data.gouv.fr/api/1/datasets/r/05e9d484-b6d5-47a7-b985-ac39a86424fd'
CHAUD, FROID = '7501C', '7503F'

def _num(v, d=1):
    try: v = float(v)
    except (TypeError, ValueError): return None
    return ('%%.%df' % d % v).replace('.', ',')

def _feats(zf, name):
    n = [x for x in zf.namelist() if x.endswith('/' + name) or x == name]
    if not n: raise RuntimeError('FCU : %s absent du fichier' % name)
    d = json.loads(zf.read(n[0])); fs = d['features']
    crs = str(((d.get('crs') or {}).get('properties') or {}).get('name', ''))
    m = re.search(r'EPSG:+(\d+)', crs); epsg = int(m.group(1)) if m else 4326
    to = None
    if epsg not in (4326, 4258) and 'CRS84' not in crs:
        import pyproj, shapely
        tr = pyproj.Transformer.from_crs(epsg, 4326, always_xy=True)
        to = lambda g: shapely.transform(g, lambda a: np.c_[tr.transform(a[:, 0], a[:, 1])])
    out = []
    for x in fs:
        if not x.get('geometry'): continue
        g = shape(x['geometry'])
        if to: g = to(g)
        out.append((proj(g), x['properties']))
    log('  FCU', name, len(out), 'objets, EPSG', epsg)
    return out

def _clip(feats, B):
    out = []
    for g, p in feats:
        if g is not None and not g.is_valid: g = shapely.make_valid(g)
        if g is None or g.is_empty or not g.intersects(B): continue
        g = g.intersection(B)
        if not g.is_empty: out.append((g, p))
    return out

def run(st):
    zf = zipfile.ZipFile(fetch(FCU, 'fcu.zip', min_size=10_000_000))
    import shapely
    if T.PARIS:
        arr = load_geojson(ods('arrondissements', name='arrondissements.geojson'))
        B = shapely.union_all([g for g, _ in arr]).buffer(300)   # Paris (bois compris), marge de 300 m
    else:
        B = proj(T.zone_ll()).buffer(300)

    def l_chaud(p):
        nom = p.get('nom_reseau') or 'Réseau de chaleur'
        if p.get('Identifiant reseau') == CHAUD:
            o = ['Réseau de chaleur de Paris, exploité par la CPCU jusqu\'au 31 décembre 2026, puis par Énergies du Grand Paris']
        else:
            o = [nom + (', exploitant : %s' % p['Gestionnaire'] if p.get('Gestionnaire') else '')]
        e, c = _num(p.get('Taux EnR&R')), _num(p.get('contenu CO2'), 3)
        if e: o.append('%s %% d\'énergies renouvelables et de récupération' % e)
        if c: o.append('%s kg CO2/kWh' % c)
        if str(p.get('reseaux classes')).lower() == 'true': o.append('réseau classé')
        return ' · '.join(o)
    ch = _clip(_feats(zf, 'reseaux_de_chaleur.geojson'), B)
    try:
        cons = _clip(_feats(zf, 'zones_et_reseaux_en_construction.geojson'), B)
        cons = [(g, p) for g, p in cons if g.geom_type in ('LineString', 'MultiLineString')]
    except Exception as e:
        log('  FCU : réseaux en construction indisponibles', e); cons = []
    feats = [(g, dict(p, _c=0 if p.get('Identifiant reseau') == CHAUD else 1)) for g, p in ch] + [(g, dict(p, _c=2)) for g, p in cons]
    overlay(st, 'rcu', feats, 'line', lambda p: p['_c'],
            lambda p: l_chaud(p) if p['_c'] < 2 else 'Extension en construction ou en projet' + (' : ' + p['nom_reseau'] if p.get('nom_reseau') else ''), tol=0.5)

    def l_froid(p):
        nom = p.get('nom_reseau') or 'Réseau de froid'
        o = [('Réseau de froid Fraîcheur de Paris' if p.get('Identifiant reseau') == FROID else nom) + (', exploitant : %s' % p['Gestionnaire'] if p.get('Gestionnaire') else '')]
        c = _num(p.get('contenu CO2'), 3)
        if c: o.append('%s kg CO2/kWh' % c)
        return ' · '.join(o)
    fr = _clip(_feats(zf, 'reseaux_de_froid.geojson'), B)
    overlay(st, 'rfu', fr, 'line', lambda p: 0 if p.get('Identifiant reseau') == FROID else 1, l_froid, tol=0.5)

    pdp = _clip(_feats(zf, 'pdp.geojson'), B)
    overlay(st, 'pdp', pdp, 'poly', lambda p: 0 if p.get('Identifiant reseau') == CHAUD else 1,
            lambda p: 'Périmètre de développement prioritaire' + (' du réseau de chaleur de Paris' if p.get('Identifiant reseau') == CHAUD else ' (%s)' % (p.get('communes') or '').replace(',', ', ')), tol=1.0)
    if T.PARIS and not any(p.get('Identifiant reseau') == CHAUD for _, p in ch): raise RuntimeError('FCU : réseau de chaleur de Paris absent')
