# Captures du manuel (sources/essais/captures) et dessin « ecran » (dessins/ecran.py) : 800 x 1560 en PNG dans un dossier, 640 x 1248 en WebP dans manuel/. python3 sources/manuel/images.py <dossier des captures>
# Les commiter avant d'assembler : la page les demande une par une, à l'adresse de ce commit.
from PIL import Image
import os,sys
D=os.path.dirname(os.path.abspath(__file__))+'/../../manuel/'; S=sys.argv[1].rstrip('/')+'/'
NOMS={'ecran':'ecran','menu':'menu','mesurer':'mesurer','accueil':'accueil','carte-2':'carte-2','carte-3':'carte-3','carte-4':'carte-4','carte-5':'carte-5','v3d-1':'v3d-1','v3d-2':'v3d-2a','v3d-3':'v3d-3','v3d-4':'v3d-c','v3d-5':'v3d-5','v3d-6':'v3d-6','v3d-7':'v3d-7','v3d-8':'v3d-d',
 'debits':'debits-1','rb-1':'rb-1','rb-2':'rb-2','rb-3':'rb-3','rb-4':'rb-4','rb-5':'rb-5','rb-6':'rb-6','rb-7':'rb-7','filon-2':'filon-2','demande':'demande-1'}
os.makedirs(D,exist_ok=True); n=0
for a,b in NOMS.items():
    for l in ('fr','en'):
        x=Image.open(S+b+'-'+l+'.png').convert('RGB'); assert x.size==(800,1560),(b,l,x.size)
        x.resize((640,1248),Image.LANCZOS).save(D+a+'-'+l+'.webp','WEBP',quality=64,method=6); n+=os.path.getsize(D+a+'-'+l+'.webp')
print(len(NOMS)*2,'images,',n,'octets')
