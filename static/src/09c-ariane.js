// ---------- fil d'Ariane de la fiche : carte › commune ou arrondissement › quartier › IRIS › parcelle › bâtiment.
// Un clic sur un niveau ouvre la synthèse de ce périmètre (mêmes statistiques que la mini-carte de la légende).
let ZFICHE=null,ARIO=null,ARIB=-1;   /* ARIB : bâtiment cliqué, celui qu'ouvre le maillon « Bâtiment » */
let ZFICHE0=null;   /* périmètre dont la synthèse est affichée ; dernières options du fil d'Ariane de la fiche */
const ariCtr=s=>[(bbox[4*s]+bbox[4*s+2])/2,(bbox[4*s+1]+bbox[4*s+3])/2];
const irisCourt=n=>{const p=String(n).split(' · ');return p.length>1?p.slice(1).join(' · '):p[0];};
function ariLevels(s){const L=[];if(!BASE||s<0)return L;const [x,y]=ariCtr(s),hit=Z=>Z.findIndex(q=>q.rings.some(r=>inPts(r,x,y)));
 const ia=BASE.a.findIndex(a=>GPX?a.n===unitName(ARR[s]):+a.n===ARR[s]);
 if(ia>=0)L.push({id:'a',i:ia,n:unitName(ARR[s])});
 if(BASE.q&&BASE.q.length){const i=hit(BASE.q);if(i>=0)L.push({id:'q',i,n:BASE.q[i].n});}
 if(BASE.iris){const i=hit(BASE.iris);if(i>=0)L.push({id:'iris',i,n:'IRIS '+irisCourt(BASE.iris[i].n)});}
 return L;}
/* o.z : périmètre courant {id,i} ; o.pg : parcelle affichée ; o.bld : fiche d'un seul bâtiment */
function arianeHtml(s,o={}){ARIO=o;if(!BASE)return '';if(typeof IRIS_ETAT!=='undefined'&&!IRIS_ETAT)chargerIris();
 const P=['<span>'+esc(GPX?(H.nom_carte||'Grand Paris'):'Paris')+'</span>'];let cur=false;
 for(const l of ariLevels(s)){const here=o.z&&o.z.id===l.id&&o.z.i===l.i;
  P.push(here?'<b aria-current="true">'+esc(l.n)+'</b>':'<a href="#" class="ariz" data-z="'+l.id+':'+l.i+'" data-s="'+s+'" title="Synthèse de ce périmètre">'+esc(l.n)+'</a>');if(here)cur=true;}
 const pl=PSEL?pLab(PSEL).split(' · ')[0]:'';
 /* le bâtiment est toujours le dernier maillon : on descend jusqu'à lui depuis la parcelle ou un périmètre, et on remonte depuis lui */
 const sb=PSEL&&ARIB>=0&&PSEL.S.includes(ARIB)?ARIB:s,lb='<a href="#" class="arid" data-s="'+sb+'" title="Fiche de ce seul bâtiment">Bâtiment</a>';
 if(cur){if(pl)P.push('<a href="#" class="arib" data-s="'+s+'" title="Tous les bâtiments de la parcelle">'+esc(pl)+'</a>',lb);else P.push('<a href="#" class="arib" data-s="'+s+'">Bâtiment</a>');}
 else if(o.pg)P.push('<b aria-current="true">'+esc(pLab(o.pg).split(' · ')[0])+'</b>',lb);
 else{if(CARDM==='b'&&PSEL)P.push('<a href="#" class="pgback" title="Tous les bâtiments de la parcelle">'+esc(pl)+'</a>');P.push('<b aria-current="true">Bâtiment</b>');}
 return '<nav id="ari" class="ari" aria-label="Fil d\'Ariane">'+P.join('<i aria-hidden="true">›</i>')+'</nav>';}
function ariMaj(){const e=$('#ari');if(!e)return;if(ZFICHE)e.outerHTML=arianeHtml(ZFICHE.s0,{z:ZFICHE});else if(cardFor>=0)e.outerHTML=arianeHtml(cardFor,ARIO||{});}
function zoneMembers(id,i){const S=[];
 if(id==='a'){const a=BASE.a[i],v=GPX?UNITES.indexOf(a.n)+1:+a.n;for(let s=0;s<N;s++)if(ARR[s]===v)S.push(s);return S;}
 const I=zoneIdx({id,z:id==='q'?BASE.q:BASE.iris});for(let s=0;s<N;s++)if(I[s]===i)S.push(s);return S;}
