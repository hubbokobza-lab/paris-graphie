"""Aperçu PNG d'une carte départementale au look Paris-graphie : période de construction (Apur), panneau latéral, minimap.
Usage : python -I scripts/apercu.py <dossier Grand-Paris> <carte : 92|93|94> <sortie.png>     (dépendances : shapely, pillow)
Lit sources/apur/emprise_batie_petite_couronne.geojson (ou le .part en cours de téléchargement)."""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

GP, CARTE, OUT = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
S = 2                                  # suréchantillonnage
W, H = 1600, 1000
BG = (15, 26, 36); NAVY = (26, 72, 106); PANEL = (249, 250, 251)
PER = [(1800, 'Avant 1800', (138, 106, 62)), (1850, '1801–1850', (166, 130, 80)), (1914, '1851–1914', (191, 156, 104)),
       (1939, '1915–1939', (213, 185, 142)), (1967, '1940–1967', (226, 208, 177)), (1975, '1968–1975', (236, 228, 211)),
       (1981, '1976–1981', (212, 218, 218)), (1989, '1982–1989', (184, 202, 217)), (1999, '1990–1999', (146, 176, 200)),
       (2007, '2000–2007', (112, 150, 182)), (9999, 'Depuis 2008', (79, 124, 163))]
NONDATE = (86, 98, 110)
FONT = '/System/Library/Fonts/Avenir Next.ttc'


def font(px, bold=False):
    return ImageFont.truetype(FONT, int(px * S), index=2 if bold else 7)   # 2 = Demi Bold, 7 = Regular


def couleur(an):
    if not an or an < 1000: return NONDATE
    for lim, _, c in PER:
        if an <= lim: return c


