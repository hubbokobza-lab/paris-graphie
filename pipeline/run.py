"""Mise à jour de Paris-graphie.

  python pipeline/run.py full   --out site_new                  reconstruction complète depuis les sources
  python pipeline/run.py weekly --site site_actuel --out site_new  étapes dues seulement (voir STEPS), sur le site existant
  python pipeline/run.py site   --site site_actuel --out site_new  nouvelle page seulement, données inchangées
"""
import argparse, sys, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import *
from engine import Step, Engine
import territoire as T
import step_gp
import step_base, step_ban, step_urba, step_misc, step_plu, step_usage, step_bdnb, step_cad, step_climat, step_tour, step_transport, step_osm_metro, step_culture, step_bouchaud, step_reseaux, step_stationnement, step_mobilier, step_dvf, step_sirene, step_proprio, step_site, step_sup, step_archi, step_iris, step_marche, step_contexte

def check(st, prev=None):
    """Garde-fous : on refuse de publier un résultat manifestement incomplet."""
    req = ['nr', 'rl', 'ab', 'dl', 'arr', 'n_tot', 'n_adr', 'zo', 'pf', 'ty', 'bn', 'zg', 'dvf_n', 's_ne']
    miss = [k for k in req if k not in st.S]
    assert not miss, 'flux manquants : %s' % miss
    nz = lambda k: int((st.s(k) > 0).sum())
    # seuils : Paris (registre complet des autorisations) ; cartes du Grand Paris (Sitadel, plus de bâtiments légers)
    mini = {'75': (110000, 50000, 60000), '92': (150000, 6000, 60000), '93': (150000, 6000, 60000), '94': (150000, 6000, 60000)}[T.CODE]
    assert st.N > mini[0], 'trop peu de bâtiments : %d' % st.N
    assert nz('n_tot') > mini[1], 'trop peu de bâtiments avec dossiers : %d' % nz('n_tot')
    assert nz('n_adr') > mini[2], 'trop peu d\'adresses : %d' % nz('n_adr')
    if prev is not None and 'n_tot' in prev.S:
        assert nz('n_tot') > 0.9 * int((prev.s('n_tot') > 0).sum()), 'chute anormale du nombre de dossiers'
    log('contrôles OK :', st.N, 'bâtiments,', nz('n_tot'), 'avec dossiers,', nz('pf'), 'protégés,', nz('bn'), 'BDNB')

# ---------------------------------------------------------------- registre des étapes (dans l'ordre d'exécution)
def _ban(st, ctx): ctx['ban'] = step_ban.run(st)
def _sirene_absente(st): return 's_nek' not in st.S or int((st.s('s_ne') > 0).sum()) == 0
SIR = {'s_ne': 'H', 's_eff': 'H', 's_act': 'B', 's_cl': 'B', 's_nek': 'H'}