const ZMG=['','Dépasse le plafond','Moins de 3 m','3 à 9 m','9 m et plus'],ZMC=['','#d53e4f','#f46d43','#e0b93c','#3fa98a'];
const ZGV=S.gv||null,ZGF=S.gf||null;   /* Paris : sommet du gabarit-enveloppe sur voie (dm, 0 = non calculé) et présence d'un filet de couleur ; absents tant que la carte n'est pas recalculée */
const ZBP=S.bp||null;   /* 1 + part (en %) de l'emprise à moins de 18 m d'une limite de voie ; 0 = non mesuré ; absent tant que la carte n'est pas recalculée */
const ZTY=['Non renseigné','Logement collectif','Mixte (logement et activité)','Tertiaire ou industriel','Logement individuel','Non déterminé'];
const ZUSG=[1,4,2,3,5,0];   /* ordre d'affichage des typologies Apur, « non déterminé » et « non renseigné » en dernier */
const ZPER=[[0,1850,'avant 1850'],[1850,1915,'1850 à 1914'],[1915,1946,'1915 à 1945'],[1946,1976,'1946 à 1975'],[1976,2001,'1976 à 2000'],[2001,9999,'depuis 2001']];
/* total de logements : seulement quand la carte donne la part de chaque bâtiment (sinon le total du groupe BDNB, répété, est surestimé) */
const ZORD=[...(PARTS?['log']:[]),'soc','per','hm','dpe','pro','own','pc','ne'];   /* vacance et occupation des bureaux : trop fragiles à cette échelle */
function zoneStats(S){const R=[],fr1=v=>(Math.round(v*10)/10).toString().replace('.',',');
 let emp=0,sdp=0;for(const s of S){emp+=area[s];sdp+=SDPm(s);}
 R.push(['Bâtiments',nf.format(S.length)],['Emprise bâtie',nf.format(Math.round(emp))+' m²'],['Surface de plancher estimée','≈ '+nf.format(Math.round(sdp/100)*100)+' m²']);
 for(const k of ZORD){const Q=QSTAT[k];if(!Q)continue;let v=null;try{const A=Q.init();for(const s of S)Q.add(A,s);v=Q.val(A);}catch(e){v=null;}
  if(v==null||(!v&&k!=='pc'))continue;
  R.push([Q.t,Q.yr?String(Math.round(v)):Q.u==='%'?fr1(v)+' %':Q.u===' m'?fr1(v)+' m':nf.format(Math.round(v))]);}
 const per=ZPER.map(()=>0);let nd=0;for(const s of S){const a=AN[s];if(a>1000){nd++;per[ZPER.findIndex(p=>a>=p[0]&&a<p[1])]++;}}
 const dpe=[0,0,0,0,0,0,0];let ne=0;for(const s of S){const d=BD[s];if(d>=1&&d<=7){dpe[d-1]++;ne++;}}
 /* usages : surface de plancher estimée, rangée selon la typologie du bâti de l'Apur */
 const usg=TY_LAB.map(()=>0);let su=0;for(const s of S){const v=SDPm(s);usg[TYP[s]<TY_LAB.length?TYP[s]:0]+=v;su+=v;}
 /* marge sous le plafond du PLU : même classement que le calque, par bâtiment. Quand la carte le sait (flux bp), seuls comptent
    les bâtiments dont la moitié au moins de l'emprise est dans la bande de 18 m le long des voies : derrière, le plafond ne dit pas grand-chose */
 const mg=[0,0,0,0,0];let nm=0;if(HP)for(const s of S){const h=HP[s];if(!h)continue;if(ZBP&&!(ZBP[s]>50))continue;let l=h;if(ZBP&&ZGV){const g=ZGV[s]/10;if(!g)continue;l=ZGF&&ZGF[s]&&h===25?g:Math.min(h,g);}   /* plafond de 25 m : sans effet le long d'un filet, dans la bande (UG.3.2.1) */const m=l-HX[s]/10;mg[m<0?1:m<3?2:m<9?3:4]++;nm++;}
 /* ventes DVF : immeubles avec une mutation, et distribution des prix médians par immeuble (pas la médiane des ventes) */
 let nv=0;for(const s of S)if(DN[s])nv++;
 return {R,per,nd,dpe,ne,usg,su,mg,nm,dvf:{nv,...prixQ(S)}};}
