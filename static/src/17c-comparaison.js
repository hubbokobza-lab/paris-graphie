/* ---------- comparaison d'immeubles : un panier gardé d'une visite à l'autre (dans le navigateur), tableau côte à côte ----------
   Le panier garde la position (longitude, latitude) et l'adresse de chaque immeuble, par carte ; 6 immeubles au plus.
   Bouton « Comparer » dans la fiche ; « Comparer des immeubles (n) » sous la recherche ouvre le tableau. */
const CMP_MAX=6,CMP_KEY='pg_panier_'+(H.carte||'75');
let CMP=[];try{CMP=(JSON.parse(localStorage.getItem(CMP_KEY)||'[]')||[]).filter(x=>x&&isFinite(x.lo)&&isFinite(x.la)).slice(0,CMP_MAX);}catch(e){}
function cmpB(x){const [wx,wy]=llToW(x.lo,x.la);return bldAt([0,wx*2,wy*2]);}
function cmpHas(s){return CMP.findIndex(x=>cmpB(x)===s);}
function cmpLab(s){return cmpHas(s)>=0?'Retirer de la comparaison':'Comparer';}
function cmpSave(){try{localStorage.setItem(CMP_KEY,JSON.stringify(CMP));}catch(e){}cmpMaj();}
function cmpMaj(){const b=$('#cmpo');if(b){b.hidden=!CMP.length;b.textContent='Comparer des immeubles ('+CMP.length+')';}
 const c=$('#cmpb');if(c&&typeof PCTX!=='undefined'&&PCTX)c.textContent=cmpLab(PCTX.s);}
function cmpToggle(s,nom){const i=cmpHas(s);
 if(i>=0)CMP.splice(i,1);
 else{if(CMP.length>=CMP_MAX)return 'La comparaison porte sur '+CMP_MAX+' immeubles au plus : en retirer un d\'abord.';
  const [lo,la]=bldLonLat(s);CMP.push({lo:+lo.toFixed(6),la:+la.toFixed(6),t:nom||'Immeuble'});}
 cmpSave();return i>=0?'Retiré de la comparaison.':CMP.length>1?'Ajouté : '+CMP.length+' immeubles à comparer.':'Ajouté. Ouvrir un autre immeuble et cliquer « Comparer ».';}
async function cmpRows(){const X=await parIdx(),out=[];
 for(const x of CMP){const b=cmpB(x);if(b<0){out.push({_t:x.t,_b:-1,'Statut':'immeuble introuvable sur la carte du jour'});continue;}
  const r=bldRow(b);delete r['Lien'];delete r['lon'];delete r['lat'];delete r['Carte'];await ownInto(r,b);
  const p=X.de[b];
  if(p){r['Parcelle cadastrale']=p[0];if(p[1])r['Contenance de la parcelle (m²)']=p[1];const L=X.M.get(p[0])||[b];r['Bâtiments de la parcelle']=L.length;
   r['Emprise bâtie de la parcelle (m²)']=Math.round(L.reduce((t,s)=>t+area[s],0));if(p[1])r['Part bâtie de la parcelle (%)']=Math.min(100,Math.round(100*L.reduce((t,s)=>t+area[s],0)/p[1]));}
  if(X.bd[b])r['Identifiant BDNB (groupe de bâtiments)']=X.bd[b];
  out.push(Object.assign({_t:x.t,_b:b},r));}
 return out;}
/* suivi sans compte : ce qui a changé dans les immeubles de la liste depuis la dernière ouverture du tableau. L'instantané de chaque
   immeuble (x.v, daté x.d) et le dernier relevé de changements (x.c, affiché 30 jours) restent dans le navigateur. */
