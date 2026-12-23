# Journal des modifications

Les changements de Paris-graphie visibles par un utilisateur de la carte ou de l'API : calques, indicateurs, points d'accès, sources, corrections. Une entrée par jour de mise en ligne, la plus récente en premier.

Les mises à jour automatiques des données (chaque semaine, mois ou trimestre) ne figurent pas ici. La date d'extraction de chaque source est publiée sur [`/sources`](https://paris-graphie-api.hub-bokobza.workers.dev/sources).

Pour signaler une anomalie : h.bokobza@bouchaudarchitectes.com

## 2026-12-22

### Ajouté
- **Import dans Blender.** Un add-on (dossier `blender/`, Blender 4.2 et plus) importe le contexte bâti autour d'une adresse de Paris ou du Grand Paris : bâtiments extrudés à la hauteur médiane, parcelles et terrain de l'IGN. Chaque bâtiment porte ses indicateurs, avec leur source. Tout est en mètres, dans un repère local dont l'origine Lambert 93 est gardée dans la scène.

### Corrigé
- **Altitude du sol hors de Paris (92, 93, 94).** Environ 3 % des bâtiments étaient placés à plus de 10 m de leur vraie altitude, à cause de valeurs aberrantes dans la source, et le terrain autour d'eux était déformé. Le sol vient désormais du RGE ALTI de l'IGN. Les ombres de l'héliodon et l'export vers ArchiCAD en profitent à partir de la mise à jour des données qui suit.

### Modifié
- **Tutoriel proposé aux nouveaux arrivants.** À la première visite, « Prendre l'outil en main (2 minutes) » est le bouton principal de l'accueil. Une invitation s'affiche aussi sous la recherche, y compris quand on arrive par un lien direct vers une adresse ; elle disparaît dès que le tutoriel est ouvert ou l'invitation fermée. Le tutoriel reste accessible en pied de panneau.

## 2026-12-21

### Ajouté
- **Fiche : datation Mérimée à côté de l'année de l'Apur.** Pour les édifices protégés ou labellisés, la date de construction que donne la notice du ministère de la Culture (années, siècles, campagnes secondaires) s'affiche sous le titre de la fiche et dans la section Bâtiment, avec le lien vers la notice, même quand celle-ci ne nomme pas d'architecte. L'année de l'Apur n'est pas remplacée. Un écart de plus de 25 ans entre les deux est signalé.

### Corrigé
- **Fiche : « autres réalisations dans Wikidata » disparues à Paris le 21 décembre au matin.** Wikidata avait coupé une réponse et l'étape avait publié une liste vide. Les demandes sont plus petites, et ce que Wikidata ne rend pas est désormais repris de la dernière version publiée, puis redemandé au passage suivant.

### Modifié
- **« Demandez-nous une étude » : lien direct vers la page réhabilitation du nouveau site de l'agence.** Le bouton passait encore par l'ancienne adresse, redirigée depuis la migration.
- **Fiche : « vers 1900 » au lieu de « en 1900 ».** Jusqu'en 1930, les années rondes de l'Apur sont surtout des arrondis : la fiche écrit « vers ». Les données et l'API ne changent pas.

## 2026-12-19

### Modifié
- **Calque « Projets Bouchaud » : lu sur le nouveau site de l'agence.** Depuis la migration de bouchaudarchitectes.com, la liste des projets vient de l'adresse `/api/projets.json` du site (titre, programme, livraison, adresse publique, image de couverture) ; les liens ouvrent les nouvelles fiches `/projets/…`. Les appartements de clients particuliers ne sont plus placés sur la carte, même au niveau de la rue. Si le site ne répond pas, le calque de la semaine précédente est conservé.

### Ajouté
- **Fiche : architectes et auteurs des édifices.** Section Patrimoine, rubrique « Architectes et auteurs » : les architectes que donne Wikidata (propriété P84, environ 900 édifices rattachés à Paris), et les auteurs des notices Mérimée (monuments historiques) et du label Architecture contemporaine remarquable, avec leur rôle tel que la notice l'écrit (environ 820 notices à Paris). Pour chaque architecte, ses autres réalisations selon la même source ; celles qui sont sur la carte s'ouvrent d'un clic. Les sources ne sont pas fusionnées entre elles. Les éléments Wikidata démolis ou mal localisés ne sont pas rattachés. Rien n'est affiché quand aucune source ne nomme l'architecte. Fichier `archi.json`, mis à jour tous les 30 jours.

## 2026-12-16

### Modifié
- **Fiche HTML et connecteur : plus aucune conversion proposée dans un site de grand magasin.** La règle du PLU de Paris (art. UG.1.4.2, 2° : la part du commerce de détail et de la restauration ne peut pas diminuer) ne jouait que si l'immeuble était classé en commerce. Or les données d'usage classent par exemple les Galeries Lafayette en bureaux, et le solveur y proposait des logements. Le solveur écarte maintenant toute conversion en logements ou en bureaux dans ces sites, quel que soit l'usage lu. Quand cet usage n'est pas le commerce, la fiche précise qu'elle ne connaît pas la part du commerce et que la conversion est écartée par prudence. Une conversion réglée à la main reste chiffrée, avec l'alerte.

## 2026-12-15

### Ajouté
- **Fiche HTML, connecteur et carte : les prescriptions du PLU de Paris sur les destinations.** La chaîne de calcul rattache à chaque immeuble de la zone UG les prescriptions graphiques du PLU bioclimatique qui portent sur les destinations (open data de la Ville) : voies à protection du commerce et de l'artisanat, sites de protection des grands magasins, des activités productives urbaines, des incubateurs et de l'économie sociale et solidaire, secteurs de maisons et villas, secteur de Montmartre, secteur de développement de l'habitation, secteurs d'encadrement du commerce de gros et des hébergements touristiques, zones de mixité sociale, emplacements réservés pour logements, secteurs où la sous-section UG.1.4.1 ne s'applique pas. Le panneau de l'immeuble les affiche à la ligne « Destinations » de la section Urbanisme. Dans le tableau de bord de la fiche, le solveur ne propose plus un chemin que le règlement interdit : bureaux en secteur de maisons et villas (art. UG.1.1.2), conversion d'un grand magasin (art. UG.1.4.2, 2°), conversion complète d'un immeuble en site de protection d'activités (art. UG.1.4.3 à UG.1.4.5) ; sur une voie à protection du commerce, les conversions d'un immeuble de commerce gardent le rez-de-chaussée commercial (art. UG.1.4.2, 1°). Un programme réglé à la main qui y contrevient reste chiffré, porte l'alerte et sort du solveur. Ce que le règlement impose sous condition de surface ou de travaux est signalé par une alerte, sans exclusion : part de logement social ou en bail réel solidaire dès 500 m² d'habitation créés ou restructurés (art. UG.1.5.1 : 35 %, 50 % ou 30 % selon la zone), obligations d'un emplacement réservé pour logements (art. UG.1.5.2), plus de 10 % d'habitation au-delà de 4 500 m² d'activité restructurée dans le secteur de développement de l'habitation (art. UG.1.4.1, 3°), rez-de-chaussée commercial en construction neuve ou restructuration lourde sur une voie protégée. Dans les secteurs non soumis à UG.1.4.1, la protection de l'habitation ne s'applique pas et la conversion en bureaux reste proposée. Les loyers et le taux de rendement interne ne comptent pas la part de logement social : l'alerte le dit. Ces règles prennent effet au prochain recalcul complet de la carte de Paris ; d'ici là, seule la protection de l'habitation s'applique. Les données de la Ville sont publiées « pour information et sans valeur réglementaire » : chaque alerte renvoie au règlement.

