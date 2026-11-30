#!/usr/bin/env python3
"""Paris-graphie pour ArchiCAD (Bouchaud Architectes) : contexte urbain d'une adresse parisienne dans le projet ouvert.

Ce qu'il pose, sur des calques « Paris-graphie » :
  - les bâtiments voisins (emprises Apur) extrudés à leur hauteur médiane (et, en option, à leur hauteur maximale),
    posés sur l'altitude médiane du sol relevée par l'Apur ;
  - le terrain (RGE ALTI de l'IGN) sous forme d'une dalle modelée (Morph) ;
  - la coupe AA' d'un lien Paris-graphie (« Copier le lien de la coupe »), comme coupe ArchiCAD.

Coordonnées : Lambert 93 ramené à une origine locale (le point visé, arrondi au mètre), affichée en fin d'import.
Altitudes : NGF IGN69 ; le 0 du projet est réglable (par défaut, le sol au point visé arrondi au mètre).
Données ouvertes : Apur (ODbL), IGN (Licence Ouverte), Base Adresse Nationale (Licence Ouverte).

Prérequis : ArchiCAD (25 et plus) avec l'add-on Tapir, Python 3 (bibliothèque standard seulement).
Lancement : palette Tapir ou palette Python d'ArchiCAD, ou en ligne de commande (python3 paris_graphie_archicad.py).
Contact : h.bokobza@bouchaudarchitectes.com
"""
import json, math, re, sys, threading, urllib.parse, urllib.request

VERSION = '1.2'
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

# ------------------------------------------------------------------ entrée : adresse ou lien Paris-graphie
def parse_entry(txt):
    """-> (x, y, label, coupe) en Lambert 93 ; coupe = ((xa, ya), (xb, yb)) ou None."""
    txt = txt.strip()
    if '://' in txt or txt.startswith('?'):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(txt).query)
        if 'coupe' in q:
            v = [float(t) for t in q['coupe'][0].split(',')]
            a, b = l93(v[0], v[1]), l93(v[2], v[3])
            d = v[4] if len(v) > 4 and v[4] > 0 else 20
            return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 'coupe AA\' du lien Paris-graphie', (a, b, d)
        if 'b' in q:
            lo, la = [float(t) for t in q['b'][0].split(',')]
            x, y = l93(lo, la); return x, y, 'bâtiment du lien Paris-graphie', None
        raise ValueError('lien Paris-graphie sans bâtiment ni coupe (paramètre b= ou coupe=)')
    m = re.match(r'^\s*(-?\d+(?:\.\d+)?)\s*[,; ]\s*(-?\d+(?:\.\d+)?)\s*$', txt)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        if a > 1000: return a, b, 'coordonnées Lambert 93', None
        lon, lat = (a, b) if a < b else (b, a)
        x, y = l93(lon, lat); return x, y, 'coordonnées', None
    q = txt if re.search(r'paris|750\d\d', txt, re.I) else txt + ' Paris'
    if len(re.sub(r'[^A-Za-zÀ-ÿ]', '', txt)) < 3: raise ValueError('saisissez une adresse à Paris (par exemple « 65 bis rue La Fayette ») ou un lien Paris-graphie')
    try: r = get(GEOCODE + '?' + urllib.parse.urlencode({'q': q, 'limit': 1, 'index': 'address'}))
    except Exception as ex: raise ValueError('adresse non reconnue (%s) : %s' % (txt, ex))
    if not r.get('features'): raise ValueError('adresse introuvable : %s' % txt)
    p = r['features'][0]['properties']
    if not str(p.get('citycode', '')).startswith('751'): raise ValueError('adresse hors de Paris : %s' % p.get('label'))
    return float(p['x']), float(p['y']), p['label'], None

