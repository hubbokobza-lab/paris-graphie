/* ===== application installable (PWA) : bouton d'installation et service worker ===== */
{
 const inFrame=(()=>{try{return self!==top;}catch(e){return true;}})();
 const standalone=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
 const ua=navigator.userAgent,iOS=/iPhone|iPad|iPod/.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1),
  macSafari=!iOS&&/Macintosh/.test(ua)&&/Safari\//.test(ua)&&!/Chrome|Chromium|Edg|Firefox/.test(ua);
 if(!inFrame&&'serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js').catch(()=>{});
 const b=$('#instb');
 if(b&&!inFrame&&!standalone){
  if(window.__bip||iOS||macSafari)b.hidden=false;
  const tip=html=>{let p=$('#instp');if(p)p.remove();p=document.createElement('div');p.id='instp';p.setAttribute('role','status');p.innerHTML=html+'<button type="button" aria-label="Fermer">×</button>';document.body.appendChild(p);p.querySelector('button').onclick=()=>p.remove();};
  b.onclick=async()=>{
   if(window.__bip){const e=window.__bip;window.__bip=null;e.prompt();const r=await e.userChoice.catch(()=>null);if(r&&r.outcome==='accepted')b.hidden=true;return;}
   if(iOS)tip('Dans Safari, touchez <b>Partager</b> (le carré avec une flèche), puis <b>Sur l\'écran d\'accueil</b>. Paris-graphie s\'ouvrira ensuite comme une application.');
   else if(macSafari)tip('Dans Safari, menu <b>Fichier</b> puis <b>Ajouter au Dock</b>.');
   else tip('Votre navigateur ne propose pas l\'installation directe. Dans Chrome ou Edge, une icône d\'installation apparaît à droite de la barre d\'adresse.');
  };
  addEventListener('appinstalled',()=>{b.hidden=true;});
 }
}
