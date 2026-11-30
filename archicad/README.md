# Paris-graphie pour ArchiCAD

Pose dans le projet ArchiCAD ouvert le contexte urbain d'une adresse parisienne, à partir des mêmes données ouvertes que [Paris-graphie](https://paris-graphie.bouchaudarchitectes.com/) :

- **bâtiments voisins** (emprises de l'Apur) en volumes (Morphs) à leur hauteur médiane, posés sur l'altitude du sol relevée par l'Apur ; en option, le surcroît jusqu'à la hauteur maximale sur un calque à part ;
- **terrain** (RGE ALTI de l'IGN) en une dalle modelée ;
- **coupe AA'** : collez le lien d'une coupe Paris-graphie (bouton « Lien » de la fenêtre Coupe) et la coupe est recréée comme coupe ArchiCAD, au même endroit, avec la même profondeur. Les coupes d'ArchiCAD restant liées au modèle, elles se cotent et se mettent à jour comme d'habitude.

Chaque famille est sur son calque (« Paris-graphie - Bâti… », « Paris-graphie - Terrain IGN »), facile à masquer ou à supprimer.

## Installer

1. **Add-on Tapir** pour ArchiCAD 25 à 28 : <https://github.com/ENZYME-APD/tapir-archicad-automation> (Options > Gestionnaire d'Add-On).
2. **Python 3** : <https://www.python.org/downloads/> (sur Windows, cocher « Add python.exe to PATH »). Rien d'autre à installer : le script n'utilise que la bibliothèque standard (le Python fourni avec macOS convient aussi).
3. Télécharger ce dossier `archicad/`.

## Lancer

ArchiCAD ouvert sur un projet, puis au choix :

- **Mac** : double-cliquer `Paris-graphie ArchiCAD.command` (la première fois : clic droit > Ouvrir) ;
- **Windows** : double-cliquer `Paris-graphie ArchiCAD.bat` ;
- ou depuis la palette Python ou la palette Tapir d'ArchiCAD, en ajoutant ce dossier ;
- ou en ligne de commande : `python3 paris_graphie_archicad.py "65 bis rue La Fayette" 100`.

Une page s'ouvre dans votre navigateur (le programme tourne sur votre ordinateur, rien ne part ailleurs qu'aux services de données ouvertes) : elle demande l'adresse (ou un lien Paris-graphie), le rayon (50 à 300 m) et ce qu'il faut importer. Laissez la fenêtre du Terminal ouverte pendant l'import, puis fermez-la.

## Coordonnées

- Plan : Lambert 93 ramené à une origine locale (le point visé, arrondi au mètre), rappelée à la fin de l'import pour recaler d'autres fichiers.
- Altitudes : NGF IGN69. Le 0 du projet vaut par défaut le sol au point visé, arrondi au mètre ; on peut le fixer (par exemple au 0 NGF d'un relevé de géomètre).

## Limites

Volumes simplifiés (emprise extrudée, toit plat), hauteurs de l'Apur, terrain au pas de 4 m ou plus : un contexte d'esquisse, pas un relevé. Données : Apur (ODbL), IGN (Licence Ouverte), Base Adresse Nationale (Licence Ouverte).

Bouchaud Architectes · contact : h.bokobza@bouchaudarchitectes.com
