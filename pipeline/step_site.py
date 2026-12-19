"""Assemblage du site public : page HTML (version publique : const PUB=true ; Sirene en comptages seulement) et fichiers figés."""
import shutil, glob, gzip, struct, unicodedata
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
    split(out)      # d1.json et d2.json (chargement en deux temps), toujours tirés du data.json publié
    import hashlib
    h = hashlib.sha1()
    for f in sorted(os.listdir(out)):
        if (f.endswith('.json') and f != 'maj.json') or f in ASSETS: h.update(f.encode()); h.update(open(os.path.join(out, f), 'rb').read())
    t = html(dv=h.hexdigest()[:12])
    if not T.PARIS:      # carte du Grand Paris recalculée : publiée dans un sous-dossier du site, sans domaine ni plan du site propres,
        # mais avec son référencement et ses pages par commune, comme quand elle est reprise du site publié (page_carte)
        open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(seo_carte(t, T.CODE))
        pages_communes(out, T.CODE)
        return
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(t)
    shutil.copy(os.path.join(STATIC, 'fiche.html'), out)   # fiche HTML d'un immeuble : remplie dans le navigateur par la carte, jamais indexée (elle montre des ventes DVF)
    shutil.copy(os.path.join(STATIC, 'mentions-legales.html'), out)
    shutil.copy(os.path.join(STATIC, 'src', '22-anglais.js'), os.path.join(out, 'lang.js'))   # bouton EN / FR de la fiche et des mentions légales : le même script que celui de la carte   # hors ASSETS : la retoucher ne change pas la version des données
    open(os.path.join(out, '.nojekyll'), 'w').write('')      # carte du Grand Paris : publiée dans un sous-dossier du site, sans domaine ni plan du site propres
    open(os.path.join(out, 'CNAME'), 'w').write('paris-graphie.bouchaudarchitectes.com\n')   # domaine propre (alias CNAME dans la zone DNS de bouchaudarchitectes.com, gérée chez Wix)
    # référencement : robots.txt et plan du site (la carte, les mentions légales, les pages par arrondissement ; api/ sert la page d'accueil et n'y figure pas)
    # /__archicad/ : relais local du greffon Archicad (127.0.0.1), absent du site publié
    open(os.path.join(out, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\nDisallow: /arr_\nDisallow: /fiche\nDisallow: /__archicad/\nSitemap: %ssitemap.xml\n' % SITE_URL)
    # page 404 : sans elle, Cloudflare Pages sert la carte (code 200) à toute adresse inconnue, et les moteurs explorent
    # des adresses sans fin (/__archicad/paris-2e/paris-12e/94/…). Avec elle, une adresse inconnue répond 404.
    open(os.path.join(out, '404.html'), 'w', encoding='utf-8').write(PAGE_404)
    today = time.strftime('%Y-%m-%d')
    urls = [SITE_URL, SITE_URL + 'mentions-legales']
    urls += [SITE_URL + d + '/' for d in pages_arr(out)]
    open(os.path.join(out, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join('<url><loc>%s</loc><lastmod>%s</lastmod></url>\n' % (u, today) for u in urls) + '</urlset>\n')

PAGE_404 = ('<!doctype html>\n<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>Page introuvable · Paris-graphie</title>\n<meta name="robots" content="noindex">\n<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
            '<style>:root{color-scheme:light dark}body{margin:0;font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;color:light-dark(#1A486A,#e8ecef);background:light-dark(#F9FAFB,#0f1a24)}'
            'main{max-width:720px;margin:0 auto;padding:40px 20px 64px}h1{font-size:28px;line-height:1.2;margin:0 0 8px}a{color:inherit}</style></head><body><main>\n'
            '<h1>Page introuvable</h1>\n<p>Cette adresse n\'existe pas sur Paris-graphie.</p>\n'
            '<p><a href="/">Carte de Paris</a> · <a href="/92/">Hauts-de-Seine</a> · <a href="/93/">Seine-Saint-Denis</a> · <a href="/94/">Val-de-Marne</a> · <a href="/mentions-legales">Mentions légales</a></p>\n'
            '</main></body></html>\n')

def arr_nom(k): return '%d%s' % (k, 'er' if k == 1 else 'e')

# pages légères par territoire (arrondissement de Paris, commune du Grand Paris) : lisibles sans JavaScript et sans charger la carte
PAGE_CSS = (':root{color-scheme:light dark}body{margin:0;font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;color:light-dark(#1A486A,#e8ecef);background:light-dark(#F9FAFB,#0f1a24)}'
            'main{max-width:720px;margin:0 auto;padding:40px 20px 64px}h1{font-size:28px;line-height:1.2;margin:0 0 8px;text-wrap:balance}h2{font-size:18px;margin:32px 0 8px}'
            'p,ul{margin:0 0 12px}ul{padding-left:20px}a{color:inherit}.k{opacity:.75;font-size:14px}'
            '.go{display:inline-block;margin:8px 0 4px;padding:10px 18px;border-radius:8px;background:#1A486A;color:#fff;text-decoration:none;font-weight:600}'
            'dl{display:grid;grid-template-columns:1fr auto;gap:6px 24px;margin:0 0 12px}dt{opacity:.8}dd{margin:0;font-weight:600;text-align:right;font-variant-numeric:tabular-nums}')

def nf(n): return format(int(n), ',').replace(',', ' ')

def chiffres(m, an, hm):
    """Chiffres d'une page de territoire (m : masque de ses bâtiments), calculés comme la synthèse d'un périmètre de la carte
    (static/src/09c-ariane.js : médiane = élément du milieu). Sans DVF : ses conditions de réutilisation interdisent l'indexation."""
    import numpy as np
    med = lambda v: int(np.sort(v)[len(v) >> 1]) if len(v) else None
    R = [('Bâtiments', nf(m.sum()))]
    v = med(an[m & (an > 1000)])
    if v: R.append(('Année de construction médiane', str(v)))
    v = med(hm[m & (hm > 0)])
    if v: R.append(('Hauteur médiane des immeubles', ('%.1f m' % (v / 10)).replace('.', ',')))
    return R

def page_zone(titre, desc, url, nom, h1, intro, go, go_lab, R, sources, h2, liens, pied, racine='/'):
    """Page d'un territoire : texte, chiffres, lien qui ouvre la carte sur la synthèse du périmètre (?z=a<n>), liens vers les territoires voisins.
    Liens absolus (depuis la racine du site) : un lien relatif s'empile dès qu'une page est servie à une autre adresse (Search Console, déc. 2026)."""
    ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'url': url, 'name': titre, 'description': desc, 'inLanguage': 'fr',
          'isPartOf': {'@type': 'WebSite', 'name': 'Paris-graphie', 'url': SITE_URL},
          'about': {'@type': 'AdministrativeArea', 'name': nom}, 'publisher': {'@type': 'Organization', 'name': 'Bouchaud Architectes', 'url': 'https://www.bouchaudarchitectes.com/'}}
    esc = lambda x: x.replace('&', '&amp;').replace('"', '&quot;')
    return ('<!doctype html>\n<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>%s · Paris-graphie</title>\n<meta name="description" content="%s">\n<link rel="canonical" href="%s">\n'
            '<meta property="og:type" content="website"><meta property="og:url" content="%s"><meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:image" content="%spartage.jpg">\n'
            '<link rel="icon" href="%sfavicon.svg" type="image/svg+xml">\n<script type="application/ld+json">%s</script>\n<style>%s</style></head><body><main>\n'
            '<p class="k"><a href="%s">Paris-graphie</a> · Bouchaud Architectes</p>\n<h1>%s</h1>\n<p>%s</p>\n'
            '<p><a class="go" href="%s">%s</a></p>\n<h2>En chiffres</h2>\n<dl>%s</dl>\n'
            '<p class="k">Chiffres du %s, calculés sur les bâtiments de la carte. Médianes par bâtiment. Les ventes (DVF) se lisent dans la carte : leurs conditions de réutilisation interdisent de les faire indexer par les moteurs de recherche. Sources : %s<a href="%s">la carte</a>, « Sources et licences » et « Méthodes de calcul ».</p>\n'
            '<h2>%s</h2>\n<p>%s</p>\n<p class="k">%s</p>\n</main></body></html>\n') % (
        esc(titre), esc(desc), url, url, esc(titre), esc(desc), SITE_URL, racine, json.dumps(ld, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'), PAGE_CSS,
        racine, h1, intro, go, go_lab, ''.join('<dt>%s</dt><dd>%s</dd>' % r for r in R), time.strftime('%d/%m/%Y'), sources, go.split('?')[0], h2, liens, pied)

def flux(d, noms):
    """Quelques flux de data.json d'une carte, sans passer par State (qui suppose le territoire de PG_CARTE). Rend (en-tête, {nom: tableau})."""
    raw = gzip.decompress(open(os.path.join(d, 'data.json'), 'rb').read())
    hl = struct.unpack('<I', raw[:4])[0]; H = json.loads(raw[4:4 + hl]); o = 4 + hl; S = {}
    for k, t, n, *c in H['streams']:
        a = decode(raw, o, t, n, c[0] if c else ''); o += a.nbytes
        if k in noms: S[k] = a
    return H, S

def pages_arr(out):
    """Une page par arrondissement de Paris (paris-1er/ … paris-20e/). Rend la liste des dossiers écrits (plan du site)."""
    if not os.path.exists(os.path.join(out, 'data.json')): return []
    H, S = flux(out, ('arr', 'an_const', 'h_med'))
    if len(S) < 3: return []
    arr, an, hm = S['arr'], S['an_const'], S['h_med']
    noms = [(k, 'paris-' + arr_nom(k)) for k in range(1, 21)]
    liens = ' · '.join('<a href="/%s/">%s</a>' % (d, arr_nom(k)) for k, d in noms)
    done = []
    for k, d in noms:
        m = arr == k
        if not m.any(): continue
        nom = '%s arrondissement de Paris' % arr_nom(k)
        t = page_zone('Immeubles du %s : âge, hauteur, DPE, PLU' % nom,
                      'Les %s bâtiments du %s en données ouvertes : âge du bâti, hauteur, DPE, PLU, patrimoine. Carte interactive, fiche PDF par immeuble.' % (nf(m.sum()), nom),
                      SITE_URL + d + '/', nom, 'Immeubles du %s' % nom,
                      'Chaque immeuble du %s sur une carte, à partir de données ouvertes : âge du bâti, hauteur, usages, DPE, patrimoine protégé, zonage et règles de hauteur du PLU, servitudes d\'utilité publique, autorisations d\'urbanisme, ventes (DVF). Fiche PDF par immeuble, coupes, export de plans.' % nom,
                      '/?z=a%d' % k, 'Ouvrir la carte du %s' % arr_nom(k), chiffres(m, an, hm), 'Apur, Ville de Paris ; détail dans ', 'Autres arrondissements', liens,
                      '<a href="/92/">Hauts-de-Seine</a> · <a href="/93/">Seine-Saint-Denis</a> · <a href="/94/">Val-de-Marne</a> · <a href="/mentions-legales">Mentions légales</a>')
        os.makedirs(os.path.join(out, d), exist_ok=True)
        open(os.path.join(out, d, 'index.html'), 'w', encoding='utf-8').write(t)
        done.append(d)
    log('pages par arrondissement :', len(done))
    return done

DEPS_NOM = {'91': 'Essonne', '92': 'Hauts-de-Seine', '93': 'Seine-Saint-Denis', '94': 'Val-de-Marne', '95': "Val-d'Oise"}

def de_commune(nom):
    """« de Montreuil », « d'Aubervilliers », « du Blanc-Mesnil », « des Lilas », « de La Courneuve », « de L'Île-Saint-Denis »."""
    if nom.startswith('Le '): return 'du ' + nom[3:]
    if nom.startswith('Les '): return 'des ' + nom[4:]
    return ("d'" if unicodedata.normalize('NFD', nom)[0] in 'AEIOUY' else 'de ') + nom

def communes_carte(code):
    """Communes d'une carte du Grand Paris, dans l'ordre de la carte (rang = valeur du flux « arr ») :
    [(rang, nom, dossier, département, codes postaux)]. Lues dans gp/index (découpage versionné dans le dépôt)."""
    from step_api import slug
    idx = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gp', 'index')
    try:
        ins = json.load(open(os.path.join(idx, 'cartes.json'), encoding='utf-8'))[code]['communes']
        F = {f['properties']['insee']: f['properties'] for f in json.load(open(os.path.join(idx, 'communes.geojson'), encoding='utf-8'))['features']}
    except (OSError, KeyError): return []
    return [(i + 1, F[c]['nom'], slug(F[c]['nom']), F[c]['dep'], F[c].get('codes_postaux') or []) for i, c in enumerate(ins)]

def pages_communes(d, code):
    """Une page par commune d'une carte du Grand Paris (93/montreuil/ …), sur le modèle des pages d'arrondissement.
    Rend la liste des dossiers écrits. Rien n'est écrit si la carte ne suit pas le découpage du dépôt (noms de data.json différents)."""
    C = communes_carte(code)
    if not C or not os.path.exists(os.path.join(d, 'data.json')): return []
    H, S = flux(d, ('arr', 'an_const', 'h_med'))
    if len(S) < 3 or H.get('unites') != [c[1] for c in C]: return []
    arr, an, hm = S['arr'], S['an_const'], S['h_med']
    carte = CARTES_NOM[code]
    liens = ' · '.join('<a href="/%s/%s/">%s</a>' % (code, c[2], c[1]) for c in C)
    pied = ' · '.join('<a href="/%s">%s</a>' % ('' if k == '75' else k + '/', n) if k != code else '<a href="/%s/">Carte %s</a>' % (k, n)
                      for k, n in [('75', 'Paris')] + sorted(CARTES_NOM.items())) + ' · <a href="/mentions-legales">Mentions légales</a>'
    done = []
    for k, nom, dos, dep, cps in C:
        m = arr == k
        if not m.any(): continue
        de, cp = de_commune(nom), (cps[0] if len(cps) == 1 else '')
        lieu = '%s%s' % (DEPS_NOM.get(dep, dep), ', ' + cp if cp else '')
        t = page_zone('Immeubles %s%s : âge, hauteur, DPE, PLU' % (de, ' (%s)' % cp if cp else ''),
                      'Les %s bâtiments %s (%s) en données ouvertes : âge du bâti, hauteur, DPE, zonage du PLU, patrimoine. Carte interactive, fiche PDF par immeuble.' % (nf(m.sum()), de, lieu),
                      '%s%s/%s/' % (SITE_URL, code, dos), nom, 'Immeubles %s' % de,
                      'Chaque immeuble %s (%s) sur une carte, à partir de données ouvertes : âge du bâti, hauteur, usages, DPE, patrimoine protégé, zonage du PLU, servitudes d\'utilité publique, autorisations d\'urbanisme (Sitadel), ventes (DVF). Fiche PDF par immeuble, coupes, export de plans.' % (de, lieu),
                      '/%s/?z=a%d' % (code, k), 'Ouvrir la carte %s' % de, chiffres(m, an, hm), 'détail dans ', 'Autres communes de la carte %s' % carte, liens, pied)
        os.makedirs(os.path.join(d, dos), exist_ok=True)
        open(os.path.join(d, dos, 'index.html'), 'w', encoding='utf-8').write(t)
        done.append(dos)
    log('pages par commune (%s) :' % code, len(done))
    return done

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
        U = [c + '/' + s for c in CARTES_GP if os.path.exists(os.path.join(out, c, 'index.html'))
             for s in [''] + [x[2] + '/' for x in communes_carte(c) if os.path.exists(os.path.join(out, c, x[2], 'index.html'))]]
        add = ''.join('<url><loc>%s%s</loc><lastmod>%s</lastmod></url>\n' % (SITE_URL, u, today) for u in U if ('%s%s<' % (SITE_URL, u)) not in t)
        open(sm, 'w', encoding='utf-8').write(t.replace('</urlset>', add + '</urlset>'))

def page_carte(d):
    """Page et fichiers statiques d'une carte du Grand Paris déjà calculée (même page que Paris, données du dossier)."""
    for f in ASSETS: shutil.copy(os.path.join(STATIC, f), d)
    split(d)
    import hashlib
    h = hashlib.sha1()
    for f in sorted(os.listdir(d)):
        if (f.endswith('.json') and f != 'maj.json') or f in ASSETS: h.update(f.encode()); h.update(open(os.path.join(d, f), 'rb').read())
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(seo_carte(html(dv=h.hexdigest()[:12]), os.path.basename(os.path.normpath(d))))
    pages_communes(d, os.path.basename(os.path.normpath(d)))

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
    desc = 'Immeubles %s sur une carte : âge, hauteur, PLU, servitudes, patrimoine, DPE, permis et DVF. Fiche d\'immeuble, scénarios de travaux, API.' % de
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
    ld['description'] = 'Carte interactive des immeubles %s (Métropole du Grand Paris), construite à partir de données ouvertes : âge du bâti, hauteur, usages, DPE, patrimoine, zonage du PLU, autorisations d\'urbanisme, transactions DVF. Fiche complète par immeuble : comparaison de scénarios de travaux, bilan de l\'opération, chiffrage, planning, estimation thermique. Interface en français et en anglais.' % de
    ld['areaServed'] = {'@type': 'AdministrativeArea', 'name': nom}
    t = t[:m.start(2)] + json.dumps(ld, ensure_ascii=False, separators=(',', ':')) + t[m.end(2):]
    # accueil et panneau : le nom de la carte est écrit dans la page, pour s'afficher dès le début du chargement
    # (mêmes textes que static/src/03b-territoire.js, qui les réécrit une fois les données lues)
    un(r'<h2>Paris-graphie</h2>', '<h2>Paris-graphie<span class="accn">%s</span></h2>' % esc(CARTES_NOM[code]))
    un(r"<p>Les immeubles de Paris, un par un : ", '<p>Les immeubles du Grand Paris, un par un : ')
    un(r'des immeubles de Paris\. Cherchez une adresse', 'des immeubles de la carte %s. Cherchez une adresse' % esc(CARTES_NOM[code]))
    # liens vers les pages par commune (pied du panneau et texte sans JavaScript)
    lc = ' · '.join('<a href="/%s/%s/">%s</a>' % (code, c[2], esc(c[1])) for c in communes_carte(code))
    un(r'<details id="ftz">.*?</details>', '<details id="ftz"><summary>Pages par commune</summary><div>%s</div></details>' % lc if lc else '')
    un(r'<p>Paris par arrondissement : .*?</p>\n', '')
    # texte lisible sans JavaScript
    ns = ('<noscript><div style="max-width:720px;margin:40px auto;padding:0 20px;font-family:sans-serif;color:#1A486A;background:#F9FAFB">'
          '<h1>Paris-graphie : immeubles %s</h1>'
          '<p>Un outil de Bouchaud Architectes, construit à partir de données ouvertes : pour chaque immeuble de la carte (%s), l\'âge du bâti, la hauteur, les usages, le DPE, le patrimoine protégé, le zonage du PLU, les servitudes d\'utilité publique, les autorisations d\'urbanisme (Sitadel) et les transactions DVF. Synthèses par commune et par IRIS de l\'Insee. Fiche PDF par immeuble, export de plans DXF et PDF, coupes et nuage LiDAR HD de l\'IGN.</p>'
          '<p>Par commune : %s.</p>'
          '<p><a href="/">Paris</a> · <a href="/92/">Hauts-de-Seine</a> · <a href="/93/">Seine-Saint-Denis</a> · <a href="/94/">Val-de-Marne</a></p>'
          '<p>La carte nécessite JavaScript. <a href="https://www.bouchaudarchitectes.com/hors-piste/paris-graphie">Présentation</a> · <a href="/llms.txt">Notice pour les IA</a></p>'
          '</div></noscript>') % (esc(de), esc(communes), lc)
    un(r'<noscript>.*?</noscript>', ns)
    return t

def run(st, out):
    os.makedirs(out, exist_ok=True)
    st.save(out)
    write_page(out)
    open(os.path.join(out, 'maj.json'), 'w').write(json.dumps({'date': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'batiments': st.N}))
    log('site écrit :', len(os.listdir(out)), 'fichiers, %.1f Mo' % (sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)) / 1e6))
