/* ---------- tutoriel : une question (« que puis-je savoir et faire sur cet immeuble ? »), cinq chapitres, et c'est l'utilisateur qui fait les gestes.
   Chaque geste : une phrase, la cible entourée, le tutoriel attend que ce soit fait (done) ; la flèche › le fait à sa place (act), la flèche ‹ revient au geste d'avant,
   « Suivant » passe au chapitre suivant.
   Rien n'assombrit la carte. La progression est mémorisée ; chaque chapitre se rejoue seul (pastilles numérotées). ---------- */
function flyView(k1,cx1,cy1,ms=1100){if(typeof tVite==='function'&&tVite())ms=60;return new Promise(r=>{const k0=view.k,cx0=view.cx,cy0=view.cy,t0=performance.now();const st_=()=>{const u=Math.min(1,(performance.now()-t0)/ms),e=u<.5?2*u*u:1-Math.pow(-2*u+2,2)/2;view.k=k0*Math.pow(k1/k0,e);view.cx=cx0+(cx1-cx0)*e;view.cy=cy0+(cy1-cy0)*e;draw();if(u<1)requestAnimationFrame(st_);else r();};requestAnimationFrame(st_);});}
/* démonstration : toujours le même immeuble (65 bis rue La Fayette, projet de Bouchaud Architectes), aperçus pré-calculés */
const TS={tok:0,save:null,s:-1,cut:null};const tAtt=ms=>new Promise(r=>setTimeout(r,ms));
/* retour au geste précédent : le chapitre est rejoué sans animation jusqu'au geste voulu (TS.vite porte le jeton de ce rejeu) */
const tVite=()=>!!TS.vite&&TS.vite===TS.tok,tSleep=ms=>tAtt(tVite()?Math.min(ms,25):ms);
let TCUR=null;const tCur=()=>{if(!TCUR){TCUR=document.createElement('div');TCUR.id='tcur';TCUR.innerHTML='<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><path d="M5 3l14 8-6.2 1.7L9.6 19z" fill="#fff" stroke="#0f1a24" stroke-width="1.4" stroke-linejoin="round"/></svg>';document.body.appendChild(TCUR);}return TCUR;};
async function tMove(x,y,ms=650){if(tVite())return;const c=tCur();c.style.transition='left '+ms+'ms cubic-bezier(.4,0,.2,1),top '+ms+'ms cubic-bezier(.4,0,.2,1),opacity .2s';c.style.opacity=1;c.style.left=x+'px';c.style.top=y+'px';await tSleep(ms+40);}
async function tClick(){if(tVite())return;const c=tCur();c.classList.remove('clk');void c.offsetWidth;c.classList.add('clk');await tSleep(400);}
const tPos=q=>{const e=typeof q==='string'?$(q):q;if(!e)return null;const r=e.getBoundingClientRect();return r.width?[r.left+r.width/2,r.top+r.height/2]:null;};
const tW2s=(x,y)=>[(x-view.cx)*view.k+W/2,Hh/2-(y-view.cy)*view.k];
async function tBuilding(){if(TS.s>=0)return TS.s;let wx,wy;
 // 65 bis rue La Fayette (Paris 9e), projet de Bouchaud Architectes, retrouvé dans la base d'adresses
 try{const A_=await loadAddr(),st_=A_&&A_.find(e=>/^rue la fayette$/.test(e.z)),e=st_&&st_.a.find(a=>nz(a[0])==='65 bis');if(e){wx=e[1]/2;wy=e[2]/2;}}catch(e){}
 if(wx==null)[wx,wy]=llToW(2.34635,48.87595);let s=pick(wx,wy);if(s<0)for(const [dx,dy] of [[3,0],[-3,0],[0,3],[0,-3],[6,6],[-6,-6]]){s=pick(wx+dx,wy+dy);if(s>=0)break;}
 TS.big=s;if(s>=0)ADPREF={s,t:'65 bis Rue la Fayette'};return TS.s=s;}
// coupe transversale de démonstration : perpendiculaire au grand axe de l'édifice, par son centre
function tCutLine(s){s=TS.big??s;let n=0,mx=0,my=0;for(let e=edgS[s];e<edgS[s+1];e+=2){const a=edg[e];mx+=pos[2*a];my+=pos[2*a+1];n++;}mx/=n;my/=n;let sxx=0,syy=0,sxy=0;
 for(let e=edgS[s];e<edgS[s+1];e+=2){const a=edg[e],x=pos[2*a]-mx,y=pos[2*a+1]-my;sxx+=x*x;syy+=y*y;sxy+=x*y;}const th=.5*Math.atan2(2*sxy,sxx-syy),ux=-Math.sin(th),uy=Math.cos(th);
 let h=0;for(let e=edgS[s];e<edgS[s+1];e+=2){const a=edg[e];h=Math.max(h,Math.abs((pos[2*a]-mx)*ux+(pos[2*a+1]-my)*uy));}h+=28;
 const A=[mx-ux*h,my-uy*h],B=[mx+ux*h,my+uy*h];return uy>=0?{A,B}:{A:B,B:A};}
