"""Architectes des bâtiments : Wikidata (propriété « architecte », domaine public CC0), base Mérimée (monuments historiques)
et label « Architecture contemporaine remarquable » (ministère de la Culture, Licence Ouverte).

Rien n'est déduit : un nom n'est affiché que si la source le donne pour cet édifice, avec son rôle tel que la source l'écrit.
Les sources ne sont pas fusionnées entre elles (un même architecte peut y être écrit différemment).

archi.json :
  m  {réf. Mérimée ou ACR : [titre, [[nom, rôle, clé]], datation, 'mer' | 'acr']}   notices du territoire de la carte
  q  {QID de l'édifice : [titre, [[nom, QID de l'architecte]], année]}              éléments Wikidata situés sur un bâtiment
  b  {bâtiment : [QID, …]}                                                         éléments Wikidata, rattachés par leurs coordonnées
  na {clé du nom : [[titre, commune, réf., lon, lat], …]}   autres notices Mérimée/ACR du même auteur, en France (lon, lat : sur cette carte)
  wa {QID de l'architecte : [[titre, lieu, année, QID, démoli, lon, lat], …]}  ses autres réalisations dans Wikidata
     (démoli : année de démolition, 1 si démoli sans date connue, 0 sinon ; lon, lat : seulement si l'édifice est rattaché sur cette carte)
Les notices Mérimée et ACR ne sont pas rattachées par leurs coordonnées (un point peut tomber sur un bâtiment voisin, au milieu
d'un parc ou d'un ensemble) : la fiche les retrouve par la référence que porte déjà le calque du patrimoine de l'Apur, dessiné à
l'emprise des édifices protégés ou labellisés. Les éléments Wikidata démolis ou détruits (date de démolition, état « démoli ou
détruit », nature « bâtiment détruit » ou « entité qui n'existe plus ») ne sont pas rattachés : leur point tomberait sur le
bâtiment qui les a remplacés. Ni ceux dont les coordonnées sont données à moins d'une seconde d'arc près (précision déclarée
supérieure à 0,0003°, soit une trentaine de mètres) : elles désignent souvent un quartier plutôt qu'un édifice.
"""
import json, re, time, urllib.parse, collections
import pandas as pd
from core import *

MER = 'https://ministere-culture.s3.sbg.io.cloud.ovh.net/POP/merimee.csv'
ACR = 'https://ministere-culture.s3.sbg.io.cloud.ovh.net/POP/merimee_acr.csv'
WDQS = 'https://query.wikidata.org/sparql?format=json&query='
MAXD = 3          # m : un point de la source à plus de 3 m de tout bâtiment n'est rattaché à rien
NMAX = 40         # autres réalisations gardées par architecte
# rôles retenus pour chercher les autres réalisations d'un auteur (les peintres, sculpteurs, verriers… restent affichés sur l'édifice)
ARCHI = re.compile(r"archit|ma[iî]tre d|ing[ée]nieur|agence|urbaniste|paysagiste|atelier", re.I)

def dept():
    return '75' if T.PARIS else T.CODE

def auteurs(s):
    """« NOM Prénom (architecte);AUTRE (peintre) » -> [[nom, rôle, clé]]. Les fragments sans nom (« ou », « oeuvre ») sont écartés."""
    R = []
    for t in str(s or '').split(';'):
        t = t.strip()
        m = re.match(r'^(.*?)\s*\(([^()]*)\)$', t)
        nom, role = (m.group(1).strip(), m.group(2).strip()) if m else (t, '')
        if len(nom) < 2 or not (nom[0].isupper() or nom[0].isdigit()): continue
        R.append([nom, role, norm(nom)])
    return R

def ll(v):
    try:
        a, b = [float(x) for x in str(v).split(',')[:2]]
        return (b, a) if 40 < a < 52 else (a, b)        # « lat,lon » dans les deux fichiers ; garde-fou si l'ordre change
    except Exception: return None

def lire(url, nom, mini):
    p = fetch(url, nom, min_size=mini)
    return pd.read_csv(p, sep='|', dtype=str, on_bad_lines='skip').fillna('')