### Corrigé
- **Chaîne de calcul : le recalcul complet de Paris s'arrêtait à la première étape.** L'Apur a retiré de sa couche des emprises bâties le champ `c_ens_moy` ; la chaîne le demandait encore sans s'en servir, et le service refusait toute la requête (« 0 / 128 210 bâtiments »). Le champ n'est plus demandé.
- **Chaîne de calcul : patrimoine protégé lu quelle que soit la casse des champs.** L'Apur renvoie désormais en minuscules les noms de champs de ses couches des immeubles protégés et des périmètres de protection (`c_imp_niv2` au lieu de `C_IMP_NIV2`) ; l'étape du PLU de Paris s'arrêtait dessus. Les noms sont lus en majuscules, comme le faisait déjà l'étape du Grand Paris.
- **Fiche HTML, solveur du tableau de bord : plus de conversion de logements en bureaux à Paris.** Le PLU bioclimatique interdit de réduire la surface d'habitation d'un terrain en zone UG (art. UG.1.4.1, 2° « Protection de l'habitation » : « la SPH finale doit être supérieure ou égale à la SPH initiale » ; rez-de-chaussée dans la bande de constructibilité principale et sous-sols non comptés). Pour un immeuble parisien qui compte des logements, le solveur ne propose donc plus le chemin « Conversion en bureaux », qui sortait souvent premier en rentabilité. Si vous réglez vous-même un programme qui réduit l'habitation des étages, il reste chiffré, mais il porte une alerte avec le lien vers le règlement et le solveur l'écarte. La section « Programme » rappelle la règle. Rien ne change pour un immeuble de bureaux (la conversion en logements reste proposée) ni hors de Paris, où les règlements ne sont pas relus sur ce point. Le connecteur (`/bilan`, outil `bilan_paris_graphie`) suit la même règle.

## 2026-12-14

### Ajouté
- **Anglais partout.** Le bouton EN / FR est aussi dans la fiche complète et dans les mentions légales, et le choix fait sur la carte les suit. Sont maintenant traduits : la fiche complète (scénarios, bilan, chiffrage, planning, obligations, sécurité incendie, estimation thermique) et son impression en PDF, le tutoriel, l'outil de coupe et de mesure, la recherche par critères, la comparaison, l'héliodon, les PDF de la carte, les étiquettes dessinées sur la carte, les messages d'alerte et les mentions légales. Un texte composé (chemin d'un scénario, liste, suite de phrases) est traduit morceau par morceau ; les dates gardent un seul gabarit quel que soit le mois. Restent en français : les données propres à un immeuble (adresses, descriptions de permis, propriétaires), les noms de sources et de textes réglementaires, le format des nombres (« 29,2 m ») et les fichiers DXF. Dictionnaires : `static/en.json` (carte) et `static/en-fiche.json` (fiche).
- **Interface en anglais.** Un bouton EN / FR, dans l'en-tête du panneau et sur l'écran d'accueil, affiche la carte en anglais : calques, légendes, panneau de l'immeuble, synthèses, analyse d'une liste d'adresses, sources et méthodes de calcul. Le choix est gardé pour les visites suivantes ; `?lang=en` l'impose. Restent en français : les données propres à chaque immeuble (descriptions de permis, noms de propriétaires), les noms de sources et de règlements, la fiche complète, les PDF et les mentions légales.
- **Référencement.** Descriptions, données structurées et texte lu sans JavaScript complétés avec la fiche complète (scénarios de travaux, bilan de l'opération, chiffrage, planning, estimation thermique), l'API et le serveur MCP, et un résumé en anglais ; la notice pour les IA (`llms.txt`) décrit `/bilan`, les outils `fiche_paris_graphie` et `bilan_paris_graphie`, la fiche complète et les langues.
- **Connecteur (serveur MCP) et API : bilan calculé, outil `bilan_paris_graphie` et point d'accès `/bilan`.** À partir d'une adresse et d'un prix d'achat, le connecteur rend le bilan de chaque scénario de travaux (coût de l'opération, couches échues à remplacer, rendement net, taux de rendement interne, retour de la mise, loyer d'équilibre, carbone de la structure refaite, déperditions, durée, alertes réglementaires) et le conseil du solveur : le plus rentable, le plus rapide à être rentable, le moins cher. C'est le code de calcul de la fiche qui tourne dans le connecteur : mêmes chiffres, et le lien vers la fiche réglée de la même façon est joint. Aucun prix d'achat n'est proposé : il vient de l'appelant. Nouveaux arguments, aussi acceptés par `fiche_paris_graphie` : hausse de loyer et de revente par scénario, emprunt (taux, durée, apport), durée de détention, année des derniers travaux, priorité du solveur. Les surfaces et la géométrie des parcelles nécessaires au calcul sont publiées avec l'accès par voie (`api/voies/`, clé `calculs`) à la mise à jour hebdomadaire des données : d'ici là, l'outil répond « calcul indisponible » et renvoie le lien vers la fiche.
- **Fiche HTML : emprunt dans le bilan de l'opération, hypothèses du solveur.** Le bilan compte l'emprunt du calculateur de rendement (taux, durée, apport ; annuités constantes, capital restant dû remboursé à la revente) : taux de rendement interne et retour se lisent alors sur les fonds propres, le taux sans emprunt restant affiché. Le solveur reçoit ses hypothèses au même endroit : hausse de loyer et hausse de valeur de revente après travaux par scénario (la revente suit le loyer si elle est vide), financement, durée de détention.
- **Fiche HTML : solveur du tableau de bord.** Parmi les scénarios chiffrés qui respectent les objectifs saisis (budget, carbone, déperditions, retour, labels), il désigne le plus rentable (taux de rendement interne), le plus rapide à être rentable (mise remboursée le plus tôt par les loyers) et le moins cher (coût de l'opération), puis conseille un chemin : le premier sur le critère choisi dans « Ma priorité », ou, sans priorité, celui dont la somme des rangs sur les trois critères est la plus faible. Les trois premiers sont repérés en tête du volet « Chemins ». Remplace l'ancienne recommandation.
- **Fiche HTML, chiffrage par couches : part refaite modifiable.** La colonne « Refait, % » porte un champ par ouvrage ; il corrige le pourcentage choisi en mots plus haut.
- **Fiche HTML, tableau de bord : labels visés.** BREEAM, HQE Bâtiment Durable et WiredScore deviennent des objectifs, chacun avec ses niveaux. La fiche ne calcule pas de score : pour le niveau visé, elle écarte les scénarios qui restent sous un minimum de travaux, proposé par l'outil et modifiable (niveau d'enveloppe pour BREEAM et HQE, réseaux entièrement refaits pour WiredScore). Le connecteur transmet aussi ces objectifs.
- **Connecteur (serveur MCP) : outil `fiche_paris_graphie`.** À partir d'une adresse, il fabrique le lien vers la fiche complète de l'immeuble, déjà réglée : scénario de travaux, niveau d'enveloppe, programme actuel et futur, surface, prix d'achat, loyer, objectifs. Les calculs restent faits dans le navigateur, à l'ouverture du lien. Un lien avec hypothèses ouvert à froid les garde désormais jusqu'à la fiche, même quand la carte ouvre la parcelle sous une autre position.

### Corrigé
- **Fiche HTML : suite de la relecture des calculs.** Loyer d'équilibre par scénario (le loyer à obtenir pour atteindre le taux de rendement interne visé, la revente suivant la même hausse) et recommandation qui dit quand le classement ne tient qu'aux coûts ; dégagements : cadre « nouvel aménagement » proposé dès que le scénario reconstruit, change l'usage ou refait les cloisons (R. 4211-1), tolérance de 0,80 m de R. 4216-8 affichée, programme en parts de surface ramené à un niveau entier, avertissement sur les parcelles à plusieurs bâtiments ; murs entre deux bâtiments d'une même parcelle comptés une fois, refends d'avant 1946 jugés sur l'épaisseur du plus grand bâtiment ; renouvellements chiffrés honoraires et aléas compris, provision annuelle égale au coût à neuf de chaque couche divisé par sa durée de vie ; bilan à rebours calé sur les coûts du chiffrage par couches ; nœud du diagramme et bouton de scénario donnent le même réglage ; obligations : articles cités pour les bornes de recharge, la TaSCom et l'amiante, seuils du décret BACS renvoyés au texte faute d'avoir pu être relus, dates de permis marquées « à vérifier » aux années charnières ; labels : scores BREEAM retirés faute de source relue.
- **Fiche HTML : relecture d'ensemble des calculs.** Le rendement locatif prend par défaut le coût de l'opération du chiffrage par couches (les deux taux de rendement interne concordent à entrées égales) ; les données manquantes se saisissent depuis le tableau de bord ; le programme actuel corrigé atteint loyers, taxe sur les bureaux et obligations ; les mois sans loyer proposés suivent la durée de chantier du planning dès que la structure est touchée, et une valeur saisie ne vaut que pour le scénario réglé ; taxe sur les bureaux nulle sous 100 m² ; une façade ou une toiture reconstruite compte comme isolée et l'enveloppe complète donne le même chiffre que la tuile « Après isolation » ; planchers comptés bâtiment par bâtiment ; déchets en béton à partir de 1946 ; seuil Éco Énergie Tertiaire jugé sur la part tertiaire ; rendement net du chiffrage calculé sur le bon scénario ; confirmation avant d'effacer toutes les saisies.

### Modifié
- **Fiche HTML : vétusté déduite de la date des derniers travaux.** Faute de travaux datés, chaque couche est datée de la construction (et non plus supposée à mi-vie) : une couche plus vieille que sa durée de vie (aménagement 15 ans, réseaux 20 à 30 ans, enveloppe 30 à 40 ans) est échue, et son remplacement compté dès le départ dans le coût de tous les scénarios qui ne la refont pas. Façades, toitures et fenêtres antérieures à 2022, ni échues ni refaites : décote de loyer réglable (5 % proposés, convention de l'outil ; la RE2020 sert de repère de niveau, elle ne s'impose qu'au neuf). Le coût des scénarios du tableau de bord comprend désormais les couches échues à remplacer.
- **Fiche HTML, rendement locatif : flux de trésorerie alignés sur le bilan de l'opération.** Les loyers de chaque année tiennent compte des mois sans loyer (travaux de départ, renouvellements) et une colonne « Renouvellements » apparaît ; le taux de rendement interne les compte, les rendements brut et net restent ceux d'une année pleine.
- **Fiche HTML : le bilan de l'opération vient juste sous le tableau de bord de la décision**, ouvert d'emblée ; le rendement locatif le suit. Dans le tableau de bord, les tableaux « Chemins » et « Comparaison des scénarios » sont rangés dans deux volets à déplier, fermés au départ.

### Ajouté
- **Fiche HTML, dégagements : unités de passage et sanitaires des bureaux.** Le tableau des dégagements a une colonne « Unités de passage » (Code du travail, R. 4216-8 ; pour un bâtiment existant, dont la règle est en mètres, elle rappelle ce que le neuf exigerait). Sous le tableau, le nombre de cabinets d'aisance, d'urinoirs et de lavabos exigés pour l'effectif des bureaux (R. 4228-10 et R. 4228-7), avec une part de femmes à régler.
- **Fiche HTML, tableau de bord : programme actuel et programme futur.** On indique le programme actuel de l'immeuble (celui des données, que l'on peut corriger) et le programme futur des étages et du rez-de-chaussée. Les travaux minimaux d'une conversion d'usage, déjà comptés dans le chiffrage, sont maintenant dits et chiffrés dans la comparaison des scénarios. Un commerce ajoute une mise en conformité d'établissement recevant du public, au forfait par m² (ordre de grandeur de l'outil, modifiable).

### Modifié
- **Fiche HTML, export PDF allégé.** Le PDF ne reprend plus le mode d'emploi du tableau de bord, la saisie des objectifs, la recommandation, la note de confidentialité, les champs laissés vides ni les volets fermés ; il montre à la place le scénario retenu, et le diagramme ne garde que sa ligne.

## 2026-12-13

### Modifié
- **Fiche HTML : le planning ne met plus les études à l'arrêt pendant l'autorisation.** Les phases portent leur nom de mission (APS, APD, PRO, DCE, ACT). Après l'APD et le dépôt de la demande, l'instruction et le délai de recours courent pendant que PRO, DCE et ACT avancent ; la préparation de chantier attend la plus longue des deux files. À 1 000 m², les durées proposées deviennent 22 mois pour des travaux légers, 48 pour une réhabilitation lourde, 65 pour une démolition-reconstruction, marge comprise. Les durées déjà réglées dans l'ancien planning ne sont pas reprises.

### Ajouté
- **Fiche HTML : planning prévisionnel, études et chantier.** Une nouvelle section du dossier travaux déroule les phases, du diagnostic à la levée des réserves, sur un calendrier daté : études, autorisation, chantier, marge pour aléas, avec les jalons (dépôt de la demande, autorisation purgée, début du chantier, livraison). Les durées sont proposées par l'outil selon la lourdeur des travaux et la surface, **volontairement prudentes**, et se règlent une à une ; ce ne sont pas des délais réglementaires, renvoyés au Code de l'urbanisme. La durée totale s'affiche aussi sous chaque scénario du tableau de bord.
- **Fiche HTML : la stratégie thermique entre dans le tableau de bord.** Une colonne « Thermique » propose trois niveaux d'intervention sur l'enveloppe (entretien seul, fenêtres et toiture, enveloppe complète) ; chaque scénario est évalué à chacun (la démolition-reconstruction seulement en enveloppe complète), et cliquer un niveau règle les façades, la toiture et les fenêtres de toute la fiche.
- **Fiche HTML : hausse de loyer après travaux.** À saisir par scénario dans le tableau de bord (nulle par défaut, la fiche ne la devine pas) ; elle majore le loyer et la valeur de revente, pour ne plus avantager d'office les travaux légers.
- **Fiche HTML : coupe-détail du plancher et de la façade** sous le chiffrage par couches : coupe axonométrique selon l'époque, ce qui est refait, variantes de façade, de plancher et de sol.

### Modifié
- **Fiche HTML : la rentabilité suit le tableau de bord.** Rendement locatif, bilan de l'opération et bilan à rebours viennent juste après le diagramme de décision, avant les obligations et taxes.
- Fiche HTML : sur téléphone, le diagramme de décision s'affiche et défile horizontalement au lieu d'être masqué.

### Corrigé
- **Fiche HTML, relecture d'ensemble du 13 décembre au soir.** La hausse de loyer après travaux suit désormais le scénario sur lequel la fiche est réglée, d'où qu'on le change, et la revente du bilan de l'opération la prend aussi ; une durée réglée dans le planning ne vaut plus que pour le scénario actuel ; la touche Tab ne fait plus perdre la saisie dans le tableau de bord, le planning et les dégagements ; un dossier sans surface n'annonce plus d'objectifs « atteints » ; en démolition-reconstruction l'enveloppe reste complète ; le nœud « Emprunt », qui n'entrait pas dans le bilan des scénarios, est retiré et « Durée » devient l'horizon du bilan ; le planning et le diagramme défilent dans leur cadre sur écran étroit ; les nouveaux réglages ont un libellé dans le fichier CSV et des bornes à l'import ; le diagnostic déchets (PEMD) et le plafond carbone ne sont plus résumés de façon approchée.
- Carte : le relevé de toiture et les réseaux de chaleur sont interrogés en même temps pendant la préparation d'une fiche.
- Fiche HTML : l'avis « un réglage n'est plus utilisé » ne revient plus à chaque ouverture ; un fichier de réglages séparé par des virgules est accepté ; les façades désignées s'exportent en lettres (n, e, s, o), qu'un tableur n'abîme pas ; un texte commençant par « = » est neutralisé à l'export ; tous les champs ont un nom lisible par un lecteur d'écran ; le pied de fiche ne cite plus l'IGN, que la fiche n'interroge pas.

### Modifié
- **Fiche HTML : le tableau de bord devient un diagramme de décision en lignes fines.** Chaque scénario est une ligne qui passe par sa stratégie, ses travaux, son programme, puis par un nœud « atteint », « non calculé » ou « manqué » pour chaque objectif : on voit où un scénario échoue. À gauche, les données du site (zone du PLU, plafond de hauteur, protections, risques), du bâtiment (époque, épaisseur, façades libres, DPE, obligations) et les hypothèses financières (prix, loyer, durée, emprunt), reliées aux choix sur lesquels elles pèsent ; ce sont des faits relevés, chaque nœud ouvre la section qui les détaille. Le diagramme règle la fiche : un nœud de travaux ou de programme s'applique partout, une ligne applique le scénario entier, une stratégie isole ses chemins. Deux conversions sont évaluées d'office : tout en logements, tout en bureaux.

### Corrigé
- **Fiche HTML : relecture des ajouts du jour.** Dégagements : l'effectif à retenir compte le public admis (Code du travail, R. 4227-3), un commerce n'est donc plus calculé sur le seul personnel ; en construction neuve, les largeurs restent en unités de passage, sans conversion en mètres ; le nombre et la largeur des escaliers ne sont plus déduits, la fiche renvoie au texte ; le lien de l'arrêté du 31 janvier 1986 pointait vers un autre texte. Tableau de bord : un scénario dont le rendement n'a pas pu être calculé (prix ou loyer manquant) s'affiche « non calculé » et non plus « objectifs atteints » ; ses limites sont écrites. Réglages : un nombre de niveaux décimal ne casse plus la fiche, un champ vidé reste vide au rechargement, un fichier CSV réenregistré par un tableur en Windows-1252 est relu. Alertes d'urbanisme et de TVA formulées comme probables, puisqu'elles reposent sur des quantités estimées.