/* quartiles des prix médians par immeuble d'un ensemble de bâtiments (S : liste d'indices, ou null pour toute la carte) */
function prixQ(S){const pv=[];if(S)for(const s of S){if(PM[s])pv.push(PM[s]);}else for(let s=0;s<N;s++)if(PM[s])pv.push(PM[s]);pv.sort((x,y)=>x-y);const qt=q=>pv.length?pv[Math.min(pv.length-1,Math.floor(q*pv.length))]:0;return {np:pv.length,q1:qt(.25),med:qt(.5),q3:qt(.75)};}
/* le périmètre replacé dans ses échelles englobantes : quartier (Paris), arrondissement ou commune, carte entière. L'englobant d'un
   IRIS ou d'un quartier est celui où se trouve la majorité de ses bâtiments. Rend [{lab,genre,np,q1,med,q3,moi}], du plus petit au plus grand. */
let PRIXTOUT=null;
function prixContexte(id,S,nom,genre,d){const L=[{lab:nom,genre,moi:1,...d}],maj=f=>{const C=new Map();let b=-1,n=0;for(const s of S){const v=f(s);if(v==null||v<0)continue;const c=(C.get(v)||0)+1;C.set(v,c);if(c>n){n=c;b=v;}}return b;};
 if(id==='iris'&&BASE.q&&BASE.q.length){const I=zoneIdx({id:'q',z:BASE.q}),j=maj(s=>I[s]);if(j>=0)L.push({lab:String(BASE.q[j].n),genre:'Quartier',...prixQ(zoneMembers('q',j))});}
 if(id!=='a'){const v=maj(s=>ARR[s]||-1);if(v>0){const M=[];for(let s=0;s<N;s++)if(ARR[s]===v)M.push(s);L.push({lab:unitName(v),genre:GPX?'Commune':'Arrondissement',...prixQ(M)});}}
 if(!PRIXTOUT)PRIXTOUT=prixQ(null);L.push({lab:GPX?(H.nom_carte||'Carte entière'):'Paris',genre:GPX?'Carte':'Ville',...PRIXTOUT});
 return L.filter(x=>x.np>=10);}
function prixCtxHtml(L){if(!L||L.length<2)return '';const k=v=>Math.round(v/100)*100,lo=Math.min(...L.map(x=>x.q1))*.94,hi=Math.max(...L.map(x=>x.q3))*1.06,X=v=>Math.max(0,Math.min(100,100*(v-lo)/(hi-lo)));
 const me=L[0],pa=L[1],e=Math.round(100*(k(me.med)/k(pa.med)-1));
 let h='<div class="k zn zpt">'+(e===0?'Au même niveau que':'<b>'+Math.abs(e)+' % '+(e>0?'au-dessus':'en dessous')+'</b> de')+' la médiane '+({Quartier:'du quartier',Arrondissement:'de l\'arrondissement',Commune:'de la commune',Carte:'de la carte'}[pa.genre]?{Quartier:'du quartier',Arrondissement:'de l\'arrondissement',Commune:'de la commune',Carte:'de la carte'}[pa.genre]+' ('+esc(pa.lab)+')':'de '+esc(pa.lab))+'.</div><div class="zpx" role="img" aria-label="Fourchette de prix par échelle">';
 for(const x of L)h+='<div class="zpr'+(x.moi?' moi':'')+'"><span title="'+esc(x.genre+' : '+x.lab)+'">'+esc(x.lab.replace(/^Paris \d+e[r]? · /,''))+'</span><i><u style="left:'+X(x.q1).toFixed(1)+'%;width:'+Math.max(1,X(x.q3)-X(x.q1)).toFixed(1)+'%"></u><b style="left:'+X(x.med).toFixed(1)+'%"></b></i><em>'+nf.format(k(x.med))+'</em></div>';
 return h+'<div class="zpa"><span></span><i><span>'+nf.format(k(lo))+'</span><span>'+nf.format(k(hi))+' €/m²</span></i><em></em></div></div><div class="k zn">Chaque barre va du premier au troisième quartile des prix médians par immeuble (la moitié des immeubles s\'y trouvent) ; le trait marque la médiane, redonnée à droite.</div>';}
