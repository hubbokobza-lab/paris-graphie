/* ===== mode ArchiCAD : la page est servie par le relais local « Paris-graphie pour ArchiCAD » (palette Tapir) ===== */
var ACM=null;
{
 const isLocal=/^(127\.0\.0\.1|localhost)$/.test(location.hostname);
 /* le bouton ArchiCAD n'apparaît que tant que le relais répond et qu'ArchiCAD est joignable ; contrôle toutes les 10 s */
 const setAc=j=>{ACM=j&&j.ok?j:null;$('#zac').hidden=!ACM;const ab=$('#cutac');if(ab)ab.hidden=!ACM;
  let b=$('#acbar');if(!ACM){if(b)b.remove();if(!j)return;}
  if(!b){b=document.createElement('div');b.id='acbar';document.body.appendChild(b);}
  b.classList.toggle('off',!ACM);
  b.innerHTML=ACM?'<b>Mode ArchiCAD</b> · '+(ACM.project?'projet « '+esc(ACM.project)+' »':'connecté')+' · Export <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg> puis ArchiCAD pour importer une zone ; bouton ArchiCAD dans la fenêtre Coupe':'<b>ArchiCAD non joignable</b> · ouvrez un projet dans ArchiCAD, la connexion revient seule';};
 const chk=()=>!/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname)?null:fetch('/__archicad/status',{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null).then(j=>{setAc(j&&j.ok!==undefined?j:null);if(j&&j.ok!==undefined)setTimeout(chk,10000);});
 if(isLocal)chk();
}
/* relief du site (grille de 10 m, décimètres NGF) pour l'origine et le terrain */
let MNTG=null;const mntGrid=()=>MNTG||(MNTG=getBin('mnt.json').then(b=>{const hl=new DataView(b).getUint32(0,true),h=JSON.parse(new TextDecoder().decode(new Uint8Array(b,4,hl)));return {h,q:new Uint16Array(b.slice(4+hl))};}));
const mntAt=(G,x,y)=>{const {h,q}=G,fx=(x-h.x0)/h.r,fy=(y-h.y0)/h.r,i=Math.max(0,Math.min(h.nx-2,Math.floor(fx))),j=Math.max(0,Math.min(h.ny-2,Math.floor(fy))),u=Math.min(1,Math.max(0,fx-i)),v=Math.min(1,Math.max(0,fy-j)),g=(a,b)=>q[b*h.nx+a]/10;
 return g(i,j)*(1-u)*(1-v)+g(i+1,j)*u*(1-v)+g(i,j+1)*(1-u)*v+g(i+1,j+1)*u*v;};
