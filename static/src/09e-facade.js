/* ---------- vue de la rue : façade redressée à partir d'une photo 360° de Panoramax ----------
   À la demande (bouton de la fiche), rien n'est chargé avant. Étapes :
   1. photos de Panoramax à moins de 60 m du bâtiment (API ouverte, sans clé) ; on garde les 360° prises depuis la rue ;
   2. choix : la photo d'où la façade occupe un angle de 50 à 80°, vue de face, sans autre bâtiment entre les deux, la plus récente ;
   3. visée : plan de projection parallèle à la façade (corde entre les deux angles extrêmes vus), axe horizontal : les verticales
      restent verticales et les horizontales de la façade le restent aussi, comme avec un objectif à décentrement ;
   4. cadrage : largeur de la façade, du trottoir au faîtage (hauteur maximale Apur) ;
   5. tirage : niveaux étirés entre le 1er et le 99e centile, léger contraste, saturation adoucie.
   Limites : la photo doit être de niveau (c'est le cas des campagnes professionnelles) ; arbres, véhicules et échafaudages restent. */
const PNX='https://api.panoramax.xyz/api/search',FAC=new Map(),FAC_SGN=[1,1];
const facVerts=B=>{const P=[];for(const b of B){const seen=new Set();for(let t=triS[b];t<triS[b+1];t++){const i=idx[t];if(seen.has(i))continue;seen.add(i);P.push([pos[2*i],pos[2*i+1]]);}}return P;};
const facClear=(ax,ay,bx,by,own)=>{const D=Math.hypot(bx-ax,by-ay),n=Math.ceil(D/1.5);for(let i=1;i<n;i++){const s=pick(ax+(bx-ax)*i/n,ay+(by-ay)*i/n);if(s>=0&&!own.has(s))return false;}return true;};
/* arêtes libres : côtés du contour des bâtiments (arêtes d'un seul triangle) qui donnent sur du vide, avec leur normale sortante */
function facEdges(B,own){const E=[];for(const b of B){const M=new Map();for(let t=triS[b];t<triS[b+1];t+=3)for(let k=0;k<3;k++){const a=idx[t+k],c=idx[t+(k+1)%3],key=a<c?a+'_'+c:c+'_'+a;M.set(key,M.has(key)?null:[a,c]);}
  for(const e of M.values()){if(!e)continue;const ax=pos[2*e[0]],ay=pos[2*e[0]+1],bx=pos[2*e[1]],by=pos[2*e[1]+1],L=Math.hypot(bx-ax,by-ay);if(L<1)continue;const mx=(ax+bx)/2,my=(ay+by)/2;let nx=(by-ay)/L,ny=-(bx-ax)/L;
   const s1=pick(mx+nx*1.5,my+ny*1.5),s2=pick(mx-nx*1.5,my-ny*1.5);if(s1===b&&s2!==b){nx=-nx;ny=-ny;}else if(!(s2===b&&s1!==b))continue;
   const o=pick(mx+nx*2.5,my+ny*2.5);if(o>=0)continue;E.push({ax,ay,bx,by,mx,my,nx,ny,L});}}return E;}
/* pour une photo en (cx,cy) : la façade vue = l'arête libre la plus longue tournée vers la caméra, et celles qui la prolongent */
function facGeom(cx,cy,E,own){const V=E.filter(e=>(cx-e.mx)*e.nx+(cy-e.my)*e.ny>3&&facClear(cx,cy,e.mx+e.nx*.8,e.my+e.ny*.8,own));if(!V.length)return null;
 let best=null;for(const e0 of V){let L=0;const G=[];for(const e of V){if(e.nx*e0.nx+e.ny*e0.ny<.978)continue;if(Math.abs((e.mx-e0.mx)*e0.nx+(e.my-e0.my)*e0.ny)>3)continue;L+=e.L;G.push(e);}if(!best||L>best.L)best={L,G,e0};}
 const {e0,G}=best,nx=e0.nx,ny=e0.ny,tx=-ny,ty=nx,dn=(cx-e0.mx)*nx+(cy-e0.my)*ny;if(dn<4)return null;
 let u0=1e9,u1=-1e9;for(const e of G)for(const [x,y] of [[e.ax,e.ay],[e.bx,e.by]]){const u=((x-cx)*tx+(y-cy)*ty)/dn;if(u<u0)u0=u;if(u>u1)u1=u;}
 /* le plan regarde vers la façade : sa normale est l'opposé de la normale sortante */
 return {span:Math.atan(u1)-Math.atan(u0),obl:Math.abs(Math.atan((u0+u1)/2)),dn,L:best.L,tx,ty,nx:-nx,ny:-ny,u0,u1,vis:true};}
