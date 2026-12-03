// ---------- Analyse d'une liste d'adresses (aussi utilisable par une IA : ?adresses=a|b|c, ou window.parisGraphie.analyse([...])) ----------
const ABRV={bd:'boulevard',bld:'boulevard',boul:'boulevard',av:'avenue',ave:'avenue',r:'rue',pl:'place',fg:'faubourg',fbg:'faubourg',st:'saint',ste:'sainte',sq:'square',imp:'impasse',pass:'passage',qu:'quai',all:'allee',cr:'cours',che:'chemin',vla:'villa',cite:'cite',gal:'galerie',rte:'route',pont:'pont',prom:'promenade',sent:'sentier',carr:'carrefour',rpt:'rond point'};
function parseAdr(l){
 let x=nz(String(l).replace(/\b(75|9[1-5])\d{3}\b.*$/,'').replace(GPX?/$^/:/,?\s*paris\s*(\d{1,2}\s*(e|er|eme|ème))?\s*$/i,'').replace(/[,;]/g,' '));
 if(GPX)x=qUnit(x).trim();
 const m=x.match(/^(\d+)\s*(?:(bis|ter|quater|b|t|q)\b)?(?:\s*(?:a|à|et|-)\s*\d+\s*(?:bis|ter)?)?\s+(.*)$/);
 let num=null,suf='',voie=x;if(m){num=m[1];suf=m[2]||'';voie=m[3];}
 suf={b:'bis',t:'ter',q:'quater'}[suf]||suf;
 voie=voie.split(' ').map(w=>ABRV[w]||w).join(' ').replace(/\bsaint (\w)/g,'saint $1');
 return {num,suf,voie};
}
async function adrSug(line,n=6){   // suggestions d'adresses pour une ligne saisie (même logique que la recherche)
 const A=await loadAddr();if(!A)return [];const p=parseAdr(line);const ws=(p.voie||'').split(' ').filter(w=>w.length>1&&!['de','du','des','la','le','les'].includes(w));if(!ws.length)return [];
 let c=A.filter(s=>ws.every(w=>s.z.includes(w)));
 if(!c.length){   // faute de frappe : chaque mot comparé aux mots de la voie (distance d'édition)
  const ed=(x,y)=>{if(Math.abs(x.length-y.length)>2)return 9;let p=[...Array(y.length+1).keys()];for(let i=1;i<=x.length;i++){const q=[i];for(let j=1;j<=y.length;j++)q[j]=Math.min(p[j]+1,q[j-1]+1,p[j-1]+(x[i-1]===y[j-1]?0:1));p=q;}return p[y.length];};
  const sc=s=>{const Z=s.z.split(' ');let t=0;for(const w of ws){let b=9;for(const z of Z){const d=z.startsWith(w)?0:ed(w,z);if(d<b)b=d;}t+=b<=(w.length>=6?2:w.length>=4?1:0)?b:20;}return t;};
  c=A.map(s=>[sc(s),s]).filter(x=>x[0]<20).sort((a,b)=>a[0]-b[0]||a[1].n.length-b[1].n.length).slice(0,20).map(x=>x[1]);}
 const joined=ws.join(' ');c.sort((a,b)=>((a.z.startsWith(joined)?0:a.z.includes(joined)?1:2)-(b.z.startsWith(joined)?0:b.z.includes(joined)?1:2))||a.n.length-b.n.length);
 const out=[];for(const s of c.slice(0,20)){
  if(p.num){const want=nz(p.num+(p.suf?' '+p.suf:''));let e=s.a.find(q=>nz(q[0])===want);
   if(!e){let bd=1e9;for(const q of s.a){const d=Math.abs(parseInt(q[0])-+p.num);if(d<bd){bd=d;e=q;}}}
   if(e)out.push({t:e[0]+' '+s.n,s:unitName(e[3])});}
  else out.push({t:s.n,s:(GPX?unitName(s.a[0][3])+' · ':'')+s.a.length+' numéros',street:true});
  if(out.length>=n)break;}
 return out;
}
async function locAdr(l,u0){
 const A0=await loadAddr();if(!A0)return null;const p=parseAdr(l);if(!p.voie)return null;
 const u=u0||(GPX?QU:0),A=u?A0.filter(s=>s.a.some(e=>e[3]===u)).map(s=>Object.assign({},s,{a:s.a.filter(e=>e[3]===u)})):A0;
 const ws=p.voie.split(' ').filter(w=>!['de','du','des','la','le','les','l','d'].includes(w));
 const hasW=(z,w)=>(' '+z+' ').includes(' '+w+' ')||(w.length>=4&&(' '+z).includes(' '+w));   // mot entier (ou début de mot)
 let c=A.filter(s=>ws.every(w=>hasW(s.z,w)));
 if(!c.length&&ws.length>2)c=A.filter(s=>ws.filter(w=>hasW(s.z,w)).length>=ws.length-1);
 if(!c.length)return null;
 c.sort((a,b)=>(a.z===p.voie?0:a.z.endsWith(p.voie)?1:2)-(b.z===p.voie?0:b.z.endsWith(p.voie)?1:2)||a.n.length-b.n.length);
 const s=c[0];let e=null,ap=false;
 if(p.num){const want=nz(p.num+(p.suf?' '+p.suf:''));e=s.a.find(q=>nz(q[0])===want)||s.a.find(q=>nz(q[0]).split(' ')[0]===p.num);
  if(!e){let bd=1e9;for(const q of s.a){const d=Math.abs(parseInt(q[0])-+p.num);if(d<bd&&(parseInt(q[0])-+p.num)%2===0){bd=d;e=q;}}if(e&&bd>6)e=null;ap=!!e;}}
 if(!e)return {q:l,adr:s.n,ok:false,note:p.num?'numéro introuvable sur cette voie':'pas de numéro'};
 const wx=e[1]/2,wy=e[2]/2;let b=pick(wx,wy);
 if(b<0)for(const [dx,dy] of [[2,0],[-2,0],[0,2],[0,-2],[4,4],[-4,4],[4,-4],[-4,-4],[8,0],[-8,0],[0,8],[0,-8],[12,0],[-12,0],[0,12],[0,-12],[16,16],[-16,16],[16,-16],[-16,-16],[20,0],[-20,0],[0,20],[0,-20]]){b=pick(wx+dx,wy+dy);if(b>=0)break;}
 return {q:l,adr:e[0]+' '+s.n,ok:b>=0,b,x:wx,y:wy,ap,note:b<0?'aucun bâtiment à cette adresse':''};
}
const LOC_BAN={G:'interdit à la location depuis le 1er janvier 2025',F:'interdit à la location à partir du 1er janvier 2028',E:'interdit à la location à partir du 1er janvier 2034'};
const strip=x=>String(x).replace(/<[^>]+>/g,'').replace(/\s+/g,' ').trim();
function bldRow(b){
 const [lo,la]=bldLonLat(b),r={'Carte':H.nom_carte||'Paris','Commune':GPX?unitName(ARR[b]):'Paris','Arrondissement':GPX?'':ARR[b]?ARR[b]+(ARR[b]===1?'er':'e'):'','Année de construction':AN[b]||'','Hauteur médiane (m)':HM[b]?(HM[b]/10).toFixed(1).replace('.',','):'','Hauteur maximale (m)':HX[b]?(HX[b]/10).toFixed(1).replace('.',','):'','Niveaux':nivOf(b),'Emprise au sol (m²)':Math.round(area[b]),'Surface de plancher estimée (m²)':nf.format(Math.round(SPL(b)*.6/10)*10)+' à '+nf.format(Math.round(SPL(b)*.8/10)*10)};
 if(GPX)delete r['Arrondissement'];
 for(const c of CRIT){if(['neu','yr','arr','per','hm','hx','niv'].includes(c.id))continue;let i;try{i=c.cls(b);}catch(e){continue;}if(i==null||c.lab[i]==null)continue;r[strip(c.name)]=strip(c.lab[i]);}
 {const v=vacOf(b);if(v.c){r['Suspicion de vacance (sur 5)']=v.c===6?'transformation':(v.sc??v.c);r['Fiabilité de l\'indice (sur 5)']=v.f;r['Motif']=v.why;const o=occOf(b);if(o&&o.ok&&v.c<6)r['Occupation apparente (%)']=Math.round(o.r*100);}}
 const d=r['DPE, étiquette énergie'];if(d&&LOC_BAN[d])r['Location (loi Climat)']=LOC_BAN[d];
 r['Lien']=location.origin+location.pathname+'?b='+lo.toFixed(6)+','+la.toFixed(6);r['lon']=+lo.toFixed(6);r['lat']=+la.toFixed(6);
 return r;
}
async function ownInto(r,b){const D=await loadArr(ARR[b]);const O=D&&D.o&&D.o[b];if(!O||!O.length)return;const P=O.filter(o=>o[4]);
 if(P[0]){r['Propriétaire principal']=P[0][0]+(P[0][1]?' ('+P[0][1]+')':'');r['SIREN du propriétaire']=P[0][2];r['Fiche entreprise']=P[0][2]?'https://annuaire-entreprises.data.gouv.fr/entreprise/'+P[0][2]:'';}
 if(P.length>1)r['Autres propriétaires']=P.slice(1).map(o=>o[0]).join(' ; ');}
