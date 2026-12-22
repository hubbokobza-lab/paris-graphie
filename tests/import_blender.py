"""Tests de l'add-on Blender sans réseau ni Blender : lecture des fichiers du site, géométrie, indicateurs, adresse, messages d'erreur, et parité avec
l'import ArchiCAD dont ces fonctions viennent. python tests/import_blender.py"""
import gzip, io, json, math, os, random, re, struct, sys, tempfile, urllib.error, urllib.parse
ICI = os.path.dirname(os.path.abspath(__file__))
for p in ('blender/paris_graphie', 'blender', 'archicad', 'pipeline'): sys.path.insert(0, os.path.join(ICI, '..', p))
import numpy as np
import donnees as D, construire, core, paris_graphie_archicad as AC

n = ko = 0
def ok(c, nom):
    global n, ko
    n += 1
    if not c: ko += 1; print('ÉCHEC', nom)
def refuse(f, *mots):
    try: f()
    except D.Erreur as e: ok(all(m in str(e) for m in mots), 'message « %s », attendu : %s' % (e, mots)); return
    ok(False, 'erreur attendue : %s' % (mots,))
proche = lambda a, b, e: all(abs(x - y) <= e for x, y in zip(a, b))
rnd = random.Random(1)

# ---- parité avec l'import ArchiCAD
for _ in range(200):
    lon, lat = rnd.uniform(2.14, 2.62), rnd.uniform(48.64, 49.02); p = D.l93(lon, lat)
    ok(p == AC.l93(lon, lat) and D.wgs(*p) == AC.wgs(*p) and proche(D.wgs(*p), (lon, lat), 1e-9), 'projection')
    r = [(rnd.uniform(0, 50), rnd.uniform(0, 50)) for _ in range(6)]; ok(abs(D.area(r) + AC.area(r)) < 1e-9 and D.inside((25, 25), r) == AC.inside((25, 25), r), 'aire, inclusion')
ok(proche(D.l93(2.314185, 48.847803), (649671.32, 6861080.67), .05), 'Lambert 93 du 3 rue Duroc (valeur du géocodeur de l\'IGN)')
C = lambda x, y, c: [(x, y), (x + c, y), (x + c, y + c), (x, y + c)]
BAT = [C(0, 0, 40), C(5, 5, 10)[::-1], C(7, 7, 2), C(60, 0, 10)]         # une cour, un édicule dans la cour, une seconde partie séparée
tri = lambda P: [(sorted(o), [sorted(h) for h in hs]) for o, hs in P]; ok(tri(D.parts_local(BAT)) == tri(AC.parts_local(BAT)), 'parties et cours')          # mêmes anneaux ; leur sens diffère (voir donnees.py); ok(abs(D.emprise(BAT) - (1600 - 100 + 4 + 100)) < 1e-9, 'emprise')
o, h = D.parts_local(BAT)[0]; ok(D.area(o) > 0 > D.area(h[0]), 'sens des anneaux')
ok(D.distance((10, 10.5), BAT[:2]) > 0 == D.distance((2, 2), BAT[:2]) and abs(D.distance((-3, 20), BAT) - 3) < 1e-9, 'distance à un bâtiment, cour exclue')
for P in (D.parts_local(BAT[:2]), [(C(0, 0, 10), [])]): q = D.point_interieur(*P[0]); ok(D.inside(q, P[0][0]) and not any(D.inside(q, t) for t in P[0][1]), 'point intérieur')
ok(D.clean([(0, 0), (0, .01), (5, 0), (5, 5), (0, 0)]) == [(0, 0), (5, 0), (5, 5)] and D.clean([(0, 0), (1, 0), (2, 0)]) is None, 'nettoyage')
ok(all(math.dist(a, b) <= 5 + 1e-9 for r in [D.decouper(C(0, 0, 13), 5)] for a, b in zip(r, r[1:] + r[:1])), 'découpage des contours')