function tInside(s){const [x0,y0,x1,y1]=[bbox[4*s],bbox[4*s+1],bbox[4*s+2],bbox[4*s+3]];let best=null,bd=-1;for(let i=1;i<8;i++)for(let j=1;j<8;j++){const x=x0+(x1-x0)*i/8,y=y0+(y1-y0)*j/8;if(pick(x,y)!==s)continue;const d=Math.min(i,8-i)+Math.min(j,8-j);if(d>bd){bd=d;best=[x,y];}}return tW2s(...(best||[(x0+x1)/2,(y0+y1)/2]));}
async function tZoom(card){const s=await tBuilding();if(s<0)return -1;const g=TS.big??s,sz=Math.max(bbox[4*g+2]-bbox[4*g],bbox[4*g+3]-bbox[4*g+1]),bx=(bbox[4*g]+bbox[4*g+2])/2,by=(bbox[4*g+1]+bbox[4*g+3])/2,pw=isMob()?0:340-422;
 // sur téléphone : zoom qui laisse voir la coupe entière ; immeuble au-dessus du volet de la fiche, ou sous la bulle du tutoriel
 const k=isMob()?Math.min(4,Math.max(1.5,innerWidth*.72/85)):Math.min(6,Math.max(2.3,260/sz)),off=isMob()?(card?Hh*.25:-Hh*.12):Hh*.17,cy=by-off/k;
 if(Math.abs(view.k-k)>.05||Math.hypot(view.cx-(bx-pw/2/k),view.cy-cy)>3)await flyView(k,bx-pw/2/k,cy);return s;}
// volet du téléphone : ouvert / fermé par le bouton du panneau, comme le ferait l'utilisateur
async function tSheet(open,tok){if(!isMob())return;const p=$('#panel'),mn=p.classList.contains('min');if(open===!mn)return;if(await tGo('#tog',500))await tClick();if(tok!==TS.tok)return;p.classList.toggle('min',!open);syncTog();await tSleep(450);TS.place&&TS.place();}
const tBox=(a,b,p)=>{const A_=tW2s(...a),B_=tW2s(...b);return {left:Math.min(A_[0],B_[0])-p,top:Math.min(A_[1],B_[1])-p,right:Math.max(A_[0],B_[0])+p,bottom:Math.max(A_[1],B_[1])+p};};
// déplacement vers un bouton, recalé si le bouton a bougé pendant le trajet (volet, fiche)
async function tGo(q,ms){let p=tPos(q);if(!p)return null;await tMove(p[0],p[1],ms);const p2=tPos(q);if(p2&&Math.hypot(p2[0]-p[0],p2[1]-p[1])>3){await tMove(p2[0],p2[1],220);p=p2;}return p;}

const tPlein=()=>({left:8,top:8,right:innerWidth-8,bottom:innerHeight-8});
const TQ='typ:3;AN:-1850;reh:5;NIV:7-';   /* la recherche qui mène au 65 bis : bureaux d'avant 1851, 7 niveaux et plus, réhabilités depuis 2020 */
const tPret=()=>[...document.querySelectorAll('#rchw .rcp button')].find(b=>/1851/.test(b.textContent)&&/bureaux|offices/i.test(b.textContent));
const tPin=()=>{const s=TS.s;if(s<0||!PINS.length)return null;const x=(bbox[4*s]+bbox[4*s+2])/2,y=(bbox[4*s+1]+bbox[4*s+3])/2;let b=null,bd=80*80;for(const p of PINS){if(!p.n)continue;const d=(p.x-x)**2+(p.y-y)**2;if(d<bd){bd=d;b=p;}}return b;};
const tPinBox=()=>{const p=tPin();if(!p)return null;const [x,y]=tW2s(p.x,p.y);return {left:x-17,top:y-17,right:x+17,bottom:y+17};};
const tOnSel=()=>TS.s>=0&&cardFor>=0&&(cardFor===TS.s||(!!PSEL&&PSEL.S.includes(TS.s)));
const tMin=()=>isMob()&&$('#panel').classList.contains('min');
const tVolet=o=>{if(!isMob())return;$('#panel').classList.toggle('min',!o);syncTog();};
const tSunOff=()=>{const c=$('#sunOn');if(c&&c.checked){c.checked=false;c.dispatchEvent(new Event('change'));}SUN.acc=null;$('#sunLeg').hidden=true;draw();};
const tRechOff=()=>{if(RMASK||PINSRC==='r'||RQ.conds.length){const b=$('#rcrz');if(b)b.click();}const w=$('#rchw');if(w)w.hidden=true;};
const tCutOff=()=>{const w=$('#cutw');if(w&&!w.hidden){const x=$('#cutx');if(x)x.click();else w.hidden=true;}if(XC){XC=null;$('#zc').classList.remove('on');cv.style.cursor='';xMsg('');}if(TS.ld!=null){LDg=TS.ld;TS.ld=null;}draw();};
/* l'immeuble du tutoriel, sa fiche (parcelle) ouverte et la carte cadrée dessus : point de départ commun des chapitres 2 à 5 */
async function tPose(tok,card=true){const s=await tBuilding();if(s<0||tok!==TS.tok)return -1;if(ZFICHE)zoneClose();
 if(card&&!(tOnSel()&&CARDM==='p')){sel=s;await showCard(s,true);draw();}else if(!card&&cardFor!==-1){await showCard(-1);sel=s;draw();}
 if(tok!==TS.tok)return -1;await tZoom(card?1:0);return s;}
