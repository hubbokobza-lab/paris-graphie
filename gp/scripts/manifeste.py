"""Écrit manifeste.json : pour chaque carte, les fichiers à importer, avec taille, date et filtre de communes.
Usage : python -I scripts/manifeste.py <dossier Grand-Paris>       (dépendances : shapely)
À relancer après chaque mise à jour de sources/."""
import datetime, glob, json, os, sys
from shapely.geometry import shape
from shapely.validation import make_valid
from shapely.strtree import STRtree

GP = os.path.abspath(sys.argv[1])
ROOT = os.path.dirname(GP)
PLU = os.path.join(ROOT, 'PLU-Grand-Paris')
IDX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index')
cartes = json.load(open(os.path.join(IDX, 'cartes.json')))
communes = json.load(open(os.path.join(IDX, 'communes.geojson')))['features']


def info(p):
    st = os.stat(p)
    return {'chemin': os.path.relpath(p, ROOT), 'octets': st.st_size,
            'date': datetime.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d')}


def fichiers(d):
    return [info(p) for p in sorted(glob.glob(os.path.join(GP, 'sources', d, '*'))) if not p.endswith('.part') and os.path.isfile(p)]


# documents d'urbanisme : chaque commune est rattachée au document dont les zones contiennent son point intérieur
pts = {c['properties']['insee']: shape(c['geometry']).representative_point() for c in communes}
plu = {}
for d in sorted(glob.glob(os.path.join(PLU, '*_PLU*'))):
    z = os.path.join(d, 'sig', 'zone_urba.geojson')
    if not os.path.exists(z): continue
    geoms = [make_valid(shape(f["geometry"])) for f in json.load(open(z))['features'] if f.get('geometry')]
    t = STRtree(geoms)
    ins = sorted(i for i, p in pts.items() if any(geoms[k].contains(p) for k in t.query(p)))
    plu[os.path.basename(d)] = {'chemin': os.path.relpath(d, ROOT), 'communes': ins}
plu_de = {i: doc for doc, v in plu.items() for i in v['communes']}

DEP_SRC = {'75': [], '92': ['92', '95'], '93': ['93'], '94': ['94', '91']}
M = {'genere_le': datetime.date.today().isoformat(),
     'perimetre': 'Métropole du Grand Paris (EPCI 200054781) : 130 communes, Paris compté en 20 arrondissements',
     'index': {n: info(p) for n, p in ((os.path.basename(p), p) for p in sorted(glob.glob(os.path.join(IDX, '*'))))},
     'cartes': {}, 'commun': fichiers('commun'), 'apur': fichiers('apur')}
for k, c in cartes.items():
    e = {'nom': c['nom'], 'communes': c['communes'], 'bbox': c['bbox'], 'centre': c['centre']}
    if k == '75':
        e['sources'] = 'chaîne Paris-graphie existante (paris-graphie/pipeline), inchangée'
    else:
        e['sources'] = {}
        for d in DEP_SRC[k]:
            garder = [i for i in c['communes'] if i.startswith(d)]
            e['sources'][d] = {'filtre_insee': None if d == k else garder, 'fichiers': fichiers(d)}
        e['apur_filtre'] = 'filtrer spatialement les couches de sources/apur/ avec index/communes.geojson (propriété carte = "%s")' % k
    e['plu'] = sorted({plu_de[i] for i in c['communes'] if i in plu_de})
    e['communes_sans_plu_local'] = [i for i in c['communes'] if i not in plu_de]
    M['cartes'][k] = e
M['plu'] = plu
g = os.path.join(PLU, '200057974_PLUi_20251202', 'regles_hauteur')
M['gabarits'] = {'GPSO (pilote)': [info(p) for p in sorted(glob.glob(os.path.join(g, '*.json')) + glob.glob(os.path.join(g, '*.geojson')) + glob.glob(os.path.join(g, '*.csv')))]}
json.dump(M, open(os.path.join(GP, 'manifeste.json'), 'w'), ensure_ascii=False, indent=1)
tot = sum(f['octets'] for k in M['cartes'].values() if isinstance(k['sources'], dict) for s in k['sources'].values() for f in s['fichiers'])
tot += sum(f['octets'] for f in M['commun'] + M['apur'])
print('manifeste.json : %.1f Go de sources ; PLU par carte :' % (tot / 1e9), {k: len(v['plu']) for k, v in M['cartes'].items()},
      '; communes sans document :', {k: v['communes_sans_plu_local'] for k, v in M['cartes'].items() if v['communes_sans_plu_local']})