# ---- carte d'essai, écrite avec l'encodage de la chaîne (pipeline/core.py) puis relue
LON0, LAT0, Q = 2.2255, 48.8162, 5e-6; KX, KY = Q * 111320 * math.cos(math.radians(LAT0)), Q * D.KY; X, Y = 13000, 6200          # vers le 7e arrondissement
def data(B):
    """B : [(anneaux en pas de grille, {flux: valeur})] -> data.json décompressé."""
    F = {k: [] for k in ('nr', 'rl', 'ab', 'dl')}; T = dict(nr='B', rl='H', ab='H', dl='h', an_const='H', an_rehab='H', an_surel='H', h_med='H', h_max='H', per='B', arr='B', zz='I', bn='B', bu='B', bd='B', bg='B', ty='B')
    for k in list(T)[4:]: F[k] = [b[1].get(k, 0) for b in B]
    for R, _ in B:
        F['nr'].append(len(R))
        for r in R: F['rl'].append(len(r)); F['ab'] += r[0]; F['dl'] += [v for a, b in zip(r, r[1:]) for v in (b[0] - a[0], b[1] - a[1])]
    L = []; corps = b''
    for k, t in T.items(): a = np.array(F[k], core.DT[t]); c, raw = core.encode(a, t); L.append([k, t, len(a)] + ([c] if c else [])); corps += raw
    h = json.dumps({'n': len(B), 'lon0': LON0, 'lat0': LAT0, 'q': Q, 'streams': L}).encode(); return struct.pack('<I', len(h)) + h + corps
g = lambda x, y, c, d=None: [(X + x, Y + y), (X + x + c, Y + y), (X + x + c, Y + y + (d or c)), (X + x, Y + y + (d or c))]
DUROC = dict(h_med=240, h_max=296, bn=8, per=7, arr=7, bu=3, bd=6, bg=6, ty=3); COUR = g(20, 20, 20)[::-1]
B = [([g(0, 0, 60), COUR], DUROC), ([g(100, 0, 30)], dict(h_med=100, h_max=90, an_const=1900, arr=7)), ([g(0, 100, 30)], dict(arr=7)), ([g(5000, 0, 30)], dict(h_med=100, arr=7)),
     ([g(-400, 300, 1000, 30)], dict(h_med=50, bn=1, an_const=1987, arr=7))]          # le dernier : long, premier sommet loin de l'adresse
brut = data(B); K = D.Carte('75', '', brut, {'apur': '2026-12-15'})
ok(all(proche(p, (a * KX, b * KY), 1e-6) for i, (R, _) in enumerate(B) for r, s in zip(K.anneaux(i), R) for p, (a, b) in zip(r, s)), 'contours relus'); ok([K.s('h_med', i) for i in range(5)] == [240, 100, 0, 100, 50], 'flux relus')
refuse(lambda: D.Carte('75', '', brut + b'x'), 'illisibles')
LON, LAT = LON0 + (X + 50) * Q, LAT0 + (Y + 10) * Q
ok([b for _, b, _ in K.proches(LON, LAT, 60)] == [0, 1, 2] and 4 in [b for _, b, _ in K.proches(LON, LAT, 170)], 'bâtiments du rayon')

# ---- indicateurs : mêmes calculs que la fiche ; une valeur inconnue est absente
V, S = D.indicateurs(K, 0, K.anneaux(0), {'a': {'0': ['3 Rue Duroc', '5 Rue Duroc']}, 'c': {'0': [['75107000BI0018', 1678]]}, 'n': {'0': ['bdnb-x']}}); e = (3600 - 400) * KX * KY
ok(V['emprise_au_sol_m2'] == round(e) and V['niveaux'] == 8 and V['surface_plancher_min_m2'] == D.arr(D.arr(e * 8) * .06) * 10 and V['hauteur_mediane_m'] == 24 and V['hauteur_maximale_m'] == 29.6, 'emprise, niveaux, surface, hauteurs')
ok(V['dpe_energie'] == 'F' and V['usage'] == 'Tertiaire' and V['periode_construction'] == '1968–1975' and V['commune'] == 'Paris 7e' and V['parcelle'] == '75107000BI0018' and V['contenance_parcelle_m2'] == 1678, 'libellés')
ok('annee_construction' not in V and set(V) == set(S) and 'BDNB' in S['niveaux'] and '15/12/2026' in S['hauteur_mediane_m'], 'année inconnue absente, une source par valeur')
V, S = D.indicateurs(K, 1, K.anneaux(1), {}); ok(V['annee_construction'] == 1900 and V['annee_approchee'] and V['niveaux'] == 3 and 'Estimation' in S['niveaux'], 'année ronde, niveaux estimés')
V, _ = D.indicateurs(K, 2, K.anneaux(2), {}); ok(not {'niveaux', 'hauteur_mediane_m', 'surface_plancher_min_m2'} & set(V), 'sans hauteur : ni niveaux ni surface inventés'); ok(set(V) <= set(D.CHAMPS), 'libellé de chaque champ')

