/* Paris-graphie, application installée : la page est toujours prise sur le réseau (donc à jour) ;
   la dernière version reçue sert seulement de secours hors connexion. Les données ne sont pas mises en cache ici. */
const C='pg-page-v1';
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.mode!=='navigate')return;
  e.respondWith(fetch(r).then(res=>{if(res.ok){const c=res.clone();caches.open(C).then(k=>k.put('./',c));}return res;})
    .catch(()=>caches.open(C).then(k=>k.match('./')).then(m=>m||Response.error())));
});
