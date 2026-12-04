// Tests unitaires des calculs de la page (static/src/03-criteres.js) : niveaux, surface de plancher, taux d'occupation,
// indice de suspicion de vacance des bureaux, marge sous le plafond du PLU. Sans réseau ni navigateur : node tests/calculs.mjs
import { readFileSync } from 'node:fs';
const src = readFileSync(new URL('../static/src/03-criteres.js', import.meta.url), 'utf8');
const L = src.split('\n');
const ligne = d => { const l = L.find(x => x.startsWith(d)); if (!l) throw new Error('introuvable dans 03-criteres.js : ' + d); return l; };
const a = L.findIndex(x => x.startsWith('const M2_SAL=')), b = L.findIndex(x => x.startsWith('const burOf='));
if (a < 0 || b < a) throw new Error('bloc des calculs introuvable dans 03-criteres.js');
const NOMS = 'area,HM,BN,BU,BL,BLP,BE,BT,TYP,OWN,PF,bbox,GARES,XTRA,SNE,SCL,NA,AN,RE,LPC,TFO,SNEK,SEF,HP,HX,ZBP,ZGV,ZGF';
const code = 'const {' + NOMS + '}=D,nf=new Intl.NumberFormat("fr-FR");\n' + ligne('const nivEst=') + '\n' + ligne('const SPL=') + '\n'
  + L.slice(a, b + 1).join('\n') + '\n' + ligne('const margeLim=') + '\n' + ligne('const margeCl=') + '\nconst dh=margeCl;\nreturn {nivOf,SPL,SDPm,offSDP,occOf,vacOf,burOf,dh,YNOW};';
// un immeuble (indice 0) : immeuble de bureaux de 500 m² d'emprise, 6 niveaux, 20 m, sans logement, propriétaire privé
const immeuble = o => { const D = { area: [500], HM: [200], BN: [6], BU: [3], BL: [0], BE: [0], BT: [0], TYP: [0], OWN: [0], PF: [0], bbox: [0, 0, 10, 10],
  GARES: [], XTRA: [], SNE: [0], SCL: [0], NA: [1], AN: [1900], RE: [0], LPC: [0], TFO: [0], SNEK: [0], SEF: [0], HP: [0], HX: [200], ZBP: null, ZGV: null, ZGF: null };
  for (const k in o) D[k] = k === 'GARES' || o[k] === null ? o[k] : [o[k]];
  if (!D.BLP) D.BLP = D.BL;   // part du bâtiment dans les logements de son groupe : le total, pour un bâtiment seul
  return new Function('D', code)(D); };
let n = 0, ko = 0;
const eq = (v, w, t) => { n++; if (JSON.stringify(v) !== JSON.stringify(w)) { ko++; console.log('ÉCHEC', t, ': obtenu', JSON.stringify(v), ', attendu', JSON.stringify(w)); } };
const vac = o => { const v = immeuble(o).vacOf(0); return [v.c, v.f]; };

