"""Territoire couvert par une exécution de la chaîne : Paris (par défaut) ou une carte départementale du Grand Paris.

  PG_CARTE=75 (défaut) : Paris, comportement historique, données téléchargées par chaque étape.
  PG_CARTE=92|93|94    : une carte de la Métropole du Grand Paris. Les sources brutes sont lues dans
                         le dossier de travail (gp/scripts/sources.py), les contours dans gp/index/ (dans ce dépôt).
                         PG_GP donne le dossier Grand-Paris (par défaut : le dossier parent du dépôt).

Une carte se publie comme le site de Paris (data.json, arr_XX.json, ov_*.json...), dans un sous-dossier /92/, /93/ ou /94/.
« arr » désigne l'unité de découpage des fichiers de détail : l'arrondissement à Paris (1 à 20), la commune ailleurs
(1 à n, dans l'ordre des codes INSEE de index/cartes.json). L'indice 0 regroupe les bâtiments sans unité.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = os.environ.get('PG_CARTE', '75')
PARIS = CODE == '75'
GP = os.environ.get('PG_GP', os.path.dirname(ROOT))
SRC = os.path.join(GP, 'sources')
IDX = os.path.join(ROOT, 'gp', 'index')      # découpage des cartes et contours des communes (gp/scripts/geo.py)

if PARIS:
    NOM = 'Paris'
    LON0, LAT0 = 2.2255, 48.8162
    COMMUNES = [{'insee': '751%02d' % i, 'nom': 'Paris %s' % ('1er' if i == 1 else '%de' % i)} for i in range(1, 21)]
    BBOX = [2.2241, 48.8155, 2.4699, 48.9022]
    DEPS = ['75']
else:
    _c = json.load(open(os.path.join(IDX, 'cartes.json')))[CODE]
    _f = {f['properties']['insee']: f for f in json.load(open(os.path.join(IDX, 'communes.geojson')))['features']}
    NOM = _c['nom']
    BBOX = _c['bbox']
    # origine des coordonnées : coin sud-ouest de la carte, avec une marge (les coordonnées sont codées sur 16 bits,
    # au pas de 5e-6 degré, soit 0,328 degré d'amplitude au plus)
    LON0, LAT0 = round(BBOX[0] - 0.004, 4), round(BBOX[1] - 0.004, 4)
    assert BBOX[2] - LON0 < 0.327 and BBOX[3] - LAT0 < 0.327, 'carte trop étendue pour le codage 16 bits'
    COMMUNES = [{'insee': i, 'nom': _f[i]['properties']['nom'], 'dep': _f[i]['properties']['dep'],
                 'cp': _f[i]['properties']['codes_postaux']} for i in _c['communes']]
    DEPS = sorted({c['dep'] for c in COMMUNES})

NARR = len(COMMUNES) + 1                  # fichiers arr_00 .. arr_<n>
INSEE = [c['insee'] for c in COMMUNES]
ARR_OF = {c['insee']: i + 1 for i, c in enumerate(COMMUNES)}
if PARIS: ARR_OF['75056'] = 0


def arr_of(insee):
    return ARR_OF.get(str(insee), 0)


def zone_ll(buffer_deg=0.0):
    """Contour du territoire (WGS84), shapely ; Paris : rectangle historique."""
    from shapely.geometry import box, shape
    from shapely.ops import unary_union
    if PARIS: return box(*BBOX).buffer(buffer_deg) if buffer_deg else box(*BBOX)
    u = unary_union([shape(_f[i]['geometry']) for i in INSEE])
    return u.buffer(buffer_deg) if buffer_deg else u


def env():
    """Emprise au format ArcGIS (requêtes Apur)."""
    return json.dumps({'xmin': BBOX[0], 'ymin': BBOX[1], 'xmax': BBOX[2], 'ymax': BBOX[3], 'spatialReference': {'wkid': 4326}})


def src(*p):
    return os.path.join(SRC, *p)


def info():
    """En-tête publié dans data.json (lu par la page) : carte, nom, communes."""
    return {'carte': CODE, 'nom_carte': NOM, 'unites': [c['nom'] for c in COMMUNES], 'insee': INSEE}
