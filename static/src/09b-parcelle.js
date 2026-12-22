/* ---------- foncier : au clic, la parcelle cadastrale et tous ses bâtiments ----------
   Un bâtiment (emprise Apur) est rattaché à UNE parcelle : celle qui couvre la plus grande part de son emprise
   (calcul du pipeline, liste « c » des fichiers d'arrondissement, triée par surface recouverte). Un débord de dessin
   sur une parcelle voisine ne le rattache donc pas à celle-ci ; il est seulement signalé. */
let PSEL=null,CARDM='';   // PSEL : parcelle sélectionnée ; CARDM : 'p' fiche parcelle, 'b' fiche d'un bâtiment de la parcelle
const PGC=new Map();
const pParse=l=>{const m=String(l||'').match(/^Parcelle (\d{2})?(\d{3}) (\w+) (\d+),/);return m?{d:m[1]||'',a:m[2],sec:m[3].replace(/^0+/,''),num:m[4].replace(/^0+/,'')}:null;};   /* Paris : « Parcelle 102 AB 80 » ; Grand Paris : « Parcelle 93048 AR 92 » */
/* identifiant cadastral : code INSEE (5) + préfixe (000) + section (2) + numéro (4). Le libellé ne donne que les 3 derniers chiffres
   du code INSEE : à Paris 75 + arrondissement (101 à 120) ; dans une carte du Grand Paris, la commune de la carte qui finit ainsi. */
const pDep=a=>{if(typeof GPX==='undefined'||!GPX)return '75';const i=(H.insee||[]).find(x=>x.slice(2)===a);return i?i.slice(0,2):'75';};
const pIdu=q=>(q.d||pDep(q.a))+q.a+'000'+q.sec.padStart(2,'0')+q.num.padStart(4,'0');
const pTxt=id=>id.slice(2,5)+' '+id.slice(8,10).replace(/^0/,'')+' '+id.slice(10).replace(/^0+/,'');
async function parcelOfB(s){if(s<0)return null;const D=await loadArr(ARR[s]);const c=D&&D.c&&D.c[s];return c&&c.length?parcelGroup(c[0][0],c[0][1],s):null;}
async function parcelAtPt(x,y){const cad=await ovRings('cad').catch(()=>null);if(!cad)return null;
 for(const q of cad){if(x<q.b[0]||x>q.b[2]||y<q.b[1]||y>q.b[3]||!pip(q.rs,x,y))continue;const p=pParse(q.l);if(!p)return null;
  const ct=+(String(q.l).match(/,\s*([\d\s ]+)\s*m²/)||[,'0'])[1].replace(/\D/g,'');return parcelGroup(pIdu(p),ct,null,q);}return null;}
function parcelGroup(id,ct,s0,R0){
 if(PGC.has(id))return PGC.get(id);
 const pr=(async()=>{let R=R0||null;
  if(!R){const cad=await ovRings('cad').catch(()=>null),want=pParse('Parcelle '+pTxt(id)+',');
   if(cad&&want)for(const q of cad){if(s0!=null&&(q.b[2]<bbox[4*s0]||q.b[0]>bbox[4*s0+2]||q.b[3]<bbox[4*s0+1]||q.b[1]>bbox[4*s0+3]))continue;const p=pParse(q.l);if(p&&p.a===want.a&&p.sec===want.sec&&p.num===want.num){R=q;break;}}}
  const b=R?R.b:[bbox[4*s0],bbox[4*s0+1],bbox[4*s0+2],bbox[4*s0+3]];
  const cand=[];for(let s=0;s<N;s++)if(!(bbox[4*s+2]<b[0]||bbox[4*s]>b[2]||bbox[4*s+3]<b[1]||bbox[4*s+1]>b[3]))cand.push(s);
  const DM=new Map(await Promise.all([...new Set(cand.map(s=>ARR[s]))].map(a=>loadArr(a).then(d=>[a,d]))));
  const S=[],over=[],ext={};
  for(const s of cand){const D=DM.get(ARR[s]),L=D&&D.c&&D.c[s];if(!L||!L.length)continue;
   if(L[0][0]===id){S.push(s);if(L.length>1)ext[s]=L.slice(1).map(x=>x[0]);}else if(L.some(x=>x[0]===id))over.push([s,L[0][0]]);}
  if(s0!=null&&!S.includes(s0))S.push(s0);
  S.sort((p,q)=>area[q]-area[p]);
  const A={};for(const s of S){const D=DM.get(ARR[s]);A[s]=(D&&D.a&&D.a[s])||[];}
  return {id,ct:ct||0,rs:R&&R.rs,b,S,main:S[0],over,ext,A};})();
 PGC.set(id,pr);return pr;}
