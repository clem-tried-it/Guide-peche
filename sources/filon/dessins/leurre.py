"""Un leurre sculpté, qui nage dans une rivière dont le courant est calculé autour de lui : il brasse l'eau pour de vrai.
Emploi, depuis ce dossier : python3 leurre.py grub  -> ../img/essai-grub.webp   (deux à trois minutes de calcul ; --vite : relief seul, sans le courant)
Unités : points d'écran (image de 430 x 280, k = 3). Tête à gauche : le courant vient de la gauche."""
import sys,os,subprocess,numpy as np,cv2
import dessins as d
from dessins import lisse,rond
W,HH,K,Z=1290,840,3,3
def courbe(P,n): return lisse(P,n,False)
class Relief:
    """Une hauteur (en mètres au-dessus de l'eau) et un masque, dessinés au triple."""
    def __init__(s): s.h=np.zeros((HH*Z,W*Z),np.float32); s.m=np.zeros((HH*Z,W*Z),np.uint8); s.c=s.m.copy()   # c : ce qui fait obstacle au courant (ni fil, ni hameçon)
    def _local(s,C,r,sym=False):
        """Pour chaque point proche du tracé : abscisse u (0 à 1), écart signé n rapporté à la demi-largeur."""
        q=C*K*Z; e=r*K*Z; x0,y0=np.maximum(0,np.floor(q.min(0)-e.max()-4)).astype(int); x1,y1=np.ceil(q.max(0)+e.max()+4).astype(int); x1,y1=min(x1,W*Z),min(y1,HH*Z)
        g=2; X,Y=np.meshgrid(np.arange(x0,x1,g)+.5,np.arange(y0,y1,g)+.5); M=np.stack([X.ravel(),Y.ravel()],1); T=np.gradient(q,axis=0); T/=np.hypot(*T.T)[:,None]+1e-9
        from scipy.spatial import cKDTree
        if sym:      # volume rond : la réunion des boules, sans pincement là où la largeur change
            c,ec=q,e; D=np.empty(len(M),np.float32); i=np.empty(len(M),int)
            for a in range(0,len(M),40000): w=np.hypot(M[a:a+40000,None,0]-c[None,:,0],M[a:a+40000,None,1]-c[None,:,1]); j=np.argmin(w-ec[None],1); D[a:a+40000]=w[np.arange(len(j)),j]; i[a:a+40000]=j
            s.u=cKDTree(q).query(M,workers=2)[1]/(len(q)-1)      # abscisse droite, pour les anneaux
        else: D,i=cKDTree(q).query(M,workers=2)
        v=M-q[i]; n=v[:,0]*-T[i,1]+v[:,1]*T[i,0]; n=D if sym else np.sign(n)*D; r_=e[i]; sh=X.shape; up=lambda a:cv2.resize(a.reshape(sh).astype(np.float32),(x1-x0,y1-y0),interpolation=cv2.INTER_LINEAR)
        s.u=up(s.u) if sym else None
        return (slice(y0,y1),slice(x0,x1)),up(i/(len(q)-1)),up(n/r_),up(D-r_)
    def corps(s,P,l,haut,anneaux=None,n=420,obstacle=True):
        """Volume rond. l et haut : listes (abscisse, valeur) ; anneaux : (début, fin, nombre) de sillons."""
        C=courbe(P,n); u=np.linspace(0,1,n); f=lambda L,t:np.interp(t,*zip(*L)); z,t,nn,b=s._local(C,f(l,u),True); a=np.clip(1-nn**2,0,1); H=f(haut,t.ravel()).reshape(t.shape)*np.sqrt(a)
        if anneaux: p=(s.u-anneaux[0])/(anneaux[1]-anneaux[0]); w=np.clip(np.minimum(p,1-p)*14,0,1); H=H*(1-.17*w*np.clip(np.cos(2*np.pi*(p*anneaux[2]+.10*nn**2)),0,1)**5)
        k=b<0; s.h[z]=np.where(k,np.maximum(s.h[z],H),s.h[z]); q=(np.clip(.5-b,0,1)*255).astype(np.uint8); s.m[z]=np.maximum(s.m[z],q); s.c[z]=np.maximum(s.c[z],q*obstacle)
    def ruban(s,P,l,haut,vrille,n=900):
        """Lame souple et plate qui se tord : la pente en travers change de sens avec vrille(u), de -1 à 1."""
        C=courbe(P,n); u=np.linspace(0,1,n); f=lambda L,t:np.interp(t,*zip(*L)); z,t,nn,b=s._local(C,f(l,u)); v=f(vrille,t.ravel()).reshape(t.shape); bord=np.clip((1-np.abs(nn))/.16,0,1)**.5
        H=(f(haut,t.ravel()).reshape(t.shape)*(1+.62*v*nn)+1.2*np.cos(nn*np.pi*2.5)*np.abs(v))*bord; k=b<0; s.h[z]=np.where(k,np.maximum(s.h[z],H),s.h[z]); q=(np.clip(.5-b,0,1)*255).astype(np.uint8); s.m[z]=np.maximum(s.m[z],q); s.c[z]=np.maximum(s.c[z],q)
    def trait(s,P,e0,e1,haut,n=260):
        s.corps(P,[(0,e0),(1,e1)],[(0,haut),(1,haut)],None,n,False)
    def creux(s,x,y,r,prof=1.):
        c=np.zeros_like(s.m); cv2.circle(c,(int(x*K*Z*16),int(y*K*Z*16)),int(r*K*Z*16),255,-1,cv2.LINE_AA,4); s.h*=1-prof*cv2.GaussianBlur(c,(0,0),1.5).astype(np.float32)/255
    def fini(s):
        return cv2.resize(s.h,(W,HH),interpolation=cv2.INTER_AREA),cv2.resize(s.m,(W,HH),interpolation=cv2.INTER_AREA)
