"""Dessins du Filon : des formes creusées dans une photo aérienne du SPW (orthophoto 2026, CC BY 4.0), sable au fond, eau bleue.
Tout se mesure en points d'écran : une image fait 430 x 280 points (1290 x 840 pixels, k = 3). Dessin entre y = 25 et y = 200 : le bas reçoit le texte et le titre.
Emploi, depuis ce dossier : python3 dessins.py <nom>…  -> ../img/essai-<nom>.webp
Noms : shad, lame, crank, dropshot (leurres) ; lune, flocon, goutte ; poste, darse, ile, elargissement (courant calculé, cinq minutes chacun) ; couverture, sol.
Nouvelle image : écrire une petite fonction sur le modèle de lame() ou de ile(), regarder le résultat, puis l'enregistrer dans ../img/ sous le nom attendu par le gabarit
(poste, leurre, vraifaux, dossier) ou dans ../img/banque/ pour un numéro suivant. Jamais de flèche, de texte ni de logo dans une image."""
import numpy as np, cv2, subprocess, sys, os
from scipy.interpolate import splprep,splev
ICI=os.path.dirname(os.path.abspath(__file__))+'/'; TMP='/dev/shm/filon-' if os.path.isdir('/dev/shm') else '/tmp/filon-'
for c,o in(('relief','-O3 -march=native -ffast-math -fopenmp'),('courant','-O3 -march=native -ffast-math -fopenmp')):
    if not os.path.exists(ICI+c): subprocess.run(f'gcc {o} -o {ICI}{c} {ICI}{c}.c -lm',shell=True,check=True)
S=2.; N=2000; rng=np.random.default_rng(2)
P=cv2.imread(ICI+'photo-spw.jpg')[:,:,::-1].astype(np.float32); Lum=cv2.GaussianBlur(P@np.array([.3,.59,.11],np.float32),(0,0),.8)/255
def br(s):
    n=cv2.GaussianBlur(rng.standard_normal((N,N)).astype(np.float32),(0,0),s); return n/n.std()
pitch=54; cx,cy=2000.,2000.