const pLab=P=>'Parcelle '+pTxt(P.id)+(P.ct?' · '+nf.format(P.ct)+' m²':'');
/* bilan des bâtiments d'une parcelle : une ligne par bâtiment, et les totaux */
function pRows(P){const R=P.S.map((s,i)=>({s,n:i+1,adr:(P.A[s]||[])[0]||'',an:AN[s]||0,niv:nivOf(s),hm:HM[s]/10,hx:Math.max(HM[s],HX[s]||0)/10,emp:Math.round(area[s]),sdp:SDPm(s),ext:(P.ext[s]||[]).map(pTxt)}));
 const emp=R.reduce((a,r)=>a+r.emp,0),sdp=R.reduce((a,r)=>a+r.sdp,0),ans=R.map(r=>r.an).filter(Boolean);
 return {R,emp,sdp,ces:P.ct?emp/P.ct:null,hx:R.length?Math.max(...R.map(r=>r.hx)):0,an0:ans.length?Math.min(...ans):0,an1:ans.length?Math.max(...ans):0};}
function parcelHtml(P,cur){const T=pRows(P),h1=v=>v.toFixed(1).replace('.',',');
 let h='<div class="pgsum"><div><b>'+nf.format(P.S.length)+'</b> bâtiment'+(P.S.length>1?'s':'')+'</div><div><b>'+nf.format(T.emp)+' m²</b> d\'emprise bâtie'+(T.ces!=null?' ('+Math.round(T.ces*100)+' % de la parcelle)':'')+'</div><div><b>≈ '+nf.format(Math.round(T.sdp/10)*10)+' m²</b> de surface de plancher estimée</div>'+(T.an0?'<div>Construit '+(T.an0===T.an1?'vers '+T.an0:'entre '+T.an0+' et '+T.an1)+'</div>':'')+'</div>';
 h+='<table class="pgt"><thead><tr><th></th><th>Bâtiment</th><th>Constr.</th><th>Niv.</th><th>H méd. / max</th><th>Emprise</th></tr></thead><tbody>'+T.R.map(r=>'<tr data-s="'+r.s+'"'+(r.s===cur?' class="cur"':'')+' title="Ouvrir la fiche de ce bâtiment"><td>'+r.n+'</td><td>'+esc(r.adr||'sans adresse')+(r.ext.length?'<div class="k">déborde sur '+esc(r.ext.join(', '))+'</div>':'')+'</td><td>'+(r.an?(anRond(r.an)?'≈ ':'')+r.an:'—')+'</td><td>'+r.niv+'</td><td>'+h1(r.hm)+' / '+h1(r.hx)+' m</td><td>'+nf.format(r.emp)+' m²</td></tr>').join('')+'</tbody></table>';
 if(P.over.length)h+='<div class="k pgn">'+P.over.length+' bâtiment'+(P.over.length>1?'s':'')+' de parcelles voisines empiète'+(P.over.length>1?'nt':'')+' sur cette parcelle : '+(P.over.length>1?'ils restent rattachés':'il reste rattaché')+' à '+(P.over.length>1?'leur':'sa')+' parcelle principale.</div>';
 h+='<div class="k pgn">Chaque bâtiment est rattaché à la parcelle qui couvre la plus grande part de son emprise ; un débord de dessin sur une parcelle voisine ne change pas ce rattachement.</div>';
 return h;}
