/* ---------- vues sur les repères de la ville : clochers, dômes, tours, monuments visibles depuis une parcelle ----------
   Repères : static/reperes.json (gp/scripts/reperes.py), sommet mesuré sur le modèle de surface LiDAR HD de l'IGN.
   Calcul à la demande (coche de la fiche), dans le navigateur : depuis les angles des bâtiments de la parcelle, un rayon vers le sommet
   de chaque repère de la carte ; chaque bâtiment traversé (pris à sa hauteur maximale, sur son sol) impose une hauteur d'œil minimale :
     z_œil ≥ (z_obstacle × D − z_sommet × d) / (D − d)      (d : distance de l'obstacle, D : distance du repère ; rotondité de la Terre comprise)
   La plus haute de ces exigences, sur le rayon le plus favorable, donne la hauteur à partir de laquelle le repère se voit. Les arbres ne
   comptent pas (vue d'hiver), ni le relief nu, ni les bâtiments des cartes voisines. C'est un indice, pas l'appréciation d'un architecte
   des bâtiments de France. */
let REPP=null;const repLoad=()=>REPP||(REPP=getJson(RACINE+'reperes.json').then(j=>(j.r||[]).map(r=>{const [x,y]=llToW(r.lo,r.la);return {...r,x,y};})).catch(()=>{REPP=null;return [];}));
const COV_G={c:'clocher ou flèche',d:'dôme ou coupole',t:'tour',m:'monument',e:'grand équipement'};
const COVC=new Map();let COV_ON=false;try{COV_ON=localStorage.getItem('pg_cov')==='1';}catch(e){}
const covB=s=>(CARDM!=='b'&&PSEL&&PSEL.S.includes(s))?PSEL.S.slice():[s],covKey=B=>B.slice().sort((a,b)=>a-b).join(',');
const covDir=(dx,dy)=>['à l\'est','au nord-est','au nord','au nord-ouest','à l\'ouest','au sud-ouest','au sud','au sud-est'][((Math.round(Math.atan2(dy,dx)/(Math.PI/4))%8)+8)%8];
const covKm=d=>d>=1000?(Math.round(d/100)/10).toString().replace('.',',')+' km':Math.round(d/10)*10+' m';
/* points d'observation : sommets du contour de chaque bâtiment (40 au plus par parcelle), tirés de sa triangulation */
function covPts(B){const P=[];for(const b of B){const seen=new Set(),L=[];for(let t=triS[b];t<triS[b+1];t++){const i=idx[t];if(seen.has(i))continue;seen.add(i);L.push([pos[2*i],pos[2*i+1],b]);}
  const pas=Math.max(1,Math.ceil(L.length/Math.max(6,Math.floor(40/B.length))));for(let i=0;i<L.length;i+=pas)P.push(L[i]);}return P;}
async function covCalc(B){const k=covKey(B);if(COVC.has(k))return COVC.get(k);
 const R=await repLoad(),own=new Set(B),P=covPts(B),ICI=R.filter(r=>r.c===CARTE),out=[];let n=0;
 const top=b=>(ZG[b]+HX[b])/10,topMax=Math.max(...B.map(top));
 for(const T of ICI){const tb=pick(T.x,T.y);if(own.has(tb))continue;   /* le repère est sur la parcelle */
  let best=null;
  for(const [px,py,b] of P){const dx=T.x-px,dy=T.y-py,D=Math.hypot(dx,dy);if(D<30)continue;const ux=dx/D,uy=dy/D,fin=D-Math.min(25,D/3);let need=-1e9,der=-1;
   for(let d=1.5;d<fin;d+=2.5){const s=pick(px+ux*d,py+uy*d);if(s<0||s===der||s===b)continue;if(s===tb)break;der=s;
    const zo=(ZG[s]+HX[s])/10+d*(D-d)/12742000,v=(zo*D-T.zt*d)/(D-d);if(v>need){need=v;if(need>topMax)break;}}
   if(!best||need<best.z)best={z:need,b,D,dx,dy};
   if(++n%40===0)await tick();}
  if(!best)continue;const sol=ZG[best.b]/10,h=Math.max(0,best.z-sol),toit=HX[best.b]/10,vis=best.z<=sol+toit;
  out.push({n:T.n,g:T.g,zt:T.zt,x:T.x,y:T.y,d:best.D,dir:covDir(best.dx,best.dy),vis,h,toit,b:best.b,niv:vis&&h>1.5?Math.min(nivOf(best.b),Math.max(1,Math.ceil(h/(toit/Math.max(1,nivOf(best.b)))))):0});}
 out.sort((a,b)=>a.d-b.d);const res={B,L:out,ail:R.length-ICI.length,maj:new Date()};COVC.set(k,res);return res;}
function covTxt(x){return x.n+' ('+COV_G[x.g]+', sommet à '+nf.format(Math.round(x.zt))+' m d\'altitude), à '+covKm(x.d)+' '+x.dir+' : '
  +(x.h<=1.5?'visible dès le rez-de-chaussée':x.h>x.toit-2.5?'visible du toit ou du dernier niveau seulement':'visible à partir d\'environ '+Math.round(x.h)+' m au-dessus du sol'+(x.niv?' (niveau '+x.niv+' environ)':''));}
