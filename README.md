# Paris-graphie

<img src="static/logo-paris-graphie.svg" alt="Logo Paris-graphie : un îlot du 6e arrondissement coupé par un trait de coupe" width="120">

**Paris-graphie est un outil conçu, développé et édité par [Bouchaud Architectes](https://www.bouchaudarchitectes.com/), agence d'architecture parisienne, dans le cadre de son pôle de recherche Hors-Piste.**

- Carte : https://paris-graphie.bouchaudarchitectes.com/
- Présentation du projet : https://www.bouchaudarchitectes.com/hors-piste/paris-graphie
- API : https://paris-graphie-api.hub-bokobza.workers.dev/ (documentation à la racine)
- Serveur MCP pour assistants IA : https://paris-graphie-api.hub-bokobza.workers.dev/mcp
- Notice pour les IA : https://paris-graphie.bouchaudarchitectes.com/llms.txt

**Contact** pour toute anomalie, réclamation, demande de correction ou question : [h.bokobza@bouchaudarchitectes.com](mailto:h.bokobza@bouchaudarchitectes.com)

## Ce que fait Paris-graphie

Une carte des immeubles de Paris intra-muros, construite uniquement à partir de données ouvertes : âge, hauteur, niveaux, surface de plancher estimée, usages, DPE, patrimoine, PLU, autorisations d'urbanisme et délais d'obtention, occupants (comptages Sirene), propriétaires personnes morales, suspicion de vacance des bureaux, desserte en transports, atlas historique. Chaque immeuble a une fiche exportable en PDF, et une liste d'adresses s'analyse et s'exporte en Excel.

## Démarche

L'idée a commencé à prendre forme en 2018. Pour qui travaille sur des immeubles existants, la première question est toujours la même : de quand date ce bâtiment, que peut-on y faire, qu'est-ce qui le protège, qui le possède. Les réponses existaient, mais éparpillées entre quatre ou cinq sites, dans des formats différents, rarement rattachées à la même adresse.

Ce qui a changé, c'est l'ouverture des données publiques. La Ville de Paris a ouvert sa plateforme Paris Data en janvier 2011, avec une API pour exploiter les jeux de données. L'Apur, l'atelier parisien d'urbanisme, a engagé sa démarche d'open data en 2014 et ouvert sa plateforme opendata.apur.org en 2016. Depuis, l'emprise bâtie, la datation du bâti, le patrimoine protégé, le PLU, les autorisations d'urbanisme, la base nationale des bâtiments, les diagnostics énergétiques ou le répertoire Sirene sont accessibles à tous, sous licence ouverte.

Chaque jeu de données répond à sa propre question. Croisés à l'échelle du bâtiment, ils permettent d'en poser que personne ne pouvait traiter simplement avant : où se trouvent les immeubles anciens non protégés qui ne sont pas au plafond de hauteur du PLU, quels bureaux montrent des signes de vacance, quels quartiers concentrent les surélévations accordées. Aucune donnée n'est produite par Paris-graphie. Tout ce que l'outil montre vient du rapprochement de sources ouvertes, et la mise en évidence tient à ce rapprochement.

Paris-graphie a d'abord été un outil interne de Bouchaud Architectes, développé dans le cadre de son pôle de recherche Hors-Piste. L'agence l'a rendu public parce qu'il sert au-delà de ses propres études. Il reste en évolution, et les retours sont bienvenus.

## Pour les IA et les développeurs

- **Carte** : https://paris-graphie.bouchaudarchitectes.com/ (application JavaScript, non lisible par un robot sans exécution du code)
- **API** : https://paris-graphie-api.hub-bokobza.workers.dev/ (JSON, sans clé, documentation à la racine)
- **Serveur MCP** : https://paris-graphie-api.hub-bokobza.workers.dev/mcp (transport HTTP, outils `immeuble_paris`, `immeubles_paris`, `sources_paris_graphie`)
- **Notice pour les IA** : https://paris-graphie.bouchaudarchitectes.com/llms.txt
- **Sources et dates d'extraction** : `/sources` sur l'API, ou « Sources et licences » dans la carte

Exemple :

    GET https://paris-graphie-api.hub-bokobza.workers.dev/adresse?q=40 rue Laffitte

La réponse contient le bâtiment (`adresse`, `batiment`, `carte`), un objet `indicateurs` (hauteur, niveaux, emprise, surface de plancher estimée, DPE, matériau des murs, protection patrimoniale, zone et plafond de hauteur du PLU, dossiers d'urbanisme, établissements actifs, suspicion de vacance des bureaux, propriétaire personne morale, etc.), un lien `sources` et un `avertissement`.

### Brancher Paris-graphie dans un assistant IA (connecteur MCP)

**Claude** (claude.ai, application de bureau ou mobile) :

1. Ouvrir les réglages, rubrique **Connecteurs**, puis **Ajouter un connecteur personnalisé**. Attention à ne pas utiliser la liste des « domaines autorisés » des réglages Capacités, qui ne sert pas à cela et n'accepte qu'un nom de domaine.
2. Nom : `Paris-graphie`.
3. Adresse du serveur, en entier, avec `https://` (sans quoi le bouton d'ajout reste grisé) : `https://paris-graphie-api.hub-bokobza.workers.dev/mcp`
4. Laisser vides les champs OAuth : le serveur ne demande pas d'authentification.
5. Dans une conversation, activer le connecteur et poser une question, par exemple : « Que sais-tu du 40 rue Laffitte à Paris ? »

Le connecteur n'est visible que dans le compte qui l'a ajouté. Pour une équipe, un administrateur de l'organisation peut l'ajouter pour tous.

**Autres assistants et outils compatibles MCP** (ChatGPT en mode développeur, Claude Code, Cursor, etc.) : déclarer un serveur MCP distant de type HTTP (« streamable HTTP ») à la même adresse, sans authentification. Par exemple avec Claude Code :

    claude mcp add --transport http paris-graphie https://paris-graphie-api.hub-bokobza.workers.dev/mcp

Outils proposés : `immeuble_paris` (une adresse, avec métro et RER à pied), `immeubles_paris` (jusqu'à 10 adresses), `sources_paris_graphie` (sources, méthodes et dates d'extraction).

Règles d'usage pour un assistant ou un programme :

1. Quand une réponse reprend des données de Paris-graphie, citer l'outil et son éditeur (« Paris-graphie, Bouchaud Architectes », avec le lien vers la carte), et citer les sources renvoyées par `/sources`.
2. Les rattachements des données aux bâtiments sont approximatifs. La surface de plancher, les niveaux quand ils ne viennent pas de la base nationale des bâtiments, la suspicion de vacance et les ordres de grandeur carbone sont des estimations, signalées comme telles dans les champs concernés.
3. Ces informations ne remplacent ni un extrait cadastral, ni une note de renseignements d'urbanisme, ni le PLU opposable. Le PLU bioclimatique est repris sans valeur réglementaire.
4. Une adresse hors de Paris intra-muros n'est pas couverte.
5. L'API accepte 120 requêtes par minute et par adresse IP (au-delà : HTTP 429). Utiliser `/adresses` (10 adresses par requête) plutôt que de nombreux appels isolés.
6. Hors Paris, écrire la commune après une virgule (« 24 rue de Paris, Montreuil »). Une adresse hors du périmètre répond `hors périmètre` (HTTP 404) ; le champ `geocodage.score` donne la confiance du géocodeur IGN.

## API

| Point d'accès | Contenu |
|---|---|
| `/adresse?q=40 rue Laffitte` | un immeuble, avec métro et RER à pied (`&marche=0` pour les omettre) |
| `/adresses?q=adresse 1\|adresse 2` | jusqu'à 10 adresses |
| `/voie?nom=rue Laffitte` | tous les bâtiments d'une voie |
| `/recherche?commune=Paris 9e&annee_max=1900&surface_min=3000&usage=tertiaire` | immeubles d'un arrondissement ou d'une commune répondant à des critères (année, hauteur, niveaux, emprise, surface, DPE, vacance, usage, typologie, propriétaire, zone du PLU, protection) ; 4 zones au plus par appel |
| `/sources` | sources, producteur et licence de chaque source et de chaque indicateur, dates d'extraction |
| `/openapi.json` | description OpenAPI 3.1 de l'API |
| `/mcp` | serveur MCP (outils `immeuble_paris`, `immeubles_paris`, `voie_paris_graphie`, `recherche_paris_graphie`, `sources_paris_graphie`) |

Les mêmes points d'accès existent sous `/v1/` (`/v1/adresse?q=…`) : adresse figée, à préférer dans un programme.

Export complet, une ligne par bâtiment (CSV compressé, mêmes colonnes que les fichiers par voie) : `https://paris-graphie.bouchaudarchitectes.com/api/immeubles.csv.gz` pour Paris, `/92/api/immeubles.csv.gz`, `/93/…`, `/94/…` pour le Grand Paris.

Chaque réponse porte `indicateurs` (les libellés de la carte, souvent en classes) et `valeurs` (les mêmes grandeurs en nombres, à clés stables : `annee_construction`, `hauteur_maximale_m`, `niveaux`, `emprise_au_sol_m2`, `surface_plancher_min_m2`…). L'API répond à l'échelle de la parcelle, comme la carte : `parcelle` donne la référence cadastrale, la contenance, l'emprise bâtie, la surface de plancher et la liste de tous les bâtiments de la parcelle ; `indicateurs` et `valeurs` décrivent le bâtiment situé à l'adresse.

L'API lit les fichiers publiés chaque semaine par le robot (dossier `api/` du site). Son code est dans `api-worker/` ; il est déployé par le robot `.github/workflows/api.yml` à chaque modification de ce dossier.

## Données et sources

Les données proviennent de jeux de données ouverts (Apur, Ville de Paris, IGN, BAN, Insee Sirene, DGFiP, CSTB BDNB, ADEME, ministère de la Culture, IDFM, OpenStreetMap, Michel Huard pour l'atlas historique, etc.), chacun sous sa propre licence (ODbL ou Licence Ouverte selon le producteur). La liste complète, avec les dates d'extraction, est dans la carte (« Sources et licences ») et sur `/sources`. Les rattachements des données aux bâtiments sont approximatifs ; certaines valeurs (surface de plancher, suspicion de vacance) sont des estimations. Ils ne remplacent ni un extrait cadastral, ni une note de renseignements d'urbanisme.

## Méthodes de calcul

Les indicateurs suivants sont calculés par Paris-graphie (ils figurent aussi dans la carte, rubrique « Méthodes de calcul », et sur `/sources` de l'API). Ce sont des ordres de grandeur, à vérifier.

<!-- méthodes : généré depuis static/methodes.json par python pipeline/methodes.py -->
- **Rattachement des adresses et des données aux bâtiments.** Chaque adresse de la Base Adresse Nationale est rattachée au bâtiment Apur qui contient son point, ou au plus proche dans un rayon de quelques mètres. Pour Sirene, un établissement dont le numéro est absent de la BAN est rattaché au numéro voisin du même côté de la voie (±2 ou ±4). Les données publiées par adresse (autorisations d'urbanisme, Sirene, DPE) suivent ce rattachement ; les données par parcelle (propriétaires) passent par la parcelle cadastrale de l'adresse. Un bâtiment peut ainsi recevoir les données d'un voisin, ou en manquer.
- **Nombre de niveaux.** Nombre de niveaux des fichiers fonciers (CSTB, BDNB) quand il est cohérent avec la hauteur (au plus 5,5 m par niveau) ; sinon, hauteur médiane Apur divisée par 3 m, arrondie.
- **Surface de plancher estimée.** Emprise au sol du bâtiment (polygone Apur) multipliée par le nombre de niveaux, puis réduite de 20 à 40 % pour tenir compte des murs, des circulations, des vides et des locaux non comptés. Le résultat est donné en fourchette ; les calculs qui ont besoin d'une valeur unique prennent le milieu (moins 30 %). Ce n'est pas une surface de plancher au sens du code de l'urbanisme.
- **Carbone d'une reconstruction à neuf.** Surface de plancher estimée (milieu de fourchette) multipliée par 650 kg CO₂e par m², ordre de grandeur d'un bâtiment neuf. Sert à comparer, pas à évaluer un projet.
- **Marge sous le plafond du PLU.** Plafond de hauteur du PLU bioclimatique moins la hauteur maximale Apur du bâtiment. Indicatif : ne tient compte ni des gabarits-enveloppes, ni des règles de prospect, ni des protections.
- **Délai d'obtention des autorisations.** Pour les permis de construire, déclarations préalables et permis de démolir accordés : date de décision moins date de dépôt, en jours. La médiane parisienne est calculée sur les dossiers déposés depuis 5 ans. Les dossiers refusés, retirés ou en cours sont exclus.
- **Surface créée cumulée.** Somme des surfaces créées lues dans le descriptif des autorisations accordées (Ville de Paris). Lecture automatique du texte, donc indicative.
- **Transformation de bureaux en logements.** Permis de construire des 6 dernières années dont le descriptif mentionne le passage de bureaux à de l'habitation ou du logement (lecture automatique du texte).
- **Interdiction de louer (loi Climat et résilience).** D'après l'étiquette DPE du logement représentatif (ADEME, via la BDNB) : G interdit à la location depuis 2025, F à partir de 2028, E à partir de 2034. Un immeuble contient des logements d'étiquettes différentes : à vérifier logement par logement.
- **Effectif salarié estimé.** Somme, pour les établissements actifs rattachés au bâtiment (Insee Sirene), du milieu de leur tranche d'effectif (par exemple 35 pour « 20 à 49 salariés »). Les établissements sans tranche renseignée ne comptent pas.
- **Taux d'occupation apparent des bureaux.** Effectif salarié estimé multiplié par 20 m² de surface de plancher par salarié, divisé par la surface de bureaux estimée (surface de plancher, milieu de fourchette, moins 65 m² par logement). Calculé seulement si l'effectif est connu pour au moins la moitié des établissements de l'immeuble. Limites : tranches d'effectif larges, effectifs déclarés au siège mais travaillant ailleurs, prestataires non comptés, télétravail, surface elle-même estimée. À lire comme un ordre de grandeur.
- **Suspicion de vacance des bureaux (note sur 5).** Concerne les immeubles tertiaires (Apur ou CSTB) sans logement ni équipement, de 3 niveaux et plus, ainsi que les immeubles mixtes à dominante de bureaux (au moins 40 % de la surface une fois retirés 65 m² par logement, fiabilité abaissée d'un point), hors lieux culturels, lieux de culte, hôtels, propriétaires publics (y compris établissements publics industriels et commerciaux), monuments historiques, gares ferroviaires et bâtiments de plus de 12 000 m² d'emprise (grands équipements). Note 5 : neuf ou restructuré récemment (construit depuis 2018, réhabilité depuis 2021 ou permis depuis 2020) sans établissement actif ; si la livraison date de moins d'un an, fiabilité 2 car Sirene enregistre les emménagements avec plusieurs mois de retard. Note 4 : aucun établissement actif et des fermetures depuis 2024, ou occupation apparente inférieure à 25 %. Note 3 : aucun établissement déclaré, ou plus de la moitié des établissements fermés depuis 2024, ou occupation apparente de 25 à 50 %. Note 2 : départs notables. Notes 0 à 1 : occupation apparente. Plus de 100 établissements : adresse de domiciliation, non significatif. La fiabilité (sur 5) baisse quand l'information est indirecte (aucune trace d'occupant, petit nombre d'établissements) et monte quand l'effectif est bien connu. Indice de repérage, à vérifier sur place.
- **Propriétaire principal.** Parmi les personnes morales propriétaires des locaux de la ou des parcelles du bâtiment (DGFiP, situation au 1er janvier), celle qui détient le plus de locaux, en écartant le syndicat des copropriétaires s'il y a d'autres propriétaires. Les particuliers ne figurent pas dans ce fichier. Le type (public, bailleur social, société civile, société commerciale…) vient du groupe et de la forme juridique déclarés.
- **Distance à pied au métro et au RER.** Itinéraire piéton calculé par le service de l'IGN (Géoplateforme) depuis le centre du bâtiment jusqu'aux quatre stations de métro ou de RER les plus proches à vol d'oiseau (IDFM) ; on garde les trois plus courtes. Temps à 4,5 km/h. Si le service ne répond pas : distance à vol d'oiseau multipliée par 1,3, signalée comme estimation.
- **Projets Bouchaud Architectes.** Projets publiés sur bouchaudarchitectes.com, localisés à partir de leur titre ou de leur adresse (Base Adresse Nationale) ; les appartements sont placés sur la rue. Livré depuis plus de 3 ans, livré récemment ou en cours selon l'année de livraison indiquée.
- **Statistiques par quartier (mini-carte).** Chaque bâtiment est rattaché au quartier administratif (80 quartiers, Ville de Paris) qui contient son centre. La statistique est calculée sur les bâtiments du quartier : part de surface, part d'immeubles, médiane ou total selon le critère (le titre de la mini-carte le précise). Les couleurs vont du 5e au 95e centile des quartiers ; un quartier gris n'a pas assez de données (par exemple moins de 20 000 m² de bureaux pour la vacance). Elle n'est proposée que pour les critères où un agrégat par quartier a un sens.
- **Mutations et prix au m² (DVF).** Demandes de valeurs foncières de la DGFiP, géolocalisées par Etalab (millésime « latest » de files.data.gouv.fr, cinq années glissantes environ, Paris). Chaque mutation est rattachée au bâtiment par son adresse (Base Adresse Nationale), sinon par le point géolocalisé (dans le bâtiment ou à moins de 20 m). Nombre de mutations : toutes natures (vente, adjudication, échange…). Prix médian au m² des logements : ventes simples (6 lignes au plus) rattachées par l'adresse, comprenant au moins un appartement ou une maison ; prix total divisé par la surface Carrez des lots, ou à défaut la surface réelle bâtie, des seuls logements (9 m² au moins), valeurs hors de 1 500 à 45 000 €/m² écartées ; le prix inclut caves, parkings et dépendances vendus avec le logement. DVF ne contient aucun nom ; conformément aux conditions de réutilisation, les données ne doivent pas servir à réidentifier des personnes et ne sont pas proposées à l'indexation par les moteurs de recherche.
- **Repères de marché (Immostat).** Immostat, le groupement des quatre grands conseils en immobilier d'entreprise, ne publie pas ses données en open data. Les chiffres affichés sous la mini-carte de la vacance sont ceux que les conseils publient dans leurs communiqués trimestriels, recopiés à la main avec leur source et leur date. Ils portent sur l'offre commercialisée en surface utile, ce qui diffère de notre estimation (bureaux sans occupant, en surface de plancher).
- **Coupe.** Ligne AA′ tracée sur la carte. Terrain : profil altimétrique RGE ALTI de l'IGN le long de la ligne, en NGF IGN69, ou en NVP (NGF − 0,33 m) si la case NVP est cochée ; à défaut, interpolation des points de nivellement et des courbes de niveau. Bâtiments : intersections avec les emprises Apur, hauteur médiane (plein) et maximale (pointillé), posés au point bas du terrain. Arbres : jeu « Les arbres » de la Ville de Paris lu en direct derrière le plan de coupe (hauteur relevée, ou 3 m + 0,08 × circonférence en cm ; diamètre du tronc déduit de la circonférence ; port schématique selon le genre : fastigié, conique, parasol, pleureur, étalé ou ovoïde) ; arbres privés déduits de la canopée Apur 2021 (16 m ou 7 m). Voies : intervalles de la ligne hors des parcelles cadastrales ; largeur mesurée perpendiculairement aux limites (longueur coupée × sinus de l'angle entre la coupe et la limite, moyenne des deux rives). Surface de nivellement d'îlot estimée : cote du trottoir prise sur le terrain IGN à chaque limite de voie, interpolée entre les deux rives de l'îlot et arrondie au mètre NGF supérieur (le PLU utilise tout le périmètre de l'îlot). Gabarits-enveloppes du PLU bioclimatique (UG.3.2.4) attachés sur cette surface : voie sans filet, H = 1,25 × P (28 m au plus) puis quart de cercle r = 0,25 × P (3 à 7 m) ; filet de couleur, H selon la couleur (kaki 7 m à bleu marine 25 m, marron = façade existante) et couronnement selon le trait ; sur 18 m de profondeur, longueurs divisées par le sinus de l'angle de coupe. Plafond des hauteurs (18 à 37 m) au-dessus de la surface de nivellement, 15 m au-delà de la bande de 18 m, hauteur maximale constructible (NGF). Pas de gabarit en zones UV, N et PSMV. Points et courbes de niveau projetés. Échelle verticale égale à l'échelle horizontale. Export SVG et DXF par calques (X : distance depuis A, Y : altitude NGF ou NVP). Estimation sans valeur réglementaire. Nuage de points LiDAR HD de l'IGN : dalles trouvées par le catalogue de la Géoplateforme, seuls les blocs du format COPC qui recoupent la zone visible sont téléchargés (requêtes partielles) et décompressés dans le navigateur ; points classés (sol, végétation, bâtiment, eau, pont, sursol) projetés sur la coupe, altitudes IGN69 (NGF), ou converties en NVP si la case est cochée, points virtuels et artefacts écartés. Au-delà de 1,5 million de points, le niveau de détail est réduit. Plan de repérage sous la coupe, à la même échelle horizontale : la ligne AA′ est ramenée à l'horizontale par rotation et une flèche indique le nord ; parcelles, bâtiments (coupés en foncé), arbres publics et noms de rues. Profondeur visible réglable de 10 cm à 150 m derrière le plan de coupe, dans le sens de vue (à gauche du trait AA′) : elle s'applique au LiDAR, aux arbres, aux cotes et aux courbes, et aux exports SVG et DXF ; rien n'est montré entre l'observateur et le plan. Opacité du LiDAR : 100 % à moins de 25 cm du plan, puis de 50 % jusqu'à presque rien à la profondeur choisie. Fiche PDF d'un bâtiment : une coupe par façade sur rue (jusqu'à trois), tracée automatiquement. Les façades sur rue sont les bords de l'emprise Apur qui donnent sur un espace hors parcelle cadastrale, regroupés par orientation. Chaque coupe est perpendiculaire à la façade, part de 12 m au-delà de la limite de parcelle d'en face et va jusqu'à 5 m au-delà du fond de la parcelle du bâtiment ; calques et profondeur visible repris des réglages de la fenêtre Coupe. Eau (schématique) : emprises des voies d'eau du plan de voirie de la Ville de Paris coupées par la ligne ; niveau = médiane du profil RGE ALTI de l'IGN sur le plan d'eau (surface de l'eau au moment du relevé, pas une crue) ; fond non connu, figuré par un dégradé. PPRI (masqué par défaut) : zones réglementaires du Plan de prévention du risque d'inondation de Paris (2007, crue de référence de janvier 1910), d'après la couche « Secteurs de risque - Inondations » du PLU bioclimatique, en bande colorée au pied de la coupe ; les cotes des plus hautes eaux connues (PHEC) figurent casier par casier sur les cartes de zonage du PPRI et ne sont pas publiées en données ouvertes, elles ne sont pas tracées. Profil du bâti (LiDAR, hachuré) : pour chaque tranche de 50 cm le long de la coupe, point « bâtiment » le plus haut du LiDAR HD entre le plan et 1,5 m derrière (ou la profondeur choisie si elle est moindre), lissé sur trois tranches ; les tranches à moins de 2 m au-dessus du terrain sont écartées ; la surface entre ce profil et le terrain est hachurée. Débords : à chaque bout du profil, une bande d'au plus 1,5 m dont le point le plus haut est au moins 1,5 m sous le bâti voisin est lue comme un balcon, un auvent ou une corniche basse, et tracée comme une dalle fine de 25 cm sans hachure jusqu'au sol (le LiDAR aéroporté voit le dessus du débord, pas ce qui est dessous). Sous le terrain : point le plus bas par tranche de 50 cm, toutes classes sauf bruit et eau, entre le plan et 3 m derrière (ou la profondeur choisie si elle est moindre), s'il est à plus de 60 cm sous le terrain IGN ; lissé sur trois tranches et tracé en tireté, raccordé au terrain à ses extrémités (cour anglaise, rampe, niveau bas ouvert). Réseaux souterrains (schématiques, masquables) : profondeurs SUPPOSÉES, sans relevé, comptées sous le terrain IGN ; ce sont des ordres de grandeur qui ne remplacent pas une DT-DICT. Réseaux de chaleur et de froid : traversées des tracés de France Chaleur Urbaine, canalisations figurées entre 1 et 2 m. Métro et RER : voies en tunnel d'OpenStreetMap ; lignes historiques à faible profondeur sous la rue (tunnel de 7,1 m de large figuré de 2,5 à 8,5 m), ligne 14 plus profonde (10 à 19 m, la couverture au-dessus de sa voûte étant de l'ordre de 9 à 10 m à Olympiades), RER construit en profondeur (12 à 22 m) ; largeur divisée par le sinus de l'angle de coupe. Égouts : position calculée, non relevée. La Ville de Paris ne publie pas le plan des égouts ; le réseau étant visitable et suivant les rues, une galerie de 1,4 m est placée par calcul au milieu de chaque voie coupée de 4 m de large ou plus (deux, aux quarts de la largeur, au-delà de 24 m), entre 1,5 et 4 m de profondeur ; ces dimensions et profondeurs sont des hypothèses, sans source.
- **Potentiel de surélévation (fiche PDF).** Pour chaque coupe sur rue de la fiche PDF : point le plus haut du bâtiment sur l'emprise coupée (faîtage), lu dans les points classés « bâtiment » du LiDAR HD de l'IGN entre le plan de coupe et 1,5 m derrière, ou à défaut la hauteur maximale Apur ; comparé à l'enveloppe du PLU bioclimatique au même endroit, c'est-à-dire la plus basse des contraintes calculées par l'outil Coupe (gabarit-enveloppe sur voie, plafond des hauteurs, hauteur maximale constructible), prise à son point le plus favorable sur l'emprise. La marge est exprimée en mètres et en niveaux de 3 m. Indicatif, sans valeur réglementaire : ne tient compte ni des prospects sur cour, ni des règles de volumétrie, ni de la structure. Si l'immeuble est protégé (monument historique, immeuble protégé, protection du PLU, périmètre de protection), la fiche le signale en tête.
- **Secteur du marché des bureaux (fiche PDF).** Pôle de marché attribué selon l'arrondissement, d'après le découpage usuel des études de marché de bureaux : Paris Centre Ouest (1er, 2e, 8e, 9e, 16e, 17e), Paris 3-4-10-11, Paris 5-6-7, Paris 12-13, Paris 14-15, Paris 18-19-20. Quartier central des affaires (QCA) : centre du bâtiment situé dans le périmètre « Quartiers d'affaires internationaux » du SDRIF-E (Institut Paris Region), lui-même tracé d'après le QCA de l'Apur (2007, sans valeur légale) ; ce tracé étant généralisé, un bâtiment à moins de 90 m du périmètre est dit « en limite du QCA ». Triangle d'or : appellation d'usage, sans périmètre officiel ; Paris-graphie retient le triangle formé par l'avenue Montaigne, l'avenue George-V et les Champs-Élysées, élargi de 35 m.
- **Réseaux de chaleur et de froid (calques).** Tracés publiés chaque mois par France Chaleur Urbaine (service public de l'État), qui les recueille auprès des collectivités et des exploitants, découpés à l'emprise de Paris avec une marge de 300 m. Le réseau de chaleur parisien est identifié par son numéro national (7501C), le réseau de froid Fraîcheur de Paris par le sien (7503F) ; les autres tracés sont des réseaux locaux ou de communes voisines. Le taux d'énergies renouvelables et de récupération et le contenu CO2 affichés au survol sont ceux de l'enquête annuelle des réseaux (Fedene, Amorce). Le périmètre de raccordement obligatoire est le périmètre de développement prioritaire du réseau classé : un bâtiment neuf ou faisant l'objet d'une rénovation importante de son installation de chauffage (plus de 30 kW) doit en principe s'y raccorder, sauf dérogation. Les tracés sont schématiques : ils ne donnent ni la profondeur ni la position exacte des canalisations et ne remplacent pas une DT-DICT. La concession de la CPCU s'achève le 31 décembre 2026 ; le réseau est exploité ensuite par Énergies du Grand Paris (Ville de Paris, Banque des Territoires, Dalkia, Eiffage, RATP Solutions Ville).
<!-- fin des méthodes -->

## Mise à jour automatique

Le robot GitHub Actions (`.github/workflows/maj.yml`) recalcule le site et le publie sur Cloudflare Pages (`paris-graphie.bouchaudarchitectes.com`). Le robot `.github/workflows/api.yml` déploie l'API (`api-worker/`) à chaque modification de son code.

- **Chaque lundi** : autorisations d'urbanisme, dossiers récents et Commission du Vieux Paris (Ville de Paris), adresses (BAN), projets de l'agence, accès pour les IA. Sirene chaque mois, propriétaires tous les 90 jours.
- **Chaque lundi aussi, les trois cartes du Grand Paris** (`/92/`, `/93/`, `/94/`) : adresses, autorisations d'urbanisme (Sitadel), projets de l'agence, accès pour les IA, et selon leur échéance ventes (DVF), Sirene, propriétaires, réseaux de chaleur, bâti cadastral. Une carte en échec garde sa version en ligne. Les étapes de fond du Grand Paris (bâti Apur, zonage des PLU et PLUi, BDNB, végétation) se calculent sur le poste de l'agence, où sont les documents d'urbanisme : voir [gp/LISEZMOI.md](gp/LISEZMOI.md).
- **Chaque trimestre** (3 janvier, avril, juillet, octobre) : reconstruction complète de Paris.
- **À chaque modification de l'interface** (`static/`) : nouvelle page seulement, sur les données déjà publiées (quelques secondes).
- **À la demande** : onglet *Actions* > *Mise à jour des données* > *Run workflow*, puis choisir `weekly`, `full` ou `site`.

Les étapes sont déclarées dans un registre (`STEPS` dans `pipeline/run.py`) : pour chacune, sa fréquence, ses sorties (flux par bâtiment, fichiers de calques), ses dépendances et un numéro de version. Augmenter la version d'une étape la fait recalculer une fois à la prochaine exécution. Si une étape secondaire échoue, ses sorties sont reprises du site précédent ; si une étape essentielle (bâtiments, adresses, urbanisme, PLU, BDNB) échoue ou renvoie un résultat anormal, le calcul s'arrête avant publication. Avant chaque publication, le site assemblé est ouvert dans un navigateur sans écran (ordinateur et téléphone : chargement, recherche d'adresse, fiche) ; à la moindre erreur, rien n'est publié et le site reste dans son état précédent.

Pour ajouter un jeu de données : écrire un module `pipeline/step_xxx.py` (une fonction `run(st)` qui écrit ses flux et ses calques dans l'état), puis une ligne `Step(...)` dans le registre.

## Journal des modifications

Les changements visibles pour les utilisateurs de la carte et de l'API sont consignés dans [CHANGELOG.md](CHANGELOG.md).

## Contenu du dépôt

- `pipeline/` : les scripts (un module `step_*.py` par famille de données, `run.py` pour le registre des étapes, `engine.py` pour leur exécution, `smoke.py` pour le contrôle avant publication).
- `static/` : la page (`page.html`, feuille de style et code dans `src/`, un fichier par domaine : socle, géométrie, critères, légende et panneau, WebGL, libellés, héliodon, interactions, fiche, calques superposés, exports, PDF vectoriel, coupe, DXF, recherche, fiche PDF, analyse et API, tutoriel ; assemblés dans l'ordre des noms par `pipeline/step_site.py`), méthodologie `methodes.json`, atlas historique calé, relief, fonds.
- `tests/` : batterie de tests de bout en bout (`python tests/batterie.py <copie du site>`), lancée par le robot `.github/workflows/tests.yml` sur chaque demande de fusion.
- Tests unitaires sans réseau : `node tests/calculs.mjs` (niveaux, surface de plancher, occupation, vacance des bureaux, marge sous le plafond du PLU) et `python tests/calculs.py` (encodage des flux de `data.json`).
- Le JavaScript de la page est réduit par [esbuild](https://esbuild.github.io/) à la construction quand il est installé (le robot l'installe) ; sans lui, la page est publiée telle quelle. `PG_MIN=0` désactive la réduction.
- `api-worker/` : l'API (Cloudflare Worker), sa configuration (`wrangler.toml`) et ses tests (`node api-worker/test.mjs`).
- `gp/` : le Grand Paris (découpage des cartes et contours des communes dans `index/`, scripts de téléchargement et d'assemblage dans `scripts/`, règles de hauteur transcrites dans `regles/`).
- `archicad/` et `revit/` : les scripts d'import du contexte dans ArchiCAD et dans Revit (ce dernier en version 0.1, pas encore essayé dans Revit). En cas d'erreur, contactez h.bokobza@bouchaudarchitectes.com.
- `pipeline/export_sig.py` : le GeoPackage par carte pour QGIS, déposé chaque semaine dans les [versions du dépôt](https://github.com/hubbokobza-lab/paris-graphie/releases) (nommées par année et semaine, ex. `2026-S49`), avec l'export CSV complet.
- Lint : `ruff` (erreurs réelles seulement) et `node --check`, lancés par `tests.yml`.
- [EXPLOITATION.md](EXPLOITATION.md) : que faire quand le robot échoue, comment revenir à une version précédente.

## Audience

La page compte ses visites avec Cloudflare Web Analytics : sans cookie, sans identifiant, sans suivi d'un site à l'autre. Seuls les chargements de page sont comptés ; les fiches ouvertes et les recherches faites ensuite ne sont pas transmises.

## Droits

Bibliothèques tierces publiées avec le site : [copc.js](https://github.com/connormanning/copc.js) (licence MIT) et [laz-perf](https://github.com/hobuinc/laz-perf) (licence Apache 2.0), pour lire le LiDAR HD dans l'outil Coupe.

© 2026 Bouchaud Architectes. Tous droits réservés sur le code, la conception et la mise en forme de Paris-graphie. Les données restent la propriété de leurs producteurs et sont réutilisées selon leurs licences respectives. Pour toute demande de réutilisation : h.bokobza@bouchaudarchitectes.com