### Ajouté
- **Fiche HTML : confidentialité des réglages.** Une mention dit, près des champs de saisie et en pied de fiche (imprimée aussi), que les réglages et les saisies restent dans le navigateur, que Paris-graphie ne les reçoit pas, et qu'ils n'en sortent que par le lien « avec mes hypothèses » partagé par l'utilisateur. Nouveau bouton « Effacer mes réglages pour cet immeuble ». Mentions légales complétées.
- **Fiche HTML : plus de menu « Sections ».** Une section dépliée s'imprime, une section repliée non : c'est le seul réglage. « Tout déplier » et « Tout replier » passent dans la barre du haut, avec la mention « Seules les sections dépliées s'impriment ». Les sections décochées dans l'ancien menu réapparaissent.
- **Fiche HTML : travaux réglés en mots.** Trois scénarios en tête (Rafraîchir, Réhabiliter lourdement, Démolir et reconstruire), puis pour chaque ouvrage « On garde », « On répare », « On refait » ou « On démolit » ; la part refaite devient un résultat affiché, et des compteurs désignent les planchers (« 2 planchers sur 7 ») et les façades par orientation. Les curseurs en pourcentage passent en mode avancé. Mêmes résultats qu'avant à réglages égaux ; une ligne rappelle que le chiffrage est un ordre de grandeur pour décider de lancer une étude avec un architecte.
- **Fiche HTML : réglages qui survivent aux mises à jour.** Le lien « avec mes hypothèses » et l'enregistrement local portent un numéro de version du format ; les liens déjà partagés s'ouvrent avec les mêmes chiffres, et la fiche dit quand un réglage d'un lien n'est plus utilisé. Nouveaux boutons « Exporter mes réglages (CSV) », lisible dans un tableur, et « Importer des réglages », qui montre ce qui va changer avant d'appliquer et prévient si le fichier vient d'un autre immeuble.
- **Fiche HTML : schéma des charges solaires.** Dans l'estimation thermique, un plan de l'immeuble colore chaque façade et la toiture selon l'énergie solaire directe reçue (dégradé du bleu au rouge), avec une rose des orientations et un tableau hiver, été, année, masques des bâtiments voisins compris pour les façades.
- **Fiche HTML : dégagements.** Nouvelle section du dossier travaux : pour chaque niveau du programme, surface, effectif (proposé, modifiable), nombre de dégagements et largeur exigés par le Code du travail (R. 4227-5 pour l'existant, R. 4216-8 pour le neuf), puis escaliers et largeur cumulée pour l'immeuble. Règles des ERP, de l'habitation et des immeubles de grande hauteur renvoyées à leurs textes. Pré-dimensionnement, pas une notice de sécurité.
- **Fiche HTML : tableau de bord de la décision.** En tête du dossier financier, un diagramme de Sankey relie stratégies d'investissement (Core, Core+, Value-added, opportuniste), scénarios de travaux, programme et résultats ; la largeur des branches est l'argent engagé, les branches qui n'atteignent pas les objectifs saisis (rendement visé, budget, carbone, déperditions, retour) sont grisées avec leur raison. Cliquer un chemin règle la fiche sur ce scénario. Tableau comparatif, alertes réglementaires et recommandation tirée des calculs.

## 2026-12-10

### Ajouté
- **Fiche HTML.** La fiche d'immeuble s'ouvre désormais dans une page à part, imprimable en PDF, avec un calculateur de rendement, les obligations et taxes probables, et un menu pour masquer des sections.
- **Travaux : rénover, réhabiliter ou reconstruire.** Dans la fiche HTML : quantités estimées de la structure existante (façades, mitoyens, refends, planchers, toiture) et curseurs de la part refaite à neuf, comparée aux seuils de l'immeuble neuf au sens de la TVA (BOFiP), avec ce qui reste démolissable avant chaque seuil.
- **Travaux, suite.** Toiture mesurée sur le LiDAR de l'IGN, seuils du PLU de Paris (15 % et 50 %), schéma en perspective des démolitions, épaisseur du bâtiment et enveloppe, estimation thermique, bilan à rebours par scénario, surélévation théorique, carbone évité, déchets et gisement de réemploi. La façade redressée entre dans la fiche HTML sans clic préalable.
- **Soleil d'hiver sur les façades.** La fiche HTML calcule les heures de soleil direct d'octobre à avril sur chaque façade, avec et sans les bâtiments voisins, et en tire les apports par les fenêtres.
- **Énergie et confort : pistes à étudier.** Réseau de chaleur et de froid à portée (France Chaleur Urbaine), isolation prioritaire, protections solaires d'après le soleil d'été, confort sans climatisation, brasseurs d'air selon la hauteur d'étage, chauffage, chacune avec sa raison et un ordre de coût modifiable.
- **Programme et scénarios de conversion dans la fiche HTML.** L'usage principal devient une liste (logements, bureaux, commerce, activité), avec le rez-de-chaussée à part et un mode avancé en parts de surface ; le loyer, la taxe sur les bureaux et le chiffrage des travaux suivent le programme.
- **Bouton « Rue » dans la barre d'outils de la carte.** On le fait glisser jusqu'à la rue (ou on clique, puis on clique la rue) : la photo à 360° la plus proche (Panoramax) s'ouvre dans une fenêtre de la carte, où l'on tourne et avance sans quitter Paris-graphie ; un lien Street View reste dans la fenêtre.
- **Bilan de l'opération dans la fiche HTML.** Les loyers face à l'achat, aux travaux et aux renouvellements par couche, année par année : mise de départ, recettes, dépenses, solde cumulé, année de retour de la mise, taux de rendement interne. Menu « Sections » : il ne saute plus et reste à l'écran sur téléphone.
- **Fiche HTML : repères.** La façade redressée est retirée de la fiche HTML (rendu insuffisant). Le nuage de points LiDAR des coupes se demande dans la fiche (case à cocher avant le calcul, ou bouton « Recalculer les coupes avec le nuage de points LiDAR HD ») et non plus dans la carte. Les sections se plient par une flèche, comme dans un explorateur de fichiers, et portent chacune un pictogramme.
- **Chiffrage par couches dans la fiche HTML.** Pour chaque couche du bâtiment (structure, enveloppe, réseaux, aménagement) : part refaite aujourd'hui, coût à neuf, durée de vie, année des derniers travaux. La fiche en tire le coût de l'opération avec les honoraires de maîtrise d'œuvre, un anneau de répartition, le retard d'entretien, le calendrier des renouvellements, une provision annuelle et son effet sur le rendement net ; le bilan à rebours gagne une ligne « Votre chiffrage par couches ».
- **Fiche HTML en dossiers dépliables.** Les sections se replient et se déplient (les sections repliées ne s'impriment pas), et sont rangées en dossier financier, dossier travaux, dossier thermique et dossier des données. Le schéma des démolitions est extrudé depuis l'emprise réelle du bâti, vu de plus haut.
- **Vue de la rue.** Nouvelle rubrique de la fiche : un bouton cherche une photo à 360° de Panoramax (IGN, OpenStreetMap France) et en tire une vue de la façade redressée, verticales droites, avec l'auteur, la date et la licence de la photo ; lien vers Street View dans tous les cas. Couverture inégale selon les rues.
- **Vues sur les repères de la ville.** Nouvelle rubrique de la fiche, avec une coche : la carte cherche quels clochers, dômes, tours et monuments se voient depuis la parcelle (45 repères, sommets mesurés sur le LiDAR HD de l'IGN), dit à partir de quelle hauteur, et les montre sur la carte. Le résultat suit dans la fiche PDF. Calcul géométrique sans les arbres, limité à la carte ouverte ; ce n'est pas l'avis de l'architecte des bâtiments de France.
- **Marché locatif, valeur et fiscalité.** Nouvelle rubrique de la fiche, sur les quatre cartes : grille des loyers de référence de l'encadrement pour le quartier et l'époque de l'immeuble (Paris, Plaine Commune, Est Ensemble), loyer d'annonce estimé de la commune ou de l'arrondissement, taxe foncière, taxe d'aménagement, taxe sur les bureaux. Pour les immeubles d'habitation : valeur estimée des logements et rendement locatif brut indicatif, donnés comme des ordres de grandeur. Calques « Encadrement des loyers », « Loyers d'annonce par commune » et, hors de Paris, « Taxe foncière par commune ».
- **Consommations réelles d'énergie.** Électricité, gaz, chaleur et froid consommés à l'adresse (SDES, d'après les gestionnaires de réseaux), en plus du DPE. Signalement des immeubles tertiaires de 1 000 m² et plus, probablement soumis à Éco Énergie Tertiaire.
- **Gisement solaire des toitures.** Irradiation moyenne et surface de toiture recevant plus de 900 kWh/m² par an (Apur).
- **Sols, installations classées et bruit.** Anciens sites industriels (CASIAS), secteurs d'information sur les sols, sites pollués suivis par l'État et installations classées à proximité de l'immeuble (Géorisques) ; retrait-gonflement des argiles hors de Paris ; niveau de bruit des grandes routes et voies ferrées (cartes de l'État, 2022). Calques correspondants dans la nouvelle rubrique « Risques et nuisances ».
- **Population et revenus du voisinage.** Niveau de vie moyen, habitants, ménages pauvres et propriétaires du carreau Insee de 200 m où se trouve l'immeuble ; calque des revenus par carreau.
- **Projets à venir.** Lignes, gares et stations en projet (Île-de-France Mobilités) et opérations d'aménagement à l'étude ou en cours (Apur), en calques et dans la fiche.
- **Signaux sur les propriétaires.** Procédures collectives et conciliations publiées au BODACC depuis 24 mois visant une personne morale propriétaire dans l'immeuble.
- **Synthèses de périmètre.** Les maillons du fil d'Ariane (arrondissement ou commune, quartier, IRIS) donnent en plus : niveau de vie et pauvreté du voisinage, loyer de référence médian, rendement indicatif, énergie consommée, toitures ensoleillées, exposition au bruit, sols et projets, loyer d'annonce et taxe foncière de la commune.
- **Suivi d'une liste d'immeubles.** Le tableau de comparaison signale, à chaque ouverture, ce qui a changé dans les immeubles de la liste depuis la visite précédente. Sans compte : tout reste dans le navigateur.
- **API.** Les mêmes informations dans `indicateurs`, et en nombres dans `valeurs` (`loyer_reference_2p_eur_m2`, `loyer_annonce_commune_eur_m2`, `taxe_fonciere_taux_pct`, `valeur_estimee_min_eur`, `valeur_estimee_max_eur`, `rendement_brut_indicatif_pct`, `consommation_energie_mwh_an`, `ensoleillement_toiture_kwh_m2_an`, `toiture_ensoleillee_m2`, `sites_sols_installations_proches`, `niveau_vie_carreau_eur`, `habitants_carreau`, `menages_pauvres_carreau_pct`, `projets_proches`, `proprietaires_en_procedure_collective`). Fiche PDF : mêmes rubriques.

### À savoir
- Loyers d'annonce, valeurs et rendements sont des estimations ; les loyers de référence sont ceux des arrêtés. Les Hauts-de-Seine et le Val-de-Marne n'ont pas d'encadrement des loyers. Les cartes de bruit ne couvrent que les grandes infrastructures.

## 2026-12-08

### Ajouté
- **Photos aériennes et cartes anciennes.** Nouveau groupe de calques, sur les quatre cartes : photos aériennes de 1950-1965, 1965-1980, 2000-2005, 2006-2010, 2011-2015, 2016-2020 et 2021-2023, photo aérienne actuelle, carte de l'état-major (1820-1866), carte des environs de Paris de 1906, carte de 1950. Ce sont les fonds de l'IGN (« Remonter le temps »), affichés en direct par-dessus le bâti, avec un curseur d'opacité. Ils ne figurent pas dans les exports de plan.
- **Fiche PDF : vues aériennes dans la frise historique.** Quatre photos de l'IGN autour de l'immeuble (1950-1965, 1965-1980, 2000-2005, aujourd'hui) s'ajoutent aux cartes de l'Atlas historique ; sur les cartes du Grand Paris, la frise n'a que les photos.

## 2026-12-07

### Ajouté
- **Mobilier urbain (Hauts-de-Seine, Seine-Saint-Denis, Val-de-Marne).** Calques dans « Voirie », d'après OpenStreetMap (relevé bénévole) : abris voyageurs, feux tricolores, points d'eau potable et toilettes publiques sur toute la carte ; lampadaires, bancs et corbeilles dans les seules communes où le relevé est dense (la légende les nomme). Dans les Hauts-de-Seine s'ajoutent les abris voyageurs et les affichages publicitaires relevés par le Département sur ses routes.
- **Arrêts de bus.** Nouveau calque, dans « Transports en commun » : un point par poteau d'arrêt, avec son nom (référentiel d'Île-de-France Mobilités). Sur toutes les cartes.
- **Mobilier urbain (Paris).** Trois calques dans « Voirie », repris du Plan de voirie de la Ville : abris voyageurs et points d'arrêt ; jardinières, bancs et corbeilles ; kiosques, toilettes publiques et panneaux publicitaires. Ce sont les traits du plan : le plan ne dit pas de quel objet il s'agit, trait par trait. Les bornes et potelets (1,6 million de traits) ne sont pas repris.
- **Poteaux (Paris) : éclairage public et feux tricolores.** Deux calques dans « Voirie » : un point par candélabre, console ou autre ouvrage d'éclairage (avec le modèle de support et sa hauteur quand la Ville les donne), un point par feu tricolore.
- **Fontaines à boire et toilettes publiques (Paris).** Un point par équipement, avec son type (fontaine Wallace, borne-fontaine, sanisette…) et son état à la date du relevé.
- **Panneaux d'affichage (Paris).** Emplacements des panneaux d'affichage associatif et d'opinion et des panneaux des conseils de quartier. La signalisation routière n'est pas publiée par la Ville : elle n'est pas sur la carte.
- **Numéros d'adresse séparés des noms de rues.** Deux cases au lieu d'une : on peut garder les noms de rues et masquer les numéros, à l'écran comme dans les exports (image, PDF, DXF, où ils sont sur deux calques).
- **La cote et la coupe s'accrochent aux parcelles.** L'aimant prend maintenant les sommets et les limites des parcelles cadastrales, en plus de ceux des bâtiments, et propose les directions parallèles et perpendiculaires à une limite.

### Corrigé
- **Coupe en PDF : « AA? » au lieu de « AA′ ».** Le signe prime n'existe pas dans la police du PDF et sortait en point d'interrogation, dans la coupe exportée comme dans la fiche PDF. Il est rendu par une apostrophe droite : A'.
- **Clic sur un bâtiment sans effet.** Un clic pendant lequel la souris ou le doigt glissait d'un seul pixel était pris pour un déplacement de la carte : rien ne s'ouvrait, il fallait recliquer. Un glissement de moins de 4 pixels à la souris (9 au doigt) reste maintenant un clic.

## 2026-12-05

### Ajouté
- **Votre position sur la carte.** À l'ouverture, le navigateur demande s'il peut donner votre position ; si vous acceptez, un point bleu la montre, avec son cercle de précision, et la carte s'y place une fois (sauf si vous êtes arrivé par un lien vers un immeuble, une zone ou une coupe, ou si vous avez déjà déplacé la carte). La position reste dans le navigateur : elle n'est ni enregistrée, ni écrite dans l'adresse de la page, ni transmise. Sans autorisation, rien ne change.

### Corrigé
- **Grand Paris : pages par commune rétablies.** Le recalcul de fond des cartes 92, 93 et 94, dans la nuit du 4 au 5 décembre, a publié les cartes sans leurs pages par commune (`94/vincennes/`, `93/montreuil/`…) ni leur titre et leur description propres : pendant quelques heures, ces adresses ont renvoyé la page d'accueil. Une carte recalculée écrit désormais ses pages par commune et son référencement, comme une carte reprise telle quelle.

## 2026-12-04

### Corrigé
- **Cartes du Grand Paris : menu des calques complet même sur une connexion lente.** Depuis le chargement en deux temps, le tri des calques sans donnée se faisait avant l'arrivée de la seconde partie des données : sur une connexion lente, presque tous les calques disparaissaient du menu (seuls restaient hauteurs, époque et commune). La page attend maintenant toutes les données avant de trier. Paris n'était pas touché.
- **Grand Paris : calque « Réhabilitation » retiré** là où il concerne moins de 1 % des bâtiments (le relevé de l'Apur est presque vide hors de Paris).
- **Grand Paris : calques de transport et de réseaux de chaleur introuvables.** Sur les cartes 92, 93 et 94, neuf calques pourtant publiés (lignes de métro, RER, train et tram, gares, accès, voies en tunnel, stations fermées, bus, réseaux de chaleur et de froid, périmètres de raccordement) n'apparaissaient pas dans le panneau : la recherche de calques les comptait sans les montrer. Ils sont rangés sous « Urbanisme (PLU) ». Leurs intitulés, écrits pour Paris (CPCU, Fraîcheur de Paris), sont neutres hors de Paris.
- **Bâtiments en double à Argenteuil et dans six communes de l'Essonne** (Athis-Mons, Juvisy-sur-Orge, Morangis, Paray-Vieille-Poste, Savigny-sur-Orge, Viry-Châtillon). La chaîne y ajoutait le bâti du cadastre en supposant que l'Apur ne couvrait pas ces communes ; or l'emprise bâtie de l'Apur les couvre. Chaque bâtiment y figurait donc deux fois, la seconde sans hauteur ni date de construction (environ 83 000 doublons : 11 % de la carte 92, 13 % de la carte 94), ce qui faussait les comptages de ces communes et de leurs IRIS. Seul le bâti cadastral absent de l'emprise Apur est désormais ajouté. En ligne depuis le recalcul de fond du 4 décembre au soir (carte 92 : 262 748 bâtiments au lieu de 291 432 ; carte 94 : 363 372 au lieu de 411 460).

### Ajouté
- **Calque « Places de stationnement sur voie »** (Paris). Emprise de chaque emplacement relevé par la Ville de Paris, coloré selon son régime : payant mixte ou rotatif, livraison, GIG-GIC, vélos, deux-roues motorisés, recharge électrique, véhicules partagés, autocars, gratuit, autres. Au survol : régime, nombre de places, disposition. Mis à jour chaque mois ; relevé non exhaustif, à vérifier sur place.
- **Fiche : « Qui contacter à la Direction de l'urbanisme »** (Paris). La Ville ne publie pas le nom de l'instructeur d'une adresse ; la fiche donne les entrées officielles : rendez-vous avec un instructeur, Bureau accueil et service à l'usager (BASU), dépôt et suivi en ligne.

### Modifié
- **Calque « Marge sous l'enveloppe du PLU, sur rue »** (ancien « Marge sous le plafond »). Le calque ne colore plus que les bâtiments réellement calculés, les mêmes que dans la synthèse d'un périmètre : bâtiments sur rue (la moitié au moins de l'emprise à moins de 18 m d'une limite de voie), classés selon l'écart entre le sommet de l'enveloppe (la plus basse du plafond des hauteurs et du gabarit sur voie) et leur hauteur maximale. Les bâtiments en retrait de la rue restent en gris, « non calculé ». Auparavant, tous les bâtiments étaient colorés d'après le seul plafond.
- **Fiche d'un bâtiment : gabarit sur voie et marge sous l'enveloppe.** À Paris, sous le plafond de hauteur, la fiche donne le sommet du gabarit sur voie et la marge sous l'enveloppe du PLU, avec la limite qui joue (gabarit ou plafond) : les chiffres du calque. Pour un bâtiment en retrait de la rue, elle indique que la marge n'est pas calculée. Auparavant, la fiche comparait la hauteur au seul plafond.
- **Chargement de la carte en deux temps.** La page lit d'abord `d1.json` (géométrie, hauteurs, époque : 3,3 Mo à Paris) et dessine la carte ; `d2.json` (tous les autres critères, 1,7 Mo) se télécharge pendant que la géométrie se construit, au lieu d'attendre son tour. Tant que les critères ne sont pas tous là, la carte se voit sous un voile « Chargement des critères… » qui bloque tout geste, et les actions demandées par un lien (adresse, coupe, synthèse, recherche, tutoriel) attendent : aucun chiffre n'est calculé sur des données incomplètes. `data.json` reste publié tel quel (chaîne, API, ArchiCAD) ; `d1.json` et `d2.json` en sont tirés à chaque publication (`split` dans `pipeline/core.py`), et la page se rabat sur `data.json` s'ils manquent.
- **Synthèse d'un périmètre, marge de hauteur (Paris).** La marge se mesure désormais sous l'enveloppe du PLU, c'est-à-dire la plus basse du plafond des hauteurs et du gabarit sur voie (filets de couleur ou largeur de la voie, UG.3.2.4), et non plus sous le plafond seul, qui laissait trop espérer. Le gabarit est calculé une fois par bâtiment à la mise à jour des données.

### Ajouté
- **Synthèse d'un périmètre : le prix replacé dans son contexte.** Sous les ventes DVF, un petit graphique compare la fourchette de prix du périmètre à celle des échelles qui l'englobent : IRIS, quartier, arrondissement (ou commune), ville (ou carte). Une phrase dit l'écart avec l'échelle juste au-dessus (« 6 % au-dessus de la médiane du quartier »). Repris dans l'export CSV.
- **Une page par arrondissement de Paris** (`paris-1er/` à `paris-20e/`), inscrite au plan du site pour les moteurs de recherche. Page légère (5 Ko, sans la carte ni ses 5 Mo de données) : nombre de bâtiments, année de construction et hauteur médianes, calculés comme la synthèse d'un périmètre (sans les ventes DVF, dont les conditions de réutilisation interdisent l'indexation par les moteurs de recherche) ; un bouton ouvre la carte sur cette synthèse (`?z=a9`). Refaites à chaque publication (`pages_arr` dans `pipeline/step_site.py`).
- **Synthèse d'un périmètre : ventes (DVF).** Dans la fenêtre d'un IRIS, d'un quartier, d'un arrondissement ou d'une commune : prix médian au m² des logements sur cinq ans (médiane des médianes par immeuble), fourchette où se trouve la moitié des immeubles, et part des immeubles avec au moins une mutation. Affiché à partir de dix immeubles avec un prix ; repris dans l'export CSV.
- **Alerte quand un PLU change.** Chaque matin, `gp/scripts/veille_plu.py` (tâche « Veille des PLU ») demande au Géoportail de l'urbanisme le document en vigueur des 22 territoires suivis (`gp/plu_suivis.json` : Paris, 10 PLUi, 11 PLU communaux). Si ce n'est plus celui sur lequel le site est construit, un ticket GitHub est ouvert, une seule fois par document, et GitHub prévient par courriel. Le ticket dit si des règles de hauteur de ce document sont affichées sur le site.
- **Règles de hauteur de Plaine Commune (Seine-Saint-Denis)** dans l'outil Coupe, pour les douze zones générales du PLUi : 560 secteurs tracés, les autres cités avec un lien vers la page du règlement (règles par bande de constructibilité, largeur de voie, zones de projet UP pas encore transcrites). Le texte de chaque règle tracée rappelle les dépassements admis sous conditions.
- **Fiche PDF : légendes du plan et des coupes.** Sous le plan de la parcelle, la légende du critère de couleur et des calques affichés. Sous chaque coupe, les calques réellement présents (terrain, bâtiments, hauteur maximale en tirets, gabarits, plafond…) et les signes du plan de repérage (trait de coupe, bâtiments coupés, parcelle étudiée, bande vue derrière le plan). Le PDF d'une coupe seule ne cite plus les calques vides.

## 2026-12-03

### Ajouté
- **Tutoriel** : les repères des projets Bouchaud sont masqués pendant le tutoriel, pour ne pas se mêler aux repères de la recherche, puis rétablis à la fin tels qu'ils étaient.
- **Tutoriel** : quand le bouton à cliquer est plus bas ou plus haut dans la fiche ou dans le volet des calques, une étiquette « Faites défiler ↓ » (ou ↑) indique dans quel sens aller, à la place du cadre.
- **Tutoriel refait** : une seule question (« que puis-je savoir et faire sur cet immeuble ? ») autour du 65 bis rue La Fayette, en cinq chapitres courts : trouver l'immeuble par une recherche à quatre critères, lire la carte (typologie du bâti de l'Apur, heures de soleil de l'héliodon), changer d'échelle par le fil d'Ariane (bâtiment, parcelle, IRIS, quartier, arrondissement), tracer une coupe (à l'est de la parcelle, du trottoir d'en face au fond de la parcelle, vue vers l'ouest sur toute sa largeur), exporter la fiche ; la fin propose de demander une étude de faisabilité. C'est l'utilisateur qui fait les gestes, une phrase à la fois ; deux flèches avancent ou reculent d'un geste dans le chapitre (la flèche › fait le geste à sa place), « Suivant » passe au chapitre suivant. La carte n'est plus assombrie, la progression est mémorisée, chaque chapitre se rejoue seul, et la fin laisse l'immeuble à l'écran. Le tutoriel ne se lance plus tout seul : il est proposé sur l'accueil et en pied de page.
- **Recherche par critères** : nouvel exemple « Bureaux d'avant 1851 réhabilités depuis 2020 (7 niveaux et plus) ».
- **Synthèse d'un périmètre** (IRIS, quartier, arrondissement ou commune) : répartition des **usages** (part de la surface de plancher estimée selon la typologie du bâti de l'Apur) et, à Paris, répartition de la **marge sous le plafond du PLU** parmi les bâtiments sur rue, c'est-à-dire dans la bande de 18 m le long des voies (indicatif ; sur tous les bâtiments tant que la carte n'a pas été recalculée). Les deux figurent dans l'export CSV.
- **Fil d'Ariane** : le bâtiment en est toujours le dernier maillon ; on descend de la parcelle ou d'un périmètre jusqu'au bâtiment, et on remonte.
- **Fil d'Ariane** en tête de la fiche : carte › arrondissement ou commune › quartier › IRIS › parcelle › bâtiment. Un clic sur un niveau cadre ce périmètre et ouvre sa synthèse (bâtiments, emprise, époques de construction, hauteurs, étiquettes DPE, protections, permis, établissements), exportable en CSV. Une étape du tutoriel le montre en remontant de l'IRIS au quartier puis à l'arrondissement, la carte cadrant chaque périmètre.
- **Mini-carte par IRIS** : sous la légende, la statistique du critère (année médiane, hauteur, part de DPE F ou G, logements sociaux…) se lit par quartier ou par IRIS à Paris, par commune ou par IRIS dans le Grand Paris. Contours Insee et IGN.
- **Servitudes d'utilité publique** : nouveau calque (monuments et sites, réseaux d'énergie, risques, transport, télécommunications), lu sur le Géoportail de l'urbanisme, mis à jour chaque mois. Seules les servitudes versées au Géoportail y figurent : la liste n'est pas exhaustive.
- **Export pour QGIS** : chaque semaine, une version nommée par l'année et la semaine (ex. `2026-S49`) est déposée sur GitHub (onglet Releases) avec, par carte, un GeoPackage des immeubles (contours et toutes les colonnes) et l'export CSV complet.
- **Étiquettes DPE** dans la fiche : la lettre est affichée dans sa couleur réglementaire.
- **Paris-graphie pour Revit** (`revit/`) : script Python qui importe volumes, terrain et cadastre autour d'une adresse de Paris. Version 0.1, pas encore essayée dans Revit.
- **Mentions légales** : page `mentions-legales.html` (éditeur, hébergeur, données personnelles, licences), liée au bas de la carte.
- Page allégée : le JavaScript est réduit à la publication (477 → 407 Ko avant compression).
- **Comparaison d'immeubles** : bouton « Comparer » dans la fiche ; jusqu'à 6 immeubles gardés dans le navigateur d'une visite à l'autre, tableau côte à côte (lignes différentes en gras), repères sur la carte, export CSV.
- **API et MCP, recherche par critères** : `/recherche?commune=Paris 9e&annee_max=1900&surface_min=3000&usage=tertiaire` et outil MCP `recherche_paris_graphie` (année, hauteur, niveaux, emprise, surface, DPE, vacance, usage, typologie, propriétaire, zone du PLU, protection ; par arrondissement ou commune). Effectif à la prochaine mise à jour des fichiers `api/`.
- API : `identifiants` (Référentiel national des bâtiments, BDNB, parcelle) dans `/adresse` ; `/sources` donne la licence de chaque source et de chaque champ.
- Robot : mode `cartes-fond`, recalcul complet des cartes du Grand Paris (zonage lu sur le Géoportail de l'urbanisme).
- **Recherche d'immeubles par critères** (bouton sous la recherche d'adresse) : conditions cumulées sur les classes de la légende (usage, DPE, vacance des bureaux, protection, propriétaire, marge de surélévation…) et sur des grandeurs chiffrées (année, hauteur, niveaux, surface de plancher, emprise, logements, prix au m²), sur toute la carte ou dans la vue affichée. Les immeubles trouvés restent en couleur et sont repérés ; tableau des 300 plus grands, export CSV (5 000 au plus), lien à partager (`?r=`), exemples prêts à l'emploi.
- **Analyse d'une liste d'adresses** : chaque adresse localisée est repérée sur la carte par une pastille portant le numéro de sa ligne ; un clic sur la pastille ouvre la fiche. Bouton « Voir sur la carte », bandeau pour revenir au tableau ou effacer les repères.
- **API et MCP à la parcelle** : la réponse porte `parcelle` (référence cadastrale, contenance, emprise bâtie, surface de plancher, années, liste de tous les bâtiments), comme la fiche de la carte. Effectif à la prochaine mise à jour hebdomadaire des fichiers par voie.
- API : description OpenAPI 3.1 (`/openapi.json`), points d'accès doublés sous `/v1/`, outil MCP `voie_paris_graphie`.
- Export complet par carte, une ligne par bâtiment : `api/immeubles.csv.gz` (Paris), `92/api/…`, `93/api/…`, `94/api/…`.
- Les trois cartes du Grand Paris sont mises à jour chaque lundi par le robot, comme Paris (adresses, autorisations d'urbanisme, puis ventes, Sirene et propriétaires selon leur échéance).
- Seine, Marne et canaux tracés en entier sur les quatre cartes : chaque carte dessine aussi les cours d'eau des cartes voisines (plans d'eau de plus de 20 000 m², Apur), au lieu de les arrêter à la limite de son territoire.
- Grand Paris, calque « Hauteur de la végétation (canopée 2021) » sur les cartes `/92/`, `/93/` et `/94/` : même source (Apur, raster de 1 m), mêmes six classes et même légende qu'à Paris (domaine privé ou public ; moins de 1 m, 1 à 10 m, plus de 10 m). La coupe AA′ y lit aussi la végétation.
- Coupe AA′ dans les 11 communes de Vallée Sud Grand Paris (Antony, Bagneux, Bourg-la-Reine, Châtenay-Malabry, Châtillon, Clamart, Fontenay-aux-Roses, Le Plessis-Robinson, Malakoff, Montrouge, Sceaux) : gabarit sur voie et hauteur maximale transcrits du règlement écrit du PLUi (modification simplifiée n°1 du 10 décembre 2025). Chaque secteur du zonage porte un indice de hauteur (H1 à H29, défini zone par zone) ; quand le règlement limite la hauteur par la largeur de la voie (H ≤ L, majorée de 3 à 8 m sur certaines voies), la coupe trace la verticale à la limite de voie puis l'oblique à 45° jusqu'à la hauteur maximale. Les périmètres de hauteur spécifique chiffrés priment sur l'indice. Non tracés : secteurs de projet (UP), plans masse, linéaires de hauteur spécifique, bandes le long de certaines voies. Transcription à relire, sans valeur réglementaire ; la page du règlement est citée dans les règles affichées.
- Grand Paris, trottoirs affichés par défaut à l'échelle de la rue sur les cartes `/92/`, `/93/` et `/94/`, dans le même gris qu'à Paris et avec la même case « Trottoirs et terre-pleins ». Hors Paris il n'existe pas de plan de voirie en open data : l'emprise est estimée (espace hors parcelles cadastrales, moins la chaussée de la BD TOPO de l'IGN, jusqu'à 10 m du bord de chaussée). Elle est indicative, sans les terre-pleins, et la légende le précise.

