"""Assemble le site complet (Paris à la racine, une carte par sous-dossier 92/ 93/ 94/) dans Grand-Paris/site/, prêt à publier.

Usage (depuis Grand-Paris/, avec l'environnement Python de la chaîne) :
  python -I scripts/site.py recuperer     télécharge le site de Paris actuellement en ligne dans paris_publie/
  python -I scripts/site.py assembler     gp.json, site de Paris (page du jour) et pages des cartes dans site/, puis manifest.json

Les cartes elles-mêmes sont produites par la chaîne, une par une :
  cd paris-graphie && PG_CARTE=93 python pipeline/run.py full --out ../site/93

gp.json (racine du site) : nom et dossier de chaque carte, contour de chaque carte (longitude, latitude) et table de routage
des adresses (code INSEE ou code postal → carte). La page le lit pour dessiner les cartes voisines (un clic les ouvre) et pour renvoyer une adresse vers sa carte."""
import json, os, re, shutil, subprocess, sys
from shapely.geometry import Polygon
from shapely.ops import unary_union

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # ce dépôt
GP = os.path.abspath(os.environ.get('PG_GP', os.path.dirname(REPO)))      # dossier de travail : sources/, site/, paris_publie/
IDX = os.path.join(REPO, 'gp', 'index')
SITE = os.path.join(GP, 'site')
PARIS = os.path.join(GP, 'paris_publie')
CARTES = ('92', '93', '94')
sys.path.insert(0, os.path.join(REPO, 'pipeline'))


def origine(c):
    """Origine des coordonnées locales de la carte (en-tête de data.json) : les fichiers gares.json, addr.json… sont exprimés en mètres depuis ce point."""
    import gzip, struct
    p = os.path.join(SITE if c == '75' else os.path.join(SITE, c), 'data.json')
    if not os.path.exists(p): return {'lon0': 2.2255, 'lat0': 48.8162} if c == '75' else {}
    b = open(p, 'rb').read()
    if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
    n = struct.unpack('<I', b[:4])[0]; H = json.loads(b[4:4 + n])
    return {'lon0': H['lon0'], 'lat0': H['lat0']}


def gp_json():
    cartes = json.load(open(os.path.join(IDX, 'cartes.json')))
    rout = json.load(open(os.path.join(IDX, 'routage.json')))
    # contour de chaque carte (union de ses communes, simplifié à 12 m environ), en longitude et latitude :
    # la page dessine ceux des cartes voisines autour de la sienne, et un clic dessus ouvre la carte
    from shapely.geometry import shape
    com = json.load(open(os.path.join(IDX, 'communes.geojson')))['features']
    contours = {}
    for c in cartes:
        g = unary_union([shape(f['geometry']).buffer(0) for f in com if f['properties']['carte'] == c]).buffer(2e-5).buffer(-2e-5).simplify(1.2e-4)
        P = [g] if g.geom_type == 'Polygon' else list(g.geoms)
        contours[c] = [[[round(x, 5), round(y, 5)] for x, y in q.exterior.coords] for q in sorted(P, key=lambda q: -q.area) if q.area > 1e-7]
    J = {'cartes': {k: dict({'nom': v['nom'], 'dossier': '' if k == '75' else k + '/', 'nb_communes': v.get('nb_communes'), 'bbox': v['bbox'], 'centre': v['centre']}, **origine(k))
                    for k, v in cartes.items()},
         'contours': contours,
         'routage': {k: rout[k] for k in ('par_insee', 'par_code_postal', 'codes_postaux_ambigus')}}
    s = json.dumps(J, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(SITE, 'gp.json'), 'w').write(s)
    print('gp.json : %d cartes, %d codes INSEE, %d codes postaux, %.0f ko' % (len(J['cartes']), len(J['routage']['par_insee']), len(J['routage']['par_code_postal']), len(s) / 1e3))


def assembler():
    os.makedirs(SITE, exist_ok=True)
    gp_json()
    import step_site, site_publie
    if os.path.exists(os.path.join(PARIS, 'data.json')):
        for f in os.listdir(PARIS):
            p = os.path.join(PARIS, f)
            if f in CARTES or f in ('index.html', 'gp.json', 'manifest.json'): continue
            # accès IA recalculé localement (step_api.py, qui couvre aussi les cartes) : plus récent que le site en ligne, on le garde
            q = os.path.join(SITE, f)
            if f in ('api', 'llms.txt') and os.path.exists(q) and os.path.getmtime(q) > os.path.getmtime(p): continue
            if os.path.isdir(p):
                if os.path.exists(os.path.join(SITE, f)): shutil.rmtree(os.path.join(SITE, f))
                shutil.copytree(p, os.path.join(SITE, f))
            else: shutil.copy(p, SITE)
        # page du jour pour Paris (territoire par défaut : PG_CARTE non défini)
        subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "pipeline"); import step_site; step_site.write_page(sys.argv[1])', SITE],
                       cwd=REPO, check=True, env={k: v for k, v in os.environ.items() if k != 'PG_CARTE'})
        print('Paris : site publié repris de paris_publie/, page régénérée')
    else:
        print('Paris : paris_publie/ absent (lancer « site.py recuperer ») ; seules les cartes sont assemblées')
    for c in CARTES:
        d = os.path.join(SITE, c)
        if not os.path.exists(os.path.join(d, 'data.json')): print('carte %s : absente (lancer la chaîne avec PG_CARTE=%s)' % (c, c)); continue
        step_site.page_carte(d)
        n = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d))
        print('carte %s : %d fichiers, %.0f Mo' % (c, len(os.listdir(d)), n / 1e6))
    site_publie.inventaire(SITE)


if __name__ == '__main__':
    a = sys.argv[1] if len(sys.argv) > 1 else 'assembler'
    if a == 'recuperer':
        import site_publie
        site_publie.recuperer(PARIS)
    else: assembler()