def sculpter(im,h,m,gain=3.2,az=308.,el=38.):
    """Rend le volume : la lumière vient du haut à gauche, comme sur la photo ; ombres propres, creux assombris, reflet doux."""
    H=cv2.GaussianBlur(h*gain/1.97,(0,0),1.1); gx,gy=cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)/8,cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)/8; n=1/np.sqrt(1+gx*gx+gy*gy); a,b=np.radians(az),np.radians(el); lx,ly,lz=np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)
    lam=np.clip((-gx*lx-gy*ly+lz)*n,0,1)/lz; om=np.ones_like(H)
    for i in range(1,46): p=i*2.; q=cv2.warpAffine(H,np.float32([[1,0,-lx*p/np.cos(b)],[0,1,-ly*p/np.cos(b)]]),(H.shape[1],H.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP*0); om=np.minimum(om,1-np.clip((q-H-p*np.tan(b))/7,0,1))
    om=cv2.GaussianBlur(om,(0,0),1.6); ao=1-np.clip((cv2.GaussianBlur(H,(0,0),7)-H)/16,0,.55)-np.clip((cv2.GaussianBlur(H,(0,0),2.2)-H)/6,0,.35)
    g=im.mean(2); tex=np.clip(g/(cv2.GaussianBlur(g,(0,0),6)+1),.72,1.28)[...,None]; s=np.array([134,184,214],np.float32)*tex
    hx,hy,hz=lx,ly,lz+1; hn=np.sqrt(hx*hx+hy*hy+hz*hz); sp=np.clip((-gx*hx-gy*hy+hz)*n/hn,0,1)**26
    c=s*(.30*ao+.80*np.clip(lam,0,1.32)*(.22+.78*om)*np.clip(ao+.12,0,1))[...,None]+np.array([150,196,224],np.float32)*(.20*sp*om)[...,None]; o=np.clip((m.astype(np.float32)/255-.35)/.5,0,1)[...,None]; return np.clip(im*(1-o)+c*o,0,255).astype(np.uint8)
def nager(r,f,centre=(2000,2050),y0=14.,vite=False,pas=24000,clair=1.9):
    """Pose le relief dans une rivière et calcule le courant autour : les tourbillons de l'image sont ceux du calcul, à un instant donné. clair : éclaircit l'eau lente."""
    h,m=r.fini(); q=d.ondes(11); mur=d.berges(860,12+q(50,6),314+q(45,6)); e=.5; X,Y=np.meshgrid(np.arange(860)*e*K,(np.arange(330)*e+y0)*K); o=cv2.remap(cv2.resize(r.c,(W,HH),interpolation=cv2.INTER_AREA),X.astype(np.float32),Y.astype(np.float32),cv2.INTER_LINEAR)
    s=d.adoucir(np.maximum(mur,(o>120).astype(np.uint8))); s=np.maximum(s,(o>120).astype(np.uint8)); n=d.TMP+'nage-'+os.path.basename(f or 'x')+'.npy'
    if vite: v=np.zeros((330,860,2),np.float32); v[...,0]=(s==0)*.6
    else: v=d.simuler(s,pas,pas-90); np.save(n,v)
    w=np.clip((np.arange(860)-30)/110,0,1)[None]; w=w*w*(3-2*w); v[...,0]=v[...,0]*w+.42*(1-w)*(s==0); v[...,1]*=w      # à l'entrée, l'eau arrive lisse
    return d.garder(sculpter(d.peindre(v*clair,s,None,centre,y0,e,relief=(h,m)).astype(np.float32),h,m),f)
def grub():
    """Grub : tête plombée, corps annelé, longue queue en faucille qui ondule."""
    r=Relief(); r.trait([(-12,16),(20,32),(54,51),(85.5,68)],.75,.75,9)
    r.ruban([(214,96),(236,102),(257,120),(284,136),(314,125),(331,97),(347,70),(371,57),(394,63),(413,75)],[(0,4),(.10,8.4),(.25,17),(.41,20),(.58,17),(.76,11),(.92,5.4),(1,1.2)],[(0,2),(.09,9),(.20,15),(.6,13),(1,8)],[(0,0),(.12,.3),(.33,1),(.49,.45),(.60,-.4),(.75,-1),(.90,-.5),(1,0)])
    r.corps([(103,88),(126,87),(152,88),(180,91),(208,95),(240,103)],[(0,19.5),(.10,21.3),(.28,21.6),(.50,17.8),(.72,11.2),(.86,7.6),(1,3.2)],[(0,30),(.28,31),(.55,25),(.78,18),(1,6)],(.08,.80,14))
    u=np.linspace(0,1,24); g=np.sqrt(1-(1-u)**2.3); r.corps([(62,91),(76,90),(91,89),(108,88)],list(zip(u,.5+22.2*g)),list(zip(u,3+34*g)))
    a=np.linspace(0,2*np.pi,40); r.trait([(88+3.6*np.cos(t),66+3.6*np.sin(t)) for t in a],1.3,1.3,22); r.trait([(85+7.6*np.cos(t),87+7.6*np.sin(t)) for t in a],1.6,1.6,42); r.creux(85,87,6.0,.40); r.creux(85,87,3.2,1.)
    r.trait([(166,86),(176,69),(187,55),(185,43),(173,38),(162,44),(159,53)],2.2,.9,32)
    return r
if __name__=='__main__':
    for nom in [a for a in sys.argv[1:] if a[0]!='-']: nager(globals()[nom](),d.ICI+'../img/essai-'+nom+'.webp',vite='--vite' in sys.argv)
