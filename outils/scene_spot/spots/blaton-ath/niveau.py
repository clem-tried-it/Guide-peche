"""Niveau de l'eau : lectures du MNT séparées par canal, et mailles sondées au-dessus du niveau retenu."""
import sys, json, numpy as np
sys.path.insert(0,'/home/claude/travail/rik/depot/outils')
import carte_ecarts as ce, scene_spot as ss
from scipy import ndimage
from concurrent.futures import ThreadPoolExecutor
g=ce.lire_fenetre('/home/claude/spw/tif',3.658591925716172,50.49186812075171,260,220)
eau,alt=g['eau'],g['alt']; h,w=eau.shape
n=33.20
for s in (0,.02,.05,.1): print('mailles au-dessus de %.2f : %d (%.3f %%)'%(n+s,int((alt>n+s).sum()),100*(alt>n+s).sum()/eau.sum()))
jj,ii=np.nonzero(alt>n+.05); d=ndimage.distance_transform_edt(eau)*.5
if len(jj): print('où : i',ii.min(),ii.max(),'j',jj.min(),jj.max(),'distance à la rive max',d[jj,ii].max())
lab,k=ndimage.label(alt>n); t=ndimage.sum(alt>n,lab,range(1,k+1)); print('taches',k,'plus grande',int(max(t)) if k else 0)
def lire(p):
    i,j=p; x=g['x0']+(i+.5)*g['pas_x']; y=g['y0']-(j+.5)*g['pas_y']
    try:
        q=ss.lire_url(ss.MNT,{"geometry":f"{x},{y}","geometryType":"esriGeometryPoint","sr":31370,"layers":"all","tolerance":0,"mapExtent":f"{x-5},{y-5},{x+5},{y+5}","imageDisplay":"100,100,96","returnGeometry":"false","f":"json"})
        return float(next(v for k,v in q["results"][0]["attributes"].items() if k.endswith("Pixel Value")))
    except Exception: return np.nan
rng=np.random.default_rng(7)
Jm,Im=np.mgrid[0:h,0:w]; X=g['x0']+Im*.5; Y=g['y0']-Jm*.5
zones={'Blaton-Ath (nord de 131545)':(d>=3)&(Y>131545),'bassin sud':(d>=6)&(Y<131415)&(X<99665)&(X>99590),'Nimy-Blaton ouest':(d>=8)&(X<99480),'Nimy-Blaton est':(d>=6)&(X>99760)}
out={}
for nom,m in zones.items():
    q,p=np.nonzero(m)
    if not len(q): print(nom,'aucune maille'); continue
    c=rng.choice(len(q),min(80,len(q)),replace=False)
    with ThreadPoolExecutor(8) as ex: v=np.array(list(ex.map(lire,[(int(p[a]),int(q[a])) for a in c])))
    v=v[np.isfinite(v)]; out[nom]=v.tolist(); print(nom,len(v),'lectures ; min %.2f p25 %.2f médiane %.2f p75 %.2f max %.2f'%(v.min(),*np.percentile(v,[25,50,75]),v.max()))
json.dump(out,open('cache/niveau_par_canal.json','w'))
