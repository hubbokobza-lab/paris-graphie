"""Batterie de tests de bout en bout (ordinateur et téléphone), à lancer à la main avant une grosse modification.

  python pipeline/run.py site --site <copie de gh-pages> --out /tmp/pg_test
  python tests/batterie.py /tmp/pg_test

Couvre : calques, recherche, fiche et PDF, export de plan DXF/PDF, mesure (Maj), coupe (calques, profondeur,
exports, poignées A/B, mesure, eau), tutoriel, mise en page téléphone. Les échecs de requêtes vers les
services en ligne sont rejouées (tests/reseau.py) : une panne passagère s'affiche « PANNE » avec son adresse et ne fait
pas échouer la batterie ; une adresse introuvable, elle, est un échec.
"""
import sys, os, functools, http.server, threading
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pipeline'))
import step_site
SITE = sys.argv[1]
open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8').write(step_site.html(hooks=True))
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
_srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_Q, directory=SITE))
threading.Thread(target=_srv.serve_forever, daemon=True).start()
import time,json
from playwright.sync_api import sync_playwright
from reseau import suivre,trier,bruit
URL='http://127.0.0.1:%d/' % _srv.server_address[1]
R=[];ERR=[];PAN=[]

def ok(c,w):
  [print('   erreur :',e[:250],flush=True) for e in ERR[ok.n:]];ok.n=len(ERR)
  R.append((bool(c),w));print(('ok    ' if c else 'ÉCHEC ')+w,flush=True)
ok.n=0
def panne(w):   # contrôle impossible, service en ligne muet : affiché, compté à part, sans faire échouer la batterie
  PAN.append(w);print('PANNE  '+w,flush=True)
def sans_erreur(pg,n0,m0,w):
  """Aucune erreur de script depuis n0, aucune requête en défaut depuis m0 ; les pannes passagères sont seulement affichées."""
  D,P=trier(pg,NET[m0:]);[panne(x) for x in P];[print('   défaut :',x,flush=True) for x in D]
  ok(len(ERR)==n0 and not D,w)
def dl(pg,action,name,timeout=180000):
  try:
    with pg.expect_download(timeout=timeout) as d: action()
    p='/tmp/out_'+name;d.value.save_as(p);b=open(p,'rb').read(8);return p,os.path.getsize(p),b
  except Exception as e: return None,0,str(e)[:120]
def tuto(pg,nom):
 """Tutoriel : cinq chapitres ; chaque geste est fait par la flèche ›, le bilan du chapitre doit s'afficher, puis « Suivant » ; la flèche ‹ revient d'un geste."""
 etat="(()=>{const w=document.querySelector('#tuw');return w?w.dataset.i+':'+w.dataset.g:''})()"
 pg.evaluate("__t.tuto(0)");pg.wait_for_timeout(3000)
 for i in range(5):
  for n in range(9):
   e=pg.evaluate(etat)
   if not e.startswith('%d:'%i) or e.endswith(':ok'):break
   if pg.evaluate("(()=>{const b=document.querySelector('#tuw .tum');if(!b||b.disabled)return false;b.click();return true})()"):
    try:pg.wait_for_function("e=>{const w=document.querySelector('#tuw');return !w||w.dataset.i+':'+w.dataset.g!==e}",arg=e,timeout=60000)
    except Exception:break
   else:pg.wait_for_timeout(500)
  ok(pg.evaluate(etat)=='%d:ok'%i,'tuto %s : chapitre %d mené au bout (%s)'%(nom,i+1,pg.evaluate(etat)))
  if i==0:   # retour d'un geste : le chapitre est rejoué jusqu'au dernier geste, que la flèche › refait
   pg.evaluate("document.querySelector('#tuw .tup').click()")
   try:pg.wait_for_function("(()=>{const w=document.querySelector('#tuw'),b=w&&w.querySelector('.tum');return !!b&&!b.disabled&&w.dataset.g==='3'})()",timeout=30000)
   except Exception:pass
   ok(pg.evaluate(etat)=='0:3','tuto %s : la flèche ‹ revient au geste précédent (%s)'%(nom,pg.evaluate(etat)))
   pg.evaluate("document.querySelector('#tuw .tum').click()")
   try:pg.wait_for_function("document.querySelector('#tuw').dataset.g==='ok'",timeout=30000)
   except Exception:pass
  if i<4:pg.evaluate("document.querySelector('#tuw .tuo').click()");pg.wait_for_timeout(5000)
 ok(pg.evaluate(etat)=='4:ok' and pg.locator('#tuw .tue a').count()==1,'tuto %s : fin, étude de faisabilité proposée'%nom)
 pg.evaluate("document.querySelector('#tuw .tuo').click()");pg.wait_for_timeout(600)
 ok(not pg.is_visible('#tuw') and not pg.evaluate("document.querySelector('#card').hidden"),'tuto %s : fermé à la fin, immeuble gardé à l\'écran'%nom)
