# Assemble filon.html : un seul fichier, sans dépendance à charger (sauf la police). Les calculs de dates et de débits viennent du moteur du Roadbook, pour n'exister qu'à un endroit.
import base64,re,json,csv,io,os,subprocess,sys,time,datetime as dt
D=os.path.dirname(os.path.abspath(__file__))+'/'; r=lambda f:open(f,encoding='utf-8').read(); b=lambda f:base64.b64encode(open(f,'rb').read()).decode()
sys.path.insert(0,D+'../commun'); sys.dont_write_bytecode=True; import assemblage
mo=r(D+'../roadbook/moteur.js')
def prend(debut,fin='\n'):
    assert mo.count('\n'+debut)==1,(debut,mo.count('\n'+debut)); i=mo.index('\n'+debut)+1; return mo[i:mo.index(fin,i)+len(fin)].rstrip('\n')
calc='\n'.join([prend('const TZ='),prend('const borne='),prend('const morceaux='),prend('const decalage='),prend('const instant='),prend('const jourDe='),prend('const plusJours='),prend('const minutesDe='),prend('function soleil('),prend('const legal='),prend('const samedi1='),prend('const ouverture='),prend('const STA=',']}];'),prend('const KIWIS='),prend('const PREV='),prend('const normale='),prend('const moy='),prend('const evol='),prend('const phase='),prend('const rapide='),prend('function prevues('),prend('const json=')])
# instantané de la parution : débits, estimations et météo du moment, au cas où un service ne répond pas
if '--garder' not in sys.argv:
    c=lambda u:subprocess.run(['curl','-s','--compressed','-m','40',u],capture_output=True,text=True).stdout
    k=json.loads(c(re.search(r'const KIWIS="([^"]+)"',calc)[1]+'363665010,301632010&period=P10D&returnfields=Timestamp,Value')); s={}
    for x in k:
        v=[(int(dt.datetime.fromisoformat(a).timestamp()//60),float(q)) for a,q in x['data'] if q is not None]; s[str(x['ts_id'])]=[[t,round(q,1)] for i,(t,q) in enumerate(v) if i%2==(len(v)-1)%2]
    L=list(csv.DictReader(io.StringIO(c('https://raw.githubusercontent.com/clem-tried-it/Guide-peche/main/data/previsions.csv')))); prev={}; err={}
    for st,i,cl in(('Landelies','363665010','s'),('Chooz','301632010','m')):
        der=max(x['Alerte'] for x in L if x['Station']==st); prev[i]={x['Date_cible']:float(x['Estime']) for x in L if x['Station']==st and x['Alerte']==der}
        e=[0]; 
        for h in range(1,9): a=sorted(abs(float(x['Erreur_pct'])) for x in L if x['Station']==st and x['Horizon']==str(h) and x['Erreur_pct']); e.append(max(e[-1],round(a[len(a)//2]/100,3) if len(a)>9 else e[-1]))
        err[cl]=e
    # météo : Open-Meteo refuse souvent l'adresse partagée d'une session ; dans ce cas on garde meteo.json s'il est du jour, sinon la page s'en passe
    try:
        m=json.loads(c('https://api.open-meteo.com/v1/forecast?latitude=50.41&longitude=4.44&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_gusts_10m_max&timezone=Europe%2FBrussels&forecast_days=9'))['daily']; json.dump(m,open(D+'meteo.json','w'),separators=(',',':'))
    except Exception: m=json.load(open(D+'meteo.json')); m=m if m['time'][0]==dt.date.today().isoformat() else None; print('Open-Meteo refuse :','meteo.json du jour gardé' if m else 'page sans météo de secours')
    json.dump(dict(t=int(time.time()//60),s=s,prev=prev,err=err,meteo=m),open(D+'instantane.json','w'),separators=(',',':'))
nb=lambda s:re.sub(r' (?=[:;!?»%])|(?<=«) |(?<=\d) (?=(?:m|cm|g|km|h|°C|mm|%|hectares|jours|m³/s)\b)|(?<=\d) (?=\d{3}\b)','\u00a0',s)   # espaces insécables à la française
def insec(js): return re.sub(r'"(?:[^"\\\n]|\\.)*"',lambda m:nb(m[0]) if re.search(r'[a-zà-ü] ',m[0]) or 'm³' in m[0] else m[0],js)
P=dict(ICONE=b(D+'icone.jpg'),STYLE=r(D+'style.css'),CALCULS=calc,FLEUVE=r(D+'fleuve.js'),CONTENU=insec(r(D+'contenu.js')),INSTANTANE=r(D+'instantane.json'),FILON=r(D+'filon.js'),MENUCSS=assemblage.MENU_CSS,MENUJS=assemblage.MENU_JS,AIDE=assemblage.aide('filon'))
P['FILON']=re.sub(r'(?s)^(.*?const T=\{)(.*?)(\nconst cap=)',lambda m:m[1]+insec(m[2])+m[3],P['FILON'],count=1)
P['IMAGES']=json.dumps({i:'data:image/webp;base64,'+b(D+'img/'+i+'.webp') for i in sorted(set(re.findall(r'img:"([\w-]+)"',P['CONTENU'])))})
for i in('couverture','semaine','poste','heure','leurre','vraifaux','dossier'): P[i.upper()]=b(D+'img/'+i+'.webp')
h=r(D+'gabarit.html')
for k,v in P.items(): assert h.count('@@'+k+'@@')>=1,k; h=h.replace('@@'+k+'@@',v)
assert '@@' not in re.sub(r'data:image[^"]+','',h),re.findall(r'.{20}@@.{20}',re.sub(r'data:image[^"]+','',h))[:3]
c=re.findall(r'<script>(.*?)</script>',h,re.S); assert len(c)==1 and not re.search(r'<script|</head|<head',c[0],re.I)   # htmlpreview réécrit ces balises
open(D+'../../filon.html','w',encoding='utf-8').write(h); print(len(h.encode()),'octets')
