/* ===== interface en anglais : bouton EN / FR =====
   La page est écrite en français. En anglais, les textes affichés sont remplacés à la volée d'après un dictionnaire (en.json, à la racine du site,
   chargé seulement quand l'anglais est demandé) : textes, infobulles, libellés d'accessibilité, zones de saisie vides. Les nombres sont mis de côté
   (remplacés par # dans les clés) puis remis à leur place, pour qu'un même gabarit serve à toutes les valeurs. Un texte absent du dictionnaire reste
   en français : données propres à un immeuble, noms de rues. Le choix est gardé pour les visites suivantes ; ?lang=en l'impose.
   Ce fichier sert aussi, tel quel, à la fiche complète et aux mentions légales (publié sous le nom lang.js) : il ne dépend de rien d'autre.
   window.PG_DICS : dictionnaires à charger (par défaut en.json). window.pgTr(texte) : traduction d'un texte écrit hors de la page (PDF, dessin,
   message d'alerte). Avec ?langdbg dans l'adresse, les textes restés en français sont relevés dans window.__pgManque (outil de relecture). */
{
 const CLE='pg-lang',NB=/\d+(?:[   .,]\d+)*/g,ATT=['title','aria-label','placeholder'];
 let pref='fr';try{const q=new URLSearchParams(location.search).get('lang');if(q==='en'||q==='fr')localStorage.setItem(CLE,q);pref=q||localStorage.getItem(CLE)||'fr';}catch(e){}
 const EN=pref==='en';
 const bouton=()=>{const b=document.createElement('button');b.type='button';b.className='lng';b.textContent=EN?'FR':'EN';
  b.title=EN?'Afficher le site en français':'Display the site in English';b.setAttribute('aria-label',b.title);b.lang=EN?'fr':'en';
  b.onclick=()=>{try{localStorage.setItem(CLE,EN?'fr':'en');}catch(e){}const u=new URL(location.href);if(u.searchParams.has('lang')){u.searchParams.delete('lang');location.replace(u.href);}else location.reload();};return b;};
 document.querySelectorAll('#side header h1,#acc .accb,[data-lng]').forEach(h=>h.appendChild(bouton()));
 window.pgTr=s=>s;
 if(EN){
  let D=null;const vu=new WeakMap(),va=new WeakMap(),MEM=new Map(),DBG=/[?&]langdbg/.test(location.search)||!!window.PG_LANGDBG,MQ=DBG?(window.__pgManque=new Set()):null;
  /* nombres mis de côté (#), puis, si le texte n'est pas trouvé ainsi, noms de mois mis de côté aussi (¤) : une date ne multiplie pas les gabarits */
  const MOIS={janvier:'January',février:'February',mars:'March',avril:'April',mai:'May',juin:'June',juillet:'July',août:'August',septembre:'September',octobre:'October',novembre:'November',décembre:'December'},
   MRE=/(^|[^A-Za-zÀ-ÿ])(janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)(?![A-Za-zÀ-ÿ])/g;
  const tr1=t=>{const N=[];let k=t.replace(NB,m=>{N.push(m);return '#';}),e=D[k],M=null;
   if(e==null){M=[];k=k.replace(MRE,(m,a,b)=>{M.push(MOIS[b]);return a+'¤';});if(!M.length||(e=D[k])==null)return null;}
   let i=0,j=0;e=e.replace(/#/g,()=>N[i++]||'');return M?e.replace(/¤/g,()=>M[j++]||''):e;};
  const tr2=t=>{const e=tr1(t);if(e!=null)return e;for(const [a,b] of D['^']||[])if(t.startsWith(a))return b+t.slice(a.length);return null;};
  /* texte composé : s'il n'est pas trouvé en entier, il est découpé (étapes d'un chemin « → », éléments « · », phrases, « ; », « libellé : valeur »,
     puis en dernier recours « , ») et chaque morceau est cherché à part. Une abréviation (art., env.) ne finit pas une phrase. */
  const ABR=/(?:^|[\s(«'’])(?:art|al|env|cf|ex|éd|av|bd|St|Ste|no|n°|p|[A-Za-z])\.$/;
  const phr=t=>{const P=[];let a=0;const re=/\. (?=[A-ZÀ-Ý«#\d(])/g;let m;while(m=re.exec(t)){if(ABR.test(t.slice(a,m.index+1)))continue;P.push(t.slice(a,m.index+1));a=m.index+2;}P.push(t.slice(a));return P;};
  const DEC=[[t=>t.split(' → '),' → '],[t=>t.split(' · '),' · '],[phr,' '],[t=>t.split(' ; '),'; '],[t=>t.split(' : '),': ']];
  const coupe=(t,f,out,q)=>{const P=f(t);if(P.length<2)return undefined;let ok=false;const R=P.map(x=>{const y=comp(x.trim(),q);if(y!=null){ok=true;return y;}return x.trim();});return ok?R.join(out):null;};
  const comp=(t,q)=>{if(!t)return null;const e=tr2(t);if(e!=null)return e;
   for(const [f,out] of DEC){const r=coupe(t,f,out,q);if(r!==undefined)return r;}
   if(MQ&&!q)MQ.add(t.replace(NB,'#'));
   const r=coupe(t,x=>x.split(', '),', ',1);return r===undefined?null:r;};
  const tr=s=>{const t=s.replace(/\s+/g,' ').trim();if(t.length<2||!/[A-Za-zÀ-ÿ]/.test(t))return null;
   const e=comp(t);
   if(e==null||e===t)return null;return s.replace(/^(\s*)[\s\S]*?(\s*)$/,(m,a,b)=>a+e+b);};
  /* hors de la page : même traduction, gardée en mémoire (les dessins redemandent les mêmes textes à chaque image) */
  const hors=s=>{if(!D||typeof s!=='string')return s;let e=MEM.get(s);if(e===undefined){if(MEM.size>4000)MEM.clear();e=tr(s);MEM.set(s,e==null?s:e);e=MEM.get(s);}return e;};
  const txt=n=>{const p=n.parentElement;if(!p||/^(SCRIPT|STYLE|NOSCRIPT|TEXTAREA)$/.test(p.tagName)||p.closest('.lng,[data-fr],[contenteditable]'))return;
   const v=n.nodeValue;if(vu.get(n)===v)return;const e=tr(v);if(e!=null){vu.set(n,e);n.nodeValue=e;}else vu.set(n,v);};
  const att=el=>{if(el.classList.contains('lng'))return;let m=va.get(el);for(const a of ATT){const v=el.getAttribute(a);if(v==null||(m&&m[a]===v))continue;const e=tr(v);if(!m)va.set(el,m={});if(e!=null){m[a]=e;el.setAttribute(a,e);}else m[a]=v;}};
  const tout=r=>{if(r.nodeType===3)return txt(r);if(r.nodeType!==1)return;
   const w=document.createTreeWalker(r,NodeFilter.SHOW_TEXT);let n;const L=[];while(n=w.nextNode())L.push(n);L.forEach(txt);
   if(r.matches('[title],[aria-label],[placeholder]'))att(r);r.querySelectorAll('[title],[aria-label],[placeholder]').forEach(att);};
  const base=(typeof GPX!=='undefined'&&GPX)?'../':'';
  Promise.all((window.PG_DICS||['en.json']).map(f=>fetch(base+f).then(r=>r.ok?r.json():null).catch(()=>null))).then(L=>{const d={};let deb=[];
   for(const x of L){if(!x)continue;deb=deb.concat(x['^']||[]);Object.assign(d,x);}d['^']=deb;if(!L[0])return;D=d;document.documentElement.lang='en';
   window.pgTr=hors;
   for(const k of ['alert','confirm','prompt']){const f=window[k];window[k]=function(m,...a){return f.call(window,hors(String(m)),...a);};}
   /* dessins (étiquettes de la carte, coupe, héliodon, graphiques) : le texte est traduit au moment d'être tracé ou mesuré */
   const C2=window.CanvasRenderingContext2D&&CanvasRenderingContext2D.prototype;
   if(C2)for(const k of ['fillText','strokeText','measureText']){const f=C2[k];C2[k]=function(t,...a){return f.call(this,hors(String(t)),...a);};}
   const t=tr(document.title);if(t)document.title=t;tout(document.body);
   new MutationObserver(M=>{for(const m of M){if(m.type==='characterData')txt(m.target);else if(m.type==='attributes')att(m.target);else m.addedNodes.forEach(tout);}})
    .observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:ATT});}).catch(()=>{});
 }
}
