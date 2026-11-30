# Paris-graphie pour ArchiCAD

Importe dans le projet ArchiCAD ouvert ce que l'on voit sur [Paris-graphie](https://paris-graphie.bouchaudarchitectes.com/), avec la même carte et les mêmes calques :

- **plan 2D** d'une zone tracée à la souris : bâtiments et calques affichés, comme l'export DXF, en traits et textes ;
- **bâtiments en volumes** (Morphs) à leur hauteur médiane, posés sur le sol relevé par l'Apur ; en option, le surcroît jusqu'à la hauteur maximale ;
- **terrain** (relief de Paris-graphie, au pas de 10 m) en une dalle modelée ;
- **coupe AA'** : depuis la fenêtre Coupe, bouton « ArchiCAD », la coupe est créée dans une nouvelle feuille de travail.

Tout est posé dans le calque ArchiCAD. Rien n'est géoréférencé : on choisit l'origine (0,0) du projet, au centre de la zone ou en cliquant un point de la carte, et le 0 du projet en m NGF (proposé : le sol à l'origine, arrondi au mètre).

## Installer

1. **Add-on Tapir** pour ArchiCAD 25 à 28 : <https://github.com/ENZYME-APD/tapir-archicad-automation> (Options > Gestionnaire d'Add-On).
2. **Python 3** : <https://www.python.org/downloads/> (sur Windows, cocher « Add python.exe to PATH »). Le script n'utilise que la bibliothèque standard ; le Python fourni avec macOS convient.
3. Télécharger ce dossier `archicad/`.

## Lancer

ArchiCAD ouvert sur un projet, puis au choix :

- depuis la **palette Tapir** d'ArchiCAD, en ajoutant ce dossier aux scripts, puis `paris_graphie_archicad.py` ;
- **Mac** : double-cliquer `Paris-graphie ArchiCAD.command` (la première fois : clic droit > Ouvrir) ;
- **Windows** : double-cliquer `Paris-graphie ArchiCAD.bat`.

Paris-graphie s'ouvre dans le navigateur, à l'adresse http://127.0.0.1:19790, avec un bandeau « Mode ArchiCAD » et le nom du projet. Le script sert de relais entre la page et ArchiCAD : laissez sa fenêtre ouverte pendant le travail.

Pour le plan : bouton Export (flèche vers le bas) > ArchiCAD, tracer la zone, régler l'origine, le 0 et les éléments, puis « Envoyer à ArchiCAD ». Pour la coupe : tracer la coupe comme d'habitude, puis « ArchiCAD » dans sa fenêtre.

## Limites

Volumes simplifiés (emprise extrudée, toit plat), hauteurs de l'Apur, terrain au pas de 10 m : un contexte d'esquisse, pas un relevé. Données : Apur (ODbL), Ville de Paris, IGN (Licence Ouverte), Base Adresse Nationale (Licence Ouverte).

Bouchaud Architectes · contact : h.bokobza@bouchaudarchitectes.com
