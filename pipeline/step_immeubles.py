"""Pages par immeuble pour le référencement : une page HTML statique légère par immeuble de bureaux ou mixte,
générée à partir des fichiers api/voies/*.json (même contenu que la carte, calculé par la page elle-même).

Sélection (voir static/methodes.json, entrée « pages par immeuble ») :
- immeubles de bureaux : ceux qui entrent dans le champ de l'indice de vacance des bureaux, qui écarte déjà
  équipements, gares, monuments historiques, hôtels, lieux culturels et de culte et propriétaires publics ;
- immeubles mixtes : typologie Apur « bâtiment mixte (logement et activité) », activité dominante
  « bureaux, conseil, finance, numérique » et au moins 6 établissements actifs (Sirene).
Ne sont jamais publiés sur ces pages : propriétaires, indices de vacance et d'occupation, DVF.
Usage : python pipeline/step_immeubles.py <dossier du site>"""
import json, os, re, sys, glob, time, html, unicodedata
from collections import defaultdict

SITE_URL = 'https://paris-graphie.bouchaudarchitectes.com/'
CTA = 'https://www.bouchaudarchitectes.com/welcome/architecte-rehabilitation-paris?utm_source=paris-graphie&utm_medium=page-immeuble'
MIX_ETAB = {'6 à 15', '16 à 40', '41 à 100', 'Plus de 100 (domiciliations probables)'}
# champs affichés (libellé de l'API -> libellé de la page) ; tout le reste est écarté
SHOW = [('Année de construction', 'Construction'), ('Typologie du bâti (Apur)', 'Typologie'), ('Usage principal (BDNB)', 'Usage principal'),
        ('Niveaux', 'Niveaux'), ('Hauteur maximale (m)', 'Hauteur maximale (m)'), ('Emprise au sol (m²)', 'Emprise au sol (m²)'),
        ('Surface de plancher estimée (m²)', 'Surface de plancher estimée (m²)'), ('Matériau des murs (fichiers fonciers)', 'Matériau des murs'),
        ('DPE, étiquette énergie', 'DPE énergie'), ('Activité dominante', 'Activité dominante (Sirene)'),
        ('Établissements actifs (nombre)', 'Établissements actifs'), ('Protection patrimoniale', 'Patrimoine'),
        ('Zone du PLU', 'Zone du PLU'), ('Plafond de hauteur du PLU', 'Plafond de hauteur du PLU'),
        ('Risques du sous-sol', 'Sous-sol'), ('Autorisations accordées (nombre, toutes natures)', "Autorisations d'urbanisme accordées"),
        ('Dernier permis de construire accordé', 'Dernier permis de construire')]
VIDE = {None, '', 'Non renseigné', 'Non déterminé', 'Inconnu', 'Indéterminé', 'Autre ou inconnue'}

def slug(s):
    s = unicodedata.normalize('NFD', s.lower()); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def voie_txt(v):
    """« Rue La Fayette » -> « rue La Fayette » (le type de voie en minuscule, le nom intact)."""
    return v[:1].lower() + v[1:] if v[:1].isupper() and not v.split(' ')[0].isupper() else v

def numkey(n):
    m = re.match(r'(\d+)', n); return (int(m.group(1)) if m else 99999, n)

def arr_txt(a):
    return ('Paris ' + a.strip()) if a else 'Paris'

def selection(d):
    s = d.get('Suspicion de vacance des bureaux (indice sur 5)')
    if not (isinstance(s, str) and s.startswith('Hors champ')): return 'bureaux'
    if d.get('Typologie du bâti (Apur)') == 'Bâtiment mixte (logement et activité)' and d.get('Activité dominante') == 'Bureaux, conseil, finance, numérique' \
       and d.get('Établissements actifs (nombre)') in MIX_ETAB: return 'mixte'
    return None

E = lambda s: html.escape(str(s), quote=True)
CSS = ('body{margin:0;font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;color:#1d1d1b;background:#f7f6f2}'
       'main{max-width:760px;margin:0 auto;padding:28px 20px 60px}a{color:#1d1d1b}header{font-size:14px;margin-bottom:28px}'
       'h1{font-weight:500;font-size:30px;line-height:1.2;margin:0 0 6px}.k{color:#6b6a65;font-size:14px}'
       'dl{display:grid;grid-template-columns:minmax(180px,40%) 1fr;gap:6px 16px;margin:26px 0;padding:18px 0;border-top:1px solid #d8d6cf;border-bottom:1px solid #d8d6cf}'
       'dt{color:#6b6a65}dd{margin:0}.go{display:inline-block;margin:6px 12px 6px 0;padding:10px 16px;background:#1d1d1b;color:#fff;text-decoration:none}'
       '.go.l{background:none;color:#1d1d1b;border:1px solid #1d1d1b}ul{padding-left:18px}footer{margin-top:36px;font-size:13px;color:#6b6a65}')

