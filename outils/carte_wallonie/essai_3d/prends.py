import json,requests,time,sys,io,numpy as np,os
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
CX,CY=185722.95,118851.82; G="https://geoservices.wallonie.be/arcgis/rest/services/"
def req(u,d):
    for k in range(5):
        try:
            q=requests.post(u,data=d,timeout=120)
            if 'image' in q.headers.get('content-type',''): return Image.open(io.BytesIO(q.content))
            print(q.status_code,q.text[:200])
        except Exception as e: print(e)
        time.sleep(2+3*k)
    raise SystemExit('échec')
def haut(svc,box,px,lo,pas,n):
    br=[{"classMaxValue":round(lo+pas*(k+1),3),"label":"","description":"","symbol":{"type":"esriSFS","style":"esriSFSSolid","color":[k>>8,k&255,200,255]}} for k in range(n)]
    dl=[{"id":0,"source":{"type":"mapLayer","mapLayerId":0},"drawingInfo":{"renderer":{"type":"classBreaks","field":"Value","minValue":lo,"classBreakInfos":br}}}]
    a=np.asarray(req(G+f"RELIEF/{svc}/MapServer/export",dict(bbox=",".join(map(str,box)),bboxSR=31370,imageSR=31370,size=f"{px},{px}",format="png32",transparent="true",f="image",dynamicLayers=json.dumps(dl))).convert('RGBA')).astype(int)
    z=lo+pas*(a[...,0]*256+a[...,1]+.5); z[(a[...,2]!=200)|(a[...,3]<255)]=np.nan; return z.astype(np.float32)
def mosaic(f,cx,cy,mpp,N,T=512):
    out=None; J=[(i,j) for j in range(0,N,T) for i in range(0,N,T)]; H=N*mpp/2
    def u(ij): i,j=ij; x0,y1=cx-H+i*mpp,cy+H-j*mpp; return f((x0,y1-T*mpp,x0+T*mpp,y1),T)
    with ThreadPoolExecutor(2) as ex: R=list(ex.map(u,J))
    out=np.zeros((N,N)+R[0].shape[2:],R[0].dtype)
    for (i,j),r in zip(J,R): out[j:j+T,i:i+T]=r
    return out
def photo(svc): return lambda b,T: np.asarray(req(G+f"IMAGERIE/{svc}/MapServer/export",dict(bbox=",".join(map(str,b)),bboxSR=31370,imageSR=31370,size=f"{T},{T}",format="jpg",f="image")).convert('RGB'))
if __name__=='__main__':
    t=time.time(); z=haut("WALLONIE_MNS_2021_2022",(CX-64,CY-64,CX+64,CY+64),256,75,.1,2400); print(z.shape,np.nanmin(z),np.nanmax(z),np.isnan(z).mean(),round(time.time()-t,1),'s')
    P=[[CX-64+(i+.5)*.5,CY+64-(j+.5)*.5] for i,j in ((10,10),(128,128),(200,40),(30,220),(250,250))]
    q=requests.post(G+"RELIEF/WALLONIE_MNS_2021_2022/MapServer/identify",data=dict(geometry=json.dumps({"points":P,"spatialReference":{"wkid":31370}}),geometryType="esriGeometryMultipoint",sr=31370,layers="all",tolerance=0,mapExtent=f"{CX-5},{CY-5},{CX+5},{CY+5}",imageDisplay="100,100,96",returnGeometry="false",f="json"),timeout=60).json()
    print([r['attributes']['Stretch.Pixel Value'] for r in q['results']],[float(z[j,i]) for i,j in ((10,10),(128,128),(200,40),(30,220),(250,250))])
