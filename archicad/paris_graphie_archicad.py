#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["laspy", "lazrs", "requests", "pillow"]
# ///
# (en-tête lu par uv, qui lance les scripts de la palette Tapir : il installe Python et les bibliothèques du nuage de points)
"""Paris-graphie pour ArchiCAD (Bouchaud Architectes).

Lancé depuis la palette Tapir d'ArchiCAD (ou en double-cliquant le lanceur), ce relais ouvre Paris-graphie dans le navigateur,
en « mode ArchiCAD » : la page est servie depuis cet ordinateur (127.0.0.1), et ce que l'on choisit d'importer
(plan 2D d'une zone, bâtiments en dalles, terrain, trottoirs et terre-pleins en maillages, gabarits, coupes) est envoyé ici puis créé
dans le projet ouvert par l'add-on Tapir, avec le statut de rénovation « Existant ». Tout le 3D est posé sur l'étage 0
(à sa hauteur réelle par décalage en Z) en surface « PG - Maquette blanche ». Le nuage de points LiDAR HD de l'IGN est
préparé en tâche de fond (laspy et lazrs installés sans rien demander) et placé en objet GDL qui lit le fichier
de points depuis la bibliothèque incorporée : ni conversion, ni fenêtre. Les gabarits-enveloppes sur voie du PLU sont
créés en profils complexes (murs à profil).

Calques : un calque par élément importé (« PG - Emprises bâties », « PG - Parcelles », « PG - Terrain »…), rangés dans un
dossier de calques « Paris-graphie » (ArchiCAD 26 et plus ; en 25, les calques restent à la racine).
Plan 2D : emprises bâties, trottoirs, terre-pleins et canopée en hachures pleines, arbres, parcelles (cadastre IGN) et calques affichés,
dans la feuille de travail que l'on choisit au moment de l'import (nouvelle, existante, ou plan d'étage).
Trottoirs et terre-pleins : plan de voirie de la Ville de Paris, téléchargé par ce relais pour la zone.

Prérequis : ArchiCAD 25 ou plus récent avec l'add-on Tapir, Python 3 (bibliothèque standard ; laspy et lazrs pour le LiDAR seulement).
Données ouvertes : Apur (ODbL), Ville de Paris, IGN (Licence Ouverte), BAN. Contact : h.bokobza@bouchaudarchitectes.com
"""
import json, math, re, subprocess, sys, threading, urllib.error, urllib.parse, urllib.request
from datetime import date

VERSION = '3.0'
UA = {'User-Agent': 'Paris-graphie-ArchiCAD/%s (Bouchaud Architectes)' % VERSION}
APUR = 'https://carto2.apur.org/apur/rest/services/OPENDATA/EMPRISE_BATIE_PARIS/MapServer/0/query'
GEOCODE = 'https://data.geopf.fr/geocodage/search'
ALTI = 'https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json'
WFS = 'https://data.geopf.fr/wfs/ows'
SITE = 'https://paris-graphie.bouchaudarchitectes.com'
FOLDER = 'Paris-graphie'        # dossier de calques
L_BATI, L_BATIMAX, L_TERRAIN = 'PG - Bâti 3D (hauteur médiane)', 'PG - Bâti 3D (surcroît jusqu\'à la hauteur maximale)', 'PG - Terrain'
L_PARC, L_PARC_TXT = 'PG - Parcelles', 'PG - Parcelles - numéros'
WHITE = 'PG - Maquette blanche'  # surface de tous les éléments 3D
DXF_NAMES = {'BATI': 'Emprises bâties', 'BATI_HORS_FILTRE': 'Emprises bâties - hors filtre', 'SEINE_ET_CANAUX': 'Seine et canaux',
             'LIMITES_ARRONDISSEMENTS': 'Limites des arrondissements', 'LIMITES_QUARTIERS': 'Limites des quartiers',
             'NOMS_QUARTIERS': 'Noms des quartiers', 'NOMS_DE_RUES': 'Noms de rues', 'NUMEROS': 'Numéros', 'PLAN_PARCELLES': 'Parcelles',
             'PLAN_PARCELLES_NUMEROS': 'Parcelles - numéros', 'VEG_ARBRES': 'Végétation - arbres', 'PLAN_BATI_CADASTRAL': 'Bâti cadastral'}

def layer_name(dxf_layer, prefix='PG - '):
    """Nom de calque ArchiCAD lisible pour un calque du DXF de Paris-graphie."""
    n = dxf_layer or 'Divers'
    if n in DXF_NAMES: return prefix + DXF_NAMES[n]
    if n.startswith('BATI_'): return prefix + 'Emprises bâties - ' + n[5:].replace('_', ' ')
    n = n.replace('_', ' ').strip()
    return (prefix + n[:1].upper() + n[1:].lower())[:120]

# ------------------------------------------------------------------ réseau
def get(url, data=None, timeout=60):
    rq = urllib.request.Request(url, data=data, headers=dict(UA, **({'Content-Type': 'application/json'} if data else {})))
    with urllib.request.urlopen(rq, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))

# ------------------------------------------------------------------ Lambert 93 (RGF93 / GRS80)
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
def area(ring): return sum(ring[i][0] * ring[i - 1][1] - ring[i - 1][0] * ring[i][1] for i in range(len(ring))) / 2

def inside(pt, ring):
    c = False; x, y = pt
    for i in range(len(ring)):
        x1, y1 = ring[i - 1]; x2, y2 = ring[i]
        if (y2 > y) != (y1 > y) and x < (x1 - x2) * (y - y2) / ((y1 - y2) or 1e-12) + x2: c = not c
    return c

def clean(ring):
    r = [tuple(p[:2]) for p in ring]
    if len(r) > 1 and r[0] == r[-1]: r = r[:-1]
    o = []
    for p in r:
        if not o or math.hypot(p[0] - o[-1][0], p[1] - o[-1][1]) > 0.02: o.append(p)
    return o if len(o) >= 3 and abs(area(o)) > 0.05 else None

def parts(rings):
    """Anneaux ESRI -> [(extérieur CCW, [trous CW])]."""
    rs = [c for c in (clean(r) for r in rings) if c]
    outs = [r for r in rs if area(r) < 0] or rs        # ESRI : extérieurs dans le sens horaire
    holes = [r for r in rs if r not in outs]
    res = []
    for o in outs:
        o = o[::-1] if area(o) < 0 else o
        hs = [h[::-1] if area(h) > 0 else h for h in holes if inside(h[0], o)]
        res.append((o, hs))
    return res

def prism(outer, holes, z0, z1):
    """Corps de Morph fermé : extrusion verticale d'un polygone (avec trous) entre z0 et z1."""
    V = []; P = []
    def ring_ids(r, z):
        i0 = len(V); V.extend({'x': round(a, 3), 'y': round(b, 3), 'z': round(z, 3)} for a, b in r); return list(range(i0, i0 + len(r)))
    loops = [outer] + holes
    top = [ring_ids(r, z1) for r in loops]; bot = [ring_ids(r, z0) for r in loops]
    P.append({'vertexIds': top[0], **({'holes': [{'vertexIds': h} for h in top[1:]]} if holes else {})})
    P.append({'vertexIds': bot[0][::-1], **({'holes': [{'vertexIds': h[::-1]} for h in bot[1:]]} if holes else {})})
    for t, b in zip(top, bot):
        n = len(t)
        for i in range(n):
            j = (i + 1) % n
            P.append({'vertexIds': [b[i], b[j], t[j], t[i]]})
    return {'vertices': V, 'polygons': P}

def terrain_body(xs, ys, Z, zbot):
    """Galette de terrain fermée : dessus triangulé sur la grille, dessous plat à zbot, quatre côtés."""
    nx, ny = len(xs), len(ys); V = []; P = []
    idx = lambda i, j: j * nx + i
    for j in range(ny):
        for i in range(nx): V.append({'x': round(xs[i], 3), 'y': round(ys[j], 3), 'z': round(Z[j][i], 3)})
    for j in range(ny - 1):
        for i in range(nx - 1):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            P.append({'vertexIds': [a, b, c]}); P.append({'vertexIds': [a, c, d]})
    nb = len(V)
    edge = [idx(i, 0) for i in range(nx)] + [idx(nx - 1, j) for j in range(1, ny)] + [idx(i, ny - 1) for i in range(nx - 2, -1, -1)] + [idx(0, j) for j in range(ny - 2, 0, -1)]
    for k in edge: V.append({'x': V[k]['x'], 'y': V[k]['y'], 'z': round(zbot, 3)})
    m = len(edge)
    P.append({'vertexIds': [nb + k for k in range(m)][::-1]})
    for k in range(m):
        k2 = (k + 1) % m
        P.append({'vertexIds': [nb + k, nb + k2, edge[k2], edge[k]]})
    return {'vertices': V, 'polygons': P}

def terrain_mesh(xs, ys, Z, zbot, layer):
    """Maillage ArchiCAD (Mesh) : contour de la grille en 3D, puis chaque rangée intérieure en ligne de niveau ; corps plein jusque sous le point le plus bas."""
    nx, ny = len(xs), len(ys)
    pt = lambda i, j: {'x': round(xs[i], 3), 'y': round(ys[j], 3), 'z': round(Z[j][i] - zbot, 3)}
    edge = [pt(i, 0) for i in range(nx)] + [pt(nx - 1, j) for j in range(1, ny)] + [pt(i, ny - 1) for i in range(nx - 2, -1, -1)] + [pt(0, j) for j in range(ny - 2, 0, -1)]
    subs = [{'coordinates': [pt(i, j) for i in range(1, nx - 1)]} for j in range(1, ny - 1)] if nx > 3 else []
    m = {'level': round(zbot, 3), 'skirtType': 'SolidBodyWithSkirt', 'skirtLevel': 0.5, 'polygonCoordinates': edge, 'id': 'PG-terrain'}
    if subs: m['sublines'] = subs
    if layer: m['layerIndex'] = layer
    return m

def slab(outer, holes, z0, z1, layer, ident):
    """Dalle de base (homogène) : emprise extrudée de z0 à z1, plan de référence en bas."""
    c2 = lambda r: [{'x': round(a, 3), 'y': round(b, 3)} for a, b in r]
    s = {'level': round(z0, 3), 'thickness': round(z1 - z0, 3), 'structureType': 'Basic', 'referencePlaneLocation': 'Bottom',
         'polygonCoordinates': c2(outer), 'id': ident}
    if holes: s['holes'] = [{'polygonCoordinates': c2(h)} for h in holes]
    if layer: s['layerIndex'] = layer
    return s