# ---- import complet sur un faux réseau
GP = {'cartes': {'75': {'nom': 'Paris', 'dossier': ''}}, 'contours': {'75': [[[2.2, 48.8], [2.5, 48.8], [2.5, 48.9], [2.2, 48.9]]]}, 'routage': {'par_insee': {'75107': '75'}, 'par_code_postal': {'75007': '75'}, 'codes_postaux_ambigus': {}}}
def adr(nom, rue, ville, cp, insee, typ='housenumber'): return {'geometry': {'coordinates': [LON, LAT]}, 'properties': {'label': '%s %s %s' % (nom, cp, ville), 'name': nom, 'street': rue, 'city': ville, 'postcode': cp, 'citycode': insee, 'type': typ, 'score': .95}}
DUR, LYO = adr('3 Rue Duroc', 'Rue Duroc', 'Paris', '75007', '75107'), adr('10 Rue de la République', 'Rue de la République', 'Lyon', '69001', '69381')
VOIE, VILLE = adr('Rue Duroc', None, 'Paris', '75007', '75107', 'street'), adr('Paris', None, 'Paris', '75007', '75107', 'municipality')
cx, cy = D.l93(LON, LAT)
class Reponse(io.BytesIO):
    def __init__(self, b, tag=None): super().__init__(b); self.headers = {'Content-Length': str(len(b)), 'ETag': tag}
class Faux:
    """Services en ligne imités. panne : {morceau d'adresse: exception ou octets}."""
    def __init__(self, F=(DUR,), **panne): self.F, self.panne, self.vus = F, panne, []
    def __call__(self, url, entetes, timeout):
        self.vus.append((url, dict(entetes))); q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        for m, e in self.panne.items():
            if m in url.replace('.', '_'):
                if isinstance(e, Exception): raise e
                return Reponse(e)
        if 'geocodage' in url: return Reponse(json.dumps({'features': [] if q.get('type') else list(self.F)}).encode())
        if '/wfs/' in url: return Reponse(json.dumps({'features': [{'properties': {'idu': '75107000BI0018', 'section': 'BI', 'numero': '0018', 'contenance': 1678}, 'geometry': {'type': 'MultiPolygon', 'coordinates': [[[(x + cx, y + cy) for x, y in C(-30, -30, 60)]]]}},
                                                                  {'properties': {}, 'geometry': {'type': 'Polygon', 'coordinates': [[(x + cx, y + cy) for x, y in C(900, 900, 5)]]}}]}).encode())
        if '/wms' in url:           # plan incliné : l'altitude monte vers l'est et vers le nord
            w, h = int(q['WIDTH']), int(q['HEIGHT']); a, b, c, d = map(float, q['BBOX'].split(',')); p = (c - a) / w
            return Reponse(np.array([[36 + .02 * (a + p * (i + .5) - cx) + .04 * (d - p * (j + .5) - cy) for i in range(w)] for j in range(h)], '<f4').tobytes())
        nom = url[len(D.SITE):]
        if entetes.get('If-None-Match') == 'v1' and nom == 'data.json': raise urllib.error.HTTPError(url, 304, 'inchangé', {}, None)
        if nom == 'mnt.json': h = json.dumps({'x0': 0, 'y0': 0, 'r': 100, 'nx': 200, 'ny': 200}).encode(); return Reponse(struct.pack('<I', len(h)) + h + np.full(40000, 400, '<u2').tobytes())
        f = {'gp.json': GP, 'sources.json': {'apur': '2026-12-15'}, 'arr_07.json': {'a': {'0': ['3 Rue Duroc']}}}.get(nom)
        return Reponse(gzip.compress(brut if nom == 'data.json' else json.dumps(f).encode()), 'v1')