function zoneHtml(Z,T){const bar=(n,t,lab,col)=>'<div class="zbar"><span>'+lab+'</span><i><u style="width:'+(t?Math.max(1,Math.round(100*n/t)):0)+'%'+(col?';background:'+col:'')+'"></u></i><em>'+(t?Math.round(100*n/t):0)+' %</em></div>';
 const DC=['#2e9b4f','#58b947','#c5d32c','#f2e31b','#f0b40f','#eb8235','#d7221f'];
 let h=arianeHtml(Z.s0,{z:Z})+'<div class="t">'+esc(Z.nom)+'</div><div class="sb">'+esc(Z.genre)+' · '+nf.format(Z.S.length)+' bâtiment'+(Z.S.length>1?'s':'')+'</div>';
 h+='<div class="zrows">'+T.R.map(r=>'<div><span class="k">'+esc(r[0])+' : </span><b>'+esc(r[1])+'</b></div>').join('')+'</div>';
 if(T.nd)h+='<div class="ffam">Époques de construction</div><div class="k zn">'+nf.format(T.nd)+' bâtiments datés sur '+nf.format(Z.S.length)+'</div>'+ZPER.map((p,i)=>bar(T.per[i],T.nd,p[2])).join('');
 if(T.su>0&&T.usg[0]<T.su)h+='<div class="ffam">Usages</div><div class="k zn">Part de la surface de plancher estimée, selon la typologie du bâti de l\'Apur</div>'+ZUSG.map(i=>T.usg[i]||(i&&i<5)?bar(T.usg[i],T.su,ZTY[i]).replace('class="zbar"','class="zbar zbw"'):'').join('')+'<div class="k zn">Chaque bâtiment compte en entier dans sa catégorie. L\'Apur ne sépare pas les bureaux des autres activités : « tertiaire ou industriel » les réunit, et un bâtiment mixte mêle logement et activité.</div>';
 if(T.nm>=10)h+='<div class="ffam">'+(ZBP&&ZGV?'Marge sous l\'enveloppe du PLU (gabarit sur voie et plafond), bâtiments sur rue':'Marge sous le plafond du PLU'+(ZBP?', bâtiments sur rue':''))+' (indicatif)</div><div class="k zn">'+nf.format(T.nm)+(ZBP?' bâtiments dans la bande de 18 m le long des voies, sur ':' bâtiments avec un plafond renseigné sur ')+nf.format(Z.S.length)+'</div>'+[4,3,2,1].map(i=>bar(T.mg[i],T.nm,i===1&&ZBP&&ZGV?'Dépasse l\'enveloppe':ZMG[i],ZMC[i]).replace('class="zbar"','class="zbar zbw"')).join('')+'<div class="k zn">'+(ZBP&&ZGV?'Sommet de l\'enveloppe moins hauteur maximale du bâtiment. L\'enveloppe est la plus basse de deux limites : le plafond des hauteurs et le sommet du gabarit sur voie (UG.3.2.4). Le long d\'un filet de couleur : verticale de la couleur et couronnement du trait ; ailleurs : 1,25 fois la largeur de la voie (28 m au plus) et un couronnement de 3 à 7 m. La largeur de voie est mesurée au plus court entre îlots, au milieu de la façade ; la surface de nivellement n\'est pas prise en compte. La plupart des immeubles existants dépassent cette enveloppe, plus basse que les règles de leur époque. ':'Plafond des hauteurs moins hauteur maximale du bâtiment. ')+(ZBP?'Sont comptés les bâtiments dont la moitié au moins de l\'emprise est à moins de 18 m d\'une limite de voie (bande de constructibilité principale) ; la voie est l\'espace non cadastré, si bien qu\'un jardin ou une place cadastrés ne comptent pas. ':'')+'Ce n\'est pas un droit à surélever : '+(ZBP&&ZGV?'':'gabarit sur rue, ')+'prospects, protections et structure ne sont pas pris en compte.</div>';
 if(T.ne>=10)h+='<div class="ffam">Étiquettes DPE</div><div class="k zn">'+nf.format(T.ne)+' immeubles avec un DPE</div>'+'ABCDEFG'.split('').map((l,i)=>bar(T.dpe[i],T.ne,'<span class="etq'+(i===0||i===6?' etq-c':'')+'" style="background:'+DC[i]+'">'+l+'</span>',DC[i])).join('');
 if(T.dvf.np>=10)h+='<div class="ffam">Ventes (DVF, 5 dernières années)</div><div class="zrows"><div><span class="k">Prix médian au m² des logements : </span><b>'+nf.format(Math.round(T.dvf.med/100)*100)+' €/m²</b></div><div><span class="k">La moitié des immeubles entre : </span><b>'+nf.format(Math.round(T.dvf.q1/100)*100)+' et '+nf.format(Math.round(T.dvf.q3/100)*100)+' €/m²</b></div><div><span class="k">Immeubles avec au moins une mutation : </span><b>'+nf.format(T.dvf.nv)+' ('+Math.round(100*T.dvf.nv/Z.S.length)+' %)</b></div></div>'+prixCtxHtml(Z.ctx)+'<div class="k zn">Médiane des prix médians par immeuble, sur '+nf.format(T.dvf.np)+' immeubles où un logement s\'est vendu à un prix exploitable ; ce n\'est pas la médiane des ventes elles-mêmes (un immeuble de cent ventes pèse autant qu\'un immeuble d\'une seule). Arrondi à 100 €. Une vente à cheval sur plusieurs immeubles compte dans chacun.</div>';
 h+='<div class="pdfrow"><button id="zcsv" type="button" class="pdfb">Exporter la synthèse (CSV)</button></div>';
 h+='<div class="k pgn">Synthèse calculée dans le navigateur sur les bâtiments dont le centre tombe dans le périmètre. Les valeurs absentes (trop peu de données) ne sont pas affichées. Cliquez un bâtiment sur la carte pour revenir à sa fiche.</div>';
 return h;}
