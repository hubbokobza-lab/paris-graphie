"""Stationnement sur voie publique (Ville de Paris, Direction de la voirie et des déplacements, ODbL) : emprise de chaque
emplacement relevé, avec son régime (payant mixte ou rotatif, livraison, GIG-GIC, vélos, deux-roues motorisés, recharge
électrique, véhicules partagés, autocars, gratuit, autres) et son nombre de places. Paris seulement.
La Ville prévient que ces données changent vite et ne sont pas exhaustives : le calque est un repérage, pas un état des lieux."""
from core import *

JEU = 'stationnement-sur-voie-publique-emprises'
CHAMPS = 'regpri,regpar,typsta,plarel,geo_shape'
VELO = {'Vélos', 'Vélo-cargo', 'Box à vélos'}
CL = {'PAYANT MIXTE': 0, 'PAYANT ROTATIF': 1, 'LIVRAISON': 2, 'GIG/GIC': 3, 'ELECTRIQUE': 6, 'LOCATION': 7, 'AUTOCAR': 8, 'GRATUIT': 9}
NOM = {'Mixte': 'Payant mixte (résidents et visiteurs)', 'Mixte Marché': 'Payant mixte, emplacement de marché', 'Rotatif': 'Payant rotatif (visiteurs)',
       'Rotatif Marché': 'Payant rotatif, emplacement de marché', 'ZL périodique': 'Zone de livraison périodique', 'ZL permanente': 'Zone de livraison permanente',
       'GIG/GIC Standard': 'Place GIG-GIC (personnes handicapées)', 'GIG/GIC Elargie': 'Place GIG-GIC élargie (personnes handicapées)',
       'GIG/GIC Standard piétonne': 'Place GIG-GIC en zone piétonne (personnes handicapées)', 'Motos payant Mixte': 'Deux-roues motorisés, payant mixte',
       'Motos payant Rotatif': 'Deux-roues motorisés, payant rotatif', 'cd-cmd': 'Corps diplomatique', 'Gratuit Bois': 'Gratuit (bois)', 'Gratuit Marché': 'Gratuit, emplacement de marché'}
TYP = {'Longitudinal': 'en long', 'Bataille': 'en bataille', 'Epi': 'en épi'}

def classe(p):
    r, s = p.get('regpri'), p.get('regpar')
    if r == '2 ROUES': return 4 if s in VELO else 5
    return CL.get(r, 10)

def libelle(p):
    r, s = p.get('regpri'), p.get('regpar') or ''
    n = NOM.get(s) or ('Deux-roues (vélos et motos)' if r == '2 ROUES' and s == 'Mixte' else s.replace('SP - ', 'Réservé : ') or 'Régime non précisé')
    o = [n]
    try: k = int(p.get('plarel') or 0)
    except (TypeError, ValueError): k = 0
    if k: o.append('%d place%s' % (k, 's' if k > 1 else ''))
    if TYP.get(p.get('typsta')): o.append(TYP[p['typsta']])
    return ' · '.join(o)

def run(st):
    path = fetch('https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/%s/exports/geojson?select=%s' % (JEU, CHAMPS), JEU + '.geojson', min_size=5_000_000)
    feats = load_geojson(path)
    if len(feats) < 40000: raise RuntimeError('stationnement : %d emprises seulement' % len(feats))
    overlay(st, 'stat', feats, 'poly', classe, libelle, tol=0.15)
