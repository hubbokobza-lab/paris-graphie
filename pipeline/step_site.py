"""Assemblage du site public : page HTML (version publique : const PUB=true ; Sirene en comptages seulement) et fichiers figés."""
import shutil, glob
from core import *
import methodes

# fichiers statiques publiés tels quels avec la page (LiDAR HD de l'outil Coupe : copc.js et laz-perf, licences MIT et Apache 2.0 ; aperçus du tutoriel)
ASSETS = ('pg-copc.js', 'laz-perf.wasm', 'tuto-fiche.jpg', 'tuto-plan.jpg', 'tuto-coupe.jpg', 'partage.jpg', 'pdf-fonts.json', 'pdf-logo.jpg', 'pdf-logo-clair.jpg',
          'favicon.ico', 'favicon.svg', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png', 'site.webmanifest', 'sw.js')
SITE_URL = 'https://paris-graphie.bouchaudarchitectes.com/'

SRC = os.path.join(STATIC, 'src')

def template():
    """Page source : static/page.html + static/src/style.css + static/src/*.js (dans l'ordre des noms).
    Les fichiers JS partagent une même portée (une fonction asynchrone qui enveloppe le tout) : l'ordre compte,
    chaque fichier peut utiliser ce que les précédents définissent."""
    page = open(os.path.join(STATIC, 'page.html'), encoding='utf-8').read()
    css = open(os.path.join(SRC, 'style.css'), encoding='utf-8').read().rstrip('\n')
    js = ''.join(open(f, encoding='utf-8').read() for f in sorted(glob.glob(os.path.join(SRC, '*.js'))))
    assert page.count('/*CSS*/') == 1 and page.count('/*JS*/') == 1
    return page.replace('/*CSS*/', css).replace('/*JS*/', '<script>\n(async function(){\n"use strict";\n' + js + '})();')

def html(hooks=False, dv=None):
    """hooks=True : accès de test (tests/batterie.py) aux outils internes ; jamais publié."""
    t = template()
    e = open(os.path.join(STATIC, 'earcut.min.js'), encoding='utf-8').read()
    t = t.replace('<script src="https://cdn.jsdelivr.net/npm/earcut@2.2.4/dist/earcut.min.js"></script>', '<script>' + e + '</script>')
    assert t.count('const PUB=false;') == 1, 'drapeau PUB introuvable dans static/src'
    t = t.replace('const PUB=false;', 'const PUB=true;')
    assert t.count('const METH=/*METH*/[];') == 1, 'emplacement de la méthodologie introuvable dans static/src'
    t = t.replace('const METH=/*METH*/[];', 'const METH=' + json.dumps(methodes.load(), ensure_ascii=False) + ';')
    if not methodes.readme_ok(): print('::warning title=README::méthodes du README différentes de static/methodes.json (python pipeline/methodes.py)', flush=True)
    # DV : version des données dans les URL (cache navigateur). Elle ne change que si les données changent,
    # pour qu'une simple republication de la page ne force pas à retélécharger 7 Mo.
    t = re.sub(r"const DV='\w+';", "const DV='%s';" % (dv or time.strftime('%Y%m%d%H%M')), t, count=1)
    if hooks: t = t.replace('window.parisGraphie={', 'window.__ms=()=>MS;window.__xc=()=>XC;window.__t={tuto:()=>tuto(),tcut:()=>TS.cut&&cutShow(TS.cut.A,TS.cut.B),sel:()=>sel};window.__cut=(a,b,c,d)=>cutShow(llToW(a,b),llToW(c,d));window.parisGraphie={', 1)
    return t

def write_page(out):
    """Page, méthodologie et fichiers statiques : tout ce qui ne dépend pas des données."""
    import territoire as T
    for f in glob.glob(os.path.join(STATIC, '*.json')):
        # Grand Paris : les fichiers figés de static/ (fond, relief, atlas, Mérimée, Vergue, Paris 1970) ne concernent que Paris
        if T.PARIS and not os.path.basename(f).startswith(('sources_', 'methodes')): shutil.copy(f, out)
    for f in ASSETS: shutil.copy(os.path.join(STATIC, f), out)
    import hashlib
    h = hashlib.sha1()
    for f in sorted(os.listdir(out)):
        if (f.endswith('.json') and f != 'maj.json') or f in ASSETS: h.update(f.encode()); h.update(open(os.path.join(out, f), 'rb').read())
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(html(dv=h.hexdigest()[:12]))
    if not T.PARIS: return      # carte du Grand Paris : publiée dans un sous-dossier du site, sans domaine ni plan du site propres
    open(os.path.join(out, '.nojekyll'), 'w').write('')      # carte du Grand Paris : publiée dans un sous-dossier du site, sans domaine ni plan du site propres
    open(os.path.join(out, 'CNAME'), 'w').write('paris-graphie.bouchaudarchitectes.com\n')   # domaine propre (alias CNAME dans la zone DNS de bouchaudarchitectes.com, gérée chez Wix)
    # référencement : robots.txt et plan du site (la page, la notice pour les IA, l'index de l'API)
    open(os.path.join(out, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\nDisallow: /arr_\nSitemap: %ssitemap.xml\n' % SITE_URL)
    today = time.strftime('%Y-%m-%d')
    urls = [SITE_URL, SITE_URL + 'llms.txt'] + ([SITE_URL + 'api/'] if os.path.isdir(os.path.join(out, 'api')) else [])
    open(os.path.join(out, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join('<url><loc>%s</loc><lastmod>%s</lastmod></url>\n' % (u, today) for u in urls) + '</urlset>\n')

CARTES_GP = ('92', '93', '94')

def grand_paris(site, out):
    """Cartes du Grand Paris (sous-dossiers 92/ 93/ 94/ et gp.json) : produites hors de cette chaîne (sources locales,
    Grand-Paris/scripts/site.py), elles sont reprises telles quelles du site publié, avec la page du jour."""
    if not site: return
    n = 0
    for c in CARTES_GP:
        src, dst = os.path.join(site, c), os.path.join(out, c)
        if not os.path.exists(os.path.join(src, 'data.json')): continue
        if os.path.exists(dst): shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns('index.html'))
        page_carte(dst); n += 1
    if os.path.exists(os.path.join(site, 'gp.json')): shutil.copy(os.path.join(site, 'gp.json'), out)
    if n: log('Grand Paris : %d cartes reprises du site publié' % n)

def page_carte(d):
    """Page et fichiers statiques d'une carte du Grand Paris déjà calculée (même page que Paris, données du dossier)."""
    for f in ASSETS: shutil.copy(os.path.join(STATIC, f), d)
    import hashlib
    h = hashlib.sha1()
    for f in sorted(os.listdir(d)):
        if (f.endswith('.json') and f != 'maj.json') or f in ASSETS: h.update(f.encode()); h.update(open(os.path.join(d, f), 'rb').read())
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html(dv=h.hexdigest()[:12]))

def run(st, out):
    os.makedirs(out, exist_ok=True)
    st.save(out)
    write_page(out)
    open(os.path.join(out, 'maj.json'), 'w').write(json.dumps({'date': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'batiments': st.N}))
    log('site écrit :', len(os.listdir(out)), 'fichiers, %.1f Mo' % (sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)) / 1e6))
