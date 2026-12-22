"""Paris-graphie pour Blender : du contexte (donnees.contexte) aux objets de la scène. Unités en mètres, x vers l'est, y vers le nord du Lambert 93."""
import bpy, json
from mathutils.geometry import delaunay_2d_cdt
from . import donnees

MATIERES = {'bati': ('PG - Bâtiments', (.80, .80, .78, 1)), 'cible': ('PG - Bâtiment de l\'adresse', (.80, .25, .12, 1)), 'terrain': ('PG - Terrain', (.42, .45, .38, 1))}


def matiere(cle):
    nom, rgba = MATIERES[cle]; m = bpy.data.materials.get(nom)
    if m: return m          # déjà là, peut-être modifiée par l'utilisateur : on n'y touche pas
    m = bpy.data.materials.new(nom); m.diffuse_color = rgba
    if not m.use_nodes: m.use_nodes = True
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b: b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = .9
    return m

def triangles(outer, holes):
    """Triangulation d'un polygone à cours : triplets d'indices dans outer + holes, ou None si les anneaux se recoupent."""
    pts = [p for r in [outer] + holes for p in r]; ed = []; i = 0
    for r in [outer] + holes: n = len(r); ed += [(i + k, i + (k + 1) % n) for k in range(n)]; i += n
    v, _, f, ov, _, _ = delaunay_2d_cdt(pts, ed, [], 0, 1e-5)
    if len(v) != len(pts) or any(len(o) != 1 for o in ov): return None
    # dedans ou dehors, de proche en proche à partir du contour (le dedans est à gauche de chaque arête) : sûr même pour des triangles très plats
    T = [[ov[k][0] for k in t] for t in f]; E = {(t[i], t[(i + 1) % 3]): n for n, t in enumerate(T) for i in range(3)}
    bord = set(ed); vus = set(); pile = [E[e] for e in ed if e in E]
    while pile:
        n = pile.pop()
        if n in vus: continue
        vus.add(n); t = T[n]
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if (a, b) not in bord and (b, a) not in bord and (b, a) in E: pile.append(E[b, a])
    return [T[n] for n in sorted(vus)] if all(e in E for e in ed) else None

def volume(parties, h, cx, cy):
    """(sommets, faces) du bâtiment extrudé de 0 à h, faces tournées vers l'extérieur ; h = 0 : emprise seule."""
    V, F = [], []
    for outer, holes in parties:
        T = triangles(outer, holes) if holes else None
        if holes and T is None: holes = []           # cour qui recoupe le contour : bâtiment plein plutôt que maillage ouvert
        L = [outer] + holes; n = sum(map(len, L)); b = len(V); T = T or [list(range(len(outer)))]
        for z in ((0, h) if h else (0,)): V += [(x - cx, y - cy, z) for r in L for x, y in r]
        t = b + n if h else b; F += [[t + k for k in f] for f in T]
        if not h: continue
        F += [[b + k for k in reversed(f)] for f in T]; i = b
        for r in L:
            m = len(r); F += [[i + k, i + (k + 1) % m, i + (k + 1) % m + n, i + k + n] for k in range(m)]; i += m
    return V, F

def proprietes(o, V, Q, champs=None):
    """Indicateurs en propriétés personnalisées ; la source est dans l'infobulle et, pour les exports, dans « pg_sources » (JSON)."""
    for k, v in V.items():
        o[k] = v; lib, u = (champs or {}).get(k, (k, ''))
        try: o.id_properties_ui(k).update(description='%s%s. Source : %s' % (lib, ' (%s)' % u if u else '', Q[k]))
        except TypeError: pass          # type sans infobulle dans cette version de Blender
    o['pg_sources'] = json.dumps(Q, ensure_ascii=False)


