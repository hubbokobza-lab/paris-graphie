#!/usr/bin/env python3
"""Paris-graphie pour ArchiCAD (Bouchaud Architectes).

Lancé depuis la palette Tapir d'ArchiCAD (ou en double-cliquant le lanceur), ce relais ouvre Paris-graphie dans le navigateur,
en « mode ArchiCAD » : la page est servie depuis cet ordinateur (127.0.0.1), et ce que l'on choisit d'importer
(zone du plan en 2D, bâtiments en volumes, terrain, coupe AA' en feuille de travail) est envoyé ici puis créé dans le projet
ouvert par l'add-on Tapir, dans le calque ArchiCAD. Rien n'est géoréférencé : l'origine (0,0) et le 0 du projet (en m NGF)
sont choisis dans la page.

Prérequis : ArchiCAD 25 ou plus récent avec l'add-on Tapir, Python 3 (bibliothèque standard seulement).
Données ouvertes : Apur (ODbL), Ville de Paris, IGN (Licence Ouverte), BAN. Contact : h.bokobza@bouchaudarchitectes.com
"""
import json, math, re, sys, threading, urllib.error, urllib.parse, urllib.request

VERSION = '2.0'
UA = {'User-Agent': 'Paris-graphie-ArchiCAD/%s (Bouchaud Architectes)' % VERSION}
APUR = 'https://carto2.apur.org/apur/rest/services/OPENDATA/EMPRISE_BATIE_PARIS/MapServer/0/query'
GEOCODE = 'https://data.geopf.fr/geocodage/search'
ALTI = 'https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json'
LAYERS = {'bati': 'Paris-graphie - Bâti (hauteur médiane)', 'batimax': 'Paris-graphie - Bâti (hauteur maximale)',
          'terrain': 'Paris-graphie - Terrain IGN'}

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
        """Crée (ou retrouve) les calques et renvoie {nom: index}."""
        self.tapir('CreateLayers', {'layerDataArray': [{'name': n, 'isHidden': False, 'isLocked': False} for n in names], 'overwriteExisting': True})
        at = self.tapir('GetAttributesByType', {'attributeType': 'Layer'})
        out = {}
        for a in at.get('attributes', []):
            if a.get('name') in names: out[a['name']] = int(a['index'])
        return out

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

LAYER = 1           # calque « Calque ArchiCAD » (index 1 dans tout projet)
TEXT_MM = 5.0       # hauteur des textes : 1 m de hauteur dans le DXF -> 5 mm sur le papier

def import_plan(ac, q):
    out = {'lines': 0, 'texts': 0, 'morphs': 0, 'terrain': False, 'failed': 0}
    ox, oy = q.get('origin93') or (0, 0)
    if q.get('dxf'):
        polys, texts = dxf_parse(q['dxf'])
        P = [{'coordinates': [{'x': round(x - ox, 3), 'y': round(y - oy, 3)} for x, y in (pts + [pts[0]] if closed else pts)], 'layerIndex': LAYER} for pts, closed, lay in polys if lay != 'CADRE_ZONE']
        for i in range(0, len(P), 400):
            try: ac.tapir('CreatePolylines', {'polylinesData': P[i:i + 400]}); out['lines'] += len(P[i:i + 400])
            except Exception: out['failed'] += len(P[i:i + 400])
        T = [{'coordinate': {'x': round(x - ox, 3), 'y': round(y - oy, 3), 'z': 0}, 'text': s_, 'height': round(max(1.0, h * TEXT_MM), 1),
              'angle': math.radians(a), 'layerIndex': LAYER} for x, y, h, s_, a, lay in texts if s_.strip() and lay != 'INFO']
        for i in range(0, len(T), 300):
            try: ac.tapir('CreateTexts', {'textsData': T[i:i + 300]}); out['texts'] += len(T[i:i + 300])
            except Exception: out['failed'] += len(T[i:i + 300])
    M = []
    for m in q.get('morphs') or []:
        for outer, holes in parts_local(m['rings']):
            if m['z1'] - m['z0'] < 0.2: continue
            M.append({'basePoint': {'x': 0, 'y': 0, 'z': 0}, 'body': prism(outer, holes, m['z0'], m['z1']), 'layerIndex': LAYER, 'id': m.get('id')})
    for i in range(0, len(M), 150):
        try: ac.tapir('CreateMorphs', {'morphsData': M[i:i + 150]}); out['morphs'] += len(M[i:i + 150])
        except Exception:
            for m in M[i:i + 150]:
                try: ac.tapir('CreateMorphs', {'morphsData': [m]}); out['morphs'] += 1
                except Exception: out['failed'] += 1
    t = q.get('terrain')
    if t:
        ac.tapir('CreateMorphs', {'morphsData': [{'basePoint': {'x': 0, 'y': 0, 'z': 0}, 'body': terrain_body(t['xs'], t['ys'], t['Z'], t['zbot']), 'layerIndex': LAYER, 'id': 'PG-terrain'}]})
        out['terrain'] = True
    return out

def import_coupe(ac, q):
    polys, texts = dxf_parse(q.get('dxf', ''))
    name = (q.get('name') or "Coupe AA'")[:120]
    r = ac.tapir('CreateWorksheets', {'worksheetsData': [{'name': name, 'referenceId': 'PG'}]})
    ws = (r.get('worksheets') or r.get('results') or [r])[0]
    db = ws.get('databaseId') or ws.get('worksheet', {}).get('databaseId')
    if not db: raise RuntimeError('feuille de travail créée, mais sans identifiant de base renvoyé : %s' % json.dumps(r)[:300])
    out = {'lines': 0, 'texts': 0, 'failed': 0, 'worksheet': name}
    P = [{'coordinates': [{'x': round(x, 3), 'y': round(y, 3)} for x, y in (pts + [pts[0]] if closed else pts)]} for pts, closed, lay in polys]
    for i in range(0, len(P), 400):
        try: ac.tapir('CreatePolylines', {'polylinesData': P[i:i + 400], 'databaseId': db}); out['lines'] += len(P[i:i + 400])
        except Exception: out['failed'] += len(P[i:i + 400])
    T = [{'coordinate': {'x': round(x, 3), 'y': round(y, 3), 'z': 0}, 'text': s_, 'height': round(max(1.0, h * TEXT_MM), 1), 'angle': math.radians(a)} for x, y, h, s_, a, lay in texts if s_.strip()]
    for i in range(0, len(T), 300):
        try: ac.tapir('CreateTexts', {'textsData': T[i:i + 300], 'databaseId': db}); out['texts'] += len(T[i:i + 300])
        except Exception: out['failed'] += len(T[i:i + 300])
    return out

# ------------------------------------------------------------------ relais : sert Paris-graphie en local et reçoit les imports
SITE = 'https://paris-graphie.bouchaudarchitectes.com'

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
            if self.path.startswith('/__archicad/status'):
                try:
                    if not AC.raw(ac().port, 'API.IsAlive', timeout=2).get('result', {}).get('isAlive'): raise RuntimeError('ArchiCAD ne répond pas')
                    return self._json(200, {'ok': True, 'port': ac().port, 'project': project(), 'version': VERSION})
                except Exception as e: ac_['ac'] = None; return self._json(200, {'ok': False, 'error': str(e)})
            try:
                rq = urllib.request.Request(SITE + self.path, headers=UA)
                with urllib.request.urlopen(rq, timeout=120) as r:
                    body = r.read(); self.send_response(r.status)
                    for k in ('Content-Type', 'Cache-Control', 'ETag', 'Last-Modified'):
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
                res = import_coupe(ac(), q) if q.get('kind') == 'coupe' else import_plan(ac(), q)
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
