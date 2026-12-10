"""Marché locatif et fiscalité locale, par quartier ou par commune (rien n'est mesuré à l'immeuble).

  Loyers de référence de l'encadrement (Paris, Plaine Commune, Est Ensemble) : tableaux des arrêtés préfectoraux, repris du jeu
    « Encadrement des loyers » de Loyer Conforme (ODbL, data.gouv.fr), qui donne le millésime en vigueur avec le lien vers l'arrêté.
    Les valeurs de Paris sont recoupées avec le jeu officiel de la Ville (dernier millésime commun) : un écart arrête l'étape.
  Loyers d'annonce estimés par commune : « Carte des loyers » du ministère chargé du logement (ANIL, Licence Ouverte).
  Taxe foncière : « Fiscalité locale des particuliers » de la DGFiP (taux global voté, dernier exercice publié).
  Taxe d'aménagement : délibérations publiées par la DGFiP (DELTA) ; taux de base de la commune et taux des secteurs.
  Taxe annuelle sur les bureaux en Île-de-France : circonscriptions et tarifs du BOFiP (BOI-IF-AUT-50-20), saisis ci-dessous.

Sorties : marche.json (tableaux), flux lz (rang + 1 de l'unité d'encadrement du bâtiment, 0 = hors encadrement),
calques ov_enc (encadrement), ov_loyc (loyers d'annonce), ov_txf (taxe foncière)."""
import csv, io, datetime, urllib.parse
import shapely
from shapely.geometry import shape
from core import *

LC = 'https://loyerconforme.com/open-data/encadrement-des-loyers/'
TERR = {'75': ('paris',), '93': ('plaine-commune', 'est-ensemble')}
CL = 'https://static.data.gouv.fr/resources/carte-des-loyers-indicateurs-de-loyers-dannonce-par-commune-en-2025/'
CL_F = {'a': '20251211-145010/pred-app-mef-dhup.csv', 'm': '20251211-145039/pred-mai-mef-dhup.csv',
        'a12': '20251211-144934/pred-app12-mef-dhup.csv', 'a3': '20251211-144951/pred-app3-mef-dhup.csv'}
CL_AN = 2025
ECO = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'
# Taxe annuelle sur les bureaux : BOI-IF-AUT-50-20 du 06/05/2026, § 200 à 220 (tarifs de l'année en € par m²)
TSB = {'an': 2026, 'u': 'https://bofip.impots.gouv.fr/bofip/593-PGP.html/identifiant=BOI-IF-AUT-50-20-20260506',
       'tarifs': {'Bureaux': [26.11, 21.99, 12.03, 5.82], 'Bureaux, tarif réduit': [12.98, 10.94, 7.25, 5.26], 'Locaux commerciaux': [8.96, 8.96, 4.66, 2.39],
                  'Locaux de stockage': [4.69, 4.69, 2.39, 1.23], 'Surfaces de stationnement': [2.96, 2.96, 1.61, 0.85]}}
TSB_1 = {'75101', '75102', '75107', '75108', '75109', '75110', '75115', '75116', '75117', '92012', '92026', '92040', '92044', '92051', '92062'}

def _f(v):
    try: return round(float(str(v).replace(',', '.')), 2)
    except (TypeError, ValueError): return None

def _communes():
    """[(insee, nom, polygone projeté)] des communes de la carte (arrondissements à Paris)."""
    if T.PARIS:
        out = []
        for g, p in load_geojson(ods('arrondissements', name='arrondissements.geojson')):
            n = int(p.get('c_ar') or 0)
            if 1 <= n <= 20: out.append(('751%02d' % n, 'Paris %s' % ('1er' if n == 1 else '%de' % n), g))
        return sorted(out)
    F = {f['properties']['insee']: f for f in json.load(open(os.path.join(T.IDX, 'communes.geojson')))['features']}
    return [(c['insee'], c['nom'], proj(shape(F[c['insee']]['geometry']))) for c in T.COMMUNES]

