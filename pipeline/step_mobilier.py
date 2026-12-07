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

# ---------- poteaux : éclairage public et signalisation lumineuse (Ville de Paris, Direction de la voirie et des déplacements, ODbL) ----------
ECL_HORS = {'Galerie', 'Plafond', 'Eclairage Poste et Galeries de service', 'Porte LAC RATP'}   # ouvrages en souterrain ou en galerie
ECL_SOL = {'Candélabre', 'Mât'}; ECL_FAC = {'Console', 'Applique', 'Lanterne'}

def _haut(v):
    try: h = float(v)
    except (TypeError, ValueError): return ''
    return ('%g m' % h).replace('.', ',') if h > 0 else ''

def poteaux(st):
    """Un point par ouvrage (les jeux ont une ligne par lampe). L'éclairage en souterrain ou en galerie est écarté."""
    E = {}
    for g, p in load_geojson(fetch(ODS % 'eclairage-public' + '?select=cod_ouvrag,lib_ouvrag,voie_categorie,support_libelle,support_hauteur,geo_point_2d', 'eclairage_public.geojson', min_size=10_000_000)):
        if p.get('lib_ouvrag') in ECL_HORS or p.get('voie_categorie') == 'SOUTERRAINS': continue
        E.setdefault(p.get('cod_ouvrag'), (g, p))
    if len(E) < 60000: raise RuntimeError('éclairage public : %d ouvrages seulement' % len(E))
    overlay(st, 'ecl', list(E.values()), 'pt', lambda p: 0 if p.get('lib_ouvrag') in ECL_SOL else 1 if p.get('lib_ouvrag') in ECL_FAC else 2,
            lambda p: ' · '.join(x for x in [p.get('lib_ouvrag') or 'Éclairage', p.get('support_libelle'), _haut(p.get('support_hauteur'))] if x))
    F = {}
    for g, p in load_geojson(fetch(ODS % 'signalisation-tricolore' + '?select=cod_ouvrag,lib_ouvrag,lib_suppor,geo_point_2d', 'signalisation_tricolore.geojson', min_size=10_000_000)):
        F.setdefault(p.get('cod_ouvrag'), (g, p))
    if len(F) < 15000: raise RuntimeError('signalisation tricolore : %d ouvrages seulement' % len(F))
    overlay(st, 'feux', list(F.values()), 'pt', lambda p: 0 if str(p.get('lib_ouvrag') or '').startswith('Feux') else 1,
            lambda p: ' · '.join(x for x in [p.get('lib_ouvrag') or 'Signalisation', p.get('lib_suppor')] if x))
    # fontaines à boire (Eau de Paris) et toilettes publiques
    FT = {'FONTNE_WALLACE': 'Fontaine Wallace', 'FONTAINE_BOIS': 'Fontaine des bois, parcs et jardins', 'FONTAINE_2EN1': 'Fontaine et brumisateur', 'FONTAINE_ARCEAU': 'Fontaine Arceau',
          'BORNE_FONTAINE': 'Borne-fontaine', 'FTNE_PETILLANTE': 'Fontaine d\'eau pétillante', 'FONTAINE_TOTEM': 'Fontaine Totem', 'FTNE_POING_EAU': 'Fontaine Poing d\'eau',
          'FONTAINE_ALBIEN': 'Fontaine de l\'Albien (puits artésien)', 'FTNE_MILLENAIRE': 'Fontaine du Millénaire'}
    P = []
    for g, p in load_geojson(fetch(ODS % 'fontaines-a-boire', 'fontaines.geojson', min_size=100_000)):
        t = p.get('type_objet')
        P.append((g, (0 if t == 'FONTNE_WALLACE' else 1, ' · '.join(x for x in [FT.get(t) or 'Fontaine à boire', p.get('modele') if p.get('modele') not in (None, 'Particulier') else None,
                                                                      'hors service à la date du relevé' if p.get('dispo') == 'NON' else None] if x))))
    nf = len(P)
    for g, p in load_geojson(fetch(ODS % 'sanisettesparis', 'sanisettes.geojson', min_size=50_000)):
        P.append((g, (2, ' · '.join(x for x in [p.get('type') or 'Toilettes publiques', p.get('adresse'), p.get('horaire'), 'accessible PMR' if p.get('acces_pmr') == 'Oui' else None,
                                              p.get('statut') if p.get('statut') not in (None, 'En service') else None] if x))))
    if nf < 800 or len(P) - nf < 300: raise RuntimeError('fontaines et toilettes : %d et %d seulement' % (nf, len(P) - nf))
    overlay(st, 'feau', P, 'pt', lambda p: p[0], lambda p: p[1])