async function acPost(body){const r=await fetch('/__archicad/import',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const j=await r.json().catch(()=>({ok:false,error:'réponse illisible du relais'}));if(!j.ok)throw new Error(j.error||'échec');return j;}
async function acSendCut(btn,dxf,name){const t=btn.textContent;btn.disabled=true;btn.textContent='Envoi…';
 try{const j=await acPost({kind:'coupe',name:name+' · '+new Date().toLocaleDateString('fr-FR'),dxf});btn.textContent='Feuille de travail créée';xMsg('Coupe envoyée dans ArchiCAD : feuille de travail « '+esc(j.worksheet||name)+' » ('+j.lines+' traits, '+j.texts+' textes).');}
 catch(e){btn.textContent='Échec';alert('ArchiCAD : '+e.message);}setTimeout(()=>{btn.textContent=t;btn.disabled=false;},2500);}
function acPanel(R){
 const [X0,Y0,X1,Y1]=R;let O=[(X0+X1)/2,(Y0+Y1)/2],picking=false;
 let w=$('#acw');if(w)w.remove();w=document.createElement('div');w.id='acw';w.setAttribute('role','dialog');w.setAttribute('aria-label','Importer dans ArchiCAD');
 w.innerHTML='<div class="acb"><div class="ach"><b>Importer dans ArchiCAD</b><button type="button" class="acx" aria-label="Fermer">✕</button></div>'+
  '<p class="acz">Zone de '+Math.round(X1-X0)+' × '+Math.round(Y1-Y0)+' m. Tout va dans le calque ArchiCAD, sans géoréférencement.</p>'+
  '<div class="acr"><b>Origine (0,0 du projet)</b><label><input type="radio" name="aco" value="c" checked> Centre de la zone</label><label><input type="radio" name="aco" value="p"> Point choisi sur la carte <button type="button" class="acpick">Choisir…</button></label><div class="aco"></div></div>'+
  '<div class="acr"><b>0 du projet</b><label><input type="text" class="acz0" inputmode="decimal" size="7"> m NGF <span class="acg"></span></label></div>'+
  '<div class="acr"><b>Éléments</b><label><input type="checkbox" class="ac2d" checked> Plan 2D : bâtiments, calques affichés, noms de rues</label><label><input type="checkbox" class="ac3d" checked> Bâtiments en volumes (hauteur médiane)</label><label><input type="checkbox" class="acmx"> Surcroît jusqu\'à la hauteur maximale</label><label><input type="checkbox" class="actr" checked> Terrain (relief au pas de 10 m)</label></div>'+
  '<button type="button" class="acgo">Envoyer à ArchiCAD</button><div class="acs" role="status"></div></div>';
 document.body.appendChild(w);const q=c=>w.querySelector(c);
 const close=()=>{w.remove();ACO=null;draw();};q('.acx').onclick=close;
 const upd=async()=>{const G=await mntGrid().catch(()=>null);const z=G?mntAt(G,O[0],O[1]):null;q('.aco').textContent='Origine : '+(q('input[value=p]').checked?'point choisi':'centre de la zone')+(z!=null?' · sol à '+fr(z,2)+' m NGF':'');
  if(z!=null){q('.acg').textContent='(sol à l\'origine : '+fr(z,2)+' m)';if(!q('.acz0').dataset.touched)q('.acz0').value=String(Math.round(z));}ACO=O;draw();};
 q('.acz0').oninput=()=>{q('.acz0').dataset.touched=1;};
 w.querySelectorAll('input[name=aco]').forEach(r=>r.onchange=()=>{if(r.value==='c'){O=[(X0+X1)/2,(Y0+Y1)/2];upd();}else pick();});
 const pick=()=>{q('input[value=p]').checked=true;picking=true;snapCad();w.hidden=true;cv.style.cursor='crosshair';xMsg('Cliquez le point qui sera l\'origine (0,0) du projet ArchiCAD');
  const h=e=>{if(!picking)return;e.stopImmediatePropagation();e.preventDefault();picking=false;cv.removeEventListener('pointerdown',h,true);O=snapW(s2w(e.clientX,e.clientY)).p;cv.style.cursor='';xMsg('');w.hidden=false;upd();};cv.addEventListener('pointerdown',h,true);};
 q('.acpick').onclick=pick;
 q('.acgo').onclick=async()=>{const go=q('.acgo'),st=q('.acs');go.disabled=true;st.textContent='Préparation…';
  try{const Z0=parseFloat(String(q('.acz0').value).replace(',','.'));if(!isFinite(Z0))throw new Error('indiquez le 0 du projet en m NGF');
   const kx=111320*Math.cos(H.lat0*Math.PI/180),toL=(x,y)=>L93(H.lon0+x/kx,H.lat0+y/110574),o93=toL(O[0],O[1]),loc=(x,y)=>{const p=toL(x,y);return [+(p[0]-o93[0]).toFixed(3),+(p[1]-o93[1]).toFixed(3)];},body={kind:'plan',z0:Z0,origin93:o93,zone:[X1-X0,Y1-Y0]};
   if(q('.ac2d').checked){const r=await geoDxf(R);body.dxf=await r.blob.text();}
   const M=[],wantMx=q('.acmx').checked;
   if(q('.ac3d').checked||wantMx){for(let s=0;s<N;s++){if(bbox[4*s+2]<X0||bbox[4*s]>X1||bbox[4*s+3]<Y0||bbox[4*s+1]>Y1||!HM[s])continue;
     const rings=[];let ring=[],prev=-1;for(let e=edgS[s];e<edgS[s+1];e+=2){const a=edg[e],b=edg[e+1];if(a!==prev){if(ring.length)rings.push(ring);ring=[loc(pos[2*a],pos[2*a+1])];}else ring.push(loc(pos[2*a],pos[2*a+1]));prev=b;}if(ring.length)rings.push(ring);
     const zb=ZG[s]/10-Z0,hm=HM[s]/10,hx=HX[s]/10;if(q('.ac3d').checked)M.push({rings,z0:zb,z1:zb+hm,id:'PG-'+s});if(wantMx&&hx>hm+.5)M.push({rings,z0:zb+hm,z1:zb+hx,id:'PG-'+s+'-max'});}}
   body.morphs=M;
   if(q('.actr').checked){const G=await mntGrid(),st_=10,nx=Math.min(150,Math.floor((X1-X0)/st_)+2),ny=Math.min(150,Math.floor((Y1-Y0)/st_)+2),xs=[],ys=[],Zt=[];
    for(let i=0;i<nx;i++)xs.push(X0+(X1-X0)*i/(nx-1));for(let j=0;j<ny;j++)ys.push(Y0+(Y1-Y0)*j/(ny-1));let zmin=1e9;
    const a=loc(X0,Y0),b=loc(X1,Y1),lx_=xs.map((_,i)=>+(a[0]+(b[0]-a[0])*i/(nx-1)).toFixed(3)),ly_=ys.map((_,j)=>+(a[1]+(b[1]-a[1])*j/(ny-1)).toFixed(3));
    for(const y of ys){const row=[];for(const x of xs){const z=mntAt(G,x,y)-Z0;row.push(+z.toFixed(2));if(z<zmin)zmin=z;}Zt.push(row);}
    body.terrain={xs:lx_,ys:ly_,Z:Zt,zbot:+(zmin-3).toFixed(2)};}
   st.textContent='Envoi à ArchiCAD…';const j=await acPost(body);
   st.innerHTML='Importé dans ArchiCAD : '+(j.lines?j.lines+' traits, ':'')+(j.texts?j.texts+' textes, ':'')+(j.morphs?j.morphs+' volumes, ':'')+(j.terrain?'terrain, ':'')+'origine '+(q('input[value=p]').checked?'au point choisi':'au centre de la zone')+', 0 = '+fr(Z0,2)+' m NGF.'+(j.failed?' '+j.failed+' éléments refusés par ArchiCAD.':'');}
  catch(e){st.textContent='Échec : '+e.message;}go.disabled=false;};
 upd();}
var ACO=null;   /* var : lu par le rendu avant que ce fichier ne soit atteint */
function drawAcO(){if(!ACO)return;const k=view.k,x=(ACO[0]-view.cx)*k+W/2,y=Hh/2-(ACO[1]-view.cy)*k;lx.setTransform(dpr,0,0,dpr,0,0);lx.strokeStyle='#ffd27f';lx.lineWidth=2;
 lx.beginPath();lx.moveTo(x-12,y);lx.lineTo(x+12,y);lx.moveTo(x,y-12);lx.lineTo(x,y+12);lx.stroke();lx.beginPath();lx.arc(x,y,6,0,6.2832);lx.stroke();lx.fillStyle='#ffd27f';lx.font='600 11px Inter, system-ui, sans-serif';lx.fillText('0,0',x+9,y-8);}
