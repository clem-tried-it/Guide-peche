"""Confluence de Namur, carte et analyse automatique. python3 vue3d.py carte|ana [fr|en]"""
import os,sys; ICI=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,ICI); sys.dont_write_bytecode=True
SITES=os.environ.get('SITES','/root/w')          # copies locales des pages : carte-site/, v3d/confluence/, accueil/, demande/
O=ICI+'cap/'; os.makedirs(O,exist_ok=True)
import asyncio,sys; pass
from reseau import *

async def main():
    port=servir(SITES); Q=sys.argv[1]; Ls=sys.argv[2:] or ['fr','en']
    async with async_playwright() as p:
        for l in Ls:
            pg=await page(p,400,780,2,{'fr':'fr-BE','en':'en-GB'}[l])
            async def cap(n): await pg.screenshot(path=f'{O}{n}-{l}.png',timeout=120000); print(n,l,pg.err[:2],flush=True)
            async def clic(s,t=700): await pg.evaluate("s=>document.querySelector(s).click()",s); await pg.wait_for_timeout(t)
            async def mot(r,t=1500): await pg.evaluate("r=>[...document.querySelectorAll('button')].find(b=>b.offsetParent&&new RegExp('^('+r+')').test(b.innerText.trim())).click()",r); await pg.wait_for_timeout(t)
            await pg.goto(f'http://127.0.0.1:{port}/v3d/confluence/index.html'); await pg.wait_for_timeout(2500)
            if Q=='carte':
                await cap('v3d-0'); await pg.evaluate("go('map')"); await pg.wait_for_timeout(6500); await cap('v3d-1')
                await clic('#mapPits',1500); await cap('v3d-2a'); await clic('#mapPits',500)
                await clic('#mapCut',500); await pg.mouse.click(205,330); await pg.wait_for_timeout(1500); await cap('v3d-3'); await clic('#mapCut',600)
                await clic('#mapZones',1200); await mot('Carnassiers|Predators'); await mot('Cisaillement|Shear',2500); await cap('v3d-5'); await clic('#mapZones',500)
                await clic('#mapLay',1200); await mot('Courant|Current',2500); await cap('v3d-6'); await mot('Courant|Current',600); await clic('#mapLay',500)
            else:
                await pg.evaluate("go('map')"); await pg.wait_for_timeout(6000); await clic('#mapDive',9000); await pg.mouse.click(200,350); await pg.wait_for_timeout(2500)
                await clic('#bAna',7000)
                print(await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>b.offsetParent).map(b=>(b.id||b.className)+':'+(b.innerText.trim()||b.getAttribute('aria-label')||'').replace(/\\n/g,' ')).join(' | ')"),flush=True)
                await mot('Suivant|Next',int(__import__('os').environ.get('ATT','26000'))); await cap('v3d-d')
            await pg.context.close()
asyncio.run(main())
