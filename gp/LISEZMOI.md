# Grand Paris : extension de Paris-graphie à la Métropole

Paris-graphie couvre la Métropole du Grand Paris (130 communes) par trois cartes, en ligne depuis le 2 décembre 2026 : `/92/`, `/93/`, `/94/`.

Deux endroits :
- **ce dossier du dépôt (`gp/`)** : le découpage des cartes et les contours des communes (`index/`), les scripts de téléchargement et d'assemblage (`scripts/`), les règles de hauteur transcrites (`regles/`) ;
- **un dossier de travail hors du dépôt** (sur le serveur de l'agence : `Grand-Paris/`), désigné par la variable `PG_GP` : les sources brutes (`sources/`, 3,7 Go), le site assemblé pour essai (`site/`), les journaux. À côté de lui, `PLU-Grand-Paris/` garde les documents d'urbanisme téléchargés (8,4 Go).

**Chaque lundi, le robot (`.github/workflows/maj.yml`) met à jour les trois cartes** à partir de leur version en ligne : adresses (BAN), autorisations d'urbanisme (Sitadel), projets de l'agence, accès pour les IA, et selon leur échéance ventes (DVF), Sirene, propriétaires, réseaux de chaleur, bâti cadastral. Il télécharge lui-même ces sources (`scripts/sources.py <dossier> hebdo sirene pm`). Les étapes de fond (bâti Apur, relief, zonage, usages, BDNB, cadastre, transports, végétation, trottoirs, règles de hauteur) se recalculent à la demande, quand une source change : soit par le robot (onglet Actions, « Mise à jour des données », mode `cartes-fond` : il télécharge toutes les sources et lit le zonage sur le Géoportail de l'urbanisme), soit ici à la main, c'est l'objet de la suite. Sans `manifeste.json` dans le dossier de travail, le zonage est lu en ligne (`plu_wfs` dans `pipeline/step_gp.py`) : le résultat est le même qu'avec les documents téléchargés (1 bâtiment d'écart sur 291 458 pour la carte 92, le 3 décembre 2026).

## Le site publié

Le site garde sa structure : Paris reste à la racine et chaque carte du Grand Paris occupe un sous-dossier. Une carte a exactement le même format de données que Paris : `data.json`, `arr_XX.json`, `ov_*.json`, `base.json`, `addr.json`, `labels.json`, `mnt.json`, etc. La même page sert partout.

```
site/
  index.html, data.json, arr_00..20.json, ov_*.json …   Paris (20 arrondissements)
  gp.json                                               cartes, contours, routage des adresses
  92/  index.html, data.json, arr_00..37.json, ov_*.json …   Hauts-de-Seine + Argenteuil
  93/  …                                                Seine-Saint-Denis (39 communes)
  94/  …                                                Val-de-Marne + 6 communes de l'Essonne
  92/api/, 93/api/, 94/api/                             accès IA de chaque carte (voies.json, lots/<commune>-<n>.json : voies regroupées par paquets de 500 ko)
  api/, llms.txt                                        accès IA de Paris ; llms.txt décrit les 4 cartes
  manifest.json                                         inventaire (récupération par la chaîne hebdomadaire)
```

Dans une carte, « arr » désigne la commune : `arr_01.json` correspond à la première commune de `index/cartes.json`, et `arr_00.json` regroupe les bâtiments hors commune.

L'en-tête de `data.json` porte en plus :
- `carte` et `nom_carte` ;
- `unites` (noms des communes) et `insee` ;
- `ov` (calques produits) ;
- sa propre origine de coordonnées `lon0`/`lat0`, chaque carte devant tenir dans le codage 16 bits.

### Ce que la page fait en plus

Tout est dans `static/src/03b-territoire.js` :

- **Cartes voisines.** Plus de minimap : la page dessine autour de la carte ouverte le contour et le nom des trois autres (`gp.json`, clé `contours`, union des communes simplifiée à 12 m). Un clic à l'intérieur ouvre la carte. Code : `gpNav`, `drawGp`, `gpAt` dans `static/src/03b-territoire.js`.
- **Recherche d'adresse.** La base locale (`addr.json`) passe en premier, avec une entrée par voie et par commune. Une adresse absente est cherchée dans le géocodeur IGN :
  - `gp.json` en déduit la carte, par le code INSEE (ou d'arrondissement), sinon par le code postal ;
  - un résultat situé dans une autre carte propose un lien `../93/?b=lon,lat`, qui ouvre directement le bâtiment.
- **Couches propres à Paris.** Elles sont retirées des menus sur les cartes :
  - critères : CVP, plafond et marge PLU bioclimatique, risques du sous-sol, fouilles, BDCOM, dossiers récents, et tout critère sans aucune donnée ;
  - calques : tout calque absent de `ov`.
- **Fiche.** Les liens propres à Paris (Archives de Paris, Commission du Vieux Paris, Vergue, Vasserot, PLU bioclimatique) disparaissent ; le Géoportail de l'urbanisme renvoie au PLU ou PLUi de la commune, et les sources affichées sont celles de la carte (Sitadel, GPU, Apur petite couronne).
- **Analyse d'une liste d'adresses.** Une même liste peut mêler Paris et le Grand Paris : chaque adresse est géocodée, puis lue sur sa carte (localement pour la carte ouverte, par l'API de l'autre carte sinon). Le tableau porte les colonnes « Carte » et « Commune ».
- **Prix au m².** Une seule échelle pour les 4 cartes (de moins de 4 000 € à plus de 15 000 €), pour comparer Paris et la petite couronne.
- **Libellés adaptés.** « Commune » remplace « Arrondissement ». Les zones PLU passent en U/AU/A/N, et les sources affichées deviennent Sitadel et GPU.

## La chaîne

- `PG_CARTE=92|93|94` choisit le territoire (`pipeline/territoire.py`). Par défaut, `75` reproduit la chaîne de Paris à l'identique.
- `pipeline/step_gp.py` remplace les étapes sans équivalent hors Paris :
  - bâti : emprise bâtie Apur petite couronne, complétée, dans les 7 communes du 91 et du 95, par le bâti du cadastre que l'Apur n'a pas (un bâtiment du cadastre déjà dans l'emprise Apur est écarté, sinon il compterait deux fois) ;
  - relief : grille `mnt.json` de 10 m tirée du RGE ALTI de l'IGN, figée dans `gp/relief/` (`gp/scripts/relief.py`, à relancer si l'étendue d'une carte change), et altitude du sol de chaque bâtiment lue dans cette grille ;
  - urbanisme : Sitadel ;
  - zonage : GPU ;
  - patrimoine : Apur ;
  - typologie : Apur, qui date aussi les bâtiments sans année ;
  - fond de plan `base.json` : plans d'eau Apur et communes.
- Les autres étapes lisent `sources/` au lieu de télécharger les fichiers de Paris :
  - BAN ;
  - cadastre ;
  - DVF ;
  - BDNB ;
  - Sirene ;
  - propriétaires ;
  - OSM.
- Les sources nationales (IDFM, FCU, Atout France, Basilic, projets Bouchaud) sont filtrées sur la carte.
- Pas de voirie, d'îlots de fraîcheur ni de filets sur les cartes.
- Paris garde son comportement. Une mise à jour de Paris (GitHub Actions) reprend telles quelles les cartes `92/ 93/ 94/` et `gp.json` du site en ligne, avec la page du jour (`step_site.grand_paris`). Le robot remplace ensuite chaque carte par sa version recalculée de la semaine, quand le calcul a réussi.

## Produire et assembler

Depuis le dépôt, avec l'environnement Python de la chaîne (`pip install -r requirements.txt rasterio`), `G` désignant le dossier de travail :

```
export G=/chemin/vers/Grand-Paris PG_GP=/chemin/vers/Grand-Paris
python -I gp/scripts/geo.py           # contours, index, minimap, routage → gp/index/ (à ne relancer que si le découpage change)
python -I gp/scripts/sources.py $G    # téléchargements (reprend là où il s'est arrêté ; journal dans sources/journal.txt)
python -I gp/scripts/manifeste.py $G  # inventaire des sources et documents d'urbanisme par carte → $G/manifeste.json

PG_CARTE=92 python pipeline/run.py full --out $G/site/92 > $G/journaux/92.log 2>&1
PG_CARTE=93 python pipeline/run.py full --out $G/site/93 > $G/journaux/93.log 2>&1
PG_CARTE=94 python pipeline/run.py full --out $G/site/94 > $G/journaux/94.log 2>&1
B=https://paris-graphie.bouchaudarchitectes.com/
python pipeline/step_api.py $G/site/92 ${B}92/    # accès IA de chaque carte (une trentaine de minutes chacune)
python pipeline/step_api.py $G/site/93 ${B}93/
python pipeline/step_api.py $G/site/94 ${B}94/

python -I gp/scripts/site.py recuperer   # site en ligne → $G/paris_publie/
python -I gp/scripts/site.py assembler   # gp.json, Paris (page du jour), pages des cartes, manifest.json → $G/site/
```

Pour tester en local, servir `$G/site/` (par exemple `python3 -m http.server 8765 --directory $G/site`) puis ouvrir `http://127.0.0.1:8765/` et `/93/`.

**Publier un recalcul de fond.** Le site se publie par le robot, pas à la main (un envoi manuel et une exécution du robot s'écrasent l'un l'autre). Après un recalcul de fond, la carte est envoyée une fois avec `npx wrangler pages deploy $G/site --project-name paris-graphie --branch main`, un jour sans exécution du robot (pas le lundi matin), après le contrôle `python pipeline/smoke.py $G/site`. Le lundi suivant, le robot repart de cette version. L'API, elle, se déploie toute seule à chaque modification de `api-worker/` sur `main`.

### Limites de Cloudflare (plan gratuit)

- **Pages : 20 000 fichiers par site au plus.** C'est pourquoi l'API des cartes regroupe les voies par paquets (`api/lots/`) au lieu d'un fichier par voie : le site compte environ 6 800 fichiers au lieu de 33 700. `step_api.py` regroupe tout seul pour une carte ; `step_api.py lots site/92 …` refait le regroupement sans recalcul. Aucun fichier ne doit dépasser 25 Mo.
- **Worker de l'API : 100 000 requêtes par jour, 50 appels sortants et 10 ms de calcul par requête.** Au-delà, l'API renvoie une erreur jusqu'au lendemain ; rien n'est facturé sans abonnement payant. Les listes sont limitées à 10 adresses par appel pour rester sous les 50 appels sortants.
- Les fichiers statiques du site (Pages) sont servis sans limite de trafic.

## Dossiers

| Dossier | Contenu |
|---|---|
| `gp/index/` (dépôt) | `communes.geojson` (149 unités), `cartes.json`, `minimap.geojson` / `.svg`, `routage.json` / `.js` |
| `sources/92 93 94 91 95/` | BAN, cadastre (parcelles, bâti), DVF, BDNB, Sitadel (logements, locaux), locaux des personnes morales |
| `sources/apur/` | emprise bâtie petite couronne, typologie hors Paris, patrimoine (immeubles, périmètres), plans d'eau |
| `sources/commun/` | Sirene (Métropole hors Paris), OSM (métro, tunnels, stations fermées, lieux de culte) |
| `site/` | site assemblé, prêt à publier |
| `paris_publie/` | copie du site de Paris en ligne, pour l'assemblage |
| `journaux/` | journaux des calculs par carte |
| `gp/scripts/` (dépôt) | `geo.py`, `sources.py`, `manifeste.py`, `site.py`, `apercu.py` (aperçu PNG) |
| `gp/regles/` (dépôt) | règles de hauteur transcrites (`regles_*_zones.json`), copie de celles de `PLU-Grand-Paris/` |

Pour le 91 et le 95, les fichiers bruts couvrent tout le département. La chaîne les filtre sur les codes INSEE de la carte.

## Découpage : 4 cartes

| Carte | Contenu | Communes |
|---|---|---|
| 75 | Paris, 20 arrondissements | 20 |
| 92 | Hauts-de-Seine + Argenteuil (95018) | 37 |
| 93 | Seine-Saint-Denis | 39 |
| 94 | Val-de-Marne + 6 communes de l'Essonne (Athis-Mons, Juvisy-sur-Orge, Morangis, Paray-Vieille-Poste, Savigny-sur-Orge, Viry-Châtillon) | 53 |

Pour changer ce découpage :
1. modifier `CARTES` dans `gp/scripts/geo.py` ;
2. relancer `geo.py`, `manifeste.py`, la chaîne et `site.py`.

## Limites connues

- **Autorisations d'urbanisme.** Sitadel est rattaché aux bâtiments par l'adresse BAN, puis par la parcelle cadastrale : 80 à 84 % des dossiers sont placés.
- **Couches absentes hors de Paris :**
  - CVP ;
  - PLU bioclimatique chiffré (plafonds, filets) ;
  - registre détaillé des autorisations ;
  - BDCOM ;
  - îlots de fraîcheur ;
  - meublés et Airbnb ;
  - archéologie ;
  - voirie ;
  - atlas historique.
- **Gabarits sur rue.** Seul le GPSO est relevé (`../PLU-Grand-Paris/200057974_PLUi_20251202/regles_hauteur/`). Il n'est pas encore branché dans la page.
- **Outil Coupe (LiDAR HD).** Il interroge l'IGN en direct et fonctionne partout. Le catalogue des dalles n'est plus publié en WFS.
- **Accès IA.** L'API, `llms.txt` et le serveur MCP couvrent les 4 cartes. Les outils MCP gardent leurs noms (`immeuble_paris`, `immeubles_paris`) pour ne pas casser les connecteurs existants.
- **Autorisations d'urbanisme hors Paris.** Sitadel ne donne que les autorisations ayant créé des logements ou des locaux, sans le détail des déclarations préalables.

## Végétation et règles de hauteur (3 décembre 2026)

- **Végétation.** `PG_CARTE=92 python pipeline/step_gp.py veg $G/site/92` écrit `ov_veg.json` (raster Apur 2021 lu par carrés de 8 km, mis en cache dans `sources/apur/vegetation_2021/` ; même recette qu'à Paris : grille de 2 m, taches de 12 m² au moins, 6 classes). Poids : 12 Mo (92), 15 Mo (93), 18 Mo (94), sous la limite de 25 Mio par fichier de Cloudflare Pages. L'étape `veg` fait la même chose dans la chaîne complète.
- **Veille des PLU.** `gp/plu_suivis.json` liste le document d'urbanisme sur lequel chaque territoire est construit (nom et identifiant du Géoportail de l'urbanisme). La tâche quotidienne « Veille des PLU » (`gp/scripts/veille_plu.py`) ouvre un ticket GitHub, donc un courriel, dès que le document en vigueur n'est plus celui de la liste. Après avoir repris un document (téléchargement, relecture des règles), mettre à jour sa ligne dans la liste et fermer le ticket.
- **Règles de hauteur.** `PLU-Grand-Paris/<document>/regles_hauteur/build_regles.py` transcrit le règlement écrit et écrit `regles_*_zones.json` (secteurs du zonage et leur règle), à copier dans `gp/regles/` pour que le dépôt en garde la version publiée. `PG_CARTE=92 python pipeline/step_gp.py regh $G/site/92` en tire `ov_regh.json`, que l'outil Coupe lit hors Paris (`static/src/13-coupe.js`, `ruleAt`). Fait : Vallée Sud Grand Paris (11 communes). **Principe (consigne du 03/12/2026) : la coupe ne trace que des règles exactes ; ne rien inventer.** Une règle dont la valeur dépend d'un cas que la coupe ne sait pas situer (bande le long d'une voie, limite de zone, largeur de voie, type de toiture, filets, plan masse) ou dont la valeur est supposée (règle d'un secteur parent, lecture incertaine) porte le champ `nt` (la raison) et n'a aucune valeur chiffrée : la coupe en cite le texte et renvoie à la page du règlement. Un périmètre du plan sans hauteur en mètres est exporté avec `nt` lui aussi, pour que la règle générale du secteur ne soit pas tracée à l'intérieur. Mieux vaut une couverture incomplète qu'une règle approchée. Le champ `url` donne l'adresse du règlement écrit sur le Géoportail de l'urbanisme (`writingMaterials` de `fiche_document.json`) ; la coupe y ajoute `#page=`. `regh_fichier` la convertit en adresse par territoire (`/api/document/download-by-partition/DU_<siren ou insee>/file/<fichier>`, fonction `url_reglement`) : l'identifiant de l'adresse d'origine change à chaque republication du document, même sous le même nom, et l'ancienne adresse finit en 404 (GPSO, décembre 2026). Après toute modification d'un fichier de `gp/regles/`, augmenter `version` de l'étape `regh` dans `pipeline/run.py` : le calque est alors refait à la mise à jour hebdomadaire suivante. Le champ `plan` du fichier nomme le plan qui porte les périmètres de hauteur (à défaut : « règlement graphique »). Fait aussi (relu le 03/12/2026) : Grand Paris Seine Ouest (8 communes, `regles_gpso_zones.json` écrit par `PLU-Grand-Paris/200057974_PLUi_20261021/regles_hauteur/export_zones.py` à partir de la transcription `regles_gpso.json`) ; repris le 18/12/2026 sur la mise à jour n° 4 (document 200057974_PLUi_20261021, règlement écrit et prescriptions inchangés, nouvelle adresse du règlement): plafond, hauteur de façade, cote NGF et prospect d'Issy-les-Moulineaux par secteur et par commune, périmètres de hauteur chiffrés du plan 4.2 ; les filets de hauteur de Boulogne-Billancourt et d'Issy, les couronnements et les bandes de profondeur sont dits dans le texte de la règle mais pas tracés dans la coupe. En cours (à relire, 03/12/2026) : Plaine Commune (8 communes, `regles_plainecommune_zones.json`, écrit par `PLU-Grand-Paris/200057867_PLUi_20251216/regles_hauteur/build_regles.py`) : les douze zones générales sont transcrites (1 191 secteurs sur 1 297) ; sont tracés les plafonds uniformes (UA, UC, UG, UMh, UMDm, UVP, N…) et les périmètres de hauteur plafond chiffrés en mètres du plan de zonage détaillé ; ne sont pas tracées, et renvoient à la page du règlement, les règles qui changent avec la bande de constructibilité ou la largeur de la voie (UMGP, UMD, UMT, UM, UH), le gabarit H = 3L/2 de la zone UE, la bande de 15 m le long de la zone UH, les parcelles longées par une « hauteur à l'alignement » ou portant une « émergence », et les zones de projet UP, dont le règlement (pages 391 à 1251) reste à transcrire. À relire (22/12/2026) : Grand Paris Sud Est Avenir (16 communes, `regles_gpsea_zones.json`, écrit par `PLU-Grand-Paris/200058006_PLUi_20261023/regles_hauteur/build_regles.py`) : zonage à six indices, le sixième donne la hauteur (fiches « Hauteur maximale des constructions » de la pièce 5.2, page du PDF = page imprimée + 320) ; 974 secteurs sur 974 rattachés, 551 tracés (plafonds de base sans majoration ; plafond au faîtage quand l'acrotère a une autre limite, dite dans le texte ; bandes découpées le long de la zone UH et des zones UH et N, PPRI à Alfortville), 346 en renvoi au règlement (bandes depuis l'alignement, destination, taille de l'unité foncière, faîtage non chiffré, gabarit d'îlot d'Alfortville, plans masse, Chennevières-sur-Marne où la hauteur se mesure à l'égout des toits en pente) ; hauteurs spécifiques du plan exportées sans valeur, tant que leur emprise n'est pas confrontée au plan.
- **Trottoirs.** `PG_CARTE=92 python pipeline/step_gp.py trot $G/site/92` écrit `ov_trot.json`, affiché par défaut comme à Paris. Estimation, faute de plan de voirie hors Paris : espace hors parcelles cadastrales (Etalab), moins la chaussée (tronçons de route de la BD TOPO, élargis de leur demi-largeur de chaussée, mis en cache dans `sources/ign/bdtopo_routes_<carte>.json.gz`), moins l'eau, jusqu'à 10 m du bord de chaussée. Poids : 1,4 Mo (92), 1,5 Mo (93), 1,7 Mo (94). Pas de terre-pleins.