def _encadrement(st, today):
    """Unités d'encadrement de la carte, grilles du millésime en vigueur, flux lz."""
    terr = TERR.get(T.CODE)
    lz = np.zeros(st.N, np.uint8)
    if not terr: st.put('lz', lz); return None
    R = [r for r in csv.DictReader(open(fetch(LC + 'loyers-reference.csv', 'lc_loyers.csv', min_size=1_000_000), encoding='utf-8')) if r['territoire'] in terr]
    Z = [f for f in json.load(open(fetch(LC + 'zonages.geojson', 'lc_zonages.geojson', min_size=200_000)))['features'] if f['properties']['territoire'] in terr]
    out = {'t': [], 'u': []}; feats = []
    for te in terr:
        Rt = [r for r in R if r['territoire'] == te and r['date_debut'] <= today]
        if not Rt: continue
        mil = max(r['millesime'] for r in Rt); Rm = [r for r in Rt if r['millesime'] == mil]; r0 = Rm[0]
        if r0['date_fin'] < today: log('  encadrement %s : dernier millésime connu échu le %s' % (te, r0['date_fin']))
        if te == 'paris': _recoupe(R)
        ti = len(out['t']); out['t'].append({'n': r0['territoire_nom'], 'mil': mil, 'deb': r0['date_debut'], 'fin': r0['date_fin'], 'arr': r0['arrete_date'], 'u': r0['source_url']})
        G = {}
        for r in Rm:
            k = r['quartier_code'] or r['zone']
            e = G.setdefault(k, {}).setdefault(r['type_logement'], {}).setdefault(r['epoque_construction'], [int(r['annee_construction_max'] or 0), [None] * 4, [None] * 4])
            e[2 if r['meuble'] == 'true' else 1][int(r['nombre_pieces']) - 1] = [_f(r['loyer_reference']), _f(r['loyer_reference_majore']), _f(r['loyer_reference_minore'])]
        vus = set()
        for f in Z:
            p = f['properties']
            if p['territoire'] != te or p['zonage_fin'] < today or p['zonage_debut'] > today or (p['unite_code'], p['zone']) in vus: continue
            k = p['unite_code'] if te == 'paris' else p['zone']
            if k not in G: continue
            vus.add((p['unite_code'], p['zone']))     # une commune peut être partagée entre deux secteurs (Saint-Denis) ; les communes fusionnées gardent leur ancien code
            g = {ty: sorted(([ep] + v for ep, v in E.items()), key=lambda x: x[1] or 9999) for ty, E in G[k].items()}
            out['u'].append({'n': p['unite_nom'], 'z': p['zone_nom'], 't': ti, 'g': g}); feats.append((proj(shape(f['geometry'])), len(out['u']) - 1))
    if not feats: st.put('lz', lz); return None
    tree = shapely.STRtree([g for g, _ in feats]); pi, zi = tree.query(st.geo().rp, predicate='intersects')
    lz[pi] = np.array([feats[i][1] + 1 for i in zi], np.uint8); st.put('lz', lz)
    def ref2(u):     # repère de couleur : 2 pièces non meublé, époque la plus ancienne, appartement
        g = u['g'].get('tous') or u['g'].get('appartement') or next(iter(u['g'].values()))
        return g[0][2][1]
    def lab(i):
        u = out['u'][i]; t = out['t'][u['t']]; v = ref2(u)
        return '%s, %s : loyer de référence %s €/m² (majoré %s) pour un 2 pièces non meublé d\'avant 1946, du %s au %s' % (
            u['n'], u['z'], _fr(v[0]), _fr(v[1]), _d(t['deb']), _d(t['fin']))
    overlay(st, 'enc', feats, 'poly', lambda i: int(np.searchsorted([20, 23, 26, 29], ref2(out['u'][i])[0], side='right')), lab, tol=1.0)
    log('  encadrement : %d unités, %d bâtiments dans une unité' % (len(out['u']), int((lz > 0).sum())))
    return out

def _fr(v): return ('%.2f' % v).rstrip('0').rstrip('.').replace('.', ',') if v is not None else '—'
def _d(s): return '%s/%s/%s' % (s[8:10], s[5:7], s[:4])