const tParcelBox=()=>{if(!PSEL||!PSEL.rs)return null;let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const r of PSEL.rs)for(let i=0;i<r.length;i+=2){a=Math.min(a,r[i]);b=Math.min(b,r[i+1]);c=Math.max(c,r[i]);d=Math.max(d,r[i+1]);}return [a,b,c,d];};
/* coupe du tutoriel : parallèle à la coupe de façade sur la rue La Fayette, poussée à l'est de la parcelle, à TCUT_D mètres de sa limite est ;
   elle part du trottoir d'en face et s'arrête au fond de la parcelle ; on regarde vers l'ouest, la profondeur de vue (bande) couvre la parcelle sans en sortir */
const TCUT_D=1;
async function tCut(){if(TS.cut)return TS.cut;const s=TS.s;let F=[];try{F=await facadeCuts(s);}catch(e){}
 const sy=c=>(c.A[1]-c.B[1])/Math.hypot(c.A[0]-c.B[0],c.A[1]-c.B[1]);F.sort((p,q)=>sy(p)-sy(q));const F2=F.filter(c=>sy(c)<sy(F[0])+.5).sort((p,q)=>p.L-q.L);
 let {A,B}=F2[0]||F[0]||tCutLine(s),dep=null;
 const P=PSEL&&PSEL.S.includes(s)?PSEL:await parcelOfB(s).catch(()=>null);
 if(P&&P.rs){let ux=B[0]-A[0],uy=B[1]-A[1];const L=Math.hypot(ux,uy)||1;ux/=L;uy/=L;let nx=-uy,ny=ux;if(nx<0){nx=-nx;ny=-ny;}
  const run=D=>{const a=[A[0]+nx*D,A[1]+ny*D];let t0=null,t1=null;for(let t=0;t<=L+60;t+=.25){if(pip(P.rs,a[0]+ux*t,a[1]+uy*t)){if(t0==null)t0=t;t1=t;}else if(t0!=null)break;}return t0==null?null:{a,t0,t1};};
  /* le plus à l'est possible : dernier décalage où le trait traverse encore la parcelle sur presque toute sa profondeur, puis TCUT_D de retrait */
  const R0=run(0);let Dm=0;if(R0)for(let D=.25;D<40;D+=.25){const r=run(D);if(!r||r.t1-r.t0<.85*(R0.t1-R0.t0))break;Dm=D;}
  const R=run(Math.max(0,Dm-TCUT_D))||R0;
  if(R){A=R.a;B=[A[0]+ux*(R.t1-.3),A[1]+uy*(R.t1-.3)];
   /* profondeur de vue : on regarde à gauche du trait (de A vers A') ; la plus grande bande qui reste dans la parcelle au droit de l'immeuble */
   const lx_=-uy,ly_=ux;let dm=20;for(let t=R.t0+2;t<=R.t1-2;t+=2){let d=0;while(d<20&&pip(P.rs,A[0]+ux*t+lx_*(d+.5),A[1]+uy*t+ly_*(d+.5)))d+=.5;dm=Math.min(dm,d);}dep=Math.max(3,Math.round(dm));}}
 return TS.cut={A,B,dep};}
function tCleanStep(){TS.focus=null;if(XC&&XC.demo){XC=null;$('#zc').classList.remove('on');draw();}}
/* un clic comme le ferait l'utilisateur : le curseur va sur la cible, clique, puis l'action réelle part */
async function tDo(q,tok,ms){const e=typeof q==='function'?q():typeof q==='string'?$(q):q;if(!e)return false;if(e.scrollIntoView)e.scrollIntoView({block:'nearest'});await tSleep(120);if(!(await tGo(e,ms)))return false;await tClick();if(tok!==TS.tok)return false;e.click();return true;}
const tLvl=(id,nom)=>({p:()=>{const a=$('#ari a.ariz[data-z^="'+id+':"]');return 'Dans le fil d\'Ariane, cliquez « '+(a?a.textContent:nom)+' » : la carte recule.';},q:()=>$('#ari a.ariz[data-z^="'+id+':"]'),absent:()=>!$('#ari a.ariz[data-z^="'+id+':"]')&&!(ZFICHE&&ZFICHE.id===id),
 done:()=>!!ZFICHE&&ZFICHE.id===id,act:async function(tok){await tDo(this.q,tok);}});
