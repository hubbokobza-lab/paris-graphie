/* ---------- contexte de l'immeuble : marché locatif, valeur, fiscalité, énergie réelle, sols, bruit, revenus, projets, solaire, signaux ----------
   Flux écrits par pipeline/step_marche.py et pipeline/step_contexte.py ; absents (null) tant que la carte n'a pas été recalculée.
   Rien de tout cela n'est mesuré dans l'immeuble : ce sont des données d'adresse, de quartier, de commune ou de carreau, et des estimations
   dites comme telles. Les règles d'urbanisme ne passent pas par ici. */
const LZ=S.lz||null,EMW=S.e_mwh||null,RQN=S.rq||null,RGA=S.rga||null,BRR=S.br_r||null,BRF=S.br_f||null,FNV=S.f_nv||null,FIND=S.f_ind||null,FPV=S.f_pv||null,FLS=S.f_ls||null,FPR=S.f_pr||null,FEST=S.f_est||null,
 PJN=S.pj||null,GSM=S.gs_m||null,GSB=S.gs_b||null,GST=S.gs_t||null,BON=S.bo_n||null;
let MKT=null;const MKTP=getJson('marche.json').then(j=>{MKT=j;}).catch(()=>{});
const fr2=v=>v==null?'—':(Math.round(v*100)/100).toString().replace('.',',');
const fdj=d=>d?d.slice(8,10)+'/'+d.slice(5,7)+'/'+d.slice(0,4):'';
const inseeOf=s=>{const a=S.arr[s];return a?(H.insee?H.insee[a-1]:'751'+String(a).padStart(2,'0')):null;};
const mktCom=s=>(MKT&&MKT.com&&MKT.com[inseeOf(s)])||null;
/* loyer de référence de l'encadrement : unité (quartier ou commune) du bâtiment, grille du type de logement, ligne de son époque de construction */
function loyRef(s){if(!MKT||!MKT.enc||!LZ||!LZ[s])return null;const u=MKT.enc.u[LZ[s]-1];if(!u)return null;
 const ty=u.g.tous?'tous':(S.ty&&S.ty[s]===4&&u.g.maison?'maison':'appartement'),G=u.g[ty]||Object.values(u.g)[0],an=S.an_const[s];
 return {u,t:MKT.enc.t[u.t],ty,G,e:an>1000?(G.find(x=>x[1]&&an<=x[1])||G[G.length-1]):null};}
/* valeur estimée des logements d'un immeuble d'habitation : surface de plancher estimée × prix médian au m² des ventes de l'immeuble (DVF),
   ou à défaut médiane des prix médians par immeuble de l'arrondissement ou de la commune (dix immeubles au moins). Ordre de grandeur. */
const PMZ={};
function pmZone(a){if(PMZ[a]===undefined){const v=[];for(let s=0;s<N;s++)if(S.arr[s]===a&&S.pm2[s])v.push(S.pm2[s]);v.sort((x,y)=>x-y);PMZ[a]=v.length>=10?v[v.length>>1]:0;}return PMZ[a];}
function valEst(s){const t=S.ty?S.ty[s]:0;if((t!==1&&t!==4)||!S.pm2)return null;const sp=SPL(s);if(!sp)return null;const own=S.pm2[s],pm=own||pmZone(S.arr[s]);if(!pm)return null;
 const ar=v=>v>=1e6?Math.round(v/1e5)*1e5:Math.round(v/1e4)*1e4;return {pm,own:!!own,lo:ar(sp*.6*pm),hi:ar(sp*.8*pm)};}
const mEur=v=>v>=1e6?fr2(Math.round(v/1e5)/10)+' M€':nf.format(Math.round(v/1e3))+' k€';
/* rendement locatif brut indicatif : loyer d'annonce estimé de la commune (charges comprises) × 12, rapporté au prix médian au m² */
function rdtBrut(s){const c=mktCom(s),V=valEst(s);if(!c||!c.l||!c.l.a||!V)return null;return 100*12*c.l.a[0]/V.pm;}
const TSB_C=['','1re','2e','3e'];
const E_FIL={E:'Électricité',G:'Gaz naturel',C:'Réseau de chaleur ou de froid'},E_SEC={R:'résidentiel',T:'tertiaire',I:'industrie',A:'agriculture',X:'secteur non affecté'};
const R_TYP={c:'Ancien site industriel ou de service (inventaire historique CASIAS)',s:'Secteur d\'information sur les sols',i:'Site pollué ou potentiellement pollué suivi par l\'État',p:'Installation classée'};
const ARG_LAB=['','faible','moyenne','forte'];
const dbTxt=v=>v>=75?'75 dB(A) et plus':v+' à '+(v+5)+' dB(A)';
const nvie=s=>FNV&&FNV[s]?FNV[s]*10:0;
/* tertiaire de 1 000 m² et plus : obligation de réduction des consommations (dispositif Éco Énergie Tertiaire), à vérifier par site */
const tertiaireProb=s=>S.ty&&S.ty[s]===3&&SDPm(s)>=1000;

