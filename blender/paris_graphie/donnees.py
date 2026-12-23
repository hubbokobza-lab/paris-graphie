"""Paris-graphie pour Blender : récupération et lecture des données, sans aucune dépendance à Blender (testable seul, voir tests/import_blender.py).

`contexte(adresse, rayon)` renvoie un dictionnaire de listes et de nombres, en mètres, dans un repère local : x vers l'est et y vers le nord
de la grille Lambert 93, z depuis l'altitude de l'origine. scene.py en fait des objets Blender ; un export IFC ou une autre sortie peut partir
du même dictionnaire. Les étapes suivantes (LiDAR HD, trottoirs, arbres, gabarits) y ajouteront leurs propres clés.

Les fonctions l93, wgs, area, inside, clean, parts_local et la lecture du relief viennent de archicad/paris_graphie_archicad.py. Elles sont recopiées, parce
qu'un add-on doit se suffire à lui-même ; tests/import_blender.py vérifie que les deux versions donnent les mêmes résultats,
au sens des anneaux près : ici une aire positive est bien le sens trigonométrique (les faces doivent regarder dehors), dans la version ArchiCAD c'est l'inverse.
"""
import gzip, json, math, os, re, socket, ssl, struct, unicodedata, urllib.error, urllib.parse, urllib.request
import numpy as np

VERSION = '0.1.0'
UA = {'User-Agent': 'Paris-graphie-Blender/%s (Bouchaud Architectes)' % VERSION}
SITE = 'https://paris-graphie.bouchaudarchitectes.com/'
GEOCODE = 'https://data.geopf.fr/geocodage/search'
WFS = 'https://data.geopf.fr/wfs/ows'
RAYON_MIN, RAYON_MAX = 20, 1000
ALTI = 'https://data.geopf.fr/wms-r/wms'
KY = 110574                 # m par degré de latitude dans le repère de la carte


class Erreur(Exception):
    """Message destiné à l'utilisateur, affiché tel quel."""
class Annule(Exception):
    """Import interrompu par l'utilisateur."""


# ------------------------------------------------------------------ réseau
def _ssl():
    c = ssl.create_default_context()
    try:
        import certifi          # livré avec Blender : le Python de Blender ne trouve pas toujours les certificats du système
        c.load_verify_locations(certifi.where())
    except Exception: pass
    return c

def _ouvrir(url, entetes, timeout): return urllib.request.urlopen(urllib.request.Request(url, headers=dict(UA, **entetes)), timeout=timeout, context=_ssl())

class Reseau:
    """Téléchargements, avec avancement, annulation et copie locale des fichiers du site.

    suivi(message, part) : appelé pendant le travail ; annule() : vrai si l'utilisateur a renoncé. Les fichiers du site sont gardés dans
    `cache` et ne sont retéléchargés que s'ils ont changé (ETag)."""
    def __init__(self, cache=None, suivi=None, annule=None, ouvrir=None):
        self.cache, self.ouvrir = cache, ouvrir or _ouvrir
        self._suivi, self._annule, self.bornes = suivi or (lambda m, p: None), annule or (lambda: False), (0.0, 1.0); self.msg, self.haut = '', 0.0
        if cache: os.makedirs(cache, exist_ok=True)

    def etape(self, msg, a, b): self.msg, self.bornes = msg, (a, b); self.suivi(0)
    def suivi(self, f, detail=''):
        if self._annule(): raise Annule()
        a, b = self.bornes; self.haut = max(self.haut, a + (b - a) * min(1.0, max(0.0, f))); self._suivi(self.msg + detail, self.haut)          # l'avancement ne recule jamais

    def lire(self, url, quoi, entetes=None, timeout=30):
        """(octets, ETag) ; (None, None) si le serveur répond « inchangé » (304)."""
        self.suivi(0)
        try:
            with self.ouvrir(url, entetes or {}, timeout) as r:
                tot = int(r.headers.get('Content-Length') or 0); L = []; n = 0
                while True:
                    b = r.read(1 << 17)
                    if not b: break
                    L.append(b); n += len(b)
                    self.suivi(n / tot if tot else 0, ' (%.1f Mo)' % (n / 1e6) if n > 5e5 else '')
                if tot and n < tot: raise Erreur('Téléchargement interrompu (%s). Vérifiez la connexion puis relancez l\'import.' % quoi)
                return b''.join(L), r.headers.get('ETag')
        except urllib.error.HTTPError as e:
            if e.code == 304: return None, None
            if e.code == 404: raise Absent('%s : fichier absent du serveur (404).' % quoi)
            raise Erreur('%s : le service répond par une erreur (%d). Réessayez dans quelques minutes.' % (quoi, e.code))
        except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as e:
            raise Erreur('%s : connexion impossible. Vérifiez le réseau puis relancez l\'import. (%s)' % (quoi, getattr(e, 'reason', None) or e))

    def json(self, url, quoi, params=None):
        b, _ = self.lire(url + ('?' + urllib.parse.urlencode(params) if params else ''), quoi)
        try: return json.loads(b)
        except ValueError: raise Erreur('%s : réponse illisible.' % quoi)

    def site(self, nom):
        """Fichier du site Paris-graphie, décompressé."""
        p = os.path.join(self.cache, nom.replace('/', '_')) if self.cache else None; h = {}
        if p and os.path.exists(p) and os.path.exists(p + '.etag'):
            with open(p + '.etag', encoding='utf-8') as f: h = {'If-None-Match': f.read()}
        b, tag = self.lire(SITE + nom, 'Paris-graphie', h, 60)
        if b is None:
            with open(p, 'rb') as f: b = f.read()
        elif p and tag:
            if os.path.exists(p + '.etag'): os.remove(p + '.etag')      # jamais d'ETag neuf à côté d'un fichier ancien
            t = '%s.%d.part' % (p, id(self))
            with open(t, 'wb') as f: f.write(b)
            os.replace(t, p)
            with open(p + '.etag', 'w', encoding='utf-8') as f: f.write(tag)
        try: return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
        except (OSError, EOFError):
            if p and os.path.exists(p + '.etag'): os.remove(p + '.etag')
            raise Erreur('Paris-graphie : fichier %s abîmé. Relancez l\'import.' % nom)