/* un champ présent d'un seul côté n'est un changement que si son absence veut dire « aucun » ; sinon c'est un indicateur ajouté ou retiré du site */
const CMP_APP=/^(Propriétaire|SIREN|Autres propriétaires|Propriétaires visés|Suspicion de vacance|Sols pollués|Projets de transport|Bruit|Consommation d'énergie)/;
function cmpSuivi(ROWS){const auj=new Date().toISOString().slice(0,10),out=[];let ecrit=false;
 ROWS.forEach((r,i)=>{const x=CMP[i];if(!x||r._b<0)return;const now={};for(const k of Object.keys(r))if(k[0]!=='_'&&r[k]!=null&&r[k]!=='')now[k]=String(r[k]);
  if(x.v){const ch=[];for(const k of new Set([...Object.keys(x.v),...Object.keys(now)]))if((x.v[k]||'')!==(now[k]||'')&&((k in x.v&&k in now)||CMP_APP.test(k)))ch.push([k,x.v[k]||'',now[k]||'']);
   if(ch.length){x.c={d:auj,de:x.d,ch:ch.slice(0,40)};x.v=now;x.d=auj;ecrit=true;}}
  else{x.v=now;x.d=auj;ecrit=true;}
  if(x.c&&(Date.parse(auj)-Date.parse(x.c.d))<=30*864e5)out.push({i,t:x.t,...x.c});});
 if(ecrit)try{localStorage.setItem(CMP_KEY,JSON.stringify(CMP));}catch(e){}
 return out;}
function cmpSuiviHtml(L){if(!L.length)return '<div class="k" style="margin:6px 0">Suivi : aucun changement relevé dans ces immeubles depuis votre dernière visite. Le relevé se fait à chaque ouverture de ce tableau.</div>';
 return '<div class="cmpsv"><b>Ce qui a changé depuis votre visite précédente</b>'+L.map(x=>'<div><span class="cmpn">'+(x.i+1)+'</span> '+esc(x.t)+' <span class="k">(entre le '+fd10(x.de)+' et le '+fd10(x.d)+')</span><ul>'+x.ch.map(c=>'<li>'+esc(c[0])+' : '+(c[1]?esc(c[1]):'<i>rien</i>')+' → '+(c[2]?esc(c[2]):'<i>rien</i>')+'</li>').join('')+'</ul></div>').join('')+'</div>';}
{const box=document.createElement('div');box.id='cmpw';box.hidden=true;
 box.innerHTML='<div class="alp"><div class="alh"><b>Comparaison d\'immeubles</b><button id="cmpx" aria-label="Fermer">✕</button></div>'
  +'<div class="k">Les lignes où les immeubles diffèrent sont en gras. La liste est gardée dans ce navigateur d\'une visite à l\'autre ; elle n\'est envoyée nulle part. À chaque ouverture, le tableau signale ce qui a changé dans ces immeubles (permis, DPE, propriétaire, ventes, procédures…).</div>'
  +'<div class="alb"><button id="cmpv">Voir sur la carte</button><button id="cmpc">Exporter (Excel, CSV)</button><button id="cmpz">Vider la liste</button><span class="k" id="cmps"></span></div><div id="cmpr"></div></div>';
 document.body.appendChild(box);
 const ob=document.createElement('button');ob.id='cmpo';ob.type='button';ob.hidden=true;($('#rco')||$('#alo')||$('#srch')).after(ob);
 let ROWS=[];
 const rendre=async()=>{ROWS=await cmpRows();const R=$('#cmpr');
  if(!ROWS.length){R.innerHTML='<div class="k" style="margin:10px 0">Aucun immeuble dans la liste. Ouvrir la fiche d\'un immeuble et cliquer « Comparer ».</div>';$('#cmps').textContent='';return;}
  const K=[];for(const r of ROWS)for(const k of Object.keys(r))if(k[0]!=='_'&&!K.includes(k))K.push(k);
  let h='<table><thead><tr><th></th>'+ROWS.map((r,i)=>'<th><span class="cmpn">'+(i+1)+'</span> '+(r._b>=0?'<a href="#" data-go="'+i+'">'+esc(r._t)+'</a>':esc(r._t))+' <button data-rm="'+i+'" title="Retirer de la comparaison" aria-label="Retirer">✕</button></th>').join('')+'</tr></thead><tbody>';
  for(const k of K){const V=ROWS.map(r=>r[k]==null?'':String(r[k])),df=ROWS.length>1&&new Set(V).size>1;
   h+='<tr'+(df?' class="df"':'')+'><th>'+esc(k)+'</th>'+V.map(v=>'<td>'+(/^https?:/.test(v)?'<a href="'+esc(v)+'" target="_blank" rel="noopener">ouvrir</a>':esc(v))+'</td>').join('')+'</tr>';}
  R.innerHTML=cmpSuiviHtml(cmpSuivi(ROWS))+h+'</tbody></table>';$('#cmps').textContent=ROWS.length+' immeuble'+(ROWS.length>1?'s':'')+' ('+CMP_MAX+' au plus)';};
 const ouvrir=()=>{box.hidden=false;rendre();};
 const pins=()=>setPins(ROWS.map((r,i)=>{if(r._b<0)return null;const [x,y]=bldPt(r._b);return {x,y,n:i+1,t:r._t};}).filter(Boolean),'c');
 ob.onclick=ouvrir;$('#cmpx').onclick=()=>box.hidden=true;box.addEventListener('click',e=>{if(e.target===box)box.hidden=true;});
 $('#cmpz').onclick=()=>{CMP=[];cmpSave();if(PINSRC==='c'){setPins([],'');pinChip();}rendre();};
 $('#cmpv').onclick=()=>{if(!ROWS.some(r=>r._b>=0))return;pins();box.hidden=true;pinFit();pinChip(ROWS.length+' immeuble'+(ROWS.length>1?'s':'')+' comparé'+(ROWS.length>1?'s':''),ouvrir,()=>{setPins([],'');pinChip();});};
 $('#cmpc').onclick=()=>{if(!ROWS.length)return;const L=ROWS.map(r=>{const o={'Immeuble':r._t};for(const k in r)if(k[0]!=='_')o[k]=r[k];return o;});
  const u=URL.createObjectURL(new Blob([toCsv(L)],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=u;a.download='paris-graphie-comparaison.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);};
 $('#cmpr').addEventListener('click',e=>{const t=e.target;if(!t||!t.dataset)return;
  if(t.dataset.rm!=null){CMP.splice(+t.dataset.rm,1);cmpSave();rendre();}
  else if(t.dataset.go!=null){e.preventDefault();const r=ROWS[+t.dataset.go];if(!r||r._b<0)return;box.hidden=true;const [x,y]=bldPt(r._b);goTo({t:r._t,x:x*2,y:y*2,k:Math.max(view.k,5)});}});
 cb.addEventListener('click',e=>{if(e.target&&e.target.id==='cmpb'&&PCTX){const s=PCTX.s,nom=(PCTX.A&&PCTX.A[s]&&PCTX.A[s][0])||(PCTX.pg?'Parcelle '+pTxt(PCTX.pg.id):'Immeuble');const m=cmpToggle(s,nom),z=$('#pdfm');if(z)z.textContent=m;}});
 addEventListener('keydown',e=>{if(e.key==='Escape'&&!box.hidden)box.hidden=true;});
 cmpMaj();
}
