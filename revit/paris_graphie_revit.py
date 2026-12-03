# -*- coding: utf-8 -*-
"""Paris-graphie pour Revit (Bouchaud Architectes), version 0.1 : PREMIÈRE VERSION, PAS ENCORE ESSAYÉE DANS REVIT.

À lancer depuis Revit, projet ouvert : pyRevit (bouton « Run script » ou extension), RevitPythonShell, ou nœud Python de Dynamo.
Une fenêtre demande une adresse de Paris et un rayon ; le script crée alors, autour de cette adresse :

  - les bâtiments en volumes (une forme directe par emprise de l'Apur, extrudée du sol à la hauteur médiane ;
    en option une seconde forme pour le surcroît jusqu'à la hauteur maximale) ;
  - le terrain (altimétrie RGE ALTI de l'IGN, grille de 10 m) en solide topographique (Revit 2024 et plus)
    ou en surface topographique (versions antérieures) ;
  - les parcelles et le bâti du cadastre (Parcellaire Express de l'IGN) en lignes de modèle, au niveau 0 du projet.

Rien n'est géoréférencé : l'adresse est placée à l'origine (0,0) du projet et le 0 du projet correspond au sol à cette adresse,
arrondi au mètre NGF. Tout est créé dans une seule transaction : un Ctrl+Z annule l'import.

Différences avec la version ArchiCAD (archicad/) : pas de relais avec la page (la zone se choisit par adresse et rayon),
pas de plan 2D en hachures, pas de trottoirs, de gabarits, de coupes ni de nuage de points. Paris seulement.

Compatible IronPython 2.7 et CPython 3 (les deux moteurs de pyRevit) : aucune bibliothèque à installer, le réseau passe par .NET.
Données ouvertes : Apur (ODbL), IGN (Licence Ouverte). Contact : h.bokobza@bouchaudarchitectes.com
"""
import json, math
import clr
clr.AddReference('System')
clr.AddReference('System.Windows.Forms')
clr.AddReference('System.Drawing')
clr.AddReference('RevitAPI')
from System import Uri
from System.Net import WebClient, ServicePointManager, SecurityProtocolType
from System.Text import Encoding
from System.Collections.Generic import List
from System.Windows.Forms import Form, Label, TextBox, CheckBox, Button, DialogResult, FormStartPosition, MessageBox
from System.Drawing import Point, Size
from Autodesk.Revit import DB

VERSION = '0.1'
UA = 'Paris-graphie-Revit/%s (Bouchaud Architectes)' % VERSION
APUR = 'https://carto2.apur.org/apur/rest/services/OPENDATA/EMPRISE_BATIE_PARIS/MapServer/0/query'
GEOCODE = 'https://data.geopf.fr/geocodage/search'
ALTI = 'https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json'
WFS = 'https://data.geopf.fr/wfs/ows'
FT = 0.3048          # Revit travaille en pieds
ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12


# ------------------------------------------------------------------ réseau (par .NET : identique sous IronPython et CPython)
def esc(v): return Uri.EscapeDataString(str(v))

def get(url, params=None):
    if params: url += '?' + '&'.join('%s=%s' % (k, esc(v)) for k, v in params)
    wc = WebClient(); wc.Headers.Add('User-Agent', UA); wc.Encoding = Encoding.UTF8
    return json.loads(wc.DownloadString(url))


# ------------------------------------------------------------------ Lambert 93 (RGF93 / GRS80), comme dans la version ArchiCAD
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


# ------------------------------------------------------------------ géométrie
def area(r):
    """Aire signée : positive pour un anneau qui tourne dans le sens trigonométrique (x à l'est, y au nord)."""
    return sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r))) / 2.0

def inside(pt, ring):
    c = False; x, y = pt
    for i in range(len(ring)):
        x1, y1 = ring[i - 1]; x2, y2 = ring[i]
        if (y2 > y) != (y1 > y) and x < (x1 - x2) * (y - y2) / ((y1 - y2) or 1e-12) + x2: c = not c
    return c

def clean(ring):
    """Anneau sans point de fermeture ni points confondus (2 cm) ; None s'il est dégénéré."""
    r = [(float(p[0]), float(p[1])) for p in ring]
    if len(r) > 1 and r[0] == r[-1]: r = r[:-1]
    o = []
    for p in r:
        if not o or math.hypot(p[0] - o[-1][0], p[1] - o[-1][1]) > 0.02: o.append(p)
    if len(o) > 1 and math.hypot(o[0][0] - o[-1][0], o[0][1] - o[-1][1]) <= 0.02: o.pop()
    return o if len(o) >= 3 and abs(area(o)) > 0.05 else None