STEPS = [
    Step('base', lambda st, c: step_base.run(st), 'full', dates=['apur'], critical=True, rebuild=True, label='Bâtiments (Apur)'),
    Step('ban', _ban, 'always', dates=['ban'], critical=True, label='Adresses (BAN)'),
    Step('urba', lambda st, c: step_urba.run(st, c['ban']), 'always', dates=['urb', 'cvp'], critical=True, label='Urbanisme et CVP'),
    Step('prive', lambda st, c: step_misc.private_zero(st), 'always', critical=True, label='Flux privés (version publique)'),
    Step('relief', lambda st, c: step_misc.relief(st), 'full', critical=True, label='Altitude du sol'),
    Step('fond', lambda st, c: step_gp.fond(st), 'full', files=['base.json'], label='Fond de plan (Grand Paris)'),
    Step('plu', lambda st, c: step_plu.run(st), 'full', dates=['plu', 'pat', 'arch', 'reg', 'gpu'], critical=True, label='PLU, patrimoine, risques'),
    Step('usage', lambda st, c: step_usage.run(st), 'full', dates=['typ', 'com'], critical=True, label='Usages et commerces'),
    Step('bdnb', lambda st, c: step_bdnb.run(st), 'full', dates=['bdnb', 'dpe'], critical=True, label='BDNB'),
    Step('cad', lambda st, c: step_cad.run(st), 'full', version=3, dates=['cad'], streams={'bp': 'B', 'gv': 'H', 'gf': 'B'}, arr={'c': 'b'}, files=['ov_cad.json'], label='Cadastre'),
    Step('cadb', lambda st, c: step_cad.batiments(st), 90, dates=['cadb'], files=['ov_cadb.json'], label='Bâti cadastral'),
    Step('voirie', lambda st, c: step_cad.voirie(st), 'full', dates=['voir'], critical=True, label='Plan de voirie'),
    Step('transport', lambda st, c: step_transport.run(st), 'full', dates=['tcf'], files=['ov_tcf.json', 'ov_bus.json', 'ov_gare.json', 'ov_acc.json', 'gares.json'], label='Transports'),
    Step('tour', lambda st, c: step_tour.run(st, c['ban'], c['done']), 'full', files=['ov_hot.json', 'ov_cu.json', 'ov_abnb.json'], label='Hébergement touristique'),
    Step('climat', lambda st, c: step_climat.run(st), 'full', dates=['frais'], files=['ov_frais.json', 'ov_fraiq.json'], label='Îlots de fraîcheur'),
    Step('reseaux', lambda st, c: step_reseaux.run(st), 30, dates=['fcu'], files=['ov_rcu.json', 'ov_rfu.json', 'ov_pdp.json'], label='Réseaux de chaleur et de froid (France Chaleur Urbaine)'),
    Step('stationnement', lambda st, c: step_stationnement.run(st), 30, dates=['stat'], files=['ov_stat.json'], label='Stationnement sur voie publique (Ville de Paris)'),
    Step('arrets', lambda st, c: step_mobilier.arrets(st), 30, dates=['abus'], files=['ov_abus.json'], label='Arrêts de bus (Île-de-France Mobilités)'),
    Step('mobilier', lambda st, c: step_mobilier.mobilier(st), 90, dates=['mobu'], files=['ov_mabri.json', 'ov_mbanc.json', 'ov_mkio.json', 'ov_paff.json'], label='Mobilier urbain et panneaux d\'affichage (Ville de Paris)'),
    Step('poteaux', lambda st, c: step_mobilier.poteaux(st), 90, dates=['ecl'], files=['ov_ecl.json', 'ov_feux.json', 'ov_feau.json'], label='Éclairage public, feux tricolores, fontaines et toilettes (Ville de Paris)'),
    Step('filet', lambda st, c: step_plu.filet(st), None, files=['ov_filet.json'], label='Filets de couleur (outil Coupe)'),
    Step('dvf', lambda st, c: step_dvf.run(st, c['ban']), 30, dates=['dvf'], streams={'dvf_n': 'B', 'dvf_last': 'H', 'pm2': 'H'}, arr={'v': 'b'}, force=lambda st: 'dvf_n' not in st.S or int((st.s('dvf_n') > 0).sum()) == 0, label='Mutations immobilières (DVF)'),
    Step('sirene', lambda st, c: step_sirene.run(st, c['ban']), 25, dates=['sir'], streams=SIR, force=_sirene_absente, label='Sirene (comptages)'),
    Step('proprio', lambda st, c: step_proprio.run(st), 90, version=2, dates=['own'], streams={'own': 'B', 'own_n': 'H'}, arr={'o': 'b', 'oan': 'g'},
         force=lambda st: 'own' not in st.S, label='Propriétaires personnes morales'),
    # contexte de l'immeuble : marché, fiscalité, énergie, risques, bruit, revenus, projets, solaire, signaux (mêmes étapes sur les quatre cartes)
    Step('marche', lambda st, c: step_marche.run(st), 30, dates=['loy', 'fisc', 'cl'], streams={'lz': 'B'},
         files=['marche.json', 'ov_loyc.json'] + (['ov_enc.json'] if T.CODE in step_marche.TERR else []) + ([] if T.PARIS else ['ov_txf.json']), label='Loyers de référence et fiscalité locale'),
    Step('energie', lambda st, c: step_contexte.energie(st), 90, dates=['ener'], streams={'e_mwh': 'I'}, arr={'e': 'b'}, label='Consommations d\'énergie à l\'adresse (SDES)'),
    Step('risques', lambda st, c: step_contexte.risques(st), 30, dates=['geor'], streams={'rq': 'B', 'rga': 'B'}, arr={'r': 'b'},
         files=['ov_casias.json', 'ov_ssp.json', 'ov_icpe.json'] + ([] if T.PARIS else ['ov_arg.json']), label='Sols pollués, installations classées, argiles (Géorisques)'),
    Step('bruit', lambda st, c: step_contexte.bruit(st), 180, dates=['bruit'], streams={'br_r': 'B', 'br_f': 'B'}, files=['ov_brr.json', 'ov_brf.json'], label='Cartes de bruit des grandes infrastructures (État)'),
    Step('insee', lambda st, c: step_contexte.insee(st), 365, dates=['filo'], streams={'f_nv': 'H', 'f_ind': 'H', 'f_pv': 'B', 'f_ls': 'B', 'f_pr': 'B', 'f_est': 'B'}, files=['ov_filo.json'],
         label='Revenus et population au carreau de 200 m (Insee)'),
    Step('projets', lambda st, c: step_contexte.projets(st), 30, dates=['proj', 'ops'], streams={'pj': 'B'}, arr={'pj': 'b'}, files=['ov_pjl.json', 'ov_pja.json', 'ov_ops.json'],
         label='Projets de transport et opérations d\'aménagement'),
    Step('solaire', lambda st, c: step_contexte.solaire(st), 365, dates=['gsol'], streams={'gs_m': 'H', 'gs_b': 'H', 'gs_t': 'H'}, label='Gisement solaire des toitures (Apur)'),
    Step('signaux', lambda st, c: step_contexte.signaux(st), 7, dates=['bodacc'], streams={'bo_n': 'B'}, arr={'bo': 'b'}, label='Procédures collectives des propriétaires (BODACC)'),
    Step('osm', lambda st, c: step_osm_metro.run(st), 'full', dates=['osmm'], files=['ov_osmm.json', 'ov_osms.json'], label='Métro (OpenStreetMap)'),
    Step('culture', lambda st, c: step_culture.run(st, c['done']), 'full', files=['ov_cult.json', 'ov_culte.json', 'cult.json', 'culte.json'], label='Lieux culturels et de culte'),
    Step('archi', lambda st, c: step_archi.run(st, c['done']), 30, 3, dates=['wd', 'acr'], files=['archi.json'], reprise=True, label='Architectes (Wikidata, Mérimée, ACR)'),
    Step('sup', lambda st, c: step_sup.run(st), 30, dates=['sup'], files=['ov_sup.json'], label='Servitudes d\'utilité publique (Géoportail de l\'urbanisme)'),
    Step('iris', lambda st, c: step_iris.run(st), 365, dates=['iris'], files=['iris.json'], label='Contours des IRIS (Insee, IGN)'),
    Step('bouchaud', lambda st, c: step_bouchaud.run(st), 'always', dates=['boa0', 'boa1', 'boa2'], files=['ov_boa0.json', 'ov_boa1.json', 'ov_boa2.json'], label='Projets Bouchaud'),
]

