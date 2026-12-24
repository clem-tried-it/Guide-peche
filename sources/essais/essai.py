"""Essai du Filon comme sur un iPhone, avec le moteur de Safari (WebKit), qu'il installe lui-même la première fois.
Emploi : python3 sources/essais/essai.py [dossier des captures, /tmp/filon-essai par défaut]
Il affiche la semaine telle que la page l'écrit, puis les contrôles, et enregistre iphone-1.png, iphone-2.png… (à regarder un par un), reponses.png, en.png et pc.png.
Tout écart est précédé de « A CORRIGER »."""
import asyncio,hashlib,http.server,threading,os,re,sys,subprocess,json
from playwright.async_api import async_playwright
import cv2
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); P=R+'/sources/essais/police/'; O=(sys.argv[1] if len(sys.argv)>1 else '/tmp/filon-essai').rstrip('/')+'/'; os.makedirs(O,exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=R,**k)
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); U=f'http://127.0.0.1:{srv.server_port}/filon.html'; MEM={}; PANNE=set()
async def route(r):
    u=r.request.url; h={'access-control-allow-origin':'*'}
    if u.startswith('http://127.0.0.1'): return await r.continue_()
    if any(x in u for x in PANNE): return await r.abort()
    if 'fonts.googleapis' in u: return await r.fulfill(path=P+'f.css',content_type='text/css')
    if 'fonts.gstatic' in u: return await r.fulfill(path=P+hashlib.md5((u+'\n').encode()).hexdigest()[:12]+'.woff2',content_type='font/woff2',headers=h)
    if u not in MEM:
        p=await asyncio.create_subprocess_exec('curl','-s','--compressed','-m','40',u,stdout=subprocess.PIPE); MEM[u]=(await p.communicate())[0]
    if not MEM[u] or (b'"error":true' in MEM[u][:200]): return await r.abort()
    await r.fulfill(body=MEM[u],content_type='application/json' if MEM[u][:1] in b'[{' else 'text/plain',headers=h)
FAMILIER=re.compile(r"\b(bouffe|potes?|truc|sympa|bosser|flotte|boulot|kiffe|galère|remball\w*|on bouge)\b|→|➜|➡|↗|↘",re.I)
def dire(ok,x): print(('ok          ' if ok else 'A CORRIGER  ')+x)
async def moteur(p):
    e={k:v for k,v in os.environ.items() if k!='PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD'}
    for c in([],['install','webkit'],['install-deps','webkit']):
        if c: subprocess.run([sys.executable,'-m','playwright',*c],env=e,capture_output=True,timeout=400)
        try: return await p.webkit.launch()
        except Exception as x: err=str(x)[:160]
    print('WebKit indisponible, essai avec Chrome :',err); return await p.chromium.launch()
async def main():
    async with async_playwright() as p:
        w=await moteur(p)
        async def page(vw,vh,loc='fr-BE',tel=True):
            c=await w.new_context(viewport={'width':vw,'height':vh},device_scale_factor=2 if tel else 1,has_touch=tel,is_mobile=tel,locale=loc,timezone_id='Europe/Brussels'); pg=await c.new_page(); pg.err=[]
            pg.on('pageerror',lambda e:pg.err.append(str(e)[:300])); await pg.route('**/*',route); await pg.goto(U,wait_until='load'); await pg.wait_for_timeout(5000); return pg
        pg=await page(430,740); T=await pg.evaluate("document.body.innerText"); I=await pg.evaluate("()=>({l:document.documentElement.scrollWidth-innerWidth,j:[...document.querySelectorAll('.jour')].map(a=>[a.innerText.replace(/\\n/g,' | '),a.scrollHeight-a.clientHeight,a.lastChild.getBoundingClientRect().right-document.getElementById('rivieres').getBoundingClientRect().left]),v:[...document.querySelectorAll('main .vue')].map(a=>Math.round(a.getBoundingClientRect().height)),acc:document.getElementById('accroche').textContent,num:document.getElementById('numero').textContent,q:document.querySelectorAll('#c-vf li').length,img:[...document.images].every(i=>i.complete&&i.naturalWidth>0)})")
        print('\\n'.join(['',I['num'],I['acc']]+[a[0] for a in I['j']]+['']).replace('\\n','\n'))
        dire(not pg.err,'aucune erreur '+str(pg.err)); dire(I['l']<=0,'pas de débordement en largeur'); dire(all(a[1]<=1 for a in I['j']),'chaque jour tient dans sa ligne'); dire(len(set(I['v']))==1,'toutes les images à la même hauteur '+str(I['v'])); dire(I['img'],'images chargées'); dire(I['q']==4,'quatre « vrai ou faux »'); m=FAMILIER.findall(T); dire(not m,'ni mot familier ni flèche '+str(m)); dire(not any('illisible' in a[0] or 'pas encore' in a[0] for a in I['j']),'débits et estimations présents')
        await pg.screenshot(path=O+'tout.png',full_page=True); im=cv2.imread(O+'tout.png'); n=0
        for y in range(0,im.shape[0],1700): n+=1; cv2.imwrite(O+f'iphone-{n}.png',im[y:y+1700])
        for i in range(4): await pg.locator('#c-vf li').nth(i).locator('button').nth(i%2).tap(); await pg.wait_for_timeout(80)
        await pg.locator('#c-vf').screenshot(path=O+'reponses.png'); dire(await pg.evaluate("!!document.querySelector('.score')"),'le quiz va jusqu’au score'); L=await pg.evaluate("[...document.querySelectorAll('a')].map(a=>a.href)"); D=sorted({x for x in L if 'doi.org' in x}); print('             études citées :',*D,sep='\n             ')
        pg=await page(430,740,'en-GB'); E=await pg.evaluate("document.body.innerText"); dire(not pg.err and not re.search(r'\b(les|une|des|sandre|brochet|pêche)\b',E.replace('Science & Pêche','')),'version anglaise sans reste de français'); await pg.screenshot(path=O+'en.png',full_page=True)
        pg=await page(360,640); dire(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('.jour')].every(a=>a.scrollHeight<=a.clientHeight+1)"),'petit téléphone')
        pg=await page(1440,900,tel=False); dire(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),'ordinateur'); await pg.screenshot(path=O+'pc.png',full_page=True)
        PANNE.update({'hydrometrie','open-meteo','raw.github'}); pg=await page(430,740); dire(not pg.err and len(await pg.evaluate("[...document.querySelectorAll('.jour')]"))==8,'services en panne : la page reste lisible'); await w.close()
asyncio.run(main()); print('\nCaptures :',O)
