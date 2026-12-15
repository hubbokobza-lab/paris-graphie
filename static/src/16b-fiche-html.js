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
async function fichePayload(msg,lourd,lid){
 const s=PCTX.s,PG=PCTX.pg,SS=PG?PG.S:[s];
 if(PF[s]&3)await loadMhd();
 const {HIST,COUP}=lourd?await ficheParts(msg,lid):{HIST:[],COUP:[]};
 /* les vues sur les repères y entrent sans attendre un clic dans la carte ; la façade redressée n'entre pas dans la fiche HTML (rendu jugé insuffisant) */
 if(PCTX.M){const B=covB(s),k=facKey(B),set=(id,it,n)=>{const x=PCTX.M.find(z=>z.id===id);if(x){x.items=it;if(n!=null)x.n=n;}};
  if(COV_ON){try{const res=await covCalc(B);set('vue',covItems(res),res.L.filter(z=>z.vis).length);}catch(e){console.warn(e);}}}
 /* relevé de toiture (IGN) et réseaux de chaleur : interrogés en même temps, chacun avec son délai, pour ne pas additionner les attentes */
 const borne=(p,ms)=>Promise.race([Promise.resolve().then(p),new Promise(r=>setTimeout(()=>r(null),ms))]).catch(e=>{console.warn(e);return null;});
 const [TOIT,RES]=await Promise.all([borne(()=>ficheToit(SS),6000),borne(()=>ficheReseaux(SS),5000)]);
 msg('Assemblage de la fiche…');
 const M_=docModel(s,PCTX),IMG=ficheImg(),[lo,la]=bldLonLat(s),B=PCTX.D&&PCTX.D.n&&PCTX.D.n[s];
 let sect='';if(!GPX){const SB=secteurBureaux(lo,la),POLE=ARR[s]?poleMarche(ARR[s]):'';
  sect=[POLE,SB.tri?'Quartier central des affaires (QCA), dans le triangle d\'or (appellation d\'usage, périmètre indicatif)':SB.qca==='in'?'Quartier central des affaires (QCA)':SB.qca==='bord'?'En limite du quartier central des affaires (QCA) : le périmètre publié est précis à une centaine de mètres':POLE==='Paris Centre Ouest'?'Hors QCA':''].filter(Boolean).join(' · ');}
 const pmS=SS.find(t=>PM[t]>0);
 return {v:1,lourd:lourd?1:0,lid:lourd&&lid?1:0,t:Date.now(),date:new Date().toLocaleDateString('fr-FR'),carte:CARTE,gpx:GPX,
  carteUrl:new URL((GPX?'':'./')+'?b='+lo.toFixed(6)+','+la.toFixed(6),location.href).href,
  siteUrl:'https://paris-graphie.bouchaudarchitectes.com/'+(GPX?CARTE+'/':'')+'?b='+lo.toFixed(6)+','+la.toFixed(6),
  title:M_.title,sub:M_.sub,pg:M_.pg||null,sec:M_.sec,fam:FAM,sect,sne:SNE[s]||0,cta:CTA_URL+'&utm_medium=fiche-html',
  img:IMG?{url:IMG.url,w:IMG.w,h:IMG.h,lg:IMG.lg||[],layer:IMG.layer||''}:null,
  hist:(HIST||[]).map(h=>({url:h.url,cap:h.cap,u:h.u||'',ign:h.ign?1:0})),
  coup:COUP.map(c=>({svg:c.svg,cap:c.cap,leg:c.leg||[],st:c.st||''})),coupNote:COUP.note||'',
  srcK:Object.keys(SRC).map(k=>[k,SRC[k][0],SRC[k][1],SRCD[k]||'']),
  /* calculateur : valeurs de départ. sdp : surface de plancher estimée (milieu de fourchette, comme le PDF) ; pm2 : médiane DVF au m² du bâtiment */
  calc:Object.assign(ficheCalc(s,SS,(B&&B[2])||''),{zo:GPX?'':ZL[ZO[s]]||'',ds:GPX?null:dsDe(PCTX.D,SS),pm2:pmS!=null?PM[pmS]:0,dvfN:SS.reduce((a,t)=>a+(DN[t]||0),0),
   struct:Object.assign(ficheStruct(SS),{toit:TOIT,sol:(()=>{try{return ficheSoleil(SS,[[10,-10.5,31],[11,-19.8,30],[12,-23.4,31],[1,-20,31],[2,-10.8,28],[3,0,31],[4,11.6,30]]);}catch(e){console.warn(e);return null;}})(),ete:(()=>{try{return ficheSoleil(SS,[[5,20,31],[6,23.4,30],[7,20.6,31],[8,12.3,31],[9,1,30]]);}catch(e){console.warn(e);return null;}})(),res:RES})})};
}
let FICHE_RUN=false;
/* same=false : nouvel onglet ouvert dans le geste du clic ; same=true (lien de fiche ouvert à froid) : la fiche remplace la carte dans l'onglet */
async function ficheOpen(same,lourd,suite,lid){
 if(!PCTX||FICHE_RUN)return;const s=PCTX.s,k=ficheKey(s),url=ficheUrl(s),m=$('#pdfm');
 let bc=null;try{bc=new BroadcastChannel('pg-fiche');}catch(e){}
 const msg=t=>{if(m)m.textContent=t;if(bc)bc.postMessage({k,msg:t});};
 const w=same||suite?null:window.open(url+'&n=1','_blank');
 FICHE_RUN=true;
 try{msg('Préparation de la fiche…');const P=await fichePayload(msg,lourd,lid);await fichePut(k,P);
  if(bc)bc.postMessage({k,ready:1});
  if(suite){if(m)m.textContent='';return;}   /* demande venue de la fiche déjà ouverte : elle relit le dossier */
  if(same||!w){location.assign(url+(same&&/^#h=[\w-]+$/.test(location.hash)?location.hash:''));return;}   /* lien avec hypothèses ouvert à froid : elles suivent jusqu'à la fiche, même si la carte ouvre la parcelle sous une autre position */   /* ou fenêtre bloquée par le navigateur : la fiche s'ouvre dans cet onglet */
  if(m)m.textContent='Fiche ouverte dans un nouvel onglet.';
 }catch(err){msg('Échec de la préparation de la fiche ('+err.message+').');if(bc)bc.postMessage({k,err:err.message});}
 finally{FICHE_RUN=false;if(bc)setTimeout(()=>bc.close(),500);}
}
/* la fiche ouverte demande la frise et les coupes : la carte restée ouverte sur le même immeuble les calcule et répond */
try{const FBC=new BroadcastChannel('pg-fiche');FBC.onmessage=e=>{const d=e.data||{};
 /* la fiche vérifie que la carte qui l'a ouverte est toujours là (certains navigateurs remplacent la carte par la fiche au lieu d'ouvrir un onglet) */
 if(d.ping&&PCTX&&ficheKey(PCTX.s)===d.k)FBC.postMessage({k:d.k,pong:1});
 if(d.want&&PCTX&&!FICHE_RUN&&ficheKey(PCTX.s)===d.k){FBC.postMessage({k:d.k,ack:1});ficheOpen(false,true,true,!!d.lid);}};}catch(e){}

/* quantités de structure pour le calculateur de travaux : contour total, part libre (rue, cour) et part accolée à un autre bâtiment, emprise, planchers */
/* valeurs de départ du calculateur, hors prix (aucune donnée de vente) et hors géométrie : les mêmes pour la fiche et pour l'accès par voie (api/),
   d'où le connecteur tire ses calculs */
function ficheCalc(s,SS,usage){const [lo,la]=bldLonLat(s);return {lon:lo,lat:la,com:unitName(ARR[s])||'',an:AN[s]||0,niv:nivOf(s),nivFF:!!nivFF(s),usage:usage||'',
 sdp:SS.reduce((a,t)=>a+SDPm(t),0),sdp0:SS.reduce((a,t)=>a+Math.round(SPL(t)*.6),0),sdp1:SS.reduce((a,t)=>a+Math.round(SPL(t)*.8),0),nb:SS.length,nlog:SS.reduce((a,t)=>a+(BLP[t]||0),0)};}
function ficheStruct(SS,leger){let per=0,emp=0,pl=0,hs=0;
 for(const b of SS){const M=new Map();for(let t=triS[b];t<triS[b+1];t+=3)for(let k=0;k<3;k++){const a=idx[t+k],c=idx[t+(k+1)%3],key=a<c?a+'_'+c:c+'_'+a;M.set(key,M.has(key)?null:[a,c]);}
  for(const e of M.values())if(e)per+=Math.hypot(pos[2*e[1]]-pos[2*e[0]],pos[2*e[1]+1]-pos[2*e[0]+1]);
  emp+=area[b];pl+=area[b]*nivOf(b);hs+=area[b]*HM[b]/10;}
 /* murs entre deux bâtiments de la sélection : chaque arête commune figure dans le contour des deux, on en relève la longueur pour ne la compter qu'une fois */
 let mi=0;{const own=new Set(SS);for(const b of SS){const M=new Map();for(let t=triS[b];t<triS[b+1];t+=3)for(let k=0;k<3;k++){const a=idx[t+k],c=idx[t+(k+1)%3],key=a<c?a+'_'+c:c+'_'+a;M.set(key,M.has(key)?null:[a,c]);}
  for(const e of M.values()){if(!e)continue;const ax=pos[2*e[0]],ay=pos[2*e[0]+1],bx=pos[2*e[1]],by=pos[2*e[1]+1],L=Math.hypot(bx-ax,by-ay);if(L<.5)continue;const mx=(ax+bx)/2,my=(ay+by)/2,nx=(by-ay)/L,ny=-(bx-ax)/L,s1=pick(mx+nx*.6,my+ny*.6),s2=pick(mx-nx*.6,my-ny*.6),o=s1===b?s2:s2===b?s1:-1;if(o>=0&&o!==b&&own.has(o))mi+=L;}}}
 const FE=facEdges(SS,new Set(SS)),lib=FE.reduce((a,e)=>a+e.L,0),ori=[0,0,0,0];
 for(const e of FE){const az=(Math.atan2(e.nx,e.ny)*180/Math.PI+360)%360;ori[Math.round(az/90)%4]+=e.L;}
 /* épaisseur du plus grand bâtiment : petit côté du rectangle de même aire et de même périmètre */
 const big=SS.slice().sort((a,b)=>area[b]-area[a])[0];let pb=0;{const M=new Map();for(let t=triS[big];t<triS[big+1];t+=3)for(let k=0;k<3;k++){const a=idx[t+k],c=idx[t+(k+1)%3],key=a<c?a+'_'+c:c+'_'+a;M.set(key,M.has(key)?null:[a,c]);}
  for(const e of M.values())if(e)pb+=Math.hypot(pos[2*e[1]]-pos[2*e[0]],pos[2*e[1]+1]-pos[2*e[0]+1]);}
 const dq=pb*pb/16-area[big],epr=dq>0?pb/4-Math.sqrt(dq):Math.sqrt(area[big]);
 return {per:Math.round(per),lib:Math.round(Math.min(lib,per)),emp:Math.round(emp),pl:Math.round(pl),mi:Math.round(mi),h:emp?Math.round(hs/emp*10)/10:0,hmax:Math.max(...SS.map(b=>HX[b]/10)),ep:per?Math.round(2*emp/per*10)/10:0,epr:Math.round(epr*10)/10,hb:HX[big]/10,fp:leger?null:ficheEmprise(SS,big),lon:Math.round(area[big]/Math.max(1,epr)),ori:ori.map(v=>Math.round(v)),gsm:(typeof GSM!=='undefined'&&GSM&&GSM[big])||0};}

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

/* soleil direct sur les façades libres pendant la saison de chauffe (octobre à avril), avec et sans les masques des bâtiments voisins.
   Pour chaque façade : trois points (bas, milieu, haut), horizon relevé tous les 5° jusqu'à 300 m d'après les hauteurs maximales des bâtiments ;
   soleil calculé le 21 de chaque mois, toutes les demi-heures ; éclairement direct par ciel clair (1353 × 0,7^(masse d'air^0,678)) projeté sur la façade.
   Le bâtiment lui-même, les arbres et le relief ne font pas masque. Résultat par orientation : surface, heures de soleil et kWh/m² par ciel clair. */
function ficheSoleil(SS,MO){const own=new Set(SS),E=facEdges(SS,own).filter(e=>e.L>=2),R=Math.PI/180,phi=H.lat0*R,FR=[1/6,.5,5/6];
 const O=[0,1,2,3].map(()=>({a:0,h0:0,h1:0,e0:0,e1:0})),NIV=[0,0,0],NIV0=[0,0,0];
 const SUN=[];for(const m of MO){const d=m[1]*R;for(let t=5;t<=19;t+=.5){const ha=(t-12)*15*R,sa=Math.sin(phi)*Math.sin(d)+Math.cos(phi)*Math.cos(d)*Math.cos(ha),al=Math.asin(sa);if(al<2*R)continue;
   const az=(Math.atan2(Math.sin(ha),Math.cos(ha)*Math.sin(phi)-Math.tan(d)*Math.cos(phi))/R+180+360)%360;SUN.push({al,az,w:m[2]*.5,I:1.353*Math.pow(.7,Math.pow(1/sa,.678))});}}
 for(const e of E){const b=pick(e.mx-e.nx*.6,e.my-e.ny*.6);if(b<0||!own.has(b))continue;const hb=HX[b]/10,z0=ZG[b]/10,azn=(Math.atan2(e.nx,e.ny)/R+360)%360,q=Math.round(azn/90)%4,ar=e.L*hb;
  const HOR=new Map();for(let k=0;k<72;k++){const az=k*5;let da=Math.abs(az-azn)%360;if(da>180)da=360-da;if(da>=88)continue;const dx=Math.sin(az*R),dy=Math.cos(az*R),mx=[0,0,0];
   for(let d=2;d<=300;d+=d<60?2:4){const o=pick(e.mx+e.nx*.4+dx*d,e.my+e.ny*.4+dy*d);if(o<0||own.has(o))continue;const top=(ZG[o]+HX[o])/10;for(let i=0;i<3;i++){const t=(top-(z0+hb*FR[i]))/d;if(t>mx[i])mx[i]=t;}}
   HOR.set(k,mx);}
  let h0=0,e0=0;const h1=[0,0,0],e1=[0,0,0];
  for(const u of SUN){let da=Math.abs(u.az-azn)%360;if(da>180)da=360-da;if(da>=88)continue;const ci=Math.cos(u.al)*Math.cos(da*R);if(ci<=0)continue;
   const mx=HOR.get(Math.round(u.az/5)%72);h0+=u.w;e0+=u.w*u.I*ci;if(!mx)continue;const ta=Math.tan(u.al);for(let i=0;i<3;i++)if(ta>mx[i]){h1[i]+=u.w;e1[i]+=u.w*u.I*ci;}}
  const o=O[q];o.a+=ar;o.h0+=ar*h0;o.e0+=ar*e0;o.h1+=ar*(h1[0]+h1[1]+h1[2])/3;o.e1+=ar*(e1[0]+e1[1]+e1[2])/3;for(let i=0;i<3;i++){NIV[i]+=ar*e1[i];NIV0[i]+=ar*e0;}}
 return {o:O.map(x=>x.a?{a:Math.round(x.a),h0:Math.round(x.h0/x.a),h1:Math.round(x.h1/x.a),e0:Math.round(x.e0/x.a),e1:Math.round(x.e1/x.a)}:null),niv:NIV.map((v,i)=>NIV0[i]?Math.round(v/NIV0[i]*100):null)};}

/* réseaux de chaleur et de froid près de l'immeuble (tracés et périmètres de France Chaleur Urbaine, déjà chargés pour la carte) :
   distance du contour des bâtiments au tracé le plus proche, et périmètre de développement prioritaire contenant l'immeuble */
async function ficheReseaux(SS){const [rc,rf,pd]=await Promise.all(['ov_rcu.json','ov_rfu.json','ov_pdp.json'].map(n=>getJson(n).catch(()=>null)));
 const P=[];for(const b of SS)for(let t=triS[b];t<triS[b+1];t+=3){const i=idx[t];P.push([pos[2*i],pos[2*i+1]]);}const [cx,cy]=bldPt(SS[0]);
 const near=(j,keep)=>{if(!j)return null;let best=null;for(const f of j.f){if(keep&&!keep(f))continue;for(const r of f[2].map(decPath))for(let i=0;i+3<r.length;i+=2){const ax=r[i],ay=r[i+1],bx=r[i+2],by=r[i+3];
    if(Math.min(ax,bx)>cx+600||Math.max(ax,bx)<cx-600||Math.min(ay,by)>cy+600||Math.max(ay,by)<cy-600)continue;const dx=bx-ax,dy=by-ay,l2=dx*dx+dy*dy||1;
    for(const q of P){let u=((q[0]-ax)*dx+(q[1]-ay)*dy)/l2;u=u<0?0:u>1?1:u;const d=Math.hypot(q[0]-ax-u*dx,q[1]-ay-u*dy);if(!best||d<best.d)best={d,lab:String(f[1]||''),c:f[0]};}}}
  return best&&{d:Math.round(best.d),lab:best.lab,c:best.c};};
 let pdp=null;if(pd)for(const f of pd.f){let ins=false;for(const r of f[2].map(decPath))for(let i=0,j=r.length-2;i<r.length;j=i,i+=2)if((r[i+1]>cy)!==(r[j+1]>cy)&&cx<(r[j]-r[i])*(cy-r[i+1])/(r[j+1]-r[i+1])+r[i])ins=!ins;if(ins){pdp=String(f[1]||'Périmètre de développement prioritaire');break;}}
 return {ch:near(rc,f=>f[0]<2),pr:near(rc,f=>f[0]>=2),fr:near(rf),pdp,ok:!!rc};}

/* emprise réelle pour le schéma en perspective : contours de chaque bâtiment (arêtes de bord enchaînées), en mètres autour du bâtiment principal,
   avec pour chaque arête sa normale sortante et si elle est libre (façade) ou accolée (mitoyen). L'angle de vue place la plus longue façade libre face au lecteur. */
function ficheEmprise(SS,big){const own=new Set(SS),[cx,cy]=bldPt(big),B=[];let ne=0,best=null;
 for(const b of SS){const M=new Map();for(let t=triS[b];t<triS[b+1];t+=3)for(let k=0;k<3;k++){const a=idx[t+k],c=idx[t+(k+1)%3],key=a<c?a+'_'+c:c+'_'+a;M.set(key,M.has(key)?null:[a,c]);}
  const nxt=new Map();for(const e of M.values())if(e){if(!nxt.has(e[0]))nxt.set(e[0],[]);nxt.get(e[0]).push(e[1]);}
  const R=[];while(nxt.size){const s0=nxt.keys().next().value;let v=s0;const ring=[];for(let g=0;g<5000;g++){const L=nxt.get(v);if(!L)break;const w=L.pop();if(!L.length)nxt.delete(v);ring.push(v);v=w;if(v===s0)break;}
   if(ring.length<3)continue;const p=[],n=[];let f='';for(let i=0;i<ring.length;i++){const a=ring[i],c=ring[(i+1)%ring.length],ax=pos[2*a],ay=pos[2*a+1],bx=pos[2*c],by=pos[2*c+1],L=Math.hypot(bx-ax,by-ay)||1,mx=(ax+bx)/2,my=(ay+by)/2;
    let nx=(by-ay)/L,ny=-(bx-ax)/L;if(pick(mx+nx*.8,my+ny*.8)===b&&pick(mx-nx*.8,my-ny*.8)!==b){nx=-nx;ny=-ny;}const o=pick(mx+nx*2.5,my+ny*2.5),fr=o<0;
    p.push(Math.round((ax-cx)*10)/10,Math.round((ay-cy)*10)/10);n.push(Math.round(nx*100)/100,Math.round(ny*100)/100);f+=fr?'1':'0';if(fr&&(!best||L>best.L))best={L,nx,ny};ne++;}
   R.push({p,n,f});}
  if(R.length)B.push({h:Math.max(3,HM[b]/10),r:R});}
 if(ne>900||!B.length)return null;
 /* rotation : la normale de la plus longue façade libre pointe vers le lecteur, tournée de 28° pour voir un pignon */
 const a=best?Math.round((Math.atan2(-best.nx,-best.ny)*180/Math.PI)+28):30;return {a,b:B};}
