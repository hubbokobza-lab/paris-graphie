"""Servitudes d'utilité publique (SUP) versées au Géoportail de l'urbanisme : calque des assiettes surfaciques.

Source : flux WFS wfs_sup:assiette_sup_s de la Géoplateforme (IGN), Licence Ouverte. Les abords de monuments historiques (AC1)
sont laissés de côté : ils figurent déjà dans le calque « Périmètres de protection » (Apur), et leurs milliers de cercles de 500 m
rendraient le calque illisible. Le Géoportail ne contient que les servitudes que leurs gestionnaires y ont versées :
une servitude absente du calque peut exister (dégagements aéronautiques et faisceaux hertziens notamment).
"""
import urllib.parse
import shapely
from shapely.geometry import shape
from core import *

WFS = ('https://data.geopf.fr/wfs/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=wfs_sup:assiette_sup_s&outputFormat=application/json'
       '&count=1000&startIndex=%d&sortBy=gid&cql_filter=')
# familles (classes du calque) : préfixes des catégories de servitude
FAM = [('ac',), ('i',), ('pm',), ('t', 'el'), ('pt',)]
NOM = {'ac2': 'Site classé ou inscrit', 'ac4': 'Site patrimonial remarquable', 'as1': 'Protection des eaux potables et minérales', 'el3': 'Halage et marchepied',
       'el7': 'Plan d\'alignement', 'i3': 'Canalisation de gaz', 'i4': 'Ligne électrique', 'int1': 'Voisinage d\'un cimetière',
       'pm1': 'Plan de prévention des risques naturels', 'pm2': 'Installation classée ou site pollué', 'pm3': 'Plan de prévention des risques technologiques',
       'pt1': 'Protection des centres radioélectriques (perturbations)', 'pt2': 'Protection des centres radioélectriques (obstacles)', 't1': 'Voie ferrée',
       't5': 'Dégagement aéronautique'}


def famille(code):
    c = (code or '').lower()
    for i, pre in enumerate(FAM):
        if any(c.startswith(p) and c[len(p):len(p) + 1].isdigit() for p in pre): return i
    return len(FAM)


def libelle(p):
    c = (p.get('suptype') or '').lower(); n = (p.get('nomsuplitt') or '').strip(); t = (p.get('typeass') or '').strip()
    s = '%s (servitude %s)' % (NOM[c], c.upper()) if c in NOM else 'Servitude %s' % c.upper()
    return s + ((' : ' + n[:110]) if n else '') + ((' · ' + t.lower()) if t else '')


def assiettes():
    """Assiettes surfaciques hors AC1 qui touchent le territoire, en coordonnées de la carte."""
    Z0 = T.zone_ll(); x0, y0, x1, y1 = Z0.bounds
    f = urllib.parse.quote("suptype<>'ac1' AND BBOX(the_geom,%f,%f,%f,%f)" % (y0, x0, y1, x1))      # EPSG:4326 : latitude d'abord
    F, si = [], 0
    while True:
        P = json.loads(http(WFS % si + f, timeout=300))['features']
        F += P; si += len(P)
        if len(P) < 1000: break
    out, vus = [], set()
    for x in F:
        q = x.get('properties') or {}
        if not x.get('geometry') or q.get('gid') in vus or (q.get('suptype') or '').lower() == 'ac1': continue
        vus.add(q.get('gid'))
        g = shapely.make_valid(shape(x['geometry']))
        if g.is_empty or not g.intersects(Z0): continue
        out.append((proj(g.intersection(Z0.buffer(0.003))), q))
    return out


def run(st):
    A = assiettes()
    log('servitudes d\'utilité publique : %d assiettes (%s)' % (len(A), ', '.join(sorted({(q.get('suptype') or '?').upper() for _, q in A}))))
    if not A: raise RuntimeError('Géoportail de l\'urbanisme : aucune servitude reçue')
    A.sort(key=lambda a: -a[0].area)      # les plus grandes dessous
    overlay(st, 'sup', A, 'poly', lambda q: famille(q.get('suptype')), libelle, tol=1.0)