class Absent(Erreur): pass


# ------------------------------------------------------------------ Lambert 93 (RGF93 / GRS80) : comme dans la version ArchiCAD
E = 0.0818191910428158; N_ = 0.7256077650532670; C_ = 11754255.426096; XS = 700000.0; YS = 12655612.049876; L0 = math.radians(3)

def l93(lon, lat):
    p = math.radians(lat); s = math.sin(p)
    L = 0.5 * math.log((1 + s) / (1 - s)) - E / 2 * math.log((1 + E * s) / (1 - E * s))
    R = C_ * math.exp(-N_ * L); g = N_ * (math.radians(lon) - L0)
    return XS + R * math.sin(g), YS - R * math.cos(g)

def wgs(x, y):
    dx, dy = x - XS, YS - y; R = math.hypot(dx, dy); g = math.atan2(dx, dy)
    lon = math.degrees(L0 + g / N_); L = -math.log(R / C_) / N_; p = 2 * math.atan(math.exp(L)) - math.pi / 2
    for _ in range(8):
        s = math.sin(p); p = 2 * math.atan(math.exp(L) * ((1 + E * s) / (1 - E * s)) ** (E / 2)) - math.pi / 2
    return lon, math.degrees(p)


# ------------------------------------------------------------------ géométrie plane
def area(ring): return sum(ring[i][0] * ring[i - 1][1] - ring[i - 1][0] * ring[i][1] for i in range(len(ring))) / -2      # > 0 : sens trigonométrique

def inside(pt, ring):
    c = False; x, y = pt
    for i in range(len(ring)):
        x1, y1 = ring[i - 1]; x2, y2 = ring[i]
        if (y2 > y) != (y1 > y) and x < (x1 - x2) * (y - y2) / ((y1 - y2) or 1e-12) + x2: c = not c
    return c

def clean(ring):
    """Anneau sans point de fermeture ni points confondus (2 cm) ; None s'il est dégénéré."""
    o = []
    for p in ring:
        if not o or math.hypot(p[0] - o[-1][0], p[1] - o[-1][1]) > 0.02: o.append((p[0], p[1]))
    while len(o) > 1 and math.hypot(o[0][0] - o[-1][0], o[0][1] - o[-1][1]) <= 0.02: o.pop()
    return o if len(o) >= 3 and abs(area(o)) > 0.05 else None

def parts_local(rings):
    """Anneaux d'un bâtiment (sens quelconque) -> [(extérieur en sens trigonométrique, [cours en sens horaire])], cours trouvées par inclusion."""
    rs = [c for c in (clean(r) for r in rings) if c]
    rs.sort(key=lambda r: -abs(area(r)))
    outs = []
    for r in rs:
        host = next((o for o in outs if inside(r[0], o[0]) and abs(area(r)) < abs(area(o[0]))), None)
        if host is not None and not any(inside(r[0], h) for h in host[1]): host[1].append(r)
        else: outs.append([r, []])
    return [(o if area(o) > 0 else o[::-1], [h if area(h) < 0 else h[::-1] for h in hs]) for o, hs in outs]

def emprise(rings):
    """Aire d'un bâtiment comme la calcule la page : un anneau contenu dans un nombre impair d'autres est une cour."""
    a = 0.0
    for i, r in enumerate(rings):
        d = sum(inside(r[0], rings[q]) for q in range(i))
        a += abs(area(r)) * (-1 if d % 2 else 1)
    return max(0.0, a)

def dist_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy)

def distance(pt, rings):
    """Distance d'un point à un polygone (0 à l'intérieur, cours exclues)."""
    if sum(inside(pt, r) for r in rings) % 2: return 0.0
    return min(dist_seg(pt, r[i - 1], r[i]) for r in rings for i in range(len(r)))