def _recoupe(R):
    """Paris : mêmes valeurs que le jeu officiel de la Ville pour le dernier millésime que les deux sources ont en commun."""
    off = list(csv.DictReader(open(fetch('https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/logement-encadrement-des-loyers/exports/csv?select=annee,id_quartier,piece,epoque,meuble_txt,ref,max,min',
                                         'encadrement_paris.csv', min_size=200_000), encoding='utf-8-sig'), delimiter=';'))
    ans = {r['annee'] for r in off} & {r['millesime'] for r in R if r['territoire'] == 'paris'}
    if not ans: raise RuntimeError('encadrement : aucun millésime commun avec le jeu de la Ville de Paris')
    an = max(ans); n = lambda s: norm(s).replace('apres', 'après')
    O = {(int(r['id_quartier']), int(r['piece']), norm(r['epoque']), norm(r['meuble_txt']) == 'meuble'): (_f(r['ref']), _f(r['max']), _f(r['min'])) for r in off if r['annee'] == an}
    bad = tot = 0
    for r in R:
        if r['territoire'] != 'paris' or r['millesime'] != an: continue
        tot += 1
        o = O.get((int(r['quartier_code']), int(r['nombre_pieces']), norm(r['epoque_construction']), r['meuble'] == 'true'))
        if o != (_f(r['loyer_reference']), _f(r['loyer_reference_majore']), _f(r['loyer_reference_minore'])): bad += 1
    log('  encadrement Paris %s : %d valeurs comparées au jeu de la Ville, %d écarts' % (an, tot, bad))
    if tot < 2000 or bad: raise RuntimeError('encadrement de Paris : %d écarts sur %d avec le jeu de la Ville (millésime %s)' % (bad, tot, an))

def _carte_loyers(ins):
    out = {}
    for k, f in CL_F.items():
        try: txt = open(fetch(CL + f, 'cl_%s.csv' % k, max_age_h=24 * 20, min_size=1_000_000), encoding='latin-1').read()
        except Exception as e: log('  carte des loyers : fichier %s indisponible' % k, e); continue
        for r in csv.DictReader(io.StringIO(txt), delimiter=';'):
            if r['INSEE_C'] in ins: out.setdefault(r['INSEE_C'], {})[k] = [_f(r['loypredm2']), _f(r['lwr.IPm2']), _f(r['upr.IPm2']), 1 if r['TYPPRED'] == 'commune' else 0, int(float(r['nbobs_com'] or 0))]
    if 'a' not in next(iter(out.values()), {}): raise RuntimeError('carte des loyers : aucune commune de la carte')
    return out

def _api(ds, **q):
    out = []; off = 0
    while True:
        d = get_json(ECO + ds + '/records?' + urllib.parse.urlencode(dict(q, limit=100, offset=off)))['results']; out += d; off += 100
        if len(d) < 100 or off >= 10000: return out

def _taxe_fonciere(deps):
    w = 'dep in (%s)' % ','.join("'%s'" % d for d in deps)
    ex = _api('fiscalite-locale-des-particuliers', where=w, select='exercice', group_by='exercice')
    an = max(str(r['exercice'])[:4] for r in ex)
    R = _api('fiscalite-locale-des-particuliers', where="%s and exercice='%s'" % (w, an), select='insee_com,taux_global_tfb,taux_plein_teom,e12vote')
    return an, {r['insee_com']: [_f(r['taux_global_tfb']), _f(r['taux_plein_teom']), _f(r['e12vote'])] for r in R if r.get('taux_global_tfb') is not None}