def page(b, d, kind, adrs, voisins, maj):
    num, voie = adrs[0]; a = d.get('Arrondissement') or ''
    titre = '%s %s, %s' % (num, voie_txt(voie), arr_txt(a))
    nature = 'Immeuble de bureaux' if kind == 'bureaux' else 'Immeuble mixte (logements et bureaux)'
    bits = []
    if d.get('Niveaux'): bits.append('%s niveaux' % d['Niveaux'])
    an = d.get('Année de construction')
    if an not in VIDE: bits.append('construit %s' % (('en ' + str(an)) if re.fullmatch(r'\d{4}', str(an)) else ('vers ' + str(an)) if re.match(r'\d', str(an)) else str(an).lower()))
    if d.get('Surface de plancher estimée (m²)') not in VIDE: bits.append('%s m² de plancher estimés' % d['Surface de plancher estimée (m²)'])
    desc = '%s au %s : %s. Hauteur, PLU, patrimoine, DPE, sous-sol et urbanisme, d\'après les données ouvertes.' % (nature, titre, ', '.join(bits) if bits else 'fiche de l\'immeuble')
    lon, lat = d.get('lon'), d.get('lat')
    carte = SITE_URL + '?b=%.6f,%.6f' % (lon, lat) if lon and lat else SITE_URL
    rows = ''.join('<dt>%s</dt><dd>%s</dd>' % (E(lab), E(d[k])) for k, lab in SHOW if d.get(k) not in VIDE)
    autres = ''
    if len(adrs) > 1: autres = '<p class="k">Autres adresses : %s</p>' % E(', '.join('%s %s' % (n, voie_txt(v)) for n, v in adrs[1:6]))
    vz = ''
    if voisins: vz = '<h2 style="font-weight:500;font-size:19px">Sur la même voie</h2><ul>%s</ul>' % ''.join('<li><a href="/immeubles/%s.html">%s</a></li>' % (E(s), E(t)) for s, t in voisins)
    ld = {'@context': 'https://schema.org', '@type': 'Place', 'name': titre, 'description': desc,
          'address': {'@type': 'PostalAddress', 'streetAddress': '%s %s' % (num, voie), 'addressLocality': 'Paris', 'addressCountry': 'FR'}}
    if lon and lat: ld['geo'] = {'@type': 'GeoCoordinates', 'latitude': lat, 'longitude': lon}
    return ('<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s : %s | Paris-graphie</title><meta name="description" content="%s"><link rel="canonical" href="%s">'
            '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:image" content="%spartage.jpg">'
            '<script type="application/ld+json">%s</script><link rel="stylesheet" href="/immeubles/style.css"></head><body><main>'
            '<header><a href="%s">Paris-graphie</a> · <a href="/immeubles/">Immeubles de bureaux</a> · <a href="/immeubles/%s.html">%s</a></header>'
            '<h1>%s</h1><p class="k">%s</p>%s<dl>%s</dl>'
            '<a class="go" href="%s">Voir l\'immeuble sur la carte</a><a class="go l" href="%s">Demandez une étude de faisabilité</a>'
            '%s<footer>Données ouvertes (Apur, Ville de Paris, BDNB, ADEME, IGN, Insee Sirene…), mise à jour du %s. Valeurs indicatives, à vérifier sur les sources : '
            '<a href="%sapi/sources.json">sources</a>. Paris-graphie est un outil de <a href="https://www.bouchaudarchitectes.com/">Bouchaud Architectes</a>.</footer>'
            '</main></body></html>') % (
        E(titre), E(nature.lower()), E(desc), E(SITE_URL + 'immeubles/' + b['slug'] + '.html'), E(titre), E(desc), SITE_URL,
        json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'), SITE_URL, E(b['arr_slug']), E(arr_txt(a)),
        E(titre), E(nature), autres, rows, E(carte), E(CTA), vz, E(maj), SITE_URL)

def liste(titre, intro, items, maj, retour=True):
    return ('<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s | Paris-graphie</title><meta name="description" content="%s"><link rel="stylesheet" href="/immeubles/style.css"></head><body><main>'
            '<header><a href="%s">Paris-graphie</a>%s</header><h1>%s</h1><p class="k">%s</p><ul>%s</ul>'
            '<footer>Mise à jour du %s. Paris-graphie est un outil de <a href="https://www.bouchaudarchitectes.com/">Bouchaud Architectes</a>.</footer></main></body></html>') % (
        E(titre), E(intro), SITE_URL, ' · <a href="/immeubles/">Immeubles de bureaux</a>' if retour else '', E(titre), E(intro),
        ''.join('<li><a href="/immeubles/%s">%s</a></li>' % (E(h), E(t)) for h, t in items), E(maj))

