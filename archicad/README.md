# Paris-graphie pour ArchiCAD

Importe dans le projet ArchiCAD ouvert ce que l'on voit sur [Paris-graphie](https://paris-graphie.bouchaudarchitectes.com/), avec la même carte et les mêmes calques :

- **plan 2D** d'une zone tracée à la souris : emprises bâties et trottoirs (avec terre-pleins) en hachures pleines, parcelles et bâti cadastral (cadastre DGFiP, diffusé par l'IGN) et calques affichés, en traits et textes, dans la **feuille de travail choisie** dans la fenêtre d'import (« Plan 2D dans » : nouvelle feuille, une feuille existante du projet, ou le plan d'étage) ;
- **bâtiments en dalles** (une dalle par emprise, de l'épaisseur de la hauteur médiane), posées sur le sol relevé par l'Apur ; en option, une seconde dalle pour le surcroît jusqu'à la hauteur maximale ;
- **nuage de points LiDAR HD** (IGN) de la zone, case « Nuage de points LiDAR HD » : préparé en tâche de fond, avec une barre de progression dans la page, puis placé tout seul à l'origine du projet (étage 0), sans fenêtre : un objet GDL « PG LiDAR HD … » lit le fichier de points rangé dans la bibliothèque incorporée du projet (dossier Paris-graphie) et dessine chaque point, sur le calque « PG - Nuage de points LiDAR ». Dans la page, sous la case : les **familles de points** à importer (sol, végétation basse, moyenne, haute, bâti, eau, autre) et les **couleurs** : celles de l'**orthophoto IGN** sous chaque point (par défaut ; le LiDAR HD de l'IGN n'a pas de couleurs à Paris, et les façades prennent la couleur vue d'avion, toits ou trottoirs) ou une couleur par famille. Les couleurs sont définies dans l'objet lui-même, sans surface du projet. Paramètres de l'objet : taille des points, couleurs de l'orthophoto ou par famille, une case par famille pour l'afficher ou la masquer sans réimporter, points en plan. Au-delà de 1,5 million de points, la densité est réduite ;
- **arbres en 3D** (case « Arbres en 3D ») : un objet GDL « PG Arbre v1 » par arbre de la Ville de Paris (tronc et houppier, hauteur relevée, houppier estimé d'après la circonférence du tronc, essence en paramètre), posé sur le sol, calque « PG - Arbres 3D » ;
- **feux de signalisation en 3D** (case « Feux de signalisation en 3D ») : un objet GDL « PG Feu tricolore v1 » par mât (Ville de Paris, signalisation tricolore : phare, répétiteur, caisson piéton d'après les feux relevés), posé sur le trottoir et tourné vers la chaussée la plus proche ; les feux véhicules sont tournés de 90° (face aux véhicules, mât à leur droite) : orientation estimée, réglable dans l'objet (paramètre « Rotation des feux véhicules » et angle de l'objet). Calque « PG - Feux de signalisation 3D » ;
- **passages piétons** et **places de stationnement sur voie** (Ville de Paris ; cases dans la page) en hachures du plan 2D, calques « PG - Passages piétons » et « PG - Stationnement - <régime> » (payant mixte, rotatif, livraison, GIG-GIC, vélos, deux-roues motorisés, recharge, véhicules partagés, autocars, gratuit, autres), mêmes couleurs que les calques de la carte. Le stationnement est un repérage (relevé de la Ville non exhaustif)
- **gabarits-enveloppes sur voie** du PLU bioclimatique (UG.3.2.4), case « Gabarits sur rue » : un profil complexe « PG - Gabarit … » par gabarit distinct (voie sans filet : H = 1,25 × P, 28 m au plus, quart de cercle r = 0,25 × P de 3 à 7 m ; filet de couleur : hauteur selon la couleur, couronnement selon le trait), posé en mur à profil le long de chaque limite de voie, sur la surface de nivellement estimée (sol de la carte à la limite de voie, arrondi au mètre NGF supérieur, comme la coupe), sur 18 m de profondeur, calque « PG - Gabarits sur rue », surface bleue translucide. Les profils sont de vrais attributs (Gestionnaire de profils, pipette), rangés dans le dossier « Paris-graphie » et utilisables pour murs, poutres et poteaux. Pas de gabarit en zones UV, N et PSMV (sauf filet). Estimation sans valeur réglementaire ;
- **terrain** (relief de Paris-graphie, au pas de 10 m) en **maillage** ArchiCAD (Mesh) plein ;
- **trottoirs et terre-pleins** (plan de voirie de la Ville de Paris) en maillages posés sur le terrain, bordure à 15 cm ;
- **coupes de la fiche** (case « Coupes de la fiche ») : pour le bâtiment qui contient l'origine choisie, une coupe ArchiCAD par façade sur rue (jusqu'à trois), tracée comme dans la fiche PDF : perpendiculaire à la façade, de 12 m au-delà de la limite de parcelle d'en face à 5 m au-delà du fond de la parcelle, profondeur 20 m (« PG - Coupe AA′ (façade …) »). L'ancien import de la coupe de Paris-graphie est retiré ;
- **végétation en 2D** : canopée (hauteur de la végétation, Apur 2021, comme le calque de la carte) en hachures par classe, et arbres de la Ville de Paris en cercles (houppier estimé d'après la circonférence du tronc), calques « PG - Végétation - … ».

Les objets GDL (nuage, arbres, feux) définissent leurs matières dans leur script : rien à ajouter au projet, et ils restent en couleur même en maquette blanche.

Chaque élément importé a son calque (« PG - Emprises bâties - … », « PG - Parcelles », « PG - Bâti 3D (hauteur médiane) », « PG - Terrain »…), rangé dans le dossier de calques **Paris-graphie** (ArchiCAD 26 et plus ; en 25 les calques restent à la racine). Tout le 3D est posé sur l'**étage 0**, à sa hauteur réelle par décalage en Z, avec la surface **PG - Maquette blanche** (créée dans le projet au premier import). Tout ce qui est importé reçoit le statut de rénovation **Existant**. Si une ancienne version de Tapir refuse les dalles ou le maillage du terrain, ils sont créés en Morphs comme avant.

Rien n'est géoréférencé : on choisit l'origine (0,0) du projet, au centre de la zone ou en cliquant un point de la carte, et le 0 du projet en m NGF (proposé : le sol à l'origine, arrondi au mètre).

## Installer

1. **Tapir** : lancer l'installateur ([Mac](https://github.com/ENZYME-APD/tapir-archicad-automation/releases/latest/download/TapirInstaller_Mac.zip), [Windows](https://github.com/ENZYME-APD/tapir-archicad-automation/releases/latest/download/TapirInstaller_Win.exe)), ArchiCAD fermé. Un menu Tapir apparaît dans ArchiCAD.
2. Placer ce dossier `Paris-graphie ArchiCAD` dans Documents.
3. Dans ArchiCAD : Tapir > Tapir Palette > Add, et choisir `paris_graphie_archicad.py`. Au premier lancement, la palette propose d'installer uv : accepter. uv installe Python et les bibliothèques du nuage de points (laspy, lazrs, Pillow pour l'orthophoto) (déclarées en tête du script) ; rien d'autre à installer.

## Lancer

ArchiCAD ouvert sur un projet, puis au choix :

- depuis la **palette Tapir** d'ArchiCAD, en ajoutant ce dossier aux scripts, puis `paris_graphie_archicad.py` ;
- **Mac** : double-cliquer `Paris-graphie ArchiCAD.command` (la première fois : clic droit > Ouvrir) ;
- **Windows** : double-cliquer `Paris-graphie ArchiCAD.bat`.

Paris-graphie s'ouvre dans le navigateur, à l'adresse http://127.0.0.1:19790, avec un bandeau « Mode ArchiCAD » et le nom du projet. Le script sert de relais entre la page et ArchiCAD : laissez sa fenêtre ouverte pendant le travail.

Pour le plan : bouton Export (flèche vers le bas) > ArchiCAD, tracer la zone, régler l'origine, le 0 et les éléments, puis « Envoyer à ArchiCAD ». 

## Limites

Volumes simplifiés (emprise extrudée, toit plat), hauteurs de l'Apur, terrain au pas de 10 m : un contexte d'esquisse, pas un relevé. Données : Apur (ODbL), Ville de Paris (dont PLU bioclimatique : zonage et filets), IGN dont le cadastre Parcellaire Express et l'altimétrie RGE ALTI (Licence Ouverte), Ville de Paris (plan de voirie, ODbL), Base Adresse Nationale (Licence Ouverte).

Bouchaud Architectes · contact : h.bokobza@bouchaudarchitectes.com
