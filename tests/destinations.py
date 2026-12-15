"""Rattachement aux bâtiments des prescriptions du PLU de Paris sur les destinations (pipeline/step_plu.py : destinations, lineaires).
Géométries d'essai, sans réseau : python tests/destinations.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pipeline'))
import numpy as np, shapely
from shapely.geometry import LineString, Point, box
import step_plu

# une rue d'axe est-ouest (y = 0), large de 12 m ; front bâti à 6 m de l'axe au nord, à 9 m au sud (retrait), et un fond de cour derrière chaque front
B = {'nord 1': box(0, 6, 15, 18), 'nord 2': box(15, 6, 30, 18), 'cour nord': box(5, 24, 20, 34), 'sud 1': box(0, -21, 15, -9), 'sud 2': box(15, -21, 30, -9), 'cour sud': box(5, -40, 20, -27),
     'loin': box(200, 6, 215, 18), 'secteur': box(500, 500, 510, 510), 'site': box(600, 600, 610, 610), 'voisin du site': box(613, 600, 623, 610)}
noms = list(B); polys = np.array(list(B.values()), dtype=object); rp = shapely.point_on_surface(polys)
vide = ['plub_equidest', 'plub_sdh', 'plub_protcom', 'plub_gdmag', 'plub_pai', 'plub_pepent', 'plub_ess', 'plub_sectpart', 'plub_comgros', 'plub_hebtour', 'plub_logsoc', 'plub_res_logt']
L = {k: [] for k in vide}
L['plub_protcom'] = [(LineString([(-5, 0), (35, 0)]), {'pca': 'O', 'ppa': 'N', 'pcc': 'O'}), (LineString([(190, 0), (220, 0)]), {'pca': 'N', 'ppa': 'N', 'pcc': 'N'})]
grand = box(480, 480, 530, 530)
L['plub_equidest'] = [(grand, {'ug141': 'N'}), (box(-50, -50, 50, 50), {'ug141': 'O'})]
L['plub_sectpart'] = [(grand, {'type_sp': 'SMV', 'texte_sp': 'SMV 0-0'}), (box(590, 590, 630, 630), {'type_sp': 'SDP', 'texte_sp': 'Montmartre'}), (box(-50, -50, 50, 50), {'type_sp': 'SOA', 'texte_sp': 'Autre'})]
L['plub_logsoc'] = [(box(-50, -50, 50, 50), {'type_zls': 'ZHDLS'}), (grand, {'type_zls': 'ZNDLS'})]
L['plub_res_logt'] = [(grand, {'a05_type': 'LS 100-60'})]
L['plub_sdh'] = [(box(-50, -50, 50, 50), {})]
L['plub_ess'] = [(Point(605, 605), {})]; L['plub_pai'] = [(Point(611, 605), {})]      # le second point est à 1 m du site et à 2 m de son voisin : seul le plus proche le porte

R = step_plu.destinations(L, polys, rp); r = {noms[b]: v for b, v in R.items()}
att = {'nord 1': ['sdh', 'pca', 'pcc', 'zh'], 'nord 2': ['sdh', 'pca', 'pcc', 'zh'], 'sud 1': ['sdh', 'pca', 'pcc', 'zh'], 'sud 2': ['sdh', 'pca', 'pcc', 'zh'],
       'cour nord': ['sdh', 'zh'], 'cour sud': ['sdh', 'zh'], 'secteur': ['x141', 'smv', 'zn', 'rl:LS 100-60'], 'site': ['pai', 'ess', 'mon'], 'voisin du site': ['mon']}
ok = 0
for n in noms:
    assert r.get(n) == att.get(n), '%s : %s au lieu de %s' % (n, r.get(n), att.get(n)); ok += 1
print('%d/%d rattachements conformes' % (ok, len(noms)))