# ------------------------------------------------------------------ ArchiCAD (API JSON + Tapir)
class AC:
    PORT = None         # port donné par la palette Tapir, sinon recherché
    def __init__(self, port=None):
        self.port = port or AC.PORT or self.find()
    @staticmethod
    def raw(port, cmd, params=None, timeout=120):
        body = {'command': cmd}
        if params is not None: body['parameters'] = params
        rq = urllib.request.Request('http://127.0.0.1:%d' % port, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(rq, timeout=timeout) as r: return json.loads(r.read().decode('utf-8'))
    def find(self):
        for p in range(19723, 19744):
            try:
                if self.raw(p, 'API.IsAlive', timeout=2).get('result', {}).get('isAlive'): return p
            except Exception: pass
        raise RuntimeError('ArchiCAD introuvable : ouvrez un projet dans ArchiCAD (avec l\'add-on Tapir) puis relancez')
    def tapir(self, name, params):
        r = self.raw(self.port, 'API.ExecuteAddOnCommand', {'addOnCommandId': {'commandNamespace': 'TapirCommand', 'commandName': name}, 'addOnCommandParameters': params})
        if not r.get('succeeded'): raise RuntimeError('%s : %s' % (name, r.get('error', r)))
        res = r['result']['addOnCommandResponse']
        if isinstance(res, dict) and res.get('success') is False: raise RuntimeError('%s : %s' % (name, res.get('error', res)))
        return res
    def layers(self, names):
        """Crée (ou retrouve, affichés et déverrouillés) les calques, les range dans le dossier « Paris-graphie » et renvoie {nom: index}."""
        names = sorted(set(names))
        if not names: return {}
        self.tapir('CreateLayers', {'layerDataArray': [{'name': n, 'isHidden': False, 'isLocked': False} for n in names], 'overwriteExisting': True})
        at = self.tapir('GetAttributesByType', {'attributeType': 'Layer'}).get('attributes', [])
        mine = [a for a in at if a.get('name') in names]
        try:            # dossiers d'attributs : ArchiCAD 26 et plus, Tapir 1.8.1 et plus ; sinon les calques restent à la racine
            move = [{'attributeId': a['attributeId']} for a in mine if a.get('attributeId') and a.get('folderPath') != [FOLDER]]
            if move:
                self.tapir('CreateAttributeFolders', {'attributeFolders': [{'attributeType': 'Layer', 'path': [FOLDER]}]})
                self.tapir('MoveAttributesAndFolders', {'attributeIds': move, 'targetFolder': {'attributeType': 'Layer', 'path': [FOLDER]}})
        except Exception as e: print('Calques laissés à la racine (dossier impossible : %s)' % e)
        return {a['name']: int(a['index']) for a in mine}
    created = None      # identifiants des éléments créés pendant un import (pour le statut de rénovation)
    def keep(self, res):
        if self.created is not None and isinstance(res, dict):
            self.created.extend(e['elementId'] for e in res.get('elements', []) if isinstance(e, dict) and e.get('elementId'))
        return res
    def to_folder(self, attr_type, ids):
        """Range des attributs (calques, profils, surfaces) dans le dossier « Paris-graphie » de leur type (ArchiCAD 26 et plus)."""
        ids = [{'attributeId': i} for i in ids if i]
        if not ids: return
        try:
            self.tapir('CreateAttributeFolders', {'attributeFolders': [{'attributeType': attr_type, 'path': [FOLDER]}]})
            self.tapir('MoveAttributesAndFolders', {'attributeIds': ids, 'targetFolder': {'attributeType': attr_type, 'path': [FOLDER]}})
        except Exception as e: print('%s laissés à la racine (%s)' % (attr_type, e))
    def batch(self, cmd, key, items, size, extra=None):
        """Crée des éléments par lots ; un lot refusé est repris élément par élément. Renvoie (créés, refusés, première erreur)."""
        ok = ko = 0; err = None
        for i in range(0, len(items), size):
            chunk = items[i:i + size]
            try: self.keep(self.tapir(cmd, dict({key: chunk}, **(extra or {})))); ok += len(chunk)
            except Exception:
                for it in chunk:
                    try: self.keep(self.tapir(cmd, dict({key: [it]}, **(extra or {})))); ok += 1
                    except Exception as e: ko += 1; err = err or str(e)
        return ok, ko, err
    def set_existing(self):
        """Statut de rénovation « Existant » pour tout ce que l'import a créé. Renvoie le nombre d'éléments passés en Existant."""
        ids = self.created or []
        if not ids: return 0
        try:
            names = {'existing', 'existant', 'bestand', 'esistente', 'existente', 'bestaand', 'istniejący', 'stávající', 'meglévő', 'существующий'}
            try:
                loc = self.tapir('GetRenovationStatusNames', {})          # ArchiCAD 27 et plus : nom localisé du statut
                for s in loc.get('renovationStatuses', []) or []:
                    if s.get('status') == 'Existing' and s.get('name'): names.add(s['name'].lower())
            except Exception: pass
            cat = next(c for c in self.tapir('GetElementCategories', {}).get('categories', []) if c.get('type') == 'RenovationStatus')
            val = next(v for v in cat.get('values', []) if (v.get('name') or '').strip().lower() in names)
        except StopIteration:
            print('Statut « Existant » introuvable dans ce projet : statut de rénovation laissé tel quel'); return 0
        except Exception as e:
            print('Statut de rénovation non modifié (%s)' % e); return 0
        n = 0
        for i in range(0, len(ids), 500):
            items = [{'elementId': e, 'type': 'RenovationStatus', 'categoryValueId': val['categoryValueId']} for e in ids[i:i + 500]]
            try:
                r = self.tapir('SetCategoryValuesOfElements', {'elementCategoryValues': items})
                n += sum(1 for x in r.get('executionResults', []) if x.get('success'))
            except Exception as e: print('Statut de rénovation refusé pour %d éléments (%s)' % (len(items), e))
        return n
    def story0(self):
        """Altitude de l'étage 0 du projet (le 0 des maillages, dont le niveau se compte depuis leur étage)."""
        if not hasattr(self, '_s0'):
            self._s0 = 0.0
            try:
                for s in self.tapir('GetStories', {}).get('stories', []):
                    if s.get('index') == 0: self._s0 = float(s.get('level', 0.0))
            except Exception: pass
        return self._s0
    def white(self):
        """Surface « PG - Maquette blanche » (créée au besoin) : identifiant d'attribut, ou None."""
        if not hasattr(self, '_white'):
            self._white = None
            find = lambda: next((a['attributeId'] for a in self.tapir('GetAttributesByType', {'attributeType': 'Surface'}).get('attributes', [])
                                 if a.get('name') == WHITE and a.get('attributeId')), None)
            try:
                self._white = find()
                if not self._white:
                    w = {'red': 0.94, 'green': 0.94, 'blue': 0.93}
                    self.tapir('CreateSurfaces', {'surfaceDataArray': [{'name': WHITE, 'materialType': 'Matte', 'ambientReflection': 80, 'diffuseReflection': 85,
                                                                        'specularReflection': 0, 'transparency': 0, 'surfaceColor': w}], 'overwriteExisting': False})
                    self._white = find()
            except Exception as e: print('Surface maquette blanche non créée (%s)' % e)
        return self._white
    def model3d(self, d, kind):
        """Élément 3D posé sur l'étage 0 (sa hauteur réelle donnée en décalage) et habillé de la surface blanche."""
        d['floorIndex'] = 0
        if kind == 'mesh': d['level'] = round(d['level'] - self.story0(), 3)
        w = self.white()
        if w:
            if kind == 'morph': d['surfaceId'] = w
            else:
                for k in ('topMaterial', 'sideMaterial', 'bottomMaterial'): d[k] = {'overridden': True, 'attributeId': w}
        return d
    def create3d(self, cmd, key, items, size):
        """Comme batch ; si tout est refusé, nouvel essai sans la surface blanche (versions de Tapir qui ne la connaissent pas)."""
        ok, ko, err = self.batch(cmd, key, items, size)
        if ok == 0 and ko:
            bare = [{k: v for k, v in d.items() if k not in ('topMaterial', 'sideMaterial', 'bottomMaterial', 'surfaceId')} for d in items]
            ok, ko, err2 = self.batch(cmd, key, bare, size)
            if ok: print('%s : surface blanche refusée (%s), éléments créés sans elle' % (cmd, err))
            err = err2 or err
        return ok, ko, err
    def solid_fill(self):
        """Motif de hachure plein du projet (nom selon la langue d'ArchiCAD), ou None."""
        if not hasattr(self, '_solid'):
            self._solid = None
            try:
                for a in self.tapir('GetAttributesByType', {'attributeType': 'Fill'}).get('attributes', []):
                    n = (a.get('name') or '').lower()
                    if any(k in n for k in ('solid', 'plein', 'vollfl', 'voll ', 'pieno', 'sólid', 'massief', 'pełn')) and a.get('attributeId'):
                        self._solid = a['attributeId']; break
            except Exception: pass
        return self._solid
    def worksheets(self):
        """[(nom, databaseId)] des feuilles de travail du projet ([] si la commande manque dans une ancienne version de Tapir)."""
        try: r = self.tapir('GetDatabases', {'types': ['Worksheet']})
        except Exception: return []
        return [((d.get('referenceId') + ' ' if d.get('referenceId') else '') + (d.get('name') or '?'), d['databaseId'])
                for d in r.get('databases', []) if d.get('databaseId')]
    def new_worksheet(self, name):
        r = self.tapir('CreateWorksheets', {'worksheetsData': [{'name': name[:120], 'referenceId': 'PG'}]})
        ws = (r.get('databases') or r.get('worksheets') or r.get('results') or [r])[0]
        db = ws.get('databaseId') or ws.get('worksheet', {}).get('databaseId')
        if not db: raise RuntimeError('feuille de travail créée, mais sans identifiant de base renvoyé : %s' % json.dumps(r)[:300])
        return db

# ------------------------------------------------------------------ DXF (exports de Paris-graphie) -> primitives
def dxf_parse(txt):
    """POLYLINE/VERTEX, LWPOLYLINE, LINE et TEXT d'un DXF R12 -> (polylignes [(pts, fermé, calque)], textes [(x, y, h, texte, angle°, calque)])."""
    L = txt.replace('\r\n', '\n').split('\n'); pairs = [(L[i].strip(), L[i + 1]) for i in range(0, len(L) - 1, 2)]
    polys, texts = [], []; i = 0; n = len(pairs)
    def ent(i):
        d = {}; j = i + 1
        while j < n and pairs[j][0] != '0':
            d.setdefault(pairs[j][0], []).append(pairs[j][1]); j += 1
        return d, j
    while i < n:
        c, v = pairs[i]
        if c != '0': i += 1; continue
        if v == 'POLYLINE':
            d, i = ent(i); pts = []; closed = int((d.get('70') or ['0'])[0]) & 1; lay = (d.get('8') or [''])[0]
            while i < n and pairs[i] == ('0', 'VERTEX'):
                dv, i = ent(i)
                try: pts.append((float(dv['10'][0]), float(dv['20'][0])))
                except (KeyError, ValueError): pass
            if i < n and pairs[i] == ('0', 'SEQEND'): _, i = ent(i)
            if len(pts) >= 2: polys.append((pts, bool(closed), lay))
        elif v == 'LINE':
            d, i = ent(i)
            try: polys.append(([(float(d['10'][0]), float(d['20'][0])), (float(d['11'][0]), float(d['21'][0]))], False, (d.get('8') or [''])[0]))
            except (KeyError, ValueError): pass
        elif v == 'TEXT':
            d, i = ent(i)
            try: texts.append((float(d['10'][0]), float(d['20'][0]), float((d.get('40') or ['1'])[0]), d['1'][0], float((d.get('50') or ['0'])[0]), (d.get('8') or [''])[0]))
            except (KeyError, ValueError): pass
        else: i += 1
    return polys, texts

def parts_local(rings):
    """Anneaux d'un bâtiment (sens quelconque) -> [(extérieur CCW, [trous CW])], trous trouvés par inclusion."""
    rs = [c for c in (clean(r) for r in rings) if c]
    rs.sort(key=lambda r: -abs(area(r)))
    outs = []
    for r in rs:
        host = next((o for o in outs if inside(r[0], o[0]) and abs(area(r)) < abs(area(o[0]))), None)
        if host is not None and not any(inside(r[0], h) for h in host[1]): host[1].append(r)
        else: outs.append([r, []])
    res = []
    for o, hs in outs:
        o = o if area(o) > 0 else o[::-1]
        res.append((o, [h if area(h) < 0 else h[::-1] for h in hs]))
    return res

TEXT_MM = 5.0       # hauteur des textes : 1 m de hauteur dans le DXF -> 5 mm sur le papier
SKIP_2D = ('CADRE_ZONE', 'INFO')

# ------------------------------------------------------------------ données du site Paris-graphie (mêmes fichiers que la carte)
# Les fichiers sont compressés (gzip) et en coordonnées locales de la carte : mètres depuis (lon0, lat0), en projection équirectangulaire.
_SITE = {}

def site_file(name, max_bytes=None):
    """Fichier du site, décompressé ; max_bytes : seulement le début (en-tête d'un gros fichier)."""
    import gzip, zlib
    if name in _SITE and max_bytes is None: return _SITE[name]
    h = dict(UA, **({'Range': 'bytes=0-%d' % (max_bytes - 1)} if max_bytes else {}))
    with urllib.request.urlopen(urllib.request.Request(SITE + '/' + name, headers=h), timeout=120) as r: raw = r.read()
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw) if not max_bytes else zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(raw)
    if max_bytes is None: _SITE[name] = raw
    return raw

def site_frame():
    """(lon0, lat0, kx) : origine et échelle du repère local de la carte."""
    import struct
    if 'frame' not in _SITE:
        b = site_file('data.json', 262144); hl = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + hl])
        _SITE['frame'] = (h['lon0'], h['lat0'], 111320 * math.cos(math.radians(h['lat0'])))
    return _SITE['frame']

def site_to_l93(x, y):
    lon0, lat0, kx = site_frame()
    return l93(lon0 + x / kx, lat0 + y / 110574)

def l93_to_site(x, y):
    lon0, lat0, kx = site_frame(); lon, lat = wgs(x, y)
    return (lon - lon0) * kx, (lat - lat0) * 110574

def site_mnt():
    """Relief de la carte (grille de 10 m, m NGF), celui de la coupe de Paris-graphie : (en-tête, valeurs en décimètres)."""
    import struct, array
    if 'mnt' not in _SITE:
        b = site_file('mnt.json'); hl = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + hl])
        q = array.array('H'); q.frombytes(b[4 + hl:4 + hl + 2 * h['nx'] * h['ny']])
        if sys.byteorder != 'little': q.byteswap()
        _SITE['mnt'] = (h, q)
    return _SITE['mnt']

def mnt_at(x93, y93):
    """Sol en m NGF en un point Lambert 93, interpolé sur la grille de la carte (comme mntAt dans la page), ou None hors grille."""
    h, q = site_mnt(); x, y = l93_to_site(x93, y93)
    fx, fy = (x - h['x0']) / h['r'], (y - h['y0']) / h['r']
    if not (0 <= fx <= h['nx'] - 1 and 0 <= fy <= h['ny'] - 1): return None
    i = max(0, min(h['nx'] - 2, int(fx))); j = max(0, min(h['ny'] - 2, int(fy))); u = min(1, max(0, fx - i)); v = min(1, max(0, fy - j))
    g = lambda a, b: q[b * h['nx'] + a] / 10
    return g(i, j) * (1 - u) * (1 - v) + g(i + 1, j) * u * (1 - v) + g(i, j + 1) * (1 - u) * v + g(i + 1, j + 1) * u * v

def site_overlay(oid, bbox):
    """Calque superposé de la carte (ov_<id>.json) dans l'emprise Lambert 93 -> [(classe, libellé, anneaux L93)]."""
    j = json.loads(site_file('ov_%s.json' % oid))
    c = [l93_to_site(x, y) for x, y in ((bbox[0], bbox[1]), (bbox[2], bbox[1]), (bbox[2], bbox[3]), (bbox[0], bbox[3]))]
    X0, Y0, X1, Y1 = min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c)
    out = []
    for f in j.get('f', []):
        rings = []
        for p in f[2]:
            x, y = p[0], p[1]; r = [(x / 10, y / 10)]
            for k in range(2, len(p) - 1, 2): x += p[k]; y += p[k + 1]; r.append((x / 10, y / 10))
            rings.append(r)
        xs = [pt[0] for r in rings for pt in r]; ys = [pt[1] for r in rings for pt in r]
        if not xs or max(xs) < X0 or min(xs) > X1 or max(ys) < Y0 or min(ys) > Y1: continue
        out.append((f[0], f[1], [[site_to_l93(*pt) for pt in r] for r in rings]))
    return out

# ------------------------------------------------------------------ parcelles (cadastre IGN, Parcellaire Express)
def cadastral_buildings(bbox):
    """Bâti du plan cadastral (DGFiP, Parcellaire Express de l'IGN) qui touche la zone -> [(anneaux L93, type)]."""
    x0, y0, x1, y1 = bbox; out = []; start = 0
    while True:
        q = urllib.parse.urlencode({'SERVICE': 'WFS', 'VERSION': '2.0.0', 'REQUEST': 'GetFeature', 'TYPENAMES': 'CADASTRALPARCELS.PARCELLAIRE_EXPRESS:batiment',
                                    'SRSNAME': 'EPSG:2154', 'BBOX': '%.2f,%.2f,%.2f,%.2f,urn:ogc:def:crs:EPSG::2154' % (x0, y0, x1, y1),
                                    'OUTPUTFORMAT': 'application/json', 'COUNT': 1000, 'STARTINDEX': start})
        fs = get(WFS + '?' + q).get('features', [])
        for f in fs:
            g = f.get('geometry') or {}
            polys = g.get('coordinates', []) if g.get('type') == 'MultiPolygon' else [g.get('coordinates', [])] if g.get('type') == 'Polygon' else []
            rings = [[(c[0], c[1]) for c in r] for poly in polys for r in poly]
            if rings: out.append((rings, (f.get('properties') or {}).get('type')))
        if len(fs) < 1000 or start > 20000: return out
        start += 1000

def parcels(bbox):
    """Parcelles qui touchent la zone (Lambert 93) -> [(anneaux, libellé « section numéro »)]."""
    x0, y0, x1, y1 = bbox; out = []; start = 0
    while True:
        q = urllib.parse.urlencode({'SERVICE': 'WFS', 'VERSION': '2.0.0', 'REQUEST': 'GetFeature', 'TYPENAMES': 'CADASTRALPARCELS.PARCELLAIRE_EXPRESS:parcelle',
                                    'SRSNAME': 'EPSG:2154', 'BBOX': '%.2f,%.2f,%.2f,%.2f,urn:ogc:def:crs:EPSG::2154' % (x0, y0, x1, y1),
                                    'OUTPUTFORMAT': 'application/json', 'COUNT': 1000, 'STARTINDEX': start})
        fs = get(WFS + '?' + q).get('features', [])
        for f in fs:
            g = f.get('geometry') or {}; p = f.get('properties') or {}
            polys = g.get('coordinates', []) if g.get('type') == 'MultiPolygon' else [g.get('coordinates', [])] if g.get('type') == 'Polygon' else []
            rings = [[(c[0], c[1]) for c in r] for poly in polys for r in poly]
            num = (p.get('numero') or '').lstrip('0')
            if rings: out.append((rings, ('%s %s' % (p.get('section') or '', num)).strip()))
        if len(fs) < 1000 or start > 20000: return out
        start += 1000

def centroid(ring):
    """Centre de gravité d'un anneau (coordonnées ramenées au premier point pour la précision en Lambert 93)."""
    x0, y0 = ring[0]; r = [(x - x0, y - y0) for x, y in ring]; A = cx = cy = 0.0
    for i in range(len(r)):
        (xa, ya), (xb, yb) = r[i - 1], r[i]; c = xa * yb - xb * ya
        A += c; cx += (xa + xb) * c; cy += (ya + yb) * c
    if abs(A) < 1e-9: return x0 + sum(p[0] for p in r) / len(r), y0 + sum(p[1] for p in r) / len(r)
    return x0 + cx / (3 * A), y0 + cy / (3 * A)

# ------------------------------------------------------------------ choix de la feuille de travail (fenêtre du système)
PLAN_CHOICE = "Plan d'étage (pas de feuille de travail)"