### Modifié
- Lien `?b=` : il ne se décale plus à l'ouverture, et désigne toujours un point situé dans le bâtiment (bâtiments en L ou à cour).
- Premier chargement allégé : `data.json` pèse 14 % de moins (4,8 Mo au lieu de 5,5 Mo à Paris), sans changement de contenu.
- API : chaque réponse porte en plus `valeurs` (hauteurs, niveaux, emprise, surface de plancher, année, DPE… en nombres, à clés stables), `geocodage.score` (confiance du géocodeur IGN), `echelle` et, si la commune n'est pas précisée, `autres_communes_possibles`. Une adresse non trouvée répond en HTTP 404 sur `/adresse` (le corps reste le même). Les champs existants ne changent pas.
- API : limite de 120 requêtes par minute et par adresse IP (HTTP 429 au-delà) ; réponses gardées en cache une heure. `/adresses` et `immeubles_paris` : 10 adresses par appel (la documentation en annonçait 15).
- MCP : résultat structuré (`structuredContent`) en plus du texte, outils déclarés en lecture seule.
- Site : les fichiers de détail par voie (`api/voies/`, `api/lots/`) et les adresses techniques `*.pages.dev` ne sont plus indexables par les moteurs de recherche ; HTTPS imposé (HSTS).
- Lien `?adresses=` : 50 adresses au plus quand la liste vient d'un lien (500 dans la fenêtre d'analyse).
- Grand Paris : la minimap et sa pastille « Nouveau » disparaissent. Les cartes voisines sont dessinées autour de la carte ouverte (contour, nom, « Ouvrir la carte ») ; un clic à l'intérieur ouvre la carte. La vue d'ensemble laisse un peu de marge pour les voir.
- Écran d'accueil des cartes du Grand Paris : « Paris-graphie » sur une ligne, le nom du département en dessous, affichés dès le début du chargement (le titre ne changeait qu'une fois la carte chargée).
- Noms des communes du Grand Paris : un nom qui en chevaucherait un autre attend le zoom suivant ; sur téléphone, ils n'apparaissent qu'une fois la carte un peu agrandie.
- Coupe AA′ hors Paris : la surface de nivellement d'îlot (notion du PLU de Paris) n'est plus tracée ; la légende décrit les règles du PLU ou du PLUi de la commune, ou signale qu'il n'est pas encore transcrit.