const tSunD=()=>$('#sunOn').closest('details');
const tSunEt=()=>{const d=tSunD();return tMin()?0:getComputedStyle(d).display==='none'?1:!d.open?2:!$('#sunOn').checked?3:4;};
const tSunQ=()=>[$('#tog'),$('#advw'),tSunD().querySelector('summary'),$('#sunOn').closest('label'),$('#sunA')][tSunEt()];
/* les repères des projets Bouchaud sont masqués le temps du tutoriel (ils se mêlent aux repères de la recherche), puis rétablis tels qu'ils étaient */
function tBoa(on){const g=OVL.find(g=>g.items.some(o=>BOA_IDS.has(o.id))),d=g&&[...document.querySelectorAll('details.ovgrp')].find(e=>e.dataset.g===g.g);if(!d)return;
 const C=[...d.querySelectorAll('label.ck>input')];if(!on)TS.boa=g.items.filter(o=>o.on).map(o=>o.id);
 g.items.forEach((o,k)=>{const c=C[k],v=on?(TS.boa||[]).includes(o.id):false;if(c&&BOA_IDS.has(o.id)&&c.checked!==v&&(on||o.on)){c.checked=v;c.onchange({target:c});}});if(on)TS.boa=null;}
const TUTO=[
 {h:'Trouver un immeuble',ok:'Quatre critères, cinq immeubles dans tout Paris, une adresse : 65 bis rue La Fayette.',
  pre:async tok=>{await tBuilding();tSunOff();tCutOff();if(ZFICHE)zoneClose();if(cardFor!==-1){await showCard(-1);sel=-1;draw();}},   /* une fiche déjà ouverte masquerait la recherche (téléphone) */
  G:[{p:()=>tMin()?'Ouvrez le volet « Calques », puis « Rechercher des immeubles par critères ».':'Cliquez « Rechercher des immeubles par critères ».',q:()=>tMin()?$('#tog'):$('#rco'),done:()=>!$('#rchw').hidden,
      act:async tok=>{await tSheet(true,tok);if(tok!==TS.tok)return;await tDo('#rco',tok);}},
     {p:'Choisissez l\'exemple « Bureaux d\'avant 1851 réhabilités depuis 2020 ».',q:tPret,done:()=>rcTexte()===TQ,act:async tok=>{await tDo(tPret,tok);}},
     {p:'Cinq immeubles répondent. Cliquez « Afficher sur la carte ».',q:()=>$('#rcgo'),done:()=>$('#rchw').hidden&&PINSRC==='r'&&PINS.length>0,act:async tok=>{await tDo('#rcgo',tok);},
      apres:async tok=>{tVolet(false);pinFit();await tSleep(400);}},
     {p:'Cliquez le repère entouré, dans le 9e arrondissement.',q:tPinBox,done:tOnSel,
      act:async tok=>{const p=tPin();if(p){const [x,y]=tW2s(p.x,p.y);await tMove(x,y);await tClick();if(tok!==TS.tok)return;pinClick(p.x,p.y);}else{sel=TS.s;await showCard(TS.s,true);draw();}},
      apres:async tok=>{await tZoom(1);}}]},
 {h:'Lire la carte',ok:'Les couleurs disent le type de bâti ; du violet au jaune, les heures de soleil de la journée.',
  pre:async tok=>{tRechOff();tCutOff();await tPose(tok,!isMob());},
  G:[{p:()=>tMin()?'Ouvrez le volet « Calques » puis, dans « Usages », choisissez « Typologie du bâti (Apur) ».':'Dans la liste des calques, ouvrez « Usages » et choisissez « Typologie du bâti (Apur) ».',
      q:()=>{if(tMin())return $('#tog');const b=$('#scroll button[data-id="typ"]'),d=b&&b.closest('details');return d&&!d.open?d.querySelector('summary'):b;},done:()=>st.crit.id==='typ',
      act:async tok=>{await tSheet(true,tok);if(tok!==TS.tok)return;const b=$('#scroll button[data-id="typ"]'),d=b&&b.closest('details');if(!b)return;if(d&&!d.open){await tDo(d.querySelector('summary'),tok);if(tok!==TS.tok)return;d.open=true;await tSleep(350);}await tDo(b,tok);},
      apres:async tok=>{tVolet(false);const s=TS.s;if(s>=0)await flyView(isMob()?1.5:1.8,(bbox[4*s]+bbox[4*s+2])/2-(isMob()?0:(340-422)/2/1.8),(bbox[4*s+1]+bbox[4*s+3])/2,900);await tSleep(900);}},
     {p:()=>['Rouvrez le volet « Calques ».','Cochez « Mode avancé » : d\'autres outils apparaissent.','Ouvrez « Ensoleillement ».','Cochez « Héliodon » : les ombres du moment se dessinent.','Cliquez « Heures de soleil sur la journée ».'][tSunEt()],q:tSunQ,done:()=>!!SUN.acc,
      act:async tok=>{for(let n=0;n<7&&!SUN.acc&&tok===TS.tok;n++){const e=tSunEt();if(e===0)await tSheet(true,tok);else await tDo(tSunQ,tok);await tSleep(e===4?300:550);if(e===4)break;}for(let i=0;i<80&&!SUN.acc&&tok===TS.tok;i++)await tSleep(250);},
      apres:async tok=>{tVolet(false);await tSleep(300);}}]},
 {h:'Changer d\'échelle',haut:1,ok:'Du bâtiment à l\'arrondissement, chaque niveau a sa fiche et ses chiffres.',
  pre:async tok=>{tRechOff();tCutOff();tSunOff();await tPose(tok,true);card.scrollTop=0;},
  G:[{p:'En tête de la fiche, cliquez « Bâtiment » : la fiche de ce seul bâtiment.',q:()=>$('#ari a.arid'),absent:()=>!$('#ari a.arid')&&CARDM!=='b',done:()=>CARDM==='b'&&cardFor>=0,act:async function(tok){await tDo(this.q,tok);},
      apres:async tok=>{const s=cardFor>=0?cardFor:TS.s,k=isMob()?5:7;await flyView(k,(bbox[4*s]+bbox[4*s+2])/2-(isMob()?0:(340-422)/2/k),(bbox[4*s+1]+bbox[4*s+3])/2-(isMob()?Hh*.22/k:0),800);}},
     {p:'Cliquez la parcelle, juste à gauche : la carte recule d\'un cran.',q:()=>$('#ari a.pgback'),absent:()=>!$('#ari a.pgback')&&CARDM!=='p',done:()=>CARDM==='p'&&cardFor>=0,act:async function(tok){await tDo(this.q,tok);},
      apres:async tok=>{const b=tParcelBox();if(!b)return;const m=isMob(),k=Math.min(6,(m?W*.8:Math.max(220,W-680))/((b[2]-b[0])||1),Hh*(m?.36:.7)/((b[3]-b[1])||1));await flyView(k,(b[0]+b[2])/2-(m?0:(340-422)/2/k),(b[1]+b[3])/2-(m?Hh*.22/k:0),800);}},
     tLvl('iris','IRIS…'),tLvl('q','le quartier'),tLvl('a','l\'arrondissement')]},
 {h:'Tracer une coupe',map:1,ok:'Terrain, immeubles, arbres et gabarit du PLU : la coupe se lit, se mesure et s\'exporte.',
  pre:async tok=>{tRechOff();tSunOff();tCutOff();const s=await tPose(tok,!isMob());if(s<0||tok!==TS.tok)return;const C=await tCut();if(tok!==TS.tok)return;if(C.dep!=null&&TS.ld==null){TS.ld=LDg;LDg=C.dep;}
   /* la carte cadre le tracé entier, entre la bulle et le volet (téléphone) ou entre le panneau et la fiche (ordinateur) */
   const m=isMob(),y0=m?innerHeight*.28:70,y1=m?innerHeight-sheetH()-24:innerHeight-70,k=Math.min(m?4:5,(y1-y0-30)/(Math.abs(C.B[1]-C.A[1])||1)),sx=m?W/2:340+(W-340-422)/2,sy=(y0+y1)/2;
   await flyView(k,(C.A[0]+C.B[0])/2-(sx-W/2)/k,(C.A[1]+C.B[1])/2+(sy-Hh/2)/k,800);},
  G:[{p:'Cliquez l\'outil « Coupe ».',q:()=>$('#zc'),done:()=>!!XC||tCutVue(),act:async tok=>{await tDo('#zc',tok);}},
     {p:()=>isMob()?'Tracez un trait du repère A au repère A\', ou touchez la flèche ›.':'Tracez un trait du repère A au repère A\', du trottoir d\'en face au fond de la parcelle.',guide:1,montre:()=>isMob(),done:()=>tCutVue(),
      act:async tok=>{const C=await tCut();if(tok!==TS.tok)return;if(!XC)$('#zc').click();const {A,B}=C;if(C.dep!=null&&TS.ld==null){TS.ld=LDg;LDg=C.dep;}XC={a:A,b:A,demo:1};const pa=tW2s(...A);await tMove(pa[0],pa[1],600);if(tok!==TS.tok)return;
       const t0=performance.now();await new Promise(r=>{const f=()=>{if(tok!==TS.tok||!XC)return r();const u=Math.min(1,(performance.now()-t0)/1300);XC.b=[A[0]+(B[0]-A[0])*u,A[1]+(B[1]-A[1])*u];const q=tW2s(...XC.b),c=tCur();c.style.transition='none';c.style.left=q[0]+'px';c.style.top=q[1]+'px';draw();if(u<1)requestAnimationFrame(f);else r();};requestAnimationFrame(f);});
       if(tok!==TS.tok||!XC)return;XC.done=1;xMsg('Calcul de la coupe…');try{await cutShow(A,B);}catch(e){}XC=null;$('#zc').classList.remove('on');cv.style.cursor='';xMsg('');draw();}}]},
 {h:'Emporter le dossier',ok:'La fiche s\'ouvre dans un nouvel onglet et s\'enregistre en PDF ; le plan part en DXF, les synthèses en CSV.',
  pre:async tok=>{tRechOff();tSunOff();tCutOff();await tPose(tok,true);TS.pdf=0;const b=$('#fhb');if(b)b.scrollIntoView({block:'nearest'});},
  G:[{p:'Dans la fiche, cliquez « Fiche de la parcelle ».',q:()=>$('#fhb'),done:()=>!!TS.pdf,act:async tok=>{const b=$('#fhb');if(b){b.scrollIntoView({block:'nearest'});await tSleep(200);if(await tGo(b))await tClick();}TS.pdf=1;}}]}];
