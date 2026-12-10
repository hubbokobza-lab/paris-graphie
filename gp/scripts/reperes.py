"""Repères hauts de la covisibilité (clochers, dômes, tours, grands équipements) : static/reperes.json.

  python gp/scripts/reperes.py            mesure chaque repère de la liste et réécrit static/reperes.json

La liste REPERES donne un nom, un genre, la carte et une position approchée. Le sommet est MESURÉ, pas saisi : plus haut
point du modèle numérique de surface LiDAR HD de l'IGN (pas de 0,5 m) dans un rayon donné autour de la position ; le sol
est le modèle de terrain LiDAR HD au même endroit. La position publiée est celle du sommet trouvé. Un repère dont la
mesure échoue ou sort de la fourchette attendue (hmin, hmax) est écarté et signalé : rien n'est publié à l'estime.
Le LiDAR date du vol de l'IGN : un édifice en chantier ce jour-là (Notre-Dame) est mesuré avec ses échafaudages ou sans sa flèche."""
import json, math, os, struct, sys, time, urllib.request

WMS = 'https://data.geopf.fr/wms-r?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=%s&STYLES=&CRS=CRS:84&BBOX=%f,%f,%f,%f&WIDTH=%d&HEIGHT=%d&FORMAT=image/x-bil;bits=32'
MNS, MNT = 'IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.WGS84G', 'IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.WGS84G'
# genre : c clocher, flèche ou tour d'église ; d dôme ou coupole ; t tour ou immeuble de grande hauteur ; m monument ; e grand équipement
# (nom, genre, carte, longitude, latitude, rayon de recherche en m, hauteur minimale et maximale attendues au-dessus du sol)
REPERES = [
 ('Tour Eiffel', 'm', '75', 2.29448, 48.85837, 40, 280, 335), ('Basilique du Sacré-Cœur', 'd', '75', 2.34301, 48.88679, 50, 70, 95), ('Panthéon', 'd', '75', 2.34612, 48.84622, 40, 70, 95),
 ('Dôme des Invalides', 'd', '75', 2.31263, 48.85504, 40, 90, 112), ('Notre-Dame de Paris', 'c', '75', 2.34990, 48.85297, 70, 60, 100), ('Tour Montparnasse', 't', '75', 2.32195, 48.84213, 50, 190, 215),
 ('Tour Saint-Jacques', 'c', '75', 2.34893, 48.85800, 25, 45, 65), ('Opéra Garnier', 'd', '75', 2.33160, 48.87197, 60, 45, 80), ('Arc de Triomphe', 'm', '75', 2.29503, 48.87379, 35, 42, 56),
 ('Val-de-Grâce', 'd', '75', 2.34190, 48.84070, 50, 40, 65), ('Institut de France', 'd', '75', 2.33690, 48.85730, 40, 30, 55), ('Grand Palais', 'd', '75', 2.31250, 48.86610, 80, 35, 70),
 ('Tribunal de Paris', 't', '75', 2.30985, 48.89508, 70, 140, 170), ('Tour Zamansky (Jussieu)', 't', '75', 2.35630, 48.84690, 50, 80, 100),
 ('Saint-Sulpice', 'c', '75', 2.33490, 48.85100, 60, 60, 80), ('Saint-Augustin', 'd', '75', 2.31890, 48.87580, 120, 65, 90), ('Saint-Eustache', 'c', '75', 2.34510, 48.86340, 70, 40, 70),
 ('Sainte-Clotilde', 'c', '75', 2.31920, 48.85830, 50, 55, 75), ('La Trinité', 'c', '75', 2.33150, 48.87720, 50, 55, 75), ('Saint-Vincent-de-Paul', 'c', '75', 2.35190, 48.87870, 50, 40, 60),
 ('Sainte-Chapelle', 'c', '75', 2.34500, 48.85540, 40, 55, 80), ('Saint-Étienne-du-Mont', 'c', '75', 2.34810, 48.84650, 40, 35, 60), ('Saint-Germain-des-Prés', 'c', '75', 2.33440, 48.85390, 40, 30, 60),
 ('Notre-Dame-de-la-Croix de Ménilmontant', 'c', '75', 2.38650, 48.86840, 60, 55, 82), ('Saint-Pierre de Montrouge', 'c', '75', 2.32720, 48.82810, 50, 50, 68), ('Saint-Jean-Baptiste de Belleville', 'c', '75', 2.38920, 48.87550, 50, 45, 65),
 ('Hôtel de Ville', 'm', '75', 2.35240, 48.85650, 70, 40, 62), ('Colonne de Juillet', 'm', '75', 2.36910, 48.85320, 25, 40, 56),
 ('Bibliothèque nationale de France', 't', '75', 2.37570, 48.83360, 160, 70, 95), ('Tours Duo', 't', '75', 2.38550, 48.82700, 220, 150, 185), ('Philharmonie de Paris', 'e', '75', 2.39400, 48.89180, 90, 40, 60),
 ('Grande Mosquée de Paris', 'c', '75', 2.35510, 48.84200, 50, 25, 40), ('Cathédrale de la Sainte-Trinité (quai Branly)', 'd', '75', 2.30090, 48.86200, 50, 28, 42), ('Maison de la Radio', 't', '75', 2.27840, 48.85260, 90, 55, 75),
 ('Hôtel Hyatt Regency (porte Maillot)', 't', '75', 2.28390, 48.88030, 70, 120, 145), ('Gare de Lyon (tour de l\'horloge)', 'm', '75', 2.37330, 48.84480, 60, 50, 72),
 ('Grande Arche de la Défense', 'm', '92', 2.23600, 48.89270, 80, 40, 125), ('Tour Hekla', 't', '92', 2.23519, 48.88914, 80, 195, 230), ('Tour Majunga', 't', '92', 2.24352, 48.88892, 80, 175, 205), ('Tour First', 't', '92', 2.25168, 48.88860, 70, 200, 235), ('Tour TF1', 't', '92', 2.26100, 48.83400, 90, 50, 70),
 ('Basilique de Saint-Denis', 'c', '93', 2.35972, 48.93547, 70, 50, 90), ('Tour Pleyel', 't', '93', 2.34400, 48.92000, 90, 110, 145),
 ('Stade de France', 'e', '93', 2.36010, 48.92450, 200, 35, 50), ('Donjon du château de Vincennes', 'm', '94', 2.43450, 48.84270, 50, 40, 58), ('Cathédrale Notre-Dame de Créteil', 'c', '94', 2.44420, 48.78973, 60, 15, 50),
 ('Les Mercuriales', 't', '93', 2.41526, 48.86743, 120, 105, 135),
]

