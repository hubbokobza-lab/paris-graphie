#!/usr/bin/env python3
"""Fabrique blender/paris_graphie_blender.zip, le fichier à installer dans Blender, à partir du dossier paris_graphie/.

    python3 blender/construire.py              écrit le zip
    python3 blender/construire.py --verifier   échoue si le zip du dépôt n'est plus à jour (contrôle fait par tests/import_blender.py)
Mêmes sources, mêmes octets : le zip ne change dans git que si l'add-on change.
"""
import io, os, sys, zipfile

ICI = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(ICI, 'paris_graphie'); ZIP = os.path.join(ICI, 'paris_graphie_blender.zip')

def octets():
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for n in sorted(os.listdir(SRC)):
            if not n.endswith(('.py', '.toml')): continue
            i = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)); i.external_attr = 0o644 << 16
            with open(os.path.join(SRC, n), 'rb') as f: z.writestr(i, f.read())         # sans compression : le résultat ne dépend pas de la version de zlib
    return b.getvalue()

def a_jour(): return os.path.exists(ZIP) and open(ZIP, 'rb').read() == octets()

if __name__ == '__main__':
    if '--verifier' in sys.argv: sys.exit(0 if a_jour() else 'paris_graphie_blender.zip n\'est plus à jour : python3 blender/construire.py')
    open(ZIP, 'wb').write(octets()); print(ZIP, '%.0f ko' % (os.path.getsize(ZIP) / 1e3))