/* Grand Paris : chaque adresse est d'abord située par le géocodeur IGN. Dans cette carte : calcul local (commune imposée) ;
   dans une autre carte : lecture de son accès statique (api/voies ou api/lots), mêmes colonnes. Un tableau peut ainsi mêler Paris et la petite couronne. */
async function geoAdr(t){const J=await gpLoad();if(!J)return null;
 try{const r=await fetch('https://data.geopf.fr/geocodage/search?limit=10&index=address&q='+encodeURIComponent(t),{signal:AbortSignal.timeout(6000)});const F=r.ok?(await r.json()).features||[]:[];
  const C=gpClasser(t,F),tete=C[0];   /* voie puis commune écrites : même classement que l'API */
  if(tete&&tete.ville&&tete.voie&&!gpCarteDe(J,tete.f.properties))return {hors:tete.f.properties.label};   /* la commune écrite est hors du périmètre */
  const iv=t.lastIndexOf(','),L=iv>=0?gpNz(t.slice(iv+1)).replace(/\b\d{5}\b/g,'').trim():'';
  if(L&&!(tete&&tete.ville)){   /* commune écrite après la virgule, sans voie de ce nom chez elle : est-elle dans le périmètre ? (comme l'API) */
   const m=await fetch('https://data.geopf.fr/geocodage/search?limit=3&index=address&type=municipality&q='+encodeURIComponent(L),{signal:AbortSignal.timeout(6000)}).then(r=>r.ok?r.json():null).catch(()=>null);
   const h=(m&&m.features||[]).find(f=>gpNz(f.properties.city||f.properties.name||'')===L&&(f.properties.score||0)>.8);
   if(h&&!gpCarteDe(J,h.properties))return {hors:h.properties.label||h.properties.city};}
  for(const {f,voie} of C){if(!voie)continue;const c=gpCarteDe(J,f.properties);if(c)return {carte:c,p:f.properties,lon:f.geometry.coordinates[0],lat:f.geometry.coordinates[1]};}}catch(e){}
 return null;}
