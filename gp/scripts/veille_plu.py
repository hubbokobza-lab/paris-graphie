"""Veille des documents d'urbanisme : prévient quand un PLU ou PLUi suivi change.

Chaque document de `gp/plu_suivis.json` est celui sur lequel le site est construit (zonage, règles de hauteur).
Le Géoportail de l'urbanisme donne, par territoire (« partition »), le document en vigueur. S'il n'est plus
celui de la liste, le script ouvre un ticket GitHub (une seule fois par document) : GitHub envoie alors un
courriel au propriétaire du dépôt. Le ticket reste ouvert tant que la liste n'a pas été mise à jour.

  python gp/scripts/veille_plu.py            contrôle, sans rien écrire (affiche les changements)
  python gp/scripts/veille_plu.py --tickets  ouvre les tickets (variables GH_TOKEN, GITHUB_REPOSITORY)
  VEILLE_ESSAI=DU_92064 ...                  fait comme si ce document avait changé (essai de la chaîne)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

API = 'https://www.geoportail-urbanisme.gouv.fr/api/document'
SUIVIS = Path(__file__).resolve().parents[1] / 'plu_suivis.json'
ETIQUETTE = 'plu'
PANNES_MAX = 3      # territoires de suite sans réponse : le Géoportail est en panne, on arrête là


def en_vigueur(partition):
    """Documents en production pour ce territoire (en principe un seul)."""
    err = None
    for essai in range(3):
        try:
            rq = urllib.request.Request(f'{API}?partition={partition}', headers={'User-Agent': 'veille-plu'})
            with urllib.request.urlopen(rq, timeout=25) as r:
                docs = json.load(r)
            return [d for d in docs if d.get('status') == 'document.production']
        except Exception as e:  # réseau, réponse illisible : on réessaie
            err = e
            if essai < 2:
                time.sleep(5 * (essai + 1))
    raise RuntimeError(f'{partition} : le Géoportail de l\'urbanisme ne répond pas ({err})')


def comparer(suivi, prod, essai=False):
    """None si rien n'a changé, sinon (titre, texte du ticket)."""
    terr, doc = suivi['territoire'], suivi['document']
    meme = [d for d in prod if d['id'] == suivi['id_gpu'] and d['originalName'] == doc]
    if meme and len(prod) == 1 and not essai:
        return None
    autres = [d for d in prod if d not in meme] if not essai else prod
    L = [f'Le document d\'urbanisme de **{terr}** a changé sur le Géoportail de l\'urbanisme.', '',
         f'- Document sur lequel le site est construit : `{doc}`']
    if not autres:
        L.append('- Document en vigueur aujourd\'hui : **aucun** (le document a été retiré du Géoportail)')
    for d in autres:
        L.append(f'- Document en vigueur aujourd\'hui : `{d["originalName"]}` (mis en ligne le {d.get("uploadDate", "?")}, '
                 f'publié le {d.get("publicationDate", "?")}) — [fiche]({API}/{d["id"]}/details)')
    L += ['']
    if suivi.get('regles'):
        L += [f'**Des règles de hauteur de ce document sont affichées sur le site** ({suivi["regles"]}). '
              'Tant qu\'elles n\'ont pas été relues contre le nouveau règlement, elles peuvent être fausses.', '']
    else:
        L += ['Aucune règle de hauteur de ce document n\'est encore affichée sur le site ; seul le zonage est concerné.', '']
    L += ['À faire :',
          '1. télécharger le nouveau document dans `PLU-Grand-Paris/` ;',
          '2. relire ou refaire la transcription des règles de hauteur (`gp/regles/`), puis augmenter `version` de l\'étape `regh` ;',
          '3. mettre à jour `document` et `id_gpu` dans `gp/plu_suivis.json` : ce ticket peut alors être fermé.']
    if essai:
        L = ['**Ceci est un essai de l\'alerte : aucun document n\'a changé.**', ''] + L
    return (('[essai] ' if essai else '') + f'PLU modifié : {terr} ({suivi["partition"]})', '\n'.join(L))


def gh(*a):
    return subprocess.run(['gh', *a], check=True, capture_output=True, text=True).stdout


def ouvrir_ticket(titre, texte, partition):
    ouverts = json.loads(gh('issue', 'list', '--state', 'open', '--label', ETIQUETTE, '--limit', '200', '--json', 'title'))
    if any(f'({partition})' in t['title'] and t['title'].startswith('[essai]') == titre.startswith('[essai]') for t in ouverts):
        print('  ticket déjà ouvert, rien à faire')
        return
    qui = os.environ.get('GITHUB_REPOSITORY_OWNER', '')
    if qui:
        texte += f'\n\n@{qui}'
    a = ['issue', 'create', '--title', titre, '--body', texte, '--label', ETIQUETTE]
    if qui:
        a += ['--assignee', qui]
    print('  ticket ouvert :', gh(*a).strip())


def main():
    tickets = '--tickets' in sys.argv
    essai = os.environ.get('VEILLE_ESSAI', '').strip()
    suivis = json.loads(SUIVIS.read_text(encoding='utf-8'))
    if essai and not any(s['partition'] == essai for s in suivis):
        sys.exit(f'essai : {essai} n\'est pas dans la liste')
    if tickets:
        gh('label', 'create', ETIQUETTE, '--force', '--color', 'B60205', '--description', 'Un document d\'urbanisme suivi a changé')
    changes, pannes, suite, controles = 0, [], 0, 0
    arret = False
    for s in suivis:
        if essai and s['partition'] != essai:
            continue
        try:
            prod = en_vigueur(s['partition'])
        except RuntimeError as e:
            pannes.append(str(e))
            print(f'{s["partition"]:14} {s["territoire"]:28} sans réponse', flush=True)
            suite += 1
            if suite >= PANNES_MAX:
                arret = True
                break
            continue
        suite = 0
        controles += 1
        c = comparer(s, prod, essai=bool(essai))
        print(f'{s["partition"]:14} {s["territoire"]:28} {"CHANGÉ" if c else "inchangé"}', flush=True)
        if c:
            changes += 1
            if tickets:
                ouvrir_ticket(c[0], c[1], s['partition'])
            else:
                print(c[1])
    total = 1 if essai else len(suivis)
    print(f'{total} documents suivis, {controles} contrôlés, {changes} changement(s), {len(pannes)} sans réponse', flush=True)
    if pannes:  # l'échec de la tâche prévient aussi par courriel
        cause = 'Géoportail de l\'urbanisme en panne, contrôle arrêté' if arret else 'Géoportail de l\'urbanisme : réponses manquantes'
        if os.environ.get('GITHUB_ACTIONS'):
            print(f'::error title=Veille des PLU incomplète::{cause}. {total - controles} document(s) sur {total} non contrôlés aujourd\'hui ; '
                  'relancer la tâche plus tard.', flush=True)
        sys.exit('\n'.join([cause] + pannes))


if __name__ == '__main__':
    main()
