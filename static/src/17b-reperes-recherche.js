// ---------- Repères numérotés sur la carte (analyse d'une liste d'adresses, recherche par critères) ----------
/* PINS : [{x,y,n,t}] en coordonnées de la carte ; n = numéro de ligne du tableau. Blanc cerclé de rouge orangé : à ne pas confondre avec les points des projets de l'agence. Dessinés par-dessus tous les calques (drawLabels). */
var PINS=PINS||[],PINH=-1,PINSRC='';
function drawPins(){
 if(!PINS.length)return;const k=view.k;lx.setTransform(dpr,0,0,dpr,0,0);const X=x=>(x-view.cx)*k+W/2,Y=y=>Hh/2-(y-view.cy)*k;
 const petit=PINS.length>120&&k<.5;          /* beaucoup de repères vus de loin : de simples points */
 lx.save();lx.textAlign='center';lx.textBaseline='middle';
 const un=(p,on)=>{const x=X(p.x),y=Y(p.y);if(x<-20||x>W+20||y<-20||y>Hh+20)return;
  if((petit||!p.n)&&!on){lx.beginPath();lx.arc(x,y,p.n?4.5:3.5,0,6.2832);lx.fillStyle='#ff5a3c';lx.fill();lx.lineWidth=1.5;lx.strokeStyle='#fff';lx.stroke();return;}
  const t=p.n?String(p.n):'',r=on?13:t.length>2?12:10.5;
  lx.beginPath();lx.arc(x,y,r,0,6.2832);lx.fillStyle=on?'#ff5a3c':'#fff';lx.fill();lx.lineWidth=2.5;lx.strokeStyle=on?'#fff':'#ff5a3c';lx.stroke();
  lx.font='700 '+(t.length>2?9.5:11)+'px "Avenir Next",Avenir,Inter,system-ui,sans-serif';lx.fillStyle=on?'#fff':'#0f1a24';lx.fillText(t,x,y+.5);};
 PINS.forEach((p,i)=>{if(i!==PINH&&!p.n)un(p,false);});PINS.forEach((p,i)=>{if(i!==PINH&&p.n)un(p,false);});if(PINS[PINH])un(PINS[PINH],true);
 lx.restore();
}
function pinAt(wx,wy){const tol=14/view.k;let b=-1,bd=tol*tol;PINS.forEach((p,i)=>{const d=(p.x-wx)**2+(p.y-wy)**2;if(d<bd){bd=d;b=i;}});return b;}
function pinClick(wx,wy){const i=pinAt(wx,wy);if(i<0)return false;PINH=i;const p=PINS[i];let s=pick(p.x,p.y);
 if(s<0)for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1],[2,2],[-2,2],[2,-2],[-2,-2],[4,0],[-4,0],[0,4],[0,-4]]){s=pick(p.x+dx,p.y+dy);if(s>=0)break;}
 if(s>=0){ADPREF=p.t?{s,t:p.t}:null;sel=s;showCard(s,true);}draw();return true;}
function pinFit(){if(!PINS.length)return;let a=1e18,b=1e18,c=-1e18,d=-1e18;for(const p of PINS){a=Math.min(a,p.x);b=Math.min(b,p.y);c=Math.max(c,p.x);d=Math.max(d,p.y);}
 const pw=isMob()?0:340,sh=isMob()?sheetH():0,w=Math.max(c-a,60),h=Math.max(d-b,60);
 view.k=Math.min(4,Math.min((W-pw-200)/w,(Hh-sh-220)/h));view.cx=(a+c)/2-pw/2/view.k;view.cy=(b+d)/2-sh/2/view.k;draw();}
/* bandeau au-dessus de la carte : ce qui est repéré, retour au tableau, effacement */
function pinChip(txt,ouvrir,effacer){let c=$('#pchip');
 if(!txt){if(c)c.hidden=true;return;}
 if(!c){c=document.createElement('div');c.id='pchip';c.innerHTML='<span></span><button type="button" class="pco">Tableau</button><button type="button" class="pcz" title="Cadrer la carte sur les repères">Cadrer</button><button type="button" class="pcx" aria-label="Effacer les repères">Effacer</button>';document.body.appendChild(c);}
 c.hidden=false;c.firstChild.textContent=txt;c.querySelector('.pco').onclick=ouvrir;c.querySelector('.pcx').onclick=effacer;
 const z=c.querySelector('.pcz');z.hidden=!PINS.length;z.onclick=pinFit;}
