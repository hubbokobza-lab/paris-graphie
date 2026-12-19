"""Liens des pages publiées : aucun lien relatif, une page 404 à la racine.

  python pipeline/liens.py <dossier du site>

Cloudflare Pages servait la carte (code 200) à toute adresse inconnue ; un lien relatif de la carte (« paris-2e/ »,
« 92/ ») s'ajoutait alors à l'adresse courante, et Google explorait des adresses sans fin
(/__archicad/paris-2e/paris-12e/94/92/, rapport « Explorée, non indexée » de la Search Console, décembre 2026).
Deux garde-fous, contrôlés ici avant chaque publication (pipeline/smoke.py) :
- 404.html à la racine : Pages répond alors 404 à une adresse inconnue au lieu de servir la carte ;
- liens de navigation absolus (« /paris-2e/ », « https://… ») : un lien relatif ne s'empile plus.
Les ressources (icônes, manifeste, feuilles de style) peuvent rester relatives : ce ne sont pas des pages à explorer.
"""
import os, re, sys

SCRIPT = re.compile(r'<script\b.*?</script>', re.S | re.I)
A = re.compile(r'<a\b[^>]*?\bhref\s*=\s*(["\'])(.*?)\1', re.S | re.I)
LINK = re.compile(r'<link\b[^>]*>', re.I)
HREF = re.compile(r'\bhref\s*=\s*(["\'])(.*?)\1', re.I)
REL_PAGE = re.compile(r'\brel\s*=\s*["\'][^"\']*\b(alternate|canonical|next|prev)\b', re.I)

def absolu(h):
    """Vrai si le lien ne dépend pas de l'adresse de la page : racine (/…), schéma (https:, mailto:…), ancre ou requête seule."""
    h = h.strip()
    return h == '' or h.startswith(('/', '#', '?')) or re.match(r'[a-z][a-z0-9+.-]*:', h, re.I) is not None

def relatifs(html):
    """Liens relatifs d'une page : <a href> et <link> vers une autre page (alternate, canonical…), hors code JavaScript."""
    t = SCRIPT.sub('', html)
    L = [m.group(2) for m in A.finditer(t)]
    for m in LINK.finditer(t):
        if REL_PAGE.search(m.group(0)):
            h = HREF.search(m.group(0))
            if h: L.append(h.group(2))
    return [h for h in L if not absolu(h)]

def controle(d):
    """Rend la liste des défauts du site assemblé dans d (vide si tout va bien)."""
    D = []
    if os.path.exists(os.path.join(d, 'index.html')) and not os.path.exists(os.path.join(d, '404.html')):
        D.append('404.html absent à la racine : Cloudflare Pages servirait la carte à toute adresse inconnue')
    for root, _, files in os.walk(d):
        for f in files:
            if not f.endswith('.html'): continue
            p = os.path.join(root, f)
            R = relatifs(open(p, encoding='utf-8', errors='replace').read())
            if R: D.append('%s : %d lien(s) relatif(s), par exemple %s' % (os.path.relpath(p, d), len(R), ', '.join(sorted(set(R))[:3])))
    return D

if __name__ == '__main__':
    D = controle(sys.argv[1])
    for x in D: print('  ÉCHEC ' + x)
    sys.exit(1 if D else 0)
