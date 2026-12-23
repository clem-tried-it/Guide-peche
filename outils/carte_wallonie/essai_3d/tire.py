import sys,time,json,base64
from playwright.sync_api import sync_playwright
# usage : tire.py sortie LxH passes '{json}'
out,t,np_,o=sys.argv[1:5]; L,H=map(int,t.split('x')); np_=int(np_); o=json.loads(o); t0=time.time()
with sync_playwright() as pw:
    nav=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist","--disable-gpu-watchdog"])
    p=nav.new_page(viewport=dict(width=800,height=600)); p.set_default_timeout(0); p.on("console",lambda m:print('console',m.text[:400])); p.on("pageerror",lambda e:print("PAGE",str(e)[:1500]))
    p.goto("http://localhost:8124/rendu.html"); print(p.evaluate("([w,h,o])=>debut(w,h,o)",[L,H,o]),round(time.time()-t0),flush=True)
    def sauve(): d=p.evaluate("()=>{montre();return document.getElementById('c').toDataURL('image/png').split(',')[1]}"); open(out,'wb').write(base64.b64decode(d))
    p.evaluate("()=>{window.b={pas:64}}")
    for k in range(np_):
        while not p.evaluate("()=>passe(b)"): pass
        if k in (0,3) or (k+1)%16==0: print('passe',k+1,round(time.time()-t0),'s',flush=True); sauve()
    sauve(); print('fini',round(time.time()-t0),'s')