/* lignes ajoutées au tableau d'un bâtiment (analyse d'adresses, export, comparaison, API) : valeurs chiffrées, libellés stables */
function ctxRow(r,s){const c=mktCom(s),L=loyRef(s);
 if(L&&L.e&&L.e[2][1]){r['Loyer de référence, 2 pièces non meublé (€/m²)']=fr2(L.e[2][1][0]);r['Loyer de référence majoré, 2 pièces non meublé (€/m²)']=fr2(L.e[2][1][1]);}
 if(c){if(c.l&&c.l.a)r['Loyer d\'annonce estimé de la commune ou de l\'arrondissement, appartements (€/m², charges comprises)']=fr2(c.l.a[0]);
  if(c.tf)r['Taxe foncière, taux global (%)']=fr2(c.tf[0]);
  if(c.ta)r['Taxe d\'aménagement, part communale (%)']=fr2(c.ta[0])+(c.ta[1].length?' ; secteurs à '+c.ta[1].map(fr2).join(', ')+' %':'');
  if(c.tsb)r['Taxe sur les bureaux, circonscription']=c.tsb===3?'3e ou 4e':TSB_C[c.tsb];}
 const V=valEst(s);if(V){r['Valeur estimée des logements (€)']=V.lo+' à '+V.hi;const d=rdtBrut(s);if(d)r['Rendement locatif brut indicatif (%)']=fr2(Math.round(d*10)/10);}
 if(EMW&&EMW[s])r['Consommation d\'énergie à l\'adresse (MWh par an)']=EMW[s];
 if(tertiaireProb(s))r['Éco Énergie Tertiaire']='surface tertiaire estimée de 1 000 m² ou plus : obligation probable, à vérifier';
 if(GSM&&GSM[s]){r['Ensoleillement moyen des toitures (kWh/m² par an)']=GSM[s];r['Toiture recevant plus de 900 kWh/m² par an (m²)']=GSB[s];}
 if(RQN&&RQN[s])r['Sols pollués, anciens sites industriels et installations classées à proximité (nombre)']=RQN[s];
 if(RGA&&RGA[s])r['Retrait-gonflement des argiles']='exposition '+ARG_LAB[RGA[s]];
 if(BRR&&BRR[s])r['Bruit routier, niveau Lden']=dbTxt(BRR[s]);
 if(BRF&&BRF[s])r['Bruit ferroviaire, niveau Lden']=dbTxt(BRF[s]);
 if(nvie(s)){r['Niveau de vie moyen du carreau de 200 m (€ par personne et par an)']=Math.round(nvie(s)/100)*100;r['Habitants du carreau de 200 m']=FIND[s];r['Ménages pauvres du carreau (%)']=FPV[s]-1;r['Ménages propriétaires du carreau (%)']=FPR[s]-1;}
 if(PJN&&PJN[s])r['Projets de transport ou d\'aménagement à proximité (nombre)']=PJN[s];
 if(BON&&BON[s])r['Propriétaires visés par une procédure collective ou une conciliation (BODACC, 24 mois)']=BON[s];
 return r;}