async function facFind(B){const s=B[0],[lo,la]=bldLonLat(s),own=new Set(B),V=facEdges(B,own);if(!V.length)return {n:0,C:[]};
 const j=await (await fetch(PNX+'?place_position='+lo.toFixed(6)+','+la.toFixed(6)+'&place_distance=0-70&limit=300')).json();
 const C=[];for(const f of j.features||[]){const p=f.properties||{},io=p['pers:interior_orientation']||{};if(io.field_of_view!==360||!f.assets||!f.assets.hd)continue;
  const [cx,cy]=llToW(f.geometry.coordinates[0],f.geometry.coordinates[1]);if(pick(cx,cy)>=0)continue;const G=facGeom(cx,cy,V,own);if(!G||!G.vis)continue;
  const an=+(p.datetime||'').slice(0,4)||2000,sp=G.span*180/Math.PI;
  if(sp<25||sp>128||G.obl>.61||G.L<5)continue;C.push({f,G,cx,cy,sc:-Math.abs(sp-60)/12-G.obl*180/Math.PI/8+(an-2020)*.3+Math.min(G.L,40)/8+Math.min(p['panoramax:horizontal_pixel_density']||(io.sensor_array_dimensions||[0])[0]/360||0,34)/3+(/IMAJING|Ladybug|MOSAIC|Trimble|Leica/i.test((p.exif||{})['Exif.Image.Make']||'')?30:p['pers:roll']!=null?6:0)});}
 C.sort((a,b)=>b.sc-a.sc);return {n:(j.features||[]).length,C};}
