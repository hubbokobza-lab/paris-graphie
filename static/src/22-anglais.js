/* ===== interface en anglais : bouton EN / FR =====
   La page est écrite en français. En anglais, les textes affichés sont remplacés à la volée d'après un dictionnaire (en.json, à la racine du site,
   chargé seulement quand l'anglais est demandé) : textes, infobulles, libellés d'accessibilité, zones de saisie vides. Les nombres sont mis de côté
   (remplacés par # dans les clés) puis remis à leur place, pour qu'un même gabarit serve à toutes les valeurs. Un texte absent du dictionnaire reste
   en français : données propres à un immeuble, noms de rues, fiche complète, PDF. Le choix est gardé pour les visites suivantes ; ?lang=en l'impose. */
{
 const CLE='pg-lang',NB=/\d+(?:[   .,]\d+)*/g,ATT=['title','aria-label','placeholder'];
 let pref='fr';try{pref=new URLSearchParams(location.search).get('lang')||localStorage.getItem(CLE)||'fr';}catch(e){}
 const EN=pref==='en';
 const bouton=()=>{const b=document.createElement('button');b.type='button';b.className='lng';b.textContent=EN?'FR':'EN';
  b.title=EN?'Afficher le site en français':'Display the site in English';b.setAttribute('aria-label',b.title);b.lang=EN?'fr':'en';
  b.onclick=()=>{try{localStorage.setItem(CLE,EN?'fr':'en');}catch(e){}const u=new URL(location.href);if(u.searchParams.has('lang')){u.searchParams.delete('lang');location.replace(u.href);}else location.reload();};return b;};
 const h1=document.querySelector('#side header h1')||document.querySelector('header h1'),ab=document.querySelector('#acc .accb');
 if(h1)h1.appendChild(bouton());if(ab)ab.appendChild(bouton());
 if(EN){
  let D=null;const vu=new WeakMap(),va=new WeakMap();
  const tr1=t=>{const N=[];const k=t.replace(NB,m=>{N.push(m);return '#';});let e=D[k];if(e==null)return null;let i=0;return e.replace(/#/g,()=>N[i++]||'');};
  const tr2=t=>{const e=tr1(t);if(e!=null)return e;for(const [a,b] of D['^']||[])if(t.startsWith(a))return b+t.slice(a.length);return null;};
  /* texte composé (« libellé : valeur », éléments séparés par « · » ou « , ») : chaque morceau est cherché à part */
  const SEP=[[' · ',' · '],[' : ',': '],[', ',', ']];
  const comp=(t,d)=>{const e=tr2(t);if(e!=null||d>2)return e;for(const [sep,out] of SEP){if(t.indexOf(sep)<0)continue;let ok=false;const P=t.split(sep).map(x=>{const y=comp(x.trim(),d+1);if(y!=null){ok=true;return y;}return x;});if(ok)return P.join(out);}return null;};
  const tr=s=>{const t=s.replace(/\s+/g,' ').trim();if(t.length<2||!/[A-Za-zÀ-ÿ]/.test(t))return null;
   const e=comp(t,0);
   if(e==null||e===t)return null;return s.replace(/^(\s*)[\s\S]*?(\s*)$/,(m,a,b)=>a+e+b);};
  const txt=n=>{const p=n.parentElement;if(!p||/^(SCRIPT|STYLE|NOSCRIPT|TEXTAREA)$/.test(p.tagName)||p.closest('.lng,[data-fr]'))return;
   const v=n.nodeValue;if(vu.get(n)===v)return;const e=tr(v);if(e!=null){vu.set(n,e);n.nodeValue=e;}else vu.set(n,v);};
  const att=el=>{let m=va.get(el);for(const a of ATT){const v=el.getAttribute(a);if(v==null||(m&&m[a]===v))continue;const e=tr(v);if(!m)va.set(el,m={});if(e!=null){m[a]=e;el.setAttribute(a,e);}else m[a]=v;}};
  const tout=r=>{if(r.nodeType===3)return txt(r);if(r.nodeType!==1)return;
   const w=document.createTreeWalker(r,NodeFilter.SHOW_TEXT);let n;const L=[];while(n=w.nextNode())L.push(n);L.forEach(txt);
   if(r.matches('[title],[aria-label],[placeholder]'))att(r);r.querySelectorAll('[title],[aria-label],[placeholder]').forEach(att);};
  fetch((GPX?'../':'')+'en.json').then(r=>r.ok?r.json():null).then(d=>{if(!d)return;D=d;document.documentElement.lang='en';
   const t=tr(document.title);if(t)document.title=t;tout(document.body);
   new MutationObserver(M=>{for(const m of M){if(m.type==='characterData')txt(m.target);else if(m.type==='attributes')att(m.target);else m.addedNodes.forEach(tout);}})
    .observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:ATT});}).catch(()=>{});
 }
}
