#!/usr/bin/env python3
"""Relief des cartes du Grand Paris : grille de 10 m tirée du RGE ALTI de l'IGN, écrite dans gp/relief/mnt_<carte>.json.

  python gp/scripts/relief.py 92 93 94

À lancer à la main (une minute environ), puis à committer : le terrain ne change pas d'une semaine à l'autre, et le robot
n'a ainsi rien à télécharger, comme à Paris (static/mnt.json). L'étape « relief » de pipeline/step_gp.py lit ces fichiers.

Format de mnt.json : gzip ; longueur de l'en-tête (4 octets), en-tête JSON (x0, y0, r, nx, ny, dans le repère local de la
carte), puis les altitudes NGF en décimètres (uint16, ligne par ligne du sud au nord). Valeur au point (x0 + i r, y0 + j r).
"""
import concurrent.futures as cf, gzip, json, math, os, struct, sys, time, urllib.parse, urllib.request
import numpy as np, pyproj, shapely
from shapely.geometry import shape

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'gp', 'relief')
WMS = 'https://data.geopf.fr/wms-r/wms'
COUCHE = 'ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES'      # RGE ALTI
R, MARGE = 10.0, 400.0
PAS, TUILE = 5.0, 1000


def lire(bbox, nx, ny):
    """Altitudes (ny, nx), du sud au nord ; bbox en Lambert 93, bords de pixels. Ne pas demander l'image en degrés : le service
    la reprojette mal et des rangées entières y sont fausses, jusqu'à 30 m (constaté le 22/12/2026)."""
    q = {'SERVICE': 'WMS', 'VERSION': '1.3.0', 'REQUEST': 'GetMap', 'LAYERS': COUCHE, 'STYLES': '', 'CRS': 'EPSG:2154', 'WIDTH': nx, 'HEIGHT': ny,
         'BBOX': ','.join('%.2f' % v for v in bbox), 'FORMAT': 'image/x-bil;bits=32'}
    for essai in range(5):
        try:
            b = urllib.request.urlopen(urllib.request.Request(WMS + '?' + urllib.parse.urlencode(q), headers={'User-Agent': 'paris-graphie'}), timeout=60).read()
            if len(b) == 4 * nx * ny: return np.frombuffer(b, '<f4').reshape(ny, nx)[::-1].astype(float)
            erreur = 'réponse de %d octets : %r' % (len(b), b[:200])
        except OSError as e: erreur = e
        time.sleep(2 * (essai + 1))
    raise SystemExit('RGE ALTI illisible : %s' % erreur)


def grille(carte):
    c = json.load(open(os.path.join(ROOT, 'gp', 'index', 'cartes.json')))[carte]; B = c['bbox']
    lon0, lat0 = round(B[0] - 0.004, 4), round(B[1] - 0.004, 4)       # même origine que pipeline/territoire.py
    kx, ky = 111320 * math.cos(math.radians(lat0)), 110574
    x0, y0 = math.floor(((B[0] - lon0) * kx - MARGE) / R) * R, math.floor(((B[1] - lat0) * ky - MARGE) / R) * R
    nx, ny = int(((B[2] - lon0) * kx + MARGE - x0) / R) + 1, int(((B[3] - lat0) * ky + MARGE - y0) / R) + 1
    # points de la grille en Lambert 93, puis lecture du RGE ALTI au pas de 5 m et interpolation
    gx, gy = np.meshgrid(x0 + np.arange(nx) * R, y0 + np.arange(ny) * R)
    E, N = pyproj.Transformer.from_crs(4326, 2154, always_xy=True).transform(lon0 + gx / kx, lat0 + gy / ky)
    e0, n0 = math.floor(E.min() / PAS - 2) * PAS, math.floor(N.min() / PAS - 2) * PAS
    mx, my = int((E.max() - e0) / PAS) + 4, int((N.max() - n0) / PAS) + 4; A = np.empty((my, mx), np.float32)

    def tuile(ij):
        i, j = ij; w, h = min(TUILE, mx - i), min(TUILE, my - j); e, n = e0 + (i - .5) * PAS, n0 + (j - .5) * PAS
        A[j:j + h, i:i + w] = lire((e, n, e + w * PAS, n + h * PAS), w, h)
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(tuile, [(i, j) for j in range(0, my, TUILE) for i in range(0, mx, TUILE)]))
    fx, fy = (E - e0) / PAS, (N - n0) / PAS; i, j = fx.astype(int), fy.astype(int); u, v = fx - i, fy - j
    Z = (A[j, i] * (1 - u) + A[j, i + 1] * u) * (1 - v) + (A[j + 1, i] * (1 - u) + A[j + 1, i + 1] * u) * v
    if not (Z.min() > 0 and Z.max() < 300): raise SystemExit('carte %s : altitudes inattendues (%.1f à %.1f m)' % (carte, Z.min(), Z.max()))
    # au-delà d'un kilomètre des communes de la carte, le mètre suffit : le fichier est plus léger
    F = [shape(f['geometry']) for f in json.load(open(os.path.join(ROOT, 'gp', 'index', 'communes.geojson')))['features'] if f['properties']['insee'] in c['communes']]
    zone = shapely.transform(shapely.union_all(F), lambda a: np.c_[(a[:, 0] - lon0) * kx, (a[:, 1] - lat0) * ky]).buffer(1000); shapely.prepare(zone)
    loin = ~shapely.contains_xy(zone, gx, gy); Z[loin] = np.round(Z[loin])
    h = json.dumps({'x0': x0, 'y0': y0, 'r': R, 'nx': nx, 'ny': ny}).encode()
    os.makedirs(OUT, exist_ok=True); f = os.path.join(OUT, 'mnt_%s.json' % carte)
    open(f, 'wb').write(gzip.compress(struct.pack('<I', len(h)) + h + np.round(Z * 10).astype('<u2').tobytes(), 9, mtime=0))
    print('%s : %d x %d points, %.1f à %.1f m, %.1f Mo' % (os.path.relpath(f, ROOT), nx, ny, Z.min(), Z.max(), os.path.getsize(f) / 1e6))


if __name__ == '__main__':
    for c in sys.argv[1:] or ['92', '93', '94']: grille(c)
