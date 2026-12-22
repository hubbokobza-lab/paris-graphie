/* ---------- fiche PDF et ressources externes ---------- */
const SRC={
 quart:['Ville de Paris, « Quartiers administratifs », Open Data','https://opendata.paris.fr/explore/dataset/quartier_paris/'],
 voir:['Ville de Paris, « Plan de voirie » (trottoirs, terre-pleins, passages piétons), Open Data','https://opendata.paris.fr/explore/?q=plan-de-voirie'],
 cad:['DGFiP, plan cadastral, diffusé par l\'IGN (Parcellaire Express, Licence Ouverte)','https://geoservices.ign.fr/parcellaire-express-pci'],
 iris:['Insee et IGN, contours des IRIS (Licence Ouverte)','https://geoservices.ign.fr/contoursiris'],
 cadb:['DGFiP, bâti du plan cadastral, diffusé par Etalab (Licence Ouverte)','https://cadastre.data.gouv.fr/datasets/cadastre-etalab'],
 ignh:['IGN, Géoplateforme : photographies aériennes de 1950-1965 et 1965-1980 (BD ORTHO Historique), de 2000 à 2023 par périodes, et actuelles, carte de l\'état-major, cartes de 1906 et de 1950 (Licence Ouverte), affichées en direct depuis les serveurs de l\'IGN','https://remonterletemps.ign.fr/'],
 atl:['Michel Huard, Atlas historique de Paris (cartes calées automatiquement sur le plan actuel, précision indicative)','https://paris-atlas-historique.fr/'],
 apur:['Apur, « Emprise bâtie Paris », Open Data (licence ODbL)','https://www.apur.org/en/open-data-maps/open-data/built-areas-paris-and-metropolis-reading-urban-fabric'],
 ban:['Base Adresse Nationale (BAN)','https://adresse.data.gouv.fr/'],
 dvf:['DGFiP, « Demandes de valeurs foncières », géolocalisées par Etalab (Licence Ouverte ; aucune donnée nominative, réidentification interdite)','https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres-geolocalisees/'],
 calc:['Calcul de l\'outil à partir des données Apur (estimation indicative)',''],
 plu:['Ville de Paris, PLU bioclimatique, Open Data','https://opendata.paris.fr/explore/?q=plub'],
 pat:['Apur, couches « Patrimoine » (immeubles et périmètres protégés)','https://www.apur.org/en/open-data-maps/open-data/protected-heritage-paris-and-inner-suburbs-protected-areas-and-listed'],
 arch:['Ville de Paris, Référentiel archéologique de Paris','https://opendata.paris.fr/explore/dataset/referentiel-archeologique-de-paris/'],
 urb:['Ville de Paris, « Autorisations d\'Urbanisme - Historique » et « Dossiers récents d\'urbanisme »','https://opendata.paris.fr/explore/dataset/autorisations-durbanisme-h/'],
 cvp:['Ville de Paris, « Commission du Vieux Paris - Adresses instruites »','https://opendata.paris.fr/explore/dataset/commission-du-vieux-paris-adresses-instruites/'],
 gpu:['Géoportail de l\'urbanisme (État)','https://www.geoportail-urbanisme.gouv.fr/'],
 sup:['Géoportail de l\'urbanisme (État), servitudes d\'utilité publique versées par leurs gestionnaires (Licence Ouverte)','https://www.geoportail-urbanisme.gouv.fr/'],
 reg:['Ville de Paris, Portail des règles d\'urbanisme (PLU bioclimatique)','https://regles-urbanisme.paris.fr/plu-bioclimatique/'],
 wd:['Wikidata, propriété « architecte » (P84) des édifices, rattachés au bâtiment par leurs coordonnées (contributeurs de Wikidata, domaine public CC0 ; base collaborative, à vérifier)','https://www.wikidata.org/wiki/Property:P84'],
 acr:['Ministère de la Culture, « Liste des édifices labellisés Architecture contemporaine remarquable (ACR) » (Licence Ouverte)','https://www.data.gouv.fr/datasets/liste-des-edifices-labellises-architecture-contemporaine-remarquable-acr'],
 mer:['Ministère de la Culture, base Mérimée, « Immeubles protégés au titre des monuments historiques » (Licence Ouverte)','https://www.data.gouv.fr/datasets/immeubles-proteges-au-titre-des-monuments-historiques-2'],
 typ:['Apur, « Besoin théorique de chauffage et typologie au bâti », Open Data (licence ODbL)','https://opendata.apur.org/'],
 com:['Apur, « BDCOM 2017 », base des commerces et services en rez-de-chaussée, Open Data (licence ODbL)','https://opendata.apur.org/'],
 bdnb:['CSTB, Base de données nationale des bâtiments (BDNB open), dernier millésime publié (Licence Ouverte)','https://bdnb.io/'],
 dpe:['Ademe, diagnostics de performance énergétique, via la BDNB (Licence Ouverte)','https://data.ademe.fr/'],
 co2:['Calcul de l\'outil : surface de plancher estimée × seuil RE2020 « IC construction » 2025 des logements collectifs (650 kg CO₂e/m²) ; ordre de grandeur indicatif, pas une analyse de cycle de vie','https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000043936914'],
 moa:['SDES, base Sitadel, « Liste des permis de construire et autres autorisations d\'urbanisme » (maîtres d\'ouvrage personnes morales, depuis 2013, Licence Ouverte) ; sur le site public, les particuliers ne sont pas nommés','https://www.data.gouv.fr/datasets/liste-des-permis-de-construire-et-autres-autorisations-durbanisme'],
 cult:['Ministère de la Culture, « Base des lieux et équipements culturels (Basilic) » (Licence Ouverte)','https://www.data.gouv.fr/datasets/base-des-lieux-et-equipements-culturels-basilic'],
 culte:['© contributeurs OpenStreetMap, lieux de culte (licence ODbL)','https://www.openstreetmap.org/copyright'],
 boa0:['Bouchaud Architectes, projets publiés sur bouchaudarchitectes.com (relevé chaque semaine) ; les appartements sont placés sur leur rue, sans adresse précise','https://www.bouchaudarchitectes.com/'],
 boa1:['Bouchaud Architectes, projets publiés sur bouchaudarchitectes.com (relevé chaque semaine) ; les appartements sont placés sur leur rue, sans adresse précise','https://www.bouchaudarchitectes.com/'],
 boa2:['Bouchaud Architectes, projets publiés sur bouchaudarchitectes.com (relevé chaque semaine) ; les appartements sont placés sur leur rue, sans adresse précise','https://www.bouchaudarchitectes.com/'],
 osmm:['© contributeurs OpenStreetMap, voies ferrées du métro et du RER (licence ODbL) ; tracé indicatif, à vérifier auprès de la RATP et de la SNCF pour tout projet','https://www.openstreetmap.org/copyright'],
 tcf:['Île-de-France Mobilités, tracés du réseau ferré, gares et stations, accès (Licence Ouverte) et tracés des lignes de bus (source GTFS, ODbL)','https://data.iledefrance-mobilites.fr/'],
 hot:['Atout France, « Hébergements touristiques classés en France », géolocalisés par Paris-graphie à partir de la BAN','https://www.data.gouv.fr/datasets/hebergements-touristiques-classes-en-france'],
 cu:['Ville de Paris, « Registre des autorisations de changement d\'usage pour les meublés touristiques », Open Data (ODbL)','https://opendata.paris.fr/explore/dataset/registre-des-autorisations-de-changement-dusage-pour-les-meubles/'],
 abnb:['Inside Airbnb, relevé trimestriel des annonces de Paris (licence CC BY 4.0), agrégé par carré de 250 m : positions brouillées jusqu\'à 150 m par Airbnb, aucune annonce individuelle affichée','https://insideairbnb.com/paris/'],
 p70:['Bibliothèque historique de la Ville de Paris, fonds « C\'était Paris en 1970 » ; carroyage d\'après le projet This was Paris in 1970 (MIT) ; sites paris1970.fr et paris1970.jeantho.eu','https://paris1970.fr/'],
 lcz:['Cerema, « Cartographie des zones climatiques locales (LCZ) », aire urbaine de Paris, images SPOT 2022 (Licence Ouverte)','https://www.data.gouv.fr/datasets/cartographie-des-zones-climatiques-locales-lcz-des-93-territoires-de-plus-de-50-000-habitants-en-france'],
 veg:['Apur, « Hauteur de la végétation 2021 », Open Data (licence ODbL)','https://opendata.apur.org/'],
 frais:['Ville de Paris, « Îlots de fraîcheur » (espaces verts frais, équipements et activités), Open Data','https://opendata.paris.fr/explore/dataset/ilots-de-fraicheur-espaces-verts-frais/'],
 stat:['Ville de Paris, Direction de la voirie et des déplacements, « Stationnement sur voie publique - emprises », Open Data (licence ODbL) ; relevé non exhaustif, qui évolue vite : à vérifier sur place','https://opendata.paris.fr/explore/dataset/stationnement-sur-voie-publique-emprises/'],
 abus:['Île-de-France Mobilités, « Référentiel des arrêts : Arrêts » (Licence Ouverte), arrêts de bus','https://data.iledefrance-mobilites.fr/explore/dataset/arrets/'],
 gmob:['© les contributeurs d\'OpenStreetMap (licence ODbL) : abris voyageurs, feux tricolores, points d\'eau potable, toilettes publiques, et, dans les seules communes relevées en entier, lampadaires, bancs et corbeilles. Hauts-de-Seine : Département des Hauts-de-Seine, « Abribus sur la voirie départementale » et « Affichages publicitaires sur la voirie départementale » (Licence Ouverte)','https://www.openstreetmap.org/copyright'],
 ecl:['Ville de Paris, Direction de la voirie et des déplacements, « Éclairage public » et « Signalisation lumineuse tricolore » ; « Fontaines à boire » et « Toilettes publiques », Open Data (licence ODbL)','https://opendata.paris.fr/explore/dataset/eclairage-public/'],
 mobu:['Ville de Paris, Plan de voirie (Direction de la voirie et des déplacements) : abris voyageurs et points d\'arrêt, jardinières, bancs et corbeilles, kiosques, toilettes et panneaux publicitaires ; emplacements des panneaux d\'affichage (Direction de la démocratie, des citoyens et des territoires), Open Data (licence ODbL)','https://opendata.paris.fr/explore/?q=plan+de+voirie+mobiliers+urbains'],
 fcu:['France Chaleur Urbaine, « Tracés des réseaux de chaleur et de froid », data.gouv.fr (Licence Ouverte) ; tracés transmis par les exploitants (CPCU, Fraîcheur de Paris…), indicatifs : ils ne dispensent pas d\'une DT-DICT avant travaux','https://www.data.gouv.fr/datasets/traces-des-reseaux-de-chaleur-et-de-froid'],
 own:['DGFiP, fichiers des locaux et des parcelles des personnes morales (situation au 1er janvier), open data','https://data.economie.gouv.fr/explore/dataset/fichiers-des-locaux-et-des-parcelles-des-personnes-morales/'],
 sir:['Insee, base Sirene (stock du 01/11/2026)','https://www.data.gouv.fr/fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret/'],
 loy:['Encadrement des loyers : arrêtés préfectoraux, mis en base par Loyer Conforme (ODbL) et recoupés à Paris avec le jeu de la Ville','https://loyerconforme.com/open-data/'],
 cl:['Ministère chargé du logement et ANIL, « Carte des loyers » : indicateurs de loyers d\'annonce par commune (Licence Ouverte)','https://www.data.gouv.fr/fr/datasets/carte-des-loyers-indicateurs-de-loyers-dannonce-par-commune-en-2025/'],
 fisc:['DGFiP, « Fiscalité locale des particuliers » : taux de taxe foncière votés par commune (Licence Ouverte)','https://data.economie.gouv.fr/explore/dataset/fiscalite-locale-des-particuliers/'],
 tsb:['Taxe annuelle sur les bureaux en Île-de-France : tarifs et circonscriptions, BOFiP BOI-IF-AUT-50-20','https://bofip.impots.gouv.fr/bofip/593-PGP.html/identifiant=BOI-IF-AUT-50-20-20260506'],
 ener:['SDES, « Données locales de consommation d\'énergie » à l\'adresse : électricité, gaz, chaleur et froid (Licence Ouverte)','https://www.statistiques.developpement-durable.gouv.fr/donnees-locales-de-consommation-denergie'],
 gsol:['Apur, « Potentiel du gisement solaire brut du bâti », Open Data','https://opendata.apur.org/'],
 geor:['Géorisques (ministère chargé de l\'environnement, BRGM) : CASIAS, secteurs d\'information sur les sols, sites pollués, installations classées, argiles (Licence Ouverte)','https://www.georisques.gouv.fr/'],
 bruit:['État (DRIEAT Île-de-France), cartes de bruit stratégiques des grandes infrastructures routières et ferroviaires, 2022 (Licence Ouverte)','https://www.drieat.ile-de-france.developpement-durable.gouv.fr/'],
 filo:['Insee, Filosofi 2021, « Revenus, pauvreté et niveau de vie », données carroyées à 200 m','https://www.insee.fr/fr/statistiques/8735162'],
 proj:['Île-de-France Mobilités, « Projets de lignes » et « Projets d\'arrêts » (Licence Ouverte)','https://data.iledefrance-mobilites.fr/explore/dataset/projets_lignes_idf/'],
 ops:['Apur, base des projets : secteurs d\'opérations d\'aménagement à l\'étude ou en cours','https://www.apur.org/fr/geo-data'],
 bodacc:['DILA, Bulletin officiel des annonces civiles et commerciales (BODACC), procédures collectives et conciliations (Licence Ouverte)','https://www.bodacc.fr/'],
};

