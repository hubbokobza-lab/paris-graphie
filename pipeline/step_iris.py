"""Contours des IRIS (îlots regroupés pour l'information statistique, Insee et IGN) : iris.json, lu par la mini-carte de la légende.

Source : flux WFS STATISTICALUNITS.IRIS:contours_iris de la Géoplateforme (IGN), Licence Ouverte. Un IRIS compte environ 2 000 habitants ;
les communes de moins de 5 000 habitants n'en ont qu'un. Format, comme la clé « q » de base.json :
[nom, [polygone : [anneau extérieur]], [longitude, latitude d'un point intérieur], code IRIS à 9 chiffres].
"""
import urllib.parse
import shapely
from shapely.geometry import shape
from core import *

WFS = ('https://data.geopf.fr/wfs/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=STATISTICALUNITS.IRIS:contours_iris'
       '&outputFormat=application/json&count=1000&startIndex=%d&sortBy=code_iris&cql_filter=')


def contours():
    F = []
    for k in range(0, len(T.INSEE), 40):          # par paquets de communes : la requête reste courte
        f = urllib.parse.quote('code_insee IN (%s)' % ','.join("'%s'" % i for i in T.INSEE[k:k + 40])); si = 0
        while True:
            P = json.loads(http(WFS % si + f, timeout=300))['features']
            F += P; si += len(P)
            if len(P) < 1000: break
    return F


def run(st):
    F = contours(); nom = {c['insee']: c['nom'] for c in T.COMMUNES}; out = []; vus = set()
    r5 = lambda ring: [[round(x, 5), round(y, 5)] for x, y in ring.coords]
    for x in F:
        q = x.get('properties') or {}; code = q.get('code_iris')
        if not x.get('geometry') or not code or code in vus: continue
        vus.add(code)
        g = shapely.make_valid(shape(x['geometry'])).simplify(0.00004)
        P = [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon' and not p.is_empty]
        if not P: continue
        r = max(P, key=lambda p: p.area).representative_point(); n = (q.get('nom_iris') or '').strip(); c = nom.get(q.get('code_insee'), q.get('nom_commune') or '')
        out.append([c if not n or n == c or q.get('type_iris') == 'Z' else '%s · %s' % (c, n), [[r5(p.exterior)] for p in P], [round(r.x, 5), round(r.y, 5)], code])
    if len({o[3][:5] for o in out}) < len(T.INSEE): raise RuntimeError('IRIS : %d communes reçues sur %d' % (len({o[3][:5] for o in out}), len(T.INSEE)))
    out.sort(key=lambda o: o[3])
    st.put_file('iris.json', out)
    log('IRIS : %d contours, %d communes' % (len(out), len(T.INSEE)))