const facImg=u=>new Promise((ok,ko)=>{const i=new Image();i.crossOrigin='anonymous';i.onload=()=>ok(i);i.onerror=()=>ko(new Error('image'));i.src=u;});
/* rendu : chaque pixel du plan (u le long de la façade, v vers le haut) est lu dans la photo équirectangulaire, avec interpolation */
async function facRender(c,B){const {G,f}=c,p=f.properties,im=await facImg(isMob()?f.assets.sd.href:f.assets.hd.href),W=im.naturalWidth,Hh=im.naturalHeight;
 const hb=Math.max(...B.map(b=>HX[b]/10)),cam=2.4,mg=.06*(G.u1-G.u0),u0=G.u0-mg,u1=G.u1+mg,v0=-(cam+.6)/G.dn,v1=Math.min((hb-cam)/G.dn*1.12+.04,Math.tan(78*Math.PI/180));
 const ow=Math.min(1600,Math.max(700,Math.round((Math.atan(u1)-Math.atan(u0))*W/(2*Math.PI)))),oh=Math.round(ow*(v1-v0)/(u1-u0));if(ow<200||oh<100)throw new Error('cadre');
 const az0=(p['view:azimuth']||0)*Math.PI/180,azn=Math.atan2(G.nx,G.ny),pi=(p['pers:pitch']||0)*Math.PI/180*(window.FAC_SGN||FAC_SGN)[0],ro=(p['pers:roll']||0)*Math.PI/180*(window.FAC_SGN||FAC_SGN)[1];
 /* repère de l'appareil (droite, avant, haut) dans le repère est-nord-haut : cap, puis tangage, puis roulis */
 const cf=[Math.sin(az0)*Math.cos(pi),Math.cos(az0)*Math.cos(pi),Math.sin(pi)],r0=[Math.cos(az0),-Math.sin(az0),0],h0=[r0[1]*cf[2]-r0[2]*cf[1],r0[2]*cf[0]-r0[0]*cf[2],r0[0]*cf[1]-r0[1]*cf[0]];
 const cr=[0,1,2].map(k=>r0[k]*Math.cos(ro)+h0[k]*Math.sin(ro)),chh=[0,1,2].map(k=>-r0[k]*Math.sin(ro)+h0[k]*Math.cos(ro));
 const nE=G.nx,nN=G.ny,tE=G.tx,tN=G.ty;      /* direction d'un point du plan : n + u·t + v·haut */
 const ll=(u,v)=>{const dE=nE+u*tE,dN=nN+u*tN,dU=v,m=Math.hypot(dE,dN,dU),x=(dE*cr[0]+dN*cr[1]+dU*cr[2])/m,y=(dE*cf[0]+dN*cf[1]+dU*cf[2])/m,z=(dE*chh[0]+dN*chh[1]+dU*chh[2])/m;return [Math.atan2(x,y),Math.asin(Math.max(-1,Math.min(1,z)))];};
 const l0=ll((u0+u1)/2,(v0+v1)/2)[0],rel=a=>{a-=l0;return Math.atan2(Math.sin(a),Math.cos(a));};let aL=9,aR=-9,pT=-9,pB=9;
 for(let i=0;i<=24;i++)for(let k=0;k<=24;k++){const [lo2,la2]=ll(u0+(u1-u0)*i/24,v0+(v1-v0)*k/24),a=rel(lo2);if(a<aL)aL=a;if(a>aR)aR=a;if(la2>pT)pT=la2;if(la2<pB)pB=la2;}
 aL-=.02;aR+=.02;pT=Math.min(Math.PI/2,pT+.02);pB=Math.max(-Math.PI/2,pB-.02);
 const x0=Math.floor(((((l0+aL)/(2*Math.PI)+.5)%1)+1)%1*W),cw=Math.min(W,Math.ceil((aR-aL)/(2*Math.PI)*W)+2),y0=Math.max(0,Math.floor((.5-pT/Math.PI)*Hh)),ch=Math.min(Hh-y0,Math.ceil((pT-pB)/Math.PI*Hh)+2);
 const src=document.createElement('canvas');src.width=cw;src.height=ch;const sx=src.getContext('2d',{willReadFrequently:true});
 sx.drawImage(im,x0,y0,Math.min(cw,W-x0),ch,0,0,Math.min(cw,W-x0),ch);if(x0+cw>W)sx.drawImage(im,0,y0,x0+cw-W,ch,W-x0,0,x0+cw-W,ch);
 const S=sx.getImageData(0,0,cw,ch).data,out=document.createElement('canvas');out.width=ow;out.height=oh;const ox=out.getContext('2d'),O=ox.createImageData(ow,oh),o=O.data,hist=new Uint32Array(256),kx=W/(2*Math.PI),ky=Hh/Math.PI;
 for(let y=0;y<oh;y++){const v=v1-(y+.5)/oh*(v1-v0);for(let x=0;x<ow;x++){const u=u0+(x+.5)/ow*(u1-u0),[lo2,la2]=ll(u,v);
   let fx=(rel(lo2)-aL)*kx,fy=(.5-la2/Math.PI)*Hh-y0;fx=Math.min(cw-1.001,Math.max(0,fx));fy=Math.min(ch-1.001,Math.max(0,fy));
   const ix=fx|0,iy=fy|0,dx=fx-ix,dy=fy-iy,k=(iy*cw+ix)*4,k2=k+cw*4,q=(y*ow+x)*4;
   for(let c2=0;c2<3;c2++)o[q+c2]=(S[k+c2]*(1-dx)+S[k+4+c2]*dx)*(1-dy)+(S[k2+c2]*(1-dx)+S[k2+4+c2]*dx)*dy;
   o[q+3]=255;hist[(o[q]*.299+o[q+1]*.587+o[q+2]*.114)|0]++;}
  if(y%120===0)await tick();}
 /* tirage : niveaux entre le 1er et le 99e centile, courbe en S légère, saturation à 82 % */
 let n=ow*oh,a=0,lo=0,hi=255;for(let i=0;i<256;i++){a+=hist[i];if(a>=n*.01){lo=i;break;}}a=0;for(let i=255;i>=0;i--){a+=hist[i];if(a>=n*.01){hi=i;break;}}if(hi-lo<40){lo=0;hi=255;}
 const lut=new Uint8ClampedArray(256);for(let i=0;i<256;i++){let t=Math.min(1,Math.max(0,(i-lo)/(hi-lo)));t=t-.1*Math.sin(2*Math.PI*t)/(2*Math.PI)*2;lut[i]=t*255;}
 for(let q=0;q<o.length;q+=4){const r=lut[o[q]],g=lut[o[q+1]],b=lut[o[q+2]],l=r*.299+g*.587+b*.114;o[q]=l+(r-l)*.82;o[q+1]=l+(g-l)*.82;o[q+2]=l+(b-l)*.82;}
 ox.putImageData(O,0,0);const ex=p.exif||{},d=(p.datetimetz||p.datetime||'').slice(0,10);
 return {url:out.toDataURL('image/jpeg',.9),w:ow,h:oh,id:f.id,date:d,aut:ex['Exif.Image.Artist']||p['geovisio:producer']||'contributeur de Panoramax',lic:p.license==='etalab-2.0'?'Licence Ouverte 2.0':(p.license||''),lo:f.geometry.coordinates[0],la:f.geometry.coordinates[1],az:Math.round(azn*180/Math.PI+360)%360,dist:Math.round(G.dn)};}