/* cartes du Grand Paris : sources équivalentes hors Paris ; les sources propres à Paris (sans lien) sortent de la liste */
if(GPX){Object.assign(SRC,{
 apur:['Apur, « Emprise bâtie Paris et petite couronne », Open Data (licence ODbL)','https://opendata.apur.org/'],
 urb:['SDES, base Sitadel, « Liste des permis de construire et autres autorisations d\'urbanisme » (Licence Ouverte)','https://www.statistiques.developpement-durable.gouv.fr/liste-des-permis-de-construire-et-autres-autorisations-durbanisme'],
 plu:['Géoportail de l\'urbanisme (État), PLU et PLUi en vigueur','https://www.geoportail-urbanisme.gouv.fr/'],
 typ:['Apur, « Typologie du bâti hors Paris », Open Data (licence ODbL)','https://opendata.apur.org/'],
 voir:['Trottoirs estimés : espace hors parcelles du plan cadastral (DGFiP, Etalab), moins la chaussée (IGN, BD TOPO, largeur de chaussée des tronçons de route), jusqu\'à 10 m du bord de chaussée','https://geoservices.ign.fr/bdtopo'],
 sir:['Insee, base Sirene (Métropole du Grand Paris)',SRC.sir[1]]});
 for(const k of ['quart','atl','arch','cvp','reg','com','cu','abnb','p70','frais','mobu','ecl'])if(SRC[k])SRC[k]=[SRC[k][0],''];}
else delete SRC.gmob;
let SRCD={};
const fd10=d=>d?d.slice(8,10)+'/'+d.slice(5,7)+'/'+d.slice(0,4):'';
function srcLabel(k){const d=SRCD[k];return SRC[k][0]+(d?', données extraites le '+fd10(d):'');}
function srcList(){return Object.keys(SRC).filter(k=>SRC[k][1]).map(k=>[srcLabel(k),SRC[k][1]]);}
const METH=/*METH*/[];   /* méthodologie : static/methodes.json, injectée à l'assemblage (step_site) */
function renderSrc(){const b=$('#srct');if(!b)return;b.innerHTML='<div style="margin-bottom:6px">Données ouvertes (licence ODbL ou Licence Ouverte selon le producteur). Date d\'extraction indiquée pour chaque source'+(SRCD._maj?' ; dernière mise à jour du site : '+fd10(SRCD._maj):'')+'.</div>'+srcList().map(x=>'<div style="margin:3px 0"><a href="'+esc(x[1])+'" target="_blank" rel="noopener">'+esc(x[0])+'</a></div>').join('');}
getJson('sources.json').then(j=>{SRCD=j||{};renderSrc();}).catch(()=>renderSrc());
function bldCenter(s){const wx=(bbox[4*s]+bbox[4*s+2])/2,wy=(bbox[4*s+1]+bbox[4*s+3])/2;return [H.lon0+wx/(H.q*111320*Math.cos(H.lat0*Math.PI/180))*H.q,H.lat0+wy/(H.q*110574)*H.q];}
function llToW(lo,la){return [(lo-H.lon0)*111320*Math.cos(H.lat0*Math.PI/180),(la-H.lat0)*110574];}
/* point de référence d'un bâtiment (lien ?b=, API) : le centre de son rectangle englobant s'il tombe dans le bâtiment,
   sinon le centre de son plus grand triangle (bâtiment en L, en U, à cour : le centre du rectangle tombe chez le voisin ou dans la cour) */
function bldPt(s){let wx=(bbox[4*s]+bbox[4*s+2])/2,wy=(bbox[4*s+1]+bbox[4*s+3])/2;
 if(pick(wx,wy)!==s){let best=0;for(let i=triS[s];i<triS[s+1];i+=3){const a=idx[i],b=idx[i+1],c=idx[i+2],ar=Math.abs((pos[2*b]-pos[2*a])*(pos[2*c+1]-pos[2*a+1])-(pos[2*c]-pos[2*a])*(pos[2*b+1]-pos[2*a+1]));
   if(ar>best){best=ar;wx=(pos[2*a]+pos[2*b]+pos[2*c])/3;wy=(pos[2*a+1]+pos[2*b+1]+pos[2*c+1])/3;}}}
 return [wx,wy];}
function bldLonLat(s){const [wx,wy]=bldPt(s);return [H.lon0+wx/(111320*Math.cos(H.lat0*Math.PI/180)),H.lat0+wy/110574];}
const OPD='https://opendata.paris.fr/explore/dataset/',
 dossUrl=n=>{const y=+(n.split(' ')[3]||0),rec=y>=24&&y<=40;return OPD+(rec?'dossiers-recents-durbanisme':'autorisations-durbanisme-h')+'/table/?q='+encodeURIComponent('"'+n+'"');},
 banUrl=(a,arr)=>'https://api-adresse.data.gouv.fr/search/?limit=1&q='+encodeURIComponent(GPX?a+' '+unitName(arr):a+' 750'+String(arr||0).padStart(2,'0')+' Paris');
let GARES=null;const GARESP=getJson('gares.json').then(v=>{GARES=v;return v;}).catch(()=>null);
// distance à pied (itinéraire piéton IGN Géoplateforme) vers les stations de métro et de RER les plus proches
const WALK={},w2ll=(x,y)=>[H.lon0+x/(111320*Math.cos(H.lat0*Math.PI/180)),H.lat0+y/110574];
async function walkFor(s){
 if(WALK[s])return WALK[s];await GARESP;if(!GARES)return null;
 const wx=(bbox[4*s]+bbox[4*s+2])/2,wy=(bbox[4*s+1]+bbox[4*s+3])/2,[lo,la]=w2ll(wx,wy);
 const C=GARES.filter(g=>/Métro|RER/.test(g[2])).map(g=>[Math.hypot(g[0]-wx,g[1]-wy),g]).sort((a,b)=>a[0]-b[0]).slice(0,4);
 const R=await Promise.all(C.map(async([d,g])=>{const [glo,gla]=w2ll(g[0],g[1]);
  try{const r=await fetch('https://data.geopf.fr/navigation/itineraire?resource=bdtopo-osrm&profile=pedestrian&optimization=shortest&start='+lo.toFixed(6)+','+la.toFixed(6)+'&end='+glo.toFixed(6)+','+gla.toFixed(6)+'&distanceUnit=meter&timeUnit=minute&getSteps=false&geometryFormat=polyline').then(r=>r.json());
   if(r&&r.distance>0)return {n:g[2],m:Math.round(r.distance),min:Math.max(1,Math.round(r.distance/75)),ok:1};}catch(e){}
  return {n:g[2],m:Math.round(d*1.3),min:Math.max(1,Math.round(d*1.3/75)),ok:0};}));
 R.sort((a,b)=>a.m-b.m);WALK[s]=R;return R;
}
const walkTxt=w=>w.n+' : '+nf.format(Math.round(w.m/10)*10)+' m à pied, environ '+w.min+' min'+(w.ok?'':' (estimation)');
const XTRA=[['tour.json','Hébergement touristique',null],['cult.json','Lieux culturels',null],['culte.json','Lieux de culte',null]];for(const x of XTRA)getJson(x[0]).then(v=>{x[2]=v;}).catch(()=>{});
let FEM=null;   // femmes illustres retirées de la carte (25/11/2026)
let P70=null;getJson('p70.json').then(v=>{P70=v;}).catch(()=>{});
function p70Of(lo,la){if(!P70)return null;const [a,b]=P70.d;for(const q of P70.s)if(la<=q[1]&&la>q[1]-a&&lo<=q[2]&&lo>q[2]-b)return q;return null;}
let VERG=null;getJson('vergue.json').then(v=>{VERG=v;}).catch(()=>{});
const ARKP='arko_default_67d426d4c0eab',ARKT='arko_default_64ca128917636';
const arkUrl=(base,P,G,q)=>base+'?'+[P+'--filtreGroupes[mode]=simple',P+'--filtreGroupes[op]=AND',P+'--filtreGroupes[groupes][0]['+G+'][op]=AND',P+'--filtreGroupes[groupes][0]['+G+'][q][]='+encodeURIComponent(q),P+'--from=0',P+'--resultSize=50'].map(x=>x.replace(/\[/g,'%5B').replace(/\]/g,'%5D')).join('&');
const archTopo=a=>arkUrl('https://archives.paris.fr/rechercher-et-consulter/faire-une-recherche-topographique',ARKT,'arko_default_64ca1320a6401',a.replace(/-/g,' '));
const archPhoto=v=>arkUrl('https://archives.paris.fr/rechercher-dans-les-collections-photographiques',ARKP,'arko_default_67d42ab0a5eaa',v.replace(/-/g,' '));
function vergNear(lo,la){if(!VERG)return [];const kx=111320*Math.cos(la*Math.PI/180),ky=110574;
 return VERG.map(v=>[Math.hypot((v[0]-lo)*kx,(v[1]-la)*ky),v]).filter(d=>d[0]<=80).sort((a,b)=>a[0]-b[0]).slice(0,6);}
