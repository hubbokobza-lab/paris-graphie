/* ---------- fiche HTML : la carte prépare le dossier (modèle, plan) et le passe à fiche.html ; la frise et les coupes, longues à calculer,
   ne le sont qu'à la demande de la fiche (bouton « Calculer la frise et les coupes ») ----------
   Passage par IndexedDB (même origine, pas de serveur) : la fiche s'ouvre dans un nouvel onglet dès le clic, affiche l'avancement
   (BroadcastChannel), puis lit le dossier. Un lien de fiche ouvert à froid repasse par la carte (?b=…&fiche=1), qui prépare puis rouvre la fiche. */
const FICHE_DB=()=>new Promise((r,j)=>{const q=indexedDB.open('pg-fiche',1);q.onupgradeneeded=()=>q.result.createObjectStore('f');q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
async function fichePut(k,v){const db=await FICHE_DB();
 await new Promise((r,j)=>{const t=db.transaction('f','readwrite'),o=t.objectStore('f');o.put(v,k);
  /* douze fiches gardées au plus : les plus anciennes sont effacées */
  const L=[];o.openCursor().onsuccess=e=>{const c=e.target.result;if(c){L.push([c.key,(c.value&&c.value.t)||0]);c.continue();}else{L.sort((a,b)=>b[1]-a[1]).slice(12).forEach(x=>o.delete(x[0]));}};
  t.oncomplete=r;t.onerror=()=>j(t.error);});db.close();}
const ficheKey=s=>{const [lo,la]=bldLonLat(s);return (GPX?CARTE+'_':'')+lo.toFixed(6)+','+la.toFixed(6);};
const ficheUrl=s=>{const [lo,la]=bldLonLat(s);return RACINE+'fiche.html?b='+lo.toFixed(6)+','+la.toFixed(6)+(GPX?'&c='+CARTE:'');};
/* dossier passé à la fiche : le modèle du PDF (docModel), les images, et les valeurs de départ du calculateur avec leur origine */
async function fichePayload(msg,lourd){
 const s=PCTX.s,PG=PCTX.pg,SS=PG?PG.S:[s];
 if(PF[s]&3)await loadMhd();
 const {HIST,COUP}=lourd?await ficheParts(msg):{HIST:[],COUP:[]};
 /* la façade redressée et les vues sur les repères y entrent sans attendre un clic dans la carte (8 s au plus pour la photo) */
 if(PCTX.M){const B=covB(s),k=facKey(B),set=(id,it,n)=>{const x=PCTX.M.find(z=>z.id===id);if(x){x.items=it;if(n!=null)x.n=n;}};
  if(!FAC.has(k)){msg('Recherche d\'une photo de la façade…');
   try{const R=await Promise.race([(async()=>{const F=await facFind(B);if(!F.C.length)return null;const R=await facRender(F.C[0],B);R.i=0;R.nc=F.C.length;return R;})(),new Promise(r=>setTimeout(()=>r(null),8000))]);if(R)FAC.set(k,R);}catch(e){console.warn(e);}}
  const R=FAC.get(k);if(R&&R.url)set('rue',facItems(R));
  if(COV_ON){try{const res=await covCalc(B);set('vue',covItems(res),res.L.filter(z=>z.vis).length);}catch(e){console.warn(e);}}}
 let TOIT=null;try{TOIT=await Promise.race([ficheToit(SS),new Promise(r=>setTimeout(()=>r(null),6000))]);}catch(e){console.warn(e);}
 msg('Assemblage de la fiche…');
 const M_=docModel(s,PCTX),IMG=ficheImg(),[lo,la]=bldLonLat(s),B=PCTX.D&&PCTX.D.n&&PCTX.D.n[s];
 let sect='';if(!GPX){const SB=secteurBureaux(lo,la),POLE=ARR[s]?poleMarche(ARR[s]):'';
  sect=[POLE,SB.tri?'Quartier central des affaires (QCA), dans le triangle d\'or (appellation d\'usage, périmètre indicatif)':SB.qca==='in'?'Quartier central des affaires (QCA)':SB.qca==='bord'?'En limite du quartier central des affaires (QCA) : le périmètre publié est précis à une centaine de mètres':POLE==='Paris Centre Ouest'?'Hors QCA':''].filter(Boolean).join(' · ');}
 const pmS=SS.find(t=>PM[t]>0);
 return {v:1,lourd:lourd?1:0,t:Date.now(),date:new Date().toLocaleDateString('fr-FR'),carte:CARTE,gpx:GPX,
  carteUrl:new URL((GPX?'':'./')+'?b='+lo.toFixed(6)+','+la.toFixed(6),location.href).href,
  siteUrl:'https://paris-graphie.bouchaudarchitectes.com/'+(GPX?CARTE+'/':'')+'?b='+lo.toFixed(6)+','+la.toFixed(6),
  title:M_.title,sub:M_.sub,pg:M_.pg||null,sec:M_.sec,fam:FAM,sect,sne:SNE[s]||0,fac:(()=>{const R=FAC.get(facKey(covB(s)));return R&&R.url?{url:R.url}:null;})(),cta:CTA_URL+'&utm_medium=fiche-html',
  img:IMG?{url:IMG.url,w:IMG.w,h:IMG.h,lg:IMG.lg||[],layer:IMG.layer||''}:null,
  hist:(HIST||[]).map(h=>({url:h.url,cap:h.cap,u:h.u||'',ign:h.ign?1:0})),
  coup:COUP.map(c=>({svg:c.svg,cap:c.cap,leg:c.leg||[],st:c.st||''})),coupNote:COUP.note||'',
  srcK:Object.keys(SRC).map(k=>[k,SRC[k][0],SRC[k][1],SRCD[k]||'']),
  /* calculateur : valeurs de départ. sdp : surface de plancher estimée (milieu de fourchette, comme le PDF) ; pm2 : médiane DVF au m² du bâtiment */
  calc:{lon:lo,lat:la,com:unitName(ARR[s])||'',an:AN[s]||0,niv:nivOf(s),nivFF:!!nivFF(s),usage:(B&&B[2])||'',
   sdp:SS.reduce((a,t)=>a+SDPm(t),0),sdp0:SS.reduce((a,t)=>a+Math.round(SPL(t)*.6),0),sdp1:SS.reduce((a,t)=>a+Math.round(SPL(t)*.8),0),nb:SS.length,
   nlog:SS.reduce((a,t)=>a+(BLP[t]||0),0),pm2:pmS!=null?PM[pmS]:0,dvfN:SS.reduce((a,t)=>a+(DN[t]||0),0),
   struct:Object.assign(ficheStruct(SS),{toit:TOIT})}};
}
let FICHE_RUN=false;
/* same=false : nouvel onglet ouvert dans le geste du clic ; same=true (lien de fiche ouvert à froid) : la fiche remplace la carte dans l'onglet */
async function ficheOpen(same,lourd,suite){
 if(!PCTX||FICHE_RUN)return;const s=PCTX.s,k=ficheKey(s),url=ficheUrl(s),m=$('#pdfm');
 let bc=null;try{bc=new BroadcastChannel('pg-fiche');}catch(e){}
 const msg=t=>{if(m)m.textContent=t;if(bc)bc.postMessage({k,msg:t});};
 const w=same||suite?null:window.open(url+'&n=1','_blank');
 FICHE_RUN=true;
 try{msg('Préparation de la fiche…');const P=await fichePayload(msg,lourd);await fichePut(k,P);
  if(bc)bc.postMessage({k,ready:1});
  if(suite){if(m)m.textContent='';return;}   /* demande venue de la fiche déjà ouverte : elle relit le dossier */
  if(same||!w){location.assign(url);return;}   /* fenêtre bloquée par le navigateur : la fiche s'ouvre dans cet onglet */
  if(m)m.textContent='Fiche ouverte dans un nouvel onglet.';
 }catch(err){msg('Échec de la préparation de la fiche ('+err.message+').');if(bc)bc.postMessage({k,err:err.message});}
 finally{FICHE_RUN=false;if(bc)setTimeout(()=>bc.close(),500);}
}
/* la fiche ouverte demande la frise et les coupes : la carte restée ouverte sur le même immeuble les calcule et répond */
try{const FBC=new BroadcastChannel('pg-fiche');FBC.onmessage=e=>{const d=e.data||{};
 /* la fiche vérifie que la carte qui l'a ouverte est toujours là (certains navigateurs remplacent la carte par la fiche au lieu d'ouvrir un onglet) */
 if(d.ping&&PCTX&&ficheKey(PCTX.s)===d.k)FBC.postMessage({k:d.k,pong:1});
 if(d.want&&PCTX&&!FICHE_RUN&&ficheKey(PCTX.s)===d.k){FBC.postMessage({k:d.k,ack:1});ficheOpen(false,true,true);}};}catch(e){}

/* quantités de structure pour le calculateur de travaux : contour total, part libre (rue, cour) et part accolée à un autre bâtiment, emprise, planchers */
function ficheStruct(SS){let per=0,emp=0,pl=0,hs=0;
 for(const b of SS){const M=new Map();for(let t=triS[b];t<triS[b+1];t+=3)for(let k=0;k<3;k++){const a=idx[t+k],c=idx[t+(k+1)%3],key=a<c?a+'_'+c:c+'_'+a;M.set(key,M.has(key)?null:[a,c]);}
  for(const e of M.values())if(e)per+=Math.hypot(pos[2*e[1]]-pos[2*e[0]],pos[2*e[1]+1]-pos[2*e[0]+1]);
  emp+=area[b];pl+=area[b]*nivOf(b);hs+=area[b]*HM[b]/10;}
 const FE=facEdges(SS,new Set(SS)),lib=FE.reduce((a,e)=>a+e.L,0),ori=[0,0,0,0];
 for(const e of FE){const az=(Math.atan2(e.nx,e.ny)*180/Math.PI+360)%360;ori[Math.round(az/90)%4]+=e.L;}
 /* épaisseur du plus grand bâtiment : petit côté du rectangle de même aire et de même périmètre */
 const big=SS.slice().sort((a,b)=>area[b]-area[a])[0];let pb=0;{const M=new Map();for(let t=triS[big];t<triS[big+1];t+=3)for(let k=0;k<3;k++){const a=idx[t+k],c=idx[t+(k+1)%3],key=a<c?a+'_'+c:c+'_'+a;M.set(key,M.has(key)?null:[a,c]);}
  for(const e of M.values())if(e)pb+=Math.hypot(pos[2*e[1]]-pos[2*e[0]],pos[2*e[1]+1]-pos[2*e[0]+1]);}
 const dq=pb*pb/16-area[big],epr=dq>0?pb/4-Math.sqrt(dq):Math.sqrt(area[big]);
 return {per:Math.round(per),lib:Math.round(Math.min(lib,per)),emp:Math.round(emp),pl:Math.round(pl),h:emp?Math.round(hs/emp*10)/10:0,hmax:Math.max(...SS.map(b=>HX[b]/10)),ep:per?Math.round(2*emp/per*10)/10:0,epr:Math.round(epr*10)/10,lon:Math.round(area[big]/Math.max(1,epr)),ori:ori.map(v=>Math.round(v)),gsm:(typeof GSM!=='undefined'&&GSM&&GSM[big])||0};}

/* toiture mesurée sur le modèle numérique de surface LiDAR HD de l'IGN : rapport surface de toit ÷ emprise, et part de toit plat.
   Maille de 0,5 m ; on ne garde que les mailles à plus d'1 m du bord du bâtiment (les murs faussent la pente) et les pentes de moins de 65°. */
async function ficheToit(SS){const own=new Set(SS);let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
 for(const b of SS)for(let t=triS[b];t<triS[b+1];t++){const i=idx[t],x=pos[2*i],y=pos[2*i+1];x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);}
 x0-=2;y0-=2;x1+=2;y1+=2;const pas=Math.max(.5,Math.max(x1-x0,y1-y0)/500),W=Math.ceil((x1-x0)/pas),Hh=Math.ceil((y1-y0)/pas);x1=x0+W*pas;y1=y0+Hh*pas;
 const kx=111320*Math.cos(H.lat0*Math.PI/180),lo=x=>(H.lon0+x/kx).toFixed(7),la=y=>(H.lat0+y/110574).toFixed(7);
 const r=await fetch('https://data.geopf.fr/wms-r?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.WGS84G&STYLES=&CRS=CRS:84&BBOX='+[lo(x0),la(y0),lo(x1),la(y1)].join(',')+'&WIDTH='+W+'&HEIGHT='+Hh+'&FORMAT=image/x-bil;bits=32');
 if(!r.ok)return null;const Z=new Float32Array(await r.arrayBuffer());if(Z.length!==W*Hh)return null;
 const IN=new Uint8Array(W*Hh);for(let j=0;j<Hh;j++)for(let i=0;i<W;i++)IN[j*W+i]=own.has(pick(x0+(i+.5)*pas,y1-(j+.5)*pas))?1:0;
 const m=Math.max(1,Math.round(1/pas));let n=0,sf=0,plat=0,tot=0;
 for(let j=m;j<Hh-m;j++)for(let i=m;i<W-m;i++){const k=j*W+i;if(!IN[k])continue;tot++;
  let ok=1;for(let a=-m;a<=m&&ok;a+=m)for(let c=-m;c<=m;c+=m)if(!IN[k+a*W+c]){ok=0;break;}if(!ok)continue;
  const z=Z[k],gx=(Z[k+1]-Z[k-1])/(2*pas),gy=(Z[k+W]-Z[k-W])/(2*pas),g=Math.hypot(gx,gy);if(!(z>-500)||!(g<2.15))continue;
  n++;sf+=Math.sqrt(1+g*g);if(g<.09)plat++;}
 return n>=40?{k:Math.round(sf/n*100)/100,plat:Math.round(plat/n*100),n,part:Math.round(n/Math.max(1,tot)*100)}:null;}