function setPins(L,src){PINS=L||[];PINH=-1;PINSRC=PINS.length?src:'';draw();}

// ---------- Recherche d'immeubles par critères (sur la carte ouverte) ----------
/* Conditions cumulées (ET). Deux sortes : classes d'un critère de la légende (cases à cocher), bornes sur une grandeur chiffrée.
   Résultat : les immeubles trouvés gardent leur couleur, les autres passent en fond (RMASK, lu par recolor) ; tableau, CSV, lien ?r=. */
const RC_NUM=[
 {id:'AN',n:'Année de construction',u:'',v:s=>AN[s],src:'Apur'},
 {id:'HX',n:'Hauteur maximale',u:'m',v:s=>HX[s]/10,src:'Apur'},
 {id:'NIV',n:'Nombre de niveaux',u:'',v:s=>nivOf(s),src:'CSTB (BDNB), sinon estimé'},
 {id:'SP',n:'Surface de plancher estimée (milieu de fourchette)',u:'m²',v:s=>SDPm(s),src:'calcul'},
 {id:'EMP',n:'Emprise au sol',u:'m²',v:s=>area[s],src:'Apur'},
 {id:'LOG',n:'Nombre de logements',u:'',v:s=>BLP[s],src:'CSTB (BDNB)'},
 {id:'PM',n:'Prix médian au m² des logements',u:'€/m²',v:s=>PM[s],src:'DGFiP (DVF)'}];
const RC_SANS=new Set(['neu','yr','hm','hx','niv']);          /* remplacés par les grandeurs chiffrées */
const rcCrits=()=>CRIT.filter(c=>!RC_SANS.has(c.id));
const RQ={conds:[],vue:null};          /* conds : {c,set} ou {f,lo,hi} ; vue : [x0,y0,x1,y1] ou null */
const rcValide=q=>q.c?q.set.size>0&&q.set.size<q.c.lab.length:(q.lo!=null||q.hi!=null);
function rcEval(){const T=RQ.conds.filter(rcValide),vb=RQ.vue;if(!T.length&&!vb)return {M:null,n:0,L:[]};
 const M=new Uint8Array(N),L=[];const K=T.map(q=>q.c?q.c.k:null);
 for(let s=0;s<N;s++){let ok=true;
  for(let i=0;i<T.length&&ok;i++){const q=T[i];
   if(q.c)ok=q.set.has(K[i][s]);
   else{const v=q.f.v(s);ok=v>0&&(q.lo==null||v>=q.lo)&&(q.hi==null||v<=q.hi);}}
  if(ok&&vb){const x=(bbox[4*s]+bbox[4*s+2])/2,y=(bbox[4*s+1]+bbox[4*s+3])/2;ok=x>=vb[0]&&x<=vb[2]&&y>=vb[1]&&y<=vb[3];}
  if(ok){M[s]=1;L.push(s);}}
 return {M,n:L.length,L};}
/* écriture et lecture de la recherche dans l'adresse de la page : r=usg:3;dpe:6.7;SP:2000-;AN:-1914 ; rv=x0,y0,x1,y1 (vue, en mètres de la carte) */
function rcTexte(){return RQ.conds.filter(rcValide).map(q=>q.c?q.c.id+':'+[...q.set].sort((a,b)=>a-b).join('.'):q.f.id+':'+(q.lo??'')+'-'+(q.hi??'')).join(';');}
function rcLire(t){const out=[];for(const m of String(t||'').split(';')){const i=m.indexOf(':');if(i<1)continue;const id=m.slice(0,i),v=m.slice(i+1);
  const f=RC_NUM.find(f=>f.id===id);
  if(f){const [a,b]=v.split('-');const lo=a===''||a==null?null:+a,hi=b===''||b==null?null:+b;if((lo==null||isFinite(lo))&&(hi==null||isFinite(hi)))out.push({f,lo,hi});continue;}
  const c=rcCrits().find(c=>c.id===id);if(c)out.push({c,set:new Set(v.split('.').map(Number).filter(k=>k>=0&&k<c.lab.length))});}
 return out;}
