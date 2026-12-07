"""Mobilier urbain et arrêts de bus.
- arrets()   : arrêts de bus du référentiel d'Île-de-France Mobilités (un point par poteau d'arrêt, avec son nom). Toutes les cartes.
- mobilier() : Paris seulement. Traits du Plan de voirie de la Ville de Paris (Direction de la voirie et des déplacements, ODbL), repris
  tels que dessinés : abris voyageurs et points d'arrêt ; jardinières, bancs et corbeilles de rue ; kiosques, toilettes publiques et
  panneaux publicitaires. Le plan ne dit pas, trait par trait, de quel objet il s'agit : chaque calque porte donc le nom du jeu entier.
  Les bornes, barrières et potelets (1,6 million de traits) ne sont pas repris : trop lourds pour un calque.
  Panneaux d'affichage : emplacements publiés par la Ville (affichage associatif et d'opinion, conseils de quartier)."""
from core import *
from shapely.ops import linemerge, unary_union
import step_transport

ODS = 'https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/%s/exports/geojson'
PLAN = [  # calque, jeu, nombre minimal de traits attendu, libellé
    ('mabri', 'plan-de-voirie-mobiliers-urbains-abris-voyageurs-points-darrets-bus', 60000, 'Abri voyageurs ou point d\'arrêt de bus (trait du plan de voirie)'),
    ('mbanc', 'plan-de-voirie-mobiliers-urbains-jardinieres-bancs-corbeilles-de-rue', 150000, 'Jardinière, banc ou corbeille de rue (trait du plan de voirie)'),
    ('mkio', 'plan-de-voirie-mobiliers-urbains-kiosques-toilettes-publiques-panneaux-publicita', 60000, 'Kiosque, toilettes publiques ou panneau publicitaire (trait du plan de voirie)'),
]
MAILLE = 100   # les traits (1 m en moyenne) sont réunis par maille de 100 m : 30 fois moins d'objets, même dessin

def arrets(st):
    Z = step_transport.zone()
    F = [(g, p) for g, p in load_geojson(step_transport.idfm('arrets', 2_000_000)) if str(p.get('arrtype') or '').lower() == 'bus' and g.intersects(Z)]
    if len(F) < (2000 if T.PARIS else 100): raise RuntimeError('arrêts de bus : %d seulement' % len(F))
    overlay(st, 'abus', F, 'pt', lambda p: 0, lambda p: 'Arrêt de bus : %s%s' % (p.get('arrname') or 'sans nom', (' (%s)' % p['arrtown']) if p.get('arrtown') else ''))

def mobilier(st):
    for oid, jeu, mini, lib in PLAN:
        F = load_geojson(fetch(ODS % jeu + '?select=geo_shape', jeu + '.geojson', min_size=10_000_000))
        if len(F) < mini: raise RuntimeError('%s : %d traits seulement' % (jeu, len(F)))
        G = {}
        for g, p in F:
            if g.is_empty: continue
            c = g.centroid; G.setdefault((int(c.x // MAILLE), int(c.y // MAILLE)), []).append(g)
        overlay(st, oid, [(linemerge(unary_union(v)) if len(v) > 1 else v[0], None) for v in G.values()], 'line', lambda p: 0, lambda p: lib, tol=0.05)
    P = []
    for g, p in load_geojson(fetch(ODS % 'panneaux_d_affichage_associatifs', 'panneaux_asso.geojson', min_size=20_000)):
        f = [t for t, k in (('grand format', 'grand_format'), ('petit format', 'petit_format')) if p.get(k)]
        P.append((g, (0, ' · '.join(x for x in ['Affichage associatif et d\'opinion', p.get('localisation'), p.get('precisions'), ', '.join(f)] if x))))
    for g, p in load_geojson(fetch(ODS % 'adresses_des_panneaux_cq', 'panneaux_cq.geojson', min_size=20_000)):
        P.append((g, (1, ' · '.join(x for x in ['Panneau du conseil de quartier ' + (p.get('conseil_de_quartier_concerne') or ''), p.get('adresse'), p.get('precision'), p.get('type_de_panneau_vitre_ou_sans_vitre')] if x))))
    if len(P) < 300: raise RuntimeError('panneaux d\'affichage : %d seulement' % len(P))
    overlay(st, 'paff', P, 'pt', lambda p: p[0], lambda p: p[1])
