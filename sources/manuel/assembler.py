# Assemble manuel.html. Les captures (dossier manuel/) restent à part : la page en charge une quand on ouvre sa rubrique, à l'adresse du commit qui les a apportées ; les commiter d'abord. Refuse un manuel français et un manuel anglais qui n'ont pas le même plan, une capture qui manque ou qui ne sert pas, un renvoi mort.
import base64,glob,json,os,re,subprocess,sys
D=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,D+'../commun'); sys.dont_write_bytecode=True; import assemblage
r=lambda f:open(D+f,encoding='utf-8').read(); b=lambda f:base64.b64encode(open(D+f,'rb').read()).decode()
CONTROLE='''const fs=require("fs"),L=["fr","en"].map(l=>eval(fs.readFileSync(process.argv[1]+"contenu-"+l+".js","utf8")+";"+l.toUpperCase()));
const forme=c=>typeof c==="string"?"p":c.l?"l"+c.l.length:c.n?"n"+c.n.length:c.t?"t"+c.t.map(x=>x.length).join("."):c.h?"h":"i"+c.img,liens=s=>[...JSON.stringify(s).matchAll(/\\[\\[(>?\\w+)\\|[^\\[\\]]*?\\]\\]|\\{\\{(\\w+)\\}\\}/g)].map(m=>m[1]||"~"+m[2]);
const plan=x=>JSON.stringify([x.veuxL.map(v=>v[0]),x.parties.map(p=>[p.id,p.page||"",!!p.d,(p.r||[]).map(r=>[r[0],r[3].map(forme),liens(r[3])])])]);if(plan(L[0])!==plan(L[1]))throw "les deux plans diffèrent";
const ids=new Set(L[0].parties.flatMap(p=>[p.id,...(p.r||[]).map(r=>r[0])])),n=L[0].parties.reduce((s,p)=>s+1+(p.r||[]).length,0);if(ids.size!==n)throw "deux rubriques ont le même nom";
for(const x of [...L[0].veuxL.map(v=>v[0]),...liens(L[0]).filter(x=>!/^[>~]/.test(x))])if(!ids.has(x))throw "renvoi mort : "+x;
const pages=fs.readFileSync(process.argv[1]+"../commun/menu.js","utf8").match(/PAGES=\\{(.*?)\\};/s)[1];for(const x of [...liens(L[0]).filter(x=>x[0]===">").map(x=>x.slice(1)),...L[0].parties.map(p=>p.page).filter(Boolean)])if(!new RegExp("(^|,)\\\\s*"+x+":").test(pages))throw "page inconnue : "+x;
if(Object.keys(L[0]).join()!==Object.keys(L[1]).join())throw "les mots de la page diffèrent";
console.log(JSON.stringify([...new Set(L[0].parties.flatMap(p=>(p.r||[]).flatMap(r=>r[3].filter(c=>c.img).map(c=>c.img))))]))'''
o=subprocess.run(['node','-e',CONTROLE,D],capture_output=True,text=True); assert o.returncode==0,o.stderr[-400:]
noms=json.loads(o.stdout)
for l in ('fr','en'): la={os.path.basename(f)[:-8] for f in glob.glob(D+'../../manuel/*-'+l+'.webp')}; assert set(noms)==la,(l,set(noms)^la)
git=lambda *a:subprocess.run(['git','-C',D,*a],capture_output=True,text=True,check=True).stdout.strip()
assert not git('status','--porcelain','--','../../manuel'),'captures pas encore commitées'
c=git('log','-1','--format=%H','--','../../manuel'); IMG=[u+c+'/manuel/' for u in ('https://cdn.jsdelivr.net/gh/clem-tried-it/Guide-peche@','https://raw.githubusercontent.com/clem-tried-it/Guide-peche/')]
BANDES={os.path.basename(f)[:-5]:'data:image/webp;base64,'+b('bandes/'+os.path.basename(f)) for f in sorted(glob.glob(D+'bandes/*.webp'))}
h=r('gabarit.html')
for k,v in dict(ICONE=b('icone.jpg'),BANDE=b('bande.webp'),COMMUN=r('../commun/page.css'),STYLE=r('style.css'),FR=r('contenu-fr.js'),EN=r('contenu-en.js'),PAGE=r('page.js'),IMG=json.dumps(IMG),BANDES=json.dumps(BANDES),MENUCSS=assemblage.MENU_CSS,MENUJS=assemblage.MENU_JS,AIDE=assemblage.aide('debut',garde=['manuel'])).items(): assert '@@'+k+'@@' in h,k; h=h.replace('@@'+k+'@@',v)
c=re.findall(r'<script>(.*?)</script>',h,re.S); assert len(c)==1 and not re.search(r'<script|</head|<head',c[0],re.I)   # htmlpreview réécrit ces balises
assert not re.search('[←→↑↓↗↘➜]',h),'flèche'
open(D+'../../manuel.html','w',encoding='utf-8').write(h); print(len(h.encode()),'octets,',len(noms),'captures par langue')