def ask_choice(prompt, options, default=0):
    """Liste de choix native (macOS : AppleScript ; ailleurs : Tk). Renvoie l'indice choisi, None si annulé."""
    if sys.platform == 'darwin':
        esc_ = lambda s: s.replace('\\', '\\\\').replace('"', '\\"')
        lst = ', '.join('"%s"' % esc_(o) for o in options)
        scr = ('tell application "System Events"\nactivate\n'
               'set r to choose from list {%s} with title "Paris-graphie pour ArchiCAD" with prompt "%s" default items {"%s"} OK button name "Valider" cancel button name "Annuler"\n'
               'end tell\nif r is false then return "" \nreturn item 1 of r') % (lst, esc_(prompt), esc_(options[default]))
        r = subprocess.run(['osascript', '-e', scr], capture_output=True, text=True, timeout=600)
        if r.returncode != 0: raise RuntimeError(r.stderr.strip() or 'osascript')
        s = r.stdout.rstrip('\n')
        return options.index(s) if s in options else None
    import tkinter as tk
    res = {'i': None}; root = tk.Tk(); root.title('Paris-graphie pour ArchiCAD'); root.attributes('-topmost', True)
    tk.Label(root, text=prompt, justify='left', wraplength=460).pack(padx=12, pady=(12, 6), anchor='w')
    lb = tk.Listbox(root, width=70, height=min(14, len(options)), exportselection=False)
    for o in options: lb.insert('end', o)
    lb.selection_set(default); lb.pack(padx=12, fill='both', expand=True)
    def ok(*_):
        s = lb.curselection(); res['i'] = s[0] if s else None; root.destroy()
    fr_ = tk.Frame(root); fr_.pack(pady=10)
    tk.Button(fr_, text='Annuler', command=root.destroy).pack(side='left', padx=6)
    tk.Button(fr_, text='Importer', command=ok, default='active').pack(side='left', padx=6)
    lb.bind('<Double-Button-1>', ok); root.bind('<Return>', ok); root.bind('<Escape>', lambda *_: root.destroy())
    root.mainloop()
    return res['i']

_ASK = threading.Lock()

def target_2d(ac, q):
    """Où poser le plan 2D : databaseId d'une feuille de travail, ou None pour le plan d'étage.
    La page peut l'imposer (q['worksheet'] : 'plan', 'new', un nom, ou un databaseId) ; sinon on demande à l'utilisateur."""
    new_name = 'Paris-graphie ' + date.today().strftime('%d/%m/%Y')
    w = q.get('worksheet'); sheets = ac.worksheets()
    if isinstance(w, dict) and w.get('guid'): return w, None
    if w == 'plan': return None, None
    if w == 'new': return ac.new_worksheet(q.get('worksheetName') or new_name), q.get('worksheetName') or new_name
    if isinstance(w, str) and w:
        for n, db in sheets:
            if n == w or n.endswith(' ' + w): return db, n
        return ac.new_worksheet(w), w
    opts = ['Nouvelle feuille de travail « %s »' % new_name] + ['Feuille de travail « %s »' % n for n, _ in sheets] + [PLAN_CHOICE]
    with _ASK:
        try: i = ask_choice('Où placer le plan 2D (emprises bâties, parcelles, calques affichés) ?', opts)
        except Exception as e:
            print('Choix de la feuille impossible (%s) : nouvelle feuille de travail' % e); i = 0
    if i is None: raise RuntimeError('import annulé')
    if i == 0: return ac.new_worksheet(new_name), new_name
    if i == len(opts) - 1: return None, None
    return sheets[i - 1][1], sheets[i - 1][0]

# ------------------------------------------------------------------ trottoirs et terre-pleins (plan de voirie de la Ville de Paris)
ODS = 'https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/%s/exports/geojson'
VOIRIE = [('trot', 'plan-de-voirie-trottoirs-emprises', 'PG - Trottoirs', {'red': 0.80, 'green': 0.82, 'blue': 0.84}),
          ('tpl', 'plan-de-voirie-terre-pleins', 'PG - Terre-pleins', {'red': 0.70, 'green': 0.79, 'blue': 0.68})]
VOIRIE_3D = {'trot': 'PG - Trottoirs 3D', 'tpl': 'PG - Terre-pleins 3D'}
TROTTOIR_H = 0.15       # hauteur de la bordure au-dessus du terrain IGN (m)

def voirie(bbox):
    """{'trot': [(extérieur, [trous])], 'tpl': [...]} en Lambert 93, pour les surfaces qui touchent la zone."""
    x0, y0, x1, y1 = bbox
    c = [wgs(x0, y0), wgs(x1, y0), wgs(x1, y1), wgs(x0, y1)]
    wkt = 'POLYGON((%s))' % ', '.join('%.6f %.6f' % p for p in c + c[:1])
    out = {}
    for k, ds, _, _ in VOIRIE:
        url = ODS % ds + '?' + urllib.parse.urlencode({'where': "intersects(geo_shape, geom'%s')" % wkt})
        res = []
        for f in get(url, timeout=120).get('features', []):
            g = f.get('geometry') or {}
            polys = g.get('coordinates', []) if g.get('type') == 'MultiPolygon' else [g.get('coordinates', [])] if g.get('type') == 'Polygon' else []
            for poly in polys:
                rings = [clean([l93(p[0], p[1]) for p in r]) for r in poly]
                if rings and rings[0]: res.append((rings[0], [h for h in rings[1:] if h]))
        out[k] = res
    return out

def ground(q, pts):
    """Altitude du sol (m, par rapport au 0 du projet) aux points locaux : grille de terrain envoyée par la page, sinon altimétrie IGN."""
    t = q.get('terrain'); res = [None] * len(pts)
    if t:
        xs, ys, Z = t['xs'], t['ys'], t['Z']
        for k, (x, y) in enumerate(pts):
            if not (xs[0] <= x <= xs[-1] and ys[0] <= y <= ys[-1]): continue
            fx = (x - xs[0]) / ((xs[-1] - xs[0]) or 1) * (len(xs) - 1); fy = (y - ys[0]) / ((ys[-1] - ys[0]) or 1) * (len(ys) - 1)
            i = min(len(xs) - 2, int(fx)); j = min(len(ys) - 2, int(fy)); u = fx - i; v = fy - j
            res[k] = Z[j][i] * (1 - u) * (1 - v) + Z[j][i + 1] * u * (1 - v) + Z[j + 1][i] * (1 - u) * v + Z[j + 1][i + 1] * u * v
    ox, oy = q.get('origin93') or (0, 0); z0 = float(q.get('z0') or 0)
    miss = [k for k, z in enumerate(res) if z is None]
    if miss:            # relief de la carte (le même que la coupe de Paris-graphie)
        try:
            for k in miss:
                z = mnt_at(pts[k][0] + ox, pts[k][1] + oy)
                if z is not None: res[k] = z - z0
        except Exception as e: print('Relief de la carte non lu (%s) : altimétrie IGN' % e)
    miss = [k for k, z in enumerate(res) if z is None]
    if miss:
        for i in range(0, len(miss), 100):
            ll = [wgs(pts[k][0] + ox, pts[k][1] + oy) for k in miss[i:i + 100]]
            try:
                zs = get(ALTI + '?' + urllib.parse.urlencode({'lon': '|'.join('%.6f' % a for a, _ in ll), 'lat': '|'.join('%.6f' % b for _, b in ll),
                                                               'resource': 'ign_rge_alti_wld', 'zonly': 'true'})).get('elevations', [])
            except Exception: zs = []
            for k, z in zip(miss[i:i + 100], zs):
                if isinstance(z, (int, float)) and z > -1000: res[k] = z - z0
    return [z if z is not None else 0.0 for z in res]

def voirie_mesh(zs, outer, holes, layer, ident):
    """Maillage d'une surface de voirie : contour et trous posés sur le sol (zs : altitude de chaque sommet, dans l'ordre) + TROTTOIR_H,
    corps plein de 30 cm sous le point le plus bas."""
    zb = min(zs) + TROTTOIR_H - 0.3; it = iter(zs)
    c3 = lambda r: [{'x': round(x, 3), 'y': round(y, 3), 'z': round(next(it) + TROTTOIR_H - zb, 3)} for x, y in r]
    m = {'level': round(zb, 3), 'skirtType': 'SolidBodyWithSkirt', 'skirtLevel': 0.1, 'polygonCoordinates': c3(outer), 'id': ident}
    hs = [c3(h) for h in holes]
    if hs: m['holes'] = [{'polygonCoordinates': h} for h in hs]
    if layer: m['layerIndex'] = layer
    return m

# ------------------------------------------------------------------ gabarits-enveloppes sur voie du PLU bioclimatique (UG.3.2.4), en profils complexes
# Mêmes règles que la coupe de Paris-graphie. Limites de voie : côtés des parcelles cadastrales qui ne touchent pas une autre
# parcelle ; largeur de voie P mesurée perpendiculairement jusqu'à l'îlot d'en face. Voie sans filet : verticale H = 1,25 × P
# (28 m au plus), quart de cercle r = 0,25 × P (3 à 7 m). Filet de couleur : verticale selon la couleur, couronnement selon le trait.
# Attache sur la surface de nivellement (sol IGN à la limite de voie, arrondi au mètre NGF supérieur), sur 18 m de profondeur.
# Pas de gabarit en zones UV, N, PSMV (sauf filet). Estimation sans valeur réglementaire.
L_GAB = 'PG - Gabarits sur rue'
GAB_SURF = 'PG - Gabarit sur rue'
GAB_DEPTH = 18.0
FILET_H = {'K': 7, 'V': 10, 'O': 12, 'P': 15, 'B': 18, 'N': 20, 'G': 23, 'L': 25, 'M': None}
FILET_NOM = {'K': 'kaki', 'V': 'vert', 'O': 'orange', 'P': 'violet', 'B': 'bleu clair', 'N': 'noir', 'G': 'gris', 'L': 'bleu marine', 'M': 'marron'}
FILET_COUR = {'P': (0, 0, 'pointillé'), 'H': (1 / 3, 2, 'hachure'), 'C': (0.5, 3, 'tireté court'), 'L': (1, 4.5, 'tireté long'), 'M': (2, 4.5, 'tireté mixte')}

def c10(v): return math.ceil(v * 10 - 1e-9) / 10

def ods_features(ds, bbox, geo='geo_shape'):
    """Objets d'un jeu de données de la Ville de Paris qui touchent l'emprise (Lambert 93) -> [(type, coordonnées L93, propriétés)]."""
    x0, y0, x1, y1 = bbox
    c = [wgs(x0, y0), wgs(x1, y0), wgs(x1, y1), wgs(x0, y1)]
    wkt = 'POLYGON((%s))' % ', '.join('%.6f %.6f' % p for p in c + c[:1])
    out = []
    for f in get(ODS % ds + '?' + urllib.parse.urlencode({'where': "intersects(%s, geom'%s')" % (geo, wkt)}), timeout=120).get('features', []):
        g = f.get('geometry') or {}; t = g.get('type')
        conv = lambda r: [l93(p[0], p[1]) for p in r]
        if t == 'Point': out.append(('point', [l93(*g['coordinates'][:2])], f.get('properties') or {}))
        elif t == 'LineString': out.append(('line', [conv(g['coordinates'])], f.get('properties') or {}))
        elif t == 'MultiLineString': out.append(('line', [conv(r) for r in g['coordinates']], f.get('properties') or {}))
        elif t == 'Polygon': out.append(('poly', [[conv(r) for r in g['coordinates']]], f.get('properties') or {}))
        elif t == 'MultiPolygon': out.append(('poly', [[conv(r) for r in p] for p in g['coordinates']], f.get('properties') or {}))
    return out

def _sarea(r): return sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r))) / 2      # > 0 : sens trigonométrique

def _ray(px, py, dx, dy, a, b):
    """Distance t > 0 le long du rayon (p, d) jusqu'au segment ab, ou None."""
    ex, ey = b[0] - a[0], b[1] - a[1]; den = dx * ey - dy * ex
    if abs(den) < 1e-9: return None
    t = ((a[0] - px) * ey - (a[1] - py) * ex) / den; u = ((a[0] - px) * dy - (a[1] - py) * dx) / den
    return t if t > 0.3 and -1e-6 <= u <= 1 + 1e-6 else None

def _seg_dist(p, a, b):
    ex, ey = b[0] - a[0], b[1] - a[1]; L2 = ex * ex + ey * ey
    u = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / L2))
    return math.hypot(p[0] - a[0] - u * ex, p[1] - a[1] - u * ey)

def gab_profile(P, filet=None, h_facade=None):
    """(nom, contour du profil) : x = profondeur depuis la limite de voie, y = hauteur au-dessus de la surface de nivellement."""
    arc = lambda H, r: [(r - r * math.cos(math.pi / 2 * k / 10), H + r * math.sin(math.pi / 2 * k / 10)) for k in range(1, 11)]
    if filet:
        hc, cour = filet
        H = FILET_H.get(hc)
        if hc == 'M': H = h_facade and round(h_facade, 1)
        if not H: return None
        nom = 'PG - Gabarit filet %s %s m' % (FILET_NOM.get(hc, hc), ('%g' % H).replace('.', ','))
        if cour in FILET_COUR:
            s, h, lab = FILET_COUR[cour]
            pts = [(0, 0), (0, H)] + ([(h / s, H + h)] if h else []) + [(GAB_DEPTH, H + h), (GAB_DEPTH, 0)]
            return nom + ', ' + lab, pts
        r = min(7, max(3, c10(0.25 * P)))
        return nom + ', quart de cercle %s m' % ('%g' % r).replace('.', ','), [(0, 0), (0, H)] + arc(H, r) + [(GAB_DEPTH, H + r), (GAB_DEPTH, 0)]
    H = min(28, c10(1.25 * P)); r = min(7, max(3, c10(0.25 * P)))
    return 'PG - Gabarit voie P=%s m' % ('%g' % P).replace('.', ','), [(0, 0), (0, H)] + arc(H, r) + [(GAB_DEPTH, H + r), (GAB_DEPTH, 0)]

