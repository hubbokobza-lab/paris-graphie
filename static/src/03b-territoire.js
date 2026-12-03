/* ---------- territoire : Paris (racine du site) ou carte du Grand Paris (/92/, /93/, /94/) ----------
   data.json porte, pour une carte du Grand Paris, son code (H.carte), son nom (H.nom_carte), le nom de ses communes (H.unites)
   et la liste de ses calques (H.ov). « arr » y désigne la commune (1 à n) au lieu de l'arrondissement. */
const CARTE=H.carte||'75',GPX=CARTE!=='75',UNITES=H.unites||[];
const RACINE=GPX?'../':'';           /* racine du site, où se trouvent gp.json et la carte de Paris */
const unitName=a=>!a?'':GPX?(UNITES[a-1]||''):'Paris '+(a===1?'1er':a+'e');
const unitLieu=a=>GPX?(unitName(a)||H.nom_carte||''):'Paris';      /* complément d'adresse pour Google Maps, la BAN… */
if(GPX){
 /* critères : les sources propres à Paris (CVP, PLU bioclimatique, registre des autorisations, BDCOM, risques et fouilles) sont absentes.
    Un critère dont tous les bâtiments tombent dans la même classe n'a rien à montrer : il est retiré du menu. */
 const SANS=new Set(['cvp','hp','dh','rs','ar','ncm','rc']);
 const ech=[];for(let i=0;i<4000;i++)ech.push(Math.floor(i*N/4000));
 for(let i=CRIT.length-1;i>=0;i--){const c=CRIT[i];if(c.id==='neu'||c.id==='arr')continue;
  let vide=SANS.has(c.id);if(!vide){try{const k0=c.cls(ech[0]);vide=ech.every(s=>c.cls(s)===k0);}catch(e){vide=true;}}
  if(vide)CRIT.splice(i,1);}
 const ca=CRIT.find(c=>c.id==='arr');
 if(ca){ca.name='Commune';ca.lab=UNITES.concat(['Non renseigné']);ca.col=UNITES.map((_,i)=>hsl(i*137.5%360,58,i%2?70:55)).concat([GRAY]);
  ca.cls=s=>ARR[s]>=1&&ARR[s]<=UNITES.length?ARR[s]-1:UNITES.length;}
 const cz=CRIT.find(c=>c.id==='zo');
 if(cz){cz.name='Zone du PLU ou du PLUi';cz.lab=['Hors zone','U : urbaine','AU : à urbaniser','A : agricole','N : naturelle','—','Autre'];cz.col=[GRAY,'#4f8fd6','#c9824a','#7a9a3a','#3fae7a','#9a9aa8','#9a9aa8'];}
 Object.assign(ORG,{pc:'Sitadel (SDES)',pd:'Sitadel (SDES)',sf:'Sitadel (SDES)',dos:'Sitadel (SDES)',zo:'Géoportail de l\'urbanisme',arr:'IGN (Admin Express)',acc:'IDFM'});
}
/* calques : sur une carte du Grand Paris, seuls ceux que la chaîne a produits (H.ov) sont proposés */
function gpFiltreOv(L){if(!GPX)return;const ok=new Set(H.ov||[]);
 for(const g of L)for(let i=g.items.length-1;i>=0;i--)if(!ok.has(g.items[i].id))g.items.splice(i,1);
 for(let i=L.length-1;i>=0;i--)if(!L[i].items.length)L.splice(i,1);}

/* ---------- Grand Paris : minimap et routage des adresses ----------
   gp.json (racine du site) : cartes (nom, dossier), contours simplifiés de la minimap (chemins SVG), table de routage
   (code INSEE ou code postal → carte). Absent (site de Paris seul) : rien ne s'affiche. */
let GPJ=null;
const gpLoad=()=>GPJ||(GPJ=fetch(RACINE+'gp.json',{cache:'no-cache'}).then(r=>r.ok?r.json():null).catch(()=>null));
const gpUrl=(c,q)=>RACINE+(c==='75'?'':c+'/')+(q||'');
function gpCarteDe(J,p){if(!J||!p)return null;const R=J.routage;
 return R.par_insee[p.citycode]||(p.postcode&&!R.codes_postaux_ambigus[p.postcode]&&R.par_code_postal[p.postcode])||null;}
