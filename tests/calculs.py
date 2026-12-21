"""Tests unitaires du pipeline, sans réseau : encodage des flux de data.json et répartition des totaux d'un groupe de bâtiments (pipeline/core.py). python tests/calculs.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pipeline'))
import numpy as np
import core

rng = np.random.default_rng(1)
n = ko = 0
for t, dt in core.DT.items():
    d = np.dtype(dt)
    if d.kind not in 'iu': continue
    info = np.iinfo(d)
    for nom, a in (('vide', np.zeros(0, d)), ('bornes', np.array([info.min, info.max, 0, 1], d)),
                   ('aléatoire', rng.integers(info.min, int(info.max) + 1, 5000, dtype='i8').astype(d)), ('lisse', (np.arange(5000) // 7).astype(d))):
        c, raw = core.encode(a, t)
        b = core.decode(b'xx' + raw, 2, t, len(a), c)
        n += 1
        if b.dtype != d or not np.array_equal(a, b): ko += 1; print('ÉCHEC', t, nom, 'codage', repr(c))
print('%d/%d encodages relus à l\'identique' % (n - ko, n))
# répartition des logements d'un groupe BDNB entre ses bâtiments : la somme des parts redonne le total, quel que soit le découpage
m = k2 = 0
for essai in range(300):
    ng = int(rng.integers(1, 40)); N = int(rng.integers(1, 200))
    grp = rng.integers(-1, ng, N); tg = rng.integers(0, 500, ng); tot = np.where(grp >= 0, tg[np.maximum(grp, 0)], 0)
    poids = rng.random(N) * rng.integers(0, 2, N) * (essai % 3 > 0)          # des poids nuls, et un essai sur trois sans aucun poids
    p = core.repartir(tot, grp, poids); m += 1
    S = np.bincount(grp[grp >= 0], weights=p[grp >= 0], minlength=ng); pres = np.bincount(grp[grp >= 0], minlength=ng) > 0
    if (p < 0).any() or p[grp < 0].any() or not np.array_equal(S[pres], tg[pres]): k2 += 1; print('ÉCHEC répartition, essai', essai)
p = core.repartir(np.array([10, 10, 10, 7, 0]), np.array([0, 0, 0, 1, 2]), np.array([3000., 1000., 0., 5., 9.]))
if p.tolist() != [8, 2, 0, 7, 0]: k2 += 1; print('ÉCHEC répartition, cas d\'école :', p.tolist())
m += 1
print('%d/%d répartitions exactes' % (m - k2, m))
ko += k2
# datation des notices Mérimée : siècles écrits en toutes lettres, années, campagnes secondaires
import step_archi
for e, r in [(('1546;1549', '2e quart 16e siècle', ''), ['1546 ; 1549', '2e quart 16e siècle', 1525, 1550]),
             (('', '1ère moitié 17e siècle', '4e quart 19 siècle'), ['', '1ère moitié 17e siècle ; 4e quart 19 siècle', 1600, 1900]),
             (('', 'limite 19e siècle 20e siècle', ''), ['', 'limite 19e siècle 20e siècle', 1875, 1925]),
             (('1961-1965', '20e siècle', '20e siècle'), ['1961-1965', '20e siècle', 1900, 2000]),
             (('', 'milieu 18e siècle', ''), ['', 'milieu 18e siècle', 1725, 1775]), (('', 'fin 1er quart 20e siècle', ''), ['', 'fin 1er quart 20e siècle', 1900, 1925]),
             (('', 'Moyen Age', ''), ['', 'Moyen Age', 0, 0]), (('', '', ''), None)]:
    if step_archi.datation(*e) != r: ko += 1; print('ÉCHEC datation', e, step_archi.datation(*e))
print('datation des notices : vérifiée')
# chargement en deux temps : d1.json et d2.json redonnent exactement les flux de data.json, deux fois de suite les mêmes octets
import gzip, json, struct, tempfile, os, hashlib
def lire(p):
    raw = gzip.decompress(open(p, 'rb').read()); hl = struct.unpack('<I', raw[:4])[0]; H = json.loads(raw[4:4 + hl]); o = 4 + hl; F = {}
    for k, t, n, *c in H['streams']:
        a = core.decode(raw, o, t, n, c[0] if c else ''); o += a.nbytes; F[k] = a
    return H, F
with tempfile.TemporaryDirectory() as d:
    F0 = {'rl': ('I', rng.integers(0, 9999, 40)), 'dl': ('h', rng.integers(-300, 300, 900)), 'h_med': ('H', rng.integers(0, 600, 30)),
          'bd': ('B', rng.integers(0, 8, 30)), 'pm2': ('H', rng.integers(0, 20000, 30)), 'own_n': ('I', rng.integers(0, 70000, 30))}
    E = [(k, t, len(a)) + core.encode(np.asarray(a).astype(np.dtype(core.DT[t])), t) for k, (t, a) in F0.items()]
    hj = json.dumps({'n': 30, 'q': 10, 'streams': [[k, t, n] + ([c] if c else []) for k, t, n, c, _ in E]}).encode()
    open(os.path.join(d, 'data.json'), 'wb').write(gzip.compress(struct.pack('<I', len(hj)) + hj + b''.join(e[4] for e in E), 9))
    core.split(d); e1 = [hashlib.md5(open(os.path.join(d, f), 'rb').read()).hexdigest() for f in ('d1.json', 'd2.json')]
    core.split(d); e2 = [hashlib.md5(open(os.path.join(d, f), 'rb').read()).hexdigest() for f in ('d1.json', 'd2.json')]
    H0, A0 = lire(os.path.join(d, 'data.json')); H1, A1 = lire(os.path.join(d, 'd1.json')); H2, A2 = lire(os.path.join(d, 'd2.json'))
    bon = (e1 == e2 and set(A1) == {'rl', 'dl', 'h_med'} and set(A2) == {'bd', 'pm2', 'own_n'} and H1['n'] == 30 and H1['q'] == 10
           and [e[0] for e in H1['suite']] == list(A2) and all(np.array_equal(A0[k], dict(A1, **A2)[k]) for k in A0))
    print('découpage en deux temps :', 'exact' if bon else 'ÉCHEC')
    if not bon: ko += 1
sys.exit(1 if ko else 0)