def parts(rings):
    """Anneaux d'un bâtiment (sens quelconque) -> [(extérieur en sens trigonométrique, [cours en sens horaire])], cours trouvées par inclusion."""
    rs = [c for c in (clean(r) for r in rings) if c]
    rs.sort(key=lambda r: -abs(area(r)))
    outs = []
    for r in rs:
        host = next((o for o in outs if inside(r[0], o[0]) and abs(area(r)) < abs(area(o[0]))), None)
        if host is not None and not any(inside(r[0], h) for h in host[1]): host[1].append(r)
        else: outs.append([r, []])
    return [(o if area(o) > 0 else o[::-1], [h if area(h) < 0 else h[::-1] for h in hs]) for o, hs in outs]


# ------------------------------------------------------------------ données
def geocode(adresse):
    f = get(GEOCODE, [('q', adresse), ('limit', 1)]).get('features') or []
    if not f: raise Exception(u'Adresse introuvable : %s' % adresse)
    p = f[0]['properties']
    if not str(p.get('citycode', '')).startswith('751'): raise Exception(u'Cette version ne couvre que Paris (adresse trouvée : %s)' % p.get('label'))
    lon, lat = f[0]['geometry']['coordinates']
    return lon, lat, p.get('label') or adresse

def batiments(bb):
    """Emprises bâties de l'Apur dans l'emprise Lambert 93 -> [(anneaux L93, hauteur médiane, hauteur maximale)]."""
    out = []; off = 0
    while True:
        j = get(APUR, [('where', '1=1'), ('geometry', '%.1f,%.1f,%.1f,%.1f' % bb), ('geometryType', 'esriGeometryEnvelope'), ('inSR', 2154),
                       ('spatialRel', 'esriSpatialRelIntersects'), ('outFields', 'h_med,h_max'), ('outSR', 2154), ('orderByFields', 'OBJECTID'),
                       ('resultOffset', off), ('resultRecordCount', 1000), ('f', 'json')])
        fs = j.get('features') or []
        for f in fs:
            a = f.get('attributes') or {}; rings = (f.get('geometry') or {}).get('rings') or []
            if rings: out.append((rings, float(a.get('h_med') or 0), float(a.get('h_max') or 0)))
        if len(fs) < 1000 or off > 20000: return out
        off += len(fs)

def cadastre(bb, couche):
    """Parcelles ('parcelle') ou bâti ('batiment') du Parcellaire Express dans l'emprise -> [anneaux L93]."""
    out = []; start = 0
    while True:
        fs = get(WFS, [('SERVICE', 'WFS'), ('VERSION', '2.0.0'), ('REQUEST', 'GetFeature'), ('TYPENAMES', 'CADASTRALPARCELS.PARCELLAIRE_EXPRESS:' + couche),
                       ('SRSNAME', 'EPSG:2154'), ('BBOX', '%.2f,%.2f,%.2f,%.2f,urn:ogc:def:crs:EPSG::2154' % bb), ('OUTPUTFORMAT', 'application/json'),
                       ('COUNT', 1000), ('STARTINDEX', start)]).get('features') or []
        for f in fs:
            g = f.get('geometry') or {}
            polys = g.get('coordinates', []) if g.get('type') == 'MultiPolygon' else [g.get('coordinates', [])] if g.get('type') == 'Polygon' else []
            out += [r for poly in polys for r in poly]
        if len(fs) < 1000 or start > 20000: return out
        start += 1000

def altitudes(pts93):
    """Sol en m NGF (RGE ALTI de l'IGN) en chaque point Lambert 93 ; None quand le service ne répond pas."""
    res = []
    for i in range(0, len(pts93), 100):
        ll = [wgs(x, y) for x, y in pts93[i:i + 100]]
        try:
            zs = get(ALTI, [('lon', '|'.join('%.6f' % a for a, _ in ll)), ('lat', '|'.join('%.6f' % b for _, b in ll)),
                            ('resource', 'ign_rge_alti_wld'), ('zonly', 'true')]).get('elevations') or []
        except Exception: zs = []
        zs = [z if isinstance(z, (int, float)) and z > -1000 else None for z in zs]
        res += zs + [None] * (len(ll) - len(zs))
    return res


