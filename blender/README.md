# Paris-graphie pour Blender

**Version 0.1.** Importe dans Blender le contexte bâti autour d'une adresse de Paris ou de la Métropole du Grand Paris, avec les données de [Paris-graphie](https://paris-graphie.bouchaudarchitectes.com/) :

- **bâtiments** : un volume par emprise de l'Apur, extrudé à la hauteur médiane et posé sur le sol ; le bâtiment de l'adresse est en rouge et sélectionné à la fin de l'import ;
- **indicateurs** de chaque bâtiment (adresse, année, hauteurs, niveaux, emprise, surface de plancher estimée, usage, DPE, parcelle…), en propriétés personnalisées, avec leur source ;
- **parcelles** du cadastre, en lignes posées sur le terrain ;
- **terrain** : RGE ALTI de l'IGN, au pas de 5 m (10 m au-delà de 300 m de rayon).

## Installer

Blender 4.2 ou plus récent (essayé dans Blender 5.2.3 sur Mac).

1. Télécharger [paris_graphie_blender.zip](https://github.com/hubbokobza-lab/paris-graphie/raw/main/blender/paris_graphie_blender.zip), sans le décompresser.
2. Dans Blender : Édition > Préférences > Extensions, flèche en haut à droite > *Installer depuis le disque* (*Install from Disk*), et choisir le zip.
3. Préférences > Système > Réseau : cocher *Autoriser l'accès en ligne* (*Allow Online Access*).

## Importer

1. Dans la vue 3D, touche **N**, onglet **Paris-graphie**.
2. Saisir l'adresse avec sa commune (« 24 rue de Paris, Montreuil ») et le rayon, de 20 à 1 000 m.
3. **Importer le contexte**. L'avancement s'affiche dans le panneau ; Échap ou *Annuler* arrête l'import, Ctrl+Z le retire une fois fini.

Le premier import d'une carte télécharge de 7 à 13 Mo ; les fichiers sont gardés et ne sont repris que s'ils ont changé.

En sélectionnant un bâtiment, ses indicateurs s'affichent dans le même onglet, avec un lien vers sa fiche. La source de chaque valeur est dans l'infobulle des propriétés personnalisées de l'objet. Une valeur inconnue est absente, jamais remplacée par un zéro.

Réimporter la même adresse remplace l'import précédent : seuls les objets créés par l'add-on sont retirés.

## Repère

- Unités en mètres, nord de la grille Lambert 93 vers **+Y** (à Paris, le nord géographique en est à environ un demi-degré).
- Le point (0,0,0) est l'adresse et son sol, arrondis au mètre. Ses coordonnées Lambert 93 et son altitude NGF sont dans le panneau *Origine et sources* et dans les propriétés de la scène (`pg_origine_l93_x`, `pg_origine_l93_y`, `pg_origine_z_ngf`).
- Une seconde adresse importée dans la même scène garde cette origine et se place donc au bon endroit par rapport à la première. Décocher *Garder l'origine de la scène* pour repartir de la nouvelle adresse.

## Limites

Un contexte d'esquisse, pas un relevé.

- Volumes simplifiés : emprise extrudée, toit plat. Sur un terrain en pente, le pied du bâtiment est à l'altitude moyenne de son contour : il dépasse d'un côté et s'enfonce de l'autre.
- Contours arrondis à environ 0,4 m, comme dans les fichiers publiés par la carte. L'emprise indiquée est celle de la carte ; celle du volume en diffère de 0,5 à 1,5 %.
- Un bâtiment sans hauteur connue est réduit à son emprise au sol.
- Si le cadastre ou l'altimétrie de l'IGN ne répondent pas, le reste est importé et le panneau le signale.
- Pas encore de nuage LiDAR HD, de trottoirs, d'arbres, de gabarits du PLU, de coupes ni d'export IFC.

Données : Apur (ODbL), IGN et DGFiP (Licence Ouverte), CSTB (BDNB), Base Adresse Nationale. En cas d'erreur, écrire à h.bokobza@bouchaudarchitectes.com avec le message affiché et la version de Blender.

## Pour modifier l'add-on

- `paris_graphie/donnees.py` : réseau, lecture des fichiers, calculs. Ne dépend pas de Blender ; `contexte()` renvoie un dictionnaire que d'autres sorties (IFC, par exemple) peuvent reprendre.
- `paris_graphie/scene.py` : objets Blender. `paris_graphie/__init__.py` : panneau et import.
- Après une modification : `python3 blender/construire.py` refait le zip, `python3 tests/import_blender.py` contrôle les calculs et le zip, `tests/essai_blender.py` essaie l'import dans Blender avec le réseau.

Bouchaud Architectes · contact : h.bokobza@bouchaudarchitectes.com
