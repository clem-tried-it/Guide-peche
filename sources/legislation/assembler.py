# Assemble legislation.html : un seul fichier. Les dates et le soleil viennent du moteur du Roadbook : une seule règle de saison pour toutes les pages.
import base64,re,os,sys
D=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,D+'../commun'); sys.dont_write_bytecode=True; import assemblage
r=lambda f:open(f,encoding='utf-8').read(); b=lambda f:base64.b64encode(open(f,'rb').read()).decode()
m=r(D+'../roadbook/moteur.js'); m=m[:m.index('/* --- Données --- */')]      # dates, soleil, saisons
h=r(D+'gabarit.html')
for k,v in dict(ICONE=b(D+'icone.jpg'),BANDE=b(D+'bande.jpg'),COMMUN=r(D+'../commun/page.css'),STYLE=r(D+'style.css'),MOTEUR=m,CONTENU=r(D+'contenu.js'),PAGE=r(D+'page.js'),MENUCSS=assemblage.MENU_CSS,MENUJS=assemblage.MENU_JS,AIDE=assemblage.aide('loi')).items(): assert '@@'+k+'@@' in h,k; h=h.replace('@@'+k+'@@',v)
c=re.findall(r'<script>(.*?)</script>',h,re.S); assert len(c)==1 and not re.search(r'<script|</head|<head',c[0],re.I)   # htmlpreview réécrit ces balises
assert not re.search('[←→↑↓↗↘➜]',h),'flèche'
open(D+'../../legislation.html','w',encoding='utf-8').write(h); print(len(h.encode()),'octets')