# ------------------------------------------------------------------ fenêtre de saisie
def demander():
    f = Form(); f.Text = 'Paris-graphie pour Revit ' + VERSION; f.ClientSize = Size(420, 250); f.StartPosition = FormStartPosition.CenterScreen
    def lab(t, y):
        l = Label(); l.Text = t; l.Location = Point(12, y); l.Size = Size(396, 18); f.Controls.Add(l)
    def box(t, y):
        b = TextBox(); b.Text = t; b.Location = Point(12, y); b.Size = Size(396, 22); f.Controls.Add(b); return b
    def chk(t, y, on=True):
        c = CheckBox(); c.Text = t; c.Checked = on; c.Location = Point(12, y); c.Size = Size(396, 20); f.Controls.Add(c); return c
    lab(u'Adresse à Paris (elle devient l\'origine du projet)', 10); a = box('', 30)
    lab(u'Rayon autour de l\'adresse, en mètres (300 au plus)', 60); r = box('100', 80)
    cb = chk(u'Bâtiments en volumes (hauteur médiane)', 112); cm = chk(u'Surcroît jusqu\'à la hauteur maximale', 134, False)
    ct = chk('Terrain (IGN, pas de 10 m)', 156); cp = chk(u'Parcelles et bâti du cadastre (lignes de modèle)', 178)
    ok = Button(); ok.Text = 'Importer'; ok.Location = Point(308, 212); ok.DialogResult = DialogResult.OK; f.Controls.Add(ok); f.AcceptButton = ok
    if f.ShowDialog() != DialogResult.OK or not a.Text.strip(): return None
    try: rayon = max(20.0, min(300.0, float(r.Text.replace(',', '.'))))
    except Exception: rayon = 100.0
    return {'adresse': a.Text.strip(), 'rayon': rayon, 'bati': cb.Checked, 'max': cm.Checked, 'terrain': ct.Checked, 'cadastre': cp.Checked}


# ------------------------------------------------------------------ Revit
def document():
    try: return __revit__.ActiveUIDocument.Document, None          # pyRevit, RevitPythonShell
    except NameError:
        clr.AddReference('RevitServices')                           # Dynamo
        from RevitServices.Persistence import DocumentManager
        from RevitServices.Transactions import TransactionManager
        return DocumentManager.Instance.CurrentDBDocument, TransactionManager.Instance

def xyz(x, y, z=0.0): return DB.XYZ(x / FT, y / FT, z / FT)

def boucle(r, z):
    cl = DB.CurveLoop()
    for i in range(len(r)): cl.Append(DB.Line.CreateBound(xyz(r[i][0], r[i][1], z), xyz(r[(i + 1) % len(r)][0], r[(i + 1) % len(r)][1], z)))
    return cl

def volume(doc, cat, outer, holes, z0, z1, nom):
    loops = List[DB.CurveLoop]()
    for r in [outer] + holes: loops.Add(boucle(r, z0))
    solide = DB.GeometryCreationUtilities.CreateExtrusionGeometry(loops, DB.XYZ.BasisZ, (z1 - z0) / FT)
    ds = DB.DirectShape.CreateElement(doc, cat)
    g = List[DB.GeometryObject](); g.Add(solide); ds.SetShape(g); ds.Name = nom
    return ds

def style_de_ligne(doc, nom):
    """Style de ligne « PG - … » (sous-catégorie des lignes), créé au besoin ; None si Revit le refuse."""
    try:
        lignes = doc.Settings.Categories.get_Item(DB.BuiltInCategory.OST_Lines)
        sub = lignes.SubCategories.get_Item(nom) if lignes.SubCategories.Contains(nom) else doc.Settings.Categories.NewSubcategory(lignes, nom)
        return sub.GetGraphicsStyle(DB.GraphicsStyleType.Projection)
    except Exception: return None

def lignes(doc, plan, anneaux, style):
    n = 0
    for r in anneaux:
        for i in range(len(r)):
            a, b = r[i], r[(i + 1) % len(r)]
            if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.02: continue
            try:
                c = doc.Create.NewModelCurve(DB.Line.CreateBound(xyz(a[0], a[1]), xyz(b[0], b[1])), plan)
                if style is not None: c.LineStyle = style
                n += 1
            except Exception: pass
    return n