const API_IDX={};
const API_LOT={};
async function rowAutreCarte(t,g){
 const J=await gpLoad(),base=gpUrl(g.carte),nomc=J.cartes[g.carte].nom,p=g.p,row={'Adresse saisie':t,'Adresse trouvée':p.label,'Statut':''};
 const I=await(API_IDX[g.carte]||(API_IDX[g.carte]=getJson(base+'api/voies.json').catch(()=>null)));
 if(!I){row.Statut='carte '+nomc+' : accès aux données indisponible';return row;}
 const vz=nz(p.street||p.name||''),cz=nz(p.city||'');
 const v=I.voies.find(x=>nz(x[0])===vz&&(!x[2]||nz(x[2])===cz))||I.voies.find(x=>nz(x[0])===vz);
 if(!v){row.Statut='voie absente des données ('+nomc+')';return row;}
 const lot=v[3]&&base+'api/lots/'+v[3]+'.json';   /* Grand Paris : voies regroupées par paquets (api/lots), un paquet sert plusieurs adresses */
 const V=await(lot?(API_LOT[lot]||(API_LOT[lot]=getJson(lot))).then(L=>L.voies[v[1]]&&Object.assign({commune:L.commune},L.voies[v[1]])):getJson(base+'api/voies/'+v[1]+'.json')).catch(()=>null);if(!V){row.Statut='voie absente des données ('+nomc+')';return row;}
 const num=String(p.housenumber||'').toLowerCase().replace(/^(\d+)\s*(bis|ter|quater|b|t|q)?$/,(m,n,x)=>n+(x?' '+({b:'bis',t:'ter',q:'quater'}[x]||x):''));
 let k=V.numeros[num],approx=false;
 if(k==null&&p.housenumber){const n0=parseInt(p.housenumber);let bd=1e9;for(const [n,b] of Object.entries(V.numeros)){const d=Math.abs(parseInt(n)-n0);if((parseInt(n)-n0)%2===0&&d<bd){bd=d;k=b;}}if(bd>6)k=null;else approx=true;}
 Object.assign(row,{'Carte':nomc,'Commune':V.commune||(g.carte==='75'?(p.district||p.city||'Paris'):p.city||'')});
 if(k==null){const ns=Object.keys(V.numeros).map(n=>parseInt(n)).filter(n=>n>0).sort((a,b)=>a-b);row.Statut='aucun bâtiment à cette adresse'+(ns.length?' (numéros connus sur la voie : '+ns[0]+' à '+ns[ns.length-1]+')':'');return row;}
 row.Statut=approx?'ok (numéro voisin)':'ok';
 V.champs.forEach((c,i)=>{const x=V.batiments[k][i];if(x!=null&&x!=='')row[c]=x;});
 if(row.lon)row['Lien']=new URL(base,location.href).href+'?b='+row.lon+','+row.lat;
 return row;}
