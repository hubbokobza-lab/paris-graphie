# Paris-graphie pour Revit

**Version 0.1 : première version, pas encore essayée dans Revit.** Écrite à partir de la version ArchiCAD (`archicad/`), sans poste Revit pour la vérifier. Merci de signaler la première erreur rencontrée à h.bokobza@bouchaudarchitectes.com.

Importe dans le projet Revit ouvert le contexte d'une adresse de Paris, à partir des mêmes données ouvertes que [Paris-graphie](https://paris-graphie.bouchaudarchitectes.com/) :

- **bâtiments en volumes** : une forme directe par emprise bâtie de l'Apur, extrudée du sol à la hauteur médiane ; en option, une seconde forme pour le surcroît jusqu'à la hauteur maximale (catégorie Volume, ou Modèle générique si Revit refuse) ;
- **terrain** : altimétrie RGE ALTI de l'IGN au pas de 10 m, en solide topographique (Revit 2024 et plus) ou en surface topographique (versions antérieures) ;
- **parcelles et bâti du cadastre** (Parcellaire Express de l'IGN) en lignes de modèle, styles « PG - Parcelles » et « PG - Bâti cadastral ».

Rien n'est géoréférencé : l'adresse saisie devient l'origine (0,0) du projet, et le 0 du projet correspond au sol à cette adresse, arrondi au mètre NGF. Tout l'import tient dans une seule transaction : un Ctrl+Z l'annule.

## Lancer

Un seul fichier, `paris_graphie_revit.py`, sans rien à installer d'autre que l'un de ces trois lanceurs de scripts :

- **pyRevit** : onglet pyRevit > flèche sous « pyRevit » > *Run Script* (ou l'ajouter à une extension) et choisir le fichier ;
- **RevitPythonShell** : ouvrir le fichier et l'exécuter ;
- **Dynamo** : un nœud *Python Script* dont on remplace le contenu par celui du fichier.

Une fenêtre demande l'adresse, le rayon (300 m au plus) et les éléments à créer.

## En cas d'erreur

En cas d'erreur, contactez h.bokobza@bouchaudarchitectes.com, en joignant le message affiché, la version de Revit et le lanceur utilisé (pyRevit, RevitPythonShell ou Dynamo).

## Différences avec la version ArchiCAD

La version ArchiCAD dialogue avec la page (on trace la zone sur la carte). Ici, la zone se choisit par adresse et rayon, et il n'y a pas encore de plan 2D en hachures, de trottoirs, de gabarits du PLU, de coupes ni de nuage de points LiDAR. Paris seulement.

## Limites

Volumes simplifiés (emprise extrudée, toit plat), hauteurs de l'Apur, terrain au pas de 10 m : un contexte d'esquisse, pas un relevé. Données : Apur (ODbL), IGN dont le cadastre Parcellaire Express et l'altimétrie RGE ALTI (Licence Ouverte), géocodage de la Géoplateforme.

Bouchaud Architectes · contact : h.bokobza@bouchaudarchitectes.com
