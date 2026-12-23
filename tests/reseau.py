"""Tri des requêtes refusées pendant la batterie : défaut du site, ou panne passagère d'un service en ligne.

suivre(pg) note les requêtes en échec d'une page ; trier(pg, L) les rejoue et rend (defauts, pannes) :
- défaut : fichier du site absent, adresse introuvable ou refusée (4xx), réponse bloquée par le navigateur (CORS) ;
  l'adresse est donnée, le contrôle échoue ;
- panne : trop de requêtes (429), erreur du serveur (5xx), pas de réponse, ou requête qui aboutit au second essai ;
  elle est affichée, le contrôle n'échoue pas."""
from urllib.parse import urlsplit

PASSAGER = {0, 408, 425, 429}      # 0 : pas de réponse
passager = lambda s: s in PASSAGER or s >= 500


def suivre(pg):
    L = []
    pg.route('**://cloudflareinsights.com/**', lambda r: r.fulfill(status=204, headers={'Access-Control-Allow-Origin': '*'}))      # mesure d'audience : pas pendant les tests
    pg.on('response', lambda r: r.status >= 400 and L.append((r.status, r.request.method, r.url)))
    # requête annulée par la page elle-même (délai dépassé, changement de vue) : pas une erreur
    pg.on('requestfailed', lambda r: 'ERR_ABORTED' not in str(r.failure) and L.append((0, r.method, r.url)))
    return L


def bruit(texte):
    """Messages de console déjà suivis par suivre(), sans leur adresse."""
    return 'Failed to load resource' in texte or 'blocked by CORS policy' in texte


def _rejoue(pg, u):
    """(statut vu par la page, statut hors navigateur) ; 0 : pas de réponse, ou réponse bloquée"""
    s = pg.evaluate("u=>fetch(u,{cache:'no-store',signal:AbortSignal.timeout(8000)}).then(r=>r.status,()=>0)", u)
    if s: return s, s
    try: return 0, pg.request.get(u, timeout=8000).status
    except Exception: return 0, 0


def trier(pg, L, attentes=(1000, 4000), maxi=30):
    defauts, pannes, vus, hotes = [], [], set(), set()
    for s0, m, u in L:
        if (m, u) in vus: continue
        vus.add((m, u)); hote = urlsplit(u).netloc; court = u[:200]
        if m != 'GET':
            (pannes if passager(s0) else defauts).append('%s %s %s' % (m, s0 or 'sans réponse', court)); continue
        if hote in hotes and passager(s0): continue      # ce service est déjà en panne : inutile d'insister
        if len(vus) > maxi and passager(s0): continue
        for n, w in enumerate((0,) + tuple(attentes)):
            pg.wait_for_timeout(w); vu, brut = _rejoue(pg, u)
            if vu and vu < 400 or not passager(brut): break
        if vu and vu < 400: pannes.append('%s puis %d au nouvel essai : %s' % (s0 or 'sans réponse', vu, court))
        elif passager(brut): hotes.add(hote); pannes.append('service indisponible (%s) : %s' % (brut or 'sans réponse', court))
        elif brut < 400 and s0: pannes.append('%d puis %d au nouvel essai : %s' % (s0, brut, court))      # image sans en-tête CORS
        else: defauts.append('%s : %s' % (brut if brut >= 400 else 'réponse bloquée par le navigateur (CORS)', court))
    return defauts, pannes
