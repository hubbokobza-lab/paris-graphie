"""Accès statique pour les IA et les scripts : un fichier JSON par voie (api/voies/<slug>.json), un index et llms.txt.
Cartes du Grand Paris : les voies sont regroupées par paquets d'environ 500 ko dans chaque commune (api/lots/<commune>-<n>.json),
pour rester sous la limite de 20 000 fichiers par site de Cloudflare Pages (plan gratuit).
Les indicateurs sont calculés par la page elle-même (même logique que la carte), dans un Chromium sans écran."""
import json, os, re, sys, threading, unicodedata, functools, http.server, time

def slug(s):
    s = unicodedata.normalize('NFD', s.lower()); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

DROP = {'Hauteur médiane', 'Hauteur maximale', 'Nombre de niveaux (fichiers fonciers, sinon estimé)'}   # doublons des valeurs chiffrées

def run(site, base='https://paris-graphie.bouchaudarchitectes.com/'):
    from playwright.sync_api import sync_playwright
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    H = functools.partial(Q, directory=site)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    d = os.path.join(site, 'api', 'voies'); os.makedirs(d, exist_ok=True)
    idx = []; nb = 0
    vus, cols, tmp = set(), ['batiment'], open(os.path.join(site, 'api', '_immeubles.jsonl'), 'w', encoding='utf-8')      # export complet : une ligne par bâtiment
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
        pg = br.new_page(viewport={'width': 1200, 'height': 800})
        pg.goto('http://127.0.0.1:%d/' % port)
        pg.wait_for_function('window.parisGraphie && document.querySelector("#load").style.display==="none"', timeout=180000)
        for _ in range(30):
            SRCS = pg.evaluate('parisGraphie.sources()')
            if any(x['extrait_le'] for x in SRCS['sources']): break
            time.sleep(1)
        i, step, tot = 0, 400, None
        while tot is None or i < tot:
            r = pg.evaluate('([a,b])=>parisGraphie.dumpStreets(a,b)', [i, i + step]); tot = r['total']
            for v in r['out']:
                if not v['numeros']: continue
                com = v.get('commune') or ''           # Grand Paris : une voie par commune (la « rue de Paris » existe dans des dizaines de communes)
                sg = (slug(com) + '--' if com else '') + slug(v['voie']); nb += len(v['batiments'])
                K = []
                for r in v['batiments'].values():
                    for k in r:
                        if k not in K and k not in DROP: K.append(k)
                bat = {b: [r.get(k) for k in K] for b, r in v['batiments'].items()}
                for b, r in v['batiments'].items():
                    if b in vus: continue
                    vus.add(b); r = {k: x for k, x in r.items() if k not in DROP and x not in (None, '')}
                    for k in r:
                        if k not in cols: cols.append(k)
                    tmp.write(json.dumps(dict(r, batiment=int(b)), ensure_ascii=False) + '\n')
                D = {'voie': v['voie']}
                if com: D['commune'] = com
                D.update({'carte': base, 'sources': base + 'api/sources.json', 'licence': 'données ouvertes (ODbL ou Licence Ouverte selon le producteur), voir sources', 'numeros': v['numeros'], 'champs': K, 'batiments': bat})
                if v.get('parcelles'): D['parcelles'] = v['parcelles']      # parcelle -> ses bâtiments (l'API répond à la parcelle)
                if v.get('calculs'): D['calculs'] = v['calculs']            # valeurs de départ des calculs de la fiche (connecteur : outil de bilan)
                json.dump(D,
                          open(os.path.join(d, sg + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
                idx.append([v['voie'], sg] + ([com] if com else []))
            i += step
        br.close()
    srv.shutdown()
    tmp.close(); recherche(site); export(site, cols)
    json.dump(dict({'maj': time.strftime('%Y-%m-%d')}, **SRCS), open(os.path.join(site, 'api', 'sources.json'), 'w'), ensure_ascii=False, indent=1)
    json.dump({'maj': time.strftime('%Y-%m-%d'), 'sources': base + 'api/sources.json', 'voies': idx}, open(os.path.join(site, 'api', 'voies.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    if any(len(x) > 2 for x in idx):
        lots(site); print('accès IA (carte %s) : %d voies, %d bâtiments' % (base, len(idx), nb), flush=True); return   # carte du Grand Paris : llms.txt est celui de la racine
    open(os.path.join(site, 'llms.txt'), 'w').write(LLMS.replace('{B}', base).replace('{N}', str(len(idx))).replace('{D}', time.strftime('%Y-%m-%d')))
    print('accès IA : %d voies, %d bâtiments' % (len(idx), nb), flush=True)

RC_TXT = [('usage', 'Usage principal (BDNB)'), ('typologie', 'Typologie du bâti (Apur)'), ('protection', 'Protection patrimoniale'), ('proprietaire', 'Propriétaire principal (personnes morales)'), ('zone_plu', 'Zone du PLU')]
RC_CH = ['batiment', 'adresse', 'parcelle', 'annee', 'hauteur_max_m', 'niveaux', 'emprise_m2', 'surface_min_m2', 'surface_max_m2', 'dpe', 'vacance', 'lon', 'lat'] + [k for k, _ in RC_TXT]

def recherche(site):
    """api/recherche/<zone>.json : une table compacte par arrondissement ou par commune pour la recherche par critères de l'API
    (point d'accès /recherche, outil MCP recherche_paris_graphie). Colonnes dans « champs » ; les textes sont des rangs dans « dico ».
    api/recherche/index.json : {zone: [nom, nombre de bâtiments]}."""
    import shutil
    a = os.path.join(site, 'api'); d = os.path.join(a, 'recherche')
    if os.path.exists(d): shutil.rmtree(d)
    os.makedirs(d)
    def num(v):
        if v in (None, ''): return None
        try: x = float(re.sub(r'[\s\u00a0\u202f]', '', str(v)).replace(',', '.'))
        except ValueError: return None
        return int(x) if x == int(x) else x
    Z = {}
    for l in open(os.path.join(a, '_immeubles.jsonl'), encoding='utf-8'):
        r = json.loads(l); com = r.get('Commune') or ''; ar = re.match(r'\d+', str(r.get('Arrondissement') or ''))
        if not com: continue
        z, nom = ('paris-%02d' % int(ar.group()), 'Paris %s' % r['Arrondissement']) if com == 'Paris' and ar else (slug(com), com)
        T = Z.setdefault(z, {'nom': nom, 'dico': {k: [] for k, _ in RC_TXT}, 'ix': {k: {} for k, _ in RC_TXT}, 'lignes': []})
        sp = [num(x) for x in str(r.get('Surface de plancher estimée (m²)') or '').split('à')] + [None, None]
        dpe = r.get('DPE, étiquette énergie'); vac = r.get('Suspicion de vacance (sur 5)')
        L = [r['batiment'], (r.get('Adresses du bâtiment') or '').split(' ; ')[0] or None, r.get('Parcelle cadastrale') or None, num(r.get('Année de construction')), num(r.get('Hauteur maximale (m)')),
             num(r.get('Niveaux')), num(r.get('Emprise au sol (m²)')), sp[0], sp[1] if sp[1] is not None else sp[0], dpe if dpe in list('ABCDEFG') else None, vac if isinstance(vac, (int, float)) else None, r.get('lon'), r.get('lat')]
        for k, lib in RC_TXT:
            v = r.get(lib)
            if v in (None, ''): L.append(None); continue
            ix = T['ix'][k]
            if v not in ix: ix[v] = len(T['dico'][k]); T['dico'][k].append(v)
            L.append(ix[v])
        T['lignes'].append(L)
    I = {}
    for z, T in sorted(Z.items()):
        json.dump({'zone': T['nom'], 'champs': RC_CH, 'dico': T['dico'], 'lignes': T['lignes']}, open(os.path.join(d, z + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
        I[z] = [T['nom'], len(T['lignes'])]
    json.dump(I, open(os.path.join(d, 'index.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print('recherche par critères : %d zones, la plus lourde %.0f ko' % (len(I), max(os.path.getsize(os.path.join(d, z + '.json')) for z in I) / 1e3), flush=True)

def export(site, cols):
    """api/immeubles.csv.gz : tous les bâtiments de l'accès par voie (immeubles adressés et autres bâtiments de leurs parcelles),
    une ligne par bâtiment, mêmes colonnes que les fichiers par voie. Pour les analyses d'ensemble (tableur, pandas, DuckDB, QGIS).
    « batiment » est le rang du bâtiment dans la carte du jour : il change d'une semaine à l'autre ; joindre par parcelle ou par coordonnées."""
    import csv, gzip
    a = os.path.join(site, 'api'); t = os.path.join(a, '_immeubles.jsonl'); n = 0
    with gzip.open(os.path.join(a, 'immeubles.csv.gz'), 'wt', encoding='utf-8', newline='', compresslevel=9) as g:
        w = csv.DictWriter(g, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for l in open(t, encoding='utf-8'): w.writerow(json.loads(l)); n += 1
    os.remove(t)
    print('export complet : %d bâtiments, %d colonnes, %.1f Mo' % (n, len(cols), os.path.getsize(os.path.join(a, 'immeubles.csv.gz')) / 1e6), flush=True)

def lots(site, taille=500000):
    """Regroupe api/voies/<commune>--<voie>.json en api/lots/<commune>-<n>.json (paquets d'environ `taille` octets par commune).
    voies.json devient une liste de [voie, identifiant, commune, paquet] ; le paquet contient {"voies": {identifiant: fichier de la voie}}."""
    import shutil
    a = os.path.join(site, 'api'); dv, dl = os.path.join(a, 'voies'), os.path.join(a, 'lots')
    I = json.load(open(os.path.join(a, 'voies.json')))
    if os.path.exists(dl): shutil.rmtree(dl)
    os.makedirs(dl)
    par = {}
    for v in I['voies']: par.setdefault(v[2], []).append(v)
    out, n = [], 0
    def ecrire(nom, P):
        D = dict(P[0][1], voies={})
        for k in ('voie', 'numeros', 'champs', 'batiments', 'parcelles', 'calculs'): D.pop(k, None)
        for sg, V in P:
            for k in ('commune', 'carte', 'sources', 'licence'): V.pop(k, None)
            D['voies'][sg] = V
        json.dump(D, open(os.path.join(dl, nom + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    for com, L in par.items():
        k, P, t = 1, [], 0
        for v in sorted(L, key=lambda x: x[1]):
            f = os.path.join(dv, v[1] + '.json'); sz = os.path.getsize(f)
            if P and t + sz > taille: ecrire('%s-%d' % (slug(com), k), P); n += 1; k, P, t = k + 1, [], 0
            P.append((v[1], json.load(open(f)))); t += sz; out.append(v[:3] + ['%s-%d' % (slug(com), k)])
        if P: ecrire('%s-%d' % (slug(com), k), P); n += 1
    I['voies'] = out
    json.dump(I, open(os.path.join(a, 'voies.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    shutil.rmtree(dv)
    print('%s : %d voies regroupées en %d paquets' % (site, len(out), n), flush=True)

LLMS = """# Paris-graphie (Bouchaud Architectes)

Outil conçu et édité par Bouchaud Architectes (Paris). Présentation : https://www.bouchaudarchitectes.com/hors-piste/paris-graphie
Contact (anomalie, réclamation, question) : h.bokobza@bouchaudarchitectes.com
API : https://paris-graphie-api.hub-bokobza.workers.dev/ · Code source : https://github.com/hubbokobza-lab/paris-graphie

> Carte des immeubles de Paris et de la Métropole du Grand Paris (130 communes) : âge, hauteur, niveaux, surface de plancher estimée, usages, DPE, patrimoine, PLU, autorisations d'urbanisme, sous-sol. Données ouvertes (Apur, Ville de Paris, BDNB, ADEME, IGN...), mises à jour chaque semaine. Données du {D}.

## Quatre cartes, mêmes indicateurs

- Paris (20 arrondissements) : {B}
- Hauts-de-Seine et Argenteuil : {B}92/
- Seine-Saint-Denis : {B}93/
- Val-de-Marne et 6 communes de l'Essonne : {B}94/
Liste des cartes, communes et codes postaux : {B}gp.json (routage : code INSEE ou code postal vers la carte).
Sur les quatre cartes, chaque immeuble porte aussi son contexte : loyers de référence de l'encadrement (Paris, Plaine Commune, Est Ensemble), loyer d'annonce estimé et fiscalité locale de la commune, valeur et rendement estimés (immeubles d'habitation), consommation réelle d'énergie à l'adresse, gisement solaire des toitures, sols pollués et installations classées à proximité, bruit des grandes infrastructures, revenus du carreau Insee de 200 m, projets de transport et d'aménagement, procédures collectives des propriétaires (BODACC). Les loyers, valeurs et rendements sont des estimations, à présenter comme telles.
Hors de Paris, certaines couches propres à la Ville de Paris n'existent pas (PLU bioclimatique chiffré, Commission du Vieux Paris, registre détaillé des permis : Sitadel à la place).

## API (recommandé)

- {B} est la carte. L'API se trouve à https://paris-graphie-api.hub-bokobza.workers.dev/ :
  /adresse?q=40 rue Laffitte (un immeuble, avec métro et RER à pied), /adresses?q=a|b|c (10 au plus), /voie?nom=rue Laffitte, /sources,
  /recherche?commune=Paris 9e&annee_max=1900&surface_min=3000&usage=tertiaire (immeubles d'un arrondissement ou d'une commune répondant à des critères),
  /bilan?adresse=40 rue Laffitte&prix_achat_m2=12000 (bilan calculé de chaque scénario de travaux et conseil du solveur ; le prix d'achat est à fournir).
  Hors Paris, écrire la commune après une virgule : /adresse?q=24 rue de Paris, Montreuil. Une adresse hors des 131 communes répond « hors périmètre » (HTTP 404).
  Chaque réponse porte « indicateurs » (libellés de la carte) et « valeurs » (les mêmes en nombres, à clés stables). 120 requêtes par minute et par adresse IP.
- Serveur MCP pour assistants IA : https://paris-graphie-api.hub-bokobza.workers.dev/mcp (HTTP, outils immeuble_paris, immeubles_paris, voie_paris_graphie, recherche_paris_graphie, fiche_paris_graphie, bilan_paris_graphie, sources_paris_graphie).
  fiche_paris_graphie rend le lien vers la fiche complète d'un immeuble, déjà réglée ; bilan_paris_graphie rend le bilan calculé (coût, rendement, taux de rendement interne, retour, loyer d'équilibre, carbone, alertes) et le conseil du solveur.

## Interroger une adresse sans navigateur (fichiers statiques)

0. Export complet, une ligne par bâtiment (CSV compressé, mêmes colonnes que les fichiers par voie) : {B}api/immeubles.csv.gz
   Grand Paris : {B}92/api/immeubles.csv.gz, {B}93/api/immeubles.csv.gz, {B}94/api/immeubles.csv.gz
1. Index des voies de Paris ({N} voies) : {B}api/voies.json, liste de [nom de la voie, identifiant].
2. Fichier d'une voie : {B}api/voies/<identifiant>.json, par exemple {B}api/voies/rue-de-rivoli.json
   L'identifiant est le nom de la voie en minuscules, sans accents, mots séparés par des tirets.
   Grand Paris : {B}92/api/voies.json, {B}93/api/voies.json, {B}94/api/voies.json, liste de [nom de la voie, identifiant, commune, paquet].
   Les voies y sont regroupées par commune dans des paquets : {B}93/api/lots/<paquet>.json, dont "voies" associe chaque identifiant
   (« commune--voie », par exemple montreuil--rue-de-paris) au contenu décrit ci-dessous.
3. Dans ce fichier, "numeros" associe chaque numéro (ex. "12", "12 bis") à un identifiant de bâtiment ; "batiments" donne pour chaque bâtiment la liste des valeurs, dans l'ordre des noms de "champs".

## Interroger une liste d'adresses avec un navigateur

- Ouvrir {B}?adresses=12 rue de Rivoli|3 boulevard Haussmann|24 rue de Paris, Montreuil (adresses séparées par |, Paris et Grand Paris mêlés) : le tableau s'affiche et s'exporte en CSV.
- Ou, dans la page : await window.parisGraphie.analyse(["12 rue de Rivoli", "3 boulevard Haussmann"]) renvoie un tableau d'objets.
- Un bâtiment précis : {B}?b=<longitude>,<latitude>

## Fiche complète d'un immeuble

- {B}?b=<longitude>,<latitude>&fiche=1 ouvre la fiche de la parcelle : tableau de bord de la décision, comparaison de scénarios (rafraîchir, réhabiliter lourdement,
  démolir et reconstruire, conversion en logements ou en bureaux), bilan de l'opération avec emprunt, chiffrage des travaux par couches, planning, dégagements,
  estimation thermique, alertes réglementaires citées par leur article. Ordres de grandeur pour décider de lancer une étude, pas pour la remplacer.
- La fiche n'est pas indexée par les moteurs de recherche et n'affiche aucun prix de vente dans une page indexable.

## Langues

- Interface en français ; en anglais avec le bouton EN ou {B}?lang=en. Les données, les noms de sources et la fiche complète restent en français.

## Téléchargements et extensions

- Export pour QGIS et autres logiciels de cartographie (GeoPackage, contours et attributs de chaque bâtiment) et export CSV, une version par semaine :
  https://github.com/hubbokobza-lab/paris-graphie/releases/latest (paris-graphie-75.gpkg.zip, -92, -93, -94).
- Extensions pour ArchiCAD, Revit et Blender (volumes, terrain et cadastre autour d'une adresse) : dossiers archicad/, revit/ et blender/ du dépôt de code.
- Serveur MCP inscrit au registre officiel sous le nom io.github.hubbokobza-lab/paris-graphie.

## Pages par territoire

- Une page par arrondissement de Paris : {B}paris-1er/ … {B}paris-20e/
- Une page par commune du Grand Paris : {B}92/<commune>/, {B}93/<commune>/, {B}94/<commune>/ (nom en minuscules, sans accents, mots séparés par des tirets ; par exemple {B}93/montreuil/). Liste : {B}sitemap.xml
- Dans la carte : servitudes d'utilité publique (Géoportail de l'urbanisme), synthèses par arrondissement, commune, quartier et IRIS de l'Insee.

## Sources

Toutes les sources (producteur, jeu de données, date d'extraction, lien) : {B}api/sources.json

## Précautions

- La surface de plancher est une estimation (emprise × niveaux, moins 20 à 40 %), pas une donnée cadastrale.
- Les rattachements adresse / bâtiment et dossier / bâtiment sont approximatifs. Vérifier sur les sources citées dans la carte.
"""

if __name__ == '__main__':
    if sys.argv[1] == 'lots': [lots(d) for d in sys.argv[2:]]; sys.exit()     # step_api.py lots site/92 site/93 site/94 (regroupement seul)
    run(sys.argv[1], *sys.argv[2:3])     # carte du Grand Paris : step_api.py site/93 https://paris-graphie.bouchaudarchitectes.com/93/