const COV_NOTE='Calcul géométrique à partir des hauteurs maximales des bâtiments (Apur) et du sommet de chaque repère mesuré au LiDAR par l\'IGN. Les arbres ne sont pas comptés (vue d\'hiver, au mieux), ni les immeubles des cartes voisines ; une vue non annoncée reste possible depuis une fenêtre ou une cour dégagée. Être visible d\'un monument historique, ou en même temps que lui, à moins de 500 m est le critère des abords : seul l\'architecte des bâtiments de France l\'apprécie.';
function covItems(res){if(!res)return [];const V=res.L.filter(x=>x.vis),it=t=>({t,s:'Calcul Paris-graphie : hauteurs Apur, sommets des repères mesurés sur le LiDAR HD de l\'IGN',u:'https://geoservices.ign.fr/lidarhd'});
 return [it(V.length?V.length+' repère'+(V.length>1?'s':'')+' de la ville visible'+(V.length>1?'s':'')+' sur '+res.L.length+' calculés':'Aucun des '+res.L.length+' repères calculés n\'est visible'),...V.map(x=>it(covTxt(x))),it(COV_NOTE)];}
function covHtml(res){if(!res)return '';const V=res.L.filter(x=>x.vis);
 return (V.length?V.map((x,i)=>'<div class="dm"><span class="cmpn">'+(i+1)+'</span> '+esc(covTxt(x))+(x.d<=500&&x.g!=='t'&&x.g!=='e'?' <span class="k">· à moins de 500 m</span>':'')+'</div>').join(''):'<div class="dm">Aucun des '+res.L.length+' repères calculés n\'est visible depuis '+(res.B.length>1?'les bâtiments de la parcelle':'ce bâtiment')+'.</div>')
  +'<div class="k" style="margin-top:4px">'+V.length+' visible'+(V.length>1?'s':'')+' sur '+res.L.length+' repères de cette carte'+(res.ail?' ; '+res.ail+' repères situés sur les cartes voisines ne sont pas calculés':'')+'. '+COV_NOTE+'</div>';}
/* section de la fiche : la coche, puis le résultat s'il est déjà calculé pour cette parcelle */
function covSection(s,sec){const res=COVC.get(covKey(covB(s)));
 sec('vue','Vues sur les repères de la ville','<label class="ck covl"><input type="checkbox" id="covck"'+(COV_ON?' checked':'')+'><span>Chercher les clochers, dômes, tours et monuments visibles d\'ici, et les montrer sur la carte</span></label><div id="covr">'+(COV_ON&&res?covHtml(res):'')+'</div>',COV_ON?covItems(res):[],res&&COV_ON?res.L.filter(x=>x.vis).length:0);}
function covPins(res){const V=res.L.filter(x=>x.vis);setPins(V.map((x,i)=>({x:x.x,y:x.y,n:i+1,t:x.n})),'v');
 if(V.length)pinChip(V.length+' repère'+(V.length>1?'s':'')+' visible'+(V.length>1?'s':''),()=>{const d=document.querySelector('#card details.fsec[data-id=vue]');if(d){d.open=true;d.scrollIntoView({block:'nearest'});}},()=>{setPins([],'');pinChip();});else pinChip();}
/* après l'affichage de la fiche : branche la coche ; si elle est cochée, calcule, remplit la section, pose les repères et met à jour le modèle du PDF */
function covBind(cb,s){const ck=cb.querySelector('#covck');if(!ck)return;
 const go=async()=>{const r=cb.querySelector('#covr');if(!r)return;const B=covB(s);
  if(!COVC.has(covKey(B)))r.innerHTML='<div class="k">Calcul des vues en cours…</div>';
  let res;try{res=await covCalc(B);}catch(e){console.error(e);r.innerHTML='<div class="k">Le calcul des vues a échoué.</div>';return;}
  if(!COV_ON||!document.body.contains(r))return;r.innerHTML=covHtml(res);covPins(res);
  const g=r.closest('details.fsec');if(g){let n=g.querySelector('summary .gn');const v=res.L.filter(x=>x.vis).length;if(v){if(!n){n=document.createElement('span');n.className='gn';g.querySelector('summary').appendChild(n);}n.textContent=v;}}
  if(typeof PCTX!=='undefined'&&PCTX&&PCTX.M){const x=PCTX.M.find(z=>z.id==='vue');if(x){x.items=covItems(res);x.n=res.L.filter(z=>z.vis).length;}}};
 ck.onchange=()=>{COV_ON=ck.checked;try{localStorage.setItem('pg_cov',COV_ON?'1':'0');}catch(e){}
  if(COV_ON)go();else{const r=cb.querySelector('#covr');if(r)r.innerHTML='';if(PINSRC==='v'){setPins([],'');pinChip();}if(typeof PCTX!=='undefined'&&PCTX&&PCTX.M){const x=PCTX.M.find(z=>z.id==='vue');if(x){x.items=[];x.n=0;}}}};
 if(COV_ON)go();}