const tCutVue=()=>{const w=$('#cutw');return !!w&&!w.hidden;};
document.addEventListener('click',e=>{if($('#tuw')&&e.target.closest&&e.target.closest('#fhb'))TS.pdf=1;},true);
function tuto(i0){if($('#tuw'))return;
 if(GPX){const w=document.createElement('div');w.id='tuw';w.setAttribute('role','dialog');w.innerHTML='<h4>Tutoriel</h4><p>Le tutoriel se déroule sur la carte de Paris, autour d\'un immeuble du 9e arrondissement.</p><div class="tub"><button class="tus" type="button">Fermer</button><span><a class="tuo" href="../?tuto=1">Ouvrir la carte de Paris</a></span></div>';document.body.append(w);Object.assign(w.style,{left:Math.max(12,(innerWidth-w.offsetWidth)/2)+'px',top:'70px'});w.querySelector('.tus').onclick=()=>w.remove();return;}
 let i=0,g=0,fait=false,busy=false,timer=null;try{const v=+localStorage.getItem('pg_tuto_i');if(i0==null&&v>0&&v<TUTO.length)i=v;}catch(e){}if(i0!=null)i=i0;
 const hl=document.createElement('div'),w=document.createElement('div'),ga=document.createElement('div'),gb=document.createElement('div');hl.id='tuhl';w.id='tuw';ga.className=gb.className='tugp';const fl=document.createElement('div');fl.id='tufl';document.body.append(fl);ga.textContent='A';gb.textContent='A\'';document.body.append(ga,gb);w.setAttribute('role','dialog');w.setAttribute('aria-label','Tutoriel');document.body.append(hl,w);document.body.classList.add('tuon');TS.tok++;tBoa(false);
 const kd=e=>{if(e.key==='Escape'&&!tCutVue()&&$('#rchw').hidden)end();};addEventListener('keydown',kd);
 const garde=fini=>{try{localStorage.setItem('pg_tuto','1');localStorage.setItem('pg_tuto_i',String(fini?0:i));}catch(e){}$('#tuinv').hidden=true;};
 function end(fini){TS.tok++;clearInterval(timer);removeEventListener('resize',place);removeEventListener('keydown',kd);w.remove();hl.remove();fl.remove();tBoa(true);ga.remove();gb.remove();document.body.classList.remove('tuon');if(TCUR)TCUR.style.opacity=0;tCleanStep();if(TS.ld!=null){LDg=TS.ld;TS.ld=null;}garde(fini===true);}
 const G_=()=>TUTO[i].G&&TUTO[i].G[g];
 /* cible hors de vue dans une zone qui défile (fiche, volet des calques) : -1 s'il faut remonter, 1 s'il faut descendre, avec la zone visible */
 let CE=null;const horsVue=e=>{const b=e.getBoundingClientRect(),cy=(b.top+b.bottom)/2;let t=0,bt=innerHeight,box=null;
  for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement){const o=getComputedStyle(p).overflowY;if(/auto|scroll/.test(o)&&p.scrollHeight>p.clientHeight+4){const r=p.getBoundingClientRect();if(!box)box=r;t=Math.max(t,r.top);bt=Math.min(bt,r.bottom);}}
  return {d:cy<t+6?-1:cy>bt-6?1:0,x:box?(Math.max(0,box.left)+Math.min(innerWidth,box.right))/2:innerWidth/2,t,bt};};
 const cible=()=>{const G=G_();if(!G||fait||!G.q||busy||tCutVue()){CE=null;return null;}CE=null;let r=G.q();if(!r)return null;if(r.getBoundingClientRect)CE=r;if(r.getBoundingClientRect){const b=r.getBoundingClientRect();if(!b.width)return null;r=b;}return r;};
 function place(){const S=TUTO[i],pd=5;let r0=cible(),r=r0;
  /* s'il faut faire défiler pour atteindre la cible : une flèche indique le sens, à la place du cadre */
  {const v=r0&&CE?horsVue(CE):null;if(v&&v.d){fl.textContent=v.d>0?'Faites défiler ↓':'Faites défiler ↑';fl.dataset.d=v.d;fl.style.left=v.x+'px';fl.style.top=(v.d>0?v.bt-46:v.t+10)+'px';fl.style.opacity=1;r0=r=null;}else fl.style.opacity=0;}
  {const G=G_(),on=!!(G&&G.guide&&!fait&&!busy&&TS.cut&&!tCutVue());ga.style.opacity=gb.style.opacity=on?1:0;if(on){const a=tW2s(...TS.cut.A),b=tW2s(...TS.cut.B);ga.style.left=a[0]+'px';ga.style.top=a[1]+'px';gb.style.left=b[0]+'px';gb.style.top=b[1]+'px';}}
  if(!r&&ga.style.opacity==='1')r=tBox(TS.cut.A,TS.cut.B,30);   /* la bulle se range à côté du tracé à faire */
  if(r0)Object.assign(hl.style,{left:(r.left-pd)+'px',top:(r.top-pd)+'px',width:(r.right-r.left+2*pd)+'px',height:(r.bottom-r.top+2*pd)+'px',opacity:1});else hl.style.opacity=0;
  const ww=w.offsetWidth,wh=w.offsetHeight,M=12;let x,y;
  if(innerWidth<640||isMob()){x=(innerWidth-ww)/2;const cy=r?(r.top+r.bottom)/2:innerHeight;y=!tCutVue()&&((r?cy>innerHeight/2:true)||S.haut||S.map)&&!(r&&cy<innerHeight*.33)?M:innerHeight-wh-M;}
  else if(tCutVue()){x=innerWidth-ww-M-8;y=innerHeight-wh-M-8;}
  else if(!r){x=(innerWidth-ww)/2+(340-0)/2-60;y=M+8;const c=$('#card');if(c&&!c.hidden){const cr=c.getBoundingClientRect();if(x+ww>cr.left-M)x=Math.max(350,cr.left-ww-M);}}
  else if(r.right+M+ww<innerWidth-M){x=r.right+M+pd;y=Math.min(Math.max(M,r.top),innerHeight-wh-M);}
  else if(r.left-M-ww>M){x=r.left-M-ww-pd;y=Math.min(Math.max(M,r.top),innerHeight-wh-M);}
  else{x=(innerWidth-ww)/2;y=r.top-wh-M-pd>M?r.top-wh-M-pd:Math.min(innerHeight-wh-M,r.bottom+M+pd);}
  Object.assign(w.style,{left:Math.max(M,Math.min(x,innerWidth-ww-M))+'px',top:Math.max(M,y)+'px'});}
 const pastilles=()=>'<div class="tun">'+TUTO.map((S,k)=>'<button type="button" class="tud'+(k===i?' on':'')+'" data-k="'+k+'" title="'+S.h.replace(/"/g,'&quot;')+'" aria-label="Chapitre '+(k+1)+' : '+S.h.replace(/"/g,'&quot;')+'">'+(k+1)+'</button>').join('')+'<button type="button" class="tux" aria-label="Quitter le tutoriel" title="Quitter le tutoriel">✕</button></div>';
 function rendu(){const S=TUTO[i],G=G_(),der=i===TUTO.length-1;let h=pastilles()+'<h4>'+S.h+'</h4>';
  if(fait)h+='<p class="tuk"><i aria-hidden="true">✓</i> '+S.ok+'</p>'+(der?'<p class="tue">Un projet sur cet immeuble ? <a href="'+CTA_URL+'&utm_medium=tutoriel" target="_blank" rel="noopener">Demander une étude de faisabilité</a></p>':'');
  else h+='<p><span class="tug">'+(g+1)+'/'+S.G.length+'</span> '+(typeof G.p==='function'?G.p():G.p)+'</p>';
  /* deux flèches pour les gestes du chapitre (‹ revient, › fait le geste à votre place), « Suivant » pour le chapitre suivant */
  const mo=!fait&&G.montre&&G.montre();
  h+='<div class="tub"><span class="tua"><button class="tup" type="button" aria-label="Geste précédent" title="Geste précédent"'+(busy||(fait?S.G.length:g)<1?' disabled':'')+'>‹</button>'
   +'<button class="tum'+(mo?' tuo2':'')+'" type="button" aria-label="Geste suivant : le tutoriel le fait pour vous" title="Geste suivant : le tutoriel le fait pour vous"'+(busy||fait?' disabled':'')+'>›</button></span>'
   +'<span><button class="tuo" type="button">'+(der?'Terminer':'Suivant')+'</button></span></div>';
  w.innerHTML=h;w.dataset.i=i;w.dataset.g=fait?'ok':g;
  w.querySelectorAll('.tud').forEach(b=>b.onclick=()=>aller(+b.dataset.k));w.querySelector('.tux').onclick=end;
  w.querySelector('.tuo').onclick=()=>{if(der)end(true);else aller(i+1);};w.querySelector('.tup').onclick=recul;w.querySelector('.tum').onclick=montre;
  place();}
 function recul(){if(busy)return;const k=(fait?TUTO[i].G.length:g)-1;if(k>=0)aller(i,k);}
 async function montre(){const G=G_(),tok=TS.tok;if(!G||busy||fait)return;busy=true;rendu();try{await G.act(tok);}catch(e){}if(tok!==TS.tok)return;busy=false;if(TCUR)setTimeout(()=>{if(tok===TS.tok&&TCUR)TCUR.style.opacity=0;},700);if(!fait)rendu();}
 async function suite(tok){/* le geste est fait : court temps d'arrêt, puis geste suivant ou bilan du chapitre */
  const S=TUTO[i],G=G_();busy=true;hl.style.opacity=0;try{if(G.apres)await G.apres(tok);}catch(e){}if(tok!==TS.tok)return;busy=false;
  do{g++;}while(g<S.G.length&&S.G[g].absent&&S.G[g].absent());
  if(g>=S.G.length){fait=true;if(TCUR)TCUR.style.opacity=0;}rendu();}
 function veille(){clearInterval(timer);const tok=TS.tok;let n=0;timer=setInterval(()=>{if(tok!==TS.tok)return clearInterval(timer);const G=G_();
   if(G&&!fait&&!busy){let d=false;try{d=G.done();}catch(e){}if(d){suite(tok);return;}if(G.absent&&++n>6&&G.absent()){suite(tok);return;}if(typeof G.p==='function'){const p=w.querySelector('p');const t='<span class="tug">'+(g+1)+'/'+TUTO[i].G.length+'</span> '+G.p();if(p&&p.innerHTML!==t)p.innerHTML=t;}}
   place();},250);}
 async function aller(k,g0=0){if(k<0||k>=TUTO.length)return;const tok=++TS.tok;i=k;g=g0;fait=false;busy=true;tCleanStep();garde();const S=TUTO[i];rendu();w.classList.add('tuwait');
  try{if(S.pre)await S.pre(tok);}catch(e){}
  /* retour en arrière : les gestes d'avant sont rejoués sans animation, pour retrouver l'écran tel qu'il était */
  if(g0&&tok===TS.tok){TS.vite=tok;for(let j=0;j<g0&&tok===TS.tok;j++){const G=S.G[j];try{if(G.absent&&G.absent())continue;await G.act(tok);for(let n=0;n<60&&tok===TS.tok&&!G.done();n++)await tAtt(50);if(tok===TS.tok&&G.apres)await G.apres(tok);}catch(e){}}if(TS.vite===tok)TS.vite=0;if(TCUR)TCUR.style.opacity=0;}
  if(tok!==TS.tok)return;busy=false;w.classList.remove('tuwait');
  if(S.G){while(g<S.G.length&&S.G[g].absent&&S.G[g].absent())g++;if(g>=S.G.length)fait=true;}
  rendu();veille();const f=w.querySelector('.tuo');if(f&&!isMob())f.focus({preventScroll:true});}
 TS.place=place;addEventListener('resize',place);aller(i);}
