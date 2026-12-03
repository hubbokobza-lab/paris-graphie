"""Tests unitaires du pipeline, sans réseau : encodage des flux de data.json (pipeline/core.py). python tests/calculs.py"""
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
sys.exit(1 if ko else 0)