def grille(lay, lo, la, r):
    dy = r / 110574.0; dx = r / (111320.0 * math.cos(math.radians(la))); n = max(40, int(round(2 * r / 0.5)))
    u = WMS % (lay, lo - dx, la - dy, lo + dx, la + dy, n, n)
    for k in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'paris-graphie-maj'}), timeout=90).read()
            if len(b) == n * n * 4: return n, dx, dy, struct.unpack('<%df' % (n * n), b)
        except Exception as e: err = e
        time.sleep(2 + 3 * k)
    return None

def mesure(lo, la, r):
    G = grille(MNS, lo, la, r)
    if not G: return None
    n, dx, dy, v = G; best = None
    for i, z in enumerate(v):
        if z < -100 or z > 1000: continue
        y, x = divmod(i, n); px = (x + .5) / n * 2 - 1; py = 1 - (y + .5) / n * 2
        if px * px + py * py > 1: continue                      # disque de rayon r
        if best is None or z > best[0]: best = (z, lo + px * dx, la + py * dy)
    if not best: return None
    T = grille(MNT, best[1], best[2], 10)
    if not T: return None
    s = sorted(z for z in T[3] if -100 < z < 1000)
    if not s: return None
    return best + (s[len(s) // 2],)

if __name__ == '__main__':
    out, ko = [], []
    for nom, g, c, lo, la, r, h0, h1 in REPERES:
        m = mesure(lo, la, r)
        if not m: ko.append((nom, 'mesure impossible')); continue
        zt, lo2, la2, zs = m; h = zt - zs
        print('%-48s sommet %6.1f m NGF, sol %5.1f, hauteur %6.1f m, à %3.0f m de la position saisie' % (nom, zt, zs, h, math.hypot((lo2 - lo) * 111320 * math.cos(math.radians(la)), (la2 - la) * 110574)), flush=True)
        if not (h0 <= h <= h1): ko.append((nom, 'hauteur mesurée %.1f m hors de la fourchette attendue %d-%d m' % (h, h0, h1))); continue
        out.append({'n': nom, 'g': g, 'c': c, 'lo': round(lo2, 6), 'la': round(la2, 6), 'zt': round(zt, 1), 'zs': round(zs, 1)})
    for k in ko: print('ÉCARTÉ', *k)
    if '--essai' not in sys.argv:
        p = os.path.join(os.path.dirname(__file__), '..', '..', 'static', 'reperes.json')
        json.dump({'maj': time.strftime('%Y-%m-%d'), 'r': out}, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
        print(len(out), 'repères écrits,', len(ko), 'écartés')