def point_interieur(outer, holes):
    """Point sûrement dans le polygone : milieu du plus large passage sur une horizontale."""
    ys = sorted(p[1] for p in outer); best = None
    for f in (.5, .35, .65, .2, .8):
        y = ys[0] + (ys[-1] - ys[0]) * f + 1e-7
        xs = sorted(r[i - 1][0] + (y - r[i - 1][1]) * (r[i][0] - r[i - 1][0]) / (r[i][1] - r[i - 1][1])
                    for r in [outer] + holes for i in range(len(r)) if (r[i][1] > y) != (r[i - 1][1] > y))
        for a, b in zip(xs[::2], xs[1::2]):
            if best is None or b - a > best[0] + 1e-6: best = (b - a, (a + b) / 2, y)
    return (best[1], best[2]) if best else outer[0]


# ------------------------------------------------------------------ format des fichiers du site (voir pipeline/core.py, classe State)
DT = {'B': 'u1', 'H': '<u2', 'h': '<i2', 'I': '<u4'}

def decode(raw, o, t, n, c):
    d = np.dtype(DT[t]); sz = d.itemsize
    if not c or sz == 1: return np.frombuffer(raw, dtype=d, count=n, offset=o)
    u = np.frombuffer(raw, dtype='u1', count=n * sz, offset=o).reshape(sz, n).T.copy().view('<u%d' % sz).reshape(n)
    if c == 'z': i = u.astype('i4'); return ((i >> 1) ^ -(i & 1)).astype(d)
    return u.astype(d)

def entete(raw): n = struct.unpack('<I', raw[:4])[0]; return json.loads(raw[4:4 + n]), 4 + n

class Carte:
    """Une carte du site (75, 92, 93 ou 94) : flux par bâtiment, contours et relief, dans le repère local de la carte
    (mètres depuis lon0, lat0, projection équirectangulaire)."""
    FLUX = {'an_const', 'an_rehab', 'an_surel', 'h_med', 'h_max', 'per', 'arr', 'bn', 'bu', 'bd', 'bg', 'ty'}

    def __init__(self, code, dossier, data, dates=None):
        self.code, self.dossier, self.dates, self.mh = code, dossier, dates or {}, None
        H, o = entete(data); self.S = {}; g = {}
        for k, t, n, *c in H['streams']:
            if k in ('nr', 'rl', 'ab', 'dl'): g[k] = decode(data, o, t, n, c[0] if c else '')
            elif k in self.FLUX: self.S[k] = decode(data, o, t, n, c[0] if c else '')
            o += n * np.dtype(DT[t]).itemsize
        if o != len(data): raise Erreur('Paris-graphie : données de la carte %s illisibles (le format a pu changer : cherchez une version plus récente de l\'add-on).' % code)
        self.n, self.lon0, self.lat0, q = H['n'], H['lon0'], H['lat0'], H['q']; self.kx = 111320 * math.cos(math.radians(self.lat0)); self.nom = H.get('nom_carte') or 'Paris'
        self.unites = H.get('unites') or ['Paris %s' % ('1er' if i == 1 else '%de' % i) for i in range(1, 21)]
        # contours : premier sommet absolu (ab), puis écarts (dl), anneau par anneau
        rl = g['rl'].astype(np.int64); deb = np.r_[0, np.cumsum(rl)]; D = np.empty((deb[-1], 2), np.int64); prem = np.zeros(deb[-1], bool); prem[deb[:-1]] = True
        ab = g['ab'].reshape(-1, 2).astype(np.int64); D[prem] = ab; D[~prem] = g['dl'].reshape(-1, 2)
        C = np.cumsum(D, axis=0); av = np.vstack([[0, 0], C])[deb[:-1]]; C -= np.repeat(av, rl, axis=0)
        self.P = C * [q * self.kx, q * KY]; self.deb = deb; self.anneau = np.r_[0, np.cumsum(g['nr'].astype(np.int64))]
        v0 = deb[self.anneau[:-1]]
        self.bb = np.c_[np.minimum.reduceat(self.P, v0), np.maximum.reduceat(self.P, v0)] if self.n else np.zeros((0, 4))

    def s(self, k, b): return int(self.S[k][b]) if k in self.S else 0
    def anneaux(self, b): return [[tuple(p) for p in self.P[self.deb[r]:self.deb[r + 1]].tolist()] for r in range(self.anneau[b], self.anneau[b + 1])]
    def vers_wgs(self, x, y): return self.lon0 + x / self.kx, self.lat0 + y / KY
    def de_wgs(self, lon, lat): return (lon - self.lon0) * self.kx, (lat - self.lat0) * KY

    def proches(self, lon, lat, rayon):
        """Bâtiments à moins de `rayon` mètres du point, du plus proche au plus éloigné : [(distance, indice, anneaux)]."""
        x, y = c = self.de_wgs(lon, lat); r = rayon * 1.001; B = self.bb
        I = np.where((B[:, 0] <= x + r) & (B[:, 2] >= x - r) & (B[:, 1] <= y + r) & (B[:, 3] >= y - r))[0]; out = []
        for b in I.tolist():
            R = self.anneaux(b); d = distance(c, R)
            if d <= rayon: out.append((d, b, R))
        return sorted(out, key=lambda t: t[:2])

    def lire_relief(self, mnt): self.mh, o = entete(mnt); self.mq = np.frombuffer(mnt, '<u2', self.mh['nx'] * self.mh['ny'], o)
    def sol(self, lon, lat):
        """Sol en m NGF, interpolé sur la grille de 10 m de la carte (comme mntAt dans la page), ou None hors grille."""
        h, q = self.mh, self.mq; x, y = self.de_wgs(lon, lat); fx, fy = (x - h['x0']) / h['r'], (y - h['y0']) / h['r']
        if not (0 <= fx <= h['nx'] - 1 and 0 <= fy <= h['ny'] - 1): return None
        i = max(0, min(h['nx'] - 2, int(fx))); j = max(0, min(h['ny'] - 2, int(fy))); u = min(1, max(0, fx - i)); v = min(1, max(0, fy - j))
        g = lambda a, b: int(q[b * h['nx'] + a]) / 10
        return g(i, j) * (1 - u) * (1 - v) + g(i + 1, j) * u * (1 - v) + g(i, j + 1) * (1 - u) * v + g(i + 1, j + 1) * u * v


