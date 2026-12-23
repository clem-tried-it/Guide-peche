"""Lieux remarquables du fond, mesurés sur le relevé, pour la visite (META.lieux). Aucun chiffre tapé à la main."""
import json, sys, numpy as np
sys.path.insert(0,'/home/claude/travail/rik/depot/outils')
import carte_ecarts as ce
from scipy import ndimage
from skimage import measure
R='/home/claude/travail/rik/'; m=json.load(open(R+'cache/meta.json')); g=ce.lire_fenetre('/home/claude/spw/tif',3.658591925716172,50.49186812075171,260,220)
K=g['eau']; p=m['water']-g['alt']; h,w=K.shape; med=m['water']-m['usual']; J,I=np.mgrid[0:h,0:w]; rive=ndimage.distance_transform_edt(K)*.5
def moy(n): c=ndimage.uniform_filter(K.astype(float),n,mode='constant'); return np.where(K,ndimage.uniform_filter(np.where(K,p,0),n,mode='constant')/np.maximum(c,1e-9),np.nan)
L=moy(7); T=moy(3); T[ndimage.uniform_filter(K.astype(float),3,mode='constant')<.99]=np.nan       # T : moyenne de 9 mailles (1,5 m), comme les fosses de la page
def tache(q,i=None,j=None):                      # la plus grande tache, ou celle du point
    lab,n=ndimage.label(q); k=lab[j,i] if i is not None else 1+int(np.argmax(ndimage.sum(q,lab,range(1,n+1)))); return lab==k
def contour(q):                                  # contour extérieur, simplifié à un mètre
    c=max(measure.find_contours(np.pad(ndimage.binary_opening(ndimage.binary_closing(q,iterations=3),iterations=1),1).astype(float),.5),key=len)-1; c=measure.approximate_polygon(c,2.0); return [[round(float(x),1),round(float(y),1)] for y,x in c[:-1]]
f1=lambda v:'%.1f'%v; nbsp=lambda t:__import__('re').sub(r'(\d) (m\b)','\\1\u00a0\\2',t); fr=lambda t:nbsp(t.replace('.',','))
out=[]; mes={}
def lieu(cle,q,nom_en,nom_fr,en,fr_): out.append({'cle':cle,'nom':{'en':nom_en,'fr':nom_fr},'dit':{'en':nbsp(en),'fr':fr(fr_)},'zone':contour(q)}); mes[cle]={'surface_m2':int(q.sum()*m['cellX']*m['cellZ']),'dit':en}
# 1. la partie la plus creuse : la plus grande tache à plus de 50 cm sous le fond médian
k=int(np.nanargmax(np.where(rive>8,L,np.nan))); i,j=k%w,k//w; q=tache(L>med+.5,i,j); k=int(np.nanargmax(np.where(q,T,np.nan))); i,j=k%w,k//w
deep=float(T[j,i]); lieu('profond',q,'The deepest part of the channel','La partie la plus creuse du chenal',f"up to {f1(deep)} m deep, {f1(deep-med)} m below the median bed",f"jusqu'à {f1(deep)} m de fond, {f1(deep-med)} m sous le fond médian"); mes['profond'].update(i=i,j=j,rive_m=round(float(rive[j,i]),1),prof=round(deep,2),sous=round(deep-med,2))
# 2. le bord du chenal, face à la jonction (côté nord)
axe=tache(L>3.7); boite=(I>380)&(I<640)&(J>395)
def haut_du_chenal():                            # mailles au nord de l'axe du chenal
    q=np.zeros_like(K)
    for x in range(380,641):
        c=np.nonzero(axe[:,x])[0]
        if len(c): q[:int(np.median(c)),x]=True
    return q
nord=haut_du_chenal(); q=tache(K&nord&boite&(L>3.3)&(L<3.7)); d=ndimage.distance_transform_edt(~q)*.5
plat=float(np.median(p[K&nord&boite&(L<=3.3)&(d>2)&(d<12)&(rive>8)])); fond=float(np.median(p[K&boite&(L>=3.7)&(d>2)&(d<12)]))
lieu('bord',q,'The edge of the channel','Le bord du chenal',f"the bed drops from {f1(plat)} m to {f1(fond)} m deep",f"le fond passe de {f1(plat)} m à {f1(fond)} m de profondeur"); mes['bord'].update(plat=round(plat,2),chenal=round(fond,2))
# 3. la marche à la sortie du canal Blaton-Ath
col=(I>440)&(I<510)&(rive>=5)&K; a1,a2=[float(np.median(p[col&(J>=x)&(J<y)])) for x,y in ((282,300),(324,342))]
ra=np.array([np.median(p[y,col[y]]) for y in range(286,336)]); u=(ra-a1)/(a2-a1); y0=286+int(np.nonzero(u<.1)[0].max()); y1=286+int(np.nonzero((u>.9)&(np.arange(286,336)>y0))[0].min()); dist=round((y1-y0)*m['cellZ'])
q=K&(I>440)&(I<512)&(J>=286)&(J<336)&(rive>=4); lieu('marche',tache(q),'The step out of the Blaton–Ath canal','La marche à la sortie du canal Blaton-Ath',f"from {f1(a1)} m to {f1(a2)} m deep in about {dist} m",f"de {f1(a1)} m à {f1(a2)} m de profondeur en {dist} m environ"); mes['marche'].update(sur_m=dist,avant=round(a1,2),apres=round(a2,2),profil=[round(float(np.median(p[col&(J>=y)&(J<y+6)])),2) for y in range(270,350,6)])
# 4. le haut-fond du bassin sud
bas=(I>585)&(I<705)&(J>580)&(J<690)&(rive>4); q=tache(bas&(L<3.0)); top=float(np.nanmin(np.where(q,L,np.nan))); ch=float(np.median(p[(L>3.7)&K&(I>600)&(I<700)&(J<620)]))
lieu('haut-fond',q,'The shallow patch beside the channel','Le haut-fond au bord du chenal',f"{f1(top)} m deep, next to {f1(ch)} m in the channel",f"{f1(top)} m de profondeur, à côté des {f1(ch)} m du chenal"); mes['haut-fond'].update(haut=round(top,2),chenal=round(ch,2))
json.dump(out,open(R+'lieux.json','w'),ensure_ascii=False,indent=0); json.dump(mes,open(R+'cache/lieux_mesures.json','w'),ensure_ascii=False,indent=1)
for c,v in mes.items(): print(c,v)
print([len(o['zone']) for o in out])
