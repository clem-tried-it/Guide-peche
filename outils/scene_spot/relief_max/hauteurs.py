import prends as p, numpy as np, json, requests, time, sys
from concurrent.futures import ThreadPoolExecutor
def lire(cx,cy,mpp,N,f,svc="WALLONIE_MNS_2021_2022",lot=4000):
    H=N*mpp/2; I=np.arange(N*N); X=cx-H+(I%N+.5)*mpp; Y=cy+H-(I//N+.5)*mpp; t=time.time(); fait=[0]
    def u(a):
        P=np.round(np.c_[X[a:a+lot],Y[a:a+lot]],2).tolist()
        for k in range(6):
            try:
                q=requests.post(p.G+f"RELIEF/{svc}/MapServer/identify",data=dict(geometry=json.dumps({"points":P,"spatialReference":{"wkid":31370}}),geometryType="esriGeometryMultipoint",sr=31370,layers="all",tolerance=0,mapExtent=f"{cx-5},{cy-5},{cx+5},{cy+5}",imageDisplay="100,100,96",returnGeometry="false",f="json"),timeout=120).json()["results"]
                if len(q)==len(P):
                    fait[0]+=1
                    if fait[0]%20==0: print(f,fait[0]*lot,N*N,round(time.time()-t),flush=True)
                    return [float(r["attributes"]["Stretch.Pixel Value"]) if r["attributes"]["Stretch.Pixel Value"] not in ("NoData","") else np.nan for r in q]
                print(len(q),len(P),flush=True)
            except Exception as e: print(repr(e)[:120],flush=True)
            time.sleep(2+3*k)
        return [np.nan]*len(P)
    with ThreadPoolExecutor(3) as ex: R=list(ex.map(u,range(0,N*N,lot)))
    z=np.concatenate(R).reshape(N,N).astype(np.float32); np.save(f,z); print(f,np.isnan(z).mean(),np.nanmin(z),np.nanmax(z),round(time.time()-t),'s',flush=True)
if __name__=="__main__": lire(184900,119500,2,1024,"mns2.npy")
