import numpy as np, cv2, fond, json
N=2048; cx,cy=185676,118980
z,s,c=fond.fenetre(cx,cy,N); print('coin',c,'attendu',cx-512,cy+512)
m1=np.load('mns1.npy'); m8=np.load('mns8.npy'); f=lambda a: np.where(np.isfinite(a),a,np.nanmedian(a)).astype(np.float32); m1,m8=f(m1),f(m8)
# MNS à 1 m remis sur les mailles de 50 cm (coin exact)
X=(c[0]+(np.arange(N)+.5)*.5-(cx-512))/1-.5; Y=((cy+512)-(c[1]-(np.arange(N)+.5)*.5))/1-.5; gx,gy=np.meshgrid(X.astype(np.float32),Y.astype(np.float32)); t=cv2.remap(m1,gx,gy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
eau=s>.7; WL=float(np.median(t[eau])); print('niveau de l eau',WL,np.percentile(t[eau],[5,25,75,95]),'fond',np.nanpercentile(z,[0,5,50,95,100]))
# prolonger le fond jusqu'au bord lissé
v=np.isfinite(z).astype(np.float32); h=np.nan_to_num(z)
for _ in range(5): w=cv2.blur(v,(3,3)); b=cv2.blur(h*v,(3,3))/np.maximum(w,1e-6); n=(v==0)&(w>1e-3); h=np.where(n,b,h).astype(np.float32); v=np.where(n,1,v).astype(np.float32)
med=float(np.nanmedian(z)); dedans=(s>0)&(v>0); terre=np.maximum(t,WL+.15); terre=np.where(s>-.79,np.minimum(terre,WL+.9),terre); e2=cv2.dilate((s>-.79).astype(np.uint8),np.ones((5,5)))>0; terre=np.where(e2&(s<=-.79),np.minimum(terre,WL+3.),terre); H=np.where(dedans,h,terre).astype(np.float32); print('mediane',med,'part eau',dedans.mean())
x8=cv2.resize(m8,(N,N),interpolation=cv2.INTER_CUBIC); m2=f(np.load('mns2.npy')); i0,j0=int((184900-1024-(185300-2048))/2),int(((119300+2048)-(119500+1024))/2); x8[j0:j0+1024,i0:i0+1024]=m2; print('raccord',i0,j0)

b=np.clip(1-np.abs(s)/.75,0,1); H=(H*(1-b)+cv2.GaussianBlur(H,(0,0),1.6)*b).astype(np.float32); H.tofile('h0.bin'); x8.astype(np.float32).tofile('h1.bin'); np.clip((s+.8)/1.6*255,0,255).astype(np.uint8).tofile('s.bin'); json.dump(dict(WL=WL,med=med,coin=[c[0]-cx,c[1]-cy],mid=[185300-cx,119300-cy]),open('meta.json','w'))
g=np.hypot(*np.gradient(cv2.GaussianBlur(H,(0,0),1))); Image=__import__('PIL.Image',fromlist=['x']); q=np.clip((H-70)/130*255,0,255).astype(np.uint8); hs=np.clip(128+ (np.gradient(H)[0]+np.gradient(H)[1])*90,0,255).astype(np.uint8); Image.fromarray(np.hstack([q[::2,::2],hs[::2,::2]])).save('v.png')
