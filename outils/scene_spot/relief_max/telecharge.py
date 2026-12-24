import hauteurs as h, prends as p, json, time
from PIL import Image
CX,CY=185661.244,127939.211
t=time.time()
for f,mpp,N,q in (("don/ph025.jpg",.25,4096,93),("don/ph2.jpg",2,2048,93)):
    Image.fromarray(p.mosaic(p.photo("ORTHO_2023_ETE"),CX,CY,mpp,N)).save(f,quality=q); print(f,round(time.time()-t),flush=True)
h.lire(CX,CY,2,2048,"don/mns2.npy"); h.lire(CX,CY,.5,2048,"don/mns05.npy")
print("FINI",flush=True)
