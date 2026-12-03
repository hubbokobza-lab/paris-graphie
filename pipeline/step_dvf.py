"""Mutations immobilières (DGFiP, « Demandes de valeurs foncières » géolocalisées par Etalab, Licence Ouverte) :
par bâtiment, nombre de mutations, année de la dernière, prix médian au m² des ventes de logements ; détail des
mutations dans les arr_XX (clé 'v'). Aucun nom : DVF n'en contient pas. Les années retenues sont celles du millésime
« latest » publié sur files.data.gouv.fr (cinq ans glissants environ)."""
import collections, datetime
import numpy as np, pandas as pd
from core import *

URL = 'https://files.data.gouv.fr/geo-dvf/latest/csv/%d/departements/75.csv.gz'
TYPL = {'Appartement': 'Appartement', 'Maison': 'Maison', 'Dépendance': 'Dépendance',
        'Local industriel. commercial ou assimilé': 'Local commercial / activité'}
NUMC = ['valeur_fonciere', 'surface_reelle_bati', 'nombre_pieces_principales', 'surface_terrain', 'longitude', 'latitude'] + \
       ['lot%d_surface_carrez' % i for i in range(1, 6)]

def run(st, ban):
    y1 = datetime.date.today().year; frames = []; years = []
    for y in range(y1 - 6, y1 + 1):
        if T.PARIS:
            try: p = fetch(URL % y, 'dvf_75_%d.csv' % y, max_age_h=24 * 20, min_size=100_000)
            except Exception as e: log('  DVF %d indisponible' % y); continue
            frames.append(pd.read_csv(p, dtype=str)); years.append(y)
        else:
            fs = [T.src(dep, 'dvf_%d.csv.gz' % y) for dep in T.DEPS if os.path.exists(T.src(dep, 'dvf_%d.csv.gz' % y))]
            if not fs: log('  DVF %d indisponible' % y); continue
            df_ = pd.concat([pd.read_csv(f, dtype=str) for f in fs], ignore_index=True)
            frames.append(df_[df_.code_commune.isin(T.INSEE)]); years.append(y)
    if not frames: raise RuntimeError('aucun millésime DVF téléchargé')
    d = pd.concat(frames, ignore_index=True)
    for c in NUMC: d[c] = pd.to_numeric(d[c], errors='coerce')
    d['carrez'] = d[['lot%d_surface_carrez' % i for i in range(1, 6)]].sum(axis=1, min_count=1)
    d['num'] = pd.to_numeric(d.adresse_numero, errors='coerce')
    d['sf'] = d.adresse_suffixe.fillna('').map(lambda s: SUF.get(norm(s), norm(s)))
    d['vn'] = d.adresse_nom_voie.fillna('').map(norm)
    log('DVF %s : %d lignes, %d mutations' % ('-'.join(map(str, (years[0], years[-1]))), len(d), d.id_mutation.nunique()))
    # rattachement : adresse BAN, sinon point géolocalisé par Etalab (dans un bâtiment ou à moins de 20 m)
    bk = {}; bk0 = {}
    for ins, vn, nu, sf, s in zip(ban.commune_insee, ban.vn, ban.numero.astype(int), ban.sfn, ban.sh):
        if s < 0: continue
        bk.setdefault((ins, vn, nu, sf), int(s)); bk0.setdefault((ins, vn, nu), int(s))
    sh = np.full(len(d), -1, int); how = np.zeros(len(d), int)
    for i, (ins, vn, nu, sf) in enumerate(zip(d.code_commune.values, d.vn.values, d.num.values, d.sf.values)):
        if nu != nu: continue
        s = bk.get((ins, vn, int(nu), sf))
        if s is None: s = bk0.get((ins, vn, int(nu)))
        if s is not None: sh[i] = s; how[i] = 1
    un = np.where(sh < 0)[0]; ok = un[~np.isnan(d.longitude.values[un])]
    if len(ok):
        r = st.geo().locate(d.longitude.values[ok], d.latitude.values[ok], 20); sh[ok] = r; how[ok[r >= 0]] = 3
    log('DVF : lignes rattachées par adresse %.1f %%, par position %.1f %%, non rattachées %.1f %%' % tuple(100 * np.mean(how == k) for k in (1, 3, 0)))
    d['sh'] = sh; d['how'] = how
    tot = d.groupby('id_mutation').size().to_dict()
    dd = d[d.sh >= 0].copy()
    dd['tl'] = dd.type_local.fillna('Terrain / non bâti').map(lambda t: TYPL.get(t, t))
    N = st.N; dvf_n = np.zeros(N, np.uint8); dvf_last = np.zeros(N, np.uint16); pm2 = np.zeros(N, np.uint16)
    out = collections.defaultdict(list); acc = collections.defaultdict(list)
    for (s, mid), g in dd.groupby(['sh', 'id_mutation']):
        r0 = g.iloc[0]; pp = []; seen = set()
        for r in g.itertuples():
            if r.type_local != r.type_local and r.surface_terrain != r.surface_terrain: continue
            p = [r.tl, int(r.surface_reelle_bati) if r.surface_reelle_bati == r.surface_reelle_bati else 0,
                 int(r.nombre_pieces_principales) if r.nombre_pieces_principales == r.nombre_pieces_principales else 0,
                 round(float(r.carrez), 1) if r.carrez == r.carrez else 0, int(r.surface_terrain) if r.surface_terrain == r.surface_terrain else 0]
            k = tuple(p)
            if k in seen and p[0] == 'Terrain / non bâti': continue
            seen.add(k); pp.append(p)
        v = float(r0.valeur_fonciere) if r0.valeur_fonciere == r0.valeur_fonciere else 0
        adr = (str(int(r0.num)) + ' ' + str(r0.adresse_nom_voie).title()) if r0.num == r0.num else ''
        n_ = int(tot.get(mid, 1)); hw = int(g.how.min())
        out[int(s)].append([mid, r0.date_mutation, r0.nature_mutation, int(v), pp[:8], n_, hw, adr])
        dvf_n[s] = min(255, dvf_n[s] + 1); dvf_last[s] = max(dvf_last[s], int(r0.date_mutation[:4]))
        if r0.nature_mutation == 'Vente' and v > 0 and n_ <= 6 and hw == 1 and len(g) == n_:   # ventes simples rattachées par adresse, entièrement dans ce bâtiment
            # (le prix est celui de toute la mutation : une vente à cheval sur deux bâtiments gonflerait le prix au m² de chacun)
            res = [p for p in pp if p[0] in ('Appartement', 'Maison')]
            sm = sum(p[3] if p[3] > 0 else p[1] for p in res)
            if res and sm >= 9 and 1500 <= v / sm <= 45000: acc[int(s)].append(v / sm)
    for s, l in acc.items(): pm2[s] = min(65535, int(np.median(l)))
    st.put('dvf_n', dvf_n); st.put('dvf_last', dvf_last); st.put('pm2', pm2)
    st.set_arr('v', {s: sorted(v, key=lambda e: e[1], reverse=True) for s, v in out.items()})
    log('DVF : %d bâtiments avec mutation, %d avec prix au m², médiane %d €/m²' % ((dvf_n > 0).sum(), (pm2 > 0).sum(), int(np.median(pm2[pm2 > 0])) if (pm2 > 0).any() else 0))
    if (dvf_n > 0).sum() < 15000: raise RuntimeError('trop peu de bâtiments avec mutation DVF')