def gabarits(q, zone):
    """Gabarits des limites de voie de la zone -> [(début L93, fin L93, nom du profil, contour, cote de nivellement NGF)].
    Chaque limite est orientée la parcelle à gauche (le profil d'ArchiCAD part de ce côté)."""
    x0, y0, x1, y1 = zone; m = 90.0
    big = (x0 - m, y0 - m, x1 + m, y1 + m)
    rings = []
    for rs, _ in parcels(big):
        for r in rs:
            r = clean(r)
            if r and len(r) >= 3: rings.append(r if _sarea(r) > 0 else r[::-1])
    key = lambda p: (round(p[0] / 0.05), round(p[1] / 0.05))
    cnt = {}
    for r in rings:
        for i in range(len(r)):
            k = frozenset((key(r[i - 1]), key(r[i]))); cnt[k] = cnt.get(k, 0) + 1
    F = [(r[i - 1], r[i]) for r in rings for i in range(len(r)) if cnt[frozenset((key(r[i - 1]), key(r[i])))] == 1 and math.dist(r[i - 1], r[i]) > 0.3]
    try: zon = ods_features('plub_zonage', big)
    except Exception as e: print('Zonage du PLU non chargé (%s)' % e); zon = []
    try: fil = ods_features('plub_filet', big)
    except Exception as e: print('Filets du PLU non chargés (%s)' % e); fil = []
    fsegs = [(ln[i - 1], ln[i], p) for _, lines, p in fil for ln in lines for i in range(1, len(ln))]
    def zone_at(pt):
        for _, polys, p in zon:
            for poly in polys:
                if poly and inside(pt, poly[0]) and not any(inside(pt, h) for h in poly[1:]): return p.get('zone')
        return None
    ox, oy = q.get('origin93') or (0, 0)
    hb = [(o, m_['z1'] - m_['z0']) for m_ in (q.get('morphs') or []) if not str(m_.get('id', '')).endswith('-max') for o, _ in parts_local(m_['rings'])]
    res = []
    for a, b in F:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if not (x0 <= mx <= x1 and y0 <= my <= y1): continue
        L = math.dist(a, b); dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx_, ny_ = dy, -dx       # normale vers la voie (à droite)
        ws = []
        for f in (0.25, 0.5, 0.75):
            px, py = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            best = None
            for c, d in F:
                if (c, d) == (a, b) or max(c[0], d[0]) < px - 100 or min(c[0], d[0]) > px + 100 or max(c[1], d[1]) < py - 100 or min(c[1], d[1]) > py + 100: continue
                t = _ray(px, py, nx_, ny_, c, d)
                if t is not None and (best is None or t < best): best = t
            if best is not None: ws.append(best)
        if not ws: continue
        P = sorted(ws)[len(ws) // 2]
        if P < 2 or P > 70: continue                     # passage, ou espace non cadastré (place, carrefour)
        P = round(P * 2) / 2
        inner = (mx - nx_ * 2, my - ny_ * 2)
        fl = None
        for c, d, p in fsegs:
            if _seg_dist((mx, my), c, d) < 6:
                ux, uy = d[0] - c[0], d[1] - c[1]; lu = math.hypot(ux, uy) or 1
                if abs(ux / lu * dx + uy / lu * dy) > 0.85: fl = (p.get('haut'), p.get('cour')); break
        if not fl and zone_at(inner) not in ('UG', 'UGSU'): continue
        hf = None
        if fl and fl[0] == 'M':
            li = (inner[0] - ox, inner[1] - oy)
            hf = next((h for o, h in hb if inside(li, o)), None)
        pr = gab_profile(P, fl, hf)
        if pr: res.append((a, b, pr[0], pr[1]))
    if not res: return []
    zs = ground(q, [((a[0] + b[0]) / 2 - ox, (a[1] + b[1]) / 2 - oy) for a, b, _, _ in res])
    z0 = float(q.get('z0') or 0)
    return [(a, b, nm, pts, math.ceil(z + z0 - 1e-6)) for (a, b, nm, pts), z in zip(res, zs)]

def import_gabarits(ac, q, zone, out):
    """Profils complexes « PG - Gabarit … » (un par gabarit distinct) et murs à profil le long des limites de voie, calque « PG - Gabarits sur rue »."""
    G = gabarits(q, zone)
    if not G: return
    ox, oy = q.get('origin93') or (0, 0); z0 = float(q.get('z0') or 0); s0 = ac.story0()
    surf = None
    try:
        find = lambda: next((a['attributeId'] for a in ac.tapir('GetAttributesByType', {'attributeType': 'Surface'}).get('attributes', []) if a.get('name') == GAB_SURF), None)
        ac.tapir('CreateSurfaces', {'surfaceDataArray': [{'name': GAB_SURF, 'materialType': 'General', 'ambientReflection': 90, 'diffuseReflection': 90, 'specularReflection': 10,
                                                          'transparency': 55, 'surfaceColor': {'red': 0.55, 'green': 0.72, 'blue': 0.95}}], 'overwriteExisting': True})
        surf = find()
    except Exception as e: print('Surface des gabarits non créée (%s)' % e)
    prof = {}
    for _, _, nm, pts, _ in G: prof.setdefault(nm, pts)
    names = list(prof)
    skin = lambda pts: dict({'contours': [{'polygonCoordinates': [{'x': round(x, 3), 'y': round(y, 3)} for x, y in pts]}]}, **({'surfaceId': {'attributeId': surf}} if surf else {}))
    r = ac.tapir('CreateProfiles', {'profileDataArray': [{'name': nm, 'wallType': True, 'beamType': True, 'coluType': True, 'newSkins': [skin(prof[nm])]} for nm in names], 'overwriteExisting': True})
    ids = {nm: (x or {}).get('attributeId') for nm, x in zip(names, r.get('attributeIds', []))}
    ac.to_folder('Profile', list(ids.values())); ac.to_folder('Surface', [surf])
    L = ac.layers([L_GAB])
    W = [{'begCoordinate': {'x': round(a[0] - ox, 3), 'y': round(a[1] - oy, 3)}, 'endCoordinate': {'x': round(b[0] - ox, 3), 'y': round(b[1] - oy, 3)},
          'floorIndex': 0, 'zCoordinate': round(zn - z0 - s0, 3), 'structureType': 'Profile', 'profileId': ids[nm], 'flipped': False,
          'layerIndex': L.get(L_GAB, 1), 'id': 'PG-gabarit'} for a, b, nm, _, zn in G if ids.get(nm)]
    ok, ko, err = ac.batch('CreateWalls', 'wallsData', W, 200)
    out['gabarits'] = ok; out['failed'] += ko
    if ko: print('Gabarits refusés (%d) : %s' % (ko, err))

# ------------------------------------------------------------------ végétation en 2D : canopée (Apur 2021, calque de la carte) et arbres de la Ville de Paris
VEG_CLS = [('privée, moins de 1 m', '#c7e9a0'), ('privée, 1 à 10 m', '#74c476'), ('privée, plus de 10 m', '#238b45'),
           ('publique, moins de 1 m', '#b7e4d9'), ('publique, 1 à 10 m', '#41b6a6'), ('publique, plus de 10 m', '#0b7a75')]
L_ARBRES = 'PG - Végétation - arbres'

def hex_rgb(h): return {'red': int(h[1:3], 16) / 255, 'green': int(h[3:5], 16) / 255, 'blue': int(h[5:7], 16) / 255}

def vegetation(bbox):
    """-> (hachures {calque: (rgb, [(ext, trous)])}, polylignes des arbres [(points, fermé, calque DXF)]), en Lambert 93."""
    fills = {}
    try:
        by = {}
        for c, _, rings in site_overlay('veg', bbox): by.setdefault(c, []).extend(clean(r) for r in rings)
        for c in sorted(by):
            nm, col = VEG_CLS[c] if 0 <= c < len(VEG_CLS) else ('autre', '#74c476')
            fills['PG - Végétation - canopée %s' % nm] = (hex_rgb(col), with_holes([r for r in by[c] if r]))
    except Exception as e: print('Canopée non chargée (%s)' % e)
    trees = []
    try:
        for kind, geoms, p in ods_features('les-arbres', bbox, 'geo_point_2d'):
            if kind != 'point': continue
            x, y = geoms[0]
            circ = p.get('circonferenceencm') or 0; hm = p.get('hauteurenm') or 0
            d = circ / 100 / math.pi * 25 if circ else (hm * 0.6 if hm else 4)        # houppier ≈ 25 fois le diamètre du tronc
            r = max(1.0, min(7.0, d / 2))
            trees.append(([(x + r * math.cos(2 * math.pi * k / 24), y + r * math.sin(2 * math.pi * k / 24)) for k in range(24)], True, 'VEG_ARBRES'))
            trees.append(([(x - 0.3, y), (x + 0.3, y)], False, 'VEG_ARBRES')); trees.append(([(x, y - 0.3), (x, y + 0.3)], False, 'VEG_ARBRES'))
    except Exception as e: print('Arbres non chargés (%s)' % e)
    return fills, trees

# ------------------------------------------------------------------ coupes de la fiche PDF, créées en coupes ArchiCAD
# Même règle que la fiche d'un bâtiment : une coupe par façade sur rue (jusqu'à trois). Façades sur rue : bords de l'emprise
# qui donnent sur un espace hors parcelle cadastrale, regroupés par orientation. Chaque coupe est perpendiculaire à la façade,
# part de 12 m au-delà de la limite de parcelle d'en face et va jusqu'à 5 m au-delà du fond de la parcelle du bâtiment.
# Bâtiment retenu : celui qui contient l'origine (0,0) choisie dans la page, sinon le plus proche.
SECTION_DEPTH = 20.0
ORIENT = ['est', 'nord-est', 'nord', 'nord-ouest', 'ouest', 'sud-ouest', 'sud', 'sud-est']

def fiche_sections(q):
    """-> [(début local, fin local, nom, repère)] pour le bâtiment à l'origine, ou []."""
    ox, oy = q.get('origin93') or (0, 0)
    B = [(o, h) for m_ in (q.get('morphs') or []) if not str(m_.get('id', '')).endswith('-max') for o, h in parts_local(m_['rings'])]
    if not B: return []
    def cen(r): return sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)
    bld = next((o for o, _ in B if inside((0, 0), o)), None)
    if bld is None:
        bld = min((o for o, _ in B), key=lambda o: math.hypot(*cen(o)))
        if math.hypot(*cen(bld)) > 40: return []
    ring = [(x + ox, y + oy) for x, y in bld]
    if _sarea(ring) < 0: ring = ring[::-1]
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]; m = 150
    P = []
    for rs, _ in parcels((min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)):
        for r in rs:
            r = clean(r)
            if r: P.append(r)
    if not P: return []
    def in_parcel(pt): return any(inside(pt, r) for r in P)
    c = cen(ring); own = next((r for r in P if inside(c, r)), None)
    # façades sur rue, regroupées par orientation
    groups = []
    for i in range(len(ring)):
        a, b = ring[i - 1], ring[i]; L = math.dist(a, b)
        if L < 0.5: continue
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; n = (dy, -dx)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if in_parcel((mid[0] + n[0], mid[1] + n[1])): continue
        ang = math.atan2(n[1], n[0])
        g = next((g for g in groups if abs((ang - g['ang'] + math.pi) % (2 * math.pi) - math.pi) < math.radians(30)), None)
        if g is None: groups.append({'ang': ang, 'len': L, 'best': (L, mid, n)})
        else:
            g['len'] += L
            if L > g['best'][0]: g['best'] = (L, mid, n)
    groups = sorted((g for g in groups if g['len'] >= 3), key=lambda g: -g['len'])[:3]
    edges = [(r[i - 1], r[i]) for r in P for i in range(len(r))]
    out = []
    for k, g in enumerate(groups):
        _, a, n = g['best']
        hits = sorted(t for e in edges for t in [_ray(a[0], a[1], n[0], n[1], *e)] if t is not None)
        t_opp = next((t for t in hits if t > 1 and in_parcel((a[0] + n[0] * (t + 0.3), a[1] + n[1] * (t + 0.3))) and not (own and inside((a[0] + n[0] * (t + 0.3), a[1] + n[1] * (t + 0.3)), own))), 20.0)
        back = [t for e in ([(own[i - 1], own[i]) for i in range(len(own))] if own else [(ring[i - 1], ring[i]) for i in range(len(ring))]) for t in [_ray(a[0], a[1], -n[0], -n[1], *e)] if t is not None]
        t_rear = max(back) if back else 15.0
        s_ = (a[0] + n[0] * (t_opp + 12) - ox, a[1] + n[1] * (t_opp + 12) - oy)
        e_ = (a[0] - n[0] * (t_rear + 5) - ox, a[1] - n[1] * (t_rear + 5) - oy)
        o = ORIENT[int(round((math.degrees(math.atan2(n[1], n[0])) % 360) / 45)) % 8]
        L_ = 'ABC'[k]
        out.append((s_, e_, 'PG - Coupe %s%s′ (façade %s)' % (L_, L_, o), "%s/%s'" % (L_, L_)))
    return out

def import_sections(ac, q, out):
    S = fiche_sections(q)
    if not S: return
    D = [{'startCoordinate': {'x': round(a[0], 3), 'y': round(a[1], 3)}, 'endCoordinate': {'x': round(b[0], 3), 'y': round(b[1], 3)},
          'depth': SECTION_DEPTH, 'name': nm, 'id': ref} for a, b, nm, ref in S]
    r = ac.tapir('CreateSections', {'sectionsData': D})
    if all('error' in (x or {}) for x in r.get('elements', [])):
        # Tapir avant 2.0.2 : les coupes ne se créent que depuis un plan d'étage ; on y passe un instant, puis on revient
        prev = {}
        try: prev = ac.tapir('GetCurrentWindowType', {})
        except Exception: pass
        try:
            ac.tapir('ChangeWindow', {'windowType': 'FloorPlan', 'storyIndex': 0})
            r = ac.tapir('CreateSections', {'sectionsData': D})
        finally:            # retour à la fenêtre d'avant (feuille de travail, coupe, 3D…), par son identifiant
            for back in ([{'databaseId': prev['databaseId']}] if prev.get('databaseId') else []) + ([{'windowType': prev['currentWindowType']}] if prev.get('currentWindowType') else []):
                try: ac.tapir('ChangeWindow', back); break
                except Exception: pass
    els = r.get('elements', [])
    out['coupes'] = [nm for (_, _, nm, _), x in zip(S, els) if 'elementId' in (x or {})]
    ac.keep(r)

# ------------------------------------------------------------------ hachures
BATI_RGB = {'hors': {'red': 0.80, 'green': 0.80, 'blue': 0.80}, 'bati': {'red': 0.55, 'green': 0.60, 'blue': 0.64}}

def on_edge(pt, ring, tol=0.05):
    x, y = pt
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i - 1], ring[i]; dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy
        u = 0 if L2 == 0 else max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / L2))
        if math.hypot(x - x1 - u * dx, y - y1 - u * dy) <= tol: return True
    return False

def contains(o, r):
    """Vrai si l'anneau r est entièrement dans o (sommets dedans ou sur le bord, au moins un franchement dedans) :
    une cour l'est, un bâtiment mitoyen qui touche o par un mur ne l'est pas."""
    strict = False
    for p in r:
        if on_edge(p, o): continue
        if not inside(p, o): return False
        strict = True
    return strict

def with_holes(rings):
    """Anneaux d'un même calque -> [(extérieur, [trous])] : un anneau contenu dans un autre devient son trou (cours intérieures)."""
    rs = sorted((r for r in rings if r), key=lambda r: -abs(area(r)))
    outs = []
    for r in rs:
        bx = (min(p[0] for p in r), min(p[1] for p in r), max(p[0] for p in r), max(p[1] for p in r)); host = None
        for o in outs:
            b = o[2]
            if b[0] - .05 <= bx[0] and b[1] - .05 <= bx[1] and bx[2] <= b[2] + .05 and bx[3] <= b[3] + .05 and contains(o[0], r):
                host = o; break
        if host is not None and not any(contains(h, r) for h in host[1]): host[1].append(r)
        else: outs.append([r, [], bx])
    return [(o, hs) for o, hs, _ in outs]

def hatch(ac, outer, holes, layer, rgb, shift=(0, 0)):
    ox, oy = shift
    c2 = lambda r: [{'x': round(x - ox, 3), 'y': round(y - oy, 3)} for x, y in r]
    h = {'coordinates': c2(outer), 'layerIndex': layer, 'foregroundColor': rgb, 'backgroundColor': rgb}
    if holes: h['holes'] = [{'polygonOutline': c2(r)} for r in holes]
    fill = ac.solid_fill()
    if fill: h['fillId'] = fill
    return h

