"""La fenêtre : la confluence de Namur vue de haut, avec un carré d'où l'eau a été retirée. C'est l'image de la page Demande.
Tout est réel : relief du fond (un point tous les 50 cm) et photo du SPW, courant calculé de la page Confluence. Le relief est exagéré.
Emploi, depuis ce dossier : python3 fenetre.py <dossier>  où <dossier> contient bed.png, around.png, courant_surface.png et photo.jpg de la page Confluence -> demande.png"""
import sys,numpy as np,cv2
import dessins as d
def fenetre(D,f,w=1290,hh=620,E=3.7,kz=12.,rel=2.6,centre=(347.,161.),taille=(150.,126.),ou=(842,268),brume=.40,q=86):
    """E : unités de scène par mètre ; kz : unités par mètre de profondeur ; rel : exagération des creux et des bosses autour du fond médian ; centre et taille de la fenêtre en mètres dans le cadre de la page Confluence ; ou : sa place dans l'image."""
    N,S=d.N,d.S; g=np.radians(d.pitch); sg,cg=np.sin(g),np.cos(g); F=(w/2)/np.tan(np.radians(d.FOV)/2); d.BRUME=brume; d.cx=d.cy=2000.
    sol=lambda U,V:(lambda t:(lambda dy:(d.cx+(U-w/2)*(d.DIST-cg*dy)/F,d.cy+dy))(t*d.DIST/(sg+t*cg)))((V-hh/2)/F)          # pixel -> scène, à la surface
    X0,Y0=sol(np.float64(ou[0]),np.float64(ou[1])); ox,oy=centre[0]-X0/E,centre[1]-Y0/E                                       # mètres = scène / E + (ox, oy)
    bed=cv2.imread(D+'bed.png')[:,:,::-1].astype(np.float32); H=(bed[...,0]*256+bed[...,1])/200-20; M=(bed[...,2]>127).astype(np.float32); med=float(np.median(H[M>0])); H=np.where(M>0,H,0)
    ar=cv2.imread(D+'around.png',0); ph=cv2.imread(D+'photo.jpg').astype(np.float32)@np.array([.11,.59,.30],np.float32)/255; ph=cv2.GaussianBlur(ph,(0,0),1.6)
    jj,ii=np.mgrid[0:N,0:N].astype(np.float32); mx,my=((ii+.5)*S)/E+ox,((jj+.5)*S)/E+oy; L=cv2.INTER_LINEAR; rm=lambda a,x,y,b:cv2.remap(a.astype(np.float32),x.astype(np.float32),y.astype(np.float32),L,borderMode=b)
    eau=rm((ar>127),(mx+252)*2-.5,(my+221)*2-.5,cv2.BORDER_REPLICATE); eau=cv2.GaussianBlur(eau,(0,0),1.6); lum=rm(ph,(mx+252)*4-.5,(my+220)*4-.5,cv2.BORDER_REFLECT)
    ter=eau<.5; lum=np.clip((lum-lum[ter].mean())/lum[ter].std()*d.Lum.std()*1.05+d.Lum.mean(),0,1); sauve=d.Lum; d.Lum=lum.astype(np.float32)
    dans=rm(M,mx*2-.5,my*2-.5,cv2.BORDER_CONSTANT); z=rm(cv2.GaussianBlur(H,(0,0),1.1)/np.maximum(cv2.GaussianBlur(M,(0,0),1.1),.05)*M,mx*2-.5,my*2-.5,cv2.BORDER_REPLICATE)/np.maximum(dans,.05); z=np.where(dans>.5,z,med); z=np.where(z<med+1.2,med+(z-med)*rel,med+1.2*rel+(z-med-1.2)*(-med-1.2*rel)/(-med-1.2)); z=np.minimum(z,0)
    di=cv2.distanceTransform((eau>.5).astype(np.uint8),cv2.DIST_L2,5)*S; bord=np.clip(di/16,0,1); d.lit=np.clip((eau-.35)/.3,0,1).astype(np.float32); d.dep=np.maximum(8,-z*kz).astype(np.float32)
    br=d.br; arb=np.clip((lum-lum.mean())*16,-4,5)
    d.h=((arb+br(60)*2)*(1-d.lit)+(z*kz*(.55+.45*bord)+br(1.6)*.45+br(5)*.6)*d.lit).astype(np.float32); d.h.tofile(d.TMP+'x.f32'); im=d.rendre(w,hh,d.FOV,d.DIST,f).astype(np.float32); d.Lum=sauve
    # l'eau, posée à la surface : le courant réel de la page Confluence (débit habituel), clair où il file
    yy,xx=np.mgrid[0:hh,0:w].astype(np.float32); X,Y=sol(xx.astype(np.float64)+.5,yy.astype(np.float64)+.5); gx,gy=X/E+ox,Y/E+oy; pr=d.DIST-cg*(Y-d.cy)
    c=cv2.imread(D+'courant_surface.png')[220:440,:,::-1].astype(np.float32); m2=(c[...,2]>0).astype(np.float32); u_,v_,s_=(c[...,0]-128)/127*m2,(c[...,1]-128)/127*m2,c[...,2]
    pl=lambda a:cv2.GaussianBlur(a*m2,(0,0),2.2)/np.maximum(cv2.GaussianBlur(m2,(0,0),2.2),1e-3)
    r_=lambda a:rm(pl(a),gx/2-.5,gy/2-.5,cv2.BORDER_REPLICATE); vx,vy,sp=r_(u_),r_(v_),r_(s_); no=np.hypot(vx,vy)+1e-6; vx,vy=vx/no,vy/no*sg; sp=sp/np.percentile(s_[m2>0],72)
    m=np.clip((rm(cv2.GaussianBlur((ar>127).astype(np.float32),(0,0),2.2),(gx+252)*2-.5,(gy+221)*2-.5,cv2.BORDER_REPLICATE)-.40)/.2,0,1)
    r=np.random.default_rng(5); n=cv2.GaussianBlur(r.standard_normal((hh,w)).astype(np.float32),(0,0),1.2); n/=n.std(); s=n.copy(); W_=np.ones_like(n)
    for sens in(1,-1):
        px,py=xx.copy(),yy.copy()
        for i in range(30):
            a,b=cv2.remap(vx,px,py,L,borderMode=cv2.BORDER_REPLICATE),cv2.remap(vy,px,py,L,borderMode=cv2.BORDER_REPLICATE); px+=sens*a*1.5; py+=sens*b*1.5; q_=1-i/32; s+=q_*cv2.remap(n,px,py,L,borderMode=cv2.BORDER_REFLECT); W_+=q_
    s/=np.sqrt(W_); s/=s[m>.5].std(); D_=cv2.distanceTransform((m>.5).astype(np.uint8),cv2.DIST_L2,5); t=np.clip((sp*np.clip(.35+D_/42,0,1)-.10)/1.25,0,1); t=t*t*(3-2*t)
    A,B,C=np.array([66,46,22]),np.array([168,118,52]),np.array([240,222,168]); col=np.where(t[...,None]<.5,A+(B-A)*(t[...,None]*2),B+(C-B)*(t[...,None]*2-1)).astype(np.float32); col*=1+s[...,None]*(.045+.10*t[...,None])
    al=np.clip((D_-3)/5,0,1)*(.80+.18*np.clip(D_/30,0,1))
    # la coupe : un carré sans eau, sa tranche d'eau au fond, un filet clair au bord
    x0,x1=(centre[0]-taille[0]/2-ox)*E,(centre[0]+taille[0]/2-ox)*E; y0,y1=(centre[1]-taille[1]/2-oy)*E,(centre[1]+taille[1]/2-oy)*E
    P=lambda x,y,z_=0.:(lambda p_:(w/2+F*(x-d.cx)/p_,hh/2+F*(sg*(y-d.cy)-cg*z_)/p_))(d.DIST-cg*(y-d.cy)-sg*z_)
    coins=np.array([P(x0,y0),P(x1,y0),P(x1,y1),P(x0,y1)]); fen=np.zeros((hh,w),np.uint8); cv2.fillPoly(fen,[np.round(coins*16).astype(np.int32)],255,cv2.LINE_AA,4); fe=fen.astype(np.float32)/255
    im=im*(1-(al*(1-fe))[...,None])+col*(al*(1-fe))[...,None]
    tr=np.zeros((hh,w),np.float32); ha=np.zeros((hh,w),np.float32)
    for i in range(int(coins[0,0]),int(coins[1,0])+1):
        x=x0+(x1-x0)*(i-coins[0,0])/(coins[1,0]-coins[0,0]); a_,b_=int(np.clip(x/S,0,N-1)),int(np.clip(y0/S,0,N-1))
        if d.lit[b_,a_]<.6: continue
        v0,v1=P(x,y0)[1],P(x,y0,float(d.h[b_,a_]))[1]; j=np.arange(max(0,int(v0)),min(hh,int(v1)+2)); tr[j,i]=np.clip(j+1-v0,0,1)*np.clip(v1-j,0,1); ha[j,i]=np.clip((j-v0)/max(1,v1-v0),0,1)
    mu=np.array([196,150,78],np.float32)*(1-ha[...,None])+np.array([74,50,24],np.float32)*ha[...,None]; mu*=1+.05*n[...,None]; im=im*(1-(.90*tr)[...,None])+mu*(.90*tr)[...,None]
    li=np.zeros((hh,w),np.uint8); cv2.polylines(li,[np.round(coins*16).astype(np.int32)],True,255,2,cv2.LINE_AA,4); li=li.astype(np.float32)/255*np.clip((D_-2)/4,0,1); im=im*(1-.85*li[...,None])+np.array([252,244,222],np.float32)*(.85*li)[...,None]
    im=im+np.array([225,190,105],np.float32)*(.20*cv2.GaussianBlur(li,(0,0),7))[...,None]
    im=np.clip(im,0,255).astype(np.uint8)
    if f: cv2.imwrite(f,im,[cv2.IMWRITE_JPEG_QUALITY,q] if f.endswith('jpg') else []); print(f,im.shape,flush=True)
    return im
if __name__=='__main__': d.TMP=d.TMP+'fen-'; fenetre(sys.argv[1].rstrip('/')+'/','demande.png')