def merimee(M):
    """Notices du ministère : M (notices de la carte) et, pour leurs auteurs, leurs autres notices en France."""
    D = dept(); N = collections.defaultdict(list); ici = {}
    src = [('mer', lire(MER, 'merimee.csv', 50_000_000), 'Reference', 'Departement_format_numerique', 'Titre_editorial_de_la_notice', 'Commune_forme_index', 'coordonnees_au_format_WGS84'),
           ('acr', lire(ACR, 'merimee_acr.csv', 1_000_000), 'Reference_de_la_notice', 'Numero_departement', 'Titre_courant', 'Commune', 'Coordonnees')]
    for k, df, ref, dep, tit, com, co in src:
        df = df[df.Auteur_de_l_edifice.str.strip() != '']
        for r in df.to_dict('records'):
            A = auteurs(r['Auteur_de_l_edifice'])
            if not A: continue
            c = ll(r[co]); titre = r[tit].strip() or r.get('Denomination_de_l_edifice', '').strip() or r[ref]
            for a in A:
                if ARCHI.search(a[1]) or not a[1]: N[a[2]].append([titre, r[com].strip(), r[ref], c, r[dep] == D])
            if r[dep] == D:
                M[r[ref]] = [titre, A, r.get('Datation_de_l_edifice', '').strip(), k]
                if c: ici[r[ref]] = c
        log('  %s : %d notices avec auteur sur la carte' % ({'mer': 'Mérimée', 'acr': 'ACR'}[k], sum(1 for v in M.values() if v[3] == k)))
    if sum(1 for v in M.values() if v[3] == 'mer') < (300 if T.PARIS else 20): raise RuntimeError('Mérimée : trop peu de notices avec auteur')
    # autres notices des auteurs présents sur la carte
    cles = {a[2] for v in M.values() for a in v[1] if ARCHI.search(a[1]) or not a[1]}
    NA = {}
    for c in cles:
        L = sorted(N.get(c, []), key=lambda x: (not x[4], x[1], x[0]))
        if len(L) < 2: continue
        NA[c] = [[t, cm, rf] + ([round(p[0], 6), round(p[1], 6)] if p and here and rf in ici else []) for t, cm, rf, p, here in L[:NMAX]]
    return NA

def sparql(q):
    return get_json(WDQS + urllib.parse.quote(q), timeout=120)['results']['bindings']

def qid(u): return u.rsplit('/', 1)[-1]
def an(v):
    m = re.match(r'^(-?\d{1,4})-', v or '')
    return int(m.group(1)) if m else 0