def rendre(w,hh,fov,dist,f,ss=2):
    p=np.radians(pitch)
    a=[ICI+'relief',TMP+'x.f32',N,N,S,w*ss,hh*ss,cx,cy+dist*np.cos(p),dist*np.sin(p),cx,cy,0,fov,308,33,float(h.max())+2,TMP+'ox.f32']
    subprocess.run([str(v) for v in a],check=True); o=np.fromfile(TMP+'ox.f32',np.float32).reshape(hh*ss,w*ss,8)
    x,y,z,nx,ny,nz,sh,ao=[o[...,k] for k in range(8)]
    s=lambda a:cv2.remap(a.astype(np.float32),(x/S-.5).astype(np.float32),(y/S-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    L=s(lit); lum=s(Lum); az,el=np.radians(308),np.radians(33)
    lam=np.clip(nx*np.sin(az)*np.cos(el)-ny*np.cos(az)*np.cos(el)+nz*np.sin(el),0,1)/np.sin(el); sh=np.clip(sh,0,1)
    v=np.clip((lum-.08)/.75,0,1)**.95; ter=np.array([34,42,52])+(np.array([138,150,163])-np.array([34,42,52]))*v[...,None]
    ter=ter*.66*(.42*ao+.58*lam*(.35+.65*sh))[...,None]
    mic=s(br(1.1)); sab=np.array([212,184,134])*(.92+.07*mic)[...,None]*(.38*ao+.66*lam*(.18+.82*sh))[...,None]
    st=s(br(1.0)); mur=np.array([104,94,76])*(.65+.28*st)[...,None]*(.34*ao+.8*np.clip(lam,0,1.2)*sh)[...,None]
    c=ter*(1-L[...,None])+sab*L[...,None]
    pm=(np.clip((.78-nz)/.35,0,1)*(z<-3)*np.clip((z+.87*s(dep))/(.21*s(dep)+.1),0,1))[...,None]; c=c*(1-pm)+mur*pm
    # brume légère vers le haut, assombrissement vers les bords
    yy=((np.arange(hh*ss)+.5)/(hh*ss))[:,None,None]; f0=np.clip(1-yy/.42,0,1)**1.5*BRUME; c=c*(1-f0)+np.array([92,108,114])*f0
    m=cv2.GaussianBlur(cv2.resize((L[...,None]*c).astype(np.float32),None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),(0,0),9); c=c+.16*cv2.resize(m,(c.shape[1],c.shape[0]))
    c=np.where(c>200,200+55*(1-np.exp(-(c-200)/55)),c); c=cv2.resize(c.astype(np.float32),(w,hh),interpolation=cv2.INTER_AREA)
    return np.clip(c,0,255)[:,:,::-1].astype(np.uint8)
FOV,DIST=30,4750
def lisse(P,n=400,ferme=True):
    P=np.array(P,float); P=np.vstack([P,P[:1]]) if ferme else P; t,_=splprep(P.T,s=0,per=ferme); return np.stack(splev(np.linspace(0,1,n),t),1)
def forme(w,hh,k,pleins,trous,traits,centre,f,q=84,brume=.5,prof=1.,bosses=(),eau=(),haut=0,relief=None):
    """pleins : contours remplis ; trous : contours laissés au niveau du sol ; traits : (ligne, demi-épaisseur) ; bosses : (x, y, r, hauteur) sur le fond ; eau : contours remplis d'eau ; relief : (hauteurs en mètres, masque), aux dimensions de l'image, un objet qui dépasse (voir leurre.py). Unités : points d'écran."""
    global cx,cy,h,lit,dep,BRUME; BRUME=brume; cx,cy=centre; F=(w/2)/np.tan(np.radians(FOV)/2); p=np.radians(pitch); M=300
    yy,xx=np.mgrid[0:N,0:N].astype(np.float32)*S+S/2; pr=DIST-np.cos(p)*(yy-cy); U=w/2+F*(xx-cx)/pr; V=hh/2+F*np.sin(p)*(yy-cy)/pr
    m=np.zeros((hh+2*M,w+2*M),np.uint8); q16=lambda l:[np.round((np.array(l,float)*k+M)*16).astype(np.int32)]
    for l in pleins: cv2.fillPoly(m,q16(l),255,cv2.LINE_AA,4)
    for l,e in traits: cv2.polylines(m,q16(l),False,255,max(1,int(round(2*e*k))),cv2.LINE_AA,4)
    for l in trous: cv2.fillPoly(m,q16(l),0,cv2.LINE_AA,4)
    pj=lambda a:cv2.remap(a.astype(np.float32),(U+M).astype(np.float32),(V+M).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    b=(m>127).astype(np.uint8); do=pj(cv2.distanceTransform(1-b,cv2.DIST_L2,5)); di=pj(cv2.distanceTransform(b,cv2.DIST_L2,5)); e=pr/F; wob=br(18)*3.2+br(7)*1.5
    d=(do-di)*e+wob; lit=(1-np.clip(d/7,0,1)).astype(np.float32); fond=np.clip(-d/70,0,1); dep=(np.full((N,N),44*prof)*np.clip(.55+fond,0,1)).astype(np.float32)
    rel=np.zeros((N,N),np.float32)
    for x,y,r,a in bosses:
        dd=np.hypot(U-x*k,(V-y*k))/(r*k); rel+=a*(np.exp(-((dd-1)/.22)**2)-.75*(dd<1)*(1-dd**2))
    arb=np.clip((.34-Lum)*3,0,1)*5*(br(1.2)*.5+.5)
    h=((arb+br(60)*3)*(1-lit)+(-dep+(br(2)*.7+br(4)*1.4+br(12)*2.4+br(33)*2.6)*min(1,prof)+rel)*lit).astype(np.float32)
    if relief is not None:
        p0=lambda a:cv2.remap(a.astype(np.float32),U.astype(np.float32),V.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); o=p0(relief[1])>127; h=np.where(o,3+p0(relief[0])+br(1.6)*.35,h).astype(np.float32); lit=np.where(o,1,lit).astype(np.float32)
    h.tofile(TMP+'x.f32')
    im=rendre(w,hh,FOV,DIST,f).astype(np.float32)
    if eau:
        a=np.zeros((hh,w),np.uint8); [cv2.fillPoly(a,[np.round(np.array(l,float)*k*16).astype(np.int32)],255,cv2.LINE_AA,4) for l in eau]; a=cv2.GaussianBlur(a,(0,0),1.2).astype(np.float32)/255
        g=np.array([238,214,120],np.float32); lu=im.mean(2,keepdims=True)/150; im=im*(1-a[...,None])+g*np.clip(.86+.10*lu,.7,1.05)*a[...,None]
        for sg,am in((10,.5),(30,.45)): im=im+np.array([225,190,105],np.float32)*(am*cv2.GaussianBlur(a,(0,0),sg)*(1-a))[...,None]
    if haut: im=im[haut:]
    return garder(np.clip(im,0,255).astype(np.uint8),f)
_t=np.linspace(0,2*np.pi,90); rond=lambda x,y,r:np.stack([x+r*np.cos(_t),y+r*np.sin(_t)],1)
def poisson(x,y,L_,an):
    q=lisse([(0,0),(.10,-.075),(.30,-.115),(.52,-.10),(.74,-.045),(.84,-.03),(1.0,-.13),(.955,0),(1.0,.13),(.84,.035),(.74,.05),(.52,.10),(.30,.105),(.10,.07)],160); q=(q-[.4,0])*L_; ca,sa=np.cos(an),np.sin(an); return np.stack([x+q[:,0]*ca-q[:,1]*sa,y+q[:,0]*sa+q[:,1]*ca],1)
def simuler(mur,pas=42000,rode=12000):
    """mur : tableau (H, W) d'octets, 1 = terre, 0 = eau ; le courant entre à gauche. Rend la vitesse moyenne (H, W, 2), 1 = vitesse d'entrée. 860 x 330 : environ 5 minutes."""
    H,W=mur.shape; mur.astype(np.uint8).tofile(TMP+'mur.u8'); subprocess.run([ICI+'courant',TMP+'mur.u8',str(W),str(H),str(pas),str(rode),TMP+'vit.f32'],check=True)
    v=np.fromfile(TMP+'vit.f32',np.float32).reshape(H,W,2)*(mur==0)[...,None]; assert np.isfinite(v).all() and np.hypot(v[...,0],v[...,1]).max()<4,'le calcul du courant a divergé : adoucir les angles du masque'; return v
def peindre(v,mur,f,centre=(2000,2050),y0=48.,e=.5,poissons=(),ligne=None,w=1290,hh=840,k=3,relief=None):
    """L'eau suit la simulation : claire où elle file, foncée où elle dort. poissons : (x, y, longueur, angle) en points ; ligne : tracé en or, en points."""
    c_=cv2.copyMakeBorder((mur==0).astype(np.uint8),0,0,60,60,cv2.BORDER_REPLICATE); c_=(cv2.GaussianBlur(c_.astype(np.float32),(0,0),2.5)>.5).astype(np.uint8)
    ct,hi=cv2.findContours(c_,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); pt=lambda c:(lambda z:np.stack([(z[:,0]-60)*e,y0+z[:,1]*e],1))(c[:,0].astype(float)[::3]); i0=max((i for i in range(len(ct)) if hi[0][i][3]<0),key=lambda i:len(ct[i]))
    riv=pt(ct[i0]); iles=[pt(ct[i]) for i in range(len(ct)) if hi[0][i][3]==i0 and len(ct[i])>24 and relief is None]
    im=forme(w,hh,k,[riv],iles,[],centre,None,prof=.8,relief=relief).astype(np.float32); m=np.zeros((hh,w),np.uint8); cv2.fillPoly(m,[np.round(riv*k*16).astype(np.int32)],255,cv2.LINE_AA,4); [cv2.fillPoly(m,[np.round(i*k*16).astype(np.int32)],0,cv2.LINE_AA,4) for i in iles]
    g=k*e; yy,xx=np.mgrid[0:hh,0:w].astype(np.float32); U,V=xx/g,(yy/k-y0)/e; ech=lambda a:cv2.remap(a.astype(np.float32),U.astype(np.float32),V.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    vx,vy=ech(cv2.GaussianBlur(v[...,0],(0,0),1.6)),ech(cv2.GaussianBlur(v[...,1],(0,0),1.6)); sp=np.hypot(vx,vy)
    r=np.random.default_rng(5); n=cv2.GaussianBlur(r.standard_normal((hh,w)).astype(np.float32),(0,0),1.25); n/=n.std(); s=n.copy(); W_=np.ones_like(n)
    for sens in(1,-1):
        px,py=xx.copy(),yy.copy()
        for i in range(34):
            a,b=cv2.remap(vx,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),cv2.remap(vy,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); px+=sens*a*1.5; py+=sens*b*1.5; q=1-i/36; s+=q*cv2.remap(n,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); W_+=q
    s/=np.sqrt(W_); s/=s[m>0].std(); t=np.clip((sp-.12)/1.35,0,1); t=t*t*(3-2*t)
    A,B,C=np.array([66,46,22]),np.array([168,118,52]),np.array([240,222,168]); col=np.where(t[...,None]<.5,A+(B-A)*(t[...,None]*2),B+(C-B)*(t[...,None]*2-1)).astype(np.float32); col=col*(1+s[...,None]*(.045+.10*t[...,None]))
    di=cv2.distanceTransform((m>127).astype(np.uint8),cv2.DIST_L2,5); eau=np.clip((di-9-3.5*cv2.GaussianBlur(r.standard_normal((hh,w)).astype(np.float32),(0,0),9)*9)/7,0,1); fd=np.clip((di-9)/34,0,1); al=(eau*(.72+.28*np.maximum(fd,t)))[...,None]
    if relief is not None:   # l'objet reste au-dessus de l'eau, avec son ombre dessous
        o=relief[1].astype(np.float32)/255; om=cv2.warpAffine(cv2.GaussianBlur(o,(0,0),9),np.float32([[1,0,15],[0,1,19]]),(w,hh)); col=col*(1-.50*om-.22*cv2.GaussianBlur(o,(0,0),4))[...,None]; al=al*(1-np.clip((o-.35)/.5,0,1))[...,None]
    im=im*(1-al)+col*al
    if ligne is not None:
        u=np.linspace(0,1,1400); L=np.array(ligne,float); X=np.stack([np.interp(u,np.linspace(0,1,len(L)),L[:,i]) for i in(0,1)],1)*k; c=np.zeros((hh,w),np.uint8)
        for (x,y),z in zip(X,u): cv2.circle(c,(int(round(x*16)),int(round(y*16))),int(round((1.1+4.1*np.sin(np.pi*z)**.55)*16)),255,-1,cv2.LINE_AA,4)
        c=c.astype(np.float32)/255; im=im*(1-.55*np.clip(cv2.GaussianBlur(c,(0,0),5)*2,0,1))[...,None]+np.array([126,204,240],np.float32)*(.55*cv2.GaussianBlur(c,(0,0),9))[...,None]; im=im*(1-c[...,None])+np.array([150,214,244],np.float32)*c[...,None]
    q=np.zeros((hh,w),np.uint8)
    for x,y,L_,an in poissons: cv2.fillPoly(q,[np.round(poisson(x,y,L_,an)*k*16).astype(np.int32)],255,cv2.LINE_AA,4)
    q=q.astype(np.float32)/255; im=im*(1-.6*np.clip(cv2.GaussianBlur(q,(0,0),4)*1.6,0,1))[...,None]; im=im*(1-q[...,None])+np.array([158,212,240],np.float32)*q[...,None]
    im=np.clip(im,0,255).astype(np.uint8); return garder(im,f)
def garder(im,f):
    if f: cv2.imwrite(f,im,[cv2.IMWRITE_WEBP_QUALITY,76] if f.endswith("webp") else []); print(f,im.shape,os.path.getsize(f)//1024,'Ko',flush=True)
    return im
def suivre(v,x,y,fin,e=.5,y0=48.):
    """y0 : le même que dans peindre(). Ligne de courant depuis (x, y), en mailles, jusqu'à l'abscisse fin : la limite entre l'eau qui file et l'eau qui tourne quand on part de la pointe."""
    sm=cv2.GaussianBlur(v,(0,0),2.2); L=[(x,y)]
    for _ in range(4000):
        a,b=[cv2.getRectSubPix(sm[...,i].astype(np.float32),(1,1),(float(x),float(y)))[0,0] for i in(0,1)]; n=np.hypot(a,b)+1e-6; x+=.25*a/n; y+=.25*b/n; L.append((x,y))
        if x>fin: break
    L=np.array(L)[::12]; q=np.stack([np.convolve(np.pad(L[:,i],9,mode='edge'),np.ones(19)/19,'valid') for i in(0,1)],1); q[0]=L[0]; return np.stack([q[:,0]*e,y0+q[:,1]*e],1)
# --- les images du numéro 0, qui servent de modèles
def sol(f,centre=(1400,2450)): return forme(1290,840,3,[],[],[],centre,f)
def couverture(f,hL=490,wL=434,t=78.):
    """Le X, creusé plus large ; 1500 x 1390."""
    global cx,cy,h,lit,dep,BRUME; BRUME=.62; cx,cy=2000.,2000.; yy,xx=np.mgrid[0:N,0:N]*S+S/2; X=xx-cx; Y=(yy-cy)*np.sin(np.radians(pitch))
    def seg(ax,ay,bx,by): ux,uy=bx-ax,by-ay; k=np.clip(((X-ax)*ux+(Y-ay)*uy)/(ux*ux+uy*uy),0,1); return np.hypot(X-ax-k*ux,Y-ay-k*uy)
    d=np.minimum(seg(-wL,-hL,wL,hL),seg(-wL,hL,wL,-hL))+br(30)*7.6+br(9)*2.6; lit=(1-np.clip((d-t)/9,0,1)).astype(np.float32); dep=np.full((N,N),68.,np.float32); arb=np.clip((.34-Lum)*3,0,1)*5*(br(1.2)*.5+.5)
    h=((arb+br(60)*3)*(1-lit)+(-68+br(2)*.7+br(5)*1.7+br(14)*3+br(40)*3.5+16*np.clip(d/t,0,1)**3)*lit).astype(np.float32); h.tofile(TMP+'x.f32'); return garder(rendre(1500,1800,30,4750,None)[410:],f)
def shad(f):
    dx,dy,z=66,44,1.06; P=lambda L:[(dx+x*z,dy+y*z) for x,y in L]
    corps=lisse(P([(62,70),(72,54),(98,43),(135,39),(172,43),(206,52),(236,61),(256,67),(266,63),(278,47),(291,38),(301,46),(302,66),(296,86),(284,95),(274,86),(262,77),(236,80),(206,89),(170,97),(134,99),(98,94),(74,84)]))
    ham=lisse(P([(168,42),(178,28),(176,14),(163,10),(154,18)]),80,False); fil=lisse([(dx+69*z,dy+52*z),(dx+58*z,dy+30*z),(60,20),(-30,-22)],80,False)
    return forme(1290,840,3,[corps,rond(dx+66*z,dy+69*z,19)],[rond(dx+62*z,dy+64*z,4.2)],[(ham,2.3),(fil,1.0)],(2000,2060),f,prof=.95)
def lune(f):
    r=np.random.default_rng(12); B=[(r.uniform(-60,60),r.uniform(-60,60),r.uniform(4,15)) for _ in range(60)]; B=[(x,y,s) for x,y,s in B if np.hypot(x,y)<74-s][:26]
    return forme(1290,840,3,[rond(300,118,88)],[],[],(1500,1500),f,bosses=[(300+x*1.07,118+y*1.07,s*1.07,2.5+s*.55) for x,y,s in B],prof=.9)
def berges(W,haut,bas,H=330):
    """Masque terre / eau à partir des deux berges (en mailles, une valeur par colonne)."""
    y=np.arange(H)[:,None]; m=((y<np.asarray(haut)[None])|(y>np.asarray(bas)[None])).astype(np.uint8); m[0]=m[-1]=1; return m
def poste(f):
    """Une avancée de berge : l'eau tourne derrière, la limite est en or."""
    g=np.load(ICI+'poste.npz'); bas=g['bas'].astype(float); m=berges(860,g['haut'],bas); v=simuler(m); X0=int(np.argmin(bas[200:330]))+200; L=suivre(v,X0+14.,bas[X0+14]-9.,640); P=[]
    for q,dy,T in((.17,9.5,16),(.40,11.5,21),(.66,10.5,17)): i=int(q*len(L)); a,b=L[i-3],L[i+3]; P.append((L[i,0],L[i,1]+dy,T,np.arctan2(b[1]-a[1],b[0]-a[0])))
    return peindre(v,m,f,poissons=P,ligne=L)
def darse(f):
    """Un bassin ouvert sur la rivière : l'eau y tourne à peine."""
    r=np.random.default_rng(8); q=lambda s,a:(lambda n:n/abs(n).max()*a)(cv2.GaussianBlur(r.standard_normal((1,860)).astype(np.float32),(0,0),s)[0]); m=berges(860,16+q(40,7),172+q(45,6))
    b=np.zeros((330,860),np.uint8); cv2.fillPoly(b,[np.array([[352,150],[590,150],[612,302],[360,306]],np.int32)],1); c=cv2.morphologyEx(cv2.copyMakeBorder(b,60,60,60,60,cv2.BORDER_CONSTANT),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41)))[60:-60,60:-60]; c[:190]=b[:190]; m[c>0]=0
    m=(cv2.GaussianBlur(m.astype(np.float32),(0,0),4)>.5).astype(np.uint8); m[0]=m[-1]=1; v=simuler(m)
    return peindre(v,m,f,(1750,2350),30.,poissons=[(196,131,20,.10),(232,154,17,-.05),(270,134,22,0),(205,167,15,.12)])
# --- la banque : des images prêtes pour les numéros suivants
def adoucir(m): m=(cv2.GaussianBlur(m.astype(np.float32),(0,0),4)>.5).astype(np.uint8); m[0]=m[-1]=1; return m
def ondes(graine): r=np.random.default_rng(graine); return lambda s,a:(lambda n:n/abs(n).max()*a)(cv2.GaussianBlur(r.standard_normal((1,860)).astype(np.float32),(0,0),s)[0])
def ile(f):
    """Une île : le calme qui la suit et sa limite avec le courant. La ligne part de l'épaule de l'île, juste à l'extérieur du calme : partie de la pointe, elle tourne en rond."""
    q=ondes(4); m=berges(860,18+q(45,7),300+q(50,7)); cv2.ellipse(m,(250,158),(92,33),2,0,360,1,-1); m=adoucir(m); v=simuler(m); np.save(TMP+'ile.npy',v); L=suivre(v,300.,204.,640,y0=32.)
    return peindre(v,m,f,(1900,1750),32.,poissons=[(189,107,18,.0),(213,112,15,.03)],ligne=L)
def elargissement(f):
    """Le lit s'élargit d'un coup, comme à la sortie d'une écluse ou d'un pont étroit : l'eau tourne dans les deux coins."""
    q=ondes(6); x=np.arange(860); s=1/(1+np.exp(-(x-262)/9.)); m=adoucir(berges(860,100-78*s+q(40,5),214+88*s+q(45,5))); v=simuler(m); L=suivre(v,268.,208.,640,y0=32.)
    return peindre(v,m,f,(1600,2100),32.,poissons=[(L[i,0],L[i,1]+dy,T,.06) for i,dy,T in((int(.20*len(L)),11.5,19),(int(.42*len(L)),12.5,16))]+[(172,54,17,.03)],ligne=L)
def triple(x,y,t=1.):
    """Un hameçon triple vu de côté, accroché en (x, y)."""
    a=lambda L:lisse([(x+u*t,y+w*t) for u,w in L],60,False); return[(a([(0,0),(0,7),(0,14),(0,20)]),1.7),(a([(0,17),(-2,25),(-8,27),(-12,22),(-12,13)]),1.5),(a([(0,17),(2,25),(8,27),(12,22),(12,13)]),1.5)]
def lame(f):
    """Une lame vibrante : plaque de métal, plomb au menton, trois trous sur le dos."""
    c=lisse([(98,96),(118,72),(158,52),(196,49),(238,62),(282,80),(306,84),(334,60),(344,64),(334,90),(344,118),(334,122),(304,100),(262,112),(206,128),(152,132),(114,120)]); fil=lisse([(181,58),(172,34),(120,6),(30,-22)],80,False)
    return forme(1290,840,3,[c,rond(133,108,19)],[rond(124,88,4.4)]+[rond(x_,y_,2.3) for x_,y_ in((166,61),(181,59),(196,60))],[(fil,1.0)]+triple(160,133)+triple(262,113,.9),(1700,2300),f,prof=.8)
def crank(f):
    """Un poisson nageur à bavette."""
    c=lisse([(118,86),(140,58),(186,46),(238,54),(284,78),(312,92),(318,99),(304,104),(262,118),(204,130),(154,126),(126,108)]); b=lisse([(126,101),(112,112),(92,132),(80,150),(90,157),(112,146),(134,126),(142,114)]); fil=lisse([(120,88),(92,70),(50,38),(-10,10)],80,False)
    return forme(1290,840,3,[c,b],[rond(152,84,5)],[(fil,1.0)]+triple(196,130)+triple(296,107,.85),(2350,1900),f,prof=.95)
def dropshot(f):
    """Le montage drop shot : le leurre au-dessus du plomb."""
    v=lisse([(203,82),(214,76),(246,73),(286,77),(318,82),(336,76),(348,66),(353,70),(346,84),(353,98),(348,102),(334,92),(316,89),(284,91),(246,92),(214,90)]); p=lisse([(196,150),(203,158),(208,174),(204,188),(196,193),(188,188),(184,174),(189,158)]); h=lisse([(197,82),(208,80),(214,71),(209,63),(201,64)],60,False)
    return forme(1290,840,3,[v,p],[],[([(196,-30),(196,152)],1.0),(h,1.6)],(2200,2200),f,prof=.9)
def flocon(f):
    T=[]
    for i in range(6):
        a=np.pi/6+i*np.pi/3; d=np.array([np.cos(a),np.sin(a)]); o=np.array([300,112.]); T.append(([o,o+d*78],3.4))
        for r_,l_ in((34,20),(56,15)):
            for s_ in(1,-1): b=a+s_*np.pi/3; T.append(([o+d*r_,o+d*r_+l_*np.array([np.cos(b),np.sin(b)])],2.8))
    return forme(1290,840,3,[],[],T,(1500,1700),f,prof=.8)
def goutte(f): return forme(1290,840,3,[lisse([(300,30),(312,62),(336,96),(348,128),(338,162),(300,180),(262,162),(252,128),(264,96),(288,62)])],[],[],(1650,1500),f,prof=1.)
if __name__=='__main__':
    for nom in sys.argv[1:]: globals()[nom](ICI+'../img/essai-'+nom+'.webp')
