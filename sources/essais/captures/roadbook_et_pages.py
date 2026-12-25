"""Roadbook, Debits, Filon, Demande et recherche de la Carte. python3 roadbook_et_pages.py [rb] [pages]"""
import os,sys; ICI=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,ICI); sys.dont_write_bytecode=True
SITES=os.environ.get('SITES','/root/w')          # copies locales des pages : carte-site/, v3d/confluence/, accueil/, demande/
O=ICI+'cap/'; os.makedirs(O,exist_ok=True)
import asyncio,sys; pass
from reseau import *

async def main():
    port=servir(SITES); gp=servir(ICI+'../../..'); fo=servir(SITES+'/demande'); Q=sys.argv[1:]
    async with async_playwright() as p:
        for l,loc in (('fr','fr-BE'),('en','en-GB')):
            async def cap(pg,n): await pg.screenshot(path=f'{O}{n}-{l}.png'); print(n,l,pg.err[:2],flush=True)
            if not Q or 'rb' in Q:
                pg=await page(p,400,780,2,loc); await pg.goto(f'http://127.0.0.1:{gp}/roadbook.html#lang={l}&jour=2026-12-27'); await pg.wait_for_timeout(5000)
                await pg.evaluate("document.querySelectorAll('#reglettes button')[2].click()"); await pg.wait_for_timeout(500); await pg.fill('.feuille input','Namur'); await pg.wait_for_timeout(600); await pg.locator('.sugg button').first.click(); await pg.wait_for_timeout(500); await cap(pg,'rb-2'); await pg.click('.feuille .b1'); await pg.wait_for_timeout(1200)
                await pg.evaluate("document.querySelectorAll('#eaux button')[0].click()"); await pg.wait_for_timeout(2500); await cap(pg,'rb-1')
                await pg.click('#chercher'); await pg.wait_for_timeout(3000); await pg.evaluate("document.getElementById('trouves').scrollIntoView()"); await pg.wait_for_timeout(900); await cap(pg,'rb-3')
                await pg.click('#barre .b1'); await pg.wait_for_timeout(16000); await pg.evaluate("scrollTo(0,170)"); await pg.wait_for_timeout(700); await cap(pg,'rb-4')
                await pg.evaluate("(()=>{const c=[...document.querySelectorAll('#prog .case')].find(x=>x.querySelector('.rond.pris'));c.querySelector('details').open=true;c.scrollIntoView();scrollBy(0,-60)})()"); await pg.wait_for_timeout(700); await cap(pg,'rb-5')
                await pg.evaluate("document.getElementById('partage').scrollIntoView();scrollBy(0,-52)"); await pg.wait_for_timeout(700); await cap(pg,'rb-6')
                await pg.click('#o-regl'); await pg.wait_for_timeout(600); await pg.evaluate("scrollTo(0,170)"); await pg.wait_for_timeout(300); await cap(pg,'rb-7'); print('envois',envois)
            if not Q or 'pages' in Q:
                pg=await page(p,400,780,2,loc); await pg.goto(f'http://127.0.0.1:{gp}/debits.html#lang={l}'); await pg.wait_for_timeout(6000); await cap(pg,'debits-1')
                await pg.evaluate("scrollTo(0,99999)"); await pg.wait_for_timeout(500); await cap(pg,'debits-2')
                pg=await page(p,400,780,2,loc); await pg.goto(f'http://127.0.0.1:{gp}/filon.html#lang={l}'); await pg.wait_for_timeout(5500); await cap(pg,'filon-1'); await pg.evaluate("scrollTo(0,700)"); await pg.wait_for_timeout(700); await cap(pg,'filon-2')
                pg=await page(p,400,780,2,loc); await pg.goto(f'http://127.0.0.1:{fo}/demande-spot.html#lang={l}'); await pg.wait_for_timeout(3500); await cap(pg,'demande-1')
                pg=await page(p,400,780,2,loc); await pg.goto(f'http://127.0.0.1:{port}/carte-site/index.html'); await pg.wait_for_timeout(3500); await pg.click('#bCh'); await pg.wait_for_timeout(700); await pg.locator('#chercher input').fill('Dinant'); await pg.wait_for_timeout(1500); await cap(pg,'carte-5')
asyncio.run(main())