with tempfile.TemporaryDirectory() as tmp:
    faux = Faux(); etapes = []; x = D.contexte('3 rue Duroc, Paris', 60, D.Reseau(tmp, lambda m, p: etapes.append(p), ouvrir=faux)); ox, oy, oz = x['origine']
    ok((ox, oy, oz) == (D.arr(cx), D.arr(cy), 36) and len(x['batiments']) == 3 and len(x['parcelles']) == 1 and [b['a_l_adresse'] for b in x['batiments']] == [True, False, False], 'contexte : origine, bâtiments, parcelle, bâtiment de l\'adresse')
    b = x['batiments'][0]; px, py = b['parties'][0][0][0]; lon, lat = D.wgs(px + ox, py + oy); ok(any(proche((lon, lat), (LON0 + u * Q, LAT0 + v * Q), 1e-9) for u, v in B[0][0][0]), 'contour replacé en Lambert 93')
    e = max(p[0] for p in x['batiments'][1]['parties'][0][0]), max(p[1] for p in x['batiments'][2]['parties'][0][0]); ok(e[0] > max(p[0] for p in b['parties'][0][0]) and e[1] > max(p[1] for p in b['parties'][0][0]), 'est vers +X, nord vers +Y')
    T = x['terrain']; ok(T['Z'][0][-1] > T['Z'][0][0] and T['Z'][-1][0] > T['Z'][0][0] and all(abs(T['Z'][j][i] + oz - (36 + .02 * (T['xs'][i] + ox - cx) + .04 * (T['ys'][j] + oy - cy))) < 1e-3 for j in range(len(T['ys'])) for i in range(len(T['xs']))), 'terrain dans le bon sens')
    m = b['parties'][0][0]; mx, my = sum(p[0] for p in m) / 4, sum(p[1] for p in m) / 4; ok(abs(b['base'] + oz - (36 + .02 * (mx + ox - cx) + .04 * (my + oy - cy))) < .05 and abs(b['indicateurs']['altitude_sol_ngf_m'] - b['base'] - oz) < .01, 'pied du bâtiment au sol')
    ok(any('sans hauteur' in a for a in x['avertissements']) and etapes == sorted(etapes) and etapes[-1] == 1, 'avertissement de hauteur, avancement croissant')
    y = D.contexte('3 rue Duroc, Paris', 60, D.Reseau(tmp, ouvrir=faux), origine=(ox - 100, oy + 50, 30)); ok(abs(y['batiments'][0]['base'] - b['base'] - 6) < 1e-6 and proche(y['centre'], (x['centre'][0] + 100, x['centre'][1] - 50), 1e-6), 'origine reprise')
    ok(any('If-None-Match' in h for u, h in faux.vus) and y['batiments'][0]['indicateurs'] == b['indicateurs'], 'copie locale réutilisée (304)')
R = lambda **k: D.Reseau(ouvrir=Faux(**k)); go = lambda q, **k: (lambda: D.contexte(q, 60, R(**k)))
coupe = urllib.error.URLError('réseau coupé'); err = lambda c: urllib.error.HTTPError('', c, '', {}, None)
refuse(go('3 rue Duroc, Paris', geocodage=coupe), 'connexion impossible', 'réseau'); refuse(go('3 rue Duroc, Paris', data_json=TimeoutError('délai dépassé')), 'connexion impossible'); refuse(go('3 rue Duroc, Paris', data_json=err(503)), '503', 'Réessayez')
refuse(go('zzz', F=()), 'introuvable', 'zzz'); refuse(go('3 rue Durok, Paris'), 'introuvable', '« 3 Rue Duroc 75007 Paris »'); refuse(go('10 rue de la République, Lyon', F=(LYO,)), 'hors du périmètre', 'Lyon'); refuse(go('Paris', F=(VILLE,)), 'commune'); refuse(go(' '), 'Saisissez')
x = go('300 rue Duroc, Paris', F=(VOIE,))(); ok('Numéro non trouvé' in x['avertissements'][0] and not any(b['a_l_adresse'] for b in x['batiments']), 'numéro inconnu signalé')
x = go('3 rue Duroc, Paris', wfs=coupe)(); ok(len(x['batiments']) == 3 and not x['parcelles'] and any('Parcelles non importées' in a for a in x['avertissements']), 'cadastre en panne : le reste est importé')
for p in (coupe, b'<xml>'): x = go('3 rue Duroc, Paris', wms_r=p, **{'wms-r': p})(); ok(x['origine'][2] == 40 and any('moins précis' in a for a in x['avertissements']) and 'Paris-graphie' in x['terrain']['source'], 'IGN en panne : relief de la carte')
try: D.contexte('3 rue Duroc, Paris', 60, D.Reseau(annule=lambda: True, ouvrir=Faux())); ok(False, 'annulation')
except D.Annule: ok(True, '')

# ---- paquet à installer
with open(os.path.join(ICI, '..', 'blender', 'paris_graphie', 'blender_manifest.toml'), encoding='utf-8') as f: ok(re.search(r'^version = "(.+)"', f.read(), re.M).group(1) == D.VERSION, 'version du manifeste et de donnees.py')
ok(construire.a_jour(), 'zip à jour (python3 blender/construire.py)')
print('%d/%d contrôles de l\'import Blender' % (n - ko, n)); sys.exit(1 if ko else 0)
