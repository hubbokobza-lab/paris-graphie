"""Site publié sur Cloudflare Pages : inventaire et récupération.

  python pipeline/site_publie.py inventaire <dossier>     écrit <dossier>/manifest.json (liste des fichiers publiés)
  python pipeline/site_publie.py recuperer <dossier> [URL] télécharge le site en ligne d'après son manifest.json

Les données ne sont plus gardées dans Git : chaque mise à jour repart du site en ligne, calcule,
puis republie le tout chez Cloudflare, qui n'envoie que les fichiers modifiés."""
import concurrent.futures as cf, json, os, sys, urllib.request

URL = 'https://paris-graphie.pages.dev/'
SKIP = {'manifest.json', '.nojekyll', 'CNAME', '_headers'}

def inventaire(d):
    L = []
    for root, _, files in os.walk(d):
        for f in files:
            p = os.path.relpath(os.path.join(root, f), d).replace(os.sep, '/')
            if p not in SKIP and not p.startswith('.git'): L.append(p)
    L.sort()
    json.dump(L, open(os.path.join(d, 'manifest.json'), 'w'), separators=(',', ':'))
    print('manifest.json :', len(L), 'fichiers')

def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'paris-graphie-maj', 'Accept-Encoding': 'identity'})
    with urllib.request.urlopen(r, timeout=120) as x: return x.read()

def recuperer(d, url=URL):
    L = json.loads(get(url + 'manifest.json'))
    os.makedirs(d, exist_ok=True)
    def one(p):
        out = os.path.join(d, p); os.makedirs(os.path.dirname(out), exist_ok=True)
        for k in range(4):
            try:
                open(out, 'wb').write(get(url + p)); return 0
            except Exception as e:
                err = e
        print('échec', p, err); return 1
    with cf.ThreadPoolExecutor(16) as ex: n = sum(ex.map(one, L))
    if n: raise SystemExit('%d fichiers non récupérés' % n)
    print('site récupéré :', len(L), 'fichiers')

if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'inventaire': inventaire(a[2])
    else: recuperer(a[2], a[3] if len(a) > 3 else URL)