const facKey=B=>B.slice().sort((a,b)=>a-b).join(',');
const facSV=(lo,la,az)=>'https://www.google.com/maps/@?api=1&map_action=pano&viewpoint='+la.toFixed(6)+','+lo.toFixed(6)+(az!=null?'&heading='+az:'');
/* bouton « Rue » de la barre d'outils : Street View sur l'immeuble sélectionné, sinon au centre de la carte */
{const b=$('#zsv');if(b)b.onclick=()=>{const kx=111320*Math.cos(H.lat0*Math.PI/180),[lo,la]=sel>=0?bldLonLat(sel):[H.lon0+view.cx/kx,H.lat0+view.cy/110574];window.open(facSV(lo,la),'_blank','noopener');};}
function facHtml(R,s){const [lo,la]=bldLonLat(s);
 if(!R)return '<button type="button" class="shb" id="facb">Chercher une vue de la façade</button> <a class="k" href="'+facSV(lo,la)+'" target="_blank" rel="noopener">Ouvrir dans Street View</a>';
 if(R.err)return '<div class="k">'+esc(R.err)+' <a href="'+facSV(lo,la)+'" target="_blank" rel="noopener">Ouvrir dans Street View</a></div>';
 const fd=R.date?R.date.slice(8,10)+'/'+R.date.slice(5,7)+'/'+R.date.slice(0,4):'';
 return '<figure class="facf"><img src="'+R.url+'" alt="Façade sur rue, vue redressée" width="'+R.w+'" height="'+R.h+'"><figcaption class="k">Vue redressée, prise à '+R.dist+' m de la façade'+(fd?' le '+fd:'')+'. Photo : '+esc(R.aut)+', '+esc(R.lic)+', via <a href="https://api.panoramax.xyz/#focus=pic&pic='+R.id+'" target="_blank" rel="noopener">Panoramax</a> ; recadrage, redressement et tirage par Paris-graphie. <a href="'+facSV(R.lo,R.la,R.az)+'" target="_blank" rel="noopener">Street View</a></figcaption></figure>'+(R.nc>1?'<button type="button" class="shb" id="facb" data-i="'+(R.i+1)+'">Essayer une autre photo ('+((R.i+1)%R.nc+1)+' sur '+R.nc+')</button>':'');}
const facItems=R=>[{t:'Façade sur rue, vue redressée, prise à '+R.dist+' m le '+R.date+'. Photo : '+R.aut+', '+R.lic+', via Panoramax.',s:'Panoramax (IGN, OpenStreetMap France)',u:'https://api.panoramax.xyz/#focus=pic&pic='+R.id,img:R.url}];
function facSection(s,sec){const B=covB(s),R=FAC.get(facKey(B));
 sec('rue','Vue de la rue','<div id="facr">'+facHtml(R,s)+'</div>',R&&R.url?facItems(R):[]);}
function facBind(cb,s){const b=cb.querySelector('#facb');if(!b)return;
 b.onclick=async()=>{const r=cb.querySelector('#facr'),B=covB(s),k=facKey(B);r.innerHTML='<div class="k">Recherche d\'une photo de la rue…</div>';let R;
  try{const F=await facFind(B);if(!F.C.length)R={err:F.n?'Aucune photo 360° de Panoramax ne montre cette façade de face ('+F.n+' photos à proximité).':'Panoramax n\'a pas de photo de cette rue.'};
   else{const i=(b.dataset.i|0)%F.C.length;r.innerHTML='<div class="k">Redressement de la façade…</div>';R=await facRender(F.C[i],B);R.i=i;R.nc=F.C.length;if(window.FAC_DBG)R.aut+=' [tangage '+F.C[i].f.properties['pers:pitch']+', roulis '+F.C[i].f.properties['pers:roll']+']';}}
  catch(e){console.error(e);R={err:'La vue de la façade n\'a pas pu être préparée.'};}
  FAC.set(k,R);if(document.body.contains(r))r.innerHTML=facHtml(R,s);facBind(cb,s);
  if(R.url&&typeof PCTX!=='undefined'&&PCTX&&PCTX.M){const x=PCTX.M.find(z=>z.id==='rue');if(x)x.items=facItems(R);}};}
