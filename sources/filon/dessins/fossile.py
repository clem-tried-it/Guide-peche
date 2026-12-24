"""Le grand sandre au fond de la rivière vidée : l'image du Filon, sur sa couverture, dans la page d'accueil et en icône.
Emploi, depuis ce dossier : python3 fossile.py  -> bande.png (téléphone, 1290 x 620), large.png (ordinateur, 1290 x 813), couverture.png (1500 x 1390).
L'icône est la tête, découpée dans bande.png. Os, bassin et bras de rivière se règlent en unités du squelette : 370 de la queue au museau, la colonne vers y = 0."""
import sys,numpy as np,cv2
import dessins as d
from dessins import lisse,rond
from scipy.interpolate import splprep,splev
def trait(P,n=40):
    P=np.array(P,float)
    if len(P)<3: return np.linspace(P[0],P[1],12)
    t,_=splprep(P.T,s=0,k=min(3,len(P)-1)); return np.stack(splev(np.linspace(0,1,n),t),1)
class Os:
    """Un squelette posé dans l'image : traits (os longs), plaques (os plats), trous."""
    def __init__(s,X0,Y0,e,ang=0.,g=5): s.X0,s.Y0,s.e,s.c,s.s=X0,Y0,e,np.cos(ang),np.sin(ang); s.T=[]; s.P=[]; s.H=[]; s.r=np.random.default_rng(g)
    def p(s,x,y): x,y=x*s.e,y*s.e; return (s.X0+x*s.c-y*s.s,s.Y0+x*s.s+y*s.c)
    def os(s,P,e0,e1,h): s.T.append(([s.p(*q) for q in P],e0*s.e,e1*s.e,h))
    def plaque(s,P,h,r,doux=True): Q=[s.p(*q) for q in P]; s.P.append((lisse(Q,400) if doux else np.array(Q),h,r*s.e))
    def trou(s,x,y,r): s.H.append(rond(*s.p(x,y),r*s.e))