const vergTitle=u=>u.replace(/^\d+\//,'').replace(/-\d{4}$/,'').replace(/-/g,' ');
function extLinks(s,A,U){
 const [lo,la]=bldLonLat(s),f5=v=>v.toFixed(5),ad0=A&&A[s]&&A[s][0],q=ad0?'ces sites n\'ont pas de lien direct vers un lieu : chercher « '+ad0+' » ou se repérer sur la carte':'';
 const L=[
  ['Remonter le temps (IGN) : cartes et photos aériennes anciennes','https://remonterletemps.ign.fr/comparer?lon='+f5(lo)+'&lat='+f5(la)+'&z=18'],
  ['Règlement du PLU bioclimatique (texte)',REGL],
  ['Zonage du PLU sur le Géoportail de l\'urbanisme, centré sur le bâtiment',gpuUrl(lo,la)],
  ['Cassini | Grand Paris (Apur) : plans historiques de 1728 à nos jours','https://www.apur.org/fr/geo-data/cassini-grand-paris-plans-historiques-1728-nos-jours'],
  ['Plan parcellaire de Paris en ligne (Ville de Paris, Vasserot et plans modernes)','https://www.paris.fr/pages/plans-donnees-et-documents-d-urbanisme-3708'],
  ['Plans cadastraux des immeubles de Paris 1809-1856 (Archives nationales)','https://www.data.gouv.fr/datasets/plans-cadastraux-des-immeubles-de-paris-1809-1856'],
  ['Plans d\'îlots Vasserot, projet Paris Time Machine','https://paris-timemachine.huma-num.fr/en/old-parcel-plans/'],
  ...(ad0?[['Archives de Paris, recherche à l\'adresse « '+ad0+' » : permis de construire, casier sanitaire, calepins du cadastre, sommier foncier (résultats à trier, la recherche inclut des adresses voisines)',archTopo(ad0)],
     ['Archives de Paris, photographies de la voie « '+ad0.replace(/^\d+\s*(bis|ter|quater|[a-z])?\s+/i,'')+' »',archPhoto(ad0.replace(/^\d+\s*(bis|ter|quater|[a-z])?\s+/i,''))]]
    :[['Photographies anciennes des Archives de Paris, recherche dans les collections','https://archives.paris.fr/rechercher-dans-les-collections-photographiques',q]]),
  ['Photographies de la Commission du Vieux Paris depuis 1916, carte interactive','https://fnp.huma-num.fr/adws/app/515ec27b-90ce-11ec-a660-af5a22dfde2b/',q],
  ...(()=>{const vn=vergNear(lo,la);return vn.length?vn.map(d=>['Photographie ancienne (Vergue) : '+vergTitle(d[1][3])+(d[1][2]>=1800?', '+d[1][2]:'')+', prise à '+Math.round(d[0])+' m','https://vergue.com/post/'+d[1][3]+'.html']):[['Photographies du Paris du XIXe siècle (Vergue), carte','https://vergue.com/carto-vergue-paris/','aucune photographie à moins de 80 m du bâtiment']];})(),
  ['OpenStreetMap','https://www.openstreetmap.org/?mlat='+f5(la)+'&mlon='+f5(lo)+'#map=19/'+f5(la)+'/'+f5(lo)],
  ['Google Maps','https://www.google.com/maps/search/?api=1&query='+f5(la)+','+f5(lo)]
 ];
 if(GPX)for(let i=L.length-1;i>=0;i--)if(/paris\.fr|Vasserot|immeubles de Paris|Vieux Paris|vergue\.com|Vergue|bioclimatique/i.test(L[i][0]+' '+L[i][1]))L.splice(i,1);
 if(U&&U.mh)for(const m of mhUniq(U.mh))if(m[2])L.unshift(['Notice Mérimée '+m[2]+' (base POP, ministère de la Culture)','https://www.pop.culture.gouv.fr/notice/merimee/'+encodeURIComponent(m[2])]);
 return L;
}
function extHtml(s,A,U){
 return '<h3>Cartes anciennes, archives, photos (liens externes)</h3>'+extLinks(s,A,U).map(l=>'<div class="dm" style="margin:2px 0"><a href="'+esc(l[1])+'" target="_blank" rel="noopener">'+esc(l[0])+'</a>'+(l[2]?'<div class="k" style="font-size:var(--fs-xs)">'+esc(l[2])+'</div>':'')+'</div>').join('')
  +'<div style="margin:12px 0 2px"><button type="button" class="pdfb fhb">Fiche de la parcelle, avec sources</button> <span id="pdfm" class="k"></span></div>';
}
function docModel(s,c){
 const ad=c.A&&c.A[s]||[],M=c.M||cardModel(s,{A:c.A,P:c.P,D:c.D,C:c.C,SR:c.SR,AT:c.atl,pg:c.pg});
 const sec=M.filter(x=>x.items.length).map(x=>({id:x.id,f:x.f,h:x.h+(x.n?' ('+nf.format(x.n)+')':''),items:x.items}));
 sec.push({id:'src',h:'Sources et licences',items:[{t:'Toutes les données proviennent de jeux de données ouverts (licence ODbL ou Licence Ouverte, selon le producteur). Les dossiers d\'urbanisme sont rattachés au bâtiment par leur adresse ou leur localisation : le rattachement est approximatif et ne remplace ni un extrait cadastral, ni une note de renseignements d\'urbanisme.',s:'',u:''},
  ...srcList().map(x=>({t:x[0],s:'',u:x[1]}))]});
 const PG=c.pg;if(PG){const pAd=[...new Set([...ad,...PG.S.flatMap(t=>PG.A[t]||[])])],T=pRows(PG);
  return {title:pAd[0]||'Parcelle '+pTxt(PG.id),sub:unitName(ARR[s])+' · '+pLab(PG),sec,pg:{lab:pLab(PG),ref:pTxt(PG.id),ct:PG.ct,n:PG.S.length,over:PG.over.length,main:s,T,adr:pAd}};}
 return {title:ad[0]||'Bâtiment sans adresse rattachée',sub:unitName(ARR[s])+(ad.length>1?' · '+(ad.length-1)+' autre'+(ad.length>2?'s':'')+' adresse'+(ad.length>2?'s':''):''),sec};
}

function captureParcel(s,PG){
 try{
  const sv={cx:view.cx,cy:view.cy,k:view.k},ss=sel,sm=mark;
  const fb=PG?PG.b:[bbox[4*s],bbox[4*s+1],bbox[4*s+2],bbox[4*s+3]],bw=fb[2]-fb[0],bh=fb[3]-fb[1];
  const cwC=Math.min(cv.width,Math.round(cv.height*1.5)),chC=Math.round(cwC/1.5);
  const cwCss=cwC/dpr;
  view.k=Math.max(.8,Math.min(8,cwCss*.5/Math.max(60,Math.max(bw,bh*1.5)*1.6)));
  view.cx=(fb[0]+fb[2])/2;view.cy=(fb[1]+fb[3])/2;sel=s;mark=null;
  render();
  const o=document.createElement('canvas');o.width=cwC;o.height=chC;const c=o.getContext('2d');
  const sx=Math.round((cv.width-cwC)/2),sy=Math.round((cv.height-chC)/2);
  c.fillStyle='#0f1a24';c.fillRect(0,0,cwC,chC);
  c.drawImage(cv,sx,sy,cwC,chC,0,0,cwC,chC);c.drawImage(lb,sx,sy,cwC,chC,0,0,cwC,chC);
  if(PG){const kk=view.k*dpr,X=x=>(x-view.cx)*kk+cv.width/2-sx,Y=y=>cv.height/2-(y-view.cy)*kk-sy;   /* parcelle (tirets) et bâtiments numérotés comme le tableau */
   if(PG.rs){c.beginPath();for(const a of PG.rs){for(let i=0;i<a.length;i+=2)i?c.lineTo(X(a[i]),Y(a[i+1])):c.moveTo(X(a[i]),Y(a[i+1]));c.closePath();}
    c.lineJoin='round';c.strokeStyle='rgba(15,26,36,.9)';c.lineWidth=5*dpr;c.stroke();c.strokeStyle='#fff';c.lineWidth=2.2*dpr;c.setLineDash([7*dpr,4*dpr]);c.stroke();c.setLineDash([]);}
   if(PG.S.length>1){c.font='600 '+Math.round(11*dpr)+'px Arial';c.textAlign='center';c.textBaseline='middle';
    PG.S.forEach((t,i)=>{const p=bldLabelPt(t),x=X(p[0]),y=Y(p[1]),r=8*dpr;c.beginPath();c.arc(x,y,r,0,6.2832);c.fillStyle='#fff';c.fill();c.strokeStyle='#0f1a24';c.lineWidth=1.2*dpr;c.stroke();c.fillStyle='#0f1a24';c.fillText(String(i+1),x,y+.5);});}}
  const url=o.toDataURL('image/jpeg',.86);
  const wm=cwCss/view.k;
  view.cx=sv.cx;view.cy=sv.cy;view.k=sv.k;sel=ss;mark=sm;render();
  return {url,w:cwC,h:chC,wm};
 }catch(e){return null;}
}

async function histCaptures(s,AT){
 const out=[];const cov=new Set(atlasOf(s,AT||[]).map(m=>m.n));
 const W_=560,H_=400,wm=380,k=W_/wm,cx=(bbox[4*s]+bbox[4*s+2])/2,cy=(bbox[4*s+1]+bbox[4*s+3])/2,X0=cx-wm/2,X1=cx+wm/2,Y0=cy-H_/k/2,Y1=cy+H_/k/2;
 for(const g of OVL)for(const o of g.items){
  if(!o.atlas||!cov.has(o.src))continue;
  let d;try{d=await loadOv(o);}catch(e){continue;}
  const cvs=document.createElement('canvas');cvs.width=W_;cvs.height=H_;const c=cvs.getContext('2d');
  c.fillStyle='#d9d6cf';c.fillRect(0,0,W_,H_);
  c.setTransform(k,0,0,-k,W_/2-cx*k,H_/2+cy*k);
  if(d.bg){const b=d.bg;c.beginPath();c.moveTo(b[0],b[1]);for(let i=2;i<8;i+=2)c.lineTo(b[i],b[i+1]);c.closePath();c.fillStyle=ATLBG;c.fill();}
  let nf_=0;for(let i=0;i<d.nc;i++)for(const C of d.cells.values())if(C.P[i]&&C.b[2]>=X0&&C.b[0]<=X1&&C.b[3]>=Y0&&C.b[1]<=Y1){c.fillStyle=o.cols[i];c.fill(C.P[i],'evenodd');nf_++;}
  if(!nf_){out.empty=(out.empty||[]).concat(o.n);continue;}
  c.setTransform(1,0,0,1,0,0);const X=x=>(x-cx)*k+W_/2,Y=y=>H_/2-(y-cy)*k;
  if(d.L){c.font='italic 12px '+ATLFONT;c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';
   for(const l of d.L){const x=X(l[0]),y=Y(l[1]);if(x<-40||x>W_+40||y<-10||y>H_+10)continue;c.lineWidth=3;c.strokeStyle='rgba(242,236,221,.9)';c.strokeText(l[2],x,y);c.fillStyle='#3a2c1c';c.fillText(l[2],x,y);}}
  c.beginPath();for(let e=edgS[s];e<edgS[s+1];e+=2){const a=edg[e],b=edg[e+1];c.moveTo(X(pos[2*a]),Y(pos[2*a+1]));c.lineTo(X(pos[2*b]),Y(pos[2*b+1]));}
  c.lineCap='round';c.strokeStyle='#fff';c.lineWidth=6;c.stroke();c.strokeStyle='#d0021b';c.lineWidth=3;c.stroke();
  c.beginPath();c.arc(W_/2,H_/2,Math.max(26,Math.hypot(bbox[4*s+2]-bbox[4*s],bbox[4*s+3]-bbox[4*s+1])*k/2+12),0,6.2832);c.strokeStyle='rgba(208,2,27,.85)';c.lineWidth=2;c.setLineDash([6,4]);c.stroke();c.setLineDash([]);
  c.fillStyle='rgba(255,255,255,.85)';c.fillRect(10,H_-28,120,20);c.fillStyle='#222';c.fillRect(16,H_-14,100*k,3);c.font='11px Arial';c.textAlign='left';c.fillText('100 m',20+100*k,H_-12);
  c.strokeStyle='#888';c.lineWidth=1;c.strokeRect(.5,.5,W_-1,H_-1);
  const m=AT.find(m=>m.n===o.src);
  out.push({url:cvs.toDataURL('image/jpeg',.85),w:W_,h:H_,cap:o.n,u:o.url||(m&&m.p[0][1])});
 }
 /* photographies aériennes de l'IGN : vue plus large (floues de près), l'immeuble dans le cercle ; quatre cartes au plus pour leur laisser la place */
 const emp=out.empty;out.length=Math.min(out.length,4);if(emp)out.empty=emp;
 const rlt='https://remonterletemps.ign.fr/';
 for(const id of PHOTOS){const o=OVO.find(o=>o.id===id);if(!o)continue;
  try{const im=new Image();im.crossOrigin='anonymous';await new Promise((r,j)=>{im.onload=r;im.onerror=j;setTimeout(j,12000);im.src=wmsUrl(o,cx,cy,PHWM,W_,H_);});
   const cvs=document.createElement('canvas');cvs.width=W_;cvs.height=H_;const c=cvs.getContext('2d'),kp=W_/PHWM;c.drawImage(im,0,0,W_,H_);
   c.beginPath();c.arc(W_/2,H_/2,Math.max(20,Math.hypot(bbox[4*s+2]-bbox[4*s],bbox[4*s+3]-bbox[4*s+1])*kp/2+10),0,6.2832);c.strokeStyle='#fff';c.lineWidth=4;c.stroke();c.strokeStyle='rgba(208,2,27,.9)';c.lineWidth=2;c.setLineDash([6,4]);c.stroke();c.setLineDash([]);
   c.fillStyle='rgba(255,255,255,.85)';c.fillRect(10,H_-28,60+200*kp,20);c.fillStyle='#222';c.fillRect(16,H_-14,200*kp,3);c.font='11px Arial';c.textAlign='left';c.fillText('200 m',20+200*kp,H_-12);
   c.strokeStyle='#888';c.lineWidth=1;c.strokeRect(.5,.5,W_-1,H_-1);
   out.push({url:cvs.toDataURL('image/jpeg',.85),w:W_,h:H_,cap:id==='phact'?'Aujourd\'hui':o.n.replace(/^\D+/,''),u:rlt,ign:1});}catch(e){}}
 return out;
}
/* ---------- coupes sur rue pour la fiche PDF : une par façade sur rue, de l'immeuble en face jusqu'au fond de la parcelle ---------- */
async function facadeCuts(s_){await loadLbl();
 const cad=await ovRings('cad');if(!cad)return [];
 const rs=[];let q=[],prev=-1;for(let e=edgS[s_];e<edgS[s_+1];e+=2){const a_=edg[e],b_=edg[e+1];if(a_!==prev){if(q.length)rs.push(q);q=[pos[2*a_],pos[2*a_+1]];}else q.push(pos[2*a_],pos[2*a_+1]);prev=b_;}if(q.length)rs.push(q);
 const inB=(x,y)=>pip(rs,x,y),parAt=(x,y)=>{for(const p of cad){if(x<p.b[0]||x>p.b[2]||y<p.b[1]||y>p.b[3])continue;if(pip(p.rs,x,y))return p;}return null;};
 const E_=[];for(const r of rs){const n=r.length;for(let i=0;i<n;i+=2){const j=(i+2)%n,x1=r[i],y1=r[i+1],x2=r[j],y2=r[j+1],l=Math.hypot(x2-x1,y2-y1);if(l<1.5)continue;
  const mx=(x1+x2)/2,my=(y1+y2)/2;let nx=-(y2-y1)/l,ny=(x2-x1)/l;if(inB(mx+nx*.5,my+ny*.5)){nx=-nx;ny=-ny;}
  if(parAt(mx+nx*2.5,my+ny*2.5)||parAt(mx+nx*5,my+ny*5))continue;E_.push({mx,my,nx,ny,l,a:Math.atan2(ny,nx)});}}
 const G_=[];for(const e of E_.sort((p,q)=>q.l-p.l)){const g=G_.find(g=>{let d=Math.abs(g.a-e.a);d=Math.min(d,2*Math.PI-d);return d<25*Math.PI/180;});if(g){g.L+=e.l;g.sx+=e.nx*e.l;g.sy+=e.ny*e.l;}else G_.push({e,a:e.a,L:e.l,sx:e.nx*e.l,sy:e.ny*e.l});}
 const out=[];
 for(const g of G_.filter(g=>g.L>=3).sort((p,q)=>q.L-p.L).slice(0,3)){const k=Math.hypot(g.sx,g.sy)||1,nx=g.sx/k,ny=g.sy/k,{mx,my}=g.e;
  let w=null;for(let d=.5;d<=100;d+=.5)if(parAt(mx+nx*d,my+ny*d)&&parAt(mx+nx*(d+1),my+ny*(d+1))){w=d;break;}
  const own=parAt(mx-nx*1,my-ny*1);let p_=30;if(own){for(let d=1;d<=200;d+=.5)if(parAt(mx-nx*d,my-ny*d)!==own){p_=d;break;}}
  const A=[mx+nx*Math.min(110,(w||25)+12),my+ny*Math.min(110,(w||25)+12)],B=[mx-nx*(p_+5),my-ny*(p_+5)];
  let st='',bd=300;const px=mx+nx*(w||10)/2,py=my+ny*(w||10)/2;if(LBL)for(const l of LBL.s||[]){const dx=l[0]-px,dy=l[1]-py,dn=Math.abs(dx*nx+dy*ny),da=Math.abs(-dx*ny+dy*nx);if(dn<(w||10)/2+6&&da<bd){bd=da;st=l[3];}}
  out.push({A,B,w,p:p_,L:g.L,st});}
 return out;}
async function svgJpeg(svg){const vb=svg.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/),w=+vb[1],h=+vb[2],img=new Image(),u=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
 await new Promise((r,j)=>{img.onload=r;img.onerror=()=>j(new Error('rendu de la coupe'));img.src=u;});const k=Math.min(2.2,2600/w),c=document.createElement('canvas');c.width=Math.round(w*k);c.height=Math.round(h*k);
 const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);g.drawImage(img,0,0,c.width,c.height);URL.revokeObjectURL(u);return {url:c.toDataURL('image/jpeg',.86),w:c.width,h:c.height};}
