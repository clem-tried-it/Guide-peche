# Assemble roadbook.html : un seul fichier, sans dépendance à charger (sauf la police)
import base64,re,os,sys
D=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,D+'../commun');sys.dont_write_bytecode=True;import assemblage;N=D+'leaflet/'
r=lambda f:open(f,encoding='utf-8').read(); b=lambda f:base64.b64encode(open(f,'rb').read()).decode()
css=re.sub(r'url\([^)]*\)','none',r(N+'leaflet.css')); js=re.sub(r'//# sourceMappingURL.*','',r(N+'leaflet.js'))
don=r(D+'donnees.json').replace('<','\\u003c')
P=dict(ICONE=b(D+'icone.jpg'),BANDE=b(D+'bande.jpg'),LEAFLETCSS=css,LEAFLET=js,STYLE=r(D+'style.css'),DONNEES=don,MOTEUR=r(D+'moteur.js'),TEXTES=r(D+'textes.js'),INTERFACE=r(D+'interface.js'),MENUCSS=assemblage.MENU_CSS,MENUJS=assemblage.MENU_JS,AIDE=assemblage.aide('roadbook'))
h=r(D+'gabarit.html')
for k,v in P.items(): assert '@@'+k+'@@' in h,k; h=h.replace('@@'+k+'@@',v)
assert '@@' not in re.sub(r'data:image[^"]+','',h) or print([h[m.start()-20:m.start()+30] for m in re.finditer('@@',h)][:5])
c=re.findall(r'<script>(.*?)</script>',h,re.S); assert len(c)==3 and not any(re.search(r'<script|</head|<head',x,re.I) for x in c),[len(x) for x in c]   # htmlpreview réécrit ces balises
open(D+'../../roadbook.html','w',encoding='utf-8').write(h); print(len(h.encode()),'octets')
