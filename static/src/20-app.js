/* ===== application installable (PWA) : guide d'installation par appareil et service worker ===== */
{
 const inFrame=(()=>{try{return self!==top;}catch(e){return true;}})();
 const standalone=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
 const ua=navigator.userAgent,iOS=/iPhone|iPad|iPod/.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1),android=/Android/.test(ua),
  mac=!iOS&&/Macintosh|Mac OS X/.test(ua),win=/Windows/.test(ua);
 const dev=iOS?'ios':android?'android':mac?'mac':win?'win':'win';
 if(!inFrame&&'serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js').catch(()=>{});
 const SITE_='https://paris-graphie.bouchaudarchitectes.com/';
 const ST={
  ios:['iPhone et iPad','<ol><li>Ouvrez <b>paris-graphie.bouchaudarchitectes.com</b> dans <b>Safari</b>.</li><li>Touchez le bouton <b>Partager</b> (le carré avec une flèche vers le haut ; sur les iPhone récents, il est dans le menu <b>···</b> en bas à droite).</li><li>Faites défiler et touchez <b>Sur l\'écran d\'accueil</b>, puis <b>Ajouter</b>.</li></ol><p>L\'icône Paris-graphie apparaît sur l\'écran d\'accueil ; elle s\'ouvre en plein écran, comme une application.</p>'],
  android:['Android','<ol><li>Ouvrez <b>paris-graphie.bouchaudarchitectes.com</b> dans <b>Chrome</b>.</li><li>Touchez le menu <b>⋮</b> en haut à droite.</li><li>Touchez <b>Ajouter à l\'écran d\'accueil</b>, puis <b>Installer</b>.</li></ol><p>Paris-graphie rejoint vos applications et s\'ouvre en plein écran.</p>'],
  mac:['Mac','<p><b>Avec Safari</b> (macOS Sonoma ou plus récent)</p><ol><li>Ouvrez <b>paris-graphie.bouchaudarchitectes.com</b>.</li><li>Menu <b>Fichier</b>, puis <b>Ajouter au Dock</b>, puis <b>Ajouter</b>.</li></ol><p><b>Avec Chrome ou Edge</b></p><ol><li>Cliquez l\'icône d\'installation (un écran avec une flèche) à droite de la barre d\'adresse.</li><li>Ou passez par le menu <b>⋮</b> (Chrome) ou <b>···</b> (Edge) : <b>Installer Paris-graphie</b> ou <b>Applications</b>, puis <b>Installer ce site en tant qu\'application</b>.</li></ol><p>Paris-graphie s\'ouvre ensuite dans sa propre fenêtre, depuis le Dock et le Launchpad.</p>'],
  win:['Windows','<p><b>Avec Edge</b></p><ol><li>Ouvrez <b>paris-graphie.bouchaudarchitectes.com</b>.</li><li>Cliquez l\'icône d\'installation à droite de la barre d\'adresse, ou menu <b>···</b>, puis <b>Applications</b>, puis <b>Installer ce site en tant qu\'application</b>.</li></ol><p><b>Avec Chrome</b></p><ol><li>Cliquez l\'icône d\'installation (un écran avec une flèche) à droite de la barre d\'adresse.</li><li>Ou menu <b>⋮</b>, puis <b>Installer Paris-graphie</b> (selon la version : <b>Caster, enregistrer et partager</b>, puis <b>Installer la page en tant qu\'application</b>).</li></ol><p>Paris-graphie s\'ouvre ensuite dans sa propre fenêtre, depuis le menu Démarrer ; vous pouvez l\'épingler à la barre des tâches.</p>']};
 const ORD=['ios','android','mac','win'];
 const open_=()=>{let w=$('#instw');if(w)w.remove();w=document.createElement('div');w.id='instw';w.setAttribute('role','dialog');w.setAttribute('aria-label','Installer Paris-graphie');
  const direct=window.__bip&&!inFrame?'<button type="button" class="instgo">Installer maintenant</button>':'';
  const here=inFrame?'<p class="instn">Pour l\'installer, ouvrez d\'abord Paris-graphie dans son propre onglet : <a href="'+SITE_+'" target="_blank" rel="noopener">paris-graphie.bouchaudarchitectes.com</a></p>':standalone?'<p class="instn">Paris-graphie est déjà installé sur cet appareil.</p>':'';
  w.innerHTML='<div class="instb"><div class="insth"><b>Installer Paris-graphie</b><button type="button" class="instx" aria-label="Fermer">✕</button></div><p>Paris-graphie s\'installe comme une application, sans passer par un magasin d\'applications : rien à télécharger, pas d\'autorisation à donner, et c\'est toujours la dernière version qui s\'ouvre. Pour la retirer, supprimez l\'icône comme n\'importe quelle application.</p>'+here+direct+
   '<div class="instt" role="tablist">'+ORD.map(k=>'<button type="button" role="tab" data-k="'+k+'"'+(k===dev?' aria-selected="true"':'')+'>'+ST[k][0]+'</button>').join('')+'</div>'+ORD.map(k=>'<div class="instp" data-k="'+k+'"'+(k===dev?'':' hidden')+'>'+ST[k][1]+'</div>').join('')+'</div>';
  document.body.appendChild(w);
  const close=()=>w.remove();w.querySelector('.instx').onclick=close;w.addEventListener('click',e=>{if(e.target===w)close();});
  addEventListener('keydown',function k(e){if(e.key==='Escape'){close();removeEventListener('keydown',k);}});
  w.querySelectorAll('.instt button').forEach(b=>b.onclick=()=>{w.querySelectorAll('.instt button').forEach(x=>x.removeAttribute('aria-selected'));b.setAttribute('aria-selected','true');w.querySelectorAll('.instp').forEach(p=>p.hidden=p.dataset.k!==b.dataset.k);});
  const g=w.querySelector('.instgo');if(g)g.onclick=async()=>{const e=window.__bip;window.__bip=null;e.prompt();const r=await e.userChoice.catch(()=>null);if(r&&r.outcome==='accepted')close();else g.remove();};};
 /* Chrome et Edge (ordinateur et Android) : installation directe, en un clic ; ailleurs (Safari, Firefox) : le guide */
 const go=async()=>{const e=window.__bip;if(!e||inFrame||standalone)return open_();window.__bip=null;e.prompt();const r=await e.userChoice.catch(()=>null);
  if(r&&r.outcome==='accepted'){const b_=$('#instb'),a_=$('#acci');if(b_)b_.hidden=true;if(a_)a_.hidden=true;}};
 window.__pgInst=go;
 const b=$('#instb');if(b){if(standalone)b.hidden=true;else b.onclick=go;}
 if(standalone){const a=$('#acci');if(a)a.hidden=true;}
 if(window.__wantInst){window.__wantInst=0;go();}
 addEventListener('appinstalled',()=>{const b_=$('#instb'),a_=$('#acci');if(b_)b_.hidden=true;if(a_)a_.hidden=true;});
}

/* Grand Paris : minimap des cartes (03b-territoire.js) */
gpNav();