$('#tutob').onclick=e=>{e.preventDefault();if(!$('#tuw'))tuto();};
/* invitation sous la recherche, tant que le tutoriel n'a été ni ouvert ni refusé : elle rattrape ceux qui arrivent par un lien direct ou qui ont choisi d'explorer.
   Robots de contrôle : sans invitation, sauf ?accueil=1 */
function tInvite(){const e=$('#tuinv');let vu=true;try{vu=!!localStorage.getItem('pg_tuto');}catch(x){}
 e.hidden=vu||/[?&]embed=/.test(location.search)||(navigator.webdriver&&!/[?&]accueil=1/.test(location.search));}
$('#tuinvo').onclick=()=>{if(!$('#tuw'))tuto();};
$('#tuinvx').onclick=()=>{try{localStorage.setItem('pg_tuto','1');}catch(e){}$('#tuinv').hidden=true;};
tInvite();
{let seen=false;try{seen=!!localStorage.getItem('pg_tuto');}catch(e){seen=true;}
 if(/[?&]tuto=1/.test(location.search))apres2(()=>setTimeout(()=>{if(!$('#tuw'))tuto(0);},900));
 else if(!seen&&!ESSAI&&!/[?&](adresses|embed|z|r|rv)=/.test(location.search)&&!navigator.webdriver)apres2(()=>setTimeout(()=>{if(!$('#tuw'))tuto();},900));}
/* fin du démarrage. Données complètes : l'écran de chargement s'efface. Sinon (d2.json encore en route) il devient un voile :
   la carte se voit, mais aucun geste ni aucune touche n'atteint la page tant que les critères ne sont pas tous là. */
PGT.carte=performance.now();
if(D2OK)$('#load').style.display='none';
else{const L=$('#load'),I=[...document.body.children].filter(e=>e!==L&&e.id!=='acc'&&e.tagName!=='SCRIPT'&&!e.inert);
 L.classList.add('voile');$('#loadmsg').textContent='Chargement des critères…';$('#loadbar').style.width='95%';I.forEach(e=>e.inert=true);draw();
 const fin=()=>{I.forEach(e=>e.inert=false);L.style.display='none';L.classList.remove('voile');};
 apres2(()=>{donnees2();fin();PGT.fin=performance.now();});
 P2.catch(e=>{I.forEach(x=>x.inert=false);L.classList.remove('voile');fail('Impossible de charger toutes les données ('+e.message+'). Rechargez la page.');});}