async function analyse(list,walk=true){const out=[],B=[];const G=await gpLoad();
 list=list.map(l=>String(l).trim()).filter(Boolean);
 const GS=new Array(list.length).fill(null);if(G){let j=0;const w=async()=>{while(j<list.length){const k=j++;GS[k]=await geoAdr(list[k]);}};await Promise.all([w(),w(),w(),w(),w(),w()]);}   /* géocodage, 6 à la fois */
 for(let li=0;li<list.length;li++){const t=list[li];
 let g=GS[li];
 if(g&&g.hors){out.push({'Adresse saisie':t,'Adresse trouvée':g.hors,'Statut':'hors périmètre (Paris et Métropole du Grand Paris)'});B.push(-1);continue;}
 if(g&&g.carte!==CARTE){out.push(await rowAutreCarte(t,g));B.push(-1);continue;}
 let a=await locAdr(t,GPX&&g?(H.insee||[]).indexOf(g.p.citycode)+1:0);
 if((!a||!a.ok)&&g){const [x,y]=llToW(g.lon,g.lat),b=bldAt([0,x*2,y*2]);if(b>=0)a={q:t,adr:g.p.label,ok:true,b,note:''};}   /* adresse inconnue de la base locale : position du géocodeur */
 const row=Object.assign({'Adresse saisie':t,'Adresse trouvée':a?a.adr:'','Statut':!a?'adresse introuvable':a.ok?(a.ap?'ok (numéro voisin)':'ok'):a.note},a&&a.ok?bldRow(a.b):{});
 if(!a||!a.ok){const S=await adrSug(t,3);if(S.length)row['Suggestion']=S.map(x=>x.t).join(' ; ');}
 out.push(row);B.push(a&&a.ok?a.b:-1);}
 if(walk){let i=0;const W=async()=>{while(i<B.length){const k=i++;if(B[k]<0)continue;const w=await walkFor(B[k]).catch(()=>null);if(!w||!w.length)continue;
   const r=out[k];r['Métro ou RER le plus proche']=w[0].n;r['Distance à pied (m)']=w[0].m;r['Temps à pied (min)']=w[0].min;
   if(w[1]){r['Deuxième station']=w[1].n;r['Distance à pied, deuxième station (m)']=w[1].m;}}};
  await Promise.all([W(),W(),W(),W()]);}
 for(let k=0;k<B.length;k++)if(B[k]>=0)await ownInto(out[k],B[k]);
 return out;}
function colSrc(k){const P=parisGraphie.sources().producteur_par_champ;if(P[k])return P[k];
 if(k==='Arrondissement')return 'Ville de Paris';if(k==='Commune'||k==='Carte')return 'IGN (Admin Express)';if(/^(Adresse|Statut|Suggestion|Lien|lon|lat)/.test(k))return k.startsWith('Adresse trouvée')||k==='Suggestion'?'Base Adresse Nationale':'';
 if(/Métro|station|Distance à pied|Temps à pied/i.test(k))return 'IDFM (gares), itinéraire piéton IGN';
 if(/propriétaire|SIREN|Fiche entreprise/i.test(k))return 'DGFiP (locaux des personnes morales), annuaire des entreprises';
 if(/Fiabilité|Motif/.test(k))return 'Déduction (Insee Sirene, permis, Apur)';return '';}