# ------------------------------------------------------------------ données
def buildings(x, y, r, log):
    env = {'xmin': x - r, 'ymin': y - r, 'xmax': x + r, 'ymax': y + r, 'spatialReference': {'wkid': 2154}}
    base = {'where': '1=1', 'geometry': json.dumps(env), 'geometryType': 'esriGeometryEnvelope', 'inSR': 2154, 'outSR': 2154,
            'spatialRel': 'esriSpatialRelIntersects', 'outFields': 'OBJECTID,h_med,h_max,al_med_mnt,an_const', 'f': 'json',
            'orderByFields': 'OBJECTID', 'resultRecordCount': 1000}
    out = []; off = 0
    while True:
        d = get(APUR + '?' + urllib.parse.urlencode(dict(base, resultOffset=off)))
        f = d.get('features', [])
        out += f; off += len(f)
        if not f or not d.get('exceededTransferLimit'): break
    log('Apur : %d bâtiments dans un carré de %d m de côté' % (len(out), 2 * r))
    return out

def elevations(pts, log):
    """Altitudes IGN (RGE ALTI, NGF IGN69) de points Lambert 93, par paquets."""
    z = []
    for i in range(0, len(pts), 120):
        ll = [wgs(*p) for p in pts[i:i + 120]]
        u = ALTI + '?' + urllib.parse.urlencode({'lon': '|'.join('%.6f' % a for a, _ in ll), 'lat': '|'.join('%.6f' % b for _, b in ll),
                                                 'resource': 'ign_rge_alti_wld', 'zonly': 'true', 'delimiter': '|'})
        z += [v if v > -100 else None for v in get(u)['elevations']]
    return z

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

# ------------------------------------------------------------------ import
def run(entry, radius, opts, log, z0_user=None):
    x, y, label, coupe = parse_entry(entry)
    log('Point visé : %s (Lambert 93 %.1f, %.1f)' % (label, x, y))
    ac = AC(); log('ArchiCAD trouvé (port %d)' % ac.port)
    OX, OY = round(x), round(y)
    feats = buildings(x, y, radius, log)
    zg = elevations([(x, y)], log)[0]
    Z0 = z0_user if z0_user is not None else (round(zg) if zg is not None else 35.0)
    log('Origine du projet : X = %d, Y = %d (Lambert 93) ; 0 du projet = %.2f m NGF (sol au point visé : %s m)' % (OX, OY, Z0, '%.2f' % zg if zg is not None else '?'))
    lay = ac.layers([LAYERS[k] for k in ('bati', 'batimax', 'terrain') if opts.get(k)])
    made = 0; fails = 0
    if opts.get('bati') or opts.get('batimax'):
        for key, hk in (('bati', 'h_med'), ('batimax', 'h_max')):
            if not opts.get(key): continue
            M = []; made = 0
            for f in feats:
                a = f.get('attributes', {}); h = a.get(hk) or a.get('h_med'); zs = a.get('al_med_mnt')
                if not h or h <= 0 or zs is None: continue
                if key == 'batimax' and (a.get('h_max') or 0) <= (a.get('h_med') or 0) + 0.5: continue
                for outer, holes in parts(f['geometry'].get('rings', [])):
                    loc = lambda r: [(p[0] - OX, p[1] - OY) for p in r]
                    zb_ = zs - Z0 + (a.get('h_med') if key == 'batimax' else 0)
                    M.append({'basePoint': {'x': 0, 'y': 0, 'z': 0}, 'body': prism(loc(outer), [loc(h_) for h_ in holes], zb_, zs - Z0 + h),
                              'layerIndex': lay.get(LAYERS[key]), 'id': 'PG-%s' % a.get('OBJECTID', '')})
            for i in range(0, len(M), 150):
                try: ac.tapir('CreateMorphs', {'morphsData': M[i:i + 150]}); made += len(M[i:i + 150])
                except Exception as e:
                    for m in M[i:i + 150]:      # paquet refusé : un par un, pour ne perdre que les volumes invalides
                        try: ac.tapir('CreateMorphs', {'morphsData': [m]}); made += 1
                        except Exception: fails += 1
            log('Bâti (%s) : %d volumes posés' % ('hauteur médiane' if hk == 'h_med' else 'hauteur maximale', made))
    if opts.get('terrain'):
        st = max(4.0, radius / 30.0); n = int(2 * radius / st) + 1
        xs = [x - radius + i * st for i in range(n)]; ys = [y - radius + j * st for j in range(n)]
        log('Terrain IGN : %d points à interroger…' % (n * n))
        zz = elevations([(a, b) for b in ys for a in xs], log)
        good = [v for v in zz if v is not None] or [Z0]
        Z = [[(zz[j * n + i] if zz[j * n + i] is not None else min(good)) - Z0 for i in range(n)] for j in range(n)]
        body = terrain_body([a - OX for a in xs], [b - OY for b in ys], Z, min(good) - Z0 - 3)
        ac.tapir('CreateMorphs', {'morphsData': [{'basePoint': {'x': 0, 'y': 0, 'z': 0}, 'body': body, 'layerIndex': lay.get(LAYERS['terrain']), 'id': 'PG-terrain'}]})
        log('Terrain : maillage de %d × %d points, pas de %.0f m, sous-face à 3 m sous le point le plus bas' % (n, n, st))
    if coupe and opts.get('coupe'):
        (xa, ya), (xb, yb), dep = coupe
        ac.tapir('CreateSections', {'sectionsData': [{'startCoordinate': {'x': xa - OX, 'y': ya - OY}, 'endCoordinate': {'x': xb - OX, 'y': yb - OY},
                                                     'depth': dep, 'name': "Paris-graphie AA'", 'id': "A/A'"}]})
        log("Coupe AA' créée (profondeur %g m, vue vers la gauche du trait, comme sur Paris-graphie)" % dep)
    if fails: log('%d volumes refusés par ArchiCAD (emprises Apur invalides), ignorés' % fails)
    log('Terminé. Données ouvertes : Apur (emprises et hauteurs, ODbL), IGN (RGE ALTI, Licence Ouverte), BAN.')

