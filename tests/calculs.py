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
sys.exit(1 if ko else 0)
