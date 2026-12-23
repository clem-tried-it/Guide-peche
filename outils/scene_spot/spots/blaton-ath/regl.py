"""Couche « Réglementation » du cadre, sans shapely (absent de la machine) : mêmes sources et même format que
depot/outils/couches/reglementation.py (service SPW LEGIS_PECHE, emprise PICC des ponts), dessin par PIL."""
import json, math, os, time, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw
S="https://geoservices.wallonie.be/arcgis/rest/services/EAU/LEGIS_PECHE/MapServer"
CARTE="https://portalarcgis.spw.wallonie.be/portail/apps/webappviewer/index.html?id=49f3afa6301b4457a3c6d4e7c3f6e808"
R='/home/claude/travail/rik/'; m=json.load(open(R+'cache/meta.json')); g=m['grid']; W,H,cx,cz=m['w'],m['h'],m['cellX'],m['cellZ']
W2,H2=math.ceil(W/4),math.ceil(H/4); x0,y0=g['x0'],g['y0']; b=(x0,y0-H*cz,x0+W*cx,y0)
def lire(c,marge):
    q={"geometry":",".join("%.1f"%v for v in (b[0]-marge,b[1]-marge,b[2]+marge,b[3]+marge)),"geometryType":"esriGeometryEnvelope","inSR":31370,"spatialRel":"esriSpatialRelIntersects","where":"1=1","outFields":"*","returnGeometry":"true","outSR":31370,"f":"json"}
    d=json.load(urllib.request.urlopen(S+"/%d/query?"%c+urllib.parse.urlencode(q),timeout=90)); assert 'error' not in d,d; return d['features']
f0=R+'couches/regl_brut.json'
if not os.path.isfile(f0): os.makedirs(R+'couches/regl',exist_ok=True); json.dump({'jour':lire(0,3000),'nuit':lire(1,3000),'date':time.strftime('%Y-%m-%d')},open(f0,'w'))
d=json.load(open(f0)); bed=np.array(Image.open(R+'site/bed.png'))[...,2]>127
eau2=np.array([[bed[4*j:4*j+4,4*i:4*i+4].any() for i in range(W2)] for j in range(H2)])
def raster(anneaux):                                    # règle pair-impair : les trous restent des trous
    a=np.zeros((H,W),bool)
    for r in anneaux:
        im=Image.new('L',(W,H),0); ImageDraw.Draw(im).polygon([((x-x0)/cx,(y0-y)/cz) for x,y in r],fill=1); a^=np.array(im)>0
    return np.array([[a[4*j:4*j+4,4*i:4*i+4].any() for i in range(W2)] for j in range(H2)])
img=np.zeros((H2,W2,3),np.uint8); zones=[]; regles=set(); proches=[]
nuit={f['attributes'].get('ID_CARTO'):f['attributes'] for f in d['nuit']}
for f in d['jour']:
    a=f['attributes']; an=f.get('geometry',{}).get('rings',[]); xs=[p[0] for r in an for p in r]; ys=[p[1] for r in an for p in r]
    pj=a.get('PECH_JOUR') or ''; dans=xs and max(xs)>b[0] and min(xs)<b[2] and max(ys)>b[1] and min(ys)<b[3]
    if pj.lower().startswith('interdite'):
        q=raster(an)&eau2 if dans else np.zeros((H2,W2),bool)
        if q.any(): k=len(zones)+1; zones.append({'id':k,'type':'officielle','riviere':a.get('NOM'),'lieu':a.get('NOM_VH') or '','raison':a.get('DESC_INT')}); img[q]=(255,1,k)
        else: proches.append((round(math.hypot(np.mean(xs)-(b[0]+b[2])/2,np.mean(ys)-(b[1]+b[3])/2)),a.get('NOM'),a.get('NOM_VH'),a.get('DESC_INT')))
    elif dans and (raster(an)&eau2).any(): regles.add((a.get('NOM'),pj,a.get('ZONE_EAUX'),str(a.get('PRELEVEMENT')),nuit.get(a.get('ID_CARTO'),{}).get('PE_NUIT')))
for f in json.load(open(R+'couches/donnees/ponts.geojson'))['features']:
    p=f['properties']; G=f['geometry']; polys=G['coordinates'] if G['type']=='MultiPolygon' else [G['coordinates']]
    q=np.zeros((H2,W2),bool)
    for po in polys: q|=raster(po)
    q&=eau2; q&=img[...,0]==0
    if q.any(): k=len(zones)+1; zones.append({'id':k,'type':'passerelle' if p.get('NATUR_CODE')=='PAS' else 'pont','nom':p.get('nom') or '','i':p.get('i'),'j':p.get('j'),'pixels':int(q.sum())}); img[q]=(255,3 if p.get('NATUR_CODE')=='PAS' else 2,k)
Image.fromarray(img).save(R+'couches/regl/reglementation.png')
json.dump({"png":"reglementation.png","existe":bool(zones),"mot":{"fr":"officiel","en":"official"},"zones":zones,"source":{"fr":"SPW, Cartographie de la législation sur la pêche dans les voies hydrauliques wallonnes ; ponts et passerelles : PICC (SPW, CC BY 4.0).","en":"SPW, map of fishing legislation on Walloon waterways; bridges and footbridges: PICC (SPW, CC BY 4.0)."},"carte":CARTE,"date_lecture":d['date']},open(R+'couches/regl/reglementation.json','w'),ensure_ascii=False,indent=1)
print('zones',zones); print('règles',regles); print('interdites proches',sorted(proches)[:6])