/* contour de la parcelle sur la carte (calque de dessin), sous le contour du bâtiment sélectionné */
function drawParcelSel(){if(!PSEL||!CARDM||!PSEL.rs)return;const k=view.k,X=x=>(x-view.cx)*k+W/2,Y=y=>Hh/2-(y-view.cy)*k;
 lx.setTransform(dpr,0,0,dpr,0,0);lx.save();lx.beginPath();for(const a of PSEL.rs){for(let i=0;i<a.length;i+=2){const x=X(a[i]),y=Y(a[i+1]);i?lx.lineTo(x,y):lx.moveTo(x,y);}lx.closePath();}
 lx.lineJoin='round';lx.strokeStyle='rgba(15,26,36,.9)';lx.lineWidth=5;lx.stroke();lx.strokeStyle='#fff';lx.lineWidth=2.2;lx.setLineDash([7,4]);lx.stroke();lx.restore();}
/* clic sur la carte : la parcelle d'abord ; dans la parcelle sélectionnée, un bâtiment, puis retour à la parcelle */
async function mapClick(wx,wy,mouse){const s=pick(wx,wy);
 if(PSEL&&CARDM){const inP=s>=0?PSEL.S.includes(s):!!(PSEL.rs&&pip(PSEL.rs,wx,wy));
  if(inP){if(s>=0&&!(CARDM==='b'&&s===sel)){sel=s;showCard(s,true,{bld:true});}else if(PSEL.main!=null){sel=PSEL.main;showCard(PSEL.main,true);}draw();return;}}
 if(s>=0){sel=s;showCard(s,true);draw();return;}
 {const g=gpAt(wx,wy);if(g){location.href=gpUrl(g.c);return;}}      /* clic dans une carte voisine du Grand Paris : elle s'ouvre */
 const P=await parcelAtPt(wx,wy);
 if(P&&P.main!=null){sel=P.main;showCard(P.main,true,{pg:P});}else{sel=-1;hov=-1;showCard(mouse?pick(wx,wy):-1,false);}draw();}
document.addEventListener('click',e=>{const tr=e.target.closest&&e.target.closest('.pgt tr[data-s]');if(tr){const s=+tr.dataset.s;sel=s;showCard(s,true,{bld:true});draw();return;}
 const bk=e.target.closest&&e.target.closest('.pgback');if(bk&&PSEL&&PSEL.main!=null){e.preventDefault();sel=PSEL.main;showCard(PSEL.main,true);draw();}});
/* point à l'intérieur d'une emprise (centre de la boîte s'il y tombe, sinon le point intérieur d'une grille le plus proche du centre) */
function bldLabelPt(s){const rs=[];let q=[],pv=-1;for(let e=edgS[s];e<edgS[s+1];e+=2){const a=edg[e],b=edg[e+1];if(a!==pv){if(q.length)rs.push(q);q=[pos[2*a],pos[2*a+1]];}else q.push(pos[2*a],pos[2*a+1]);pv=b;}if(q.length)rs.push(q);
 const x0=bbox[4*s],y0=bbox[4*s+1],x1=bbox[4*s+2],y1=bbox[4*s+3],cx=(x0+x1)/2,cy=(y0+y1)/2;if(pip(rs,cx,cy))return [cx,cy];
 let best=[cx,cy],bd=1e18;for(let i=1;i<12;i++)for(let j=1;j<12;j++){const x=x0+(x1-x0)*i/12,y=y0+(y1-y0)*j/12;if(!pip(rs,x,y))continue;const d=(x-cx)**2+(y-cy)**2;if(d<bd){bd=d;best=[x,y];}}return best;}
/* coupes de la fiche parcelle : façades sur rue de tous ses bâtiments, une coupe par orientation (trois au plus, les plus longues) */
async function parcelCuts(PG){const all=[];for(const s of PG.S.slice(0,10)){const F=await facadeCuts(s).catch(()=>[]);for(const c of F)all.push(Object.assign(c,{s}));}
 all.sort((p,q)=>q.L-p.L);const K=[];for(const c of all){const a=Math.atan2(c.B[1]-c.A[1],c.B[0]-c.A[0]);
  if(K.some(k=>{let d=Math.abs(k.a-a);d=Math.min(d,2*Math.PI-d);return d<25*Math.PI/180;}))continue;c.a=a;K.push(c);if(K.length>=3)break;}
 return K;}