def sandre_os(X0,Y0,e,ang=0.,n=38):
    o=Os(X0,Y0,e,ang); r=o.r; j=lambda a:r.normal(0,a); u=np.linspace(0,1,400); ax=np.stack([58+u*220,2.5-5.5*np.sin(np.pi*u*.95)+1.2*np.sin(2*np.pi*u)],1)
    at=lambda t:(np.interp(t,u,ax[:,0]),np.interp(t,u,ax[:,1])); haut=lambda t:np.interp(t,[0,.12,.35,.6,.8,1],[7,8.5,16,25,28,26]); bas=lambda t:np.interp(t,[0,.12,.35,.6,.8,1],[7,8.5,17,27,31,28]); pen=lambda t:np.interp(t,[0,1],[1.25,.62])
    for i in range(n):
        t=(i+.5)/n; x,y=at(t); w=.41/n; x1,y1=at(max(0,t-w)); x2,y2=at(min(1,t+w)); E=np.interp(t,[0,.3,1],[1.9,2.8,3.5]); o.os([(x,y),(x1,y1)],E*.62,E,12); o.os([(x,y),(x2,y2)],E*.62,E,12)      # vertèbres en sablier
        a=pen(t)*(1+j(.03)); H=haut(t)*(1+j(.03)); o.os([(x,y-2.4),(x-H*a*.42,y-H*.52),(x-H*a,y-H)],1.0,.5,8)
        if t<.52: B=bas(t)*(1+j(.03)); o.os([(x,y+2.4),(x-B*a*.42,y+B*.52),(x-B*a,y+B)],1.0,.5,8)
        elif t<.95: B=bas(t)*(1+j(.03))*np.interp(t,[.52,.62,.95],[.92,1.06,.90]); o.os([(x,y+2.4),(x-B*.10,y+B*.38),(x-B*.36,y+B*.76),(x-B*.78,y+B)],1.3,.6,10)
    def nage(t0,t1,m,L,sg,k,e0,h,f,b):
        for i in range(m):
            q=i/(m-1); t=t0+(t1-t0)*q; x,y=at(t); B=b(t); x-=B*pen(t)*.9; y+=sg*B; l=L*f(q)*(1+j(.03)); o.os([(x,y),(x-l*k*.46,y+sg*l*.52),(x-l*k*(1+j(.04)),y+sg*l)],e0,.42,h)
    nage(.985,.665,13,29,-1,.55,1.0,9,lambda q:np.interp(q,[0,.12,.3,1],[.62,.95,1.,.30]),haut); nage(.60,.25,20,22,-1,.80,.75,8,lambda q:np.interp(q,[0,.12,1],[.72,1.,.42]),haut); nage(.40,.22,11,20,1,.80,.8,8,lambda q:np.interp(q,[0,.2,1],[.70,1.,.45]),bas)
    x0,y0=at(0); o.plaque([(x0+4,y0-2.4),(x0+4,y0+2.4),(x0-5,y0+7.6),(x0-7.5,y0+7),(x0-6,y0),(x0-7.5,y0-7),(x0-5,y0-7.6)],10,2.2)
    for i in range(18):
        q=i/17*2-1; a=q*.80; l=np.interp(abs(q),[0,.35,.85,1],[31,40,57,53]); bx,by=x0-7,y0+q*7; o.os([(bx+1,by),(bx-l*.3*np.cos(a*.8),by+l*.3*np.sin(a*.8)),(bx-l*.65*np.cos(a*.94),by+l*.65*np.sin(a*.94)),(bx-l*np.cos(a),by+l*np.sin(a))],1.25,.45,8)
    for i in range(7): q=i/6; o.os([(262-q*5,33),(256-q*9,45-q*2),(247-q*13,56-q*7)],1.0,.42,8)
    # ceinture et pectorale
    for i in range(9): q=i/8; o.os([(272,15+q*5),(257,17+q*8),(241,17+q*15)],.9,.4,12)
    o.os([(284,-15),(276,-2),(273,14),(277,29),(290,41)],2.4,1.6,11)
    # crâne : toit, joue, préopercule, opercule strié, mâchoires
    o.plaque([(281,-23),(291,-27),(307,-24),(325,-17),(343,-8),(357,0),(366,7),(364,10),(352,8.5),(345,4),(340,-5),(330,-8),(321,-4),(317,5),(306,8),(295,3),(286,-7)],14,4.2)
    o.plaque([(317,6),(323,10.5),(333,12),(345,10),(341,13.5),(326,17),(315,23),(307,30),(300,27),(301,15),(307,9)],10,2.6)
    o.plaque([(293,-3),(292,10),(294,21),(283,22),(268,16),(260,9),(269,4),(281,-3)],11,2.6); o.plaque([(294.5,23),(298,31),(288,37),(274,31),(265,19),(280,25)],10,2.4)
    for a in(-.10,.12,.34,.56,.78): o.os([(291,1),(291-13*np.cos(a),1+13*np.sin(a)+2),(291-23*np.cos(a),1+23*np.sin(a)+2)],.7,.45,12.6)
    o.os([(298,-3),(296,13),(301,27),(315,31)],2.1,1.4,13); o.os([(366,9.5),(351,11.6),(335,14.4),(321,21)],1.5,2.5,13)
    o.plaque([(364,17.4),(353,16.2),(337,18.8),(323,24),(311,30),(305,35),(312,37.5),(327,35),(345,29.5),(359,23)],12,2.8)
    an=np.linspace(0,2*np.pi,26); o.os([(332+8.6*np.cos(a),1.5+8.0*np.sin(a)) for a in an],1.35,1.35,13.5); o.trou(332,1.5,7.0); o.trou(352,3.6,1.3)
    for x,h,b,sg in[(363,6.4,11,1),(357.5,3.6,11.4,1),(352,3.0,12,1),(346.5,3.2,12.8,1),(341,2.8,13.8,1),(335.5,2.8,15,1),(361,-6.0,17,1),(355.5,-3.0,16.6,1),(350,-3.0,17,1),(344.5,-2.8,17.8,1),(339,-2.6,18.8,1)]: o.plaque([(x-1.5,b),(x,b+h),(x+1.5,b)],12,1.0,False)
    for i in range(5): q=i/4; o.os([(306-q*4,37.5),(298-q*8,43-q*1.5),(286-q*10,45-q*5)],.8,.45,7)
    return o