# ------------------------------------------------------------------ interface (page web locale : marche avec n'importe quel Python, Mac et Windows)
PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Paris-graphie pour ArchiCAD</title>
<style>body{font:15px -apple-system,Segoe UI,Inter,sans-serif;background:#f9fafb;color:#1d2a36;max-width:640px;margin:40px auto;padding:0 20px}
h1{font-size:22px;margin:0 0 4px;color:#1a486a}p.s{color:#55606b;margin:0 0 22px}label{display:block;margin:10px 0 4px;font-weight:600}
input[type=text]{width:100%;box-sizing:border-box;padding:10px 12px;border:1px solid #c9d2da;border-radius:8px;font-size:15px}
.r{display:flex;gap:18px;align-items:end;flex-wrap:wrap}.r>div{flex:1}select,input.z{padding:8px;border:1px solid #c9d2da;border-radius:8px;font-size:15px;width:100%;box-sizing:border-box}
.c{margin:14px 0}.c label{font-weight:400;display:flex;gap:8px;align-items:center;margin:6px 0}
button{background:#1a486a;color:#fff;border:0;border-radius:999px;padding:11px 22px;font-size:15px;font-weight:600;cursor:pointer}button:disabled{opacity:.5}
pre{background:#0f1a24;color:#dbe3e9;border-radius:8px;padding:12px 14px;white-space:pre-wrap;min-height:120px;font:12.5px Menlo,Consolas,monospace}
small{color:#8a96a3}</style></head><body>
<h1>Paris-graphie pour ArchiCAD</h1><p class="s">Contexte urbain d'une adresse parisienne dans le projet ArchiCAD ouvert (données ouvertes Apur, IGN, BAN).</p>
<label for="e">Adresse à Paris, ou lien Paris-graphie (bâtiment ou coupe AA')</label><input type="text" id="e" placeholder="65 bis rue La Fayette" autofocus>
<div class="r"><div><label for="r">Rayon</label><select id="r"><option>50</option><option selected>100</option><option>150</option><option>200</option><option>300</option></select></div>
<div><label for="z">0 du projet en m NGF <small>(vide : sol au point visé)</small></label><input class="z" id="z" type="text"></div></div>
<div class="c"><label><input type="checkbox" id="bati" checked> Bâtiments à leur hauteur médiane (Apur)</label>
<label><input type="checkbox" id="batimax"> Surcroît jusqu'à la hauteur maximale (calque à part)</label>
<label><input type="checkbox" id="terrain" checked> Terrain (IGN RGE ALTI)</label>
<label><input type="checkbox" id="coupe" checked> Coupe AA' si le lien en contient une</label></div>
<button id="go">Importer dans ArchiCAD</button><pre id="log">ArchiCAD doit être ouvert sur un projet, avec l'add-on Tapir.</pre>
<small>Bouchaud Architectes · v__V__ · fermez cet onglet et la fenêtre du Terminal quand vous avez fini.</small>
<script>const $=i=>document.getElementById(i);let t=null;
$('e').onkeydown=e=>{if(e.key==='Enter')$('go').click();};
$('go').onclick=async()=>{$('go').disabled=true;$('log').textContent='';
 const b={entry:$('e').value,radius:+$('r').value,z0:$('z').value,opts:{bati:$('bati').checked,batimax:$('batimax').checked,terrain:$('terrain').checked,coupe:$('coupe').checked}};
 await fetch('/run',{method:'POST',body:JSON.stringify(b)});
 t=setInterval(async()=>{const j=await fetch('/log').then(r=>r.json()).catch(()=>null);if(!j)return;$('log').textContent=j.lines.join('\\n');if(j.done){clearInterval(t);$('go').disabled=false;}},500);};
</script></body></html>"""

def ui():
    import http.server, webbrowser
    st = {'lines': [], 'done': True}
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, code, body, ct):
            b = body.encode('utf-8'); self.send_response(code); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            if self.path.startswith('/log'): self._send(200, json.dumps(st), 'application/json')
            else: self._send(200, PAGE.replace('__V__', VERSION), 'text/html; charset=utf-8')
        def do_POST(self):
            q = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))).decode('utf-8') or '{}')
            if not st['done']: return self._send(409, '{}', 'application/json')
            st['lines'] = []; st['done'] = False
            def job():
                try:
                    z = str(q.get('z0') or '').strip().replace(',', '.')
                    run(q.get('entry', ''), int(q.get('radius', 100)), q.get('opts', {}), st['lines'].append, float(z) if z else None)
                except Exception as ex: st['lines'].append('Erreur : %s' % ex)
                finally: st['done'] = True
            threading.Thread(target=job, daemon=True).start(); self._send(200, '{}', 'application/json')
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); url = 'http://127.0.0.1:%d/' % srv.server_address[1]
    print('Paris-graphie pour ArchiCAD : ouvrez %s (la page s\'ouvre normalement toute seule). Ctrl+C pour arrêter.' % url)
    webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == '__main__':
    # Lancé depuis la palette Tapir (ou Python) d'ArchiCAD, le script reçoit le port de l'instance ArchiCAD (« --port 19723 » ou « 19723 ») :
    # on le retient et on ouvre l'interface. Une adresse en argument lance l'import en ligne de commande.
    args = sys.argv[1:]; words = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ('--port', '-p') and i + 1 < len(args) and args[i + 1].isdigit(): AC.PORT = int(args[i + 1]); i += 2; continue
        if a.startswith('--port='): AC.PORT = int(a.split('=', 1)[1]); i += 1; continue
        if a.isdigit() and 19723 <= int(a) <= 19743 and not words: AC.PORT = int(a); i += 1; continue
        if not a.startswith('-'): words.append(a)
        i += 1
    if words:       # ligne de commande : python3 paris_graphie_archicad.py "65 bis rue La Fayette" [rayon]
        r_ = int(words[1]) if len(words) > 1 and words[1].isdigit() else 100
        run(words[0], r_, {'bati': True, 'terrain': True, 'coupe': True}, print)
    else:
        ui()