async function showZone(id,i,s0){if(!BASE)return;const z=(id==='a'?BASE.a:id==='q'?BASE.q:BASE.iris||[])[i];if(!z)return;
 const S=zoneMembers(id,i),genre=id==='a'?(GPX?'Commune':'Arrondissement'):id==='q'?'Quartier administratif':'IRIS (Insee)';
 const nom=id==='a'?unitName(GPX?UNITES.indexOf(z.n)+1:+z.n):String(z.n);
 CTOK++;PTOK++;ZFICHE={id,i,s0,z,S,nom,genre};CARDM='z';sel=-1;hov=-1;cardFor=-2;
 ZFICHE.T=zoneStats(S);ZFICHE.ctx=ZFICHE.T.dvf.np>=10?prixContexte(id,S,nom,genre,ZFICHE.T.dvf):null;
 card.hidden=false;card.classList.remove('big');card.classList.add('pin');document.body.classList.toggle('cardv',!isMob());if(isMob()){document.body.classList.add('cardon');card.scrollTop=0;}
 cb.innerHTML=zoneHtml(ZFICHE,ZFICHE.T);
 let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const r of z.rings)for(const p of r){a=Math.min(a,p[0]);b=Math.min(b,p[1]);c=Math.max(c,p[0]);d=Math.max(d,p[1]);}
 /* cadrage : sur ordinateur le périmètre tient entre le panneau et la fiche ; sur téléphone au-dessus du volet */
 const m=isMob(),k=Math.max(fitK*.5,Math.min((m?W*.85:Math.max(220,W-680))/((c-a)||1),Hh*(m?.4:.8)/((d-b)||1),8));draw();flyView(k,(a+c)/2,(b+d)/2-(m?Hh*.22/k:0),700);}
