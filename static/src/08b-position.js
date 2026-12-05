/* Position de l'utilisateur sur la carte. Pas de bouton : le navigateur demande l'autorisation au chargement.
   La position reste dans la page : elle n'est ni écrite dans l'adresse de la page, ni enregistrée, ni envoyée.
   Refus, appareil sans position, position hors de la carte : rien ne change, sans message. */
var POS=null;   /* [x, y, précision en mètres] en coordonnées de la carte ; « var » : drawLabels peut passer avant cette ligne */
function drawPos(){
 if(!POS)return;const k=view.k,x=(POS[0]-view.cx)*k+W/2,y=Hh/2-(POS[1]-view.cy)*k,r=POS[2]*k;
 if(x+r<-12||y+r<-12||x-r>W+12||y-r>Hh+12)return;
 lx.setTransform(dpr,0,0,dpr,0,0);lx.save();
 if(r>11){lx.beginPath();lx.arc(x,y,r,0,6.2832);lx.fillStyle='rgba(26,115,232,.13)';lx.fill();lx.lineWidth=1;lx.strokeStyle='rgba(26,115,232,.45)';lx.stroke();}   /* cercle de précision */
 lx.beginPath();lx.arc(x,y,9,0,6.2832);lx.fillStyle='#fff';lx.shadowColor='rgba(0,0,0,.35)';lx.shadowBlur=4;lx.fill();lx.shadowBlur=0;
 lx.beginPath();lx.arc(x,y,6,0,6.2832);lx.fillStyle='#1a73e8';lx.fill();
 lx.restore();
}
if(navigator.geolocation&&window.isSecureContext&&window.top===window&&!/[?&]embed=/.test(location.search))apres2(()=>{
 /* la carte ne se déplace vers la position qu'une fois, et seulement si rien d'autre n'a été demandé :
    ni lien vers un immeuble, une coupe ou une zone, ni geste de l'utilisateur depuis l'ouverture */
 const direct=/[?&](adresses|q|adr|b|z|r|rv|c|coupe|tuto)=/.test(location.search)||location.hash.length>1;
 let premier=true,wid=null,refus=false,geste=false;const g=()=>{geste=true;};
 cv.addEventListener('pointerdown',g,{once:true});cv.addEventListener('wheel',g,{once:true,passive:true});
 for(const [q,ev] of [['#zoom','click'],['#q','input']]){const e=$(q);if(e)e.addEventListener(ev,g,{once:true});}
 const tuto=()=>{const e=$('#tuw');return !!(e&&e.getClientRects().length);};
 /* dans cette carte : dans son emprise, et pas dans une carte voisine du Grand Paris */
 const chez=(x,y)=>x>=EXT[0]&&x<=EXT[2]&&y>=EXT[1]&&y<=EXT[3]&&(GPOWN?pip(GPOWN,x,y):!gpAt(x,y));
 const recu=p=>{
  const c=p.coords;if(!isFinite(c.longitude)||!isFinite(c.latitude))return;
  const [x,y]=llToW(c.longitude,c.latitude);POS=[x,y,isFinite(c.accuracy)?c.accuracy:0];
  if(premier){premier=false;
   gpLoad().then(()=>{   /* les contours des cartes voisines sont là : on sait si la position est dans cette carte */
    if(direct||geste||sel>=0||tuto()||!POS||!chez(POS[0],POS[1])||POS[2]>1500)return;
    const K=Math.max(view.k,Math.min(1.6,Math.min(W,Hh)/(2.6*Math.max(POS[2],90))));   /* le cercle de précision tient à l'écran ; 1,6 px par mètre au plus */
    view.k=K;view.cx=POS[0]-(isMob()?0:340)/2/K;view.cy=POS[1]-sheetH()/2/K;draw();
   });}
  draw();
 };
 const suivre=()=>{if(wid===null&&!refus)wid=navigator.geolocation.watchPosition(recu,e=>{if(e&&e.code===1){refus=true;arreter();}},{enableHighAccuracy:true,maximumAge:10000,timeout:30000});};
 const arreter=()=>{if(wid!==null){navigator.geolocation.clearWatch(wid);wid=null;}};
 document.addEventListener('visibilitychange',()=>{if(document.hidden)arreter();else suivre();});   /* onglet caché : le récepteur est relâché */
 if(!document.hidden)suivre();
});