function rcUrl(){try{const u=new URL(location.href),t=rcTexte();u.searchParams.delete('adresses');u.searchParams.delete('accueil');
  if(t)u.searchParams.set('r',t);else u.searchParams.delete('r');
  if(RQ.vue&&(t||RQ.vue))u.searchParams.set('rv',RQ.vue.map(v=>Math.round(v)).join(','));else u.searchParams.delete('rv');
  history.replaceState(null,'',u.pathname+(u.searchParams.toString()?'?'+u.searchParams.toString().replace(/%2C/g,',').replace(/%3A/g,':').replace(/%3B/g,';'):'')+u.hash);return u.href;}catch(e){return location.href;}}
const RC_PRETS=[
 ['Bureaux probablement vacants','vac:3.4.5'],
 ['Logements bientôt interdits à la location (DPE F ou G)','dpe:6.7;LOG:1-'],
 ['Immeubles d\'avant 1914 sans protection patrimoniale','AN:-1914;pro:0'],
 ['Marge de surélévation de 9 m et plus','dh:4;NIV:3-'],
 ['Bureaux d\'avant 1851 réhabilités depuis 2020 (7 niveaux et plus)','typ:3;AN:-1850;reh:5;NIV:7-'],
 ['Grands immeubles tertiaires de sociétés','usg:3;own:4.5;SP:2000-']];
{const box=document.createElement('div');box.id='rchw';box.hidden=true;
 box.innerHTML='<div class="alp"><div class="alh"><b>Rechercher des immeubles par critères</b><button id="rcx" type="button" aria-label="Fermer">✕</button></div>'
  +'<div class="k">Les conditions se cumulent. La recherche porte sur la carte ouverte ('+esc(H.nom_carte||'Paris')+') ; les immeubles trouvés restent en couleur, les autres passent en fond.</div>'
  +'<div class="rcp"><span class="k">Exemples :</span></div>'
  +'<div id="rcl"></div>'
  +'<div class="rca"><select id="rcs" aria-label="Ajouter une condition"></select><label class="rcv"><input type="checkbox" id="rcvu"> Seulement dans la vue affichée</label></div>'
  +'<div class="alb"><b id="rcn" aria-live="polite"></b><span class="rcsp"></span><button id="rcgo" type="button">Afficher sur la carte</button><button id="rccsv" type="button">Exporter (Excel, CSV)</button><button id="rclk" type="button">Copier le lien</button><button id="rcrz" type="button" class="rcsec">Tout effacer</button></div>'
  +'<div class="k" id="rcmsg"></div><div id="rcr"></div></div>';
 document.body.appendChild(box);
 const sb=document.createElement('button');sb.id='rco';sb.type='button';sb.textContent='Rechercher des immeubles par critères';($('#alo')||$('#srch')).after(sb);
 const sel_=$('#rcs'),lst=$('#rcl');let RES={M:null,n:0,L:[]},applique=false;
 const optionsAjout=()=>{const pris=new Set(RQ.conds.map(q=>q.c?q.c.id:q.f.id));let h='<option value="">+ Ajouter une condition…</option><optgroup label="Grandeurs chiffrées">'+RC_NUM.filter(f=>!pris.has(f.id)&&(f.id!=='PM'||CRIT.some(c=>c.id==='pm'))).map(f=>'<option value="'+f.id+'">'+esc(f.n)+'</option>').join('')+'</optgroup>';
  let g='';for(const c of rcCrits()){if(pris.has(c.id))continue;if(c.g!==g){if(g)h+='</optgroup>';g=c.g;h+='<optgroup label="'+esc(g)+'">';}h+='<option value="'+c.id+'">'+esc(strip(c.name))+'</option>';}
  sel_.innerHTML=h+(g?'</optgroup>':'');};
 const compte=()=>{RES=rcEval();const T=RQ.conds.filter(rcValide).length;
  $('#rcn').textContent=RES.M?nf.format(RES.n)+' immeuble'+(RES.n>1?'s':'')+' sur '+nf.format(N):'Aucune condition';
  for(const id of ['rcgo','rccsv','rclk'])$('#'+id).disabled=!RES.M||!RES.n;
  $('#rcmsg').textContent=RES.M&&!RES.n?'Aucun immeuble ne remplit toutes ces conditions : en retirer une, ou élargir les bornes.':'';
  if(applique)appliquer(false);};
 const rendre=()=>{lst.innerHTML='';
  RQ.conds.forEach((q,i)=>{const d=document.createElement('div');d.className='rcc';
   if(q.c){d.innerHTML='<div class="rch"><b>'+esc(strip(q.c.name))+'</b><span class="k">'+esc(orgOf(q.c.id)||'')+'</span><button type="button" class="rcd" aria-label="Retirer cette condition">✕</button></div><div class="rck">'
     +q.c.lab.map((l,k)=>l==null?'':'<label><input type="checkbox" data-k="'+k+'"'+(q.set.has(k)?' checked':'')+'><i style="background:'+(q.c.col[k]||'#999')+'"></i>'+esc(strip(l))+' <span class="k">'+nf.format(q.c.cnt[k])+'</span></label>').join('')+'</div>';
    d.querySelectorAll('input').forEach(x=>x.onchange=()=>{const k=+x.dataset.k;if(x.checked)q.set.add(k);else q.set.delete(k);compte();});}
   else{d.innerHTML='<div class="rch"><b>'+esc(q.f.n)+'</b><span class="k">'+esc(q.f.src)+'</span><button type="button" class="rcd" aria-label="Retirer cette condition">✕</button></div><div class="rcb">de <input type="number" inputmode="numeric" class="lo" value="'+(q.lo??'')+'" placeholder="mini"> à <input type="number" inputmode="numeric" class="hi" value="'+(q.hi??'')+'" placeholder="maxi"> '+esc(q.f.u)+' <span class="k">(les immeubles sans valeur connue sont écartés)</span></div>';
    const rd=x=>x.value.trim()===''||!isFinite(+x.value)?null:+x.value;
    d.querySelector('.lo').oninput=e=>{q.lo=rd(e.target);compte();};d.querySelector('.hi').oninput=e=>{q.hi=rd(e.target);compte();};}
   d.querySelector('.rcd').onclick=()=>{RQ.conds.splice(i,1);rendre();};lst.appendChild(d);});
  optionsAjout();compte();};
 sel_.onchange=()=>{const id=sel_.value;if(!id)return;const f=RC_NUM.find(f=>f.id===id),c=rcCrits().find(c=>c.id===id);
  if(f)RQ.conds.push({f,lo:null,hi:null});else if(c)RQ.conds.push({c,set:new Set()});rendre();};
 $('#rcvu').onchange=e=>{if(e.target.checked){const r=cv.getBoundingClientRect(),pw=isMob()?0:340,a=s2w(r.left+pw,r.bottom),b=s2w(r.right,r.top);RQ.vue=[a[0],a[1],b[0],b[1]];}else RQ.vue=null;compte();};
 const pp=box.querySelector('.rcp');RC_PRETS.forEach(([n,t])=>{const C=rcLire(t);if(C.length<t.split(';').length)return;      /* un critère absent de cette carte : exemple retiré */
  const b=document.createElement('button');b.type='button';b.textContent=n;b.onclick=()=>{RQ.conds=rcLire(t);rendre();};pp.appendChild(b);});
 /* tableau : les 300 plus grands immeubles trouvés (surface de plancher), adresse lue dans les fichiers de détail */
 const lignes=async(L,max)=>{const S=L.slice().sort((a,b)=>SDPm(b)-SDPm(a)).slice(0,max),out=[];
  for(const s of S){const D=await loadArr(ARR[s]),A=D&&D.a&&D.a[s],r=Object.assign({'N°':out.length+1,'Adresse':A&&A.length?A[0]:'(sans adresse)'},bldRow(s));delete r['Carte'];r._s=s;out.push(r);}
  return out;};
 let ROWS=[];
 const tableau=async()=>{const el=$('#rcr');if(!RES.M||!RES.n){el.innerHTML='';ROWS=[];return;}
  el.innerHTML='<div class="k">Préparation du tableau…</div>';const tk=RES;ROWS=await lignes(RES.L,300);if(tk!==RES)return;
  const K=[];for(const r of ROWS)for(const k of Object.keys(r))if(!K.includes(k)&&!['_s','lon','lat','Lien'].includes(k))K.push(k);
  el.innerHTML=(RES.n>ROWS.length?'<div class="k">Les '+ROWS.length+' plus grands immeubles (surface de plancher estimée) sur '+nf.format(RES.n)+' trouvés. L\'export contient jusqu\'à 5 000 immeubles.</div>':'')
   +'<table><tr>'+K.map(k=>'<th>'+esc(k)+'</th>').join('')+'</tr>'+ROWS.map((r,i)=>'<tr data-i="'+i+'">'+K.map(k=>'<td>'+esc(r[k]??'')+'</td>').join('')+'</tr>').join('')+'</table>';
  el.querySelectorAll('tr[data-i]').forEach(tr=>tr.onclick=()=>{const r=ROWS[+tr.dataset.i],s=r._s;box.hidden=true;PINH=PINS.findIndex(p=>p.n===r['N°']);
   goTo({t:r['Adresse']==='(sans adresse)'?'':r['Adresse'],x:(bbox[4*s]+bbox[4*s+2]),y:(bbox[4*s+1]+bbox[4*s+3]),k:Math.max(view.k,3)});});
  if(applique)reperes();};
 const reperes=()=>{const ctr=s=>({x:(bbox[4*s]+bbox[4*s+2])/2,y:(bbox[4*s+1]+bbox[4*s+3])/2}),vus=new Set(ROWS.map(r=>r._s));
  /* les immeubles du tableau portent leur numéro ; au-delà, un simple point (jusqu'à 4 000), pour rester visibles de loin */
  setPins(ROWS.map(r=>Object.assign(ctr(r._s),{n:r['N°'],t:r['Adresse']==='(sans adresse)'?'':r['Adresse']})).concat(RES.L.filter(s=>!vus.has(s)).slice(0,4000).map(s=>Object.assign(ctr(s),{n:0,t:''}))),'r');
  pinChip(nf.format(RES.n)+' immeuble'+(RES.n>1?'s':'')+' trouvé'+(RES.n>1?'s':'')+(RES.n>300?' (les 300 plus grands numérotés)':''),()=>{box.hidden=false;},effacer);};
 function appliquer(fermer){if(!RES.M||!RES.n){if(applique){RMASK=null;applique=false;recolor();setPins([],'');pinChip();rcUrl();}return;}
  RMASK=RES.M;applique=true;recolor();rcUrl();tableau();reperes();if(fermer)box.hidden=true;}
 function effacer(){RQ.conds=[];RQ.vue=null;$('#rcvu').checked=false;RMASK=null;applique=false;recolor();setPins([],'');pinChip();rendre();$('#rcr').innerHTML='';rcUrl();}
 $('#rcgo').onclick=()=>appliquer(true);$('#rcrz').onclick=effacer;$('#rcx').onclick=()=>box.hidden=true;
 box.addEventListener('pointerdown',e=>{if(e.target===box)box.hidden=true;});
 sb.onclick=()=>{box.hidden=false;if(!lst.firstChild)rendre();if(RES.M&&!ROWS.length)tableau();};
 $('#rclk').onclick=async e=>{const u=rcUrl();try{await navigator.clipboard.writeText(u);e.target.textContent='Lien copié';}catch(x){prompt('Lien de la recherche :',u);}setTimeout(()=>e.target.textContent='Copier le lien',1800);};
 $('#rccsv').onclick=async e=>{const b=e.target;b.disabled=true;b.textContent='Préparation…';
  try{const R=await lignes(RES.L,5000);for(const r of R){await ownInto(r,r._s);delete r._s;}
   const u=URL.createObjectURL(new Blob([toCsv(R)],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');a.href=u;a.download='paris-graphie-recherche.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);}
  finally{b.disabled=false;b.textContent='Exporter (Excel, CSV)';}};
 /* recherche reçue par un lien : ?r=… (et ?rv= pour la vue) */
 {const P=new URLSearchParams(location.search),t=P.get('r'),v=(P.get('rv')||'').split(',').map(Number);
  if(t||v.length===4){RQ.conds=rcLire(t);if(v.length===4&&v.every(isFinite)){RQ.vue=v;$('#rcvu').checked=true;}
   apres2(()=>setTimeout(()=>{rendre();if(RES.M&&RES.n){appliquer(false);if(RQ.vue){view.cx=(v[0]+v[2])/2;view.cy=(v[1]+v[3])/2;draw();}}else box.hidden=false;},400));}}
 window.parisGraphie.recherche=t=>{RQ.conds=rcLire(t);rendre();appliquer(false);return {immeubles:RES.n,lien:rcUrl()};};
}
