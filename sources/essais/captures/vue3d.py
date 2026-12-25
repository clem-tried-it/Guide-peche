"""Confluence de Namur, carte et analyse automatique. python3 vue3d.py carte|ana [fr|en]
   Une page neuve par capture : rien ne reste allumé de la précédente. window.__TEST__ donne les poignées de la page (__map__, __scene__)."""
import os,sys; ICI=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,ICI); sys.dont_write_bytecode=True
SITES=os.environ.get('SITES','/root/w')          # copies locales des pages : carte-site/, v3d/confluence/, accueil/, demande/
O=ICI+'cap/'; os.makedirs(O,exist_ok=True)
import asyncio
from reseau import *
POINTE="k=>{const s=__map__.MAP,a=META.tour.stops[1];s.cx=a.i;s.cy=a.j;s.s=s.fit*k;__map__.zoom(s.vw/2,s.vh/2,1)}"      # la carte centrée sur la pointe de la confluence

async def main():
    port=servir(SITES); Q=sys.argv[1]; Ls=sys.argv[2:] or ['fr','en']
    async with async_playwright() as p:
        for l in Ls:
            async def ouvrir(vue,t):
                pg=await page(p,400,780,2,{'fr':'fr-BE','en':'en-GB'}[l]); await pg.add_init_script("window.__TEST__=true"); await pg.goto(f'http://127.0.0.1:{port}/v3d/confluence/index.html'); await pg.wait_for_timeout(2000)
                if vue: await pg.evaluate("v=>go(v)",vue)
                await pg.wait_for_timeout(t); return pg
            async def cap(pg,n): await pg.screenshot(path=f'{O}{n}-{l}.png',timeout=120000); print(n,l,pg.err[:2],flush=True); await pg.context.close()
            async def clic(pg,s,t=700): await pg.evaluate("s=>document.querySelector(s).click()",s); await pg.wait_for_timeout(t)
            if Q=='carte':
                pg=await ouvrir('map',5000); await cap(pg,'v3d-1')
                pg=await ouvrir('map',5000); await clic(pg,'#mapPits',1500); await cap(pg,'v3d-2a')
                pg=await ouvrir('map',5000); await clic(pg,'#mapCut',500); await pg.mouse.click(205,330); await pg.wait_for_timeout(1500); await cap(pg,'v3d-3')
                pg=await ouvrir('map',5000); await clic(pg,'#mapZones',2500)
                await clic(pg,'#mapZonesP [data-layer=carnassiers]',1500); await clic(pg,'#mapZonesP [data-zone=cisaillement]',2000)
                await pg.evaluate(POINTE,1.7); await pg.wait_for_timeout(1500); await cap(pg,'v3d-5')
                pg=await ouvrir('map',5000); await clic(pg,'#mapLay',2500); await clic(pg,'#mapPanel [data-layer=courant]',2500); await pg.evaluate(POINTE,1.7); await pg.wait_for_timeout(2500); await cap(pg,'v3d-6')
            else:
                pg=await ouvrir('3d',9000); await pg.evaluate("layLoad()"); await pg.wait_for_function("LAY.ready",timeout=90000); await pg.evaluate("__scene__.tourStart('ana')"); await pg.evaluate("__scene__.skip(.2)"); await pg.evaluate("anaGo(1)")
                for _ in range(5): await pg.evaluate("__scene__.skip(1)")
                await pg.wait_for_timeout(300); await cap(pg,'v3d-d')
asyncio.run(main())
