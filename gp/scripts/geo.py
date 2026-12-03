"""Contours, index des communes et minimap de la Métropole du Grand Paris.
Usage : python -I gp/scripts/geo.py      (dépendances : shapely)
Écrit dans gp/index/ (dans le dépôt) :
  communes.geojson   contours des 130 communes MGP (Paris découpé en 20 arrondissements), WGS84
  cartes.json        les 4 cartes : code, nom, communes, bbox, centre (pour le sélecteur et le zoom initial)
  routage.json       citycode INSEE -> carte, codes postaux -> carte (pour la recherche d'adresse)
  minimap.geojson    contour simplifié de chaque carte (pour la minimap)
  minimap.svg        la même chose, prête à inclure (un <path data-carte="92"> par carte)
Source : geo.api.gouv.fr (contours IGN Admin Express)."""
import json, os, sys, urllib.request
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index')      # l'index fait partie du dépôt (gp/index) : la chaîne et le robot lisent le même
UA = {'User-Agent': 'paris-graphie-pipeline'}
EPCI_MGP = '200054781'

# Une carte par département de la petite couronne. Les 7 communes MGP hors petite couronne
# sont rattachées à la carte voisine : Argenteuil (95) à la 92, les 6 communes de l'Essonne à la 94.
CARTES = {
    '75': {'nom': 'Paris', 'deps': ['75']},
    '92': {'nom': 'Hauts-de-Seine', 'deps': ['92'], 'rattachees': ['95018']},
    '93': {'nom': 'Seine-Saint-Denis', 'deps': ['93']},
    '94': {'nom': 'Val-de-Marne', 'deps': ['94'], 'rattachees': ['91027', '91326', '91432', '91479', '91589', '91687']},
}


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120))


def carte_de(insee, dep):
    for k, c in CARTES.items():
        if dep in c['deps'] or insee in c.get('rattachees', []): return k
    raise ValueError(insee)


def main():
    os.makedirs(OUT, exist_ok=True)
    f = 'fields=code,nom,codeDepartement,codesPostaux,population&format=geojson&geometry=contour'
    feats = get('https://geo.api.gouv.fr/epcis/%s/communes?%s' % (EPCI_MGP, f))['features']
    arr = get('https://geo.api.gouv.fr/communes?type=arrondissement-municipal&codeDepartement=75&%s' % f)['features']
    feats = [x for x in feats if x['properties']['code'] != '75056'] + arr
    communes, geoms = [], {}
    for x in feats:
        p = x['properties']
        dep = p.get('codeDepartement') or p['code'][:2]
        k = carte_de(p['code'], dep)
        g = shape(x['geometry'])
        geoms.setdefault(k, []).append(g)
        c = g.centroid
        props = {'insee': p['code'], 'nom': p['nom'], 'dep': dep, 'carte': k, 'codes_postaux': p.get('codesPostaux', []),
                 'population': p.get('population'), 'bbox': [round(v, 5) for v in g.bounds], 'centre': [round(c.x, 5), round(c.y, 5)]}
        communes.append({'type': 'Feature', 'properties': props, 'geometry': mapping(g)})
    communes.sort(key=lambda x: x['properties']['insee'])
    json.dump({'type': 'FeatureCollection', 'name': 'communes_mgp', 'features': communes},
              open(os.path.join(OUT, 'communes.geojson'), 'w'), ensure_ascii=False)

    cartes, mini = {}, []
    for k, c in CARTES.items():
        u = unary_union(geoms[k])
        b = u.bounds
        ins = sorted(x['properties']['insee'] for x in communes if x['properties']['carte'] == k)
        cartes[k] = {'code': k, 'nom': c['nom'], 'departements': c['deps'], 'communes_rattachees': c.get('rattachees', []),
                     'nb_communes': len(ins), 'communes': ins,
                     'bbox': [round(v, 5) for v in b], 'centre': [round((b[0] + b[2]) / 2, 5), round((b[1] + b[3]) / 2, 5)]}
        s = u.simplify(0.0015, preserve_topology=True)
        mini.append({'type': 'Feature', 'properties': {'carte': k, 'nom': c['nom']}, 'geometry': mapping(s)})
    json.dump(cartes, open(os.path.join(OUT, 'cartes.json'), 'w'), ensure_ascii=False, indent=1)
    json.dump({'type': 'FeatureCollection', 'name': 'minimap', 'features': mini},
              open(os.path.join(OUT, 'minimap.geojson'), 'w'), ensure_ascii=False)

    # routage : le géocodeur IGN (data.geopf.fr/geocodage/search) renvoie citycode (arrondissement pour Paris),
    # postcode et depcode ; la carte se déduit du citycode, sinon du code postal (pas du département : 91 et 95 ne sont
    # que partiellement dans la Métropole).
    rt = {'par_insee': {}, 'par_code_postal': {}}
    for x in communes:
        p = x['properties']
        rt['par_insee'][p['insee']] = p['carte']
        for cp in p['codes_postaux']:
            rt['par_code_postal'].setdefault(cp, set()).add(p['carte'])
    rt['par_insee']['75056'] = '75'
    ambigus = {cp: sorted(v) for cp, v in rt['par_code_postal'].items() if len(v) > 1}
    rt['par_code_postal'] = {cp: sorted(v)[0] for cp, v in rt['par_code_postal'].items() if len(v) == 1}
    rt['codes_postaux_ambigus'] = ambigus     # partagés entre une commune MGP et une autre carte : trancher par citycode
    json.dump(rt, open(os.path.join(OUT, 'routage.json'), 'w'), ensure_ascii=False, indent=1)

    # minimap SVG : projection équirectangulaire corrigée de la latitude, 240 px de large
    allb = unary_union([shape(m['geometry']) for m in mini]).bounds
    import math
    kx = math.cos(math.radians((allb[1] + allb[3]) / 2))
    W = 240.0
    sc = W / ((allb[2] - allb[0]) * kx)
    H = (allb[3] - allb[1]) * sc
    def pt(x, y): return '%.1f,%.1f' % ((x - allb[0]) * kx * sc, (allb[3] - y) * sc)
    def ring(r): return 'M' + 'L'.join(pt(*c[:2]) for c in r.coords) + 'Z'
    paths = []
    for m in mini:
        g = shape(m['geometry'])
        polys = g.geoms if g.geom_type == 'MultiPolygon' else [g]
        d = ''.join(ring(p.exterior) + ''.join(ring(i) for i in p.interiors) for p in polys)
        paths.append('  <path data-carte="%s" fill-rule="evenodd" d="%s"><title>%s</title></path>' % (m['properties']['carte'], d, m['properties']['nom']))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.0f %.0f" class="minimap">\n%s\n</svg>\n'
           % (W, H, '\n'.join(paths)))
    open(os.path.join(OUT, 'minimap.svg'), 'w').write(svg)
    print(len(communes), 'communes ;', {k: v['nb_communes'] for k, v in cartes.items()}, '; CP ambigus :', ambigus)


if __name__ == '__main__':
    main()