# Grand Paris (PG_CARTE=92|93|94) : mêmes flux et mêmes fichiers, d'autres sources (step_gp) ; sans les couches
# qui n'existent qu'à Paris (registre des autorisations, CVP, PLU bioclimatique, voirie, îlots de fraîcheur, meublés, filets).
SANS_GP = {'voirie', 'climat', 'filet', 'stationnement', 'mobilier', 'poteaux'}
if T.PARIS: STEPS = [s for s in STEPS if s.id != 'fond']     # Paris : fond de plan figé (static/base.json)
GP = {'base': lambda st, c: step_gp.base(st), 'relief': lambda st, c: step_gp.relief(st), 'urba': lambda st, c: step_gp.urba(st, c['ban']),
      'plu': lambda st, c: step_gp.plu(st), 'usage': lambda st, c: step_gp.usage(st)}
if not T.PARIS:
    STEPS = [s for s in STEPS if s.id not in SANS_GP]
    for s in STEPS:
        if s.id in GP: s.run = GP[s.id]
        if s.id == 'relief': s.version = 2      # RGE ALTI de l'IGN au lieu des altitudes de l'Apur
        if s.id == 'urba': s.label = 'Autorisations d\'urbanisme (Sitadel)'
        if s.id == 'plu': s.label = 'Zonage PLU (GPU) et patrimoine (Apur)'
    STEPS += [Step('trot', lambda st, c: step_gp.trot(st), 'full', files=['ov_trot.json'], label='Trottoirs estimés (cadastre et BD TOPO)'),
              Step('veg', lambda st, c: step_gp.veg(st), 'full', files=['ov_veg.json'], label='Hauteur de la végétation (Apur)'),
              Step('mobgp', lambda st, c: step_mobilier.mobilier_gp(st), 30, dates=['gmob'],
                   files=['ov_gabri.json', 'ov_gfeux.json', 'ov_geau.json', 'ov_gecl.json', 'ov_gbanc.json'] + (['ov_gpub.json'] if T.CODE == '92' else []),
                   label='Mobilier urbain (OpenStreetMap, Département des Hauts-de-Seine)'),
              Step('regh', lambda st, c: step_gp.regh(st), 'full', version=5, files=['ov_regh.json'], label='Règles de hauteur des PLU et PLUi transcrites')]