/* secteurs du marché des bureaux, pour la fiche PDF seulement :
   QCA d'après la couche « Quartiers d'affaires internationaux » du SDRIF-E (Institut Paris Region, tracée d'après le QCA de l'Apur, précision de l'ordre de 100 m) ;
   pôles de marché selon le découpage usuel des études de bureaux, par arrondissement ; triangle d'or : appellation d'usage, périmètre indicatif tracé par Paris-graphie */
const QCA_P=[[2.31027,48.86861],[2.31155,48.86988],[2.3223,48.86687],[2.34082,48.86096],[2.34418,48.86698],[2.34262,48.87013],[2.34279,48.87049],[2.34342,48.87209],[2.34296,48.8735],[2.34099,48.87494],[2.34019,48.8759],[2.33918,48.8769],[2.33704,48.87657],[2.33561,48.87687],[2.33284,48.87682],[2.33225,48.87635],[2.32394,48.8753],[2.32108,48.88239],[2.30086,48.87866],[2.2994,48.87975],[2.29973,48.88044],[2.29517,48.88389],[2.28337,48.87723],[2.28702,48.86312],[2.29169,48.86063],[2.29416,48.86248],[2.29668,48.86334],[2.30092,48.86411],[2.30189,48.86466],[2.31025,48.86488]];
const TRI_P=[[2.30160,48.86440],[2.30060,48.87160],[2.30960,48.86925]];
const QCA_SRC=['Institut Paris Region, SDRIF-E, « Quartiers d\'affaires internationaux » (d\'après le QCA de l\'Apur, Licence Ouverte)','https://www.data.gouv.fr/datasets/687889608cb9dd397034b430'];
function secteurBureaux(lo,la){
 const kx=111320*Math.cos(la*Math.PI/180),ky=110574,P=R=>R.map(c=>[(c[0]-lo)*kx,(c[1]-la)*ky]);
 const inP=R=>{let c=false;for(let i=0,j=R.length-1;i<R.length;j=i++){const [xi,yi]=R[i],[xj,yj]=R[j];if((yi>0)!==(yj>0)&&0<(xj-xi)*(0-yi)/(yj-yi)+xi)c=!c;}return c;};
 const dist=R=>{let m=1e9;for(let i=0,j=R.length-1;i<R.length;j=i++){const [x1,y1]=R[j],[x2,y2]=R[i],dx=x2-x1,dy=y2-y1,t=Math.max(0,Math.min(1,-(x1*dx+y1*dy)/(dx*dx+dy*dy||1)));m=Math.min(m,Math.hypot(x1+t*dx,y1+t*dy));}return m;};
 const q=P(QCA_P),t=P(TRI_P),iq=inP(q),dq=dist(q),it=inP(t)||dist(t)<35;
 return {qca:iq&&dq>=90?'in':dq<90?'bord':'out',tri:it};}