# ------------------------------------------------------------------ indicateurs d'un bâtiment (mêmes calculs que la fiche : static/src/03-criteres.js, 09-fiche.js)
SOURCES = {'apur': ('Apur, Emprise bâtie (ODbL)', 'apur'), 'ign': ('RGE ALTI de l\'IGN, moyenne le long du contour (Licence Ouverte)', None),
           'relief': ('Relief de Paris-graphie, moyenne le long du contour', None), 'ban': ('Base Adresse Nationale (Licence Ouverte)', 'ban'),
           'cad': ('DGFiP, plan cadastral (Licence Ouverte)', 'cad'), 'bdnb': ('CSTB, BDNB (Licence Ouverte)', 'bdnb'), 'dpe': ('ADEME, DPE, lus dans la BDNB du CSTB (Licence Ouverte)', 'dpe'),
           'typ': ('Apur, Typologie du bâti (ODbL)', 'typ'), 'ff': ('Fichiers fonciers, lus dans la BDNB du CSTB (Licence Ouverte)', 'bdnb'),
           'nivest': ('Estimation Paris-graphie : hauteur médiane (Apur) ÷ 3 m', 'apur'), 'emp': ('Calcul Paris-graphie sur l\'emprise de l\'Apur (ODbL)', 'apur'),
           'sdp': ('Estimation Paris-graphie : emprise × niveaux, moins 20 à 40 %', None), 'pg': ('Paris-graphie, Bouchaud Architectes', None)}
# clé (la même que « valeurs » de l'API quand elle existe) -> (libellé, unité)
CHAMPS = {'adresse': ('Adresse', ''), 'adresses': ('Toutes les adresses', ''), 'commune': ('Commune ou arrondissement', ''), 'annee_construction': ('Année de construction', ''),
          'annee_approchee': ('Année arrondie par l\'Apur (« vers »)', ''), 'periode_construction': ('Période de construction', ''), 'annee_rehabilitation': ('Réhabilitation', ''), 'annee_surelevation': ('Surélévation', ''),
          'hauteur_mediane_m': ('Hauteur médiane', 'm'), 'hauteur_maximale_m': ('Hauteur maximale', 'm'), 'niveaux': ('Niveaux', ''), 'emprise_au_sol_m2': ('Emprise au sol', 'm²'),
          'surface_plancher_min_m2': ('Surface de plancher estimée, minimum', 'm²'), 'surface_plancher_max_m2': ('Surface de plancher estimée, maximum', 'm²'),
          'altitude_sol_ngf_m': ('Altitude du sol', 'm NGF'), 'usage': ('Usage principal', ''), 'typologie': ('Typologie du bâti', ''),
          'dpe_energie': ('DPE, étiquette énergie', ''), 'dpe_climat': ('DPE, étiquette climat', ''), 'parcelle': ('Parcelle cadastrale', ''), 'contenance_parcelle_m2': ('Contenance de la parcelle', 'm²'),
          'identifiant_bdnb': ('Identifiant BDNB (groupe de bâtiments)', ''), 'lien': ('Fiche Paris-graphie', '')}
PERIODES = {1: 'Avant 1800', 2: '1801–1850', 3: '1851–1914', 5: '1915–1939', 6: '1940–1967', 7: '1968–1975', 8: '1976–1981', 9: '1982–1989', 10: '1990–1999', 11: '2000–2007', 12: 'Depuis 2008'}
USAGES = [None, 'Résidentiel collectif', 'Résidentiel individuel', 'Tertiaire', 'Secondaire ou primaire', 'Dépendance']
TYPOLOGIES = [None, 'Logement collectif', 'Bâtiment mixte (logement et activité)', 'Tertiaire ou industriel', 'Logement individuel', None]
arr = lambda v: math.floor(v + .5)          # arrondi de JavaScript (Math.round)

