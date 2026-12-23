"""Relief des cartes du Grand Paris (gp/relief/), sans réseau : python tests/relief.py

Couverture des communes, altitudes plausibles et continues, points de contrôle, et étape « relief » sur des bâtiments d'essai."""
import gzip, json, os, struct, subprocess, sys, types
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(ICI)

# altitudes du RGE ALTI relevées une à une sur le service de l'IGN (longitude, latitude, m NGF)
POINTS = json.load(open(os.path.join(ICI, 'relief_points.json')))


def carte(code):
    sys.path.insert(0, os.path.join(RACINE, 'pipeline'))
    import numpy as np, shapely
    import territoire as T, core, step_gp
    raw = gzip.decompress(open(os.path.join(RACINE, 'gp', 'relief', 'mnt_%s.json' % code), 'rb').read())
    n = struct.unpack('<I', raw[:4])[0]; h = json.loads(raw[4:4 + n]); q = np.frombuffer(raw[4 + n:], '<u2').reshape(h['ny'], h['nx']) / 10
    x, y = core.KX, core.KY; B = T.BBOX
    assert h['x0'] <= (B[0] - T.LON0) * x - 200 and h['y0'] <= (B[1] - T.LAT0) * y - 200, 'grille trop petite (sud-ouest)'
    assert h['x0'] + h['r'] * (h['nx'] - 1) >= (B[2] - T.LON0) * x + 200 and h['y0'] + h['r'] * (h['ny'] - 1) >= (B[3] - T.LAT0) * y + 200, 'grille trop petite (nord-est)'
    assert 10 < q.min() and q.max() < 210, 'altitudes : %.1f à %.1f m' % (q.min(), q.max())
    saut = max(np.abs(np.diff(q, axis=0)).max(), np.abs(np.diff(q, axis=1)).max())
    assert saut < 30, 'saut de %.1f m entre deux points voisins' % saut
    P = POINTS[code]; c = [((p[0] - T.LON0) * x, (p[1] - T.LAT0) * y) for p in P]
    st = types.SimpleNamespace(N=len(P), files={}, S={}, geo=lambda: types.SimpleNamespace(rp=shapely.points(c)))
    st.put = lambda k, v: st.S.__setitem__(k, v)
    step_gp.relief(st)
    assert 'mnt.json' in st.files and st.S['zg'].dtype == np.uint16
    e = [abs(z / 10 - p[2]) for z, p in zip(st.S['zg'].tolist(), P)]
    assert max(e) < 1.5, 'écart de %.1f m avec l\'IGN' % max(e)
    st.geo = lambda: types.SimpleNamespace(rp=shapely.points([(-5000, 0)] * len(P)))
    try: step_gp.relief(st)
    except RuntimeError: pass
    else: raise AssertionError('un bâtiment hors de la grille doit arrêter l\'étape')
    print('carte %s : relief OK (%.1f à %.1f m, plus grand saut %.1f m, écart maximal aux points de contrôle %.1f m)' % (code, q.min(), q.max(), saut, max(e)))


if __name__ == '__main__':
    if len(sys.argv) > 1: carte(sys.argv[1])
    else:       # territoire.py lit la carte dans l'environnement : un processus par carte
        P = [subprocess.Popen([sys.executable, __file__, c], env=dict(os.environ, PG_CARTE=c)) for c in ('92', '93', '94')]
        sys.exit(max([p.wait() for p in P]))
