"""Contrôles chiffrés d'une page « carte + 3D » : fidélité au relevé, sommets, repères, lignes de niveau, commandes, Tour, poids.

Usage : python3 -I examen.py DOSSIER_PAGE FICHIER_TIF ANALYSE.json DOSSIER_VENDOR SORTIE.json
ANALYSE.json : le fichier écrit par carte_ecarts.py --json (pour comparer les cercles de la carte aux repères de la 3D).
"""
import json, os, sys, mimetypes, random
import numpy as np, rasterio
from rasterio.windows import Window
from PIL import Image
from playwright.sync_api import sync_playwright
SITE, TIF, ANALYSE, VENDOR, SORTIE = sys.argv[1:6]
Image.MAX_IMAGE_PIXELS=None
err=[]
def servir(route, request):
    u=request.url
    if u.startswith('http://page.test/'):
        f=os.path.join(SITE,u[len('http://page.test/'):].split('?')[0].split('#')[0] or 'index.html')
        route.fulfill(status=200,body=open(f,'rb').read(),headers={'content-type':mimetypes.guess_type(f)[0] or 'application/octet-stream'}) if os.path.isfile(f) else route.fulfill(status=404,body=b'')
    elif 'three.js/r128/three.min.js' in u: route.fulfill(status=200,body=open(VENDOR+'/three.r128.min.js','rb').read(),headers={'content-type':'application/javascript'})
    elif 'fonts.googleapis.com' in u: route.fulfill(status=200,body=open(VENDOR+'/fonts/fonts.css','rb').read(),headers={'content-type':'text/css'})
    elif 'fonts.gstatic.com' in u:
        f=VENDOR+'/fonts/'+u.split('/')[-1]; route.fulfill(status=200,body=open(f,'rb').read(),headers={'content-type':'font/woff2','access-control-allow-origin':'*'}) if os.path.isfile(f) else route.abort()
    else: err.append('requête extérieure: '+u); route.abort()