function toCsv(rows){const K=[];for(const r of rows)for(const k of Object.keys(r))if(!K.includes(k))K.push(k);
 const q=v=>{v=v==null?'':String(v);return /[;"\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;};
 return '\ufeff'+[K.map(k=>q(colSrc(k)?k+' ['+colSrc(k)+']':k)).join(';')].concat(rows.map(r=>K.map(k=>q(r[k])).join(';'))).join('\r\n');}
function bldAt(e){const wx=e[1]/2,wy=e[2]/2;let b=pick(wx,wy);if(b<0)for(const [dx,dy] of [[2,0],[-2,0],[0,2],[0,-2],[4,4],[-4,4],[4,-4],[-4,-4],[8,0],[-8,0],[0,8],[0,-8]]){b=pick(wx+dx,wy+dy);if(b>=0)break;}return b;}
/* parcelle de chaque bâtiment (identifiant cadastral, contenance) et bâtiments de chaque parcelle : même rattachement que la carte
   (liste « c » des fichiers de détail : la parcelle qui couvre la plus grande part de l'emprise vient en tête) */
let PIDX=null;
function parIdx(){if(!PIDX)PIDX=(async()=>{const de={},M=new Map(),ad={},bd={};
  for(const a of new Set(ARR)){const D=await loadArr(a);if(!D)continue;
   for(const s in (D.c||{})){const L=D.c[s];if(!L||!L.length)continue;de[s]=L[0];if(!M.has(L[0][0]))M.set(L[0][0],[]);M.get(L[0][0]).push(+s);}
   for(const s in (D.a||{}))ad[s]=D.a[s];
   for(const s in (D.n||{}))if(D.n[s]&&D.n[s][0])bd[s]=D.n[s][0];}
  for(const L of M.values())L.sort((p,q)=>area[q]-area[p]);
  return {de,M,ad,bd};})();return PIDX;}
async function dumpStreets(i0,i1){   // utilisé par le robot pour publier l'accès statique api/ (lisible par les IA)
 const A=await loadAddr(),out=[],X=await parIdx();
 const ligne=async b=>{const r=bldRow(b);delete r['Lien'];await ownInto(r,b);const p=X.de[b],ad=X.ad[b];
  if(ad&&ad.length)r['Adresses du bâtiment']=ad.slice(0,6).join(' ; ');
  if(X.bd[b])r['Identifiant BDNB (groupe de bâtiments)']=X.bd[b];
  if(p){r['Parcelle cadastrale']=p[0];if(p[1])r['Contenance de la parcelle (m²)']=p[1];}return r;};
 for(const s of A.slice(i0,i1)){const B={},N={},P={};
  for(const e of s.a){const b=bldAt(e);if(b<0)continue;if(!(b in B))B[b]=await ligne(b);N[e[0]]=b;}
  /* les autres bâtiments des mêmes parcelles (fond de cour, aile sans adresse) : l'API répond à la parcelle, comme la carte */
  for(const b of Object.keys(B)){const p=X.de[b];if(!p||P[p[0]])continue;const L=X.M.get(p[0])||[];P[p[0]]=L.slice(0,60);
   for(const o of P[p[0]])if(!(o in B))B[o]=await ligne(o);}
  out.push({voie:s.n,commune:GPX?unitName(s.a[0][3]):'',numeros:N,batiments:B,parcelles:P});}
 return {total:A.length,out};
}
/* licence de réutilisation d'une source, lue dans son libellé ou déduite du producteur (à vérifier sur la page du jeu de données) */
function licOf(t,u){const z=(t||'')+' '+(u||'');if(/ODbL|OpenStreetMap/i.test(z))return 'ODbL 1.0';if(/CC BY/i.test(z))return 'CC BY 4.0';if(/Licence Ouverte/i.test(z))return 'Licence Ouverte 2.0 (Etalab)';
 if(/^(Calcul|Déduction)/i.test(t||''))return 'calcul Paris-graphie à partir des sources citées';
 if(/opendata\.paris\.fr|apur|Ville de Paris/i.test(z))return 'ODbL 1.0';
 if(/data\.gouv\.fr|ign\.fr|geoportail|insee|DGFiP|IGN|Sirene|Base Adresse|ADEME|CSTB|IDFM|Mobilités|SDES|Ministère|Cerema|État|Loi Climat/i.test(z))return 'Licence Ouverte 2.0 (Etalab)';
 return 'voir la page de la source';}
function srcAll(){const P=Object.fromEntries(CRIT.filter(c=>!['neu','yr','arr','per'].includes(c.id)).map(c=>[strip(c.name),orgOf(c.id)]).concat([['Année de construction','Apur'],['Hauteur médiane (m)','Apur'],['Hauteur maximale (m)','Apur'],['Emprise au sol (m²)','Apur (calcul)'],['Niveaux','CSTB (BDNB), sinon estimé par la hauteur (Apur)'],['Surface de plancher estimée (m²)','Calcul : emprise × niveaux, moins 20 à 40 %'],['Suspicion de vacance (sur 5)','Déduction (Insee Sirene, permis, Apur)'],['Propriétaire principal','DGFiP (locaux des personnes morales)'],['SIREN du propriétaire','DGFiP (locaux des personnes morales)'],['Location (loi Climat)','Loi Climat et résilience, d\'après l\'étiquette DPE (ADEME)'],['Identifiant BDNB (groupe de bâtiments)','CSTB (BDNB)'],['Parcelle cadastrale','DGFiP (plan cadastral)'],['Contenance de la parcelle (m²)','DGFiP (plan cadastral)'],['Adresses du bâtiment','Base Adresse Nationale']]));
 return {methodologie:METH,licences:'Chaque source garde sa licence : ODbL 1.0 (mention de la source et partage à l\'identique de la base dérivée) ou Licence Ouverte 2.0 (mention de la source). La licence indiquée est lue dans le libellé de la source ou déduite du producteur ; elle se vérifie sur la page du jeu de données.',
  sources:Object.keys(SRC).filter(k=>SRC[k][1]).map(k=>({id:k,source:SRC[k][0],url:SRC[k][1],licence:licOf(SRC[k][0],SRC[k][1]),extrait_le:SRCD[k]||null})),
  producteur_par_champ:P,licence_par_champ:Object.fromEntries(Object.entries(P).map(([k,v])=>[k,licOf(v,'')]))};}
window.parisGraphie={analyse,toCsv,bldRow,dumpStreets,sources:srcAll};
{const box=document.createElement('div');box.id='alst';box.hidden=true;
 box.innerHTML='<div class="alp"><div class="alh"><b>Analyse d\'une liste d\'adresses</b><button id="alx" aria-label="Fermer">✕</button></div>'
  +'<div class="k">Une adresse par ligne, à Paris ou dans la Métropole du Grand Paris (la commune aide). Exemple : 12 rue de Rivoli, 75004 Paris ; 24 rue de Paris, Montreuil</div>'
  +'<textarea id="alt" rows="7" spellcheck="false" placeholder="12 rue de Rivoli\n3 bd Haussmann\n27 rue La Fayette"></textarea>'
  +'<div id="alsg" hidden></div>'+'<div class="alb"><button id="alg">Analyser</button><button id="alv" disabled>Voir sur la carte</button><button id="alc" disabled>Exporter (Excel, CSV)</button><span class="k" id="als"></span></div><div id="alr"></div></div>';
 document.body.appendChild(box);
 const sb=document.createElement('button');sb.id='alo';sb.type='button';sb.textContent='Analyser une liste d\'adresses';$('#srch').after(sb);
 let ROWS=[];
 const run=async()=>{const L=$('#alt').value.split(/\n+/).map(s=>s.trim()).filter(Boolean).slice(0,500);$('#als').textContent='Analyse de '+L.length+' adresses…';
  ROWS=await analyse(L);const ok=ROWS.filter(r=>/^ok/.test(r.Statut)).length;$('#als').textContent=ok+' sur '+ROWS.length+' adresses localisées';$('#alc').disabled=!ROWS.length;
  const K=[];for(const r of ROWS)for(const k of Object.keys(r))if(!K.includes(k)&&!['Adresse saisie','lon','lat','Lien'].includes(k))K.push(k);
  $('#alr').innerHTML='<table><tr><th>N°</th><th>Saisie</th>'+K.map(k=>'<th>'+esc(k)+(colSrc(k)?'<div class="k" style="font-weight:400;font-size:var(--fs-xs)">'+esc(colSrc(k))+'</div>':'')+'</th>').join('')+'</tr>'+ROWS.map((r,i)=>'<tr data-i="'+i+'"'+(/^ok/.test(r.Statut)?'':' class="ko"')+'><td>'+(i+1)+'</td><td>'+esc(r['Adresse saisie'])+'</td>'+K.map(k=>'<td>'+esc(r[k]??'')+'</td>').join('')+'</tr>').join('')+'</table>';
  $('#alr').querySelectorAll('tr[data-i]').forEach(tr=>tr.onclick=()=>{const r=ROWS[+tr.dataset.i];if(!/^ok/.test(r.Statut))return;if(r['Carte']&&r['Carte']!==(H.nom_carte||'Paris')&&r['Lien']){location.href=r['Lien'];return;}box.hidden=true;PINH=PINS.findIndex(p=>p.n===+tr.dataset.i+1);goTo(Object.assign({t:r['Adresse trouvée'],k:7},xyOf(r)));});
  /* repères numérotés sur la carte : le numéro est celui de la ligne du tableau ; les adresses d'une autre carte restent dans le tableau, avec leur lien */
  const ici=H.nom_carte||'Paris';setPins(ROWS.map((r,i)=>{if(!/^ok/.test(r.Statut)||!r.lon||(r['Carte']&&r['Carte']!==ici))return null;const [x,y]=llToW(r.lon,r.lat);return {x,y,n:i+1,t:r['Adresse trouvée']};}).filter(Boolean),'a');
  const np=PINS.length,na=ok-np;$('#alv').disabled=!np;
  pinChip(np?np+' adresse'+(np>1?'s':'')+' repérée'+(np>1?'s':'')+(na>0?' ('+na+' sur une autre carte)':''):'',()=>{box.hidden=false;},()=>{setPins([],'');pinChip();$('#alv').disabled=true;});};
 const xyOf=r=>{const [x,y]=llToW(r.lon,r.lat);return {x:x*2,y:y*2};};
 { // suggestions d'adresse pour la ligne en cours de saisie
  const ta=$('#alt'),sb_=$('#alsg');let S=[],si=-1,tm=0;
  const cur=()=>{const v=ta.value,p=ta.selectionStart,a0=v.lastIndexOf('\n',p-1)+1,e0=v.indexOf('\n',p);return [a0,e0<0?v.length:e0];};
  const show=()=>{sb_.innerHTML='';S.forEach((r,i)=>{const d=document.createElement('div');d.className=i===si?'on':'';d.innerHTML=esc(r.t)+' <span class="k">'+esc(r.s)+'</span>';d.onmousedown=ev=>{ev.preventDefault();pickS(i);};sb_.appendChild(d);});sb_.hidden=!S.length;};
  const pickS=i=>{const [a0,e0]=cur(),r=S[i];const ins=r.street?'':r.t;const v=ta.value;
   if(r.street){const p=parseAdr(v.slice(a0,e0));ta.value=v.slice(0,a0)+(p.num?p.num+' ':'')+r.t+v.slice(e0);}else ta.value=v.slice(0,a0)+ins+v.slice(e0);
   const np=a0+(r.street?(parseAdr(v.slice(a0,e0)).num?parseAdr(v.slice(a0,e0)).num.length+1:0)+r.t.length:ins.length);ta.focus();ta.setSelectionRange(np,np);S=[];show();};
  ta.addEventListener('input',()=>{clearTimeout(tm);tm=setTimeout(async()=>{const [a0,e0]=cur(),l=ta.value.slice(a0,e0).trim();S=l.length<3?[]:await adrSug(l);si=-1;show();},180);});
  ta.addEventListener('keydown',ev=>{if(sb_.hidden)return;if(ev.key==='ArrowDown'){si=Math.min(S.length-1,si+1);show();ev.preventDefault();}else if(ev.key==='ArrowUp'){si=Math.max(0,si-1);show();ev.preventDefault();}else if(ev.key==='Enter'&&si>=0){pickS(si);ev.preventDefault();}else if(ev.key==='Escape'){S=[];show();}});
  ta.addEventListener('blur',()=>setTimeout(()=>{S=[];show();},150));
 }
 $('#alg').onclick=run;$('#alv').onclick=()=>{box.hidden=true;pinFit();};$('#alx').onclick=()=>box.hidden=true;sb.onclick=()=>{box.hidden=false;$('#alt').focus();};
 $('#alc').onclick=()=>{const u=URL.createObjectURL(new Blob([toCsv(ROWS)],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=u;a.download='paris-graphie-adresses.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);};
 const P=new URLSearchParams(location.search);
 if(P.get('adresses')){$('#alt').value=P.get('adresses').split('|').slice(0,50).join('\n');   /* liste venue d'un lien : 50 adresses au plus */box.hidden=false;run();}
 if(P.get('c')){const c=CRIT.find(x=>x.id===P.get('c'));if(c)setTimeout(()=>{setCrit(c);const b=document.querySelector('#scroll button[data-id="'+c.id+'"]');const d=b&&b.closest('details.lsec');if(d)d.open=true;},250);}
 if(P.get('coupe')){const v=P.get('coupe').split(',').map(Number);if(v.length>=4&&v.slice(0,4).every(isFinite)){if(isFinite(v[4])&&v[4]>0)LDg=Math.min(DMAX,Math.max(.1,v[4]));const A=llToW(v[0],v[1]),B=llToW(v[2],v[3]);setTimeout(()=>{goTo({t:'',x:A[0]+B[0],y:A[1]+B[1],k:6});cutShow(A,B).catch(()=>{});},700);}}
 if(P.get('b')){const [lo,la]=P.get('b').split(',').map(Number);if(isFinite(lo)&&isFinite(la)){const [x,y]=llToW(lo,la);setTimeout(()=>goTo({t:'',x:x*2,y:y*2,k:7}),300);}}
}
new ResizeObserver(()=>{const first=W===1;resize();if(first)fit();draw();}).observe(cv);
resize();fit();
setCrit(CRIT[0]);ready=true;
/* mode avancé : critères et calques spécialisés masqués par défaut (toujours trouvables par la recherche de calques) */
{const AC=new Set(['occ','vac','reh','sur','ncm','soc','bur','ges','mur','toit','co2','pd','sf','rc','pm','dv','sa','ne','se','cl','arr','rs','ar','dh']);
 const AG=new Set(['Hébergement touristique','Culture et cultes','Commerces','Cadastre','Voirie','Archéologie','Îlots de chaleur','PLU : secteurs et réserves','Sous-sol et risques','Mobilité']);
 const AS=new Set(['Ensoleillement','Filtres','Marché (DVF)','Occupants (Sirene)','Sous-sol et fouilles']);
 /* profil : chaque métier retrouve ses calques sans passer par le mode avancé (c : critères, g : groupes de calques, s : sections) ; ?profil=archi|invest|part|urba */
 const PROF={archi:{c:'reh sur mur toit co2 dh rs ar pd sf rc',g:['Cadastre','Voirie','Archéologie','Sous-sol et risques','PLU : secteurs et réserves','Îlots de chaleur'],s:['Ensoleillement','Sous-sol et fouilles']},
  invest:{c:'occ vac bur ncm pm dv sa ne se cl pd sf rc dh sur',g:['Commerces','Hébergement touristique','Mobilité','Cadastre'],s:['Marché (DVF)','Occupants (Sirene)']},
  part:{c:'ges mur toit soc pm dv rs rc',g:['Mobilité','Commerces','Culture et cultes','Sous-sol et risques'],s:['Marché (DVF)','Ensoleillement','Sous-sol et fouilles']},
  urba:{c:'soc ncm vac occ reh sur co2 arr dh sa ne se cl pd sf rc',g:['PLU : secteurs et réserves','Voirie','Mobilité','Commerces','Îlots de chaleur','Cadastre','Hébergement touristique'],s:['Occupants (Sirene)','Ensoleillement']}};
 const ps=$('#prof');let prof='';try{prof=localStorage.getItem('pg_profil')||'';}catch(e){}
 {const m=location.search.match(/[?&]profil=(\w+)/);if(m&&(PROF[m[1]]||m[1]==='public'))prof=PROF[m[1]]?m[1]:'';}
 if(!PROF[prof])prof='';
 const AC0=new Set(AC),AG0=new Set(AG),AS0=new Set(AS);
 const profSet=p=>{prof=PROF[p]?p:'';ps.value=prof;try{localStorage.setItem('pg_profil',prof);}catch(e){}
  const R=PROF[prof]||{c:'',g:[],s:[]},rc=new Set(R.c.split(' '));
  AC.clear();AC0.forEach(x=>{if(!rc.has(x))AC.add(x);});AG.clear();AG0.forEach(x=>{if(!R.g.includes(x))AG.add(x);});AS.clear();AS0.forEach(x=>{if(!R.s.includes(x))AS.add(x);});};
 profSet(prof);
 const cb_=$('#adv');let on=false;try{on=localStorage.getItem('pg_adv')==='1';}catch(e){}
 const mark=()=>{const act=b=>b.getAttribute('aria-pressed')==='true'||b.classList.contains('on');
  document.querySelectorAll('#crit button[data-id]').forEach(b=>b.classList.toggle('advx',AC.has(b.dataset.id)&&!act(b)));
  document.querySelectorAll('details.ovgrp').forEach(d=>d.classList.toggle('advx',AG.has(d.dataset.g)&&![...d.querySelectorAll('input[type=checkbox]')].some(c=>c.checked)));
  document.querySelectorAll('details.lsec').forEach(d=>{const items=[...d.querySelectorAll('button[data-id], details.ovgrp')];
   const hideAll=AS.has(d.dataset.g)||(items.length&&items.every(x=>x.classList.contains('advx')));
   const busy=d.dataset.g!=='Filtres'&&d.querySelector('button[aria-pressed=true]')||d.dataset.g!=='Filtres'&&[...d.querySelectorAll('input[type=checkbox]:not(#adv)')].some(c=>c.checked);
   d.classList.toggle('advx',!!hideAll&&!busy);});
  const n=document.querySelectorAll('.advx').length;$('#advn').textContent=on?'':'('+n+' éléments masqués)';};
 const set=v=>{on=v;cb_.checked=v;document.body.classList.toggle('adv',v);try{localStorage.setItem('pg_adv',v?'1':'0');}catch(e){}mark();};
 cb_.onchange=()=>set(cb_.checked);setTimeout(()=>set(on),50);
 ps.onchange=()=>{profSet(ps.value);mark();};
}