def source(cle, dates):
    lib, d = SOURCES[cle]; d = d and dates.get(d)
    return lib + (', données du %s/%s/%s' % (d[8:10], d[5:7], d[:4]) if isinstance(d, str) and len(d) == 10 else '')

def indicateurs(c, b, rings, detail):
    """({clé: valeur}, {clé: source}) d'un bâtiment. Une valeur inconnue est absente : jamais de zéro ni de valeur supposée."""
    V, Q = {}, {}
    def put(k, v, src):
        if v not in (None, '', 0) and v is not False: V[k] = v; Q[k] = source(src, c.dates)
    D = lambda k: (detail.get(k) or {}).get(str(b))
    ad = D('a') or []; put('adresse', ad[0] if ad else None, 'ban')
    if len(ad) > 1: put('adresses', ' ; '.join(ad), 'ban')
    a = c.s('arr', b); put('commune', c.unites[a - 1] if 0 < a <= len(c.unites) else None, 'apur')
    an = c.s('an_const', b); put('annee_construction', an, 'apur')
    if an and an <= 1930 and an % 10 == 0: put('annee_approchee', True, 'apur')
    put('periode_construction', PERIODES.get(c.s('per', b)), 'apur')
    re_ = c.s('an_rehab', b); put('annee_rehabilitation', re_ if re_ >= 1900 else 0, 'apur'); put('annee_surelevation', c.s('an_surel', b), 'apur')
    hm, bn = c.s('h_med', b), c.s('bn', b); put('hauteur_mediane_m', hm / 10, 'apur'); put('hauteur_maximale_m', c.s('h_max', b) / 10, 'apur')
    ff = bn > 0 and hm / 10 / bn <= 5.5; niv = bn if ff else max(1, arr(hm / 30))
    emp = emprise(rings); put('emprise_au_sol_m2', arr(emp), 'emp')
    if ff or hm:            # sans hauteur ni fichiers fonciers, un nombre de niveaux serait inventé
        put('niveaux', niv, 'ff' if ff else 'nivest'); spl = arr(emp * niv)
        put('surface_plancher_min_m2', arr(spl * .6 / 10) * 10, 'sdp'); put('surface_plancher_max_m2', arr(spl * .8 / 10) * 10, 'sdp')
    lab = lambda L, i: L[i] if 0 <= i < len(L) else None
    put('usage', lab(USAGES, c.s('bu', b)), 'bdnb'); put('typologie', lab(TYPOLOGIES, c.s('ty', b)), 'typ')
    put('dpe_energie', lab([None, *'ABCDEFG'], c.s('bd', b)), 'dpe'); put('dpe_climat', lab([None, *'ABCDEFG'], c.s('bg', b)), 'dpe')
    p = D('c') or []
    if p: put('parcelle', p[0][0], 'cad'); put('contenance_parcelle_m2', p[0][1], 'cad')
    elif D('p'): put('parcelle', D('p')[0], 'cad')
    n = D('n'); put('identifiant_bdnb', n[0] if n else None, 'bdnb')
    return V, Q