# ------------------------------------------------------------------ nuage de points LiDAR HD (IGN) : objet GDL placé dans ArchiCAD, sans fenêtre
# Le relais écrit les points (x, y, z, classe) dans un fichier texte, le copie dans la bibliothèque incorporée du projet,
# crée un objet GDL qui lit ce fichier (extension TEXT de GDL) et dessine chaque point, puis place l'objet à l'origine.
# Aucune conversion par ArchiCAD, aucune fenêtre, aucun terminal.
LIDAR_WFS = 'IGNF_LIDAR-HD_METADONNEE:metadata'
LIDAR_DEPS = ['laspy', 'lazrs', 'requests', 'pillow']
LIDAR_MAX = 1.5e6       # points au plus dans l'objet (au-delà, densité réduite)
LIDAR_SKIP = {0, 7, 18, 65, 66}           # non classés, bruit, artefacts (comme la coupe de Paris-graphie)
LIDAR_CELL = 60.0       # la zone est lue par carrés de 60 m (pour suivre l'avancement)
MODEL_ELEMENT = '103E8D2C-8230-42E1-9597-46F84CCE28C0'   # sous-type « Élément Modèle » (même identifiant dans toutes les langues)
# classes LiDAR HD -> famille de points (1 à 7) ; couleur de la famille (mode « couleurs des classes ») et paramètre de l'objet qui l'affiche
LIDAR_FAM = {2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 9: 6}
LIDAR_FAMS = [('Sol', (0.69, 0.55, 0.34), 'voir_sol'), ('Végétation basse', (0.59, 0.67, 0.43), 'voir_veg_basse'),
              ('Végétation moyenne', (0.43, 0.55, 0.33), 'voir_veg_moyenne'), ('Végétation haute', (0.31, 0.45, 0.27), 'voir_veg_haute'),
              ('Bâti', (0.55, 0.60, 0.64), 'voir_bati'), ('Eau', (0.27, 0.47, 0.67), 'voir_eau'), ('Autre', (0.75, 0.75, 0.75), 'voir_autre')]
LIDAR_Q = 8             # couleurs de l'orthophoto ramenées à 8 niveaux par composante (512 teintes au plus)
ORTHO_WMS = 'https://data.geopf.fr/wms-r/wms'
ORTHO_RES = 0.2         # m par pixel de l'orthophoto lue (BD ORTHO 20 cm de l'IGN)
L_LIDAR = 'PG - Nuage de points LiDAR'
LIB_FOLDER = 'Paris-graphie'

def lidar_dir():
    """Dossier privé des bibliothèques LiDAR, un par version de Python (pour tout Python, y compris ceux qui refusent pip install, PEP 668)."""
    import os
    base = os.environ.get('APPDATA') or os.path.join(os.path.expanduser('~'), 'Library', 'Application Support') if sys.platform != 'linux' else os.path.expanduser('~/.local/share')
    return os.path.join(base, 'Paris-graphie', 'lib', 'py%d.%d' % sys.version_info[:2])

def lidar_modules():
    """laspy et lazrs (décompression LAZ), Pillow (orthophoto), installés sans rien demander dans lidar_dir() s'ils manquent. Renvoie (laspy, numpy) ou lève."""
    import importlib, os
    d = lidar_dir()
    if os.path.isdir(d) and d not in sys.path: sys.path.insert(0, d)
    try:
        import laspy, lazrs, requests, numpy, PIL  # noqa: F401
        return laspy, numpy
    except ImportError: pass
    LIDAR.update(msg='Nuage de points : installation des bibliothèques LiDAR (une seule fois)…')
    print('Installation de laspy, lazrs et Pillow dans %s…' % d)
    os.makedirs(d, exist_ok=True)
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '--target', d, '--upgrade', '--disable-pip-version-check', '--quiet'] + LIDAR_DEPS, capture_output=True, text=True)
    if r.returncode != 0:
        msg = [l for l in (r.stderr or r.stdout).strip().splitlines() if l.strip()]
        if 'No module named pip' in (r.stderr or ''): msg = ["ce Python n'a pas pip"]
        raise RuntimeError('bibliothèques LiDAR non installées (%s)' % (msg[-1] if msg else 'pip'))
    if d not in sys.path: sys.path.insert(0, d)
    importlib.invalidate_caches()
    import laspy, numpy
    return laspy, numpy

def lidar_tiles(bbox):
    x0, y0, x1, y1 = bbox
    (lo0, la0), (lo1, la1) = wgs(x0, y0), wgs(x1, y1)
    q = urllib.parse.urlencode({'SERVICE': 'WFS', 'VERSION': '2.0.0', 'REQUEST': 'GetFeature', 'TYPENAMES': LIDAR_WFS, 'outputFormat': 'application/json', 'count': 50,
                                'BBOX': '%.6f,%.6f,%.6f,%.6f,urn:ogc:def:crs:EPSG::4326' % (min(la0, la1), min(lo0, lo1), max(la0, la1), max(lo0, lo1))})
    return sorted({f['properties']['url_npl'] for f in get(WFS + '?' + q).get('features', []) if f.get('properties', {}).get('url_npl')})

def ortho_image(bbox, np):
    """Orthophoto IGN de l'emprise (Lambert 93), lue par le WMS de la Géoplateforme en morceaux de 2 000 pixels au plus
    -> (tableau hauteur x largeur x 3, résolution en m), ou None si le service ne répond pas."""
    import io
    from PIL import Image
    x0, y0, x1, y1 = bbox
    res = max(ORTHO_RES, max(x1 - x0, y1 - y0) / 8000)
    W, H = max(1, int(math.ceil((x1 - x0) / res))), max(1, int(math.ceil((y1 - y0) / res)))
    img = np.zeros((H, W, 3), dtype=np.uint8); T = 2000
    for j in range(0, H, T):
        for i in range(0, W, T):
            w, h = min(T, W - i), min(T, H - j)
            bx = (x0 + i * res, y1 - (j + h) * res, x0 + (i + w) * res, y1 - j * res)
            q = urllib.parse.urlencode({'SERVICE': 'WMS', 'VERSION': '1.3.0', 'REQUEST': 'GetMap', 'LAYERS': 'ORTHOIMAGERY.ORTHOPHOTOS', 'STYLES': '',
                                        'CRS': 'EPSG:2154', 'BBOX': '%.2f,%.2f,%.2f,%.2f' % bx, 'WIDTH': w, 'HEIGHT': h, 'FORMAT': 'image/jpeg'})
            with urllib.request.urlopen(urllib.request.Request(ORTHO_WMS + '?' + q, headers=UA), timeout=120) as r:
                img[j:j + h, i:i + w] = np.asarray(Image.open(io.BytesIO(r.read())).convert('RGB'))[:h, :w]
    return img, res

def lidar_points(bbox, shift, z0, path, progress=None, fams=None, ortho=True):
    """Points LiDAR HD de la zone -> fichier texte « x<TAB>y<TAB>z<TAB>famille<TAB>teinte », en mètres dans le repère du projet.
    fams : familles gardées (1 à 7, toutes par défaut). teinte : indice 1 à 512 de la couleur de l'orthophoto sous le point (0 sans orthophoto).
    progress(fait, total) est appelé après chaque carré lu. Renvoie (nombre de points, emprise locale (xmin, ymin, xmax, ymax), teintes utilisées)."""
    laspy, np = lidar_modules()
    tiles = lidar_tiles(bbox)
    if not tiles: raise RuntimeError('pas de dalle LiDAR HD publiée ici')
    x0, y0, x1, y1 = bbox; ox, oy = shift
    nx, ny = max(1, math.ceil((x1 - x0) / LIDAR_CELL)), max(1, math.ceil((y1 - y0) / LIDAR_CELL))
    res = math.sqrt((x1 - x0) * (y1 - y0) * 15 / LIDAR_MAX) if (x1 - x0) * (y1 - y0) * 15 > LIDAR_MAX else None
    fam = np.full(256, 7, dtype=np.int64)
    for c, k in LIDAR_FAM.items(): fam[c] = k
    keepf = np.zeros(8, dtype=bool); keepf[list(fams or range(1, 8))] = True
    parts = []; total = len(tiles) * nx * ny; done = 0
    if progress: progress(0, total)
    for url in tiles:
        with laspy.CopcReader.open(url) as r:
            hm, hM = r.header.mins, r.header.maxs
            for i in range(nx):
                for j in range(ny):
                    cx0, cy0 = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                    cx1, cy1 = x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny
                    if not (hM[0] < cx0 or hm[0] > cx1 or hM[1] < cy0 or hm[1] > cy1):
                        p = r.query(laspy.Bounds(mins=np.array([cx0, cy0]), maxs=np.array([cx1, cy1])), resolution=res)
                        if len(p):
                            cl = np.asarray(p.classification, dtype=np.int64); f = fam[cl & 255]
                            keep = ~np.isin(cl, list(LIDAR_SKIP)) & keepf[f]
                            if keep.any(): parts.append(np.column_stack([np.asarray(p.x)[keep], np.asarray(p.y)[keep], np.asarray(p.z)[keep], f[keep]]))
                    done += 1
                    if progress: progress(done, total)
    if not parts: raise RuntimeError('aucun point LiDAR dans la zone' + (' pour les familles choisies' if fams else ''))
    A = np.concatenate(parts); col = np.zeros(len(A), dtype=np.int64)
    if ortho:
        try:
            LIDAR.update(msg='Nuage de points LiDAR : couleurs de l\'orthophoto IGN…')
            img, r_ = ortho_image(bbox, np)
            px = np.clip(((A[:, 0] - x0) / r_).astype(np.int64), 0, img.shape[1] - 1)
            py = np.clip(((y1 - A[:, 1]) / r_).astype(np.int64), 0, img.shape[0] - 1)
            q = (img[py, px].astype(np.int64) * LIDAR_Q) // 256
            col = q[:, 0] * LIDAR_Q * LIDAR_Q + q[:, 1] * LIDAR_Q + q[:, 2] + 1
        except Exception as e: print('Orthophoto non lue (%s) : points colorés par famille' % e)
    A[:, 0] -= ox; A[:, 1] -= oy; A[:, 2] -= z0
    o = np.lexsort((A[:, 3], col)); A, col = A[o], col[o]          # triés par teinte puis famille : peu de changements de matière
    with open(path, 'w', encoding='ascii') as f:
        np.savetxt(f, np.column_stack([A, col]), fmt=['%.2f', '%.2f', '%.2f', '%d', '%d'], delimiter='\t')
    return len(A), (float(A[:, 0].min()), float(A[:, 1].min()), float(A[:, 0].max()), float(A[:, 1].max())), sorted({int(c) for c in np.unique(col) if c > 0})

def gdl_material(name, rgb, glow=0.2):
    """Matière définie dans le script de l'objet (DEFINE MATERIAL, forme complète) : elle ne dépend d'aucune surface du projet.
    Une part d'émission garde la couleur lisible sous tous les angles, même sur les faces à l'ombre."""
    r, g, b = rgb
    return 'DEFINE MATERIAL "%s" 0, %.3f, %.3f, %.3f, 0.5, 0.6, 0, 0, 0, 0, 0, 0, 0, %.3f, %.3f, %.3f, 0' % (name, r, g, b, r * glow, g * glow, b * glow)

