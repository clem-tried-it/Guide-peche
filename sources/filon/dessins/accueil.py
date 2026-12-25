"""Le poisson du bloc Filon, sur la page d'accueil : réduit en haut comme en bas pour que le texte reste sur du sombre, et creusé dans le relief noir des quatre blocs (l'auteur, 25/12/2026).
Emploi, depuis ce dossier : python3 accueil.py <sol.jpg de l'accueil> <dossier>  -> x-bande.jpg (téléphone), x.jpg (tablette), x-haut.jpg (ordinateur).
Le terrain est l'image du bloc Débits, en miroir, donnée au moteur : bords, parois et ombres sont exacts. Les bras de la rivière gardent leur largeur."""
import sys,inspect; SOL,OUT=sys.argv[1],sys.argv[2].rstrip('/')+'/'; sys.argv=sys.argv[:1]
import fossile as f2
from fossile import *
def bassin(o):
    L=9.5*.85/o.e
    g=[(-520,10),(-420,14),(-360,2),(-300,16),(-240,6),(-180,-10),(-130,4),(-92,4)]; dr=[(436,4),(478,-8),(530,6),(590,-6),(650,8),(720,0)]
    B=[(x,y-L) for x,y in g]+[(-60,-12),(-34,-22),(-12,-44),(22,-60),(70,-54),(124,-63),(190,-69),(250,-68),(302,-54),(346,-30),(384,-13),(412,-9)]+[(x,y-L) for x,y in dr]
    C=[(x,y+L) for x,y in dr][::-1]+[(412,17),(388,20),(363,37),(322,54),(276,61),(218,67),(156,57),(98,57),(44,51),(4,60),(-20,44),(-36,27),(-60,16)]+[(x,y+L) for x,y in g][::-1]
    return lisse([o.p(*q) for q in B+C],3000)
f2.bassin=bassin
dd=f2.d
src=inspect.getsource(dd.rendre); a="    ter=ter*.66*(.42*ao+.58*lam*(.35+.65*sh))[...,None]\n"; assert src.count(a)==1
src=src.replace(a,"    ombre=cv2.GaussianBlur(ao.astype(np.float32),(0,0),9*ss); ter=cv2.resize(FOND,(w*ss,hh*ss),interpolation=cv2.INTER_CUBIC)*np.clip(ombre/np.percentile(ombre,75),.45,1)[...,None]\n")
exec(compile(src,'rendre_noir','exec'),dd.__dict__)
sol=cv2.imread(SOL)[:,::-1]                                 # le relief du bloc Débits, en miroir : même matière, autre endroit
def fond(w,h,z,x,y): b=cv2.resize(sol,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC)[y:y+h,x:x+w]; assert b.shape[:2]==(h,w),b.shape; dd.FOND=np.clip(b[:,:,::-1].astype(np.float32),0,255)
def sortir(n,c=None):
    i=cv2.imread(n+'.png'); i=i if c is None else i[c:]; f={'n-bande':'x-bande','n-large':'x','n-haut':'x-haut'}[n]; cv2.imwrite(OUT+f+'.jpg',i,[cv2.IMWRITE_JPEG_QUALITY,86,cv2.IMWRITE_JPEG_PROGRESSIVE,1,cv2.IMWRITE_JPEG_OPTIMIZE,1]); print(f,i.shape)
B=.10
fond(1290,620,1,300,170); image('n-bande.png',1290,620,3,104,68,.62,brume=B); sortir('n-bande')
fond(1290,813,1.06,120,30); image('n-large.png',1290,813,3,104,64,.62,centre=(1750,2100),brume=B); sortir('n-large')
fond(900,1200,1.5,900,0); image('n-haut.png',900,1200,3,64,112,.5,centre=(1750,2420),brume=B); sortir('n-haut',80)