# ------------------------------------------------------------------ adresse (même classement que la page et l'API : static/src/03b-territoire.js, gpClasser)
VIDES = {'de', 'du', 'des', 'la', 'le', 'les', 'd', 'l', 'a', 'au', 'aux', 'et', 'en', 'sur', 'sous'}
def norm(t):
    t = unicodedata.normalize('NFD', str(t or '').lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()

def classer(q, F):
    i = q.rfind(','); zq = ' ' + norm(q) + ' '; zh = ' ' + norm(q[i + 1:]) + ' ' if i >= 0 else None; R = []
    for k, f in enumerate(F):
        p = f.get('properties') or {}; st = norm(p.get('street') or (p.get('name') if p.get('type') == 'street' else '')); ci = norm(p.get('city') or '#')
        contig = bool(st) and ' ' + st + ' ' in zq; reste = zh or (zq.replace(' ' + st + ' ', ' ', 1) if contig else zq)
        ville = ' ' + ci + ' ' in reste or bool(p.get('postcode')) and ' ' + p['postcode'] + ' ' in reste or str(p.get('citycode') or '').startswith('751') and ' paris ' in reste
        sig = [w for w in st.split(' ')[1:] if len(w) > 2 and w not in VIDES]
        R.append((-(2 * contig + ville), k, f, not sig or any(' ' + w + ' ' in zq for w in sig), ville))
    R.sort(key=lambda r: r[:2]); return [r[2:] for r in R]

def carte_de(gp, p):
    r = gp['routage']; cp = p.get('postcode')
    return r['par_insee'].get(p.get('citycode')) or (cp and cp not in r.get('codes_postaux_ambigus', {}) and r['par_code_postal'].get(cp)) or None

HORS = 'Adresse hors du périmètre : %s. Paris-graphie couvre Paris et la Métropole du Grand Paris (130 communes).'
def geocoder(R, gp, adresse):
    """Adresse saisie -> {'label', 'nom', 'lon', 'lat', 'carte', 'exacte'}, ou Erreur si elle est introuvable, trop vague ou hors périmètre."""
    t = ' '.join(adresse.split())
    if len(t) < 3: raise Erreur('Saisissez une adresse, par exemple : 3 rue Duroc, Paris.')
    lire = lambda **k: R.json(GEOCODE, 'Géocodeur de l\'IGN', dict(k, index='address')).get('features') or []
    F = lire(q=t, limit=10); C = classer(t, F)
    if C and C[0][1] and C[0][2] and not carte_de(gp, C[0][0]['properties']): raise Erreur(HORS % C[0][0]['properties'].get('label'))
    com = re.sub(r'\b\d{5}\b', '', norm(t[t.rfind(',') + 1:])).strip() if ',' in t else ''
    if com and not (C and C[0][2]):         # commune écrite après la virgule, sans voie de ce nom chez elle
        for f in lire(q=com, limit=3, type='municipality'):
            p = f['properties']
            if norm(p.get('city') or p.get('name')) == com and (p.get('score') or 0) > .8 and not carte_de(gp, p): raise Erreur(HORS % (p.get('label') or com))
    vague = None
    for f, voie, _ in C:
        p = f['properties']; c = carte_de(gp, p)
        if not voie or not c: continue
        if p.get('type') == 'municipality': vague = vague or p; continue
        lon, lat = f['geometry']['coordinates'][:2]
        return {'label': p.get('label') or t, 'nom': p.get('name') or '', 'lon': lon, 'lat': lat, 'carte': c, 'exacte': p.get('type') == 'housenumber'}
    if vague: raise Erreur('« %s » désigne une commune : ajoutez un numéro et une rue.' % t)
    s = next((f['properties'].get('label') for f, _, _ in C if carte_de(gp, f['properties'])), None)
    raise Erreur('Adresse introuvable : « %s ».%s' % (t, ' Vouliez-vous dire « %s » ?' % s if s else ' Vérifiez l\'orthographe et ajoutez la commune.'))


# ------------------------------------------------------------------ cadastre (Parcellaire Express de l'IGN)
def parcelles(R, bbox):
    """Parcelles qui touchent l'emprise Lambert 93 -> [(anneaux L93, propriétés)]."""
    out = []; start = 0
    while True:
        fs = R.json(WFS, 'Cadastre de l\'IGN', {'SERVICE': 'WFS', 'VERSION': '2.0.0', 'REQUEST': 'GetFeature', 'TYPENAMES': 'CADASTRALPARCELS.PARCELLAIRE_EXPRESS:parcelle',
                    'SRSNAME': 'EPSG:2154', 'BBOX': '%.2f,%.2f,%.2f,%.2f,urn:ogc:def:crs:EPSG::2154' % tuple(bbox), 'OUTPUTFORMAT': 'application/json',
                    'COUNT': 1000, 'STARTINDEX': start, 'SORTBY': 'gid'}).get('features') or []
        for f in fs:
            g = f.get('geometry') or {}; co = g.get('coordinates') or []
            polys = co if g.get('type') == 'MultiPolygon' else [co] if g.get('type') == 'Polygon' else []
            rings = [[(p[0], p[1]) for p in r] for poly in polys for r in poly]
            if rings: out.append((rings, f.get('properties') or {}))
        if len(fs) < 1000: return out
        start += 1000

def decouper(ring, pas):
    """Contour fermé avec un sommet au moins tous les `pas` mètres, pour épouser le terrain."""
    out = []
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]; n = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / pas))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


# ------------------------------------------------------------------ sol
class Sol:
    """Altitudes du sol (m NGF) sur une grille calée sur le Lambert 93, interpolées entre les points."""
    def __init__(self, x0, y0, pas, Z, src): self.x0, self.y0, self.pas, self.Z, self.src = x0, y0, pas, Z, src
    def __call__(self, x, y):
        ny, nx = self.Z.shape; fx, fy = (x - self.x0) / self.pas, (y - self.y0) / self.pas
        i = max(0, min(nx - 2, int(fx))); j = max(0, min(ny - 2, int(fy))); u, v = min(1, max(0, fx - i)), min(1, max(0, fy - j)); Z = self.Z
        z = float(Z[j, i] * (1 - u) * (1 - v) + Z[j, i + 1] * u * (1 - v) + Z[j + 1, i] * (1 - u) * v + Z[j + 1, i + 1] * u * v)
        return None if math.isnan(z) else z
    def moyenne(self, ring):
        zs = [z for z in (self(x, y) for x, y in decouper(ring, self.pas)) if z is not None]
        return sum(zs) / len(zs) if zs else None

def grille(bbox, pas):
    """(x0, y0, nx, ny) : grille au pas donné, calée sur des coordonnées rondes, qui couvre l'emprise."""
    x0, y0 = math.floor(bbox[0] / pas) * pas, math.floor(bbox[1] / pas) * pas
    return x0, y0, int(math.ceil((bbox[2] - x0) / pas)) + 1, int(math.ceil((bbox[3] - y0) / pas)) + 1