/* sections ajoutées à la fiche (fenêtre et PDF). o : les fabriques de cardModel {row, it, sub, sec, lk}, D : fichier de détail de l'arrondissement ou de la commune */
function ctxSections(s,D,o){const {row,it,sub,sec}=o,k=x=>'<div class="k" style="margin-top:4px">'+x+'</div>',dmh=x=>'<div class="dm">'+x+'</div>';
 // ---- marché locatif, valeur, fiscalité
 {let h='',items=[];const c=mktCom(s),L=loyRef(s);
  if(L){const t=L.t,per='du '+fdj(t.deb)+' au '+fdj(t.fin),E=L.e?[L.e]:L.G;
   h+=sub('Encadrement des loyers : '+esc(L.u.n)+', '+esc(L.u.z.replace(/ \(.*$/,'')));
   for(const e of E){h+='<div class="dm"><b>Construction '+esc(e[0])+'</b>'+(L.ty!=='tous'?' <span class="k">('+L.ty+')</span>':'')+'</div><table class="tctx"><tr><th></th><th>1 p.</th><th>2 p.</th><th>3 p.</th><th>4 p. et +</th></tr>'
     +[['Non meublé',e[2]],['Meublé',e[3]]].map(([n,G])=>'<tr><th>'+n+'</th>'+G.map(v=>'<td>'+(v?'<b>'+fr2(v[0])+'</b><span class="k"> maj. '+fr2(v[1])+'</span>':'—')+'</td>').join('')+'</tr>').join('')+'</table>';
    for(const [n,G] of [['non meublé',e[2]],['meublé',e[3]]])items.push(it('Loyer de référence, '+n+', construction '+e[0]+(L.ty!=='tous'?' ('+L.ty+')':'')+' : '+G.map((v,i)=>(i+1)+(i===3?' pièces et plus ':' p. ')+(v?fr2(v[0])+' €/m² (majoré '+fr2(v[1])+', minoré '+fr2(v[2])+')':'—')).join(' ; '),'loy',t.u));}
   h+=k('Loyers de référence en € par m² de surface habitable et par mois, hors charges, '+per+' (arrêté du '+fdj(t.arr)+') ; « maj. » : loyer de référence majoré, plafond du loyer hors complément.'+(L.e?'':' Époque de construction de l\'immeuble inconnue : toutes les époques sont données.')+' <a href="'+esc(t.u)+'" target="_blank" rel="noopener">Arrêté</a>');}
  if(c&&c.l&&c.l.a){const a=c.l.a,d=c.l,an=MKT.cl?MKT.cl.an:'';
   const ou=GPX?'la commune':'l\'arrondissement',t='Loyer d\'annonce estimé dans '+ou+' ('+an+') : appartements '+fr2(a[0])+' €/m² charges comprises (intervalle '+fr2(a[1])+' à '+fr2(a[2])+')'+(d.a12?' ; 1 et 2 pièces '+fr2(d.a12[0]):'')+(d.a3?' ; 3 pièces et plus '+fr2(d.a3[0]):'')+(d.m?' ; maisons '+fr2(d.m[0]):'')+(a[3]?'':' ; estimé sur un ensemble de communes voisines');
   h+=sub('Loyers d\'annonce')+dmh(esc(t)+'.')+k('Estimation du ministère chargé du logement à partir des annonces (ANIL), à l\'échelle de la commune ou de l\'arrondissement : ce n\'est pas le loyer de cet immeuble.');items.push(it(t,'cl'));}
  const V=valEst(s);
  if(V){const d=rdtBrut(s),t='Valeur estimée des logements : '+mEur(V.lo)+' à '+mEur(V.hi)+' (surface de plancher estimée × '+nf.format(Math.round(V.pm/100)*100)+' €/m², '+(V.own?'prix médian des ventes de logements de l\'immeuble':'médiane des prix par immeuble de '+(GPX?'la commune':'l\'arrondissement')+', faute de vente dans l\'immeuble')+')';
   h+=sub('Valeur et rendement (estimations)')+dmh(esc(t)+'.')+(d?dmh('Rendement locatif brut indicatif : '+fr2(Math.round(d*10)/10)+' % (loyer d\'annonce de '+(GPX?'la commune':'l\'arrondissement')+' × 12, rapporté à ce prix au m²).'):'')
    +k('Ordres de grandeur pour un immeuble d\'habitation entier, sans tenir compte de l\'état, de l\'occupation, des charges ni des commerces. Ce n\'est ni une expertise ni un conseil d\'investissement.');
   items.push(it(t,'dvf'));if(d)items.push(it('Rendement locatif brut indicatif : '+fr2(Math.round(d*10)/10)+' % (loyer d\'annonce de la commune ou de l\'arrondissement, charges comprises, × 12, rapporté au prix médian au m² ; avant charges, vacance, travaux et impôts)','cl'));}
  if(c&&(c.tf||c.ta||c.tsb)){h+=sub('Fiscalité locale');
   if(c.tf){const t='Taxe foncière sur les propriétés bâties : taux global '+fr2(c.tf[0])+' % en '+MKT.tf.an+(c.tf[1]?' ; taxe d\'enlèvement des ordures ménagères '+fr2(c.tf[1])+' %':'');h+=dmh(esc(t)+'.');items.push(it(t+' (taux appliqués à la base d\'imposition, soit la moitié de la valeur locative cadastrale)','fisc'));}
   if(c.ta){const sp=MKT.ta&&MKT.ta[inseeOf(s).slice(0,2)]||{},t='Taxe d\'aménagement : part communale '+fr2(c.ta[0])+' %'+(c.ta[1].length?' (secteurs de la commune à '+c.ta[1].map(fr2).join(', ')+' % : vérifier la parcelle)':'')+(sp.d!=null?' ; part départementale '+fr2(sp.d)+' %':'')+(sp.r!=null?' ; part régionale '+fr2(sp.r)+' %':'');
    h+=dmh(esc(t)+'.');items.push(it(t+' (délibérations en vigueur publiées par la DGFiP)','fisc','https://data.economie.gouv.fr/explore/dataset/delta_deliberation_tam_17_01_23/'));}
   if(c.tsb){const T_=MKT.tsb,i=c.tsb-1,tar=Object.entries(T_.tarifs).map(([n,v])=>n.toLowerCase()+' '+fr2(v[i])+' €/m²').join(' ; ');
    const t='Taxe annuelle sur les bureaux en Île-de-France ('+T_.an+') : '+TSB_C[c.tsb]+' circonscription ; '+tar+(c.tsb===3?'. Si la commune est éligible à la fois à la dotation de solidarité urbaine et au fonds de solidarité de la région, elle relève de la 4e circonscription (bureaux '+fr2(T_.tarifs.Bureaux[3])+' €/m²) : vérifier au BOFiP':'');
    h+=dmh(esc(t)+'.');items.push(it(t,'tsb'));}}
  sec('mar','Marché locatif, valeur et fiscalité',h,items);}
 // ---- consommations réelles d'énergie, obligation tertiaire, gisement solaire
 {let h='',items=[];const E=D&&D.e&&D.e[s];
  if(E&&E.length){const an=E[0][6]||H.an_e||'',tot=EMW&&EMW[s],sp=SDPm(s);
   h+=sub('Consommations à l\'adresse'+(an?' en '+an:''));
   if(tot){const t='Total publié à l\'adresse : '+nf.format(tot)+' MWh'+(sp>0&&tot*1000/sp<2000?', soit environ '+nf.format(Math.round(tot*1000/sp/5)*5)+' kWh par m² de surface de plancher estimée':'');h+=dmh('<b>'+esc(t)+'</b>');items.push(it(t,'ener'));}
   for(const e of E){const t=E_FIL[e[0]]+', '+(E_SEC[e[1]]||e[1])+(e[4]?' ('+e[4].toLowerCase()+')':'')+' : '+(e[2]<0?'raccordé, consommation sous secret statistique':nf.format(e[2])+' MWh'+(e[3]?', '+e[3]+' point'+(e[3]>1?'s':'')+' de livraison':''))+(e[5]?' ; '+e[5]:'');
    h+=dmh(esc(t));items.push(it(t,'ener'));}
   h+=k('Consommations publiées par adresse par les gestionnaires de réseaux (SDES). Les logements ne sont publiés qu\'à partir de 10 points de livraison à l\'adresse ; une adresse peut desservir plusieurs bâtiments, et un bâtiment plusieurs adresses.');}
  if(tertiaireProb(s)){const t='Éco Énergie Tertiaire : surface tertiaire estimée de 1 000 m² ou plus, immeuble probablement soumis à l\'obligation de réduction des consommations (−40 % en 2030). À vérifier : l\'obligation s\'apprécie par site et par usage';
   h+=sub('Obligation tertiaire')+dmh(esc(t)+'.');items.push(it(t,'','https://operat.ademe.fr/'));}
  if(GSM&&GSM[s]){const t='Gisement solaire des toitures : '+nf.format(GSM[s])+' kWh/m² par an en moyenne ; '+nf.format(GSB[s])+' m² sur '+nf.format(GST[s])+' reçoivent plus de 900 kWh/m² par an';
   h+=sub('Solaire')+dmh(esc(t)+'.')+k('Irradiation brute calculée par l\'Apur, ombres portées comprises : un potentiel, pas une production. Les protections patrimoniales et les règles du PLU peuvent interdire les panneaux.');items.push(it(t,'gsol'));}
  sec('conso','Énergie consommée et solaire',h,items);}
 // ---- sols, installations classées, argiles, bruit
 {let h='',items=[];const R=D&&D.r&&D.r[s];
  if(R&&R.length){h+=sub('Sols et installations classées à proximité ('+R.length+')');
   for(const r of R){const t=(r[0]==='p'||/^Ancien site/.test(r[1])?'':R_TYP[r[0]]+' : ')+(r[0]==='c'&&/^Ancien site/.test(r[1])?R_TYP.c:r[1])+(r[3]>0?', à '+r[3]+' m':', sur l\'emprise');h+='<div class="dm">'+esc(t)+(r[2]?' · <a href="'+esc(r[2])+'" target="_blank" rel="noopener">fiche</a>':'')+'</div>';items.push(it(t,'geor',r[2]||''));}
   h+=k('L\'inventaire CASIAS recense d\'anciennes activités : il ne dit pas que le sol est pollué. Un secteur d\'information sur les sols impose une étude de sols avant un projet de construction.');}
  if(RGA&&RGA[s]){const t='Retrait-gonflement des argiles : exposition '+ARG_LAB[RGA[s]]+(RGA[s]>=2?' (étude géotechnique obligatoire à la vente d\'un terrain constructible et avant de construire une maison)':'');h+=sub('Argiles')+dmh(esc(t)+'.');items.push(it(t,'geor','https://www.georisques.gouv.fr/risques/retrait-gonflement-des-argiles'));}
  if((BRR&&BRR[s])||(BRF&&BRF[s])){h+=sub('Bruit des grandes infrastructures');
   for(const [v,n] of [[BRR&&BRR[s],'Bruit routier'],[BRF&&BRF[s],'Bruit ferroviaire']])if(v){const t=n+' : niveau Lden de '+dbTxt(v)+' au droit du bâtiment';h+=dmh(esc(t)+'.');items.push(it(t,'bruit'));}
   h+=k('Cartes de bruit stratégiques de l\'État (2022), limitées aux routes de plus de 3 millions de véhicules par an et aux voies ferrées de plus de 30 000 trains par an : une rue ordinaire bruyante n\'y figure pas. Lden : niveau moyen sur 24 heures, soirée et nuit pénalisées. Niveau calculé en façade, à 4 m du sol.');}
  sec('env','Sols, installations classées et bruit',h,items,(R?R.length:0));}
 // ---- population et revenus (carreau de 200 m)
 if(nvie(s)){const an=H.an_f||'',est=FEST&&FEST[s]===2;
  const L=[['Niveau de vie moyen',nf.format(Math.round(nvie(s)/100)*100)+' € par personne et par an'],['Habitants',nf.format(FIND[s])],['Ménages pauvres',(FPV[s]-1)+' %'],['Ménages propriétaires',(FPR[s]-1)+' %'],['Logements sociaux',(FLS[s]-1)+' pour 100 ménages']];
  const h=L.map(([a,b])=>row(a,b)).join('')+k('Carreau de 200 m de côté où se trouve l\'immeuble (Insee, Filosofi '+an+') : c\'est le voisinage, pas l\'immeuble.'+(est?' Moins de 11 ménages dans ce carreau : valeurs imputées par l\'Insee.':''));
  sec('ctx','Population et revenus du voisinage',h,L.map(([a,b])=>it(a+' du carreau de 200 m : '+b+(est?' (valeur imputée par l\'Insee)':''),'filo')));}
 // ---- projets à proximité
 {const P=D&&D.pj&&D.pj[s];if(P&&P.length){let h='';const items=[];
   for(const p of P){const t=(p[0]==='o'?'Opération d\'aménagement':'Arrêt en projet')+' : '+p[1]+(p[2]>0?', à '+nf.format(p[2])+' m':', périmètre incluant l\'immeuble');h+=dmh(esc(t));items.push(it(t,p[0]==='o'?'ops':'proj'));}
   h+=k('Opérations à l\'étude ou en cours recensées par l\'Apur (jusqu\'à 150 m) et arrêts de métro, de train ou de tramway en projet (Île-de-France Mobilités, jusqu\'à 800 m à vol d\'oiseau). Les dates sont celles annoncées par les porteurs de projet.');
   sec('prj','Projets à proximité',h,items,P.length);}}
 // ---- signaux sur les propriétaires
 {const B=D&&D.bo&&D.bo[s];if(B&&B.length){let h='';const items=[];
   for(const b of B){const t=b[1]+' (SIREN '+b[2]+') : '+b[3].toLowerCase()+(b[4]?', '+b[4].toLowerCase():'')+', annonce du '+fdj(b[0]);h+='<div class="dm">'+esc(t)+(b[5]?' · <a href="'+esc(b[5])+'" target="_blank" rel="noopener">annonce</a>':'')+'</div>';items.push(it(t,'bodacc',b[5]||''));}
   h+=k('Annonces des 24 derniers mois au Bulletin officiel des annonces civiles et commerciales visant une personne morale propriétaire de locaux dans l\'immeuble. Une procédure ne signifie pas que l\'immeuble est à vendre.');
   sec('sig','Signaux sur les propriétaires (BODACC)',h,items,B.length);}}
}

/* ---------- colonne de gauche : critères et calques du contexte, rangés dans leur rubrique ----------
   Un critère ou un calque n'apparaît que si la carte porte ses données (flux présent). mk : dépend de marche.json, recalculé à son arrivée. */
const CTXGP=!!H.carte&&H.carte!=='75';   /* GPX n'existe pas encore quand la liste des critères se construit (03-criteres.js) */
function ctxCrit(g){const G0='#3a4652',L=[],OR=['#fef0d9','#fdcc8a','#fc8d59','#e34a33','#b30000'],k5=(v,T)=>{let i=0;while(i<T.length&&v>=T[i])i++;return i;};
 if(g==='Énergie et carbone'){
  if(EMW)L.push({id:'conso',g,name:'Consommation réelle d\'énergie à l\'adresse (électricité, gaz, chaleur)',lab:['Non publiée','Moins de 50 MWh par an','50 à 200 MWh','200 à 500 MWh','500 à 2 000 MWh','2 000 MWh et plus'],col:[G0,'#ffffcc','#fed976','#fd8d3c','#e31a1c','#800026'],cls:s=>EMW[s]?1+k5(EMW[s],[50,200,500,2000]):0});
  L.push({id:'ter',g,name:'Éco Énergie Tertiaire : obligation probable',lab:['Hors champ ou moins de 1 000 m²','Surface tertiaire estimée de 1 000 m² ou plus (à vérifier)'],col:[G0,'#f46d43'],cls:s=>tertiaireProb(s)?1:0});
  if(GSM)L.push({id:'gsol',g,name:'Gisement solaire des toitures (Apur)',lab:['Non calculé','Moins de 700 kWh/m² par an','700 à 900','900 à 1 000','1 000 à 1 100','1 100 et plus'],col:[G0,'#4575b4','#abd9e9','#fee090','#fdae61','#d73027'],cls:s=>GSM[s]?1+k5(GSM[s],[700,900,1000,1100]):0});}
 if(g==='Risques et nuisances'){
  if(RQN)L.push({id:'rq',g,name:'Sols pollués, anciens sites industriels et installations classées à proximité',lab:['Aucun recensé','1','2 à 3','4 à 9','10 et plus'],col:[G0,'#fee08b','#fdae61','#f46d43','#a50026'],cls:s=>{const n=RQN[s];return !n?0:n===1?1:n<=3?2:n<=9?3:4;}});
  if(RGA&&CTXGP)L.push({id:'rga',g,name:'Retrait-gonflement des argiles',lab:['Hors zone d\'exposition','Exposition faible','Exposition moyenne','Exposition forte'],col:[G0,'#fff3b0','#e09f3e','#9e2a2b'],cls:s=>Math.min(3,RGA[s])});
  if(BRR)L.push({id:'bru',g,name:'Bruit des grandes routes et voies ferrées (Lden)',lab:['Hors carte de bruit','55 à 60 dB(A)','60 à 65 dB(A)','65 à 70 dB(A)','70 à 75 dB(A)','75 dB(A) et plus'],col:[G0,'#fdd49e','#fdbb84','#fc8d59','#e34a33','#7f0000'],cls:s=>{const v=Math.max(BRR[s],BRF?BRF[s]:0);return v>=55?Math.min(5,1+Math.floor((v-55)/5)):0;}});}
 if(g==='Propriété'&&BON)L.push({id:'bo',g,name:'Propriétaire visé par une procédure collective (BODACC, 24 mois)',lab:['Aucune annonce','1 annonce','2 annonces et plus'],col:[G0,'#fdae61','#d7191c'],cls:s=>Math.min(2,BON[s])});
 if(g==='Projets à venir'&&PJN)L.push({id:'pj',g,name:'Projets de transport ou d\'aménagement à proximité',lab:['Aucun','1','2','3 et plus'],col:[G0,'#a6dba0','#5aae61','#1b7837'],cls:s=>Math.min(3,PJN[s])});
 if(g==='Voisinage (Insee)'&&FNV){
  L.push({id:'nvie',g,name:'Niveau de vie moyen du voisinage (carreau de 200 m)',lab:['Non renseigné','Moins de 18 000 € par an','18 000 à 22 000 €','22 000 à 27 000 €','27 000 à 35 000 €','35 000 € et plus'],col:[G0,'#d7191c','#fdae61','#ffffbf','#abd9e9','#2c7bb6'],cls:s=>nvie(s)?1+k5(nvie(s),[18000,22000,27000,35000]):0});
  L.push({id:'fpv',g,name:'Ménages pauvres du voisinage (carreau de 200 m)',lab:['Non renseigné','Moins de 5 %','5 à 10 %','10 à 20 %','20 à 30 %','30 % et plus'],col:[G0,'#ffffcc','#fed976','#fd8d3c','#e31a1c','#800026'],cls:s=>FPV[s]?1+k5(FPV[s]-1,[5,10,20,30]):0});}
 if(g==='Marché locatif et fiscalité'&&LZ){
  if(!CTXGP||(H.ov||[]).includes('enc'))L.push({id:'lref',g,mk:1,name:'Encadrement des loyers : loyer de référence (2 pièces non meublé)',lab:['Hors encadrement ou époque de construction inconnue','Moins de 20 €/m²','20 à 23 €','23 à 26 €','26 à 29 €','29 € et plus'],col:[G0,...OR],cls:s=>{const r=loyRef(s);return r&&r.e&&r.e[2][1]?1+k5(r.e[2][1][0],[20,23,26,29]):0;}});
  L.push({id:'lann',g,mk:1,name:'Loyer d\'annonce estimé de la commune (appartements)',lab:['Non estimé','Moins de 18 €/m²','18 à 22 €','22 à 26 €','26 à 30 €','30 € et plus'],col:[G0,...OR],cls:s=>{const c=mktCom(s);return c&&c.l&&c.l.a?1+k5(c.l.a[0],[18,22,26,30]):0;}});
  L.push({id:'vest',g,mk:1,name:'Rendement locatif brut indicatif (immeubles d\'habitation)',lab:['Non calculable','Moins de 3 %','3 à 4 %','4 à 5 %','5 à 6 %','6 % et plus'],col:[G0,'#d7191c','#fdae61','#ffffbf','#a6d96a','#1a9641'],cls:s=>{const d=rdtBrut(s);return d?1+k5(d,[3,4,5,6]):0;}});}
 return L.map(c=>({...c,cx:1}));}   /* cx : valeur chiffrée donnée par ctxRow, la classe n'est pas répétée dans les tableaux */
function ctxOvl(){const OR=['#fef0d9','#fdcc8a','#fc8d59','#e34a33','#b30000'],MO=['#2563eb','#e11d48','#22c55e','#9a9aa8'],ML=['Métro','Train et RER','Tramway','Bus et autres'];
 const G=[
 {g:'Loyers et fiscalité',items:[
  {id:'enc',need:'lz',n:'Encadrement des loyers : loyer de référence par quartier',k:'poly',a:.4,cols:OR,lab:['Moins de 20 €/m² (2 pièces non meublé d\'avant 1946)','20 à 23 €','23 à 26 €','26 à 29 €','29 € et plus']},
  {id:'loyc',need:'lz',n:'Loyers d\'annonce estimés par commune (carte des loyers)',k:'poly',a:.4,cols:OR,lab:['Moins de 18 €/m² charges comprises','18 à 22 €','22 à 26 €','26 à 30 €','30 € et plus']},
  {id:'txf',need:'lz',gp:1,n:'Taxe foncière : taux global par commune',k:'poly',a:.4,cols:['#f2f0f7','#cbc9e2','#9e9ac8','#756bb1','#54278f'],lab:['Moins de 20 %','20 à 25 %','25 à 30 %','30 à 35 %','35 % et plus']}]},
 {g:'Sols, installations classées et bruit',items:[
  {id:'casias',need:'rq',n:'Anciens sites industriels et activités de service (CASIAS)',k:'pt',cols:['#b08968'],lab:['Ancien site recensé (l\'inventaire ne dit pas que le sol est pollué)'],r:3,minK:.3},
  {id:'ssp',need:'rq',n:'Sols pollués : secteurs d\'information et sites suivis par l\'État',k:'poly',a:.45,cols:['#e63946','#f4a261'],lab:['Secteur d\'information sur les sols (SIS)','Site pollué ou potentiellement pollué suivi par l\'État']},
  {id:'icpe',need:'rq',n:'Installations classées (autorisation, enregistrement, Seveso)',k:'pt',cols:['#d62828','#f77f00','#7b2cbf'],lab:['Régime d\'autorisation','Régime d\'enregistrement','Site Seveso'],r:4},
  {id:'arg',need:'rga',gp:1,n:'Retrait-gonflement des argiles',k:'poly',a:.35,cols:['#fff3b0','#e09f3e','#9e2a2b'],lab:['Exposition faible','Exposition moyenne','Exposition forte']},
  {id:'brr',need:'br_r',n:'Bruit des grandes routes (Lden, carte de l\'État 2022)',k:'poly',a:.4,cols:['#fdd49e','#fdbb84','#fc8d59','#e34a33','#7f0000'],lab:['55 à 60 dB(A)','60 à 65 dB(A)','65 à 70 dB(A)','70 à 75 dB(A)','75 dB(A) et plus']},
  {id:'brf',need:'br_f',n:'Bruit des grandes voies ferrées (Lden, carte de l\'État 2022)',k:'poly',a:.4,cols:['#dadaeb','#bcbddc','#9e9ac8','#756bb1','#4a1486'],lab:['55 à 60 dB(A)','60 à 65 dB(A)','65 à 70 dB(A)','70 à 75 dB(A)','75 dB(A) et plus']}]},
 {g:'Revenus et population',items:[
  {id:'filo',need:'f_nv',n:'Niveau de vie moyen par carreau de 200 m (Insee, Filosofi)',k:'poly',a:.45,cols:['#d7191c','#fdae61','#ffffbf','#abd9e9','#2c7bb6'],lab:['Moins de 18 000 € par personne et par an','18 000 à 22 000 €','22 000 à 27 000 €','27 000 à 35 000 €','35 000 € et plus']}]},
 {g:'Projets à venir',items:[
  {id:'pjl',need:'pj',n:'Lignes de transport en projet (Île-de-France Mobilités)',k:'line',lwa:2,cols:MO,lab:ML},
  {id:'pja',need:'pj',n:'Gares et stations en projet',k:'pt',cols:MO,lab:ML,r:5},
  {id:'ops',need:'pj',n:'Opérations d\'aménagement à l\'étude ou en cours (Apur)',k:'poly',a:.3,cols:['#f4a261','#c77dff','#48cae4','#9a9aa8'],hatch:['diag','back','horiz','dots'],hsp:11,hal:.6,lab:['ZAC','Renouvellement urbain et quartiers anciens','Appel à projets','Autre secteur de projet']}]}];
 for(const g of G)g.items=g.items.filter(o=>S[o.need]&&(GPX||!o.gp)&&(GPX||o.id!=='arg'));
 return G.filter(g=>g.items.length);}
/* producteur de chaque champ ajouté par ctxRow (accès sources de l'API) */
const CTX_ORG={'Loyer de référence, 2 pièces non meublé (€/m²)':'Préfecture (arrêté), Loyer Conforme','Loyer de référence majoré, 2 pièces non meublé (€/m²)':'Préfecture (arrêté), Loyer Conforme','Loyer d\'annonce estimé de la commune ou de l\'arrondissement, appartements (€/m², charges comprises)':'Ministère du logement, ANIL',
 'Taxe foncière, taux global (%)':'DGFiP','Taxe d\'aménagement, part communale (%)':'DGFiP','Taxe sur les bureaux, circonscription':'DGFiP (BOFiP)','Valeur estimée des logements (€)':'Calcul : surface estimée × prix médian DVF (DGFiP, Etalab)','Rendement locatif brut indicatif (%)':'Calcul : loyer d\'annonce (ANIL) rapporté au prix médian DVF',
 'Consommation d\'énergie à l\'adresse (MWh par an)':'SDES (gestionnaires de réseaux)','Éco Énergie Tertiaire':'Calcul (Apur, CSTB)','Ensoleillement moyen des toitures (kWh/m² par an)':'Apur','Toiture recevant plus de 900 kWh/m² par an (m²)':'Apur',
 'Sols pollués, anciens sites industriels et installations classées à proximité (nombre)':'Géorisques (ministère, BRGM)','Retrait-gonflement des argiles':'Géorisques (BRGM)','Bruit routier, niveau Lden':'État (DRIEAT), cartes de bruit 2022','Bruit ferroviaire, niveau Lden':'État (DRIEAT), cartes de bruit 2022',
 'Niveau de vie moyen du carreau de 200 m (€ par personne et par an)':'Insee (Filosofi)','Habitants du carreau de 200 m':'Insee (Filosofi)','Ménages pauvres du carreau (%)':'Insee (Filosofi)','Ménages propriétaires du carreau (%)':'Insee (Filosofi)',
 'Projets de transport ou d\'aménagement à proximité (nombre)':'Île-de-France Mobilités, Apur','Propriétaires visés par une procédure collective ou une conciliation (BODACC, 24 mois)':'BODACC (DILA), DGFiP'};
