"""Étape « Architectes » sans réseau : ce que Wikidata ne rend pas est repris de la dernière version publiée.   python tests/architectes.py"""
import gzip, json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pipeline'))
import step_archi as A
import engine

NB = 600; ko = 0        # 600 édifices, un architecte chacun : 24 lots de 25
A.time.sleep = lambda n: None
V = lambda x: {'value': str(x)}
def edifices():
    return [{'w': V('e/Q%d' % i), 'wLabel': V('Édifice %d' % i), 'a': V('e/Q%d' % (10000 + i)), 'aLabel': V('Architecte %d' % i), 'c': V('Point(2.3 48.8)')} for i in range(1, NB + 1)]
def oeuvres(q):
    return [{'a': V('e/' + a), 'w': V('e/Q%s%d' % (a[1:], k)), 'wLabel': V('Œuvre neuve %d' % k)} for a in re.findall(r'wd:(Q1\d{4})\b', q) for k in (1, 2)]
class G:
    def locate(self, lon, lat, maxd=0): return list(range(len(lon)))
class St:
    def __init__(self, avant):
        self.files = {'archi.json': gzip.compress(json.dumps(avant).encode())} if avant else {}
    def geo(self): return G()
    def put_file(self, n, o): self.files[n] = gzip.compress(json.dumps(o).encode())
def notices(M, DT):
    M['PA1'] = ['Notice', [['X', '', 'x']], '', 'mer']; return {}
A.merimee = notices
AVANT = {'q': {'Q1': ['Ancien', [['Architecte 1', 'Q10001']], 0]}, 'b': {'7': ['Q1']}, 'wa': {'Q%d' % (10000 + i): [['Œuvre publiée', '', 0, 'Q9', 0]] for i in range(1, NB + 1)}}
def essai(panne, avant=AVANT):
    n = [0]
    def rep(u, **k):
        q = urllib.parse.unquote(u); n[0] += 1
        prem = 'wikibase:box' in q
        if panne(prem, q): raise json.JSONDecodeError('coupé', '', 0)
        return {'results': {'bindings': edifices() if prem else oeuvres(q)}}
    A.get_json = rep; st = St(avant); dates = []
    e = A.run(st, lambda *k: dates.extend(k)); return e, json.loads(gzip.decompress(st.files['archi.json'])), dates
def ok(c, t):
    global ko; print(('  ok    ' if c else '  ÉCHEC ') + t); ko += not c

e, r, d = essai(lambda p, q: False)
ok(not e and len(r['q']) == NB and len(r['wa']) == NB and r['wa']['Q10001'][0][0].startswith('Œuvre neuve') and 'wd' in d, 'service normal : tout est neuf')
e, r, d = essai(lambda p, q: 'wd:Q10026 ' in q)
ok(len(e) == 1 and len(r['wa']) == NB and r['wa']['Q10026'][0][0] == 'Œuvre publiée' and r['wa']['Q10001'][0][0].startswith('Œuvre neuve'), 'un lot coupé : lui seul est repris')
e, r, d = essai(lambda p, q: not p)
ok(e and r['q'] == AVANT['q'] and r['b'] == AVANT['b'] and r['wa'] == AVANT['wa'] and 'wd' not in d, 'service en panne en cours de route : version publiée reprise en entier')
e, r, d = essai(lambda p, q: True)
ok(e and r['wa'] == AVANT['wa'] and 'PA1' in r['m'], 'service muet : version publiée reprise, Mérimée à jour')
e, r, d = essai(lambda p, q: True, None)
ok(e and r['q'] == {} and 'PA1' in r['m'], 'service muet sans version publiée : Mérimée seul')

# une étape incomplète est refaite à l'exécution suivante
class S2:
    files = {}
SD = {}; res = [['une erreur']]
def etape(st, c): return res[0]
s = engine.Step('x', etape, 30, 3, dates=['x'], reprise=True)
def tour():
    E = engine.Engine('weekly', S2(), None, None, SD, '2026-12-21'); w = E.due(s); E.run([s]); return w
SD['x'] = '2026-12-21'; tour(); w = tour(); res[0] = []; tour()
ok(w and tour() is None, 'étape incomplète redemandée, puis à jour une fois réussie')
sys.exit(1 if ko else 0)
