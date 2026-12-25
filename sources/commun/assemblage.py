"""Ce que toutes les pages partagent : le menu à trois points, et l'aide tirée du manuel. Importé par chaque assembler.py.
   aide('debits') donne la présentation et les rubriques d'une partie du manuel, sans les captures : l'aide et le manuel disent la même chose, d'un seul texte.
   garde / sans : ne prendre que ces rubriques, ou toutes sauf celles-là ; plus : ajouter des rubriques d'autres parties.
   Les pages publiées comme artefacts (accueil, Carte, vues 3D) reçoivent trois fichiers à part : python3 artefacts.py <dossier>."""
import json,os,subprocess
C=os.path.dirname(os.path.abspath(__file__))+'/'
lire=lambda f:open(f,encoding='utf-8').read()
MENU_CSS=lire(C+'menu.css'); MENU_JS=lire(C+'menu.js')
_JS='''const fs=require("fs"),[m,id,garde,sans,plus]=process.argv.slice(1).map((x,i)=>i>1?JSON.parse(x):x),o={};
for(const l of ["fr","en"]){const M=eval(fs.readFileSync(m+"contenu-"+l+".js","utf8")+";"+l.toUpperCase()),p=M.parties.find(p=>p.id===id);if(!p)throw "partie inconnue : "+id;
 const T=M.parties.flatMap(p=>p.r||[]),un=x=>{const r=T.find(r=>r[0]===x);if(!r)throw "rubrique inconnue : "+x;return r};for(const x of sans)un(x);
 const R=(garde.length?garde.map(un):(p.r||[]).filter(r=>!sans.includes(r[0]))).concat(plus.map(un));
 o[l]=[p.d||"",R.map(r=>[r[0],r[1],r[3].filter(c=>!c.img)])]}
process.stdout.write(JSON.stringify(o))'''
def aide(partie,garde=(),sans=(),plus=()):
    r=subprocess.run(['node','-e',_JS,C+'../manuel/',partie]+[json.dumps(list(x)) for x in (garde,sans,plus)],capture_output=True,text=True); assert r.returncode==0,r.stderr[-400:]
    assert '<' not in r.stdout; return r.stdout