R={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox'])
    pg=b.new_context(viewport={'width':1200,'height':750}).new_page()
    pg.on('console',lambda m: err.append(m.type+': '+m.text) if m.type in('error','warning') and 'ReadPixels' not in m.text else None)
    pg.on('pageerror',lambda e: err.append('pageerror: '+str(e)))
    pg.route('**/*',servir); pg.add_init_script('window.__TEST__ = true;')
    pg.goto('http://page.test/index.html#3d',wait_until='load'); pg.wait_for_function('window.__scene__ !== undefined',timeout=240000)
    meta=pg.evaluate('window.__scene__.META')
    # 12. fidélité : 20 mailles d'eau tirées au hasard, altitude décodée dans la page contre GeoTIFF
    bed=np.array(Image.open(SITE+'/bed.png')); eau=bed[...,2]>127
    jj,ii=np.nonzero(eau); rng=random.Random(12122026); pts=[(int(ii[k]),int(jj[k])) for k in rng.sample(range(len(jj)),20)]
    page_alt=pg.evaluate('(pts)=>pts.map(p=>window.__scene__.alt(p[0],p[1]))',pts)
    with rasterio.open(TIF) as src:
        tif=[float(src.read(1,window=Window(meta['grid']['col0']+i,meta['grid']['row0']+j,1,1))[0,0]) for i,j in pts]
    ec=[abs(a-t) for a,t in zip(page_alt,tif)]
    R['12_fidelite']={'points':20,'ecart_max_m':round(max(ec),5),'exemples':[(pts[k],round(tif[k],2),round(page_alt[k],3)) for k in range(3)],'somme_exacte':pg.evaluate('window.__scene__.exact')}
    # 13. sommets = relevé ; objets de la scène
    R['13_sommets']=pg.evaluate('window.__scene__.audit()')
    # 15. repères = cercles de la carte
    an=json.load(open(ANALYSE))
    R['15_reperes']={'cercles_carte':len(an['cercles']),'reperes_3d':len(meta['markers']),'memes_positions':all(abs(m['ci']-c['i'])<0.011 and abs(m['cj']-c['j'])<0.011 for m,c in zip(meta['markers'],an['cercles'])),'etiquettes':[l['v'] for l in meta['labels']]}
    # 11. commandes de la 3D
    R['11_commandes']=pg.evaluate("[...document.querySelectorAll('#diveHead button, #diveDock button, #eau button, #tools button, #lift button, #intro button, #info button')].map(b=>b.innerText.trim().replace(/\\s+/g,' '))")
    R['11_autres']=pg.evaluate("({stick:!!document.getElementById('stick'), mini:!!document.getElementById('mini'), credit:document.getElementById('credit').innerText})")
    # 16. tour : départ, arrêt au toucher, reprise, fin
    R['16_tour']=pg.evaluate("""(()=>{const s=window.__scene__, o={}; s.tourStart(); o.lance=s.TOUR.on; s.skip(4);
      document.getElementById('gl').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerId:5,clientX:300,clientY:300})); o.arrete_au_toucher=!s.TOUR.on;
      s.tourStart(); let n=0, sous=false; const caps=new Set(); while(s.TOUR.on && n<3000){ s.skip(0.25); n++; if(s.S.y<0) sous=true; const c=document.getElementById('caption'); if(c.className.includes('show')) caps.add(c.children[0].innerText+' | '+c.children[1].innerText); }
      o.duree_s=s.TOUR.t; o.plongee=sous; o.fini=!s.TOUR.on; o.main_rendue_yeux=s.S.eyes; o.textes=[...caps]; s.S.eyes+=1; s.step(0.05); o.commande_apres=s.S.y; return o;})()""")
    R['18_sources']=pg.evaluate("document.getElementById('info').innerText")
    # couches (17/12/2026) : boutons, situations, tout éteint au départ, plafonds des particules ; sommets recomptés couches allumées
    R['couches']=pg.evaluate("""(()=>{const l=window.__lay__; if(!l) return null; const e=l.etat(), q=s=>[...document.querySelectorAll(s)];
      return {boutons_3d:q('#divePanel [role=switch]').map(b=>b.dataset.layer), boutons_carte:q('#mapPanel [role=switch]').map(b=>b.dataset.layer), situations:q('#divePanel [role=radio]').map(b=>b.dataset.sit),
        situation_au_depart:e.sit, allumees_au_depart:Object.keys(e.on).filter(k=>e.on[k]), objets_3d_au_depart:l.objets3d(), plafonds:e.plafond};})()""")
    if R['couches']:
        pg.evaluate("['courant','carnassiers','egouts','bassins'].forEach(i=>window.__lay__.set(i,true))"); pg.wait_for_function('window.__lay__.pret()',timeout=60000)
        R['couches']['allumees']=pg.evaluate("""(()=>{const s=window.__scene__, l=window.__lay__; s.skip(1); const a=s.audit(), e=l.etat(); l.LAY && ['courant','carnassiers','egouts','bassins'].forEach(i=>l.set(i,false)); s.skip(0.1);
          return {objets_3d:a.objects.filter(o=>o==='other').length, particules_3d:e.n3, ecart_max_sommets:a.worst, sommets:a.verts, reperes_marques:a.markerParts};})()""")
    # 10. carte : lignes éteintes au départ
    pg.goto('http://page.test/index.html#map',wait_until='load'); pg.wait_for_function('window.__map__ && window.__map__.MAP.ready',timeout=120000)
    R['10_lignes']=pg.evaluate("""(()=>{const m=window.__map__, b=document.getElementById('mapLines'), o={depart:m.MAP.lines, texte_depart:b.innerText}; b.click(); o.apres:0; return o;})()""".replace('o.apres:0;','o.apres=m.MAP.lines; o.texte_apres=b.innerText;'))
    R['9_zoom']=pg.evaluate("""(()=>{const m=window.__map__, cv=document.getElementById('mapGl'), o={s0:m.MAP.s};
      cv.dispatchEvent(new WheelEvent('wheel',{deltaY:-600,clientX:600,clientY:400,bubbles:true,cancelable:true})); o.molette=m.MAP.s;
      const ev=(t,id,x,y)=>cv.dispatchEvent(new PointerEvent(t,{pointerId:id,clientX:x,clientY:y,bubbles:true,pointerType:'touch'}));
      const c0=m.MAP.cx; ev('pointerdown',1,500,400); ev('pointermove',1,560,400); ev('pointerup',1,560,400); o.glisse_cx=[c0,m.MAP.cx];
      const s1=m.MAP.s; ev('pointerdown',1,500,400); ev('pointerdown',2,700,400); ev('pointermove',2,800,400); ev('pointerup',1,500,400); ev('pointerup',2,800,400); o.pincement=[s1,m.MAP.s];
      o.cercles=document.querySelectorAll('#mapOver circle').length/2; o.etiquettes=[...document.querySelectorAll('#mapOver text')].map(t=>t.textContent); return o;})()""")
    R['8_accueil']=None
    pg.goto('http://page.test/index.html',wait_until='load'); pg.wait_for_timeout(500)
    R['8_accueil']=pg.evaluate("[...document.querySelectorAll('#choices a')].map(a=>({texte:a.innerText.replace(/\\s+/g,' '), href:a.getAttribute('href'), image:a.querySelector('img').naturalWidth}))")
    b.close()
# 20. poids et tailles d'images
tot=0; R['20_fichiers']={}
for f in sorted(os.listdir(SITE)):
    q=os.path.join(SITE,f)
    if os.path.isfile(q):
        tot+=os.path.getsize(q); R['20_fichiers'][f]=[os.path.getsize(q)]+(list(Image.open(q).size) if f.split('.')[-1] in('png','jpg') else [])
R['20_total_Mo']=round(tot/1e6,2); R['20_console']=err
json.dump(R,open(SORTIE,'w'),ensure_ascii=False,indent=1)
print(json.dumps(R,ensure_ascii=False,indent=1))
