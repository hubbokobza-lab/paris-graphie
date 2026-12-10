/* ---------- territoire : Paris (racine du site) ou carte du Grand Paris (/92/, /93/, /94/) ----------
   data.json porte, pour une carte du Grand Paris, son code (H.carte), son nom (H.nom_carte), le nom de ses communes (H.unites)
   et la liste de ses calques (H.ov). « arr » y désigne la commune (1 à n) au lieu de l'arrondissement. */
const CARTE=H.carte||'75',GPX=CARTE!=='75',UNITES=H.unites||[];
const RACINE=GPX?'../':'';           /* racine du site, où se trouvent gp.json et la carte de Paris */
const unitName=a=>!a?'':GPX?(UNITES[a-1]||''):'Paris '+(a===1?'1er':a+'e');
const unitLieu=a=>GPX?(unitName(a)||H.nom_carte||''):'Paris';      /* complément d'adresse pour Google Maps, la BAN… */
/* Grand Paris : le tri des critères ci-dessous lit les données de d2.json. Tant qu'elles ne sont pas arrivées, tous les flux valent zéro et presque
   tous les critères seraient retirés du menu (connexion lente) : on attend donc la fin du chargement avant de continuer. */
if(GPX&&!D2OK){try{await P2;}catch(e){fail("Impossible de charger toutes les données ("+e.message+"). Rechargez la page.");return;}}
if(GPX){
 /* critères : les sources propres à Paris (CVP, PLU bioclimatique, registre des autorisations, BDCOM, risques et fouilles) sont absentes.
    Un critère dont tous les bâtiments tombent dans la même classe n'a rien à montrer : il est retiré du menu. */
 const SANS=new Set(['cvp','hp','dh','rs','ar','ncm','rc']);
 await MKTP;   /* loyers et fiscalité (marche.json) : nécessaires pour juger si leurs critères ont quelque chose à montrer */
 const ech=[];for(let i=0;i<4000;i++)ech.push(Math.floor(i*N/4000));
 for(let i=CRIT.length-1;i>=0;i--){const c=CRIT[i];if(c.id==='neu'||c.id==='arr')continue;
  let vide=SANS.has(c.id);if(!vide){try{const k0=c.cls(ech[0]);vide=ech.every(s=>c.cls(s)===k0);}catch(e){vide=true;}}
  if(!vide&&c.id==='reh')vide=ech.filter(s=>RE[s]>=1900).length<ech.length/100;   /* réhabilitations : relevé de l'Apur, presque vide hors de Paris (moins de 1 % des bâtiments) */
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
 for(const g of L)for(let i=g.items.length-1;i>=0;i--)if(!ok.has(g.items[i].id)&&!g.items[i].tile)g.items.splice(i,1);   /* les fonds en tuiles de l'IGN couvrent toutes les cartes */
 for(let i=L.length-1;i>=0;i--)if(!L[i].items.length)L.splice(i,1);
 /* réseaux de chaleur et de froid : intitulés écrits pour Paris, neutres hors de Paris */
 const NOM={rcu:['Réseaux de chaleur',1,'Réseau de chaleur local'],rfu:['Réseaux de froid',1,'Réseau de froid local'],pdp:[null,1,'Périmètre d\'un réseau local']};
 for(const g of L)for(const o of g.items){const m=NOM[o.id];if(!m)continue;if(m[0])o.n=m[0];o.lab[m[1]]=m[2];}}

/* ---------- Grand Paris : cartes voisines et routage des adresses ----------
   gp.json (racine du site) : cartes (nom, dossier), contour de chaque carte (longitude, latitude), table de routage
   (code INSEE ou code postal → carte). Absent (site de Paris seul) : rien ne s'affiche. */
let GPJ=null;
const gpLoad=()=>GPJ||(GPJ=fetch(RACINE+'gp.json',{cache:'no-cache'}).then(r=>r.ok?r.json():null).catch(()=>null));
const gpUrl=(c,q)=>RACINE+(c==='75'?'':c+'/')+(q||'');
function gpCarteDe(J,p){if(!J||!p)return null;const R=J.routage;
 return R.par_insee[p.citycode]||(p.postcode&&!R.codes_postaux_ambigus[p.postcode]&&R.par_code_postal[p.postcode])||null;}
/* cartes voisines : contour et nom dessinés autour de la carte courante ; un clic à l'intérieur ouvre la carte */
let GPC=[],GPOWN=null,gpHov=null;
const gpRings=R=>R.map(r=>{const a=[];for(const [lo,la] of r){const w=llToW(lo,la);a.push(w[0],w[1]);}return a;});
async function gpNav(){
 const J=await gpLoad();if(!J||!J.contours)return;
 GPOWN=J.contours[CARTE]?gpRings(J.contours[CARTE]):null;
 GPC=Object.keys(J.contours).filter(c=>c!==CARTE&&J.cartes[c]).map(c=>{const rs=gpRings(J.contours[c]);let x0=1e18,y0=1e18,x1=-1e18,y1=-1e18;
  for(const a of rs)for(let i=0;i<a.length;i+=2){x0=Math.min(x0,a[i]);x1=Math.max(x1,a[i]);y0=Math.min(y0,a[i+1]);y1=Math.max(y1,a[i+1]);}
  /* point d'ancrage du nom : le point intérieur d'une grille le plus proche du centre de la boîte */
  const cx=(x0+x1)/2,cy=(y0+y1)/2;let lab=[cx,cy],bd=1e18;for(let i=1;i<24;i++)for(let j=1;j<24;j++){const x=x0+(x1-x0)*i/24,y=y0+(y1-y0)*j/24;if(!pip(rs,x,y))continue;const d=(x-cx)**2+(y-cy)**2;if(d<bd){bd=d;lab=[x,y];}}
  return {c,nom:J.cartes[c].nom,rs,bb:[x0,y0,x1,y1],lab};});
 draw();
}
function gpAt(wx,wy){if(!GPC.length||(GPOWN&&pip(GPOWN,wx,wy)))return null;
 for(const g of GPC)if(wx>=g.bb[0]&&wx<=g.bb[2]&&wy>=g.bb[1]&&wy<=g.bb[3]&&pip(g.rs,wx,wy))return g;return null;}
function drawGp(){
 if(!GPC.length)return;const k=view.k;lx.setTransform(dpr,0,0,dpr,0,0);const X=x=>(x-view.cx)*k+W/2,Y=y=>Hh/2-(y-view.cy)*k;
 const pw=isMob()?0:340,sh=isMob()?sheetH():0;lx.save();lx.lineJoin='round';lx.textAlign='center';lx.textBaseline='middle';
 for(const g of GPC){
  if(X(g.bb[2])<0||X(g.bb[0])>W||Y(g.bb[1])<0||Y(g.bb[3])>Hh)continue;
  lx.beginPath();for(const a of g.rs){lx.moveTo(X(a[0]),Y(a[1]));for(let i=2;i<a.length;i+=2)lx.lineTo(X(a[i]),Y(a[i+1]));lx.closePath();}
  lx.fillStyle=g===gpHov?'rgba(146,190,228,.2)':'rgba(146,190,228,.07)';lx.fill();lx.strokeStyle=g===gpHov?'rgba(255,255,255,.95)':'rgba(235,242,248,.6)';lx.lineWidth=1.4;lx.stroke();
  /* nom : à un point fixe de la carte voisine (il ne bouge pas quand on déplace la vue), affiché s'il est à l'écran */
  const sx=X(g.lab[0]),sy=Y(g.lab[1]),big=!isMob();
  lx.font='600 '+(big?15:13)+'px "Avenir Next",Avenir,Inter,system-ui,sans-serif';const hw=Math.max(lx.measureText(g.nom).width,90)/2;
  if(sx<pw+hw||sx>W-hw||sy<20||sy>Hh-sh-20)continue;
  lx.lineWidth=4;lx.strokeStyle='rgba(15,26,36,.85)';lx.fillStyle='#fff';lx.strokeText(g.nom,sx,sy-8);lx.fillText(g.nom,sx,sy-8);
  lx.font='500 '+(big?11.5:10.5)+'px "Avenir Next",Avenir,Inter,system-ui,sans-serif';lx.fillStyle='#92bee4';lx.strokeText('Ouvrir la carte →',sx,sy+9);lx.fillText('Ouvrir la carte →',sx,sy+9);
 }
 lx.restore();
}
function gpHover(x,y){if(!GPC.length)return;const [wx,wy]=s2w(x,y),g=pick(wx,wy)>=0?null:gpAt(wx,wy);if(g!==gpHov){gpHov=g;cv.style.cursor=g?'pointer':'';draw();}}

/* adresse hors de la base locale : géocodeur IGN ; résultat dans une autre carte → lien vers cette carte (?b=lon,lat ouvre le bâtiment) */
/* Classement des réponses du géocodeur (même règle que l'API) : la voie écrite telle quelle l'emporte, puis la commune écrite, lue après
   la dernière virgule, sinon dans ce qui reste une fois la voie retirée (« 24 rue de Paris, Montreuil » désigne Montreuil, pas la rue de Montreuil à Paris). */
const GP_VIDES=new Set(['de','du','des','la','le','les','d','l','a','au','aux','et','en','sur','sous']);
const gpNz=t=>String(t||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ').trim();   /* ponctuation comprise (virgule avant la commune) */
function gpClasser(q,F){
 const i=q.lastIndexOf(','),zq=' '+gpNz(q)+' ',zh=i>=0?' '+gpNz(q.slice(i+1))+' ':null;
 return F.map((f,k)=>{const p=f.properties||{},st=gpNz(p.street||(p.type==='street'?p.name:'')||''),ci=gpNz(p.city||'#');
  const contig=!!st&&zq.includes(' '+st+' '),reste=zh||(contig?zq.replace(' '+st+' ',' '):zq);
  const ville=reste.includes(' '+ci+' ')||(!!p.postcode&&reste.includes(' '+p.postcode+' '))||(String(p.citycode||'').startsWith('751')&&reste.includes(' paris '));
  const sig=st.split(' ').slice(1).filter(w=>w.length>2&&!GP_VIDES.has(w)),voie=!sig.length||sig.some(w=>zq.includes(' '+w+' '));
  return {f,k,voie,ville,rang:2*contig+ville};}).sort((a,b)=>b.rang-a.rang||a.k-b.k);
}
let gpTok=0;
async function gpGeocode(q,n){
 const t=++gpTok;if(q.trim().length<5||n>=5)return [];
 await new Promise(r=>setTimeout(r,350));if(t!==gpTok)return null;      /* une requête par pause de frappe */
 const J=await gpLoad();if(!J)return [];
 let F=[];try{const r=await fetch('https://data.geopf.fr/geocodage/search?limit=10&index=address&q='+encodeURIComponent(q),{signal:AbortSignal.timeout(4000)});F=r.ok?(await r.json()).features||[]:[];}catch(e){return [];}
 if(t!==gpTok)return null;
 F=gpClasser(q,F).filter(x=>x.voie).map(x=>x.f);
 const out=[];
 for(const f of F){const p=f.properties||{},c=gpCarteDe(J,p);if(!c)continue;const [lo,la]=f.geometry.coordinates;
  if(c===CARTE){if(n)continue;const [x,y]=llToW(lo,la);out.push({t:p.name||p.label,s:p.city||'',x:x*2,y:y*2,k:p.type==='street'?1.8:7,street:p.type==='street'});}
  else out.push({t:p.name||p.label,s:(p.city||'')+' · carte '+J.cartes[c].nom+' →',carte:c,href:gpUrl(c,'?b='+lo.toFixed(6)+','+la.toFixed(6))});
  if(out.length>=4)break;}
 return out;
}
/* textes de la page (les mêmes que ceux écrits dans la page à sa fabrication, step_site.seo_carte : titre de l'accueil visible dès le chargement) */
if(GPX){const nm=H.nom_carte||'',sub=document.querySelector('#panel .sub'),ap=document.querySelector('#acc p'),q=$('#q'),ah=document.querySelector('#acc h2');
 if(sub)sub.textContent='Âge, hauteurs, PLU, patrimoine et autorisations d\'urbanisme des immeubles de la carte '+nm+' ('+UNITES.length+' communes). Cherchez une adresse pour ouvrir sa fiche.';
 if(ap)ap.textContent='Les immeubles du Grand Paris, un par un : âge, hauteurs, règles d\'urbanisme, patrimoine.';
 if(ah){const sp=document.createElement('span');sp.className='accn';sp.textContent=nm;ah.textContent='Paris-graphie';ah.appendChild(sp);}
 if(q)q.placeholder='Adresse (ex. 1 place de la Mairie, '+(UNITES[0]||'')+')';
 {const z=$('#zr');if(z){const t='Recadrer sur la carte '+nm;if(z.title)z.title=t;z.setAttribute('aria-label',t);}}}