def fouille(w,hh,k,contour,T,plaques,trous,centre,f,brume=.45,prof=52.,q=84,xs=1.):
    d.BRUME=brume; d.cx,d.cy=centre; F=(w/2)/np.tan(np.radians(d.FOV)/2); g=np.radians(d.pitch); M=300; N=d.N; S=d.S; br=d.br; Z=3
    yy,xx=np.mgrid[0:N,0:N].astype(np.float32)*S+S/2; pr=d.DIST-np.cos(g)*(yy-d.cy); U=w/2+F*(xx-d.cx)/pr; V=hh/2+F*np.sin(g)*(yy-d.cy)/pr
    m=np.zeros((hh+2*M,w+2*M),np.uint8); cv2.fillPoly(m,[np.round((contour*k+M)*16).astype(np.int32)],255,cv2.LINE_AA,4)
    pj=lambda a,o=M,z=1.:cv2.remap(a.astype(np.float32),((U+o)*z).astype(np.float32),((V+o)*z).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    b=(m>127).astype(np.uint8); do=pj(cv2.distanceTransform(1-b,cv2.DIST_L2,5)); di=pj(cv2.distanceTransform(b,cv2.DIST_L2,5)); e=pr/F; wob=br(18)*3.2+br(7)*1.5
    dd=(do-di)*e+wob; d.lit=(1-np.clip(dd/7,0,1)).astype(np.float32); fond=np.clip(-dd/34,0,1); d.dep=(prof*np.clip(.62+.38*fond,0,1)).astype(np.float32)
    # les os, en relief : profil bombé, calculés au triple
    H=np.zeros((hh*Z,w*Z),np.float32); R=lambda P:np.round(np.array(P,float)*k*Z*16).astype(np.int32)
    for P,e0,e1,h_ in T:
        C=trait(P); x0,y0=np.floor(C.min(0)*k*Z-30).astype(int); x1,y1=np.ceil(C.max(0)*k*Z+30).astype(int); x0,y0=max(0,x0),max(0,y0)
        if min(hh*Z,y1)-y0<4 or min(w*Z,x1)-x0<4: continue
        c=np.zeros((min(hh*Z,y1)-y0,min(w*Z,x1)-x0),np.uint8)
        for (x,y),t in zip(C,np.linspace(0,1,len(C))): cv2.circle(c,(int(round((x*k*Z-x0)*16)),int(round((y*k*Z-y0)*16))),int(round((e0+(e1-e0)*t)*k*Z*16)),255,-1,cv2.LINE_AA,4)
        D=cv2.distanceTransform((c>127).astype(np.uint8),cv2.DIST_L2,5); r_=max(e0,e1)*k*Z; z=np.sqrt(np.clip(1-(1-np.clip(D/r_,0,1))**2,0,1))*h_; H[y0:y0+c.shape[0],x0:x0+c.shape[1]]=np.maximum(H[y0:y0+c.shape[0],x0:x0+c.shape[1]],z)
    for P,h_,r_ in plaques:
        c=np.zeros(H.shape,np.uint8); cv2.fillPoly(c,[R(P)],255,cv2.LINE_AA,4); D=cv2.distanceTransform((c>127).astype(np.uint8),cv2.DIST_L2,5); z=np.sqrt(np.clip(1-(1-np.clip(D/(r_*k*Z),0,1))**2,0,1))*h_; H=np.maximum(H,z)
    for P in trous: c=np.zeros(H.shape,np.uint8); cv2.fillPoly(c,[R(P)],255,cv2.LINE_AA,4); H*=1-cv2.GaussianBlur(c,(0,0),1.5).astype(np.float32)/255
    H1=cv2.resize(H,(w,hh),interpolation=cv2.INTER_AREA); B=pj(H1,0); arb=np.clip((.34-d.Lum)*3,0,1)*5*(br(1.2)*.5+.5)
    d.h=((arb+br(60)*3)*(1-d.lit)+(-d.dep+B*xs+br(2)*.35+br(5)*.7+br(14)*1.6)*d.lit).astype(np.float32); d.h.tofile(d.TMP+'x.f32'); im=d.rendre(w,hh,d.FOV,d.DIST,f).astype(np.float32)
    a=np.clip(cv2.GaussianBlur(H1,(0,0),.7)/5,0,1)[...,None]; mm=cv2.GaussianBlur(m[M:-M,M:-M].astype(np.float32)/255,(0,0),6)[...,None]; im=im*(1-mm*(1-a)*.26); im=im*(1-a)+np.clip(im*np.array([1.10,1.09,1.06],np.float32)+6,0,255)*a
    return d.garder(np.clip(im,0,255).astype(np.uint8),f)
def bassin(o):
    g=[(-420,14),(-360,2),(-300,16),(-240,6),(-180,-10),(-130,4),(-92,4)]; dr=[(436,4),(478,-8),(530,6),(590,-6),(650,8),(720,0)]; L=9.5
    B=[(x,y-L) for x,y in g]+[(-60,-10),(-34,-20),(-12,-44),(22,-60),(70,-54),(124,-63),(190,-69),(250,-68),(302,-54),(346,-30),(384,-11),(412,-6)]+[(x,y-L) for x,y in dr]
    C=[(x,y+L) for x,y in dr][::-1]+[(412,13),(388,17),(363,36),(322,54),(276,61),(218,67),(156,57),(98,57),(44,51),(4,60),(-20,44),(-36,24),(-60,12)]+[(x,y+L) for x,y in g][::-1]
    return lisse([o.p(*q) for q in B+C],3000)
def eau_bras(im,o,contour,k,berge=2.6,a0=-46,a1=-26,b0=392,b1=412):
    """De l'eau dans les deux bras étroits, avant et après la fosse."""
    hh,w=im.shape[:2]; m=np.zeros((hh+400,w+400),np.uint8); cv2.fillPoly(m,[np.round((contour*k+200)*16).astype(np.int32)],255,cv2.LINE_AA,4); D=cv2.GaussianBlur(cv2.distanceTransform((m>127).astype(np.uint8),cv2.DIST_L2,5),(0,0),1.5)[200:-200,200:-200]
    yy,xx=np.mgrid[0:hh,0:w]/k; x,y=xx-o.X0,yy-o.Y0; u=(x*o.c+y*o.s)/o.e; r=np.random.default_rng(3); n=cv2.GaussianBlur(r.standard_normal((hh,w)).astype(np.float32),(0,0),8)*8; g_=lambda a,b,v:np.clip((v-a)/(b-a),0,1)
    sec=np.maximum(1-g_(a0,a1,u+n*2.5),g_(b0,b1,u+n*2.5)); a=(np.clip((D-berge*k-1.6*n)/2.2,0,1)*np.clip(sec*1.6,0,1)).astype(np.float32); g=np.array([238,214,120],np.float32); im=im.astype(np.float32); lu=im.mean(2,keepdims=True)/150
    im=im*(1-a[...,None])+g*np.clip(.88+.08*lu,.7,1.05)*a[...,None]
    for sg,am in((9,.55),(26,.42)): im=im+np.array([225,190,105],np.float32)*(am*cv2.GaussianBlur(a,(0,0),sg)*(1-a))[...,None]
    return np.clip(im,0,255).astype(np.uint8)
def image(f,w,hh,k,X0,Y0,e,ang=0.,centre=(1750,2150),brume=.45,prof=52.,q=84,eau=True,**z):
    o=sandre_os(X0,Y0,e,ang); c=bassin(o); im=fouille(w,hh,k,c,o.T,o.P,o.H,centre,None,brume,prof,xs=e/.86)
    if eau: im=eau_bras(im,o,c,k,**z)
    return d.garder(im,f)
if __name__=='__main__':
    d.TMP=d.TMP+'os-'
    image('bande.png',1290,620,3,62,65,.85); image('large.png',1290,813,3,86,62,.72,centre=(1750,2100)); image('couverture.png',1500,1390,3,158,300,.88,-np.radians(56),centre=(1900,2050),brume=.62)
    a=cv2.imread('bande.png')[88:352,868:1132]; a=np.clip((cv2.resize(a,(192,192),interpolation=cv2.INTER_AREA).astype(np.float32)-128)*1.18+122,0,255).astype(np.uint8); cv2.imwrite('icone.jpg',a,[cv2.IMWRITE_JPEG_QUALITY,86])
