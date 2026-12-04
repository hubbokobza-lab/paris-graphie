const $=s=>document.querySelector(s);const isMob=()=>innerWidth<=760||(innerWidth<=1024&&innerHeight>innerWidth);
const nf=new Intl.NumberFormat('fr-FR');
/* design de 2026-11 (accueil, charte, typographie) : par défaut ; ?essai=0 rend l'ancien design le temps de la transition, ?essai=1 le rétablit */
const ESSAI=(()=>{const m=location.search.match(/[?&]essai=([01])/);try{if(m)localStorage.setItem('pg_essai',m[1]);return localStorage.getItem('pg_essai')!=='0';}catch(e){return !(m&&m[1]==='0');}})();
if(ESSAI)document.body.classList.add('essai');
const tick=()=>new Promise(r=>setTimeout(r,0));
function prog(msg,p){$('#loadmsg').textContent=msg;$('#loadbar').style.width=(p*100)+'%';const b=$('#accbar');if(b)b.style.width=(p*100)+'%';}
function fail(msg){const ac=$('#acc');if(ac)ac.remove();$('#loadmsg').textContent=msg;$('#load .bar').style.display='none';}
if(typeof earcut==='undefined'){fail("La bibliothèque de triangulation n'a pas pu se charger.");return;}
if(typeof DecompressionStream==='undefined'){fail("Ce navigateur ne sait pas décompresser les données (DecompressionStream). Essayer une version récente de Chrome, Safari ou Firefox.");return;}

/* ---------- données ---------- */
const DV='202611171316';async function getBin(u){const r=await fetch(u+(u.includes('?')?'&':'?')+'v='+DV);if(!r.ok)throw new Error(u+' : '+r.status);let b=await r.arrayBuffer();const v=new Uint8Array(b);if(v[0]===0x1f&&v[1]===0x8b)b=await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();return b;}
async function getJson(u){return JSON.parse(new TextDecoder().decode(await getBin(u)));}
prog("Chargement des données…",.05); await tick();
/* Deux temps : d1.json (géométrie, hauteurs, époque) suffit à dessiner la carte ; d2.json (tous les autres critères) se
   télécharge pendant que la géométrie se construit. Les flux de d2 sont créés tout de suite, à zéro, et remplis sur place à
   l'arrivée : les modules qui les ont déjà nommés (const AN=S.an_const…) voient les valeurs sans rien refaire.
   Tant que D2OK est faux, la page reste sous un voile qui laisse voir la carte mais bloque tout geste (18-tutoriel.js) ;
   les actions lancées par l'adresse de la page attendent avec apres2(). Sans d1.json (carte publiée avant ce découpage),
   data.json est lu en entier, comme avant. */
const TY={B:[Uint8Array,1],H:[Uint16Array,2],h:[Int16Array,2],I:[Uint32Array,4]};
const S={};
/* flux bruts, ou rangés par plan d'octets ('p'), ou signés en zigzag puis par plan ('z') : voir encode() dans pipeline/core.py */
function lireFlux(buf,pre){const hl=new DataView(buf).getUint32(0,true),H=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,hl)));let off=4+hl;
 for(const [k,t,n,c] of H.streams){const [C,sz]=TY[t];let a;
  if(!c||sz===1){a=new C(buf.slice(off,off+n*sz));off+=n*sz;}
  else{const r=new Uint8Array(buf,off,n*sz);a=new C(n);off+=n*sz;
   if(sz===2){if(c==='z')for(let i=0;i<n;i++){const u=r[i]|r[n+i]<<8;a[i]=(u>>>1)^-(u&1);}else for(let i=0;i<n;i++)a[i]=r[i]|r[n+i]<<8;}
   else for(let i=0;i<n;i++)a[i]=(r[i]|r[n+i]<<8|r[2*n+i]<<16|r[3*n+i]<<24)>>>0;}
  if(pre&&S[k]&&S[k].length===a.length)S[k].set(a);else S[k]=a;}
 return H;}
const PGT={t0:performance.now()};window.__pgT=PGT;
let buf,DEUX=true;try{buf=await getBin('d1.json');}catch(e){DEUX=false;try{buf=await getBin('data.json');}catch(e2){fail("Impossible de charger les données ("+e2.message+").");return;}}
PGT.d1=performance.now();
const H=lireFlux(buf);buf=null;
let D2OK=true,P2=Promise.resolve();const APRES2=[];
if(DEUX&&H.suite&&H.suite.length){D2OK=false;
 for(const [k,t,n] of H.suite)S[k]=new TY[t][0](n);
 P2=(async()=>{let b,e=0;for(;;){try{b=await getBin('d2.json');break;}catch(x){if(++e>=3)throw x;await new Promise(r=>setTimeout(r,1500*e));}}
  {const m=location.search.match(/[?&]d2lent=(\d+)/);if(m&&(location.hostname==='localhost'||location.hostname==='127.0.0.1'))await new Promise(r=>setTimeout(r,+m[1]));}   /* essais : retarde l'arrivée de d2 */
  lireFlux(b,true);D2OK=true;PGT.d2=performance.now();for(const f of APRES2.splice(0)){try{f();}catch(x){console.error(x);}}})();
 P2.catch(()=>{});}
/* apres2(f) : f tout de suite si les données sont complètes, sinon à l'arrivée de d2.json (dans l'ordre d'inscription) */
function apres2(f){if(D2OK)f();else APRES2.push(f);}
const N=H.n;

