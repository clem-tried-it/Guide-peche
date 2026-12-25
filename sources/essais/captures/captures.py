"""Accueil, Carte et fiche Point GPS. python3 captures.py [accueil] [carte] [gps]"""
import os,sys; ICI=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,ICI); sys.dont_write_bytecode=True
SITES=os.environ.get('SITES','/root/w')          # copies locales des pages : carte-site/, v3d/confluence/, accueil/, demande/
O=ICI+'cap/'; os.makedirs(O,exist_ok=True)
import asyncio,sys,datetime; pass
from reseau import *

Q=set(sys.argv[1:])
async def appui(pg,x,y):
    await pg.mouse.move(x,y); await pg.mouse.down(); await pg.wait_for_timeout(900); await pg.mouse.up(); await pg.wait_for_timeout(600)
async def main():
    port=servir(SITES); gp=servir(ICI+'../../..'); ac=servir(SITES+'/accueil')
    async with async_playwright() as p:
        for l,loc in (('fr','fr-BE'),('en','en-GB')):
            async def neuve(h=780,w=400): return await page(p,w,h,2,loc)
            async def cap(pg,n): await pg.screenshot(path=f'{O}{n}-{l}.png'); print(n,l,pg.err[:2])
            if not Q or 'accueil' in Q:
                pg=await neuve(); await pg.goto(f'http://127.0.0.1:{ac}/index.html'); await pg.wait_for_timeout(1500); await cap(pg,'accueil')
            if not Q or 'carte' in Q:
                pg=await neuve(); await pg.goto(f'http://127.0.0.1:{port}/carte-site/index.html'); await pg.wait_for_timeout(3500); await cap(pg,'carte-1')
                await pg.evaluate("(()=>{const C=window.__carte__,q=C.versXY(50.2560,4.9135);C.voler(q.x,q.y,3)})()"); await pg.wait_for_timeout(5500); await cap(pg,'carte-2')
                await appui(pg,196,300); await cap(pg,'carte-3')
                N={'fr':['Pile de pont, aval','Bordure, rive droite'],'en':['Bridge pier, downstream','Edge, right bank']}[l]
                for nom,dx,dy in((N[0],0,0),(N[1],70,190)):
                    if not await pg.is_visible('#point') or dx: await appui(pg,196+dx,300+dy)
                    await pg.click('#point button:nth-of-type(2)'); await pg.fill('#point input',nom); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
                await pg.click('#bRep'); await pg.wait_for_timeout(3200); await cap(pg,'carte-4')
                await pg.evaluate("document.querySelector('#reperes .ferme').click()"); await pg.click('#bCh'); await pg.wait_for_timeout(500); await pg.keyboard.type('Dinant',delay=40); await pg.wait_for_timeout(900); await cap(pg,'carte-5')
            if not Q or 'gps' in Q:
                pg=await neuve(); await pg.goto(f'http://127.0.0.1:{port}/v3d/confluence/index.html'); await pg.wait_for_timeout(2500); await pg.evaluate("go('map')"); await pg.wait_for_timeout(6500); await appui(pg,205,360); await cap(pg,'v3d-7')
asyncio.run(main())