PRODUITS = {f for s in STEPS for f in s.files} | {'mnt.json'}
def fige(f):
    """Fichier fourni tel quel par static/ et non par une étape. Hors Paris, le fond de plan, le relief et les calques sont
    calculés pour chaque carte : le fichier de même nom dans static/ est celui de Paris et ne doit pas faire oublier le leur
    (le 3 décembre 2026, la première mise à jour hebdomadaire des cartes a ainsi perdu base.json, mnt.json et ov_veg.json)."""
    return os.path.exists(os.path.join(STATIC, f)) and (T.PARIS or f not in PRODUITS)

def migrate(SD):
    """Anciennes marques de recalcul unique (avant le registre) -> versions d'étapes."""
    if '_v' in SD: return
    V = SD['_v'] = {s.id: s.version for s in STEPS}
    if not SD.get('fil_v'): V['filet'] = 0
    if not SD.get('sir_v'): V['sirene'] = 0
    if SD.get('own', '') < '2026-11-26': V['proprio'] = 1
    for k in ('fil_v', 'sir_v'): SD.pop(k, None)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['full', 'weekly', 'site'])
    ap.add_argument('--site', help='site publié actuel'); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if not (a.site and os.path.exists(os.path.join(a.site, 'data.json'))):
        a.site = None
        if a.mode != 'full': log('pas de site existant : reconstruction complète'); a.mode = 'full'
    if a.mode == 'site':      # interface seulement : on republie les données telles quelles avec la nouvelle page
        if os.path.exists(a.out): shutil.rmtree(a.out)
        shutil.copytree(a.site, a.out, ignore=shutil.ignore_patterns('.git', 'index.html', 'CNAME'))
        step_site.write_page(a.out)
        if T.PARIS: step_site.grand_paris(a.site, a.out)
        return
    prev = State(a.site) if a.site else None
    # dates d'extraction par source (affichées dans le site et les PDF) et versions des étapes
    SD = json.load(open(os.path.join(STATIC, 'sources_init.json')))
    if a.site and os.path.exists(os.path.join(a.site, 'sources.json')):
        raw = open(os.path.join(a.site, 'sources.json'), 'rb').read()
        SD.update(json.loads(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw))
    migrate(SD)
    today = time.strftime('%Y-%m-%d')
    if a.mode == 'full': st = State()
    else:
        st = State(a.site)
        for f in os.listdir(a.site):     # on repart de tous les fichiers publiés
            if f.endswith('.json') and not f.startswith(('arr_', 'data')) and not fige(f):
                st.files[f] = open(os.path.join(a.site, f), 'rb').read()
    Engine(a.mode, st, prev, a.site, SD, today).run(STEPS)
    if a.mode == 'full' and a.site:     # calques d'exécutions précédentes non régénérés cette fois
        for f in os.listdir(a.site):
            if f.startswith('ov_') and f not in st.files and not fige(f):
                st.files[f] = open(os.path.join(a.site, f), 'rb').read()
    for s in STEPS:      # un calque attendu et absent (envoi manuel perdu, source en panne sans version précédente) se voit dans le journal
        for f in s.files:
            if f not in st.files and not fige(f): print('::warning title=Fichier absent (%s)::%s : %s n\'est pas publié' % (T.NOM, s.label, f), flush=True)
    SD['_maj'] = today
    st.files['sources.json'] = json.dumps(SD, ensure_ascii=False).encode()
    check(st, prev)
    if os.path.exists(a.out): shutil.rmtree(a.out)
    step_site.run(st, a.out)
    if T.PARIS: step_site.grand_paris(a.site, a.out)

if __name__ == '__main__':
    import traceback
    try:
        main()
    except Exception as e:
        tb = traceback.format_exc().strip().splitlines()
        where = [l.strip() for l in tb if l.strip().startswith('File ') and '/pipeline/' in l]
        msg = '%s: %s' % (type(e).__name__, str(e)[:400])
        print('::error title=Échec de la mise à jour::' + msg.replace('\n', ' ') + ' | ' + (where[-1] if where else ''), flush=True)
        traceback.print_exc()
        sys.exit(1)
