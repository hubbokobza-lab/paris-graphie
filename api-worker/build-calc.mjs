// Fabrique api-worker/fiche-calc.js à partir de static/fiche.html : le code de calcul de la fiche, tel quel, tourne dans le connecteur
// sur un faux document (aucun affichage), pour que le connecteur rende les mêmes chiffres que la fiche.
// À relancer après toute modification de static/fiche.html : node api-worker/build-calc.mjs (le test du worker vérifie que c'est fait).
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const ICI = dirname(fileURLToPath(import.meta.url));
export function fabrique() {
  const src = readFileSync(join(ICI, '..', 'static', 'fiche.html'), 'utf8');
  const a = src.indexOf('<script>\n(function(){'), b = src.indexOf('})();\n</script>', a);
  if (a < 0 || b < 0) throw new Error('script de la fiche introuvable dans static/fiche.html');
  let corps = src.slice(a + '<script>\n(function(){'.length, b);
  // la fiche lit son dossier dans le navigateur (IndexedDB) puis s'ouvre seule : ici, c'est le connecteur qui lui donne le dossier
  const d0 = corps.indexOf('function dbGet(k)'), d1 = corps.indexOf('var P=null,fait=false;');
  if (d0 < 0 || d1 < d0) throw new Error('lecture du dossier introuvable dans static/fiche.html');
  corps = corps.slice(0, d0) + 'function dbGet(k){return new Promise(function(){});}\n' + corps.slice(d1);
  const empreinte = createHash('sha256').update(src.slice(a, b)).digest('hex').slice(0, 16);
  // faux document : tout élément accepte tout, ne rend rien ; les minuteries sont mises en file et vidées à la demande
  const faux = `
function __mk(id){var st={};var f=function(){return S;};var S=new Proxy(f,{get:function(t,k){
 if(k===Symbol.toPrimitive)return function(){return '';};if(k===Symbol.iterator)return function*(){};if(k==='then')return undefined;if(k==='length')return 0;
 if(k in st)return st[k];
 if(k==='id')return id||'';
 if(k==='value'||k==='textContent'||k==='innerHTML'||k==='className'||k==='href'||k==='hash'||k==='search'||k==='tagName'||k==='type'||k==='innerText')return '';
 if(k==='firstChild')return st.innerHTML?S:null;
 if(k==='hidden'||k==='checked'||k==='open'||k==='activeElement'||k==='parentNode')return null;
 if(k==='children'||k==='childNodes'||k==='options')return [];
 if(k==='querySelectorAll'||k==='getElementsByTagName'||k==='getElementsByClassName')return function(){return [];};
 if(k==='querySelector'||k==='closest'||k==='getItem'||k==='matches'||k==='contains')return function(){return null;};
 if(k==='getBoundingClientRect')return function(){return {left:0,top:0,width:0,height:0,right:0,bottom:0};};
 return S;},set:function(t,k,v){st[k]=v;return true;},apply:function(){return S;},has:function(){return true;}});return S;}
var __EL={},__Q=[],__D0=__mk(),__lit=null;
var document=new Proxy(__D0,{get:function(t,k){if(k==='getElementById')return function(i){return __EL[i]||(__EL[i]=__mk(i));};if(k==='activeElement')return null;if(k==='title')return '';return t[k];},set:function(){return true;}});
var window=__mk(),location={search:'?b=2.350000,48.850000',hash:'',href:'https://paris-graphie.bouchaudarchitectes.com/fiche?b=2.350000,48.850000',pathname:'/fiche',origin:'https://paris-graphie.bouchaudarchitectes.com',replace:function(){}},
 localStorage={getItem:function(){return null;},setItem:function(){},removeItem:function(){}},sessionStorage=localStorage,navigator={userAgent:'',clipboard:null,onLine:true},history={replaceState:function(){},pushState:function(){}},
 indexedDB=null,BroadcastChannel=undefined,setTimeout=function(f){__Q.push(f);return __Q.length;},clearTimeout=function(){},requestAnimationFrame=function(f){__Q.push(f);},confirm=function(){return true;},alert=function(){},
 fetch=function(u){return __lit?__lit(u):Promise.reject(new Error('hors ligne'));},matchMedia=function(){return {matches:false,addEventListener:function(){}};};
`;
  // prises sur le code de la fiche : ouvrir un dossier avec des réglages, attendre les loyers de référence, relire le solveur
  const prises = `
var __loy=loyers,__lp=null;loyers=function(){__lp=__loy();return __lp;};
/* ouverture sans affichage : les lignes d'initialisation de rendre(), sans la page (le test du worker vérifie que le résultat est le même qu'avec rendre()) */
__T.ouvre=function(p,h,lit){__lit=lit||null;location.hash=h||'';P=p;charge();CHG=true;champs();var k=P.calc;if(k.nlog>0&&k.sdp>0){var m=k.sdp/k.nlog;PIAUTO=m<35?1:m<55?2:m<80?3:4;if(OPT.pi==null)OPT.pi=PIAUTO;}
 items=[];(P.sec||[]).forEach(function(S){S.items.forEach(function(i){items.push({sec:S.id,t:i.t,s:i.s,u:i.u});});});loyers();return Promise.resolve(__lp).catch(function(){}).then(function(){__T.vide();});};
__T.ouvreComplet=function(p,h,lit){__lit=lit||null;location.hash=h||'';P=p;rendre();return Promise.resolve(__lp).catch(function(){}).then(function(){__T.vide();});};
__T.vide=function(){var n=0;while(__Q.length&&n++<400){var f=__Q.shift();try{f();}catch(e){}}};
__T.solveur=function(){rendTrav();__T.vide();rendTdb();return TDBS;};
__T.reglage=function(){return {sc:skSc(),th:skTh(),pg:pgCle()};};
__T.origine=function(id){var o=origine(ch(id));return {valeur:o.d,etat:o.e,origine:o.o,saisi:aMoi(id)};};__T.num=num;__T.plTot=plTot;__T.calcule=calcule;__T.SKS=SKS;__T.TV_SCN=TV_SCN;__T.SKTN=SKTN;__T.loyer=function(){return {LOY:LOY,err:LOYERR};};
`;
  return '// FICHIER FABRIQUÉ par api-worker/build-calc.mjs à partir de static/fiche.html : ne pas le modifier à la main.\n'
    + 'export const EMPREINTE = \'' + empreinte + '\';\n'
    + 'export function creer(){var __T={};' + faux + '\n(function(){' + corps + prises + '\n})();\nreturn __T;}\n';
}
if (process.argv[1] === fileURLToPath(import.meta.url)) { const t = fabrique(); writeFileSync(join(ICI, 'fiche-calc.js'), t); console.log('fiche-calc.js : ' + t.length + ' caractères'); }
