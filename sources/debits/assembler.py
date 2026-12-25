# Assemble debits.html : un seul fichier
import base64,re,os,sys
D=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,D+'../commun'); sys.dont_write_bytecode=True; import assemblage
s=open(D+'accueil-calculs.html').read(); g=open(D+'gabarit.html').read()
# l'habillage du widget, en dernier pour l'emporter ; le relief vient de sources/widget (Copernicus, tracés OpenStreetMap)
i=g.index('</style>\n</head>'); g=g[:i]+open(D+'widget.css').read()+g[i:]
g=g.replace('Débits et photos aériennes : Service public','Débits : Service public').replace('Flows and aerial photos: Service public','Flows: Service public').replace('Relief\\u00a0×\\u00a013 : Copernicus.','Relief\\u00a0×\\u00a09 : Copernicus. Tracés : © OpenStreetMap.').replace('Relief\\u00a0×\\u00a013: Copernicus.','Relief\\u00a0×\\u00a09: Copernicus. River lines: © OpenStreetMap.')
def entre(a,b): i=s.index(a); return s[i:s.index(b,i)]
# icônes du widget : Phosphor Icons (licence MIT)
ph=lambda f:re.search(r'<path d="([^"]+)"',open(D+'icones/'+f.split('/')[1]+'.svg').read())[1]
ICONES={"droite":"bold/arrow-right-bold","hausse":"bold/arrow-up-right-bold","baisse":"bold/arrow-down-right-bold","cible":"bold/target-bold","ressenti":"regular/thermometer-simple","vent":"regular/wind","pression":"regular/gauge","pluie":"regular/cloud-rain","soleil":"regular/sun-horizon","encore":"regular/arrow-clockwise"}
sym="".join(f'<symbol id="i-{k}"><path d="{ph(v)}"/></symbol>' for k,v in ICONES.items())
outils=entre('const nb=(v,d=0)','/* Rivières :').strip()
# icônes recopiées dans la page (pas de <use> : fiable même quand la page est servie avec une balise <base>)
i=outils.index('const ic='); j=outils.index('return s};',i)+len('return s};')
outils=outils[:i]+'const ic=(n,lab)=>{const s=document.createElementNS("http://www.w3.org/2000/svg","svg");s.setAttribute("class","ic");s.setAttribute("viewBox","0 0 256 256");if(lab){s.setAttribute("role","img");s.setAttribute("aria-label",lab)}else s.setAttribute("aria-hidden","true");for(const c of $("i-"+n).children)s.append(c.cloneNode(true));return s};'+outils[j:]
regles=entre('const RIV=[','const D=window.RIVIERES').strip(); verd=entre('const CHAUD={','/* La courbe :').strip(); trait=entre('/* La courbe :','function pouls()').strip()
# la courbe du widget : même échelle, trait et point à la même proportion
def r(a,b):
    global trait
    assert trait.count(a)==1,(trait.count(a),a); trait=trait.replace(a,b)
r('b=hi+m*.5','b=hi+m'); r('"stop-opacity":.26','"stop-opacity":.3'); r('"stroke-width":2.5','"stroke-width":3'); r('r:9,fill:L','r:10,fill:L'); r('r:5,fill:L}','r:5.5,fill:L}'); r('r:4.5,','r:5,')
r('stroke:"var(--d)","stroke-width":1.5,"stroke-dasharray":"6 4",opacity:.75','stroke:"#fff","stroke-width":1.25,"stroke-dasharray":"4 4",opacity:.7'); r('"stop-opacity":.3','"stop-opacity":.12')
calc='''const TS={"301632010":0,"363665010":1,"299988010":2};
function calculer(d){const S=[[],[],[]];for(const s of Array.isArray(d)?d:[])if(TS[s.ts_id]!=null)S[TS[s.ts_id]]=(s.data||[]).filter(p=>p[1]!=null).map(p=>({t:Date.parse(p[0]),v:+p[1]})).filter(p=>p.t>0&&isFinite(p.v)).sort((a,b)=>a.t-b.t);
 '''+entre('const riv=S.map(','\nconst CHAUD').strip()
calc=calc.replace('if(ok.length){const m=new Map()','if(!ok.length)return null;const m=new Map()').replace('R={riv,ser','return{riv,ser')
assert calc.rstrip().endswith('}}}'); calc=calc.rstrip()[:-2]+'}'
b64=lambda f:base64.b64encode(open(D+f,'rb').read()).decode()
for k,v in {'@@SYMBOLES@@':sym,'@@OUTILS@@':outils,'@@REGLES@@':regles,'@@CALCUL@@':calc,'@@VERDICT@@':verd,'@@TRAIT@@':trait,'@@ICONE@@':open(D+'icone.b64').read(),'@@NUIT@@':b64('nuit.jpg'),'@@MENUCSS@@':assemblage.MENU_CSS,'@@MENUJS@@':assemblage.MENU_JS,'@@AIDE@@':assemblage.aide('debits')}.items():
    assert k in g,k; g=g.replace(k,v)
assert '@@' not in g
open(D+'../../debits.html','w').write(g); print(len(g))