def run(site):
    vdir = os.path.join(site, 'api', 'voies')
    B = {}; A = defaultdict(list)          # bâtiment -> données ; bâtiment -> [(numéro, voie)]
    for p in sorted(glob.glob(os.path.join(vdir, '*.json'))):
        v = json.load(open(p, encoding='utf-8'))
        for n, b in v['numeros'].items(): A[str(b)].append((n, v['voie']))
        for b, r in v['batiments'].items():
            if b in B: continue
            d = dict(zip(v['champs'], r)); k = selection(d)
            if k: B[b] = {'d': d, 'k': k}
    out = os.path.join(site, 'immeubles'); os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, '*.html')): os.remove(f)
    open(os.path.join(out, 'style.css'), 'w').write(CSS)
    maj = time.strftime('%d/%m/%Y')
    pv = defaultdict(list); seen = set()
    for b, x in B.items():
        adrs = A.get(b)
        if not adrs: continue
        cnt = defaultdict(int)
        for n, v in adrs: cnt[v] += 1
        adrs = sorted(adrs, key=lambda t: (-cnt[t[1]], t[1], numkey(t[0])))
        a = x['d'].get('Arrondissement') or ''
        s = slug('%s %s paris %s' % (adrs[0][0], adrs[0][1], a.rstrip('er').rstrip('e')))
        while s in seen: s += '-b'
        seen.add(s)
        x.update(slug=s, adrs=adrs, arr_slug='paris-' + (slug(a) or 'x'), titre='%s %s' % (adrs[0][0], voie_txt(adrs[0][1])))
        pv[adrs[0][1]].append(b)
    urls = []; parr = defaultdict(list)
    for b, x in B.items():
        if 'slug' not in x: continue
        n0 = numkey(x['adrs'][0][0])[0]
        same = sorted((y for y in pv[x['adrs'][0][1]] if y != b), key=lambda y: abs(numkey(B[y]['adrs'][0][0])[0] - n0))[:8]
        voisins = [(B[y]['slug'], B[y]['titre']) for y in sorted(same, key=lambda y: numkey(B[y]['adrs'][0][0]))]
        open(os.path.join(out, x['slug'] + '.html'), 'w', encoding='utf-8').write(page(x, x['d'], x['k'], x['adrs'], voisins, maj))
        urls.append(SITE_URL + 'immeubles/' + x['slug'] + '.html'); parr[x['arr_slug']].append(x)
    def ak(s):
        m = re.search(r'(\d+)', s); return int(m.group(1)) if m else 99
    for a, L in parr.items():
        L.sort(key=lambda x: (x['adrs'][0][1], numkey(x['adrs'][0][0])))
        lab = arr_txt(L[0]['d'].get('Arrondissement') or '')
        open(os.path.join(out, a + '.html'), 'w', encoding='utf-8').write(liste(
            'Immeubles de bureaux et mixtes, %s' % lab, '%d immeubles de bureaux ou mixtes recensés dans les données ouvertes.' % len(L),
            [(x['slug'] + '.html', x['titre']) for x in L], maj))
        urls.append(SITE_URL + 'immeubles/' + a + '.html')
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(liste(
        'Immeubles de bureaux et mixtes à Paris', '%d immeubles, classés par arrondissement. Chaque fiche renvoie vers la carte Paris-graphie.' % sum(len(L) for L in parr.values()),
        [(a + '.html', '%s (%d)' % (arr_txt(parr[a][0]['d'].get('Arrondissement') or ''), len(parr[a]))) for a in sorted(parr, key=ak)], maj, retour=False))
    urls.append(SITE_URL + 'immeubles/')
    # plan du site dédié (les pages dépassent largement ce qu'on veut mêler au plan principal) + index des plans
    today = time.strftime('%Y-%m-%d')
    open(os.path.join(site, 'sitemap-immeubles.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join('<url><loc>%s</loc><lastmod>%s</lastmod></url>\n' % (u, today) for u in urls) + '</urlset>\n')
    rb = os.path.join(site, 'robots.txt')
    t = open(rb).read() if os.path.exists(rb) else 'User-agent: *\nAllow: /\n'
    if 'sitemap-immeubles.xml' not in t: open(rb, 'w').write(t.rstrip('\n') + '\nSitemap: %ssitemap-immeubles.xml\n' % SITE_URL)
    nb = sum(1 for x in B.values() if 'slug' in x)
    print('pages par immeuble : %d (%d bureaux, %d mixtes), %d arrondissements, %.1f Mo' % (
        nb, sum(1 for x in B.values() if 'slug' in x and x['k'] == 'bureaux'), sum(1 for x in B.values() if 'slug' in x and x['k'] == 'mixte'),
        len(parr), sum(os.path.getsize(f) for f in glob.glob(os.path.join(out, '*.html'))) / 1e6), flush=True)

if __name__ == '__main__':
    run(sys.argv[1])