// niveaux : ceux des fichiers fonciers, sauf s'ils donnent plus de 5,5 m par niveau ; sinon hauteur / 3 m
eq(immeuble({}).nivOf(0), 6, 'niveaux des fichiers fonciers');
eq(immeuble({ BN: 2, HM: 300 }).nivOf(0), 10, 'niveaux incohérents avec la hauteur : estimés');
eq(immeuble({ BN: 0, HM: 10 }).nivOf(0), 1, 'au moins un niveau');
// surface de plancher : emprise × niveaux ; milieu de fourchette à 70 %
eq(immeuble({}).SPL(0), 3000, 'emprise × niveaux'); eq(immeuble({}).SDPm(0), 2100, 'surface de plancher, milieu de fourchette');
eq(immeuble({ BL: 10 }).offSDP(0), 1450, 'surface de bureaux : 65 m² retirés par logement'); eq(immeuble({ BL: 100 }).offSDP(0), 0, 'surface de bureaux jamais négative');
eq(immeuble({ BL: 100, BLP: 10 }).offSDP(0), 1450, 'surface de bureaux : seule la part du bâtiment dans les logements du groupe est retirée');
// marge sous le plafond du PLU
eq(immeuble({ HP: 0 }).dh(0), 0, 'pas de plafond'); eq(immeuble({ HP: 25, HX: 260 }).dh(0), 1, 'dépasse le plafond');
eq(immeuble({ HP: 25, HX: 230 }).dh(0), 2, 'moins de 3 m'); eq(immeuble({ HP: 25, HX: 200 }).dh(0), 3, '3 à 9 m'); eq(immeuble({ HP: 25, HX: 100 }).dh(0), 4, '9 m et plus');
eq(immeuble({ HP: 25, HX: 250 }).dh(0), 2, 'au plafond exactement : marge nulle, pas un dépassement');
// avec la bande sur rue (bp = 1 + part de l'emprise en %) : seuls les bâtiments sur rue sont classés
eq(immeuble({ HP: 25, HX: 100, ZBP: 31 }).dh(0), 0, 'en retrait de la rue : non calculé'); eq(immeuble({ HP: 25, HX: 100, ZBP: 0 }).dh(0), 0, 'bande non mesurée : non calculé');
eq(immeuble({ HP: 25, HX: 100, ZBP: 101 }).dh(0), 4, 'sur rue, sans gabarit connu de la carte : marge sous le plafond');
// avec le gabarit sur voie (gv en dm) : la plus basse des deux limites ; plafond de 25 m sans effet le long d'un filet
eq(immeuble({ HP: 31, HX: 200, ZBP: 101, ZGV: 220, ZGF: 0 }).dh(0), 2, 'gabarit plus bas que le plafond');
eq(immeuble({ HP: 25, HX: 200, ZBP: 101, ZGV: 310, ZGF: 0 }).dh(0), 3, 'plafond plus bas que le gabarit');
eq(immeuble({ HP: 25, HX: 200, ZBP: 101, ZGV: 310, ZGF: 1 }).dh(0), 4, 'filet de couleur : le plafond de 25 m ne joue pas');
eq(immeuble({ HP: 31, HX: 200, ZBP: 101, ZGV: 310, ZGF: 1 }).dh(0), 4, 'filet de couleur, plafond de 31 m : il joue');
eq(immeuble({ HP: 25, HX: 240, ZBP: 101, ZGV: 220, ZGF: 0 }).dh(0), 1, "dépasse l'enveloppe");
eq(immeuble({ HP: 25, HX: 100, ZBP: 101, ZGV: 0, ZGF: 0 }).dh(0), 0, 'gabarit non calculé : non classé');
// taux d'occupation apparent : 20 m² par salarié
eq(immeuble({ SNE: 4, SNEK: 1 }).occOf(0).ok, 0, 'occupation non calculable sous 50 % d\'effectifs connus');
eq(immeuble({ SNE: 4, SNEK: 4, SEF: 105 }).occOf(0).r, 1, 'occupation : 105 salariés × 20 m² pour 2 100 m²');
eq(immeuble({}).occOf(0), null, 'occupation : aucun établissement');
// indice de suspicion de vacance [indice, fiabilité]
eq(vac({ BU: 1 }), [0, 0], 'hors champ : pas un immeuble de bureaux');
eq(vac({ OWN: 1 }), [0, 0], 'hors champ : propriétaire public');
eq(vac({ PF: 1 }), [0, 0], 'hors champ : monument historique');
eq(vac({ area: 13000 }), [0, 0], 'hors champ : très grande emprise');
eq(vac({ GARES: [[5, 5, 'Train Transilien']] }), [0, 0], 'hors champ : gare');
eq(vac({}), [3, 2], 'aucun établissement déclaré');
eq(vac({ SCL: 2 }), [4, 3], 'aucun établissement actif, des fermetures');
eq(vac({ AN: 2019 }), [5, 3], 'immeuble neuf toujours vide');
eq(vac({ AN: immeuble({}).YNOW }), [5, 2], 'livraison de l\'année sans établissement');
eq(vac({ TFO: 1 }), [6, 4], 'transformation en logements');
eq(vac({ SNE: 150 }), [1, 1], 'domiciliation probable');
eq(vac({ SNE: 10, SCL: 10 }), [3, 3], 'multilocataire, moitié de fermetures');
eq(vac({ SNE: 10, SCL: 5 }), [2, 3], 'multilocataire, un tiers de fermetures');
eq(vac({ SNE: 4, SNEK: 4, SEF: 10 }), [4, 3], 'occupation apparente inférieure à 25 %');
eq(vac({ SNE: 4, SNEK: 4, SEF: 40 }), [3, 3], 'occupation apparente de 25 à 50 %');
eq(vac({ SNE: 4, SNEK: 4, SEF: 100 }), [1, 4], 'bien occupé, effectifs connus');
eq(vac({ SNE: 1, SCL: 1, SNEK: 1, SEF: 100 }), [2, 3], 'une fermeture sur deux, occupation élevée : indice abaissé d\'un cran');
console.log((n - ko) + '/' + n + ' calculs conformes');
process.exit(ko ? 1 : 0);
