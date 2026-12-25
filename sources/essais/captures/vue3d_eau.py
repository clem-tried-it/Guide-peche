"""Confluence de Namur, la 3D : vue d'ensemble puis riviere qui se vide. python3 vue3d_eau.py [fr|en]"""
import os,sys; ICI=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,ICI); sys.dont_write_bytecode=True
SITES=os.environ.get('SITES','/root/w')          # copies locales des pages : carte-site/, v3d/confluence/, accueil/, demande/
O=ICI+'cap/'; os.makedirs(O,exist_ok=True)
import asyncio,sys,time; pass
from reseau import *

async def main():
    port=servir(SITES); L=sys.argv[1:] or ['fr','en']
    async with async_playwright() as p:
        for l in L:
            pg=await page(p,400,780,2,{'fr':'fr-BE','en':'en-GB'}[l])
            async def cap(n):
                t=time.time(); await pg.screenshot(path=f'{O}{n}-{l}.png',timeout=120000); print(n,l,round(time.time()-t,1),pg.err[:2],flush=True)
            async def b(s,t=1500): await pg.evaluate("s=>document.querySelector(s).click()",s); await pg.wait_for_timeout(t)
            await pg.goto(f'http://127.0.0.1:{port}/v3d/confluence/index.html'); await pg.wait_for_timeout(2500); await pg.evaluate("go('map')"); await pg.wait_for_timeout(6000)
            await b('#mapDive',9000); print(await pg.evaluate("location.hash+' '+[...document.querySelectorAll('button')].filter(b=>b.offsetParent).map(b=>(b.id||b.className)+':'+(b.innerText.trim()||b.getAttribute('aria-label')||'').replace(/\\n/g,' ')).join(' | ')"),flush=True); await cap('v3d-a')
            await pg.mouse.click(200,350); await pg.wait_for_timeout(2500); await b('#bMore',800); await b('#bTop',6000); await cap('v3d-b')
            await b('#bEmpty',5000); await cap('v3d-c')
            await b('#bAna',9000); await cap('v3d-d')
            await pg.context.close()
asyncio.run(main())
