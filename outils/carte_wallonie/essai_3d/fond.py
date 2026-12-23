import numpy as np, json
C="/home/claude/travail/biefs/carte/cache"; X0,Y0=46079.243730912975-8151,225572.0
_Z=np.load(C+"/z05.npy",mmap_mode="r"); _K={tuple(k):n for n,k in enumerate(json.load(open(C+"/z05.json"))["paves"])}
_S=np.load(C+"/bords.npy",mmap_mode="r"); _KS={tuple(k):n for n,k in enumerate(json.load(open(C+"/bords.json")))}
def fenetre(cx,cy,N):
    """N x N mailles de 50 cm centrées sur (cx, cy) : hauteur, distance signée au bord (m), et coin haut gauche exact."""
    u0,v0=int(round((cx-X0)*2))-N//2,int(round((Y0-cy)*2))-N//2; z=np.full((N,N),np.nan,np.float32); s=np.full((N,N),-.8,np.float32)
    for j in range(v0>>7,(v0+N-1>>7)+1):
        for i in range(u0>>7,(u0+N-1>>7)+1):
            a,b=max(u0,i*128),min(u0+N,(i+1)*128); c,d=max(v0,j*128),min(v0+N,(j+1)*128); D=np.s_[c-v0:d-v0,a-u0:b-u0]; O=np.s_[c-j*128:d-j*128,a-i*128:b-i*128]
            if (i,j) in _K: z[D]=_Z[_K[i,j]][O]
            if (i,j) in _KS: s[D]=_S[_KS[i,j]][O]/80.
    return z,s,(X0+u0/2,Y0-v0/2)