class Construction:
    """Crée les objets un par un (itérateur), pour rendre la main à l'interface entre deux lots. defaire() retire tout ce qui a été créé."""
    def __init__(self, scene, ctx):
        self.scene, self.ctx = scene, ctx; self.objets, self.cible = [], None
        self.total = len(ctx['batiments']) + len(ctx['parcelles']) + bool(ctx['terrain'])
        self.racine = bpy.data.collections.new('Paris-graphie - ' + ctx['adresse']); scene.collection.children.link(self.racine); self.cols = [self.racine]
        c = self.racine; c['pg_type'] = 'import'; c['pg_adresse'] = ctx['adresse']; c['pg_rayon_m'] = ctx['rayon']; c['pg_version'] = donnees.VERSION

    def collection(self, nom):
        c = bpy.data.collections.new(nom); self.racine.children.link(c); self.cols.append(c); return c
    def objet(self, nom, me, col, typ, src, lieu=(0, 0, 0)):
        o = bpy.data.objects.new(nom, me); o.location = lieu; o['pg_type'] = typ; col.objects.link(o); self.objets.append(o)
        if src: o['pg_source'] = src
        return o

    def __iter__(self):
        x = self.ctx
        if x['terrain']:
            T = x['terrain']; c = self.collection('Terrain'); I = {}; V = []; F = []
            for j, l in enumerate(T['Z']):
                for i, z in enumerate(l):
                    if z is not None: I[i, j] = len(V); V.append((T['xs'][i], T['ys'][j], z))
            for i, j in I:
                q = [I.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                if None not in q: F.append(q)
            me = bpy.data.meshes.new('PG terrain'); me.from_pydata(V, [], F); me.materials.append(matiere('terrain')); me.shade_smooth()
            self.objet('PG Terrain', me, c, 'terrain', T['source']); yield
        if x['batiments']:
            c = self.collection('Bâtiments')
            for b in x['batiments']:
                P = b['parties']; o0 = P[0][0]; cx = (min(p[0] for p in o0) + max(p[0] for p in o0)) / 2; cy = (min(p[1] for p in o0) + max(p[1] for p in o0)) / 2
                nom = 'PG ' + (b['indicateurs'].get('adresse') or 'bâtiment %s-%d' % (b['carte'], b['rang'])); me = bpy.data.meshes.new(nom)
                me.from_pydata(*[(v, [], f) for v, f in [volume(P, b['hauteur'], cx, cy)]][0]); me.materials.append(matiere('cible' if b['a_l_adresse'] else 'bati'))
                o = self.objet(nom, me, c, 'batiment', None, (cx, cy, b['base'])); proprietes(o, b['indicateurs'], b['sources'], donnees.CHAMPS)
                o['pg_a_l_adresse'] = b['a_l_adresse']; o['pg_hauteur_connue'] = bool(b['hauteur'])
                if b['a_l_adresse']: self.cible = o
                yield
        if x['parcelles']:
            c = self.collection('Parcelles')
            for p in x['parcelles']:
                V, A = [], []
                for r in p['contours']: i = len(V); V += [(a, b, z + .1) for a, b, z in r]; A += [(i + k, i + (k + 1) % len(r)) for k in range(len(r))]      # 10 cm au-dessus du terrain, pour rester visible
                nom = 'PG Parcelle %s %s' % (p['section'], p['numero']); me = bpy.data.meshes.new(nom); me.from_pydata(V, A, [])
                o = self.objet(nom, me, c, 'parcelle', p['source'])
                for k in ('identifiant', 'section', 'numero', 'commune', 'contenance_m2'):
                    if p[k]: o[k] = p[k]
                yield

    def finir(self):
        """Origine et unités de la scène. Renvoie les avertissements."""
        s, W = self.scene, []; u = s.unit_settings
        if u.system != 'METRIC' or abs(u.scale_length - 1) > 1e-6: u.system = 'METRIC'; u.scale_length = 1; W.append('Unités de la scène passées en mètres (échelle 1).')
        x, y, z = self.ctx['origine']; s['pg_origine_l93_x'], s['pg_origine_l93_y'], s['pg_origine_z_ngf'] = x, y, z; s['pg_projection'] = 'EPSG:2154 (RGF93 / Lambert-93), altitudes NGF-IGN69'
        for k, t in (('pg_origine_l93_x', 'Est Lambert 93 du point (0,0,0) de la scène, en mètres'), ('pg_origine_l93_y', 'Nord Lambert 93 du point (0,0,0) de la scène, en mètres'),
                     ('pg_origine_z_ngf', 'Altitude NGF du point (0,0,0) de la scène, en mètres')): s.id_properties_ui(k).update(description=t, precision=2)
        return W

    def defaire(self): retirer(self.objets, self.cols)


def retirer(objets, collections):
    """Supprime ces objets, leurs maillages devenus orphelins, puis les collections restées vides."""
    M = {o.data for o in objets if o.data}
    for o in list(objets): bpy.data.objects.remove(o)
    for m in M:
        if not m.users: bpy.data.meshes.remove(m)
    for c in reversed(list(collections)):
        if not c.objects and not c.children: bpy.data.collections.remove(c)

def imports(scene): return [c for c in scene.collection.children_recursive if c.get('pg_type') == 'import']

def remplacer(scene, garde):
    """Retire l'import précédent de la même adresse : les objets de l'add-on seulement, jamais ceux que l'utilisateur a ajoutés."""
    n = 0
    for c in imports(scene):
        if c == garde or c.get('pg_adresse') != garde.get('pg_adresse'): continue
        retirer([o for o in c.all_objects if o.get('pg_type')], [c, *c.children_recursive]); n += 1
    return n

def origine(scene):
    """(x, y, z) de l'origine gardée dans la scène, tant qu'un import de Paris-graphie s'y trouve ; sinon None."""
    k = ('pg_origine_l93_x', 'pg_origine_l93_y', 'pg_origine_z_ngf')
    return tuple(float(scene[i]) for i in k) if all(i in scene for i in k) and imports(scene) else None