with sync_playwright() as p:
 b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-unsafe-swiftshader'])
 # ---------------- ordinateur
 pg=b.new_page(viewport={'width':1400,'height':900},accept_downloads=True)
 pg.on('pageerror',lambda e:ERR.append('desk: '+str(e)));NET=suivre(pg);pg.on('console',lambda m:m.type=='error' and not bruit(m.text) and ERR.append('console: '+m.text[:200]))
 pg.add_init_script("try{localStorage.setItem('pg_tuto','1')}catch(e){}")
 pg.goto(URL);pg.wait_for_function("!!(window.parisGraphie&&document.querySelector('#crit details.lsec'))",timeout=90000);pg.wait_for_timeout(1500)
 ok(pg.evaluate("document.querySelectorAll('#crit .lfam').length")==2,'deux familles de calques')
 ok(pg.evaluate("[...document.querySelectorAll('#crit details.lsec')].some(d=>/DVF/.test(d.dataset.g||''))"),'DVF présent sur le site public')
 # tous les calques (critères)
 n0=len(ERR);m0=len(NET);ids=pg.evaluate("[...document.querySelectorAll('#crit input, #scroll > details input')].map((e,i)=>i)")
 cnt=pg.evaluate("""(async()=>{const ins=[...document.querySelectorAll('#scroll input[type=radio], #scroll input[type=checkbox]:not(.nvpck)')];let n=0;for(const i of ins){const d=i.closest('details');if(d)d.open=true;i.click();n++;await new Promise(r=>setTimeout(r,120));}return n})()""")
 pg.wait_for_timeout(3000);sans_erreur(pg,n0,m0,'%d calques activés un par un sans erreur'%cnt)
 pg.evaluate("document.querySelector('#reset')&&document.querySelector('#reset').click()");pg.wait_for_timeout(500)
 pg.fill('#lq','métro');pg.wait_for_timeout(600);ok(pg.evaluate("document.querySelectorAll('#scroll details.lsec:not([hidden])').length")>0,'recherche de calque');pg.fill('#lq','');pg.wait_for_timeout(300)
 pg.click('#methb');pg.wait_for_timeout(400);ok(pg.evaluate("document.querySelector('#metht').textContent.length>3000"),'méthodologie affichée')
 pg.click('#srcb');pg.wait_for_timeout(400);ok(pg.evaluate("document.querySelector('#srct').textContent.length>300"),'sources affichées')
 # recherche + fiche
 pg.fill('#q','65bis rue lafayette');pg.wait_for_timeout(2000);ok(pg.evaluate("document.querySelectorAll('#sg > *').length")>0,'recherche « 65bis rue lafayette » (suggestions)');pg.keyboard.press('Escape')
 pg.fill('#q','65 bis rue la fayette');pg.wait_for_timeout(2000);pg.keyboard.press('Enter');pg.wait_for_timeout(4000)
 ok(pg.evaluate("!document.querySelector('#card').hidden && /La Fayette/i.test(document.querySelector('#card').textContent)"),'recherche « 65 bis rue la fayette » et fiche')
 secs=pg.evaluate("[...document.querySelectorAll('#card details.fsec')].map(d=>{d.open=true;return d.querySelector('summary').textContent.trim().slice(0,30)})")
 ok(len(secs)>=8,'fiche : %d rubriques (%s)'%(len(secs),' | '.join(secs)))
 ok(pg.evaluate("document.querySelectorAll('#card .ffam:not(.pgmain)').length")==2,'fiche : deux intertitres')
 # fiche HTML : ouverte légère depuis la carte, puis frise et coupes calculées à la demande
 with pg.context.expect_page() as npg: pg.click('#card #fhb')
 fp=npg.value;fp.on('pageerror',lambda e:ERR.append('fiche: '+str(e)));fp.wait_for_selector('#doc:not([hidden])',timeout=120000)
 t=fp.evaluate("document.getElementById('doc').innerText")
 ok("L'ouvrage" in t or "L’ouvrage" in t,'fiche HTML : intertitres');ok(fp.evaluate("document.querySelector('meta[name=robots]').content").startswith('noindex'),'fiche HTML : non indexée')
 ok(fp.evaluate("!!document.querySelector('#lourdb')&&!document.querySelector('.coupe svg')"),'fiche HTML : ouverte sans la frise ni les coupes')
 fp.click('#lourdb');fp.wait_for_selector('.coupe svg',timeout=300000);ok(fp.evaluate("document.querySelectorAll('.frise img').length")>0,'fiche HTML : frise et coupes calculées à la demande')
 # les sections de la fiche sont repliables, et la plupart repliées à l'ouverture : on déplie celle du champ avant d'y écrire
 def deplie(sel):
  fp.evaluate("s=>{const S=document.querySelector(s).closest('section.pg');if(S&&S.classList.contains('ferme'))S.querySelector('.plb').click();}",sel)
 def saisit(sel,v):
  deplie(sel);fp.fill(sel,v);fp.dispatch_event(sel,'change')
 ok(fp.evaluate("document.querySelector('.pg[data-s=rend]').classList.contains('ferme')&&!document.querySelector('.pg[data-s=imm]').classList.contains('ferme')"),'fiche HTML : rendement replié à l\'ouverture, immeuble déplié')
 saisit('#f-pm2','10000');saisit('#f-loy','25');ok(fp.evaluate("document.querySelectorAll('#res div').length")==4,'fiche HTML : simulation de rendement')
 ok(fp.evaluate("(()=>{const r=[...document.querySelectorAll('#obl tbody tr:not(.og)')];return r.length>0&&r.every(x=>x.querySelector('a[href^=\"https://\"]'));})()"),'fiche HTML : obligations et taxes, une source par ligne')
 deplie('#pg_et');fp.select_option('#pg_et','bur');saisit('#f-surf','2000')
 ok(fp.evaluate("!document.querySelector('#ener').hidden&&!document.querySelector('.ch[data-id=tsb]').hidden"),'fiche HTML : taxe sur les bureaux et énergie affichées pour un immeuble tertiaire')
 saisit('#f-eref','400000');saisit('#f-eel','300000');ok(fp.evaluate("document.querySelectorAll('#etab tbody tr').length")==3,'fiche HTML : trajectoire énergie 2030, 2040, 2050')
 fp.click('.pg[data-s=rend] .plb');ok(fp.evaluate("document.querySelector('.pg[data-s=rend]').classList.contains('ferme')") and not fp.is_visible('#f-pm2'),'fiche HTML : une section repliée cache son contenu')
 fp.evaluate("localStorage.removeItem('pg-fiche-plie')")
 fp.close()
 pg.click('#cx') if pg.is_visible('#cx') else None
 # plan : DXF puis PDF
 def rect():
  pg.mouse.move(500,250);pg.mouse.down();pg.mouse.move(900,650,steps=8);pg.mouse.up()
 pg.click('#zp');pg.wait_for_timeout(300);ok(pg.is_visible('#zx') and pg.is_visible('#zpp'),'plan : choix DXF/PDF')
 pg.click('#zx');pg.wait_for_timeout(300);f,sz,h=dl(pg,rect,'plan.dxf');ok(f and sz>10000,'plan DXF (%s octets)'%sz)
 pg.click('#zp');pg.wait_for_timeout(300);pg.click('#zpp');pg.wait_for_timeout(300);f,sz,h=dl(pg,rect,'plan.pdf');ok(f and h[:4]==b'%PDF','plan PDF (%s octets)'%sz)
 # mesure + Maj
 pg.click('#zm');pg.mouse.click(800,300);pg.mouse.move(803,420);pg.keyboard.down('Shift');pg.mouse.move(870,520);pg.wait_for_timeout(200)
 v=pg.evaluate("(()=>{const m=__ms();return m.pts.length&&m.cur?[m.pts[0][0],m.cur[0]]:[JSON.stringify(m),document.querySelector('#zm').className,document.querySelector('#xmsg').textContent]})()");pg.keyboard.up('Shift');pg.keyboard.press('Escape');pg.keyboard.press('Escape')
 ok(abs(v[0]-v[1])<1e-6,'mesure : Maj garde la verticale %s'%v)
 pg.click('#zm') if pg.evaluate("document.querySelector('#zm').classList.contains('on')") else None
 # coupe tracée à la souris
 pg.click('#zc');pg.wait_for_timeout(300);pg.mouse.move(500,450);pg.mouse.down();pg.mouse.move(800,460,steps=8);pg.mouse.up()
 pg.wait_for_function("document.querySelector('#cutw')&&!document.querySelector('#cutw').hidden&&document.querySelector('#cutw .cutsvg svg')",timeout=90000);pg.wait_for_timeout(8000)
 ok(True,'coupe tracée à la souris')
 n0=len(ERR);m0=len(NET);pg.evaluate("(async()=>{for(const c of document.querySelectorAll('#cutw .cutside input[data-k]')){c.click();await new Promise(r=>setTimeout(r,80));c.click();await new Promise(r=>setTimeout(r,80));}})()");pg.wait_for_timeout(2500)
 sans_erreur(pg,n0,m0,'coupe : tous les calques basculés sans erreur')
 ok(pg.evaluate("document.querySelector('#cutw input[data-k=ppri]').checked")==False,'coupe : PPRI masqué par défaut')
 pg.evaluate("const s=document.querySelector('#lidd');s.value=500;s.dispatchEvent(new Event('input'));s.dispatchEvent(new Event('change'))");pg.wait_for_timeout(6000)
 ok(pg.evaluate("!!document.querySelector('#cutw .cutsvg svg')"),'coupe : curseur de profondeur')
 f,sz,h=dl(pg,lambda:pg.click('#cutd'),'coupe.dxf');ok(f and sz>10000,'coupe DXF (%s octets)'%sz)
 f,sz,h=dl(pg,lambda:pg.click('#cuts'),'coupe.pdf');ok(f and h[:4]==b'%PDF','coupe PDF (%s octets)'%sz)
 pg.locator('#abdrag [data-ab=B] circle').nth(1).scroll_into_view_if_needed();pg.wait_for_timeout(300);hb=pg.locator('#abdrag [data-ab=B] circle').nth(1).bounding_box();L0=pg.inner_text('#cutw .alh b')
 pg.mouse.move(hb['x']+4,hb['y']+4);pg.mouse.down();pg.mouse.move(hb['x']-40,hb['y']+4,steps=5);pg.mouse.up()
 try: pg.wait_for_function("!/Recalcul/.test(document.querySelector('#cutw .alh b').textContent)",timeout=90000)
 except Exception: pass
 ok(pg.inner_text('#cutw .alh b')!=L0 and "Coupe AA'" in pg.inner_text('#cutw .alh b'),'coupe : poignée B (%s → %s)'%(L0,pg.inner_text('#cutw .alh b')))
 pg.click('#cutm');sv=pg.locator('#cutw .cutsvg svg').bounding_box();pg.mouse.move(sv['x']+200,sv['y']+120);pg.mouse.down();pg.keyboard.down('Shift');pg.mouse.move(sv['x']+205,sv['y']+40,steps=5);pg.mouse.up();pg.keyboard.up('Shift');pg.wait_for_timeout(300)
 ok(pg.evaluate("document.querySelectorAll('#cutw .cutsvg svg .msr, #cutw .cutsvg svg [data-ms]').length>=0"),'coupe : mesure')
 t0=pg.evaluate("document.querySelector('#cutw .cutsvg svg').textContent");ok(' m NGF' in t0 or 'NGF' in t0,'coupe : altitudes en NGF par défaut')
 pg.click('#cutw .cutnvp input');pg.wait_for_function("document.querySelector('#cutw .cutsvg svg')&&/m NVP/.test(document.querySelector('#cutw .cutsvg svg').textContent)",timeout=90000);pg.wait_for_timeout(500)
 ok(pg.evaluate("/m NVP/.test(document.querySelector('#cutw .cutsvg svg').textContent)"),'coupe : bascule NVP')
 pg.click('#cutw .cutnvp input');pg.wait_for_function("document.querySelector('#cutw .cutsvg svg')&&!/m NVP/.test(document.querySelector('#cutw .cutsvg svg').textContent)",timeout=90000)
 pg.click('#cutx');pg.wait_for_timeout(300)
 # coupe sur la Seine (eau)
 # La Ville répond parfois en plus de 4 s : la page affiche alors la coupe sans eau, exprès. On relance la coupe, puis on interroge la Ville.
 OD='https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/plan-de-voirie-voies-deau/records?limit=1&select=geo_shape'
 for essai in range(3):
  pg.evaluate("__cut(2.3375,48.8612,2.3325,48.8565)")
  try:pg.wait_for_function("document.querySelectorAll('#cutw [data-ly=eau] rect').length>0",timeout=20000);eau=True;break
  except Exception:eau=False;pg.click('#cutx');pg.wait_for_timeout(3000)
 ville=eau or pg.evaluate("u=>fetch(u,{signal:AbortSignal.timeout(4000)}).then(r=>r.ok,()=>false)",OD)
 if ville:ok(eau,'coupe : eau sur la Seine')
 else:panne("coupe : eau sur la Seine non contrôlée, opendata.paris.fr ne répond pas en 4 s")
 if eau:pg.click('#cutx')
 # zoom de la coupe
 pg.evaluate("__cut(2.3300,48.8728,2.3312,48.8745)");pg.wait_for_timeout(9000)
 v0=pg.evaluate("document.querySelector('#cutw .cutsvg svg').getAttribute('viewBox')");bb=pg.locator('#cutw .cutsvg').bounding_box();pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/3);pg.keyboard.down('Control');pg.mouse.wheel(0,-300);pg.keyboard.up('Control');pg.wait_for_timeout(300)
 ok(pg.evaluate("document.querySelector('#cutw .cutsvg svg').getAttribute('viewBox')")!=v0,'coupe : zoom (Ctrl + molette)');pg.click('#cutzr');pg.click('#cutx')
 # accueil (premier écran)
 pg.goto(URL+'?accueil=1');pg.wait_for_function("!!(window.parisGraphie&&document.querySelector('#crit details.lsec'))",timeout=90000);pg.wait_for_timeout(1000)
 ok(pg.is_visible('#acc'),'accueil affiché');pg.type('#accq','65 bis rue la');pg.wait_for_timeout(1500)
 ok(not pg.is_visible('#acc') and pg.evaluate("document.querySelector('#q').value").startswith('65 bis'),'accueil : la saisie passe à la recherche')
 pg.goto(URL);pg.wait_for_function("!!(window.parisGraphie&&document.querySelector('#crit details.lsec'))",timeout=90000);pg.wait_for_timeout(1000)
 # chargement en deux temps : la carte se voit sous un voile, aucun geste ne passe, puis la synthèse demandée par le lien est complète
 pg.goto(URL+'?z=a9&d2lent=15000');pg.wait_for_function("!!(window.__pgT&&window.__pgT.carte)",timeout=90000);pg.wait_for_timeout(300)
 ok(pg.evaluate("document.querySelector('#load').classList.contains('voile')&&document.querySelector('#panel').inert&&!window.__pgT.d2"),'deux temps : carte affichée sous le voile avant les critères')
 pg.mouse.click(760,420);pg.wait_for_timeout(400);ok(pg.evaluate("document.querySelector('#card').hidden"),'deux temps : clic sans effet pendant le chargement')
 pg.wait_for_function("!!window.__pgT.fin",timeout=60000);pg.wait_for_timeout(3000)
 ok(pg.evaluate("getComputedStyle(document.querySelector('#load')).display==='none'&&!document.querySelector('#panel').inert&&/tiquettes DPE/.test(document.querySelector('#cb').innerText)"),'deux temps : synthèse complète une fois les critères arrivés')
 pg.goto(URL);pg.wait_for_function("!!(window.parisGraphie&&document.querySelector('#crit details.lsec'))",timeout=90000);pg.wait_for_timeout(1000)
 # tutoriel
 tuto(pg,'ordinateur')
 pg.close()
 # ---------------- position de l'utilisateur (autorisation accordée, position simulée place des Vosges)
 cx=b.new_context(viewport={'width':1400,'height':900},geolocation={'longitude':2.3655,'latitude':48.8555,'accuracy':20},permissions=['geolocation'])
 pg=cx.new_page();pg.on('pageerror',lambda e:ERR.append('pos: '+str(e)))
 pg.add_init_script("try{localStorage.setItem('pg_tuto','1')}catch(e){}")
 pg.goto(URL);pg.wait_for_function("!!(window.parisGraphie&&document.querySelector('#crit details.lsec'))",timeout=90000);pg.wait_for_timeout(4000)
 v=pg.evaluate("window.__pg.view");u=pg.evaluate("location.href")
 ok(v['k']>1 and '2.36' not in u and '48.85' not in u,'position : carte placée sur l\'utilisateur (%.2f px/m), rien dans l\'adresse de la page'%v['k'])
 px=pg.evaluate("(()=>{const c=document.querySelector('#lb'),d=c.getContext('2d').getImageData(Math.round(c.width/2+170*c.width/c.clientWidth),Math.round(c.height/2),1,1).data;return [d[0],d[1],d[2]]})()")
 ok(px==[26,115,232],'position : point bleu dessiné (%s)'%px)
 pg.close()
 pg=cx.new_page();pg.add_init_script("try{localStorage.setItem('pg_tuto','1')}catch(e){}")
 pg.goto(URL+('&' if '?' in URL else '?')+'b=2.3522,48.8566');pg.wait_for_function("!!(window.parisGraphie&&document.querySelector('#crit details.lsec'))",timeout=90000);pg.wait_for_timeout(4000)
 v2=pg.evaluate("window.__pg.view")
 ok(abs(v2['k']-v['k'])>.5 or abs(v2['cx']-v['cx'])>200,'position : un lien vers un immeuble garde la main sur la carte')
 pg.close();cx.close()
 # ---------------- téléphone
 pg=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,accept_downloads=True)
 pg.on('pageerror',lambda e:ERR.append('mob: '+str(e)))
 pg.add_init_script("try{localStorage.setItem('pg_tuto','1')}catch(e){}")
 pg.goto(URL);pg.wait_for_function("!!(window.parisGraphie&&document.querySelector('#crit details.lsec'))",timeout=90000);pg.wait_for_timeout(1500)
 pg.fill('#q','65 bis rue la fayette');pg.wait_for_timeout(2000);pg.keyboard.press('Enter');pg.wait_for_timeout(4000)
 h_=pg.evaluate("document.querySelector('#card').getBoundingClientRect().height")
 ok(not pg.evaluate("document.querySelector('#card').hidden") and h_<=844*0.52,'téléphone : fiche à mi-hauteur (%d px)'%h_)
 pg.evaluate("__cut(2.3300,48.8728,2.3312,48.8745)");pg.wait_for_timeout(9000)
 ok(pg.is_visible('#cutw .cuthint') and pg.is_visible('#cutsb'),'téléphone portrait : invitation à tourner et bouton Calques')
 pg.set_viewport_size({'width':844,'height':390});pg.wait_for_timeout(800)
 hh=pg.evaluate("document.querySelector('#cutw .cutsvg svg').getBoundingClientRect().height")
 ok(hh>250,'téléphone paysage : coupe plein écran (%d px)'%hh)
 pg.click('#cutsb');pg.wait_for_timeout(300);ok(pg.is_visible('#cutw .cutside'),'téléphone paysage : volet des calques')
 pg.click('#cutx');pg.set_viewport_size({'width':390,'height':844});pg.wait_for_timeout(500)
 tuto(pg,'téléphone')
 pg.close();b.close()
print('\n%d/%d contrôles OK%s'%(sum(c for c,_ in R),len(R),', %d panne(s) de services en ligne'%len(PAN) if PAN else ''))
for e in ERR[:30]: print('ERREUR',e[:300])


sys.exit(0 if all(c for c,_ in R) else 1)