def wikidata(st, Q, B):
    g = st.geo()
    if T.PARIS: sw, ne = (2.21, 48.80), (2.48, 48.91)
    else: sw, ne = (T.BBOX[0] - .005, T.BBOX[1] - .005), (T.BBOX[2] + .005, T.BBOX[3] + .005)
    q = ('SELECT ?w ?wLabel ?a ?aLabel ?c ?d WHERE { SERVICE wikibase:box { ?w wdt:P625 ?c . '
         'bd:serviceParam wikibase:cornerSouthWest "Point(%f %f)"^^geo:wktLiteral . bd:serviceParam wikibase:cornerNorthEast "Point(%f %f)"^^geo:wktLiteral . } '
         '?w wdt:P84 ?a ; p:P625/psv:P625/wikibase:geoPrecision ?pr . FILTER(?pr <= 0.0003) '
         'FILTER NOT EXISTS { ?w wdt:P576 [] } FILTER NOT EXISTS { ?w wdt:P5817 wd:Q56556915 } FILTER NOT EXISTS { VALUES ?x { wd:Q19860854 wd:Q15893266 } ?w wdt:P31 ?x } '
         'OPTIONAL { ?w wdt:P571|wdt:P1619 ?d } SERVICE wikibase:label { bd:serviceParam wikibase:language "fr,en,mul". } }') % (sw + ne)
    R = sparql(q); P = {}
    for r in R:
        w = qid(r['w']['value']); m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', r['c']['value'])
        if not m: continue
        e = P.setdefault(w, {'t': r['wLabel']['value'], 'a': {}, 'y': 0, 'c': (float(m.group(1)), float(m.group(2)))})
        e['a'][qid(r['a']['value'])] = r['aLabel']['value']
        y = an(r.get('d', {}).get('value'))
        if y and (not e['y'] or y < e['y']): e['y'] = y
    ids = list(P); S = g.locate([P[w]['c'][0] for w in ids], [P[w]['c'][1] for w in ids], maxd=MAXD) if ids else []
    ici = {}
    for w, s in zip(ids, S):
        if s < 0: continue
        e = P[w]; Q[w] = [e['t'], [[n, a] for a, n in e['a'].items() if not re.match(r'^Q\d+$', n)], e['y']]
        if not Q[w][1]: del Q[w]; continue
        B.setdefault(str(int(s)), []).append(w); ici[w] = e['c']
    log('  Wikidata : %d éléments avec architecte dans l\'emprise, %d rattachés à un bâtiment' % (len(P), len(Q)))
    if len(P) < (500 if T.PARIS else 30): raise RuntimeError('Wikidata : trop peu d\'éléments (%d)' % len(P))
    # autres réalisations des architectes rattachés
    archis = sorted({a for v in Q.values() for _, a in v[1]}); WA = {}
    for i in range(0, len(archis), 80):
        if i: time.sleep(2)          # service public partagé : pas de rafale
        lot = ' '.join('wd:' + a for a in archis[i:i + 80])
        q = ('SELECT ?a ?w ?wLabel ?d ?x ?e ?lLabel WHERE { VALUES ?a { %s } ?w wdt:P84 ?a . OPTIONAL { ?w wdt:P571|wdt:P1619 ?d } '
             'OPTIONAL { ?w wdt:P576 ?x } OPTIONAL { ?w wdt:P5817 ?e } OPTIONAL { ?w wdt:P131 ?l } SERVICE wikibase:label { bd:serviceParam wikibase:language "fr,en,mul". } }') % lot
        W = collections.defaultdict(dict)
        for r in sparql(q):
            a, w = qid(r['a']['value']), qid(r['w']['value'])
            t = r['wLabel']['value']
            if re.match(r'^Q\d+$', t): continue
            e = W[a].setdefault(w, [t, '', 0, w, 0])
            if r.get('x'): e[4] = max(e[4], an(r['x']['value']) or 1)
            elif r.get('e') and qid(r['e']['value']) == 'Q56556915': e[4] = e[4] or 1
            if not e[1] and r.get('lLabel'): e[1] = r['lLabel']['value'] if not re.match(r'^Q\d+$', r['lLabel']['value']) else ''
            y = an(r.get('d', {}).get('value'))
            if y and (not e[2] or y < e[2]): e[2] = y
        for a, L in W.items():
            if len(L) < 2: continue
            L = sorted(L.values(), key=lambda x: (x[2] or 9999, x[0]))[:NMAX]
            WA[a] = [x + ([round(ici[x[3]][0], 6), round(ici[x[3]][1], 6)] if x[3] in ici else []) for x in L]
    log('  Wikidata : %d architectes, %d avec d\'autres réalisations' % (len(archis), len(WA)))
    return WA

def run(st, done=lambda *k: None):
    M, Q, B = {}, {}, {}; NA, WA = {}, {}; err = []
    try: NA = merimee(M); done('acr')
    except Exception as e: err.append('Mérimée et ACR : %s' % str(e)[:200])
    try: WA = wikidata(st, Q, B); done('wd')
    except Exception as e: err.append('Wikidata : %s' % str(e)[:200])
    if not M and not Q: raise RuntimeError(' ; '.join(err) or 'aucun architecte')
    B = {s: list(dict.fromkeys(v)) for s, v in B.items()}
    st.put_file('archi.json', {'m': M, 'q': Q, 'b': B, 'na': NA, 'wa': WA})
    log('  architectes : %d bâtiments avec un architecte dans Wikidata, %d notices Mérimée ou ACR avec auteur' % (len(B), len(M)))
    return err