def _taxe_amenagement(deps, today):
    """{insee: [taux de base de la commune, [taux des secteurs], date d'effet]} et parts départementale et régionale par département."""
    com, sup = {}, {}
    for d in deps:
        R = _api('delta_deliberation_tam_17_01_23', where="departement='%s'" % d, select='zone_application,commune,taux,date_effet,date_fin,count(*) as n,count(parcelle) as np',
                 group_by='zone_application,commune,taux,date_effet,date_fin')
        R = [r for r in R if (r['date_effet'] or '')[:10] <= today and not ((r['date_fin'] or '9999')[:10] < today)]
        for z, k in (('Départementale', 'd'), ('Régionale', 'r')):
            L = sorted((r for r in R if r['zone_application'] == z), key=lambda r: r['date_effet'])
            if L: sup.setdefault(d, {})[k] = _f(L[-1]['taux'])
        par = {}
        for r in R:
            if r['zone_application'] != 'Communale': continue
            if r['commune'] not in (None, ''): par.setdefault(d + str(r['commune']).zfill(3), []).append(r)
            elif d == '75': par.setdefault('75056', []).append(r)      # Ville de Paris : une délibération, sans code de commune
        for ins, L in par.items():
            de = max(r['date_effet'] for r in L); L = [r for r in L if r['date_effet'] == de]
            base = [r for r in L if not r['np']]; sect = sorted({_f(r['taux']) for r in L if r['np']})
            if len(base) == 1: com[ins] = [_f(base[0]['taux']), [t for t in sect if t != _f(base[0]['taux'])], de[:10]]
    return com, sup

def run(st):
    today = time.strftime('%Y-%m-%d'); warns = []
    C = _communes(); ins = [c[0] for c in C]; deps = sorted({i[:2] for i in ins})
    M = {'maj': today, 'com': {i: {} for i in ins}, 'tsb': TSB}
    enc = _encadrement(st, today)
    if enc: M['enc'] = enc
    try:
        L = _carte_loyers(set(ins)); M['cl'] = {'an': CL_AN}
        for i, v in L.items(): M['com'][i]['l'] = v
    except Exception as e: warns.append('carte des loyers : %s' % e); L = {}
    try:
        an, TF = _taxe_fonciere(deps); M['tf'] = {'an': an}
        for i in ins:
            v = TF.get('75056' if i.startswith('751') else i)
            if v: M['com'][i]['tf'] = v
    except Exception as e: warns.append('taxe foncière : %s' % e); TF = {}
    try:
        TA, sup = _taxe_amenagement(deps, today); M['ta'] = sup
        for i in ins:
            v = TA.get('75056' if i.startswith('751') else i)
            if v: M['com'][i]['ta'] = v
    except Exception as e: warns.append('taxe d\'aménagement : %s' % e)
    for i in ins: M['com'][i]['tsb'] = 1 if i in TSB_1 else 2 if i[:2] in ('75', '92') else 3
    if int(today[:4]) > TSB['an']: warns.append('tarifs de la taxe sur les bureaux : ceux de %d, à relever au BOFiP pour %s' % (TSB['an'], today[:4]))
    st.put_file('marche.json', M)
    if L:
        F = [(g, (i, n)) for i, n, g in C if 'a' in L.get(i, {})]
        overlay(st, 'loyc', F, 'poly', lambda p: int(np.searchsorted([18, 22, 26, 30], L[p[0]]['a'][0], side='right')),
                lambda p: '%s : loyer d\'annonce estimé %s €/m² charges comprises pour un appartement (%d), intervalle de prédiction %s à %s%s' % (
                    p[1], _fr(L[p[0]]['a'][0]), CL_AN, _fr(L[p[0]]['a'][1]), _fr(L[p[0]]['a'][2]), '' if L[p[0]]['a'][3] else ', estimé sur un ensemble de communes voisines'), tol=1.5)
    if TF and not T.PARIS:      # Paris : un seul taux pour toute la ville, pas de carte
        F = [(g, (i, n)) for i, n, g in C if i in TF]
        overlay(st, 'txf', F, 'poly', lambda p: int(np.searchsorted([20, 25, 30, 35], TF[p[0]][0], side='right')),
                lambda p: '%s : taxe foncière sur les propriétés bâties, taux global %s %% (%s)' % (p[1], _fr(TF[p[0]][0]), M['tf']['an']), tol=1.5)
    log('  marché et fiscalité : %d communes, %d avec loyers, %d avec taxe foncière' % (len(ins), sum('l' in v for v in M['com'].values()), sum('tf' in v for v in M['com'].values())))
    return warns