### Corrigé
- **Tutoriel** : à la première étape, la carte s'éclaire et se rapproche de l'immeuble une fois le calque choisi, pour que l'on voie le résultat (elle restait assombrie, surtout sur téléphone).
- **Coupe, règles de hauteur du Grand Paris** : une règle n'est plus tracée que si sa transcription est sans réserve. Quand le règlement prévoit un cas que la coupe ne sait pas situer (bande le long d'une voie, limite de zone, filets de hauteur, plan masse) ou quand la valeur était supposée, rien n'est tracé : la coupe cite le texte de la règle. Sous chaque coupe, les règles des secteurs traversés sont listées avec un lien vers la page du règlement sur le Géoportail de l'urbanisme. À Vallée Sud, 57 secteurs sur 698 et 12 périmètres ne sont plus tracés. Règles de Grand Paris Seine Ouest ajoutées (8 communes) : 283 secteurs sur 455 sont tracés, les autres renvoient au règlement (dont tout Boulogne-Billancourt dense, réglé par des filets de hauteur). Effet à la prochaine mise à jour hebdomadaire.
- **Nombre de logements** : la base nationale des bâtiments donne les logements par groupe de bâtiments, et ce total était recopié sur chaque bâtiment du groupe ; additionné, il était compté plusieurs fois (155 000 logements à Pantin, pour 27 600 au recensement). Chaque bâtiment reçoit désormais sa part, au prorata de sa surface de plancher estimée : la fiche indique « environ 46 dans ce bâtiment, sur les 242 de l'ensemble », et les totaux (synthèse par IRIS, quartier ou commune, mini-carte, recherche par critères) additionnent ces parts. Le nombre de logements revient dans la synthèse d'un périmètre. Un contrôle compare chaque commune au recensement de l'Insee. Effet après le prochain recalcul complet de chaque carte.
- Prix au m² des ventes : calculé seulement quand toute la vente porte sur le même immeuble (une vente à cheval sur plusieurs immeubles donnait un prix faux).
- Établissements Sirene : le premier immeuble d'une carte ne pouvait pas recevoir d'établissement par rattachement au voisin.
- **API et MCP, adresses hors Paris** : « rue de Paris, Montreuil » désignait la rue de Montreuil à Paris (11e). La commune écrite après la virgule (ou après la voie) l'emporte désormais ; la même règle s'applique à la recherche de la carte et à l'analyse d'une liste d'adresses.
- **API et MCP, adresses hors périmètre** : une adresse située hors de Paris et des 130 communes du Grand Paris (« 1 rue de la République, Lyon ») répondait « ok » sur une rue homonyme. Elle répond maintenant « hors périmètre » ; une adresse introuvable ne retombe plus sur une voie sans rapport.
- API : quand le géocodeur ne rend que la voie (abréviation « bd », arrondissement écrit « 9e »), le numéro saisi est cherché dans les données de la voie ; `gp.json` n'est plus figé sur « Paris seul » après un échec passager de lecture.
- Analyse d'une liste d'adresses : un numéro absent remplacé par son voisin est signalé « ok (numéro voisin) » au lieu de « ok ».
- MCP : JSON illisible → erreur `-32700` (au lieu d'une réponse vide) ; argument manquant ou mal typé → message clair ; version de protocole négociée parmi celles prises en charge.
- Cartes voisines : leur nom reste à un point fixe de la carte au lieu de se replacer (et de sauter) à chaque déplacement de la vue ; il s'affiche quand ce point est à l'écran.
- Cartes du Grand Paris : le titre de l'onglet reste celui du référencement (« Paris-graphie : immeubles des Hauts-de-Seine… ») au lieu d'être remplacé au chargement ; le bouton de recadrage ne dit plus « Recadrer sur Paris ».

## 2026-12-02

### Ajouté
- **Grand Paris** : trois nouvelles cartes, avec les mêmes indicateurs, fiches, outils et exports que Paris : Hauts-de-Seine et Argenteuil (`/92/`), Seine-Saint-Denis (`/93/`), Val-de-Marne et 6 communes de l'Essonne (`/94/`), soit les 130 communes de la Métropole. Paris reste à la racine. « Commune » y remplace « Arrondissement » ; les autorisations d'urbanisme viennent de Sitadel (SDES) et le zonage du Géoportail de l'urbanisme.
- Minimap en haut à gauche, à droite du panneau : les 4 cartes, la carte courante en bleu clair ; un clic ouvre une autre carte. Pastille « Nouveau » jusqu’au 9 décembre.
- Recherche d'adresse : une adresse située dans une autre carte est proposée avec un lien qui ouvre directement son bâtiment (`?b=lon,lat`).
- Analyse d'une liste d'adresses : une même liste peut mêler Paris et le Grand Paris ; chaque adresse est lue sur sa carte. Colonnes « Carte » et « Commune ».
- API et serveur MCP : adresses du Grand Paris (`/adresse`, `/adresses`, `/voie?nom=…&commune=…`), avec la commune et la carte dans la réponse. Les outils MCP gardent leurs noms. Fichiers statiques par carte : `92/api/voies.json`, `93/api/…`, `94/api/…`, voies regroupées par commune dans `api/lots/`. `llms.txt` décrit les 4 cartes.
- Calque « Bâti cadastral » (plan cadastral de la DGFiP, diffusé par Etalab ; bâti en dur et bâti léger), à côté des parcelles : contours seuls, à l'échelle du quartier, repris dans l'export DXF et le plan PDF quand il est affiché. Les emprises de l'Apur restent la base de la carte, de ses données et de la 3D.
- Paris-graphie pour ArchiCAD 2.9 : bâti cadastral de la zone en traits sur le calque « PG - Bâti cadastral », dans la même feuille de travail que les emprises Apur.
- Fiche parcelle, comportement par défaut : un clic sur la carte sélectionne la parcelle cadastrale et tous ses bâtiments (contour en tirets, bâtiments surlignés), avec le bilan bâtiment par bâtiment (construction, niveaux, hauteurs, emprise) et les totaux (emprise bâtie et part de la parcelle, surface de plancher estimée). Un second clic, ou une ligne du tableau, ouvre la fiche d'un bâtiment ; « ← Parcelle » y revient. Un bâtiment est rattaché à la parcelle qui couvre la plus grande part de son emprise : un débord de dessin sur une parcelle voisine ne change pas ce rattachement (les débords sont signalés).
- Fiche PDF de la parcelle : page « La parcelle en bref » (plan avec la parcelle et les bâtiments numérotés, tableau de tous les bâtiments, totaux), puis le détail du bâtiment principal ; coupes sur les façades sur rue de tous les bâtiments de la parcelle.
- Coupe AA′ : la sélection est repérée par deux traits verticaux dans le sol, aux limites de la parcelle (fiche parcelle) ou aux bords du bâtiment (fiche bâtiment) ; calque `BATI_SELECTION` du DXF ; idem dans les coupes du PDF.
- Coupe AA′ : le bâtiment ou la parcelle sélectionnés sont détourés comme sur la carte (trait blanc cerné de sombre, en tirets pour une parcelle), sur le plan de repérage et autour de leur volume dans la coupe (profil LiDAR HD quand il est chargé, sinon emprise Apur à la hauteur médiane).

### Modifié
- Référencement du Grand Paris : titre, description, lien canonique, données structurées et texte lisible sans JavaScript propres à chacune des cartes `/92/`, `/93/` et `/94/` (elles reprenaient celles de Paris, avec le lien canonique de la page d'accueil) ; page d'accueil, description et texte lisible sans JavaScript étendus au Grand Paris, avec liens vers les trois cartes et les principales communes ; les trois cartes figurent dans le plan du site.
- Prix au m² : une seule échelle pour les 4 cartes (de moins de 4 000 € à plus de 15 000 €), pour comparer Paris et la petite couronne.
- API : `/adresses` et l'outil MCP `immeubles_paris` traitent 10 adresses par appel au lieu de 15.
- Coupe AA′ hors Paris : les gabarits-enveloppes sur voie et la règle des 15 m hors bande du PLU de Paris ne sont plus appliqués aux communes du Grand Paris, qui ont leur propre PLU ou PLUi.
- Fiche hors Paris : les liens propres à Paris (Archives de Paris, Commission du Vieux Paris, Vergue, Vasserot, PLU bioclimatique) ne sont pas proposés ; le lien du Géoportail de l'urbanisme mène au PLU ou PLUi de la commune.
- Carte : zoom fluide à l'échelle de la rue et de la parcelle ; les limites d'arrondissements et de quartiers ne sont plus tracées hors de l'écran (jusqu'à 200 ms gagnées par image au zoom maximal).
- Carte : la fenêtre des projets Bouchaud (photo, intitulé, mission) réapparaît au survol de leurs points ; seuls ces calques sont examinés au survol, au plus une fois par image, le reste reste au clic.

## 2026-12-01

### Ajouté
- Fiche : case « LiDAR dans les coupes » à côté du bouton PDF, décochée par défaut. Sans elle, les coupes du PDF sont tracées sans nuage de points LiDAR HD (aucun téléchargement LiDAR : environ 2 s au lieu de 40 s, PDF 4 fois plus léger) ; le faîtage de la surélévation indicative vient alors de la hauteur maximale Apur. Le réglage de la fenêtre Coupe n'est pas modifié.
- Paris-graphie pour ArchiCAD 2.8 (dossier archicad/) : un calque par élément importé, rangés dans un dossier de calques Paris-graphie, statut de rénovation Existant ; plan 2D (emprises bâties, trottoirs et canopée en hachures, arbres, parcelles du cadastre, calques affichés) dans la feuille de travail choisie ; bâtiments en dalles et terrain, trottoirs en maillages, sur l'étage 0 et en surface « maquette blanche » ; gabarits-enveloppes sur voie du PLU en profils complexes ; coupes de la fiche créées en coupes ArchiCAD ; nuage de points LiDAR HD placé en objet GDL, sans fenêtre, avec barre de progression. Lancement depuis la palette Tapir, qui installe Python et les bibliothèques LiDAR toute seule.

### Modifié
- Carte : plus aucun calcul au survol de la souris (ni surlignage du bâtiment, ni info-bulle des calques) ; tout se fait au clic. Allège nettement la carte sur les ordinateurs peu puissants.
- Paris-graphie pour ArchiCAD : l'envoi de la coupe AA' en feuille de travail est retiré (les coupes sont créées dans ArchiCAD avec l'import de la zone).
- Aperçu des liens partagés : image recentrée (logo au-dessus du titre, lisible dans les vignettes carrées), titre et description reformulés (« Les open data en une seule carte »).

## 2026-11-30

### Ajouté
- Coupe : nom des rues coupées, écrit verticalement au-dessus de chaque voie (calque « Noms des rues »).
- Coupe : bouton « Lien » qui copie un lien rouvrant la coupe (même trait, même profondeur) ; le lien sert aussi à Paris-graphie pour ArchiCAD.
- Paris-graphie pour ArchiCAD (dossier archicad/ du dépôt, add-on Tapir) : le lanceur ouvre la carte en « mode ArchiCAD ». L'export du plan propose ArchiCAD : zone tracée sur la carte, origine (0,0) et 0 du projet choisis, puis plan 2D, bâtiments en volumes et terrain posés dans le projet ouvert, sans géoréférencement. La fenêtre Coupe envoie la coupe AA' dans une feuille de travail.
- Paris-graphie s'installe comme une application (téléphone, Mac, Windows) : bouton « Installer l'application » en pied de page et lien sur l'écran d'accueil, avec la marche à suivre pour chaque appareil ; sous Chrome et Edge, le bouton lance directement l'installation.
- Coupe : réseaux souterrains coupés par le trait AA' (chaleur, froid, métro et RER en tunnel, égouts supposés sous chaque voie), dessinés schématiquement à des profondeurs supposées, avec un calque masquable par famille, repris dans les exports DXF et PDF.
- Logo : un îlot réel du 6e arrondissement (boulevard Saint-Germain, rue de Seine), un bâtiment doré, un trait de coupe ; favicon, icônes d'application, manifeste et nouvelle image de partage des liens.
- Fiche PDF : lien vers Paris-graphie et Bouchaud Architectes en pied de chaque page. Page : paragraphe d'usage pour les brokers et conseils en investissement.
- Retour des données DVF (mutations immobilières, DGFiP) : nombre de mutations, prix médian au m² des logements et détail des mutations dans la fiche, sur les cinq dernières années environ, mises à jour chaque mois.
- Coupe : case « NVP » pour afficher les altitudes en NVP (le LiDAR déjà chargé n'est pas retéléchargé au changement) ; la même case dans le groupe de calques Relief s'applique aux cotes du plan.
- Calques « Réseaux urbains » : réseau de chaleur de Paris (CPCU jusqu'à fin 2026, puis Énergies du Grand Paris), réseau de froid Fraîcheur de Paris, autres réseaux qui entrent dans Paris, extensions en construction, et périmètre de raccordement obligatoire au réseau de chaleur. Source : France Chaleur Urbaine, mise à jour mensuelle.

### Modifié
- Coupe : légende avec un trait (et son pointillé) pour ce qui est dessiné en trait, un rectangle pour ce qui est plein, à l'écran comme dans le PDF.
- Coupe : au relâcher de la souris, le trait AA' est figé et ne suit plus le curseur pendant le calcul.
- Coupe : barre de progression pendant le chargement du LiDAR (recherche des dalles, puis blocs de points reçus), à la place de l'indicateur tournant.
- Coupe : ouverture et chargement du LiDAR plus rapides (dalles lues en parallèle, requêtes bloquées relancées, voies d'eau de la Ville abandonnées au bout de quelques secondes si le service tarde).
- Fiche PDF : « Paris-graphie » en pied de chaque page et une ligne sur la dernière page renvoient vers l'immeuble sur la carte.
- Écran d'accueil : un clic sur le fond, autour du cadre, fait la même chose que « Explorer la carte » (y compris pendant le chargement).

## 2026-11-29

### Ajouté
- Fiche PDF refaite au format présentation 16:9, projetable telle quelle : couverture avec l'adresse et la carte, l'immeuble en bref, cadre réglementaire et coupe, cartes historiques en frise, ce que disent les registres, explication des sources ; puis un dossier détaillé qui reprend toutes les rubriques avec un lien cliquable vers chaque source, et la liste complète des sources avec leurs dates d'extraction. Mention en pied de chaque page : document généré automatiquement à partir de données ouvertes, non relu par un architecte.
- Fiche PDF : secteur du marché des bureaux (pôle Paris Centre Ouest, 3-4-10-11, 5-6-7, 12-13, 14-15 ou 18-19-20) et appartenance au quartier central des affaires (QCA, d'après la couche du SDRIF-E tracée sur le QCA de l'Apur ; mention « en limite du QCA » à moins de 90 m du périmètre) ; triangle d'or en appellation d'usage, sur un périmètre indicatif. Repris en couverture et dans la phrase de synthèse.
- Fiche PDF, page des cartes historiques : les intitulés sans année (« Paris mérovingien », « Paris gallo-romain ») passent sur deux lignes dans la largeur de la vignette au lieu de déborder ; titre de la page calé sur les cartes affichées (« De l'Antiquité à 1700 »).

### Corrigé
- Calque « Année de construction » : la carte reprend enfin les couleurs de la légende (brun, beige, bleu) ; elle gardait l'ancienne échelle rouge, jaune, vert.

### Modifié
- Appel à l'action de la fiche et du PDF : « Demandez-nous une étude ».
- Aperçu de la fiche dans le tutoriel refait d'après le nouveau PDF.
- Exports PDF du plan et de la coupe dans la charte de la fiche (fond clair, Inter, logo, pied de page) avec une légende complète : sur le plan, le critère affiché et chaque calque superposé actif ; sur la coupe, les calques allumés avec leur couleur.
- Hébergement : le site est servi par Cloudflare Pages, à la même adresse. Le code reste public sur GitHub ; la mise à jour hebdomadaire des données publie directement chez Cloudflare.
- API et serveur MCP : lecture des données sur paris-graphie.bouchaudarchitectes.com.

## 2026-11-28

### Modifié
- Calques : « Relief et nivellement » rangé dans Volume ; réseaux de chaleur et de froid et transports en commun rangés dans Sous-sol.
- Altitudes en NGF par défaut sur la coupe et sur les points de nivellement (au lieu du NVP).
- Coupe : l'extrémité B s'appelle désormais A′ (coupe AA′).
- Coupe : l'indicateur de chargement du LiDAR est plus grand, au centre de la coupe visible, avec une explication du LiDAR HD au survol.
- Projets de l'agence : points plus clairs et plus saturés, mieux détachés du fond de carte.
- Écran d'accueil opaque pendant le chargement : l'interface en construction ne transparaît plus.
- Tutoriel sur ordinateur : l'aperçu s'affiche dès l'ouverture de l'étape ; aperçus du plan et de la coupe refaits avec le nouveau dessin.
- Interruption du service le 28/11 au soir (environ deux heures), le temps de changer d'hébergeur.

## 2026-11-27

### Modifié
- Adresse propre : https://paris-graphie.bouchaudarchitectes.com/ (l'ancienne adresse github.io redirige vers elle).
- Logo de Bouchaud Architectes (vectoriel, d'après le fichier de l'agence) à la place de la mention en texte, sur l'écran d'accueil (en blanc) et en tête du panneau (couleurs de l'agence) ; un clic ouvre bouchaudarchitectes.com dans un nouvel onglet.
- Coupe, plan de repérage : poignées A et B déplaçables dans toutes les directions (Maj : dans l'axe) et trait de coupe déplaçable en bloc ; la coupe, le LiDAR et les données sont recalculés au relâcher.
- Fenêtre de coupe : un clic en dehors la ferme.
- Coupe, profil du bâti LiDAR : les débords (balcons, auvents) en bout de profil sont tracés comme une dalle fine de 25 cm au lieu d'être hachurés jusqu'au sol.
- Coupe, profil du bâti LiDAR : quand des points sont relevés sous le niveau du terrain (cour anglaise, niveau bas ouvert), une polyligne en tireté prolonge le profil sous le sol (méthode dans « Comment chaque élément est calculé »).
- Recherche d'adresse plus tolérante : adresse collée en entier (virgules, code postal, « Paris », arrondissement), abréviations (bd, av, fg, st…), type de voie ou petits mots erronés, une faute de frappe par mot.
- Tutoriel sur téléphone : chaque étape joue d'abord son animation, carte dégagée, puis la fenêtre de l'étape apparaît ; « Passer le tutoriel » en haut à droite, visible pendant l'animation.
- L'écran d'accueil s'affiche dès l'ouverture de la page et la carte se charge derrière (la barre de progression n'apparaît que si l'on clique sur un lien avant que la carte soit prête) ; une adresse tapée ou un lien choisi pendant le chargement est repris dès que la carte est prête.
- Tutoriel sur téléphone : aux étapes plan et coupe, le panneau des calques s'efface et la fenêtre du tutoriel passe en haut, pour laisser voir le rectangle et le trait de coupe.
- Aperçus du tutoriel (fiche, plan, coupe) refaits avec le nouveau design ; script tests/apercus.py pour les régénérer.
- Aides réduites à une ligne, le détail derrière un « ? » : tracé de coupe, export de plan, mesure sur la carte ; dans la fenêtre de coupe, bouton « ? » vers « Comment chaque élément est calculé », replié par défaut sur téléphone et tablette.
- Coupe : boutons zoom + et − retirés (zoom au pincement à deux doigts, ou Ctrl + molette) ; « revenir à toute la coupe » n'apparaît qu'une fois zoomé ; le dessin défile de nouveau dans les deux sens au doigt.
- Nouveau design publié par défaut (l'ancien reste accessible par `?essai=0` le temps de la transition) : accueil avec un seul champ d'adresse, charte de l'agence, typographie plus grande.
- Tutoriel : proposé sur l'accueil (« Découvrir l'outil en 4 étapes ») et lancé à la première visite quand on choisit d'explorer la carte (pas quand on cherche une adresse).
- Mini-cartes des quartiers dans le panneau : mêmes couleurs que le calque lié.
- Trottoirs et terre-pleins : sans contour, une zone à peine plus claire que le fond.
- Coupe à l'écran sur fond sombre, comme la carte (les exports PDF et DXF restent sur fond blanc) ; nuage LiDAR aux couleurs de la charte (ocre pour le sol, verts sourds, gris-bleus pour le bâti, bleu pour l'eau) ; règles des gabarits masquées par défaut une première fois, puis selon le choix de chacun ; le bandeau des règles rend sa place quand elles sont masquées.
- Coupe : barre d'outils toujours visible au-dessus du dessin (mesurer, effacer, zoom arrière, zoom avant, tout voir, DXF, PDF), au lieu du volet des calques.
- Code de la page découpé en fichiers par domaine (`static/page.html`, `static/src/style.css`, `static/src/01-socle.js` à `18-tutoriel.js`), assemblés à la publication ; comportement inchangé.
- Base graphique : variables pour les couleurs d'interface, cinq tailles de texte (les plus petites relevées à 11,5 px) et des niveaux de superposition nommés ; focus clavier visible ; animations coupées si le système le demande.
- Panneau : texte d'accueil raccourci, champs de recherche homogènes, rubrique des projets Bouchaud repliée au démarrage, source des couches placée sous leur libellé, pied réduit à une ligne (sources et méthodes s'ouvrent dans la liste).
- Barre d'outils de la carte : deux groupes (outils : Plan, Coupe, Mesure, avec icône et libellé ; navigation : zoom, recadrage, plein écran), cibles agrandies sur téléphone (zoom au pincement).
- Fiche : les lignes sans valeur ne s'affichent plus dans la fenêtre (elles restent dans le PDF).
- Coupe : règles des gabarits rangées en bandeau au-dessus du dessin, sans chevauchement, reliées à leur gabarit par un trait de rappel ; bouton « Masquer le plan » qui rend aussi la place du plan de repérage.
- Performance : classes des critères calculées à la première utilisation (démarrage environ deux fois plus rapide, plus longue tâche ramenée de 0,85 à 0,3 s) ; noms de rues et numéros (1 Mo) chargés seulement au zoom ou avant un export.
- Chaîne de mise à jour réécrite autour d'un registre d'étapes (`pipeline/run.py`, `pipeline/engine.py`) : fréquence, sorties, dépendances et version déclarées pour chaque source ; reprise automatique des sorties du site précédent en cas d'échec d'une étape secondaire, y compris les rattachements par bâtiment quand la liste des bâtiments n'a pas changé ; les marques de recalcul unique deviennent des numéros de version.
- Méthodologie des indicateurs en source unique (`static/methodes.json`), injectée dans la page et recopiée dans le README (`python pipeline/methodes.py`).
- Version publique : un drapeau `PUB` dans la page remplace les suppressions de lignes à l'assemblage (DVF et noms Sirene exclus du site public).
- Calques rangés en deux familles : « L'ouvrage » (volume, énergie et carbone, âge, histoire, sous-sol, ensoleillement : ce qui est construit, dure et se mesure) puis « L'usage et le droit » (usages, propriété, autorisations, patrimoine, PLU, occupants : comment on occupe, possède et réglemente).
- La fiche et son PDF suivent le même ordre, avec les mêmes intertitres ; la rubrique « Usages, énergie et carbone » est scindée en « Énergie et carbone » et « Usages ».
- Téléphone : la fiche d'un bâtiment s'ouvre à mi-hauteur (glisser vers le haut pour l'agrandir, vers le bas pour la réduire puis la fermer), la carte reste visible.
- Coupe sur téléphone : en portrait, les calques passent derrière un bouton « Calques » et une invitation propose de tourner le téléphone ; en paysage, la coupe occupe tout l'écran et les calques s'ouvrent en volet.
- Tutoriel : bulle réduite au titre sur téléphone (« Voir plus » pour le texte et l'aperçu) ; le rectangle du plan et la ligne de coupe sont éclairés pendant la démonstration ; le curseur se recale sur les boutons qui se déplacent (volet, fiche).
- Tutoriel sur téléphone : le volet des calques s'ouvre et se ferme au bon moment (bouton du panneau), le dossier Âge se déplie avant le choix du calque, le zoom laisse voir l'immeuble et la coupe entre la bulle et le volet ; le curseur vise exactement les boutons et un point situé dans l'emprise de l'immeuble.
- La fiche d'un bâtiment trouvé par la recherche a pour titre l'adresse recherchée (et non la première adresse du bâtiment), y compris dans le PDF.

### Corrigé
- Coupe : le profil du bâti LiDAR (et ses débords et le sous-sol) ne se dégrade plus quand on augmente la profondeur visible ; il est lu sur les points proches du plan, rechargés à pleine résolution quand la profondeur réduit le niveau de détail.
- Dépôt : les anciens fichiers produits (page, données, notice) qui traînaient à la racine de la branche principale sont retirés ; le site publié vient uniquement de la branche gh-pages. C'est là que figuraient les balises de référencement, jamais publiées par l'assemblage actuel.
- Cache des données : la version ajoutée aux adresses des fichiers dépend maintenant de leur contenu, et non de l'heure d'assemblage ; une republication de la page seule ne force plus les visiteurs à retélécharger les 7 Mo de données.
- Mesure et tracé de coupe : avec Maj, la direction verrouillée est celle du segment tel qu'il était affiché avant l'appui (et non celle du premier déplacement suivant), pour qu'un segment vertical reste vertical.
- Coupe : un bâtiment contenant le point A ou B de la coupe est désormais dessiné.

### Ajouté
- Appel à l'action « Demandez une étude de faisabilité » vers la page réhabilitation du site de l'agence, dans la fiche d'un bâtiment et en bas de la première page de la fiche PDF (lien suivi par utm_source=paris-graphie).
- Domaine propre paris-graphie.bouchaudarchitectes.com : essayé puis retiré le jour même (la page Wix qui intègre la carte ne s'affichait plus pendant la bascule) ; à reprendre plus tard.
- Mesure d'audience sans cookie ni identifiant (Cloudflare Web Analytics), limitée aux chargements de page.
- Lien partageable : l'adresse de la page suit la fiche ouverte (`?b=longitude,latitude` de l'immeuble, stable d'une mise à jour à l'autre, et `&c=` pour le calque affiché) ; bouton « Partager » dans la fiche (copie du lien, ou partage du téléphone).
- Coupe : calque « Profil du bâti (LiDAR, hachuré) » : silhouette réelle des bâtiments coupés d'après les points « bâtiment » du LiDAR HD, hachurée jusqu'au terrain, à l'écran et dans le PDF.
- Fiche PDF : « Potentiel de surélévation (indicatif) » pour chaque coupe sur rue : faîtage relevé (LiDAR HD, à défaut hauteur maximale Apur) comparé à l'enveloppe du PLU au même endroit, marge en mètres et en niveaux de 3 m ; avertissement en tête si l'immeuble est protégé.
- Référencement : description, balises de partage (Open Graph, image dédiée), données structurées et lien canonique publiés avec la page ; contenu lisible sans JavaScript ; `robots.txt` et `sitemap.xml`.
- Coupe : zoom et déplacement du dessin (boutons, Ctrl + molette ou pincement du pavé tactile, pincement à deux doigts sur téléphone et tablette, glisser une fois zoomé) ; la mesure reste à un doigt pendant que deux doigts zooment.
- Essai de design pour les clients de l'agence, activé par `?essai=1` (retiré par `?essai=0`) : accueil dépouillé avec un seul champ d'adresse, signature de l'agence, titres en minuscules et plus grands, gammes de couleurs dérivées de la charte (ocre pour l'ancien, bleus pour le récent ; hauteurs du sombre au clair), méthodes de calcul derrière un « i » dans la fiche, règles des gabarits masquées par défaut dans la coupe. Le design par défaut est inchangé.
- Batterie de tests de bout en bout (`tests/batterie.py`, 39 contrôles sur ordinateur et téléphone) à lancer avant une grosse modification.
- Mode `site` du robot : republication de la page seule sur les données en ligne, lancé automatiquement à chaque modification de l'interface.
- Contrôle du site dans un navigateur sans écran avant chaque publication (ordinateur et téléphone) : en cas d'erreur, rien n'est publié.
- Coupe : calque « Eau » schématique (voies d'eau du plan de voirie de la Ville coupées par la ligne, niveau relevé sur le profil RGE ALTI, fond non représenté), dans la fenêtre, le PDF et le DXF (calque EAU).
- Coupe : calque « PPRI (zones inondables) », masqué par défaut : zones réglementaires du PPRI de Paris en bande colorée au pied de la coupe (calque DXF PPRI_ZONES). Les cotes PHEC ne sont pas publiées en données ouvertes et ne sont pas tracées.
- Coupe : les points A et B du plan de repérage se font glisser dans l'axe de la coupe pour l'allonger ou la raccourcir (15 m minimum) ; la coupe et le LiDAR sont recalculés au relâcher.
- Mesure et tracé de coupe : Maj maintenue verrouille la direction du segment en cours (arrondie à l'horizontale, la verticale ou 45° si elle en est proche), comme dans un logiciel de dessin. Sur la carte et dans la fenêtre de coupe.
- Bouton « Plan » à la place de « DXF » : il se déplie en DXF (géoréférencé, Lambert 93) et PDF ; on choisit le format avant de tracer le rectangle.
- Plan en PDF vectoriel A3, aux couleurs de la carte (calque thématique, calques superposés affichés, Seine, limites, noms de rues et numéros), avec échelle, nord, légende et sources. Non géoréférencé.
- Fenêtre de coupe : export PDF vectoriel A3 à la place du SVG, nuage LiDAR compris (un point vectoriel par point LiDAR, opacité selon la profondeur), calques et profondeur affichés.
- Fiche PDF : les coupes sur rue sont désormais vectorielles.
- Coupe : bâtiments en blanc cassé (contour gris) au lieu de blocs gris, pour laisser voir le nuage LiDAR.
- Tutoriel avec démonstration sur le 65 bis rue La Fayette (projet de Bouchaud Architectes) : défilement et choix du calque de l'âge du bâti, zoom et ouverture de la fiche avec aperçu du PDF, plan PDF tracé avec aperçu, coupe tracée avec aperçu (LiDAR compris). La vue, le calque et la fiche d'origine sont rétablis à la fin.
- Notice pour les IA (`llms.txt`), description de la page et données structurées (WebApplication) pour les moteurs de recherche et les assistants, avec la consigne de citer Paris-graphie, Bouchaud Architectes, et les sources.

## 2026-11-26

### Ajouté
- Mesure dans la coupe : accroche aussi aux points LiDAR affichés (cercle), en tenant compte de la profondeur visible.
- Magnétisme pour la mesure et le tracé de coupe : accroche aux sommets et aux arêtes des bâtiments, et aux directions horizontale, verticale, parallèle ou perpendiculaire à la façade voisine et au segment précédent (à 5° près). Dans la fenêtre de coupe : sommets et arêtes du bâti, du terrain, des gabarits, du plan de repérage, et mesures horizontales ou verticales.
- Outil Mesure dans la barre en bas à droite : distances cumulées sur la carte, surface quand le tracé est refermé sur le premier point.
- Mesure au doigt : boutons Terminer, Effacer et Fermer dans le bandeau de mesure de la carte, et bouton Effacer dans la fenêtre de coupe (équivalents de la touche Échap sur téléphone et tablette).
- Outil Coupe : la mesure se fait en glissant d'un point à l'autre ; pendant la mesure, le dessin ne défile plus au doigt (on fait défiler la fenêtre en dehors du dessin).
- Outil Coupe : bouton Mesurer (distance, écart horizontal et vertical, pente, altitudes NVP sur la coupe ; distances sur le plan de repérage).
- Tutoriel des premières visites en 4 étapes (adresse et calques, fiche PDF, export DXF, coupe), avec un bouton Passer ; relançable depuis le lien « Tutoriel » en pied de panneau.
- Outil Coupe : gabarits-enveloppes du PLU bioclimatique en bordure de voie, selon la couleur et le type de trait des filets (ou selon la largeur de voie en l'absence de filet), plafond des hauteurs, limite de 15 m au-delà de la bande de 18 m, hauteur maximale constructible et estimation de la surface de nivellement d'îlot.
- Outil Coupe : largeur des voies mesurée perpendiculairement aux limites de parcelles, et non dans le sens de la coupe.
- Outil Coupe : arbres publics de la Ville de Paris lus en direct, avec une silhouette schématique selon le genre (fastigié, conique, parasol, pleureur, étalé, ovoïde), la hauteur et la circonférence relevées.
- Outil Coupe : légende détaillant le mode de calcul de chaque élément, et calques DXF séparés (gabarits, plafond, nivellement, voies, troncs, houppiers, essences).
- Outil Coupe : nuage de points LiDAR HD de l'IGN à 20 m de part et d'autre de la coupe, lu par morceaux directement depuis la Géoplateforme (format COPC), coloré par classe (sol, végétation, bâtiment, eau, pont), opaque à moins de 25 cm du plan de coupe puis de plus en plus transparent (50 % à 25 cm, presque rien à 20 m) et exporté en points dans le DXF, un calque par classe.
- Fiche PDF d'un bâtiment : une coupe par façade sur rue, perpendiculaire à la façade, de l'immeuble d'en face jusqu'au fond de la parcelle, avec les calques et la profondeur choisis dans la fenêtre Coupe.
- Outil Coupe : curseur de profondeur visible derrière le plan de coupe, de 10 cm à 150 m, appliqué au LiDAR, aux arbres, aux cotes et aux courbes ainsi qu'aux exports SVG et DXF ; rien n'est plus montré devant le plan (sens de vue indiqué sur le plan de repérage et sur la carte).
- Outil Coupe : plan de repérage sous la coupe, à la même échelle, trait de coupe horizontal et flèche du nord (aussi dans le DXF), et indicateur de chargement du LiDAR.
- Outil Coupe : règle de calcul écrite au-dessus de chaque gabarit (hauteur, couronnement, point d'attache).
- Outil Coupe : calques activables dans la fenêtre (terrain, bâti, arbres, cotes, voies, nivellement, gabarits, règles, plafond, etc.), mémorisés d'une coupe à l'autre ; les exports SVG et DXF ne contiennent que les calques affichés.
- Analyse d'adresses : suggestions à la saisie, y compris pour les adresses introuvables (fautes de frappe), et toutes les colonnes avec leur source. Lien GitHub à côté de l'API.
- Taux d'occupation apparent des bureaux (effectifs Sirene rapportés à la surface), intégré à l'indice de vacance. Méthodes de calcul expliquées dans la carte, l'API et le README.
- Mini-carte des statistiques par quartier.

### Modifié
- Tablettes : en portrait (jusqu'à 1024 px), mise en page à volet comme sur téléphone ; en paysage et sur ordinateur, l'immeuble recherché est centré dans l'espace libre entre le panneau et la fiche, et les boutons de zoom et de plein écran se décalent pour ne plus être cachés par la fiche ; boutons plus grands au doigt ; fenêtre de coupe avec calques sur plusieurs colonnes en largeur réduite.
- Fenêtre de coupe : calques, profondeur, outils et exports regroupés dans une barre latérale à gauche, comme sur la carte.
- Outil de mesure : icône de règle sur la carte et dans la coupe.
- Tutoriel : l'étape PDF zoome sur un immeuble, ouvre sa fiche pour montrer le bouton, puis revient à la vue d'ensemble.
- Boutons « DXF » et « Coupe » : texte plus petit et centré, qui ne déborde plus de la case.
- Calque des filets de hauteur : couleurs et hauteurs réelles en légende (au lieu des codes), type de trait dans l'infobulle, filet bleu marine (25 m) distingué.
- Indice de suspicion de vacance des bureaux : exclusion des lieux culturels, des lieux de culte, des hôtels, des propriétaires publics, des établissements publics industriels et commerciaux, des très grandes emprises (Grand Palais), des monuments historiques et des gares ferroviaires. Prise en compte des immeubles mixtes à dominante de bureaux, du retard de Sirene sur les livraisons récentes et du rattachement Sirene au numéro voisin.
- L'indice de vacance est rangé dans la section « Usages » de la fiche, où il figurait en double.
- README : démarche du projet, et section pour les IA et les développeurs.

### Retiré
- Critère « Bureaux probables », qui doublonnait de façon trompeuse la typologie Apur. La déduction reste utilisée en interne par l'indice de vacance.

## 2026-11-25

### Ajouté
- API ouverte (points d'accès `/adresse`, `/adresses`, `/voie`, `/sources`) et serveur MCP pour assistants IA, avec sources, dates d'extraction et producteur de chaque indicateur.
- Accès statique pour les IA (dossier `api/` et notice `llms.txt`).
- Analyse d'une liste d'adresses, avec export Excel.
- Mode avancé.
- Interdiction de louer selon l'étiquette DPE (loi Climat et résilience).
- Distance à pied aux stations de métro et de RER (itinéraire IGN), dans la fiche, le PDF et l'export des adresses.
- Indice de suspicion de vacance des bureaux (mode avancé), comptages Sirene par bâtiment, repérage des transformations de bureaux en logements.
- Propriétaires personnes morales (DGFiP) : fiche, critère, export, accès pour les IA.
- Fourchette de surface de plancher, histogramme des classes d'un critère, délais d'obtention des autorisations d'urbanisme.
- Mentions Bouchaud Architectes, contact et lien vers la page de présentation (carte, PDF, notice pour les IA, API, README).

### Modifié
- Projets de Bouchaud Architectes : trois calques séparés (en cours, livrés récents, livrés anciens).
- Couleurs de la carte reprises de la charte Bouchaud.
- L'histogramme n'est proposé que pour les critères ordonnés.

### Retiré
- Calque « Femmes illustres à Paris ».

## 2026-11-24

### Ajouté
- Projets de Bouchaud Architectes, relevés chaque semaine sur le site de l'agence : à Paris puis en Île-de-France (dézoom élargi), dont la Tour Légende à La Défense. Au survol : nom du projet, image de couverture, pôles du projet. Teinte selon l'état (en cours, livré, livré ancien).

## 2026-11-20

### Ajouté
- Maîtres d'ouvrage (Sitadel), avec les particuliers masqués, et architecte d'origine (Commission du Vieux Paris).

### Modifié
- Bâtiments en plusieurs parties (Arc de triomphe, tour Eiffel, etc.) : contours séparés au lieu de cours intérieures.
- Les toitures sont rangées avec les matériaux, l'arrondissement avec l'urbanisme, et la rubrique « Autres » disparaît.
- OpenStreetMap et Basilic ne sont actualisés qu'au passage trimestriel.

## 2026-11-19

### Ajouté
- « C'était Paris en 1970 » : carroyage du concours, avec lien vers les photos de chaque carré sur paris1970.fr.
- Femmes illustres à Paris : lieux, parcours et notices dans la fiche.
- Hébergement touristique : hôtels classés, meublés autorisés, densité Airbnb.
- Transports en commun (IDFM) : lignes, stations, accès, bus, et desserte dans la fiche.
- Voies réelles du métro et stations fermées, d'après OpenStreetMap.
- Lieux culturels (Basilic) et lieux de culte (OpenStreetMap).
- Recherche de calques tolérante aux fautes et aux synonymes.

## 2026-11-18

### Ajouté
- Mise à jour automatique des données par un robot GitHub Actions.
- Îlots de chaleur (LCZ, Cerema), îlots de fraîcheur (Ville de Paris) et canopée (Apur, 2021).

### Corrigé
- Emprise bâtie : le contour extérieur des bâtiments est correctement repéré.
- Cadastre : fichier Etalab récupéré en un seul téléchargement, avec repli sur l'IGN, sans bloquer la mise à jour en cas d'échec.

## 2026-11-17

### Ajouté
- Première mise en ligne de la carte sur GitHub Pages.