def sol_ign(R, bbox, pas):
    """RGE ALTI de l'IGN en une requête : image de nombres réels, un pixel centré sur chaque point de la grille.

    Le relief publié par la carte (mnt.json) n'est pas pris en premier : hors de Paris, il est interpolé entre les altitudes que l'Apur donne aux
    bâtiments, dont quelques-unes sont aberrantes (plus de 100 m d'écart sur des emprises de 3 m²)."""
    x0, y0, nx, ny = grille(bbox, pas); h = pas / 2
    q = {'SERVICE': 'WMS', 'VERSION': '1.3.0', 'REQUEST': 'GetMap', 'LAYERS': 'ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES', 'STYLES': '', 'CRS': 'EPSG:2154', 'WIDTH': nx, 'HEIGHT': ny,
         'BBOX': '%.2f,%.2f,%.2f,%.2f' % (x0 - h, y0 - h, x0 + pas * (nx - 1) + h, y0 + pas * (ny - 1) + h), 'FORMAT': 'image/x-bil;bits=32'}
    b, _ = R.lire(ALTI + '?' + urllib.parse.urlencode(q), 'Altimétrie de l\'IGN')
    if len(b) != 4 * nx * ny: raise Erreur('Altimétrie de l\'IGN : réponse inattendue.')
    Z = np.frombuffer(b, '<f4').reshape(ny, nx)[::-1].astype(float); Z[(Z < -100) | (Z > 9000)] = np.nan
    if np.isnan(Z).all(): raise Erreur('Altimétrie de l\'IGN : aucune altitude ici.')
    return Sol(x0, y0, pas, Z, 'ign')

def sol_carte(K, bbox, pas):
    """Relief publié par la carte (grille de 10 m), en secours quand l'IGN ne répond pas."""
    x0, y0, nx, ny = grille(bbox, pas)
    f = lambda p: next((z for z in (c.sol(*p) for c in K if c.mh) if z is not None), math.nan)
    return Sol(x0, y0, pas, np.array([[f(wgs(x0 + pas * i, y0 + pas * j)) for i in range(nx)] for j in range(ny)]), 'relief')


# ------------------------------------------------------------------ assemblage
def cartes_de_zone(gp, lon, lat, rayon):
    """Codes des cartes que touche le disque (marge de 60 m : les contours publiés sont simplifiés)."""
    kx = 111320 * math.cos(math.radians(lat)); r = rayon + 60; out = []
    for code, polys in gp['contours'].items():
        for ring in polys:
            loc = [((x - lon) * kx, (y - lat) * KY) for x, y in ring]
            if inside((0, 0), loc) or any(dist_seg((0, 0), loc[i - 1], loc[i]) <= r for i in range(len(loc))): out.append(code); break
    return out