function zoneClose(){if(!ZFICHE)return;ZFICHE=null;if(CARDM==='z')CARDM='';}
function drawZoneSel(){if(!ZFICHE)return;const k=view.k,X=x=>(x-view.cx)*k+W/2,Y=y=>Hh/2-(y-view.cy)*k;
 lx.save();lx.setTransform(dpr,0,0,dpr,0,0);lx.lineJoin='round';lx.fillStyle='rgba(255,255,255,.05)';lx.beginPath();
 for(const r of ZFICHE.z.rings){r.forEach((p,j)=>j?lx.lineTo(X(p[0]),Y(p[1])):lx.moveTo(X(p[0]),Y(p[1])));lx.closePath();}
 /* même trait que la parcelle sélectionnée : blanc en pointillé sur un liseré sombre */
 lx.fill('evenodd');lx.strokeStyle='rgba(15,26,36,.9)';lx.lineWidth=5;lx.stroke();lx.strokeStyle='#fff';lx.lineWidth=2.2;lx.setLineDash([7,4]);lx.stroke();lx.restore();}
function zoneCsv(){const Z=ZFICHE;if(!Z)return;const q=v=>'"'+String(v).replace(/"/g,'""')+'"',L=[['Périmètre',Z.genre+' : '+Z.nom],...Z.T.R];
 ZPER.forEach((p,i)=>L.push(['Bâtiments construits '+p[2],Z.T.per[i]]));if(Z.T.su>0&&Z.T.usg[0]<Z.T.su)ZUSG.forEach(i=>L.push(['Surface de plancher estimée, typologie Apur : '+TY_LAB[i].toLowerCase()+' (m²)',Math.round(Z.T.usg[i]/100)*100]));if(Z.T.nm>=10)[4,3,2,1].forEach(i=>L.push(['Bâtiments'+(ZBP?' sur rue (bande de 18 m)':'')+', marge sous '+(ZBP&&ZGV?'l\'enveloppe du PLU (gabarit sur voie et plafond)':'le plafond du PLU')+' : '+(i===1&&ZBP&&ZGV?'dépasse l\'enveloppe':ZMG[i].toLowerCase()),Z.T.mg[i]]));if(Z.T.ne>=10)'ABCDEFG'.split('').forEach((l,i)=>L.push(['Immeubles DPE '+l,Z.T.dpe[i]]));if(Z.T.dvf.np>=10)L.push(['DVF, 5 ans : prix médian au m² des logements, médiane des médianes par immeuble (€/m²)',Z.T.dvf.med],['DVF : premier quartile des médianes par immeuble (€/m²)',Z.T.dvf.q1],['DVF : troisième quartile des médianes par immeuble (€/m²)',Z.T.dvf.q3],['DVF : immeubles avec un prix au m²',Z.T.dvf.np],['DVF : immeubles avec au moins une mutation',Z.T.dvf.nv]);if(Z.ctx)for(const x of Z.ctx.slice(1))L.push(['DVF, pour comparaison, '+x.genre.toLowerCase()+' '+x.lab+' : premier quartile, médiane, troisième quartile (€/m²)',x.q1+' ; '+x.med+' ; '+x.q3]);
 L.push(['Source','Paris-graphie, Bouchaud Architectes, données ouvertes ; '+location.origin+location.pathname]);
 const u=URL.createObjectURL(new Blob(['﻿'+L.map(r=>r.map(q).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');
 a.href=u;a.download='paris-graphie-synthese-'+(Z.nom.normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[^\w]+/g,'-').replace(/^-|-$/g,'').toLowerCase()||'perimetre')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);}
document.addEventListener('click',e=>{const t=e.target.closest&&e.target.closest('a.ariz,a.arib,a.arid,#zcsv');if(!t)return;
 if(t.id==='zcsv'){zoneCsv();return;}e.preventDefault();const s=+t.dataset.s;
 if(t.classList.contains('arid')){zoneClose();sel=s;showCard(s,true,{bld:true});draw();return;}
 if(t.classList.contains('arib')){zoneClose();sel=s;showCard(s,true);draw();return;}
 const [id,i]=t.dataset.z.split(':');showZone(id,+i,s);});
addEventListener('keydown',e=>{if(e.key==='Escape'&&ZFICHE){zoneClose();showCard(-1);draw();}});
