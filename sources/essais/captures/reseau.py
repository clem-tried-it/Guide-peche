"""Petit navigateur d'essai : pages locales servies sur 127.0.0.1, reseau exterieur lu par curl et garde en cache."""
import asyncio,hashlib,os,subprocess,threading,http.server,functools,json,datetime
from playwright.async_api import async_playwright
ICI=os.path.dirname(os.path.abspath(__file__))+'/'; CA=ICI+'cache/'; os.makedirs(CA,exist_ok=True)
class Hd(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
def servir(d):
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Hd,directory=d)); threading.Thread(target=srv.serve_forever,daemon=True).start(); return srv.server_address[1]
INTERDIT=('ntfy.sh','api.telegram.org')       # rien n'est jamais envoye depuis un essai
envois=[]
SUR={}                                        # url (debut) -> corps impose
def lire(u,accept=None):
    k=CA+hashlib.md5(u.encode()).hexdigest()
    if not os.path.exists(k):
        r=subprocess.run(['curl','-s','-L','--compressed','-m','60','-A','science-et-peche/1.0','-o',k+'.t','-w','%{http_code} %{content_type}',u],capture_output=True,text=True).stdout.split(' ',1)
        if r[0]!='200': return int(r[0] or 0) or 504,'text/plain',b''
        os.replace(k+'.t',k); open(k+'.ct','w').write(r[1].strip() if len(r)>1 else '')
    return 200,open(k+'.ct').read() or 'application/octet-stream',open(k,'rb').read()
async def route(r):
    u=r.request.url
    if u.startswith('http://127.0.0.1') or u.startswith('data:') or u.startswith('blob:'): return await r.continue_()
    if 'fonts.googleapis' in u: return await r.fulfill(path=ICI+'../police/f.css',content_type='text/css')
    if 'fonts.gstatic' in u: return await r.fulfill(path=ICI+'../police/'+hashlib.md5((u+'\n').encode()).hexdigest()[:12]+'.woff2',content_type='font/woff2',headers={'access-control-allow-origin':'*'})
    if any(x in u for x in INTERDIT): envois.append((r.request.method,u,r.request.post_data)); return await r.fulfill(status=200,body='{}',content_type='application/json',headers={'access-control-allow-origin':'*'})
    for k,v in SUR.items():
        if u.startswith(k): return await r.fulfill(status=200,body=v,content_type='application/json',headers={'access-control-allow-origin':'*'})
    if r.request.method!='GET': return await r.abort()
    st,ct,b=await asyncio.to_thread(lire,u)
    await r.fulfill(status=st,body=b,content_type=ct,headers={'access-control-allow-origin':'*'})
async def page(p,w=430,h=819,d=2,loc='fr-BE',**k):
    b=p.b if hasattr(p,'b') else await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    c=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=d,locale=loc,timezone_id='Europe/Brussels',has_touch=w<900,is_mobile=w<700,**k); pg=await c.new_page(); pg.err=[]
    pg.on('pageerror',lambda e:pg.err.append('ERREUR '+str(e))); pg.on('console',lambda m:pg.err.append(m.type+' '+m.text[:200]) if m.type=='error' else None); await pg.route('**/*',route); return pg
