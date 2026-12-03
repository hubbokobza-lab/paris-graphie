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

def minifie(t):
    """Réduit le JavaScript de la page avec esbuild (espaces, noms locaux) quand il est installé (le robot l'installe ;
    sur un poste sans esbuild la page reste telle quelle). Le code source de static/src n'est pas touché.
    PG_MIN=0 désactive ; toute erreur d'esbuild laisse la page non réduite, avec un avertissement."""
    import subprocess
    exe = shutil.which('esbuild')
    if not exe or os.environ.get('PG_MIN') == '0': return t
    a = t.index('<script>\n(async function(){\n"use strict";\n') + len('<script>')
    b = t.index('</script>', a)
    try:
        r = subprocess.run([exe, '--minify', '--charset=utf8', '--loader=js'], input=t[a:b].encode('utf-8'), capture_output=True, timeout=300)
        js = r.stdout.decode('utf-8').strip()
        assert r.returncode == 0 and len(js) > 100000 and '</script' not in js, r.stderr.decode('utf-8', 'replace')[:500]
    except Exception as e:
        print('::warning title=Minification::page publiée non réduite (%s)' % str(e)[:300], flush=True); return t
    print('  JavaScript réduit : %d Ko → %d Ko' % ((b - a) // 1024, len(js) // 1024), flush=True)
    return t[:a] + js + t[b:]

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
    if hooks: t = t.replace('window.parisGraphie={', 'window.__ms=()=>MS;window.__xc=()=>XC;window.__t={tuto:i=>tuto(i),ts:()=>TS,psel:()=>PSEL,fly:(k,x,y)=>flyView(k,x,y,300),tcut:()=>TS.cut&&cutShow(TS.cut.A,TS.cut.B),sel:()=>sel};window.__cut=(a,b,c,d)=>cutShow(llToW(a,b),llToW(c,d));window.parisGraphie={', 1)
    return minifie(t)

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
    shutil.copy(os.path.join(STATIC, 'mentions-legales.html'), out)   # hors ASSETS : la retoucher ne change pas la version des données
    open(os.path.join(out, '.nojekyll'), 'w').write('')      # carte du Grand Paris : publiée dans un sous-dossier du site, sans domaine ni plan du site propres
    open(os.path.join(out, 'CNAME'), 'w').write('paris-graphie.bouchaudarchitectes.com\n')   # domaine propre (alias CNAME dans la zone DNS de bouchaudarchitectes.com, gérée chez Wix)
    # référencement : robots.txt et plan du site (la page, la notice pour les IA, l'index de l'API)
    open(os.path.join(out, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\nDisallow: /arr_\nSitemap: %ssitemap.xml\n' % SITE_URL)
    today = time.strftime('%Y-%m-%d')
    urls = [SITE_URL, SITE_URL + 'llms.txt', SITE_URL + 'mentions-legales.html'] + ([SITE_URL + 'api/'] if os.path.isdir(os.path.join(out, 'api')) else [])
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
    sm = os.path.join(out, 'sitemap.xml')      # plan du site : une entrée par carte du Grand Paris reprise
    if n and os.path.exists(sm):
        t, today = open(sm, encoding='utf-8').read(), time.strftime('%Y-%m-%d')
        add = ''.join('<url><loc>%s%s/</loc><lastmod>%s</lastmod></url>\n' % (SITE_URL, c, today) for c in CARTES_GP
                      if os.path.exists(os.path.join(out, c, 'index.html')) and ('%s%s/<' % (SITE_URL, c)) not in t)
        open(sm, 'w', encoding='utf-8').write(t.replace('</urlset>', add + '</urlset>'))

def page_carte(d):
    """Page et fichiers statiques d'une carte du Grand Paris déjà calculée (même page que Paris, données du dossier)."""
    for f in ASSETS: shutil.copy(os.path.join(STATIC, f), d)
    import hashlib
    h = hashlib.sha1()
    for f in sorted(os.listdir(d)):
        if (f.endswith('.json') and f != 'maj.json') or f in ASSETS: h.update(f.encode()); h.update(open(os.path.join(d, f), 'rb').read())
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(seo_carte(html(dv=h.hexdigest()[:12]), os.path.basename(os.path.normpath(d))))

# référencement des cartes du Grand Paris : titre, description, lien canonique, données structurées et texte lisible sans JavaScript
# propres à chaque carte (sans cela, les trois cartes reprennent la page de Paris et son lien canonique)
CARTES_SEO = {
    '92': ('Hauts-de-Seine et Argenteuil', "des Hauts-de-Seine et d'Argenteuil", 'Boulogne-Billancourt, Issy-les-Moulineaux, Nanterre, Courbevoie, Puteaux, Neuilly-sur-Seine, Levallois-Perret, Clichy, Montrouge, Malakoff, Gennevilliers et Argenteuil'),
    '93': ('Seine-Saint-Denis', 'de la Seine-Saint-Denis', 'Saint-Denis, Saint-Ouen-sur-Seine, Aubervilliers, Montreuil, Pantin, Bagnolet, Noisy-le-Sec et Bobigny'),
    '94': ('Val-de-Marne et Essonne (6 communes)', "du Val-de-Marne et de 6 communes de l'Essonne", 'Vincennes, Saint-Mandé, Ivry-sur-Seine, Vitry-sur-Seine, Créteil, Charenton-le-Pont, Gentilly, Arcueil et Le Kremlin-Bicêtre')}

CARTES_NOM = {'92': 'Hauts-de-Seine', '93': 'Seine-Saint-Denis', '94': 'Val-de-Marne'}      # nom affiché (celui de gp.json et de data.json)

def seo_carte(t, code):
    meta = CARTES_SEO.get(code)
    if not meta: return t
    nom, de, communes = meta
    url = SITE_URL + code + '/'
    titre = 'Paris-graphie : immeubles %s, open data' % de
    desc = 'Immeubles %s sur une carte : âge, hauteur, PLU, patrimoine, DPE, autorisations d\'urbanisme et DVF. Fiche PDF, API et serveur MCP.' % de
    og = 'Âge, hauteur, PLU, patrimoine, DPE : les données ouvertes d\'un immeuble %s.' % de
    esc = lambda x: x.replace('&', '&amp;').replace('"', '&quot;')
    def un(pat, rep, n=1):
        nonlocal t
        t, k = re.subn(pat, lambda m: rep, t, count=n, flags=re.S)
        assert k == n, 'balise introuvable : ' + pat
    un(r'<title>.*?</title>', '<title>%s · Bouchaud Architectes</title>' % esc(titre))
    un(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % esc(desc))
    un(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url)
    un(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url)
    un(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s">' % esc(titre))
    un(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="%s">' % esc(og))
    # données structurées
    m = re.search(r'(<script type="application/ld\+json">\n)(.*?)(\n</script>)', t, re.S)
    ld = json.loads(m.group(2)); ld['url'] = url; ld['name'] = 'Paris-graphie, %s' % nom
    ld['description'] = 'Carte interactive des immeubles %s (Métropole du Grand Paris), construite à partir de données ouvertes : âge du bâti, hauteur, usages, DPE, patrimoine, zonage du PLU, autorisations d\'urbanisme, transactions DVF.' % de
    ld['areaServed'] = {'@type': 'AdministrativeArea', 'name': nom}
    t = t[:m.start(2)] + json.dumps(ld, ensure_ascii=False, separators=(',', ':')) + t[m.end(2):]
    # accueil et panneau : le nom de la carte est écrit dans la page, pour s'afficher dès le début du chargement
    # (mêmes textes que static/src/03b-territoire.js, qui les réécrit une fois les données lues)
    un(r'<h2>Paris-graphie</h2>', '<h2>Paris-graphie<span class="accn">%s</span></h2>' % esc(CARTES_NOM[code]))
    un(r"<p>Les immeubles de Paris, un par un : ", '<p>Les immeubles du Grand Paris, un par un : ')
    un(r'des immeubles de Paris\. Cherchez une adresse', 'des immeubles de la carte %s. Cherchez une adresse' % esc(CARTES_NOM[code]))
    # texte lisible sans JavaScript
    ns = ('<noscript><div style="max-width:720px;margin:40px auto;padding:0 20px;font-family:sans-serif;color:#1A486A;background:#F9FAFB">'
          '<h1>Paris-graphie : immeubles %s</h1>'
          '<p>Un outil de Bouchaud Architectes, construit à partir de données ouvertes : pour chaque immeuble de la carte (%s), l\'âge du bâti, la hauteur, les usages, le DPE, le patrimoine protégé, le zonage du PLU, les autorisations d\'urbanisme (Sitadel) et les transactions DVF. Fiche PDF par immeuble, export de plans DXF et PDF, coupes et nuage LiDAR HD de l\'IGN.</p>'
          '<p><a href="../">Paris</a> · <a href="../92/">Hauts-de-Seine</a> · <a href="../93/">Seine-Saint-Denis</a> · <a href="../94/">Val-de-Marne</a></p>'
          '<p>La carte nécessite JavaScript. <a href="https://www.bouchaudarchitectes.com/hors-piste/paris-graphie">Présentation</a> · <a href="llms.txt">Notice pour les IA</a></p>'
          '</div></noscript>') % (esc(de), esc(communes))
    un(r'<noscript>.*?</noscript>', ns)
    return t

def run(st, out):
    os.makedirs(out, exist_ok=True)
    st.save(out)
    write_page(out)
    open(os.path.join(out, 'maj.json'), 'w').write(json.dumps({'date': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'batiments': st.N}))
    log('site écrit :', len(os.listdir(out)), 'fichiers, %.1f Mo' % (sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)) / 1e6))