def lidar_gdl(fname, ext, n, cols):
    """Scripts de l'objet : la 3D lit le fichier et pose un petit triangle par point, arêtes masquées (statut 0 de PLANE_) ; la couleur
    est celle de l'orthophoto (paramètre couleurs_ortho) ou celle de la famille, et chaque famille s'affiche ou non (paramètres voir_…).
    Le plan montre l'emprise et un point sur dix. Les matières sont définies dans le script : aucune surface du projet n'est nécessaire."""
    lv = lambda k: (k + 0.5) / LIDAR_Q
    m = ['DIM mf[7], mc[%d], vf[7]' % (LIDAR_Q ** 3)]
    for k, (_, rgb, _) in enumerate(LIDAR_FAMS):
        m += [gdl_material('pgl_f%d' % (k + 1), rgb), 'mf[%d] = IND(MATERIAL, "pgl_f%d")' % (k + 1, k + 1)]
    for c in cols:
        i = c - 1; rgb = (lv(i // (LIDAR_Q * LIDAR_Q)), lv(i // LIDAR_Q % LIDAR_Q), lv(i % LIDAR_Q))
        m += [gdl_material('pgl_c%d' % c, rgb), 'mc[%d] = IND(MATERIAL, "pgl_c%d")' % (c, c)]
    vis = '\n'.join('vf[%d] = %s' % (k + 1, p) for k, (_, _, p) in enumerate(LIDAR_FAMS))
    s3 = '''%s
%s
ch = OPEN("TEXT", "%s", "SEPARATOR='\\t', MODE=RO, LIBRARY")
s = taille
i = 1
nr = 1
mm = -1
WHILE nr > 0 DO
	nr = INPUT(ch, i, 1, x, y, z, c, k)
	IF nr >= 4 THEN
		IF c < 1 OR c > 7 THEN c = 7
		IF vf[c] THEN
			mt = mf[c]
			IF couleurs_ortho AND nr >= 5 THEN
				IF k > 0 THEN mt = mc[k]
			ENDIF
			IF mt <> mm THEN
				mm = mt
				MATERIAL mt
			ENDIF
			PLANE_ 3, x, y, z, 0,  x + s, y, z, 0,  x, y + s * 0.5, z + s, 0
		ENDIF
	ENDIF
	i = i + 1
ENDWHILE
CLOSE ch
''' % ('\n'.join(m), vis, fname)
    step = max(1, int(n // 30000))
    s2 = '''DIM vf[7]
%s
HOTSPOT2 %.2f, %.2f
HOTSPOT2 %.2f, %.2f
HOTSPOT2 %.2f, %.2f
HOTSPOT2 %.2f, %.2f
RECT2 %.2f, %.2f, %.2f, %.2f
IF plan_points THEN
	ch = OPEN("TEXT", "%s", "SEPARATOR='\\t', MODE=RO, LIBRARY")
	i = 1
	nr = 1
	WHILE nr > 0 DO
		nr = INPUT(ch, i, 1, x, y, z, c)
		IF nr >= 4 THEN
			IF c < 1 OR c > 7 THEN c = 7
			IF vf[c] THEN LINE2 x - 0.05, y, x + 0.05, y
		ENDIF
		i = i + %d
	ENDWHILE
	CLOSE ch
ENDIF
''' % (vis, ext[0], ext[1], ext[2], ext[1], ext[2], ext[3], ext[0], ext[3], ext[0], ext[1], ext[2], ext[3], fname, step)
    return s3, s2

def place_lidar(ac, path, n, ext, name, cols, fams=None):
    """Copie le fichier dans la bibliothèque incorporée, crée l'objet GDL et le place à l'origine du projet (étage 0). Renvoie l'élément."""
    import os
    fname = os.path.basename(path)
    ac.tapir('CopyFilesIntoEmbeddedLibrary', {'files': [{'path': path}], 'targetFolder': LIB_FOLDER, 'overwriteIfExists': True})
    s3, s2 = lidar_gdl(fname, ext, n, cols)
    params = [{'name': 'taille', 'type': 'Length', 'value': 0.08, 'description': 'Taille des points'},
              {'name': 'couleurs_ortho', 'type': 'Boolean', 'value': bool(cols), 'description': 'Couleurs de l\'orthophoto IGN (sinon couleur de la famille)'},
              {'name': 'plan_points', 'type': 'Boolean', 'value': True, 'description': 'Points en plan (un sur dix)'}]
    params += [{'name': p, 'type': 'Boolean', 'value': True, 'description': 'Afficher : %s' % nm} for nm, _, p in LIDAR_FAMS]
    r = ac.tapir('CreateLibraryParts', {'libraryParts': [{'name': name, 'parentId': MODEL_ELEMENT, 'path': '%s/%s.gsm' % (LIB_FOLDER, name), 'script3D': s3, 'script2D': s2,
                                                          'a': round(ext[2] - ext[0], 2), 'b': round(ext[3] - ext[1], 2), 'parameters': params}]})
    lp = (r.get('libraryParts') or [{}])[0]
    if 'error' in lp: raise RuntimeError('objet GDL non créé : %s' % lp['error'])
    L = ac.layers([L_LIDAR])
    o = ac.tapir('CreateObjects', {'objectsData': [{'libraryPartName': name, 'coordinates': {'x': 0, 'y': 0, 'z': round(-ac.story0(), 3)}, 'floorIndex': 0,
                                                    'layerIndex': L.get(L_LIDAR, 1)}]})
    el = (o.get('elements') or [{}])[0]
    if 'elementId' not in el: raise RuntimeError('objet non placé : %s' % json.dumps(o)[:200])
    return el

def reveal(path):
    try:
        if sys.platform == 'darwin': subprocess.Popen(['open', '-R', path])
        elif sys.platform.startswith('win'): subprocess.Popen(['explorer', '/select,', path])
    except Exception: pass

LIDAR = {'state': 'idle', 'msg': '', 'progress': 0, 'n': 0, 'file': None}     # tâche LiDAR en cours, suivie par la page (/__archicad/lidar)

def lidar_job(bb, shift, z0, fams=None, ortho=True):
    import os, time
    fmt = lambda v: format(int(v), ',').replace(',', ' ')
    try:
        stamp = time.strftime('%Y-%m-%d %Hh%M')
        d = os.path.join(os.path.expanduser('~'), 'Documents', 'Paris-graphie LiDAR'); os.makedirs(d, exist_ok=True)
        path = os.path.join(d, 'pg_lidar_%s.txt' % time.strftime('%Y%m%d_%H%M%S'))
        def prog(a, b): LIDAR.update(progress=int(85 * a / max(1, b)), msg='Nuage de points LiDAR : lecture des données IGN (%d / %d)…' % (a, b))
        LIDAR.update(state='download', progress=0, msg='Nuage de points LiDAR : recherche des dalles IGN…')
        n, ext, cols = lidar_points(bb, shift, z0, path, prog, fams, ortho); LIDAR.update(n=n, file=path)
        LIDAR.update(state='place', progress=92, msg='Nuage de points LiDAR : %s points, création de l\'objet dans ArchiCAD…' % fmt(n))
        ac = AC(); ac.created = []
        el = place_lidar(ac, path, n, ext, 'PG LiDAR HD %s' % stamp, cols, fams)
        ac.created = [el['elementId']]; ac.set_existing(); ac.created = None
        how = 'couleurs de l\'orthophoto' if cols else 'couleurs des familles'
        LIDAR.update(state='done', progress=100, msg='Nuage de points LiDAR placé dans ArchiCAD : %s points, %s, calque « %s ».' % (fmt(n), how, L_LIDAR))
        print('Nuage de points placé : %d points, %s (%s)' % (n, how, path))
    except Exception as e:
        print('LiDAR non importé : %s' % e); LIDAR.update(state='error', msg='Nuage de points LiDAR non importé : %s' % e)

# ------------------------------------------------------------------ arbres et feux de signalisation en 3D : objets GDL de la bibliothèque incorporée
# Deux objets créés une fois par projet (le numéro de version dans le nom en fait un nouveau si le dessin change), placés un par arbre
# et un par mât de feux, posés sur le sol (grille de terrain de la page, sinon relief de la carte), sur leur calque.
# Matières définies dans les scripts (DEFINE MATERIAL) : ni surface ni fichier à ajouter au projet.
L_ARBRES3D, L_FEUX3D = 'PG - Arbres 3D', 'PG - Feux de signalisation 3D'
TREE_PART, FEU_PART = 'PG Arbre v1', 'PG Feu tricolore v1'

TREE_S3 = '''%s
%s
RESOL 10
ht = MAX(0.5, MIN(hauteur * 0.4, hauteur - 0.5))
MATERIAL "pga_tronc"
CYLIND ht + 0.3, d_tronc / 2
hc = hauteur - ht
rc = MAX(0.5, d_houppier / 2)
ADDZ ht + hc / 2
MULZ (hc / 2) / rc
MATERIAL "pga_feuillage"
RESOL 12
SPHERE rc
DEL 2
''' % (gdl_material('pga_tronc', (0.40, 0.31, 0.22), 0.3), gdl_material('pga_feuillage', (0.36, 0.52, 0.27), 0.3))
TREE_S2 = '''HOTSPOT2 0, 0
CIRCLE2 0, 0, MAX(0.5, d_houppier / 2)
LINE2 -0.3, 0, 0.3, 0
LINE2 0, -0.3, 0, 0.3
'''
TREE_PARAMS = [{'name': 'hauteur', 'type': 'Length', 'value': 10.0, 'description': 'Hauteur de l\'arbre'},
               {'name': 'd_houppier', 'type': 'Length', 'value': 6.0, 'description': 'Diamètre du houppier'},
               {'name': 'd_tronc', 'type': 'Length', 'value': 0.3, 'description': 'Diamètre du tronc'},
               {'name': 'essence', 'type': 'String', 'value': '', 'description': 'Essence (Ville de Paris)'}]

# Mât de feux : l'axe X local regarde la chaussée (perpendiculaire à la bordure la plus proche). Caisson piéton face à la chaussée
# (vers le trottoir d'en face) ; phare et répétiteur tournés de rot_vehicules (90° : face aux véhicules qui arrivent, mât à leur droite).
FEU_S3 = '''%s
%s
%s
%s
RESOL 10
MATERIAL "pgf_mat"
CYLIND h_mat, 0.055
IF phare THEN
	ADDZ h_mat - 0.95
	ROTZ rot_vehicules
	ADDX 0.06
	ADDY -0.15
	MATERIAL "pgf_mat"
	BLOCK 0.22, 0.30, 0.95
	ADDX 0.22
	ROTY 90
	ADDY 0.15
	FOR f = 1 TO 3
		ADDX -(0.95 - 0.16 - (f - 1) * 0.31)
		IF f = 1 THEN MATERIAL "pgf_rouge"
		IF f = 2 THEN MATERIAL "pgf_orange"
		IF f = 3 THEN MATERIAL "pgf_vert"
		CYLIND 0.02, 0.1
		DEL 1
	NEXT f
	DEL 7
ENDIF
IF repetiteur THEN
	ADDZ 1.15
	ROTZ rot_vehicules
	ADDX 0.06
	ADDY -0.08
	MATERIAL "pgf_mat"
	BLOCK 0.12, 0.16, 0.42
	ADDX 0.12
	ROTY 90
	ADDY 0.08
	FOR f = 1 TO 3
		ADDX -(0.42 - 0.07 - (f - 1) * 0.14)
		IF f = 1 THEN MATERIAL "pgf_rouge"
		IF f = 2 THEN MATERIAL "pgf_orange"
		IF f = 3 THEN MATERIAL "pgf_vert"
		CYLIND 0.015, 0.045
		DEL 1
	NEXT f
	DEL 7
ENDIF
IF pieton THEN
	ADDZ 2.0
	ADDX 0.06
	ADDY -0.13
	MATERIAL "pgf_mat"
	BLOCK 0.2, 0.26, 0.56
	ADDX 0.2
	ROTY 90
	ADDY 0.13
	ADDX -0.41
	MATERIAL "pgf_rouge"
	CYLIND 0.02, 0.1
	DEL 1
	ADDX -0.15
	MATERIAL "pgf_vert"
	CYLIND 0.02, 0.1
	DEL 7
ENDIF
''' % (gdl_material('pgf_mat', (0.16, 0.18, 0.17), 0.1), gdl_material('pgf_rouge', (0.85, 0.12, 0.10), 0.9),
       gdl_material('pgf_orange', (0.95, 0.60, 0.10), 0.9), gdl_material('pgf_vert', (0.15, 0.75, 0.35), 0.9))
FEU_S2 = '''HOTSPOT2 0, 0
CIRCLE2 0, 0, 0.1
LINE2 0, 0, 0.45, 0
LINE2 0.45, 0, 0.35, 0.06
LINE2 0.45, 0, 0.35, -0.06
'''
FEU_PARAMS = [{'name': 'h_mat', 'type': 'Length', 'value': 3.0, 'description': 'Hauteur du mât'},
              {'name': 'phare', 'type': 'Boolean', 'value': True, 'description': 'Phare (feu véhicules)'},
              {'name': 'repetiteur', 'type': 'Boolean', 'value': False, 'description': 'Répétiteur (feu véhicules à hauteur des yeux)'},
              {'name': 'pieton', 'type': 'Boolean', 'value': False, 'description': 'Caisson piéton'},
              {'name': 'rot_vehicules', 'type': 'Angle', 'value': 90.0, 'description': 'Rotation des feux véhicules (90 : face aux véhicules, mât à leur droite)'},
              {'name': 'feux', 'type': 'String', 'value': '', 'description': 'Feux relevés (Ville de Paris)'}]

def ensure_part(ac, name, s3, s2, params, a=1.0, b=1.0):
    """Crée l'objet dans la bibliothèque incorporée s'il n'y est pas déjà (une fois par projet)."""
    if name in getattr(ac, '_parts', set()): return
    r = ac.tapir('CreateLibraryParts', {'libraryParts': [{'name': name, 'parentId': MODEL_ELEMENT, 'path': '%s/%s.gsm' % (LIB_FOLDER, name),
                                                          'script3D': s3, 'script2D': s2, 'a': a, 'b': b, 'parameters': params}]})
    lp = (r.get('libraryParts') or [{}])[0]
    if 'error' in lp: print('Objet « %s » non recréé (%s) : celui du projet est utilisé' % (name, lp['error']))
    ac._parts = getattr(ac, '_parts', set()) | {name}

def trees(bbox):
    """Arbres de la Ville de Paris dans l'emprise -> [(x, y Lambert 93, hauteur, diamètre du houppier, diamètre du tronc, essence)]."""
    out = []
    for kind, geoms, p in ods_features('les-arbres', bbox, 'geo_point_2d'):
        if kind != 'point': continue
        x, y = geoms[0]
        try: circ = float(p.get('circonferenceencm') or 0); hm = float(p.get('hauteurenm') or 0)
        except (TypeError, ValueError): circ = hm = 0
        if circ > 600: circ = 0                      # saisies aberrantes
        if not 2 <= hm <= 45: hm = 0
        dt = circ / 100 / math.pi if circ else 0
        d = dt * 25 if dt else (hm * 0.6 if hm else 4)        # houppier ≈ 25 fois le diamètre du tronc (comme le plan 2D)
        h = hm or (max(4.0, min(25.0, dt * 45)) if dt else 8.0)
        ess = ' '.join(s for s in (p.get('libellefrancais'), p.get('genre'), p.get('espece')) if s and s != 'None')
        out.append((x, y, round(h, 1), round(max(1.5, min(14.0, d)), 1), round(max(0.12, min(1.2, dt or 0.25)), 2), ess[:120]))
    return out

def import_trees(ac, q, bbox, out):
    T = trees(bbox)
    if not T: out['arbres3d'] = 0; return
    ox, oy = q.get('origin93') or (0, 0); s0 = ac.story0()
    zs = ground(q, [(x - ox, y - oy) for x, y, *_ in T])
    ensure_part(ac, TREE_PART, TREE_S3, TREE_S2, TREE_PARAMS, 6.0, 6.0)
    L = ac.layers([L_ARBRES3D])
    O = [{'libraryPartName': TREE_PART, 'coordinates': {'x': round(x - ox, 3), 'y': round(y - oy, 3), 'z': round((z or 0) - s0, 3)}, 'floorIndex': 0,
          'layerIndex': L.get(L_ARBRES3D, 1), 'parameters': [{'name': 'hauteur', 'value': h}, {'name': 'd_houppier', 'value': d}, {'name': 'd_tronc', 'value': dt},
                                                             {'name': 'essence', 'value': ess}]}
         for (x, y, h, d, dt, ess), z in zip(T, zs)]
    ok, ko, err = ac.batch('CreateObjects', 'objectsData', O, 200); out['arbres3d'] = ok; out['failed'] += ko
    if ko: print('Arbres 3D refusés (%d) : %s' % (ko, err))

FEU_KIND = {'Phare 3 feux': 'phare', 'Phare 4 feux': 'phare', 'Répétiteur 3 feux': 'repetiteur', 'Répétiteur 4 feux': 'repetiteur',
            'Caisson Piéton': 'pieton', 'Caisson Piéton R25': 'pieton', 'Caisson 1 feu': 'phare'}

def signals(bbox):
    """Mâts de feux tricolores de la Ville de Paris dans l'emprise (un relevé par lampe, regroupés par position à 30 cm près)
    -> [(x, y Lambert 93, {'phare', 'repetiteur', 'pieton'}, libellé)]."""
    by = {}
    for kind, geoms, p in ods_features('signalisation-tricolore', bbox):
        if kind != 'point' or p.get('lib_ouvrag') != 'Feux Tricolores': continue
        x, y = geoms[0]; k = (round(x / 0.3), round(y / 0.3))
        e = by.setdefault(k, [x, y, set(), set()])
        if FEU_KIND.get(p.get('lib_lumi_1')): e[2].add(FEU_KIND[p['lib_lumi_1']])
        if p.get('lib_lumi_1'): e[3].add(p['lib_lumi_1'])
    return [(x, y, kinds or {'phare'}, ', '.join(sorted(labs))[:120]) for x, y, kinds, labs in by.values()]

def curb_dir(pt, rings):
    """Direction (radians) du point vers le bord de trottoir ou de terre-plein le plus proche (la chaussée), ou 0 sans voirie."""
    best = None
    for r in rings:
        for i in range(len(r)):
            (x1, y1), (x2, y2) = r[i - 1], r[i]; dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy
            u = 0 if L2 == 0 else max(0, min(1, ((pt[0] - x1) * dx + (pt[1] - y1) * dy) / L2))
            cx, cy = x1 + u * dx, y1 + u * dy; dd = math.hypot(pt[0] - cx, pt[1] - cy)
            if best is None or dd < best[0]: best = (dd, cx, cy, dx, dy)
    if not best: return 0.0
    dd, cx, cy, dx, dy = best
    if dd > 0.05: return math.atan2(cy - pt[1], cx - pt[0])
    n = (dy, -dx)                                           # point sur la bordure : la normale qui sort du trottoir
    return math.atan2(n[1], n[0])

def import_signals(ac, q, bbox, V, out):
    S = signals(bbox)
    if not S: out['feux3d'] = 0; return
    ox, oy = q.get('origin93') or (0, 0); s0 = ac.story0()
    rings = [r for k in ('trot', 'tpl') for o, hs in (V or {}).get(k, []) for r in [o] + hs]
    zs = ground(q, [(x - ox, y - oy) for x, y, *_ in S])
    ensure_part(ac, FEU_PART, FEU_S3, FEU_S2, FEU_PARAMS, 0.3, 0.3)
    L = ac.layers([L_FEUX3D])
    O = []
    for (x, y, kinds, lab), z in zip(S, zs):
        z = (z or 0) + (TROTTOIR_H if rings else 0)
        O.append({'libraryPartName': FEU_PART, 'coordinates': {'x': round(x - ox, 3), 'y': round(y - oy, 3), 'z': round(z - s0, 3)}, 'floorIndex': 0,
                  'angle': round(curb_dir((x, y), rings), 4), 'layerIndex': L.get(L_FEUX3D, 1),
                  'parameters': [{'name': 'phare', 'value': 'phare' in kinds}, {'name': 'repetiteur', 'value': 'repetiteur' in kinds},
                                 {'name': 'pieton', 'value': 'pieton' in kinds}, {'name': 'feux', 'value': lab}]})
    ok, ko, err = ac.batch('CreateObjects', 'objectsData', O, 200); out['feux3d'] = ok; out['failed'] += ko
    if ko: print('Feux 3D refusés (%d) : %s' % (ko, err))

# ------------------------------------------------------------------ passages piétons et stationnement (calques de la carte) en hachures du plan 2D
STAT_CLS = [('payant mixte', '#4f8fd6'), ('payant rotatif', '#7a6bd6'), ('livraison', '#f4a261'), ('GIG-GIC', '#3b82f6'), ('vélos', '#58b947'),
            ('deux-roues motorisés', '#9be15d'), ('recharge électrique', '#f2e31b'), ('véhicules partagés', '#49beaa'), ('autocars', '#c58af9'),
            ('gratuit', '#cbd5e1'), ('autres régimes', '#9a9aa8')]
L_PPI = 'PG - Passages piétons'

STAT_ODS = {'PAYANT MIXTE': 0, 'PAYANT ROTATIF': 1, 'LIVRAISON': 2, 'GIG/GIC': 3, 'ELECTRIQUE': 6, 'LOCATION': 7, 'AUTOCAR': 8, 'GRATUIT': 9}

def stat_class(p):
    """Classe d'un emplacement du jeu de la Ville, comme le calque de la carte (pipeline/step_stationnement.py)."""
    r, s_ = p.get('regpri'), p.get('regpar')
    if r == '2 ROUES': return 4 if s_ in ('Vélos', 'Vélo-cargo', 'Box à vélos') else 5
    return STAT_ODS.get(r, 10)

def overlay_or_ods(oid, ds, bbox, cls=lambda p: 0):
    """Calque de la carte (ov_<id>.json) ; s'il n'est pas (encore) publié, le jeu de la Ville de Paris lu directement -> [(classe, anneaux L93)]."""
    try: return [(c, rings) for c, _, rings in site_overlay(oid, bbox)]
    except Exception: pass
    return [(cls(p), rings) for kind, geoms, p in ods_features(ds, bbox) if kind == 'poly' for rings in geoms]

def street_fills(bbox, passages=True, stationnement=True):
    """Hachures {calque: (rgb, [(ext, trous)])} des passages piétons et des places de stationnement sur voie (plan de voirie
    et stationnement sur voie publique de la Ville de Paris), lues dans les calques de la carte ou, à défaut, chez la Ville."""
    fills = {}
    if passages:
        try:
            R = [clean(r) for _, rings in overlay_or_ods('ppi', 'plan-de-voirie-passages-pietons', bbox) for r in rings]
            if R: fills[L_PPI] = (hex_rgb('#f2f2f2'), with_holes([r for r in R if r]))
        except Exception as e: print('Passages piétons non chargés (%s)' % e)
    if stationnement:
        try:
            by = {}
            for c, rings in overlay_or_ods('stat', 'stationnement-sur-voie-publique-emprises', bbox, stat_class): by.setdefault(c, []).extend(clean(r) for r in rings)
            for c in sorted(by):
                nm, col = STAT_CLS[c] if 0 <= c < len(STAT_CLS) else STAT_CLS[-1]
                fills['PG - Stationnement - %s' % nm] = (hex_rgb(col), with_holes([r for r in by[c] if r]))
        except Exception as e: print('Stationnement non chargé (%s)' % e)
    return fills

# ------------------------------------------------------------------ imports
def draw_2d(ac, polys, texts, out, db=None, shift=(0, 0), prefix='PG - ', fills=None):
    """Polylignes et textes du DXF, un calque ArchiCAD par calque du DXF, dans la base db (feuille de travail) ou le plan.
    Les emprises bâties (calques BATI*) deviennent des hachures pleines ; fills : autres hachures {nom de calque: (rgb, [(ext, trous)])}."""
    ox, oy = shift; fills = dict(fills or {})
    polys = [p for p in polys if p[2] not in SKIP_2D]; texts = [t for t in texts if t[5] not in SKIP_2D and t[3].strip()]
    names = {lay: layer_name(lay, prefix) for lay in {p[2] for p in polys} | {t[5] for t in texts}}
    if prefix == 'PG - ':
        for lay in sorted({p[2] for p in polys if p[2].startswith('BATI') and p[1]}):
            rgb = BATI_RGB['hors'] if lay == 'BATI_HORS_FILTRE' else BATI_RGB['bati']
            fills[names[lay]] = (rgb, with_holes([clean(p[0]) for p in polys if p[2] == lay and p[1]]))
        polys = [p for p in polys if not (p[2].startswith('BATI') and p[1])]
    L = ac.layers(list(names.values()) + list(fills))
    ext = {'databaseId': db} if db else {}
    Hh = [hatch(ac, o, hs, L.get(nm, 1), rgb, shift) for nm, (rgb, parts_) in fills.items() for o, hs in parts_ if o]
    ok, ko, err = ac.batch('CreateHatches', 'hatchesData', Hh, 300, ext); out['hatches'] = out.get('hatches', 0) + ok; out['failed'] += ko; out['error'] = out.get('error') or err
    P = [{'coordinates': [{'x': round(x - ox, 3), 'y': round(y - oy, 3)} for x, y in (pts + [pts[0]] if closed else pts)], 'layerIndex': L.get(names[lay], 1)}
         for pts, closed, lay in polys]
    ok, ko, err = ac.batch('CreatePolylines', 'polylinesData', P, 400, ext); out['lines'] += ok; out['failed'] += ko; out['error'] = out.get('error') or err
    T = [{'coordinate': {'x': round(x - ox, 3), 'y': round(y - oy, 3), 'z': 0}, 'text': s_, 'height': round(max(1.0, h * TEXT_MM), 1),
          'angle': math.radians(a), 'layerIndex': L.get(names[lay], 1)} for x, y, h, s_, a, lay in texts]
    ok, ko, err = ac.batch('CreateTexts', 'textsData', T, 300, ext); out['texts'] += ok; out['failed'] += ko; out['error'] = out.get('error') or err
    return L

def zone_bbox(q, polys):
    """Emprise de la zone en Lambert 93 : cadre du DXF, sinon grille de terrain ou volumes ramenés à l'origine."""
    cadre = next((pts for pts, _, lay in polys if lay == 'CADRE_ZONE'), None)
    ox, oy = q.get('origin93') or (0, 0)
    if cadre: xs, ys = [p[0] for p in cadre], [p[1] for p in cadre]
    elif q.get('terrain'): xs, ys = [v + ox for v in q['terrain']['xs']], [v + oy for v in q['terrain']['ys']]
    else:
        pts = [p for m in q.get('morphs') or [] for r in m['rings'] for p in r]
        if not pts: return None
        xs, ys = [p[0] + ox for p in pts], [p[1] + oy for p in pts]
    return min(xs), min(ys), max(xs), max(ys)

def import_plan(ac, q):
    out = {'lines': 0, 'hatches': 0, 'texts': 0, 'morphs': 0, 'slabs': 0, 'terrain': False, 'parcels': 0, 'voirie': 0, 'existing': 0, 'failed': 0, 'worksheet': None}
    ac.created = []
    ox, oy = q.get('origin93') or (0, 0)
    polys, texts = dxf_parse(q['dxf']) if q.get('dxf') else ([], [])
    want3d = bool(q.get('morphs') or q.get('terrain'))
    V = {}
    if q.get('trottoirs', True) and (q.get('dxf') or want3d):
        bb = zone_bbox(q, polys)
        try: V = voirie(bb) if bb else {}
        except Exception as e: print('Trottoirs non chargés (Ville de Paris injoignable : %s)' % e)
    # ---- 2D : emprises bâties (hachures), trottoirs et terre-pleins (hachures), parcelles, calques affichés, dans la feuille choisie
    if q.get('dxf'):
        if V: polys = [p for p in polys if not re.search('TROTTOIR|TERRE.?PLEIN', p[2] or '', re.I)]     # remplacés par les surfaces de la Ville
        if q.get('bati_cadastral', True) and not any(re.search('B.?TI.?CADASTRAL', lay or '', re.I) for _, _, lay in polys):
            bb = zone_bbox(q, polys)
            try:
                for rings, _ in (cadastral_buildings(bb) if bb else []):
                    for r in rings: polys.append((r[:-1] if len(r) > 1 and r[0] == r[-1] else r, True, 'PLAN_BATI_CADASTRAL'))
                    out['bati_cadastral'] = out.get('bati_cadastral', 0) + 1
            except Exception as e: print('Bâti cadastral non chargé (cadastre IGN injoignable : %s)' % e)
        if q.get('parcelles', True) and not any(re.search('PARCEL', lay or '', re.I) for _, _, lay in polys):
            bb = zone_bbox(q, polys)
            try:
                for rings, lab in parcels(bb) if bb else []:
                    for r in rings: polys.append((r[:-1] if len(r) > 1 and r[0] == r[-1] else r, True, 'PLAN_PARCELLES'))
                    if lab:
                        cx, cy = centroid(clean(rings[0]) or rings[0])
                        texts.append((cx, cy, 1.2, lab, 0.0, 'PLAN_PARCELLES_NUMEROS'))
                    out['parcels'] += 1
            except Exception as e: print('Parcelles non chargées (cadastre IGN injoignable : %s)' % e)
        db, out['worksheet'] = target_2d(ac, q)
        fills = {}
        if q.get('vegetation', True):
            bb = zone_bbox(q, polys)
            if bb:
                vf, vt = vegetation(bb); fills.update(vf); polys += vt; out['arbres'] = len(vt) // 3
        fills.update({nm: (rgb, V.get(k, [])) for k, _, nm, rgb in VOIRIE if V.get(k)})
        if q.get('passages', True) or q.get('stationnement', True):
            bb = zone_bbox(q, polys)
            if bb:
                sf = street_fills(bb, q.get('passages', True), q.get('stationnement', True)); fills.update(sf)
                out['passages'] = sum(len(v[1]) for k, v in sf.items() if k == L_PPI); out['stationnement'] = sum(len(v[1]) for k, v in sf.items() if k != L_PPI)
        draw_2d(ac, polys, texts, out, db, (ox, oy), fills=fills)
    # ---- 3D : bâtiments en dalles (en Morphs si la dalle est refusée), terrain, trottoirs et terre-pleins en maillages
    vols = []
    for m in q.get('morphs') or []:
        if m['z1'] - m['z0'] < 0.2: continue
        surc = str(m.get('id', '')).endswith('-max')
        for outer, holes in parts_local(m['rings']): vols.append((outer, holes, m['z0'], m['z1'], m.get('id'), surc))
    t = q.get('terrain')
    v3 = [(k, o, h) for k, parts_ in V.items() for o, h in parts_] if want3d else []
    L = ac.layers(([L_BATI] if any(not v[5] for v in vols) else []) + ([L_BATIMAX] if any(v[5] for v in vols) else []) + ([L_TERRAIN] if t else [])
                  + sorted({VOIRIE_3D[k] for k, _, _ in v3}))
    # tout le 3D sur l'étage 0, à sa hauteur réelle par décalage en Z, en surface « maquette blanche »
    for i in range(0, len(vols), 150):
        chunk = vols[i:i + 150]
        S = [ac.model3d(slab(o, h, z0, z1, L.get(L_BATIMAX if s else L_BATI), ident), 'slab') for o, h, z0, z1, ident, s in chunk]
        ok, ko, err = ac.create3d('CreateSlabs', 'slabsData', S, 150)
        out['slabs'] += ok
        if ko:      # dalles refusées (ancienne version de Tapir, contour invalide) : volumes en Morphs, comme en 2.0
            print('Dalles refusées (%d) : %s ; repli en Morphs' % (ko, err))
            M = [ac.model3d({'basePoint': {'x': 0, 'y': 0, 'z': 0}, 'body': prism(o, h, z0, z1), 'layerIndex': L.get(L_BATIMAX if s else L_BATI, 1), 'id': ident}, 'morph')
                 for o, h, z0, z1, ident, s in chunk]
            if ok == 0:
                ok2, ko2, _ = ac.create3d('CreateMorphs', 'morphsData', M, 150); out['morphs'] += ok2; out['failed'] += ko2
            else: out['failed'] += ko
    out['morphs'] += out['slabs']        # la page affiche « volumes » d'après ce champ
    if t:
        ok, ko, err = ac.create3d('CreateMeshes', 'meshesData', [ac.model3d(terrain_mesh(t['xs'], t['ys'], t['Z'], t['zbot'], L.get(L_TERRAIN)), 'mesh')], 1)
        if ok: out['terrain'] = 'maillage'
        else:
            print('Maillage refusé (%s) : terrain en Morph' % err)
            ok, ko, _ = ac.create3d('CreateMorphs', 'morphsData', [ac.model3d({'basePoint': {'x': 0, 'y': 0, 'z': 0}, 'body': terrain_body(t['xs'], t['ys'], t['Z'], t['zbot']),
                                                                               'layerIndex': L.get(L_TERRAIN, 1), 'id': 'PG-terrain'}, 'morph')], 1)
            out['terrain'] = 'morph' if ok else False
    if v3:
        loc = lambda r: [(x - ox, y - oy) for x, y in r]
        v3 = [(k, loc(o), [loc(h) for h in hs]) for k, o, hs in v3]
        zs = ground(q, [p for _, o, hs in v3 for r in [o] + hs for p in r]); Mv = []; c = 0
        for n, (k, o, hs) in enumerate(v3):
            m_ = sum(len(r) for r in [o] + hs); Mv.append(ac.model3d(voirie_mesh(zs[c:c + m_], o, hs, L.get(VOIRIE_3D[k]), 'PG-%s-%d' % (k, n)), 'mesh')); c += m_
        ok, ko, err = ac.create3d('CreateMeshes', 'meshesData', Mv, 100); out['voirie'] = ok; out['failed'] += ko
        if ko: print('Maillages de voirie refusés (%d) : %s' % (ko, err))
    # ---- arbres et feux de signalisation en objets GDL, posés sur le sol
    if want3d and (q.get('arbres3d', True) or q.get('feux3d', True)):
        bb = zone_bbox(q, polys)
        if bb and q.get('arbres3d', True):
            try: import_trees(ac, q, bb, out)
            except Exception as e: print('Arbres 3D non créés : %s' % e); out['arbres3d_error'] = str(e)
        if bb and q.get('feux3d', True):
            try: import_signals(ac, q, bb, V, out)
            except Exception as e: print('Feux 3D non créés : %s' % e); out['feux3d_error'] = str(e)
    if q.get('morphs') and q.get('coupes', True):
        try: import_sections(ac, q, out)
        except Exception as e: print('Coupes non créées : %s' % e); out['coupes_error'] = str(e)
    if want3d and q.get('gabarits', True):
        bb = zone_bbox(q, polys)
        try:
            if bb: import_gabarits(ac, q, bb, out)
        except Exception as e: print('Gabarits non créés : %s' % e); out['gabarits_error'] = str(e)
    out['existing'] = ac.set_existing(); ac.created = None
    # ---- nuage de points LiDAR HD : en tâche de fond (l'import ci-dessus est déjà fait), puis placé dans ArchiCAD
    if q.get('lidar'):
        bb = zone_bbox(q, polys)
        if not bb: out['lidar_error'] = 'zone inconnue (cochez le plan 2D ou le terrain)'
        elif LIDAR['state'] in ('download', 'place'): out['lidar_error'] = 'un nuage de points est déjà en préparation'
        else:
            LIDAR.update(state='download', progress=0, msg='Nuage de points LiDAR : préparation…', n=0, file=None)
            fams = [int(k) for k in q.get('lidar_fams') or [] if 1 <= int(k) <= 7] or None
            if fams and len(fams) == 7: fams = None
            threading.Thread(target=lidar_job, args=(bb, (ox, oy), float(q.get('z0') or 0), fams, q.get('lidar_ortho', True) is not False), daemon=True).start()
            out['lidar_pending'] = True
    return out

# ------------------------------------------------------------------ relais : sert Paris-graphie en local et reçoit les imports

# Ajouts du relais à la fenêtre « Importer dans ArchiCAD » de la page (servie par le relais) : case du nuage de points,
# libellés à jour, compte rendu du LiDAR. Si la page change de structure, ces ajouts ne font rien et l'import reste possible.
PAGE_JS = r'''<script>/* Paris-graphie pour ArchiCAD (relais local) */
(function(){
 const T=(el,a,b)=>{if(!el)return;const tw=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let n;while((n=tw.nextNode()))if(n.nodeValue.indexOf(a)>=0){n.nodeValue=n.nodeValue.replace(a,b);return;}};
 const ls=(k,v)=>{try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v);}catch(e){return null;}};
 const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
 const deco=w=>{if(w.dataset.pgr)return;w.dataset.pgr=1;
  T(w.querySelector('.acz'),'Tout va dans le calque ArchiCAD, sans géoréférencement.','Un calque par élément, dans le dossier de calques Paris-graphie, statut Existant, sans géoréférencement.');
  const l2=w.querySelector('.ac2d'),l3=w.querySelector('.ac3d'),lt=w.querySelector('.actr');
  if(l2)T(l2.parentNode,'Plan 2D : bâtiments, calques affichés, noms de rues','Plan 2D : emprises bâties (Apur) et trottoirs hachurés, bâti cadastral, parcelles, végétation, calques affichés');
  if(l3)T(l3.parentNode,'Bâtiments en volumes (hauteur médiane)','Bâtiments en dalles (hauteur médiane), trottoirs en maillages, maquette blanche');
  if(lt)T(lt.parentNode,'Terrain (relief au pas de 10 m)','Terrain en maillage (relief au pas de 10 m)');
  const after=lt?lt.parentNode:(l3?l3.parentNode:null);if(!after)return;
  const lab=document.createElement('label');lab.innerHTML='<input type="checkbox" class="aclid"> Nuage de points LiDAR HD (objet placé à l\'origine du projet)';
  after.parentNode.insertBefore(lab,after.nextSibling);const c=lab.querySelector('input');c.checked=ls('pgAcLidar')==='1';
  /* options du nuage : couleurs et familles de points gardées */
  const FAM=['Sol','Végétation basse','Végétation moyenne','Végétation haute','Bâti','Eau','Autre'];const lf=(ls('pgAcLidFam')||'1234567');
  const lo=document.createElement('div');lo.className='aclido';lo.style.cssText='margin:2px 0 6px 22px;font-size:12px;line-height:1.7';
  lo.innerHTML='Couleurs <select class="aclcol"><option value="ortho">de l\'orthophoto IGN</option><option value="classes">par famille</option></select><br>'+
   FAM.map((n,i)=>'<label style="display:inline-block;margin-right:9px;white-space:nowrap"><input type="checkbox" class="aclf" value="'+(i+1)+'"'+(lf.indexOf(String(i+1))>=0?' checked':'')+'> '+n+'</label>').join('');
  lab.parentNode.insertBefore(lo,lab.nextSibling);const cs=lo.querySelector('select');cs.value=ls('pgAcLidCol')||'ortho';cs.onchange=()=>ls('pgAcLidCol',cs.value);
  lo.querySelectorAll('.aclf').forEach(x=>x.onchange=()=>ls('pgAcLidFam',[...lo.querySelectorAll('.aclf')].filter(y=>y.checked).map(y=>y.value).join('')));
  const sl=()=>{lo.style.display=c.checked?'':'none';};sl();c.onchange=()=>{ls('pgAcLidar',c.checked?'1':'0');sl();};
  /* objets GDL en 3D, passages piétons et stationnement */
  const opt=(cls,key,txt,ref)=>{const l=document.createElement('label');l.innerHTML='<input type="checkbox" class="'+cls+'"> '+txt;ref.parentNode.insertBefore(l,ref);const i=l.querySelector('input');i.checked=ls(key)!=='0';i.onchange=()=>ls(key,i.checked?'1':'0');return l;};
  opt('acarb','pgAcArb','Arbres en 3D (objets GDL, calque PG - Arbres 3D)',lab);opt('acfeu','pgAcFeu','Feux de signalisation en 3D (objets GDL)',lab);
  if(l2){opt('acppi','pgAcPpi','Passages piétons (plan 2D)',lab);opt('acstat','pgAcStat','Places de stationnement sur voie (plan 2D, par régime)',lab);}
  const lg=document.createElement('label');lg.innerHTML='<input type="checkbox" class="acgab"> Gabarits sur rue du PLU (profils complexes)';
  after.parentNode.insertBefore(lg,after.nextSibling);const cg=lg.querySelector('input');cg.checked=ls('pgAcGab')!=='0';cg.onchange=()=>ls('pgAcGab',cg.checked?'1':'0');
  const lc=document.createElement('label');lc.innerHTML='<input type="checkbox" class="accut"> Coupes de la fiche (façades sur rue du bâtiment à l\'origine)';
  after.parentNode.insertBefore(lc,lg);const cc=lc.querySelector('input');cc.checked=ls('pgAcCut')!=='0';cc.onchange=()=>ls('pgAcCut',cc.checked?'1':'0');
  /* feuille de travail du plan 2D : choisie ici plutôt que dans une fenêtre du système */
  if(l2){const r=document.createElement('div');r.className='acr';r.innerHTML='<b>Plan 2D dans</b><select class="acws" style="max-width:100%"><option value="new">Nouvelle feuille de travail</option><option value="plan">Plan d\'étage (pas de feuille)</option></select>';
   const blk=l2.closest('.acr');blk.parentNode.insertBefore(r,blk.nextSibling);const sel=r.querySelector('select');
   const sync=()=>{r.style.display=l2.checked?'':'none';};l2.addEventListener('change',sync);sync();
   fetch('/__archicad/worksheets',{cache:'no-store'}).then(x=>x.json()).then(j=>{if(!j||!j.ok)return;const g=document.createElement('optgroup');g.label='Feuilles de travail existantes';
    for(const ws of j.worksheets||[]){const o=document.createElement('option');o.value=JSON.stringify(ws.databaseId);o.textContent=ws.name;g.appendChild(o);}
    if(g.children.length)sel.insertBefore(g,sel.lastChild);const v=ls('pgAcWs');if(v&&[...sel.options].some(o=>o.value===v))sel.value=v;}).catch(()=>{});
   sel.onchange=()=>ls('pgAcWs',sel.value);}};
 /* import de la coupe retiré : les coupes sont créées dans ArchiCAD avec l'import de la zone */
 {const st=document.createElement('style');st.textContent='#cutac{display:none!important}';document.head.appendChild(st);}
 new MutationObserver(()=>{const w=document.getElementById('acw');if(w)deco(w);}).observe(document.documentElement,{childList:true,subtree:true});
 /* suivi du nuage de points, préparé en tâche de fond par le relais */
 const poll=()=>fetch('/__archicad/lidar',{cache:'no-store'}).then(x=>x.json()).then(j=>{let e=document.getElementById('pglid');
  if(!e){e=document.createElement('div');e.id='pglid';e.style.cssText='position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:9999;max-width:min(680px,92vw);background:#1d2a36;color:#fff;font:13px/1.4 Inter,system-ui,sans-serif;padding:10px 34px 10px 14px;border-radius:8px;box-shadow:0 4px 18px rgba(0,0,0,.35)';document.body.appendChild(e);}
  const run=j.state==='download'||j.state==='place',pc=Math.max(0,Math.min(100,j.progress||0)),col=j.state==='error'?'#d9544d':'#ffd27f';
  e.innerHTML='<div>'+esc(j.msg)+'</div>'+(run||j.state==='done'?'<div role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="'+pc+'" style="margin-top:7px;height:6px;border-radius:3px;background:rgba(255,255,255,.18);overflow:hidden"><div style="height:100%;width:'+pc+'%;background:'+col+';transition:width .4s"></div></div>':'')+
   '<button type="button" aria-label="Fermer" style="position:absolute;right:8px;top:6px;background:none;border:0;color:#fff;font-size:16px;cursor:pointer">✕</button>';e.querySelector('button').onclick=()=>e.remove();
  if(run)setTimeout(poll,1000);}).catch(()=>setTimeout(poll,3000));
 const of=window.fetch.bind(window);
 window.fetch=function(u,o){
  if(typeof u==='string'&&u.indexOf('/__archicad/import')===0&&o&&typeof o.body==='string'){
   try{const b=JSON.parse(o.body);if(b.kind==='plan'){const w=document.getElementById('acw'),c=w&&w.querySelector('.aclid'),s=w&&w.querySelector('.acws');
    b.lidar=!!(c&&c.checked);if(w){const cs=w.querySelector('.aclcol');b.lidar_ortho=!cs||cs.value!=='classes';b.lidar_fams=[...w.querySelectorAll('.aclf')].filter(y=>y.checked).map(y=>+y.value);
     const g_=(k)=>{const e=w.querySelector(k);return !e||e.checked;};b.arbres3d=g_('.acarb');b.feux3d=g_('.acfeu');b.passages=g_('.acppi');b.stationnement=g_('.acstat');}const g=w&&w.querySelector('.acgab');b.gabarits=!g||g.checked;const k=w&&w.querySelector('.accut');b.coupes=!k||k.checked;if(s){const v=s.value;b.worksheet=v==='new'||v==='plan'?v:JSON.parse(v);if(v==='new')b.worksheetName='Paris-graphie '+new Date().toLocaleDateString('fr-FR');}
    o=Object.assign({},o,{body:JSON.stringify(b)});}}catch(e){}
   return of(u,o).then(r=>{r.clone().json().then(j=>{if(!j||!j.ok)return;if(j.lidar_pending)poll();
    if(j.lidar_error)setTimeout(()=>{const s=document.querySelector('#acw .acs');if(s){const e=document.createElement('div');e.style.marginTop='6px';e.textContent='Nuage LiDAR : '+j.lidar_error;s.appendChild(e);}},100);
    const x=[];if(j.arbres3d!=null)x.push(j.arbres3d+' arbres 3D');if(j.feux3d!=null)x.push(j.feux3d+' mâts de feux');if(j.passages!=null)x.push(j.passages+' passages piétons');if(j.stationnement!=null)x.push(j.stationnement+' emplacements de stationnement');
    ['arbres3d_error','feux3d_error'].forEach(k=>{if(j[k])x.push(k.replace('3d_error',' 3D non créés')+' : '+j[k]);});
    if(x.length)setTimeout(()=>{const s=document.querySelector('#acw .acs');if(s){const e=document.createElement('div');e.style.marginTop='6px';e.textContent=x.join(' · ');s.appendChild(e);}},120);}).catch(()=>{});return r;});}
  return of(u,o);};
})();</script>'''

def serve(open_browser=True):
    import http.server, webbrowser
    ac_ = {'ac': None}
    def ac():
        if ac_['ac'] is None: ac_['ac'] = AC()
        return ac_['ac']
    def project():
        try:
            r = ac().tapir('GetProjectInfo', {})
            return r.get('projectName') or r.get('projectLocation')
        except Exception: return None
    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def _json(self, code, obj):
            b = json.dumps(obj).encode('utf-8'); self.send_response(code); self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            if self.path.startswith('/__archicad/lidar'): return self._json(200, dict(LIDAR, ok=True))
            if self.path.startswith('/__archicad/worksheets'):     # pour un choix de feuille dans la page
                try: return self._json(200, {'ok': True, 'worksheets': [{'name': n, 'databaseId': db} for n, db in ac().worksheets()]})
                except Exception as e: ac_['ac'] = None; return self._json(200, {'ok': False, 'error': str(e)})
            if self.path.startswith('/__archicad/status'):
                try:
                    if not AC.raw(ac().port, 'API.IsAlive', timeout=2).get('result', {}).get('isAlive'): raise RuntimeError('ArchiCAD ne répond pas')
                    return self._json(200, {'ok': True, 'port': ac().port, 'project': project(), 'version': VERSION})
                except Exception as e: ac_['ac'] = None; return self._json(200, {'ok': False, 'error': str(e)})
            try:
                rq = urllib.request.Request(SITE + self.path, headers=UA)
                with urllib.request.urlopen(rq, timeout=120) as r:
                    body = r.read(); self.send_response(r.status)
                    html = 'text/html' in (r.headers.get('Content-Type') or '') and b'</body>' in body
                    if html: k_ = body.rfind(b'</body>'); body = body[:k_] + PAGE_JS.encode('utf-8') + body[k_:]     # le dernier : la page en cite d'autres dans ses scripts
                    for k in ('Content-Type', 'Cache-Control') + (() if html else ('ETag', 'Last-Modified')):
                        if r.headers.get(k): self.send_header(k, r.headers[k])
            except urllib.error.HTTPError as e:
                body = e.read() or b''; self.send_response(e.code); self.send_header('Content-Type', e.headers.get('Content-Type', 'text/plain'))
            except Exception as e:
                body = ('Paris-graphie injoignable : %s' % e).encode('utf-8'); self.send_response(502); self.send_header('Content-Type', 'text/plain; charset=utf-8')
            self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_POST(self):
            if not self.path.startswith('/__archicad/import'): return self._json(404, {'ok': False})
            try:
                q = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))).decode('utf-8'))
                if q.get('kind') == 'coupe': return self._json(200, {'ok': False, 'error': "l'import de la coupe est retiré : importez la zone, les coupes sont créées dans ArchiCAD"})
                res = import_plan(ac(), q)
                print('Import %s : %s' % (q.get('kind'), res)); self._json(200, dict(res, ok=True))
            except Exception as e:
                ac_['ac'] = None; print('Erreur :', e); self._json(200, {'ok': False, 'error': str(e)})
    srv = None
    for port in range(19790, 19800):
        try: srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), H); break
        except OSError:
            try:        # un relais tourne déjà sur ce port : on rouvre simplement la page
                with urllib.request.urlopen('http://127.0.0.1:%d/__archicad/status' % port, timeout=2) as r: json.loads(r.read())
                if open_browser: webbrowser.open('http://127.0.0.1:%d/' % port)
                return
            except Exception: continue
    if srv is None: raise RuntimeError('aucun port libre entre 19790 et 19799')
    url = 'http://127.0.0.1:%d/' % srv.server_address[1]
    print('Paris-graphie pour ArchiCAD %s : %s (laissez cette fenêtre ouverte ; Ctrl+C pour arrêter)' % (VERSION, url))
    if open_browser: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == '__main__':
    args = sys.argv[1:]; i = 0
    while i < len(args):      # la palette Tapir passe le port de l'instance ArchiCAD
        a = args[i]
        if a in ('--port', '-p') and i + 1 < len(args) and args[i + 1].isdigit(): AC.PORT = int(args[i + 1]); i += 2; continue
        if a.startswith('--port='): AC.PORT = int(a.split('=', 1)[1])
        elif a.isdigit() and 19723 <= int(a) <= 19743: AC.PORT = int(a)
        i += 1
    serve('--no-browser' not in args)
