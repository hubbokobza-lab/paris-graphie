"""Site publié sur Cloudflare Pages : inventaire et récupération.

  python pipeline/site_publie.py inventaire <dossier>     écrit <dossier>/manifest.json (liste des fichiers publiés)
                                                          et manifest-md5.json (empreinte de chacun)
  python pipeline/site_publie.py recuperer <dossier> [URL] télécharge le site en ligne d'après son manifest.json

Une publication met quelques dizaines de secondes à se propager : une récupération lancée juste après peut recevoir
un mélange de l'ancienne et de la nouvelle version (arrivé le 3 décembre 2026, 192 fichiers sur 7 872). La récupération
compare donc chaque fichier à son empreinte publiée et recommence tant que l'ensemble n'est pas cohérent.

Les données ne sont plus gardées dans Git : chaque mise à jour repart du site en ligne, calcule,
puis republie le tout chez Cloudflare, qui n'envoie que les fichiers modifiés."""
import concurrent.futures as cf, hashlib, json, os, sys, time, urllib.request

URL = 'https://paris-graphie.pages.dev/'
# 404.html : réécrite à chaque publication ; Cloudflare peut la servir avec un code 404, ce qui ferait échouer la récupération
SKIP = {'manifest.json', 'manifest-md5.json', '.nojekyll', 'CNAME', '_headers', '404.html'}

def inventaire(d):
    L = []
    for root, _, files in os.walk(d):
        for f in files:
            p = os.path.relpath(os.path.join(root, f), d).replace(os.sep, '/')
            if p not in SKIP and not p.startswith('.git'): L.append(p)
    L.sort()
    json.dump(L, open(os.path.join(d, 'manifest.json'), 'w'), separators=(',', ':'))
    M = {p: hashlib.md5(open(os.path.join(d, p), 'rb').read()).hexdigest() for p in L}
    json.dump(M, open(os.path.join(d, 'manifest-md5.json'), 'w'), separators=(',', ':'))
    print('manifest.json :', len(L), 'fichiers')

def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'paris-graphie-maj', 'Accept-Encoding': 'identity'})
    with urllib.request.urlopen(r, timeout=120) as x: return x.read()

def md5(f):
    return hashlib.md5(open(f, 'rb').read()).hexdigest() if os.path.exists(f) else None

def empreintes(url):
    """Empreintes publiées (manifest-md5.json), ou None pour un site publié avant leur création."""
    try: return json.loads(get(url + 'manifest-md5.json?t=%d' % time.time()))
    except Exception: return None

def recuperer(d, url=URL, essais=12, attente=30):
    os.makedirs(d, exist_ok=True)
    def one(p):
        out = os.path.join(d, p); os.makedirs(os.path.dirname(out), exist_ok=True)
        for k in range(4):
            try:
                open(out, 'wb').write(get(url + p)); return 0
            except Exception as e:
                err = e
        print('échec', p, err); return 1
    M = empreintes(url)
    if M is None:                                 # ancien site sans empreintes : récupération simple, comme avant
        L = json.loads(get(url + 'manifest.json'))
        with cf.ThreadPoolExecutor(16) as ex: n = sum(ex.map(one, L))
        if n: raise SystemExit('%d fichiers non récupérés' % n)
        print('site récupéré :', len(L), 'fichiers (sans contrôle d\'empreinte)'); return
    for k in range(essais):
        A = [p for p, h in M.items() if md5(os.path.join(d, p)) != h]
        with cf.ThreadPoolExecutor(16) as ex: n = sum(ex.map(one, A))
        if n: raise SystemExit('%d fichiers non récupérés' % n)
        M2 = empreintes(url) or M
        faux = [p for p, h in M2.items() if md5(os.path.join(d, p)) != h]
        if not faux and M2 == M:
            for p in set(os.listdir(d)) & {'manifest-md5.json'}: os.remove(os.path.join(d, p))
            print('site récupéré : %d fichiers, empreintes vérifiées' % len(M)); return
        print('publication en cours de propagation : %d fichiers à reprendre (essai %d)' % (len(faux), k + 1), flush=True)
        M = M2; time.sleep(attente)
    raise SystemExit('site en ligne incohérent : %d fichiers ne correspondent pas à leur empreinte' % len(faux))

if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'inventaire': inventaire(a[2])
    else: recuperer(a[2], a[3] if len(a) > 3 else URL)