def terrain(doc, pts):
    """Solide topographique (2024 et plus) ou surface topographique (avant) passant par les points [(x, y, z) en mètres]."""
    P = List[DB.XYZ]()
    for x, y, z in pts: P.Add(xyz(x, y, z))
    if hasattr(DB, 'Toposolid'):
        typ = DB.FilteredElementCollector(doc).OfClass(DB.ToposolidType).FirstElementId()
        niv = DB.FilteredElementCollector(doc).OfClass(DB.Level).FirstElementId()
        return DB.Toposolid.Create(doc, P, typ, niv)
    return DB.Architecture.TopographySurface.Create(doc, P)


def main():
    q = demander()
    if not q: return
    doc, tm = document()
    lon, lat, label = geocode(q['adresse'])
    ox, oy = l93(lon, lat); R = q['rayon']; bb = (ox - R, oy - R, ox + R, oy + R)
    z0 = altitudes([(ox, oy)])[0]
    if z0 is None: raise Exception(u'Altimétrie IGN injoignable : réessayer plus tard')
    z0 = float(round(z0))
    loc = lambda r: [(p[0] - ox, p[1] - oy) for p in r]
    B = batiments(bb) if (q['bati'] or q['max']) else []
    # sol sous chaque bâtiment : altitude IGN au premier sommet de l'emprise
    sols = altitudes([(b[0][0][0][0], b[0][0][0][1]) for b in B]) if B else []
    T = []
    if q['terrain']:
        n = int(2 * R / 10) + 1; g = [(ox - R + i * 10.0, oy - R + j * 10.0) for j in range(n) for i in range(n)]
        T = [(x - ox, y - oy, z - z0) for (x, y), z in zip(g, altitudes(g)) if z is not None]
    C = {}
    if q['cadastre']:
        for couche, nom in (('parcelle', 'PG - Parcelles'), ('batiment', u'PG - Bâti cadastral')):
            try: C[nom] = [c for c in (clean(loc(r)) for r in cadastre(bb, couche)) if c]
            except Exception as e: print(u'%s non chargé (cadastre IGN injoignable : %s)' % (nom, e))
    bilan = {'bati': 0, 'refus': 0, 'lignes': 0, 'terrain': False}
    if tm: tm.EnsureInTransaction(doc)
    else: tr = DB.Transaction(doc, 'Import Paris-graphie'); tr.Start()
    try:
        cat = DB.ElementId(DB.BuiltInCategory.OST_Mass)
        if not DB.DirectShape.IsValidCategoryId(cat, doc): cat = DB.ElementId(DB.BuiltInCategory.OST_GenericModel)
        for (rings, hmed, hmax), sol in zip(B, sols):
            zs = (sol if sol is not None else z0) - z0
            for outer, holes in parts([loc(r) for r in rings]):
                try:
                    if q['bati'] and hmed > 0.5: volume(doc, cat, outer, holes, zs, zs + hmed, u'PG - Bâti (hauteur médiane)'); bilan['bati'] += 1
                    if q['max'] and hmax > hmed + 0.5: volume(doc, cat, outer, holes, zs + max(hmed, 0), zs + hmax, u'PG - Bâti (surcroît)')
                except Exception: bilan['refus'] += 1        # emprise que Revit refuse (contour qui se recoupe, arête trop courte)
        if len(T) >= 3:
            try: terrain(doc, T); bilan['terrain'] = True
            except Exception as e: print(u'Terrain non créé : %s' % e)
        if C:
            plan = DB.SketchPlane.Create(doc, DB.Plane.CreateByNormalAndOrigin(DB.XYZ.BasisZ, DB.XYZ.Zero))
            for nom, anneaux in C.items(): bilan['lignes'] += lignes(doc, plan, anneaux, style_de_ligne(doc, nom))
        if tm: tm.TransactionTaskDone()
        else: tr.Commit()
    except Exception:
        if not tm: tr.RollBack()
        raise
    MessageBox.Show(u'%s\nOrigine du projet : cette adresse ; 0 du projet : %d m NGF.\n\n%d volumes de bâtiments (%d emprises refusées par Revit)\n'
                    u'Terrain : %s\n%d lignes de cadastre' % (label, z0, bilan['bati'], bilan['refus'], u'créé' if bilan['terrain'] else u'non créé', bilan['lignes']),
                    'Paris-graphie pour Revit')


main()