function poleMarche(a){a=+a;return [1,2,8,9,16,17].includes(a)?'Paris Centre Ouest':[3,4,10,11].includes(a)?'Paris 3-4-10-11':[5,6,7].includes(a)?'Paris 5-6-7':[12,13].includes(a)?'Paris 12-13':[14,15].includes(a)?'Paris 14-15':[18,19,20].includes(a)?'Paris 18-19-20':'';}
/* ---------- fiche PDF au format présentation (16:9) : présentation projetable, puis dossier détaillé avec un lien par source ---------- */
async function makePdf(M_,IMG,HIST,COUP){
 const VGS={gs:new Set([100]),a(al){const k=Math.max(0,Math.min(100,Math.round(al*100)));this.gs.add(k);return '/G'+k+' gs ';}};
 const PW=960,PH=540,MX=60,pages=[];let cur;
 const FA=(PDFA&&PDFA.F)||null,LOGO=PDFA&&PDFA.logo;
 const CP={'€':'\x80','…':'\x85','‘':'\x91','’':'\x92','“':'\x93','”':'\x94','•':'\x95','–':'\x96','—':'\x97','œ':'\x9c','Œ':'\x8c','≈':'~','→':'\xbb','↗':'\xbb','·':'\xb7','₂':'2','≥':'>','≤':'<','′':"'",'″':'"'};   /* prime (A′, minutes d'angle) : absent de la police du PDF, rendu par l'apostrophe droite */
 const enc1=t=>String(t).replace(/[\r\n\t]+/g,' ').replace(/[   ]/g,' ').replace(/[\s\S]/g,c=>{const k=c.charCodeAt(0);if(k<128)return c;if(k<256)return c;return CP[c]||'?';});
 const esc=t=>t.replace(/[\\()]/g,c=>'\\'+c);
 const g=document.createElement('canvas').getContext('2d');
 /* polices : L = Inter Display Light, R = Inter, B = Inter SemiBold ; repli Helvetica si le fichier des polices manque */
 const FN={L:FA?'/FL':'/F1',R:FA?'/FR':'/F1',B:FA?'/FB':'/F2'};
 const SUP={'²':'2','³':'3','¹':'1'};
 const wid=(t,f,sz)=>{t=window.pgTr(String(t));const e=enc1(t);if(FA){const W=FA[f].w;let w=0;for(let i=0;i<e.length;i++){const ch=e[i],sp=SUP[ch],k=(sp||ch).charCodeAt(0);w+=(k>=32&&k<256?W[k-32]:500)*(sp?.62:1);}return w*sz/1000;}g.font=(f==='B'?'bold ':'')+sz+'px Arial, Helvetica, sans-serif';return g.measureText(e).width;};
 const rgb=h=>{const v=parseInt(h.slice(1),16);return [(v>>16&255)/255,(v>>8&255)/255,(v&255)/255].map(x=>x.toFixed(3)).join(' ');};
 const C={nuit:'#0d1722',bleu:'#1a486a',bleu2:'#52758e',gris:'#c1ced7',fond:'#f9fafb',cuivre:'#c08b52',trait:'#dbe3e9',clair:'#9fb6c8',note:'#eef3f6',txt:'#33536b',src:'#6f8aa0'};
 const Y=yt=>PH-yt;
 const newPage=bg=>{cur={ops:[],ln:[],bg};pages.push(cur);cur.ops.push(rgb(bg||C.fond)+' rg 0 0 '+PW+' '+PH+' re f');return cur;};
 const rect=(x,yt,w,h,col,al)=>cur.ops.push('q '+rgb(col)+' rg '+(al!=null?VGS.a(al):'')+x.toFixed(2)+' '+Y(yt+h).toFixed(2)+' '+w.toFixed(2)+' '+h.toFixed(2)+' re f Q');
 const hline=(x,yt,w,col,lw)=>cur.ops.push('q '+rgb(col)+' RG '+(lw||.6)+' w '+x.toFixed(2)+' '+Y(yt).toFixed(2)+' m '+(x+w).toFixed(2)+' '+Y(yt).toFixed(2)+' l S Q');
 const link=(x,yt,w,h,u)=>{if(u)cur.ln.push([x,Y(yt+h),x+w,Y(yt),u]);};
 /* texte : yt = ligne de base mesurée depuis le haut ; tr = interlettrage en points */
 const text=(x,yt,t,f,sz,col,o={})=>{t=window.pgTr(String(t));const e=enc1(t);let w=wid(t,f,sz)+(o.tr?o.tr*e.length:0),xx=o.al==='r'?x-w:o.al==='c'?x-w/2:x;
  const segs=FA?e.split(/([²³¹])/):[e.replace(/[²³¹]/g,c=>c)];let tj='';for(const sg of segs){if(!sg)continue;if(FA&&SUP[sg])tj+=FN[f]+' '+(sz*.62).toFixed(2)+' Tf '+(sz*.36).toFixed(2)+' Ts ('+SUP[sg]+') Tj '+FN[f]+' '+sz+' Tf 0 Ts ';else tj+='('+esc(sg)+') Tj ';}
  cur.ops.push('BT '+FN[f]+' '+sz+' Tf '+(o.tr||0)+' Tc 0 Ts '+rgb(col)+' rg '+xx.toFixed(2)+' '+Y(yt).toFixed(2)+' Td '+tj+'ET');if(o.u)link(xx,yt-sz*.8,w,sz*1.05,o.u);return w;};
 function wrap(t,f,sz,w){t=window.pgTr(String(t));const out=[];let l='';for(const word of String(t).split(/\s+/)){if(!word)continue;const c=l?l+' '+word:word;if(wid(c,f,sz)<=w){l=c;continue;}if(l)out.push(l);if(wid(word,f,sz)>w){let p='';for(const ch of word){if(wid(p+ch,f,sz)>w){out.push(p);p=ch;}else p+=ch;}l=p;}else l=word;}if(l)out.push(l);return out;}
 const para=(x,yt,t,f,sz,col,w,ld,o={})=>{let L=wrap(t,f,sz,w);if(o.max&&L.length>o.max){L=L.slice(0,o.max);L[o.max-1]=L[o.max-1].replace(/\s*\S*$/,'')+'…';}L.forEach((l,i)=>text(x,yt+i*ld,l,f,sz,col,{u:o.u}));return L.length*ld;};
 /* légende au fil du texte : groupes [titre, [[couleur, libellé, forme]]] ; forme 'line' ou 'line:tirets' pour un trait, sinon un aplat ; max lignes ; renvoie la hauteur utilisée */
 const lgd=(x,yt,w,G,o={})=>{const sz=o.sz||6.5,lh=o.lh||10,max=o.max||3;let cx=x,ln=0;
  const fit=n=>{if(cx>x&&cx+n>x+w){ln++;cx=x;}return ln<max;};
  out:for(const [ti,its] of G||[]){if(!its.length)continue;const T=String(ti||'').toUpperCase(),tw=T?wid(T,'B',sz-.5)+.8*T.length+7:0;
   for(let i=0;i<its.length;i++){const [cl,lab,shape]=its[i],lw=13+wid(lab,'R',sz)+11;
    if(!fit((i?0:tw)+lw)){text(x+w,yt+(max-1)*lh,'…','R',sz,C.bleu2,{al:'r'});break out;}
    const yy=yt+ln*lh;if(!i&&T){text(cx,yy,T,'B',sz-.5,C.bleu2,{tr:.8});cx+=tw;}
    const k=vCol(cl)||[.5,.5,.5,1];
    cur.ops.push(/^line/.test(shape||'')?'q '+vRGB(k)+' RG 1.3 w '+(shape.includes(':')?'['+shape.split(':')[1]+'] 0 d ':'')+cx.toFixed(2)+' '+Y(yy-2.3).toFixed(2)+' m '+(cx+10).toFixed(2)+' '+Y(yy-2.3).toFixed(2)+' l S Q':'q '+vRGB(k)+' rg '+rgb(C.clair)+' RG .3 w '+cx.toFixed(2)+' '+Y(yy).toFixed(2)+' 9 5.5 re B Q');
    text(cx+13,yy,lab,'R',sz,C.txt);cx+=lw;}}
  return (Math.min(ln,max-1)+1)*lh;};
 /* légende commune à plusieurs coupes : les calques de l'une ou de l'autre, sans doublon */
 const coupLeg=cs=>{const G=[];for(const c of cs)for(const [g,its] of c.leg||[]){let e=G.find(x=>x[0]===g);if(!e)G.push(e=[g,[]]);for(const it of its)if(!e[1].some(x=>x[1]===it[1]))e[1].push(it);}return G;};
 const kick=(x,yt,t,col)=>text(x,yt,t.toUpperCase(),'B',7,col||C.bleu2,{tr:1.6});
 const ADR=M_.title,dexp=new Date().toLocaleDateString('fr-FR');
 const foot=(n)=>{hline(MX,PH-34,PW-2*MX,C.trait);const fw=text(MX,PH-20,'PARIS-GRAPHIE','B',6.5,C.bleu,{tr:1.4,u:SITEB});text(MX+fw+10,PH-20,ADR,'R',7.5,C.bleu2);text(PW-MX,PH-20,String(n),'R',7.5,C.bleu2,{al:'r'});};
 /* lecture des rubriques de la fiche : « Libellé : valeur » */
 const items=[].concat(...M_.sec.map(S_=>S_.items.map(i=>Object.assign({sec:S_.id},i))));
 const kv=pre=>{const i=items.find(i=>i.t.startsWith(pre+' : '));return i?{v:i.t.slice(pre.length+3),u:i.u,s:i.s}:null;};
 const prod=s=>{if(!s)return '';const m=s.match(/^([^,«(]+)/);return (m?m[1]:s).trim().replace(/\s+$/,'');};
 const dOf=s=>{const m=s&&s.match(/extraites le (\d\d\/\d\d\/\d{4})/);return m?m[1]:'';};
 const SITE='https://paris-graphie.bouchaudarchitectes.com/';
 const sIdx=PCTX&&PCTX.s,ll=sIdx!=null?bldLonLat(sIdx):null,SITEB=ll?SITE+'?b='+ll[0].toFixed(6)+','+ll[1].toFixed(6):SITE;
 const SB=ll?secteurBureaux(ll[0],ll[1]):null,ARRN=sIdx!=null&&ARR[sIdx]?ARR[sIdx]:null,POLE=ARRN?poleMarche(ARRN):'';
 const SECT=!SB?'':SB.tri?'Triangle d\'or, QCA':SB.qca==='in'?'QCA':SB.qca==='bord'?'En limite du QCA':'';
 const SECTL=[POLE,SB&&SB.tri?'Quartier central des affaires (QCA), dans le triangle d\'or (appellation d\'usage, périmètre indicatif)':SB&&SB.qca==='in'?'Quartier central des affaires (QCA)':SB&&SB.qca==='bord'?'En limite du quartier central des affaires (QCA) : le périmètre publié est précis à une centaine de mètres':POLE==='Paris Centre Ouest'?'Hors QCA':''].filter(Boolean).join(' · ');
 /* images (XObjects) : nom -> {bin,w,h} */
 const XO={};const img=(nm,o)=>{if(!o)return;if(!XO[nm])XO[nm]=o;};
 const b64=u=>atob(u.split(',')[1]);
 if(IMG)img('Im1',{bin:b64(IMG.url),w:IMG.w,h:IMG.h});if(LOGO)img('Lg',LOGO);(HIST||[]).forEach((h,i)=>img('Ih'+i,{bin:b64(h.url),w:h.w,h:h.h}));
 /* image recadrée pour couvrir un cadre */
 const cover=(nm,x,yt,w,h,fx,fy)=>{const o=XO[nm];if(!o)return;const k=Math.max(w/o.w,h/o.h),iw=o.w*k,ih=o.h*k,ix=x-(iw-w)*(fx??.5),iy=yt-(ih-h)*(fy??.5);
  cur.ops.push('q '+x.toFixed(2)+' '+Y(yt+h).toFixed(2)+' '+w.toFixed(2)+' '+h.toFixed(2)+' re W n '+iw.toFixed(2)+' 0 0 '+ih.toFixed(2)+' '+ix.toFixed(2)+' '+Y(iy+ih).toFixed(2)+' cm /'+nm+' Do Q');};
 const pill=(x,yt,w,h,col)=>{const r=h/2,k=.5523*r,x0=x,x1=x+w,y0=Y(yt+h),y1=Y(yt),cy=(y0+y1)/2;
  cur.ops.push('q '+rgb(col)+' RG 0.9 w '+[x0+r,y0,'m',x1-r,y0,'l',x1-r+k,y0,x1,cy-k,x1,cy,'c',x1,cy+k,x1-r+k,y1,x1-r,y1,'c',x0+r,y1,'l',x0+r-k,y1,x0,cy+k,x0,cy,'c',x0,cy-k,x0+r-k,y0,x0+r,y0,'c','S Q'].map(v=>typeof v==='number'?v.toFixed(2):v).join(' '));};
 /* coupes : les beiges clairs (sol, profondeur visible) passent au gris-bleu de la charte */
 const coupeOps=(c,box)=>c.vec(VGS,box).ops.replace(/(\d?\.\d+|1|0) (\d?\.\d+|1|0) (\d?\.\d+|1|0) (rg|RG)/g,(m,a,b,c_,op)=>{a=+a;b=+b;c_=+c_;return (a>=.88&&c_>=.7&&a-c_>.04&&a>=b&&b>=c_)?(op==='rg'?'0.875 0.902 0.922 rg':'0.760 0.808 0.843 RG'):m;});
 /* image de carte recadrée et fondue dans le bleu nuit (dégradé calculé dans l'image : pas de bandes à l'écran) */
 const fade=async(url,w,h,side)=>{const im=new Image();await new Promise((r,j)=>{im.onload=r;im.onerror=j;im.src=url;});const k=2,cv=document.createElement('canvas');cv.width=Math.round(w*k);cv.height=Math.round(h*k);const c=cv.getContext('2d');
  const sc=Math.max(cv.width/im.width,cv.height/im.height),iw=im.width*sc,ih=im.height*sc;c.drawImage(im,(cv.width-iw)/2,(cv.height-ih)/2,iw,ih);
  const gr=c.createLinearGradient(0,0,cv.width,0),N='13,23,34';if(side==='l'){gr.addColorStop(0,'rgba('+N+',.96)');gr.addColorStop(.18,'rgba('+N+',.6)');gr.addColorStop(.45,'rgba('+N+',0)');}else{gr.addColorStop(0,'rgba('+N+',.95)');gr.addColorStop(.6,'rgba('+N+',.35)');gr.addColorStop(1,'rgba('+N+',.3)');}
  c.fillStyle=gr;c.fillRect(0,0,cv.width,cv.height);const u=cv.toDataURL('image/jpeg',.88);return {bin:atob(u.split(',')[1]),w:cv.width,h:cv.height};};
 if(IMG){try{XO.Cv=await fade(IMG.url,PW-430,PH,'l');XO.Ce=await fade(IMG.url,300,PH,'r');}catch(e){}}

 /* ===== 1. couverture ===== */
 newPage(C.nuit);
 if(XO.Cv)cover('Cv',430,0,PW-430,PH);else if(IMG)cover('Im1',430,0,PW-430,PH);
 const mA=ADR.match(/^(\d+\s?(?:bis|ter|quater|[A-Z])?)\s+(.*)$/i),NUM=mA?mA[1]:'',VOIE=mA?mA[2]:ADR;
 text(MX,72,'PARIS·GRAPHIE','B',8,'#cfdbe5',{tr:3.2});
 let yy=190;if(NUM){text(MX-4,yy,NUM,'L',88,'#ffffff');yy+=46;}
 const vl=wrap(VOIE.charAt(0).toUpperCase()+VOIE.slice(1),'R',28,360);vl.forEach((l,i)=>text(MX,yy+i*32,l,'R',28,'#ffffff'));yy+=vl.length*32;
 const QU=kv('Quartier administratif');
 text(MX,yy+6,M_.sub.replace(/^Paris (\d+)e/,'Paris $1e')+(QU?' · '+QU.v.replace(/\s*\(.*$/,''):'')+(SECT&&SECT!=='En limite du QCA'?' · '+SECT:''),'R',10.5,C.clair);
 rect(MX,yy+24,34,1.6,C.cuivre);
 if(LOGO){const lw=128;cur.ops.push('q '+lw+' 0 0 '+(lw*LOGO.h/LOGO.w).toFixed(2)+' '+(MX-14)+' '+Y(PH-106+lw*LOGO.h/LOGO.w).toFixed(2)+' cm /Lg Do Q');link(MX,PH-106,lw-20,30,'https://www.bouchaudarchitectes.com/');}
 text(MX,PH-56,(M_.pg?'Fiche parcelle':'Fiche immeuble')+' établie le '+dexp+' à partir des données ouvertes','R',7.5,'#8ea6b8');
 text(MX,PH-44,'paris-graphie.bouchaudarchitectes.com','R',7.5,'#8ea6b8',{u:SITEB});

 /* ===== 2. l'immeuble en bref ===== */
 let pn=1;
 /* ===== 2. la parcelle : tous ses bâtiments (fiche parcelle) ===== */
 if(M_.pg){const G=M_.pg,T=G.T,h1=v=>v.toFixed(1).replace('.',',');
  const head=suite=>{newPage();pn++;kick(MX,62,'La parcelle en bref');text(MX,96,'Parcelle '+G.ref+(suite?' (suite)':''),'B',24,C.bleu);text(MX,124,(G.ct?nf.format(G.ct)+' m², ':'')+G.n+' bâtiment'+(G.n>1?'s':'')+(T.an0?', construit'+(G.n>1?'s':'')+' '+(T.an0===T.an1?'vers '+T.an0:'entre '+T.an0+' et '+T.an1):''),'R',suite?14:18,C.bleu2);};
  head(false);
  const TL=[[G.ct?nf.format(G.ct)+' m²':'—','Surface de la parcelle (cadastre)'],[nf.format(T.emp)+' m²','Emprise bâtie'+(T.ces!=null?', '+Math.round(T.ces*100)+' % de la parcelle':'')],['≈ '+nf.format(Math.round(T.sdp/10)*10)+' m²','Surface de plancher estimée (somme des bâtiments)'],[h1(T.hx)+' m','Hauteur maximale (Apur)']];
  TL.forEach((t,i)=>{const x=MX+(i%2)*180,yt=150+Math.floor(i/2)*76;hline(x,yt,160,C.trait);text(x,yt+30,t[0],'L',22,C.bleu);para(x,yt+46,t[1],'R',8,C.bleu2,160,10,{max:2});});
  if(IMG){const LG=IMG.lg&&IMG.lg.length?IMG.lg:null,bx=430,by=60,bw=PW-MX-bx,bh=LG?208:250;cover('Im1',bx,by,bw,bh);if(LG)lgd(bx,by+bh+24,bw,LG,{max:4});cur.ops.push('q '+rgb(C.trait)+' RG .6 w '+bx+' '+Y(by+bh)+' '+bw+' '+bh+' re S Q');
   text(bx,by+bh+12,'Parcelle en tirets ; petits numéros : adresses'+(G.n>1?' ; numéros cerclés : bâtiments du tableau':''),'R',7,C.bleu2);}
  const CO=[[MX,'N°',22],[MX+22,'Bâtiment',300],[MX+330,'Construction',70],[MX+405,'Niveaux',50],[MX+460,'Hauteur médiane / max.',120],[MX+590,'Emprise',70],[MX+665,'Surface de plancher estimée',175]];
  let ty=G.n>1||!IMG?336:336;const rowH=15,th=()=>{for(const [x,l] of CO)text(x,ty,l,'B',7.5,C.bleu2);ty+=6;hline(MX,ty,PW-2*MX,C.trait);ty+=12;};th();
  T.R.forEach((r,i)=>{if(ty>PH-60){foot(pn);head(true);ty=160;th();}
   const v=[String(r.n),(r.adr||'Sans adresse')+(r.ext.length?' (déborde sur '+r.ext.join(', ')+')':''),r.an?String(r.an):'—',String(r.niv),h1(r.hm)+' / '+h1(r.hx)+' m',nf.format(r.emp)+' m²','≈ '+nf.format(Math.round(r.sdp/10)*10)+' m²'];
   CO.forEach(([x,,w],k)=>{if(k===1)para(x,ty,v[k],'R',8,C.txt,w-8,10,{max:1});else text(x,ty,v[k],k===0?'B':'R',8,C.txt);});ty+=4;hline(MX,ty,PW-2*MX,C.trait,.3);ty+=rowH-4;});
  ty+=6;if(ty>PH-70){foot(pn);head(true);ty=160;}
  para(MX,ty,'Chaque bâtiment (emprise Apur) est rattaché à la parcelle cadastrale qui couvre la plus grande part de son emprise : un débord de dessin sur une parcelle voisine ne change pas ce rattachement.'+(G.over?' '+G.over+' bâtiment'+(G.over>1?'s':'')+' de parcelles voisines empiète'+(G.over>1?'nt':'')+' sur celle-ci et reste'+(G.over>1?'nt':'')+' rattaché'+(G.over>1?'s':'')+' à '+(G.over>1?'leur':'sa')+' parcelle principale.':'')+' Surfaces de plancher estimées d\'après l\'emprise et le nombre de niveaux (calcul Paris-graphie). Les pages suivantes détaillent le bâtiment principal (n° 1).','R',7,C.bleu2,PW-2*MX,9);
  foot(pn);}
 newPage();pn++;
 const AN=kv('Année de construction'),NV=kv('Niveaux'),HM=kv('Hauteur médiane / maximale'),EM=kv('Emprise au sol'),ZO=kv('Zone du PLU'),PE=kv('Périmètres'),US=kv('Usage principal');
 const yr=AN&&(AN.v.match(/\d{4}/)||[])[0],usg=US&&US.v.toLowerCase();
 const typ=!usg?'':/tertiaire|bureau/.test(usg)?'tertiaire':/résiden|logement/.test(usg)?'de logements':/mixte/.test(usg)?'mixte':'';
 kick(MX,62,M_.pg&&M_.pg.n>1?'Le bâtiment principal (n° 1) en bref':'L\'immeuble en bref');
 text(MX,96,'Un immeuble'+(typ?' '+typ:'')+(yr?',':''),'B',24,C.bleu);
 const LOC=SB&&SB.tri?'dans le triangle d\'or':SB&&SB.qca==='in'?'dans le QCA':M_.sub.split(' · ')[0];
 if(yr)text(MX,124,'construit vers '+yr+', '+LOC,'R',24,C.bleu2);else if(LOC!==M_.sub.split(' · ')[0])text(MX,124,LOC.charAt(0).toUpperCase()+LOC.slice(1),'R',24,C.bleu2);
 const T=[];const tile=(v,l,o)=>{if(v)T.push({v,l,u:o&&o.u,s:o&&o.s});};
 if(yr)tile(yr,'Construction (date approchée)',AN);
 if(NV){const n=(NV.v.match(/^\d+/)||[])[0];if(n)tile(n,'Niveaux',NV);}
 if(HM){const h=HM.v.split('/');tile((h[1]||h[0]).trim(),'Hauteur maximale'+(h[1]?' (médiane '+h[0].trim()+')':''),HM);}
 if(ZO)tile(ZO.v.split(/\s|,/)[0],'Zone du PLU',ZO);
 if(EM)tile(EM.v.replace(/\s*\(.*$/,''),'Emprise au sol',EM);
 if(NV){const m=NV.v.match(/surface de plancher estimée : ([\d\s]+ à [\d\s]+ m²|[\d\s]+ m²)/);if(m)tile(m[1].replace(' à ','–').trim(),'Surface de plancher estimée',{u:SITE,s:'Calcul Paris-graphie'});}
 if(sIdx!=null&&typeof SNE!=='undefined'&&SNE[sIdx]>0)tile(nf.format(SNE[sIdx]),'Établissements actifs (Sirene)',{u:SRC.sir&&SRC.sir[1],s:'Insee Sirene'});
 {const pp=PE?PE.v.split(';').map(x=>x.trim()):[],pm=pp.find(x=>/monument/i.test(x))||pp.find(x=>/site/i.test(x))||pp[0];tile(PE?'Protégé':'Aucune',PE?pm:'Protection patrimoniale',PE||{});}
 const tw=(PW-2*MX)/4;T.slice(0,8).forEach((t,i)=>{const x=MX+(i%4)*tw,yt=168+Math.floor(i/4)*150;hline(x,yt,tw-22,C.trait);
  const big=t.v.length>9?20:34;text(x,yt+18+big*.85,t.v,'L',big,C.bleu);para(x,yt+18+big*.85+20,t.l,'R',8.5,C.bleu2,tw-30,11,{max:2});
  if(t.s)text(x,yt+18+big*.85+50,prod(t.s)+' ↗','R',6.5,C.src,{u:t.u});});
 text(PW-MX,PH-46,'Détail et liens vers chaque source dans le dossier détaillé','R',7,C.bleu2,{al:'r'});foot(pn);

 /* ===== 3. cadre réglementaire, avec la coupe ===== */
 newPage();pn++;
 kick(MX,62,'Cadre réglementaire');text(MX,96,'Ce que disent','B',24,C.bleu);text(MX,124,'les documents d\'urbanisme','R',24,C.bleu2);
 const RG=[['Zone du PLU',ZO],['Protection',PE],['Secteur de risque',kv('Secteur de risque')],['Fouilles',kv('Fouille')]].filter(r=>r[1]);
 let ry=162;for(const [l,o] of RG){text(MX,ry+14,l,'R',8.5,C.bleu2);const h=para(MX+110,ry+14,o.v,'B',8.5,C.bleu,220,11,{max:3});ry+=Math.max(14,h)+10;hline(MX,ry,330,C.trait);}
 rect(MX,ry+16,330,68,C.note);rect(MX,ry+16,2,68,C.cuivre);para(MX+14,ry+34,'Ces éléments sont donnés à titre indicatif. Ce qu\'un projet peut réellement faire ici ne se lit qu\'avec le règlement complet, l\'immeuble lui-même et les services instructeurs.','R',8.5,C.txt,300,12);
 if(COUP&&COUP.length){const bx=430,by=60,bw=PW-MX-bx,bh=390;rect(bx,by,bw,bh,'#ffffff');cur.ops.push('q '+rgb(C.trait)+' RG .6 w '+bx+' '+Y(by+bh)+' '+bw+' '+bh+' re S Q');
  const LG=coupLeg([COUP[0]]),lh_=LG.length?52:0;cur.ops.push(coupeOps(COUP[0],[bx+12,Y(by+bh-30-lh_),bw-24,bh-44-lh_]));if(lh_)lgd(bx+12,by+bh-62,bw-24,LG,{max:4,sz:6.2});para(bx+12,by+bh-14,COUP[0].cap,'R',7,C.bleu2,bw-24,9,{max:2});}
 else if(IMG)cover('Im1',430,60,PW-MX-430,390);
 foot(pn);

 /* ===== 4. histoire ===== */
 if(HIST&&HIST.length){newPage();pn++;
  const yrs=HIST.map(h=>(h.cap.match(/\d{3,4}/)||[''])[0]),ys=yrs.slice(0,8),y0=ys.find(Boolean),y1=[...ys].reverse().find(Boolean),anc=!ys[0]&&/romain|antiq/i.test(HIST[0].cap);
  kick(MX,62,'Histoire de la parcelle');{const ph=HIST.every(h=>h.ign),ya=HIST.some(h=>h.cap.startsWith('Aujourd'))?'aujourd\'hui':y1;text(MX,96,ph?'Vu du ciel, de 1950 à aujourd\'hui':anc&&ya?'De l\'Antiquité à '+ya:y0&&ya&&y0!==ya?'De '+y0+' à '+ya:'Cartes anciennes','B',24,C.bleu);text(MX,124,ph?'au même endroit, à la même échelle':'cartes et photographies du même endroit','R',24,C.bleu2);}
  const n=Math.min(8,HIST.length),gap=10,sw=(PW-2*MX-gap*(n-1))/n;hline(MX,186,PW-2*MX,C.bleu2);
  HIST.slice(0,n).forEach((h,i)=>{const x=MX+i*(sw+gap);cover('Ih'+i,x,200,sw,sw);cur.ops.push('q '+rgb(C.trait)+' RG .5 w '+x.toFixed(2)+' '+Y(200+sw).toFixed(2)+' '+sw.toFixed(2)+' '+sw.toFixed(2)+' re S Q');link(x,200,sw,sw,h.u);
   /* légende : l'année en grand ; un intitulé sans année (« Paris mérovingien ») passe sur deux lignes, plus petit, dans la largeur de la vignette */
   let ly=200+sw+22;if(yrs[i]){text(x,ly,yrs[i],'L',17,C.bleu,{u:h.u});}else{const lab=h.cap.replace(/^Paris (en |au |à l'époque )?/i,'Paris ');let sz=12,L=wrap(lab,'L',sz,sw);if(L.length>2){sz=10;L=wrap(lab,'L',sz,sw);}L=L.slice(0,2);ly=200+sw+18;L.forEach((l,k)=>text(x,ly+k*(sz+2),l,'L',sz,C.bleu,{u:h.u}));ly+=(L.length-1)*(sz+2)+4;}
   text(x,ly+14,h.ign?'Photo aérienne IGN':'Atlas historique','R',7,C.bleu2);});
  para(MX,200+sw+84,(HIST.some(h=>!h.ign)?'Extraits de l\'Atlas historique de Paris de Michel Huard, calés automatiquement sur le plan actuel (précision de 5 à 15 m). ':'')+(HIST.some(h=>h.ign)?'Photographies aériennes de l\'IGN, à une échelle plus petite que les cartes (vue de 900 m de large) : elles sont floues de près. ':'')+'Le cercle rouge marque l\'immeuble ; chaque vignette renvoie à sa source. Photographies et plans anciens : voir le dossier détaillé.','R',8.5,C.txt,560,12);
  foot(pn);}

 /* ===== 5. ce que disent les registres ===== */
 newPage();pn++;kick(MX,62,'Usages, autorisations, sous-sol');text(MX,96,'Ce que disent les registres','B',24,C.bleu);
 const colI=ids=>items.filter(i=>ids.includes(i.sec)&&i.s).slice(0,5);
 const CO=[['Occupation',colI(['usage','sir'])],['Urbanisme',colI(['aut'])],['Sol et énergie',colI(['sol','ener'])]].filter(c=>c[1].length);
 const cw=(PW-2*MX-2*30)/3;CO.forEach(([h,L],k)=>{const x=MX+k*(cw+30);kick(x,160,h,C.bleu);let yv=172;
  for(const i of L){hline(x,yv,cw,C.trait);const hh=para(x,yv+14,i.t,'R',8,C.bleu,cw,10.5,{max:4});text(x,yv+14+hh+1,prod(i.s)+' ↗','R',6.5,C.src,{u:i.u});yv+=hh+24;}});
 rect(MX,PH-104,PW-2*MX,40,C.note);rect(MX,PH-104,2,40,C.cuivre);para(MX+14,PH-88,'Ces informations sont extraites de registres publics et données à titre indicatif. Elles ne remplacent ni une note de renseignements d\'urbanisme, ni un certificat d\'urbanisme, ni l\'étude d\'un architecte.','R',8.5,C.txt,PW-2*MX-30,12);
 foot(pn);

 /* ===== 6. d'où viennent ces informations ===== */
 newPage();pn++;kick(MX,62,'D\'où viennent ces informations');text(MX,96,'Uniquement des données publiques,','B',24,C.bleu);text(MX,124,'citées par leur producteur','R',24,C.bleu2);
 const EXP={apur:'Emprise, hauteurs, niveaux, date de construction du bâti',lidar:'Relevé 3D des toitures, altitude du sol, coupes',calc:'Surface de plancher et carbone estimés, méthode publiée en ligne',plu:'Zonage, plafonds de hauteur, risques du sous-sol',pat:'Monuments historiques, périmètres et immeubles protégés',bdnb:'Usage, logements, diagnostics de performance énergétique',sir:'Nombre d\'établissements et activité, jamais les noms',urb:'Permis de construire et déclarations préalables',cad:'Parcelles cadastrales',atl:'Cartes historiques calées sur le plan actuel',ban:'Adresses'};
 const used=new Set(items.map(i=>i.s).filter(Boolean));const SR_=Object.keys(EXP).filter(k=>SRC[k]&&[...used].some(s=>s.startsWith(SRC[k][0].slice(0,24)))||k==='calc');
 let ty=170;text(MX,ty,'PRODUCTEUR','B',6.5,C.bleu2,{tr:1.2});text(MX+300,ty,'CE QU\'ON EN TIRE','B',6.5,C.bleu2,{tr:1.2});text(PW-MX,ty,'EXTRACTION','B',6.5,C.bleu2,{tr:1.2,al:'r'});ty+=8;hline(MX,ty,PW-2*MX,C.bleu,.8);
 for(const k of SR_.slice(0,10)){ty+=22;text(MX,ty-7,SRC[k][0].replace(/\s*\(.*$/,'').slice(0,62),'B',8.5,C.bleu,{u:SRC[k][1]||SITE});text(MX+300,ty-7,EXP[k],'R',8.5,C.txt);text(PW-MX,ty-7,SRCD[k]?fd10(SRCD[k]):'',' R'.trim(),8,C.bleu2,{al:'r'});hline(MX,ty,PW-2*MX,C.trait);}
 para(MX,ty+22,'Licence Ouverte ou ODbL selon les jeux. Rattachements par adresse ou localisation, donc approximatifs. Liens complets et méthodes de calcul en fin de dossier. Valeurs indicatives, à vérifier avant toute décision.','R',7.5,C.bleu2,PW-2*MX,10);
 foot(pn);

 /* ===== 7. intercalaire ===== */
 newPage(C.nuit);pn++;kick(MX,62,'Paris-graphie',C.clair);text(MX,280,'Dossier détaillé','L',40,'#ffffff');para(MX,312,'Toutes les données de la fiche, rubrique par rubrique, avec un lien vers chaque source.','R',11,C.clair,420,15);

 /* ===== 8. dossier détaillé : deux colonnes de lignes « libellé / valeur / source » ===== */
 const DX0=MX,DCW=(PW-2*MX-40)/2,DTOP=150,DBOT=PH-56;let dcol=0,dy=DTOP,dHead=null;
 const dPage=(h,f,suite)=>{newPage();pn++;kick(MX,62,'Dossier détaillé');text(MX,100,h+(suite?' (suite)':''),'B',22,C.bleu);foot(pn);dcol=0;dy=DTOP;};
 const dRow=(i)=>{const p=i.nolab?-1:i.t.indexOf(' : '),lab=p>0&&p<60?i.t.slice(0,p):'',val=p>0&&p<60?i.t.slice(p+3):i.t,lw=lab?120:0,vw=DCW-lw-6;
  const vl=wrap(val,lab?'B':'R',8.5,vw).slice(0,9),ll=lab?wrap(lab,'R',8,lw-8).slice(0,3):[],h=Math.max(vl.length,ll.length)*11+(i.s?11:0)+12;
  if(dy+h>DBOT){if(dcol===0){dcol=1;dy=DTOP;}else dPage(dHead[0],dHead[1],true);}
  const x=DX0+dcol*(DCW+40);hline(x,dy,DCW,C.trait);ll.forEach((l,k)=>text(x,dy+13+k*11,l,'R',8,C.bleu2));
  vl.forEach((l,k)=>text(x+lw,dy+13+k*11,l,lab?'B':'R',8.5,(!i.s&&i.u)?C.bleu:C.bleu,{u:(!i.s&&i.u)?i.u:null}));
  if(!i.s&&i.u)text(x+lw+wid(vl[vl.length-1],lab?'B':'R',8.5)+3,dy+13+(vl.length-1)*11,'↗','R',7,C.src);
  if(i.s){const d_=dOf(i.s);text(x+lw,dy+13+vl.length*11,prod(i.s)+(d_?' · '+d_:'')+' ↗','R',6.5,C.src,{u:i.u});}
  dy+=h;};
 /* coupes : une page, deux coupes côte à côte */
 if(COUP&&COUP.length){for(let k=0;k<COUP.length;k+=2){newPage();pn++;kick(MX,62,'Dossier détaillé · Coupes sur rue');text(MX,100,'Coupes perpendiculaires aux façades','B',22,C.bleu);const LGc=coupLeg(COUP.slice(k,k+2));
   COUP.slice(k,k+2).forEach((c,j)=>{const bw=(PW-2*MX-30)/2,bx=MX+j*(bw+30),by=126,bh=LGc.length?270:300;rect(bx,by,bw,bh,'#ffffff');cur.ops.push('q '+rgb(C.trait)+' RG .6 w '+bx.toFixed(2)+' '+Y(by+bh).toFixed(2)+' '+bw.toFixed(2)+' '+bh+' re S Q');
    cur.ops.push(coupeOps(c,[bx+8,Y(by+bh-8),bw-16,bh-16]));para(bx,by+bh+16,c.cap,'R',7.5,C.txt,bw,10,{max:3});});
   if(LGc.length){text(MX,PH-98,'LÉGENDE','B',6.5,C.bleu,{tr:1.2});lgd(MX+48,PH-98,PW-2*MX-48,LGc,{max:3,sz:6.2});}
   para(MX,PH-66,COUP.note.replace(/ Estimation sans valeur réglementaire\./,'')+' Gabarits indicatifs, sans valeur réglementaire.','R',7,C.bleu2,PW-2*MX,9,{max:3});foot(pn);}}
 const dSec=(h)=>{if(dy+95>DBOT){if(dcol===0){dcol=1;dy=DTOP;}else dPage(dHead[0],dHead[1],true);}const x=DX0+dcol*(DCW+40);if(dy>DTOP)dy+=14;text(x,dy+12,h.toUpperCase(),'B',7.5,C.bleu,{tr:1.2});dy+=20;};
 if(SECTL&&M_.sec.length){const S0=M_.sec[0];S0.items.splice(Math.min(3,S0.items.length),0,{t:'Secteur du marché des bureaux : '+SECTL,s:(SB&&SB.qca!=='out'?QCA_SRC[0]+', ':'')+'découpage usuel des études de marché de bureaux',u:SB&&SB.qca!=='out'?QCA_SRC[1]:''});}
 let fam_=-1;for(const S_ of M_.sec){if(S_.id==='src')continue;const f=S_.f||0;if(f!==fam_){fam_=f;dHead=[f?FAM[f]:'Situation','Dossier détaillé'];dPage(dHead[0],'');}dSec(S_.h);for(const i of S_.items)dRow(i);}
 /* sources complètes */
 dHead=['Toutes les sources, avec leur date d\'extraction',''];dPage(dHead[0],'Sources');
 for(const [l,u] of srcList().concat(SB&&SB.qca!=='out'?[QCA_SRC]:[]))dRow({t:l,u,s:'',nolab:1});

 /* ===== fin : nous contacter ===== */
 newPage(C.nuit);pn++;
 if(XO.Ce)cover('Ce',PW-300,0,300,PH);
 kick(MX,62,'Bouchaud Architectes',C.clair);text(MX,230,'Un projet sur cet immeuble ?','R',30,'#ffffff');text(MX,266,'Parlons-en.','R',30,'#ffffff');
 para(MX,300,'Réhabilitation, restructuration, changement d\'usage : nos architectes regardent avec vous ce que cet immeuble peut devenir.','R',11,'#d8e3eb',430,16);
 const bt='Demandez-nous une étude  →',bw_=wid(bt,'R',10.5)+44;pill(MX,350,bw_,34,'#ffffff');text(MX+22,371,bt,'R',10.5,'#ffffff');link(MX,350,bw_,34,CTA_URL+'&utm_medium=pdf');
 text(MX,412,'Retrouver cet immeuble sur la carte : paris-graphie.bouchaudarchitectes.com','R',9.5,'#c9d6e0',{u:SITEB});
 if(LOGO){const lw=128;cur.ops.push('q '+lw+' 0 0 '+(lw*LOGO.h/LOGO.w).toFixed(2)+' '+(MX-14)+' '+Y(PH-70+lw*LOGO.h/LOGO.w).toFixed(2)+' cm /Lg Do Q');}
 text(MX+140,PH-60,'bouchaudarchitectes.com','R',8,'#c9d6e0',{u:'https://www.bouchaudarchitectes.com/'});text(MX+140,PH-48,'Agence d\'architecture fondée en 2007, Paris','R',8,'#c9d6e0');

 /* mention en pied de chaque page */
 {const NT='Document généré automatiquement à partir de données ouvertes, non relu par un architecte';for(const p of pages){cur=p;if(p.bg)text(MX,PH-20,NT,'R',6.5,'#7d93a6');else text(PW/2,PH-20,NT,'R',6.5,C.bleu2,{al:'c'});const PGc=p.bg?'#7d93a6':C.bleu2;text(PW-MX,PH-20,'Paris-graphie · Bouchaud Architectes · paris-graphie.bouchaudarchitectes.com','R',6.5,PGc,{al:'r',u:SITEB});}}
 /* ===== écriture du fichier ===== */
 const objs=[];const add=s=>{objs.push(s);return objs.length;};
 add('<< /Type /Catalog /Pages 2 0 R >>');add('');add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>');add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>');
 const FO={};if(FA)for(const k of ['L','R','B']){const f=FA[k],bin=atob(f.data);
  const ff=add('<< /Subtype /OpenType /Length '+bin.length+' >>\nstream\n'+bin+'\nendstream');
  const fd=add('<< /Type /FontDescriptor /FontName /'+f.name+' /Flags 32 /FontBBox ['+f.bbox.join(' ')+'] /ItalicAngle 0 /Ascent '+f.asc+' /Descent '+f.desc+' /CapHeight '+f.cap+' /StemV '+(k==='B'?120:k==='L'?50:80)+' /FontFile3 '+ff+' 0 R >>');
  FO[k]=add('<< /Type /Font /Subtype /Type1 /BaseFont /'+f.name+' /FirstChar 32 /LastChar 255 /Widths ['+f.w.join(' ')+'] /Encoding /WinAnsiEncoding /FontDescriptor '+fd+' 0 R >>');}
 const XN={};for(const nm in XO){const o=XO[nm];XN[nm]=add('<< /Type /XObject /Subtype /Image /Width '+o.w+' /Height '+o.h+' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length '+o.bin.length+' >>\nstream\n'+o.bin+'\nendstream');}
 const fontRes='/F1 3 0 R /F2 4 0 R'+(FA?' /FL '+FO.L+' 0 R /FR '+FO.R+' 0 R /FB '+FO.B+' 0 R':''),xRes=Object.keys(XN).length?' /XObject << '+Object.keys(XN).map(k=>'/'+k+' '+XN[k]+' 0 R').join(' ')+' >>':'';
 const kids=[];
 for(const p of pages){
  const cs=p.ops.join('\n'),cn=add('<< /Length '+cs.length+' >>\nstream\n'+cs+'\nendstream');
  const an=p.ln.map(l=>add('<< /Type /Annot /Subtype /Link /Rect ['+l.slice(0,4).map(v=>v.toFixed(2)).join(' ')+'] /Border [0 0 0] /A << /S /URI /URI ('+esc(enc1(l[4]))+') >> >>'));
  const pn_=add('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+PW+' '+PH+'] /Resources << /Font << '+fontRes+' >> /ExtGState << '+[...VGS.gs].map(k=>'/G'+k+' << /ca '+(k/100)+' /CA '+(k/100)+' >>').join(' ')+' >>'+xRes+' >> /Contents '+cn+' 0 R'+(an.length?' /Annots ['+an.map(a=>a+' 0 R').join(' ')+']':'')+' >>');
  kids.push(pn_);
 }
 const INF=add('<< /Title ('+esc(enc1('Paris-graphie · '+ADR))+') /Producer (Paris-graphie, Bouchaud Architectes) >>');
 objs[1]='<< /Type /Pages /Count '+kids.length+' /Kids ['+kids.map(k=>k+' 0 R').join(' ')+'] >>';
 let out='%PDF-1.6\n%\xe2\xe3\xcf\xd3\n',offs=[];
 objs.forEach((o,i)=>{offs.push(out.length);out+=(i+1)+' 0 obj\n'+o+'\nendobj\n';});
 const xr=out.length;out+='xref\n0 '+(objs.length+1)+'\n0000000000 65535 f \n'+offs.map(o=>String(o).padStart(10,'0')+' 00000 n \n').join('')+'trailer\n<< /Size '+(objs.length+1)+' /Root 1 0 R /Info '+INF+' 0 R >>\nstartxref\n'+xr+'\n%%EOF';
 const u8=new Uint8Array(out.length);for(let i=0;i<out.length;i++)u8[i]=out.charCodeAt(i)&255;
 return new Blob([u8],{type:'application/pdf'});
}
const ftOpen=(id,o)=>{if(o){if(isMob())$('#panel').classList.remove('min');setTimeout(()=>$(id).scrollIntoView({behavior:'smooth',block:'start'}),30);}};
$('#srcb').onclick=e=>{const o=$('#srct').hidden;$('#srct').hidden=!o;e.currentTarget.setAttribute('aria-expanded',o);ftOpen('#srct',o);};
// plein écran : API du navigateur ; si elle est bloquée (iframe sans autorisation, iPhone), ouverture de la carte seule dans un nouvel onglet
{const b=$('#fsb'),de=document.documentElement,req=de.requestFullscreen||de.webkitRequestFullscreen,ex=document.exitFullscreen||document.webkitExitFullscreen,cur=()=>document.fullscreenElement||document.webkitFullscreenElement;
 const upd=()=>{const on=!!cur();b.textContent=on?'✕':'⛶';b.title=on?'Quitter le plein écran':'Plein écran';b.setAttribute('aria-label',b.title);};
 b.onclick=async()=>{try{if(cur()){await ex.call(document);}else if(req&&(document.fullscreenEnabled||document.webkitFullscreenEnabled)){await req.call(de);}else throw 0;}catch(e){window.open(location.href,'_blank','noopener');}};
 document.addEventListener('fullscreenchange',upd);document.addEventListener('webkitfullscreenchange',upd);
 if(!(document.fullscreenEnabled||document.webkitFullscreenEnabled)&&window.top===window.self)b.hidden=true;   // iPhone : déjà en plein écran dans l'onglet
}
$('#methb').onclick=e=>{const b=$('#metht'),o=b.hidden;if(o&&!b.innerHTML)b.innerHTML='<div class="k" style="margin-top:6px">Les indicateurs ci-dessous sont calculés par Paris-graphie à partir des données sources. Ce sont des ordres de grandeur, à vérifier.</div>'+METH.map(m=>'<b>'+esc(m.indicateur)+'</b>'+esc(m.methode)).join('');b.hidden=!o;e.currentTarget.setAttribute('aria-expanded',o);ftOpen('#metht',o);};
let PCTX=null;
/* éléments communs au PDF et à la fiche HTML : frise historique, coupes sur rue (msg : avancement affiché à l'utilisateur) */
async function ficheParts(msg,lid){
  const HIST=await histCaptures(PCTX.s,PCTX.atl).catch(()=>[]);const COUP=[];
  /* LiDAR des coupes du PDF : seulement si la fiche HTML le demande ; le réglage de la fenêtre Coupe est rétabli ensuite */
  const withLid=!!lid,lidWas=CUTOFF.has('lidar');withLid?CUTOFF.delete('lidar'):CUTOFF.add('lidar');
  {const PG=PCTX.pg,FC=PG&&PG.S.length>1?await parcelCuts(PG).catch(()=>[]):(await facadeCuts(PCTX.s).catch(()=>[])).map(c=>Object.assign(c,{s:PCTX.s}));
   for(let i=0;i<FC.length;i++){const c=FC[i];msg('Coupe sur rue '+(i+1)+' / '+FC.length+' (terrain, PLU, arbres'+(CUTOFF.has('lidar')?'':', LiDAR HD')+')…');
    try{const r=await cutShow(c.A,c.B,{headless:true,s:c.s,pg:PG}),J={elev:r.elev,st:c.st,svg:r.svg,vec:r.vec,leg:r.leg,vb:r.svg.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number)};J.cap='Coupe '+(i+1)+' : perpendiculaire à la façade sur '+(c.st||'rue')+' (façade de '+fr(c.L,0)+' m), de l\'immeuble en face (A) jusqu\'au fond de la parcelle (A\')'+(PG?' ; traits verticaux dans le sol : limites de la parcelle':'')+', '+fr(r.L,0)+' m ; voie d\'environ '+(c.w?fr(c.w,1)+' m':'?')+' entre limites de parcelles'+(r.lid?' ; '+r.lid.toLocaleString('fr-FR')+' points LiDAR HD':'')+'. On regarde vers la gauche du trait AA\' (flèches rouges du plan de repérage).';COUP.push(J);}catch(e){}}
   {/* surélévation, indicatif : faîtage relevé comparé à l'enveloppe du PLU, coupe par coupe ; avertissement si l'immeuble est protégé */
    const f=PF[PCTX.s],prot=f&1?'monument historique':f&2?'immeuble protégé':f&4?'bâtiment protégé par le PLU':f&32?'volumétrie à conserver (PLU)':f&16?'bâtiment moderne signalé (PLU)':f&64?'parcelle signalée (PLU)':f&8?'dans un périmètre de protection de monument historique':'';
    const L_=[];COUP.forEach((c,i)=>{const e=c.elev;if(!e)return;const hs=fr(e.ridge-e.ground,1);
     if(e.allowed==null){L_.push('Coupe '+(i+1)+' ('+(c.st||'rue')+') : faîtage relevé à '+fr(e.ridge,1)+' m '+zSys()+' ('+e.src+'), soit '+hs+' m au-dessus du sol ; pas d\'enveloppe du PLU calculée sur cette coupe.');return;}
     const d=e.delta,n=Math.floor(d/3);
     L_.push('Coupe '+(i+1)+' ('+(c.st||'rue')+') : faîtage relevé à '+fr(e.ridge,1)+' m '+zSys()+' ('+e.src+'), soit '+hs+' m au-dessus du sol ; enveloppe du PLU jusqu\'à '+fr(e.allowed,1)+' m '+zSys()+' sur l\'emprise coupée ; '+(d>=1?'marge d\'environ '+fr(d,1)+' m'+(n>=1?', soit '+n+' niveau'+(n>1?'x':'')+' de 3 m':', inférieure à un niveau'):d>-1?'pas de marge':'le faîtage dépasse déjà l\'enveloppe de '+fr(-d,1)+' m')+'.');});
    if(L_.length)COUP.elev={lines:L_,prot,note:'Indicatif, sans valeur réglementaire : enveloppe du PLU bioclimatique estimée (gabarit-enveloppe sur voie, plafond des hauteurs, hauteur maximale constructible ; la plus basse s\'applique), comparée au point le plus haut du bâtiment sur la coupe (faîtage, et non hauteur moyenne de la toiture). Ne tient compte ni des prospects sur cour, ni des règles de volumétrie, ni de la structure existante.'};}
   lidWas?CUTOFF.add('lidar'):CUTOFF.delete('lidar');
   COUP.note='Coupes vectorielles tracées automatiquement perpendiculairement à chaque façade sur rue (bords de l\'emprise Apur donnant sur un espace hors parcelle cadastrale), de l\'immeuble d\'en face jusqu\'au fond de la parcelle. Calques et profondeur visible ('+(LDg<1?Math.round(LDg*100)+' cm':fr(LDg,LDg<10?1:0)+' m')+' derrière le plan) repris des réglages de la fenêtre Coupe. Méthodes et sources de chaque élément : voir « Coupe » dans les méthodes de calcul de Paris-graphie. Estimation sans valeur réglementaire.';}
  return {HIST,COUP};
}
/* plan de la parcelle, avec la légende des calques affichés */
function ficheImg(){const IMG=captureParcel(PCTX.s,PCTX.pg);return IMG&&(IMG.lg=planLegG(),IMG.layer=st.crit.id==='neu'?'':st.crit.name,IMG.leg=(()=>{const L=legendOf(PCTX.s);if(!L)return null;const c=L.c;return {name:c.name,items:c.grad?[[L.col,'Année de construction : '+L.lab,true]]:c.lab.map((lb,i)=>[c.col[i]||'#999',lb,i===L.i])};})(),IMG);}
cb.addEventListener('click',async e=>{if(e.target&&e.target.closest&&e.target.closest('.fhb')&&PCTX){ficheOpen(false,false);return;}
 if(e.target&&e.target.id==='shb'&&PCTX){permalink(PCTX.s);const url=location.href,ad=(PCTX.A&&PCTX.A[PCTX.s]&&PCTX.A[PCTX.s][0])||'Immeuble',m=$('#pdfm');
  if(navigator.share&&isMob()){try{await navigator.share({title:ad+' · Paris-graphie',url});}catch(_){}}
  else{try{await navigator.clipboard.writeText(url);if(m)m.textContent='Lien copié';}catch(_){if(m)m.innerHTML='<input value="'+esc(url)+'" style="width:100%" onclick="this.select()" readonly>';}}return;}
 if(e.target&&e.target.id==='pdfb'&&PCTX&&(PF[PCTX.s]&3))await loadMhd();
 if(e.target.id!=='pdfb'||!PCTX)return;
 const m=$('#pdfm');
 try{
  const {HIST,COUP}=await ficheParts(t=>{m.textContent=t;});
  m.textContent='Assemblage du PDF…';await pdfAssets();
  const M_=docModel(PCTX.s,PCTX),IMG=ficheImg(),blob=await makePdf(M_,IMG,HIST,COUP),url=URL.createObjectURL(blob);
  const nm=(M_.pg?'fiche-parcelle-':'fiche-')+(M_.title.replace(/[^\w]+/g,'-').replace(/^-|-$/g,'').toLowerCase()||'batiment')+'.pdf';
  await savePdf(blob,nm,(h,cb)=>{m.innerHTML=h;if(cb)cb(m);});
 }catch(err){m.textContent='Échec de la génération du PDF ('+err.message+').';}
});

function fiche(s){}
