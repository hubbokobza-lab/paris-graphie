"""Télécharge les sources brutes de la Métropole hors Paris dans sources/ (Paris reste produit par la chaîne existante).
Usage : python -I scripts/sources.py <dossier Grand-Paris> [groupe ...]
  groupes : dep (BAN, cadastre, DVF, BDNB, Sitadel par département), apur, sirene, pm, osm   (défaut : tous)
            hebdo : dep sans la BDNB, pour la mise à jour hebdomadaire du robot (avec sirene et pm)
Reprise : un fichier déjà présent et assez gros n'est pas retéléchargé. Journal : sources/journal.txt.
Dépendances : duckdb (pour Sirene), sinon bibliothèque standard + curl."""
import datetime, glob, json, os, re, subprocess, sys, time, urllib.parse, urllib.request, zipfile

GP = os.path.abspath(sys.argv[1])
SRC = os.path.join(GP, 'sources')
UA = 'paris-graphie-pipeline'
DEPS = ['92', '93', '94', '91', '95']           # 91 et 95 : seules 7 communes servent (voir index/cartes.json)
MGP = json.load(open(os.path.join(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index'), 'cartes.json')))
INSEE_MGP = sorted(i for c in MGP.values() for i in c['communes'])
INSEE_HORS_PARIS = [i for i in INSEE_MGP if not i.startswith('75')]
SITADEL = {'8b35affb-55fc-4c1f-915b-7750f974446a': 'logements', 'f8f0700f-806c-40a7-83b1-f21cf507e7c4': 'locaux'}


def log(*a):
    s = '%s %s' % (time.strftime('%H:%M:%S'), ' '.join(str(x) for x in a))
    print(s, flush=True)
    open(os.path.join(SRC, 'journal.txt'), 'a').write(s + '\n')


def get_json(url, data=None):
    h = {'User-Agent': UA}
    if data: h['Content-Type'] = 'application/x-www-form-urlencoded'
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=300))
        except Exception as e:
            err = e; time.sleep(10 * (i + 1))
    raise RuntimeError('%s : %s' % (url[:120], err))


def curl(url, dest, min_size=1000):
    if os.path.exists(dest) and os.path.getsize(dest) >= min_size:
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + '.part'
    for i in range(5):
        r = subprocess.run(['curl', '-sSL', '--fail', '-m', '3600', '-A', UA, '-o', tmp, url], capture_output=True, text=True)
        if r.returncode == 0 and os.path.getsize(tmp) >= min_size:
            os.replace(tmp, dest); log('  ok', os.path.relpath(dest, SRC), '%.1f Mo' % (os.path.getsize(dest) / 1e6)); return dest
        log('  échec', url[:120], r.stderr.strip()[:120]); time.sleep(20 * (i + 1))
    if os.path.exists(tmp): os.remove(tmp)
    raise RuntimeError('téléchargement impossible : ' + url)


def head_ok(url):
    r = subprocess.run(['curl', '-sIL', '-m', '20', '-A', UA, '-o', '/dev/null', '-w', '%{http_code}', url], capture_output=True, text=True)
    return r.stdout.strip() == '200'


def bdnb_millesime():
    s3 = 'https://open-data.s3.fr-par.scw.cloud/bdnb_millesime_{m}/millesime_{m}_dep92/open_data_millesime_{m}_dep92_csv_metadata.yml'
    y0 = datetime.date.today().year
    for y in (y0, y0 - 1):
        for mo in range(12, 0, -1):
            for l in 'dcba':
                m = '%d-%02d-%s' % (y, mo, l)
                if head_ok(s3.format(m=m)): return m
    raise RuntimeError('BDNB : aucun millésime trouvé')


# ---------------------------------------------------------------- par département
def g_dep(leger=False):
    """leger : seulement ce que lisent les étapes hebdomadaires de la chaîne (BAN, cadastre, DVF, Sitadel), sans la BDNB (1 Go)."""
    mil = None if leger else bdnb_millesime(); log('BDNB millésime', mil)
    y0 = datetime.date.today().year
    for d in DEPS:
        log('département', d)
        D = os.path.join(SRC, d)
        curl('https://adresse.data.gouv.fr/data/ban/adresses/latest/csv-bal/adresses-%s.csv.gz' % d, os.path.join(D, 'ban_adresses-%s.csv.gz' % d), 1_000_000)
        for t in ('parcelles', 'batiments'):
            curl('https://cadastre.data.gouv.fr/data/etalab-cadastre/latest/geojson/departements/%s/cadastre-%s-%s.json.gz' % (d, d, t),
                 os.path.join(D, 'cadastre-%s-%s.json.gz' % (d, t)), 1_000_000)
        for y in range(y0 - 6, y0 + 1):
            u = 'https://files.data.gouv.fr/geo-dvf/latest/csv/%d/departements/%s.csv.gz' % (y, d)
            if head_ok(u): curl(u, os.path.join(D, 'dvf_%d.csv.gz' % y), 100_000)
        if not leger:
            u = ('https://open-data.s3.fr-par.scw.cloud/bdnb_millesime_{m}/millesime_{m}_dep{d}/open_data_millesime_{m}_dep{d}_csv.zip'
                 .format(m=mil, d=d))
            curl(u, os.path.join(D, 'bdnb_%s_dep%s.zip' % (mil, d)), 20_000_000)
        for rid, nom in SITADEL.items():
            u = ('https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/%s/csv?DEP_CODE=eq:%s&withColumnName=true'
                 % (rid, d))
            curl(u, os.path.join(D, 'sitadel_%s.csv' % nom), 20_000)


# ---------------------------------------------------------------- Apur (GeoJSON WGS84, pages)
def apur(service, out, where='1=1', fields='*', page=2000, extra=''):
    dest = os.path.join(SRC, 'apur', out)
    if os.path.exists(dest): return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    b = 'https://carto2.apur.org/apur/rest/services/OPENDATA/%s/MapServer/0/query' % service
    w = urllib.parse.quote(where)
    n = get_json(b + '?where=%s&returnCountOnly=true&f=json' % w)['count']
    tmp = dest + '.part'
    with open(tmp, 'w') as f:
        f.write('{"type":"FeatureCollection","name":"%s","features":[\n' % service)
        off = k = 0
        while off < n:
            q = '?where=%s&outFields=%s&outSR=4326&orderByFields=OBJECTID&resultOffset=%d&resultRecordCount=%d%s&f=geojson' % (w, fields, off, page, extra)
            fs = get_json(b + q).get('features', [])
            if not fs: break
            for x in fs:
                f.write((',\n' if k else '') + json.dumps(x, ensure_ascii=False, separators=(',', ':'))); k += 1
            off += len(fs)
            if off % 50000 < page: log('  Apur', service, off, '/', n)
        f.write('\n]}\n')
    if k < n * 0.99: raise RuntimeError('Apur %s incomplet : %d / %d' % (service, k, n))
    os.replace(tmp, dest); log('  ok apur/%s : %d entités, %.0f Mo' % (out, k, os.path.getsize(dest) / 1e6))


def g_apur():
    apur('EMPRISE_BATIE_PETITE_COURONNE', 'emprise_batie_petite_couronne.geojson', page=3000, extra='&geometryPrecision=7')
    apur('BESOIN_THEORIQUE_CHAUFFAGE_ET_TYPOLOGIE_AU_BATI', 'typologie_bati_hors_paris.geojson',
         where='N_SQ_EB<750000000 OR N_SQ_EB>=760000000', fields='OBJECTID,N_SQ_EB,Typologie_apur,C_CAINSEE,NB_NIV,C_PERCONST_APUR',
         extra='&geometryPrecision=6&maxAllowableOffset=0.00003')
    apur('PATRIMOINE_IMMEUBLE_PROTEGE', 'patrimoine_immeuble_protege.geojson', page=1000)
    apur('PATRIMOINE_PERIMETRE_PROTECTION', 'patrimoine_perimetre_protection.geojson', page=1000)
    apur('PLAN_EAU', 'plan_eau.geojson', page=1000, extra='&geometryPrecision=6')


# ---------------------------------------------------------------- Sirene (stock national -> communes MGP hors Paris)
def g_sirene():
    import duckdb
    out = os.path.join(SRC, 'commun', 'sirene_etablissements_mgp_hors_paris.parquet')
    if os.path.exists(out): return
    d = get_json('https://www.data.gouv.fr/api/1/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret/')
    r = [x for x in d['resources'] if 'StockEtablissement ' in x['title'] + ' ' and 'Historique' not in x['title']
         and 'Liens' not in x['title'] and x.get('format') == 'parquet']
    tmpdir = os.path.join(SRC, 'commun', '_tmp'); os.makedirs(tmpdir, exist_ok=True)
    p = curl(r[0]['url'], os.path.join(tmpdir, 'StockEtablissement.parquet'), 500_000_000)
    codes = ','.join("'%s'" % i for i in INSEE_HORS_PARIS)
    import shutil, tempfile                      # DuckDB ne peut pas écrire sur un partage SMB (pas de verrous) : on passe par le disque local
    loc = os.path.join(tempfile.mkdtemp(), os.path.basename(out))
    con = duckdb.connect()
    con.execute("copy (select * from '%s' where codeCommuneEtablissement in (%s)) to '%s' (format parquet)" % (p, codes, loc))
    n = con.execute("select count(*) from '%s'" % loc).fetchone()[0]
    shutil.move(loc, out)
    log('  ok commun/%s : %d établissements' % (os.path.basename(out), n))
    os.remove(p)


# ---------------------------------------------------------------- propriétaires personnes morales (zip national -> départements)
def g_pm():
    api = 'https://data.economie.gouv.fr/api/datasets/1.0/fichiers-des-locaux-et-des-parcelles-des-personnes-morales/'
    att = [a for a in get_json(api).get('attachments', []) if 'locaux' in a['title'].lower() and a['title'].lower().endswith('.zip')]
    att.sort(key=lambda a: (re.findall(r'20\d\d', a['title']) or ['0'])[-1])
    a = att[-1]; an = re.findall(r'20\d\d', a['title'])[-1]
    tmpdir = os.path.join(SRC, 'commun', '_tmp')
    p = curl(api + 'attachments/' + a['id'], os.path.join(tmpdir, 'pm_locaux_%s.zip' % an), 50_000_000)
    z = zipfile.ZipFile(p)
    for d in DEPS:
        m = [n for n in z.namelist() if re.search(r'_%s0\.(csv|txt)$' % d, n, re.I)]
        if not m: log('  personnes morales : pas de fichier pour', d); continue
        dest = os.path.join(SRC, d, 'pm_locaux_%s_%s.csv' % (an, d))
        open(dest, 'wb').write(z.read(m[0])); log('  ok', os.path.relpath(dest, SRC))
    os.remove(p)


# ---------------------------------------------------------------- OpenStreetMap (requêtes de la chaîne, emprise MGP)
EP = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.private.coffee/api/interpreter']


def g_osm():
    bb = '%f,%f,%f,%f' % (min(c['bbox'][1] for c in MGP.values()), min(c['bbox'][0] for c in MGP.values()),
                          max(c['bbox'][3] for c in MGP.values()), max(c['bbox'][2] for c in MGP.values()))
    Q = {
        'osm_metro_voies.json': '[out:json][timeout:300];way["railway"="subway"](%(b)s);out tags geom;',
        'osm_tunnels_desaffectes.json': '[out:json][timeout:300];(way["disused:railway"="subway"](%(b)s);way["abandoned:railway"="subway"](%(b)s);way["construction:railway"="subway"](%(b)s);way["railway"~"^(disused|abandoned|construction)$"]["tunnel"](%(b)s);way["railway"~"^(rail|light_rail)$"]["tunnel"="yes"](%(b)s););out tags geom;',
        'osm_stations_fermees.json': '[out:json][timeout:200];(node["station"="subway"]["disused:railway"="station"](%(b)s);node["station"="subway"]["abandoned:railway"="station"](%(b)s);node["railway"="station"]["station"="subway"]["disused"="yes"](%(b)s);node["railway"~"^(disused|abandoned)$"]["station"="subway"](%(b)s);node["disused:railway"="station"]["subway"="yes"](%(b)s););out body;',
        'osm_lieux_de_culte.json': '[out:json][timeout:300];nwr["amenity"="place_of_worship"](%(b)s);out center tags;',
    }
    for name, q in Q.items():
        dest = os.path.join(SRC, 'commun', name)
        if os.path.exists(dest): continue
        q = q % {'b': bb}
        for k in range(8):
            try:
                d = get_json(EP[k % len(EP)], urllib.parse.urlencode({'data': q}).encode())
                json.dump(d, open(dest, 'w')); log('  ok commun/%s : %d éléments' % (name, len(d.get('elements', [])))); break
            except Exception as e:
                log('  Overpass échec', str(e)[:100]); time.sleep(30)


GROUPES = {'dep': g_dep, 'hebdo': lambda: g_dep(True), 'apur': g_apur, 'sirene': g_sirene, 'pm': g_pm, 'osm': g_osm}

if __name__ == '__main__':
    os.makedirs(SRC, exist_ok=True)
    for g in (sys.argv[2:] or [g for g in GROUPES if g != 'hebdo']):
        log('== groupe', g)
        try: GROUPES[g]()
        except Exception as e: log('!! groupe', g, 'en erreur :', e)
    for t in glob.glob(os.path.join(SRC, 'commun', '_tmp')):
        if not os.listdir(t): os.rmdir(t)
    log('== fin')