def contexte(adresse, rayon, reseau=None, origine=None, batiments=True, cadastre=True, terrain=True):
    """Contexte bâti autour d'une adresse. origine : (x, y, z) Lambert 93 et NGF à reprendre, sinon l'adresse, arrondie au mètre."""
    R = reseau or Reseau(); rayon = float(min(RAYON_MAX, max(RAYON_MIN, rayon))); avert = []
    R.etape('Recherche de l\'adresse', 0, .04); gp = json.loads(R.site('gp.json')); A = geocoder(R, gp, adresse); lon, lat = A['lon'], A['lat']; cx, cy = l93(lon, lat)
    if not A['exacte']: avert.append('Numéro non trouvé : import centré sur « %s ».' % A['label'])
    K = []; L = []; DET = {}; PARC = []
    # ---- bâtiments et cadastre, en Lambert 93
    if batiments:
        codes = sorted(set(cartes_de_zone(gp, lon, lat, rayon)) | {A['carte']}, key=lambda c: (c != A['carte'], c))
        for i, code in enumerate(codes):
            d = gp['cartes'][code]['dossier']; a, b = .04 + .5 * i / len(codes), .04 + .5 * (i + 1) / len(codes); nom = gp['cartes'][code]['nom']
            R.etape('Données de la carte %s' % nom, a, b); data = R.site(d + 'data.json')
            try: dates = json.loads(R.site(d + 'sources.json'))
            except (Absent, ValueError): dates = {}
            R.etape('Lecture de la carte %s' % nom, b, b); K.append(Carte(code, d, data, dates))
        for c in K:
            for d, b, rings in c.proches(lon, lat, rayon):
                P = parts_local([[l93(*c.vers_wgs(*q)) for q in r] for r in rings])
                if P: L.append((c, d, b, rings, P))
        F = sorted({(c.code, c.dossier, c.s('arr', b)) for c, _, b, _, _ in L})
        for i, (code, dos, a) in enumerate(F):
            R.etape('Adresses et parcelles (%d/%d)' % (i + 1, len(F)), .55 + .2 * i / len(F), .55 + .2 * (i + 1) / len(F))
            try: DET[code, a] = json.loads(R.site('%sarr_%02d.json' % (dos, a)))
            except Absent: avert.append('Adresses et usages absents pour une partie des bâtiments (fichier arr_%02d de la carte %s).' % (a, code))
    if cadastre:
        R.etape('Parcelles du cadastre', .75, .83)
        try:
            for rings, p in parcelles(R, (cx - rayon, cy - rayon, cx + rayon, cy + rayon)):
                rs = [r for r in map(clean, rings) if r]
                if rs and distance((cx, cy), rs) <= rayon: PARC.append((rs, p))
        except Erreur as e: avert.append('Parcelles non importées. %s' % e)
    # ---- sol sous l'ensemble
    X = [p for *_, P in L for o, _ in P for p in o] + [p for rs, _ in PARC for r in rs for p in r] + [(cx - rayon, cy - rayon), (cx + rayon, cy + rayon)]
    bbox = [min(p[0] for p in X), min(p[1] for p in X), max(p[0] for p in X), max(p[1] for p in X)]
    R.etape('Altitudes du sol', .83, .88)
    try: sol = sol_ign(R, bbox, 5.0 if rayon <= 300 else 10.0)
    except Erreur as e:
        avert.append('Relief de la carte Paris-graphie utilisé, moins précis hors de Paris. %s' % e)
        if not K: d = gp['cartes'][A['carte']]['dossier']; K = [Carte(A['carte'], d, R.site(d + 'data.json'))]
        for c in K: c.lire_relief(R.site(c.dossier + 'mnt.json'))
        sol = sol_carte(K, bbox, 10.0)
    if origine is None:
        z = sol(cx, cy)
        if z is None: raise Erreur('Altitude du sol inconnue à cette adresse.')
        origine = (float(arr(cx)), float(arr(cy)), float(arr(z)))
    ox, oy, oz = origine; loc = lambda r: [(x - ox, y - oy) for x, y in r]
    ctx = {'adresse': A['label'], 'lon': lon, 'lat': lat, 'carte': A['carte'], 'rayon': rayon, 'origine': tuple(origine), 'centre': (cx - ox, cy - oy),
           'batiments': [], 'parcelles': [], 'terrain': None, 'avertissements': avert}
    # ---- repère local
    R.etape('Calcul des volumes', .88, .95)
    for i, (c, d, b, rings, P) in enumerate(L):
        if i % 20 == 0: R.suivi(i / len(L))
        V, Q = indicateurs(c, b, rings, DET.get((c.code, c.s('arr', b)), {})); z = sol.moyenne(P[0][0])
        if z is not None: V['altitude_sol_ngf_m'] = round(z, 2); Q['altitude_sol_ngf_m'] = source(sol.src, {})
        V['lien'] = '%s%s?b=%.6f,%.6f' % (SITE, c.dossier, *wgs(*point_interieur(*P[0]))); Q['lien'] = source('pg', {})
        ctx['batiments'].append({'carte': c.code, 'rang': b, 'distance': d, 'parties': [(loc(o), [loc(h) for h in hs]) for o, hs in P], 'base': (oz if z is None else z) - oz,
                                 'hauteur': c.s('h_med', b) / 10, 'indicateurs': V, 'sources': Q, 'a_l_adresse': False})
    for rs, p in PARC:
        cont = [[(x - ox, y - oy, z - oz) for x, y in decouper(r, 5.0) for z in [sol(x, y)] if z is not None] for r in rs]
        ctx['parcelles'].append({'identifiant': p.get('idu') or '', 'section': p.get('section') or '', 'numero': (p.get('numero') or '').lstrip('0'),
                                 'contenance_m2': p.get('contenance'), 'commune': p.get('nom_com') or '', 'contours': cont, 'source': source('cad', {}) + ', Parcellaire Express de l\'IGN'})
    if terrain:
        ny, nx = sol.Z.shape
        ctx['terrain'] = {'xs': [sol.x0 + sol.pas * i - ox for i in range(nx)], 'ys': [sol.y0 + sol.pas * j - oy for j in range(ny)],
                          'Z': [[None if math.isnan(z) else z - oz for z in l] for l in sol.Z.tolist()], 'pas': sol.pas,
                          'source': 'RGE ALTI de l\'IGN (Licence Ouverte)' if sol.src == 'ign' else 'Relief de Paris-graphie, grille de 10 m'}
    # ---- bâtiment de l'adresse : celui auquel la carte rattache ce numéro, sinon celui qui contient le point, sinon le plus proche à moins de 20 m
    B = ctx['batiments']; nom = norm(A['nom']); I = lambda b: b['indicateurs'].get('adresses') or b['indicateurs'].get('adresse') or ''
    if A['exacte']:
        num = [b for b in B if b['distance'] < 150 and nom in map(norm, I(b).split(' ; '))]
        cible = min(num or [b for b in B if b['distance'] <= 20], key=lambda b: b['distance'], default=None)
        if cible: cible['a_l_adresse'] = True
    if batiments and not B: avert.append('Aucun bâtiment dans ce rayon.')
    nh = sum(not b['hauteur'] for b in B)
    if nh: avert.append('%d bâtiment%s sans hauteur connue : emprise au sol seulement.' % (nh, 's' if nh > 1 else ''))
    R.etape('Données prêtes', 1, 1)
    return ctx