async function gpNav(){
 const J=await gpLoad();if(!J)return;
 const d=document.createElement('nav');d.id='gpnav';d.setAttribute('aria-label','Cartes du Grand Paris');
 const svg='<svg viewBox="'+J.mini.viewBox+'" role="img" aria-hidden="true">'+Object.entries(J.mini.d).map(([c,p])=>'<path data-carte="'+c+'" d="'+p+'"'+(c===CARTE?' class="cur"':'')+'><title>'+esc(J.cartes[c].nom)+'</title></path>').join('')
  +Object.entries(J.mini.lab).map(([c,[x,y]])=>'<text x="'+x+'" y="'+y+'"'+(c===CARTE?' class="cur"':'')+'>'+c+'</text>').join('')+'</svg>';
 const GP_NOUVEAU=Date.parse('2026-12-10T00:00:00+01:00');      /* pastille « Nouveau » : 7 jours après la mise en ligne du Grand Paris (2 décembre 2026) */
 d.innerHTML=svg+(Date.now()<GP_NOUVEAU?'<span class="gpnew">Nouveau</span>':'');document.body.appendChild(d);
 d.querySelectorAll('path').forEach(p=>{const c=p.dataset.carte;if(c===CARTE)return;p.addEventListener('click',()=>{location.href=gpUrl(c);});});
}

/* adresse hors de la base locale : géocodeur IGN ; résultat dans une autre carte → lien vers cette carte (?b=lon,lat ouvre le bâtiment) */
let gpTok=0;
async function gpGeocode(q,n){
 const t=++gpTok;if(q.trim().length<5||n>=5)return [];
 await new Promise(r=>setTimeout(r,350));if(t!==gpTok)return null;      /* une requête par pause de frappe */
 const J=await gpLoad();if(!J)return [];
 let F=[];try{const r=await fetch('https://data.geopf.fr/geocodage/search?limit=10&index=address&q='+encodeURIComponent(q),{signal:AbortSignal.timeout(4000)});F=r.ok?(await r.json()).features||[]:[];}catch(e){return [];}
 if(t!==gpTok)return null;
  const tz=' '+nz(q)+' ';F.sort((a,b)=>tz.includes(' '+nz(b.properties.city||'#')+' ')-tz.includes(' '+nz(a.properties.city||'#')+' '));
 const out=[];
 for(const f of F){const p=f.properties||{},c=gpCarteDe(J,p);if(!c)continue;const [lo,la]=f.geometry.coordinates;
  if(c===CARTE){if(n)continue;const [x,y]=llToW(lo,la);out.push({t:p.name||p.label,s:p.city||'',x:x*2,y:y*2,k:p.type==='street'?1.8:7,street:p.type==='street'});}
  else out.push({t:p.name||p.label,s:(p.city||'')+' · carte '+J.cartes[c].nom+' →',carte:c,href:gpUrl(c,'?b='+lo.toFixed(6)+','+la.toFixed(6))});
  if(out.length>=4)break;}
 return out;
}
/* textes de la page */
if(GPX){const nm=H.nom_carte||'',sub=document.querySelector('#panel .sub'),ap=document.querySelector('#acc p'),q=$('#q'),ah=document.querySelector('#acc h2');
 document.title='Paris-graphie · '+nm;
 if(sub)sub.textContent='Âge, hauteurs, PLU, patrimoine et autorisations d\'urbanisme des immeubles de la carte '+nm+' ('+UNITES.length+' communes). Cherchez une adresse pour ouvrir sa fiche.';
 if(ap)ap.textContent='Les immeubles du Grand Paris, un par un : âge, hauteurs, règles d\'urbanisme, patrimoine. Carte '+nm+'.';
 if(ah)ah.textContent='Paris-graphie · '+nm;
 if(q)q.placeholder='Adresse (ex. 1 place de la Mairie, '+(UNITES[0]||'')+')';}