cartes = json.load(open(os.path.join(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index'), 'cartes.json')))
comms = [f for f in json.load(open(os.path.join(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index'), 'communes.geojson')))['features']]
mini = json.load(open(os.path.join(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index'), 'minimap.geojson')))['features']
C = cartes[CARTE]
mes = [f for f in comms if f['properties']['carte'] == CARTE]
zone = shape([m for m in mini if m['properties']['carte'] == CARTE][0]['geometry'])

# projection : équirectangulaire corrigée, carte cadrée à droite du panneau (x 370 → W-70)
b = C['bbox']; kx = math.cos(math.radians((b[1] + b[3]) / 2))
X0, X1, Y0, Y1 = 380, W - 80, 40, H - 40
sc = min((X1 - X0) / ((b[2] - b[0]) * kx), (Y1 - Y0) / (b[3] - b[1]))
ox = X0 + ((X1 - X0) - (b[2] - b[0]) * kx * sc) / 2; oy = Y0 + ((Y1 - Y0) - (b[3] - b[1]) * sc) / 2
def P(x, y): return (S * (ox + (x - b[0]) * kx * sc), S * (oy + (b[3] - y) * sc))

im = Image.new('RGB', (W * S, H * S), BG); d = ImageDraw.Draw(im, 'RGBA')

# fond : autres cartes de la Métropole, très discrètes
for m in mini:
    if m['properties']['carte'] == CARTE: continue
    g = shape(m['geometry'])
    for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        d.polygon([P(*c) for c in p.exterior.coords], fill=(22, 36, 48))

# bâti
src = os.path.join(GP, 'sources', 'apur', 'emprise_batie_petite_couronne.geojson')
if not os.path.exists(src): src += '.part'
geoms = [shape(f['geometry']) for f in mes]; tree = STRtree(geoms)
n = 0; stats = {}
with open(src) as fh:
    for line in fh:
        line = line.strip().strip(',')
        if not line.startswith('{"type":"Feature"'): continue
        f = json.loads(line); g = f.get('geometry')
        if not g or not g.get('coordinates') or not g['coordinates'][0]: continue
        ring = g['coordinates'][0] if g['type'] == 'Polygon' else g['coordinates'][0][0]
        x, y = ring[0][0], ring[0][1]
        if not (b[0] <= x <= b[2] and b[1] <= y <= b[3]): continue
        if not zone.buffer(0.002).contains(Point(x, y)): continue
        c = couleur(f['properties'].get('an_const'))
        stats[c] = stats.get(c, 0) + 1
        polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for pol in polys:
            if len(pol[0]) > 2: d.polygon([P(*q[:2]) for q in pol[0]], fill=c)
        n += 1
print(n, 'bâtiments dessinés')

# limites de communes (tirets) et noms
def tirets(pts, on=5, off=4, col=(255, 255, 255, 90), w=1):
    acc = 0; dessin = True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        t = 0
        while t < L:
            pas = min((on if dessin else off) * S - acc, L - t)
            if dessin:
                d.line([(x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L), (x0 + (x1 - x0) * (t + pas) / L, y0 + (y1 - y0) * (t + pas) / L)], fill=col, width=w * S)
            t += pas; acc += pas
            if acc >= (on if dessin else off) * S: acc = 0; dessin = not dessin
for f in mes:
    g = shape(f['geometry'])
    for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        tirets([P(*c) for c in p.exterior.coords])
for p in (zone.geoms if zone.geom_type == 'MultiPolygon' else [zone]):
    tirets([P(*c) for c in p.exterior.coords], 7, 5, (190, 205, 220, 200), 2)
fl = font(11.5, True)
for f in mes:
    g = shape(f['geometry']); r = g.representative_point(); x, y = P(r.x, r.y)
    t = f['properties']['nom']
    if g.area * (sc ** 2) * kx < 2500: continue        # trop petite pour un nom lisible
    tw = d.textlength(t, font=fl)
    d.text((x - tw / 2, y - 7 * S), t, font=fl, fill=(255, 255, 255, 235), stroke_width=int(2.5 * S), stroke_fill=(15, 26, 36, 200))

# panneau latéral
def carte_ui(x, y, w, h, r=6): d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], r * S, fill=PANEL)
carte_ui(12, 12, 340, H - 24)
d.text((34 * S, 34 * S), 'Bouchaud', font=font(15), fill=NAVY)
d.text((34 * S, 58 * S), 'Paris-graphie', font=font(26, True), fill=NAVY)
d.text((34 * S, 98 * S), '%s · %d communes' % (C['nom'], C['nb_communes']), font=font(14), fill=NAVY)
d.rounded_rectangle([34 * S, 130 * S, 330 * S, 164 * S], 4 * S, fill=(255, 255, 255), outline=(200, 210, 220), width=S)
d.text((46 * S, 139 * S), 'Adresse (ex. 1 place de la Mairie, Montreuil)', font=font(13), fill=(120, 140, 160))
d.text((34 * S, 192 * S), 'Âge', font=font(15, True), fill=NAVY)
d.rounded_rectangle([34 * S, 220 * S, 230 * S, 246 * S], 3 * S, fill=NAVY)
d.ellipse([46 * S, 230 * S, 53 * S, 237 * S], fill=(255, 255, 255))
d.text((62 * S, 224 * S), 'Période de construction', font=font(13, True), fill=(255, 255, 255))
d.text((240 * S, 226 * S), 'Apur', font=font(12), fill=(130, 150, 170))
tot = sum(stats.values()) or 1
y = 262
for _, lab, c in PER + [(0, 'Non daté', NONDATE)]:
    d.rectangle([48 * S, y * S, 62 * S, (y + 14) * S], fill=c)
    d.text((72 * S, (y - 2) * S), lab, font=font(13), fill=NAVY)
    v = '%d' % stats.get(c, 0)
    d.text(((330 - 8) * S - d.textlength(v, font=font(11.5)), (y - 1) * S), v, font=font(11.5), fill=(130, 150, 170))
    y += 26
d.text((34 * S, (H - 60) * S), 'Sources et licences · Méthodes de calcul', font=font(12.5, True), fill=NAVY)
d.text((34 * S, (H - 40) * S), '© Bouchaud Architectes · aperçu, données Apur', font=font(11.5), fill=(130, 150, 170))

# minimap : en haut à gauche, à droite du panneau ; fond transparent, bleu nuit à contours blancs, carte courante en bleu clair
NUIT, CLAIR = (16, 42, 67), (146, 190, 228)
mx, my, mw = 364, 12, 150
allg = [shape(m['geometry']) for m in mini]
bx0 = min(g.bounds[0] for g in allg); by0 = min(g.bounds[1] for g in allg); bx1 = max(g.bounds[2] for g in allg); by1 = max(g.bounds[3] for g in allg)
k2 = math.cos(math.radians((by0 + by1) / 2)); s2 = (mw - 20) / ((bx1 - bx0) * k2); mh = (by1 - by0) * s2 + 20
def Q(x, y): return (S * (mx + 10 + (x - bx0) * k2 * s2), S * (my + 10 + (by1 - y) * s2))
for m, g in zip(mini, allg):
    cur = m['properties']['carte'] == CARTE
    for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        d.polygon([Q(*c) for c in p.exterior.coords], fill=CLAIR if cur else NUIT, outline=(255, 255, 255), width=S)
    r = g.representative_point() if m['properties']['carte'] != '75' else g.centroid
    qx, qy = Q(r.x, r.y); t = m['properties']['carte']; f2 = font(11, True)
    d.text((qx - d.textlength(t, font=f2) / 2, qy - 8 * S), t, font=f2, fill=NUIT if cur else (255, 255, 255))

im.resize((W, H), Image.LANCZOS).save(OUT)
print(OUT)
