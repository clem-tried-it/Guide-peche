"""Assemble demande-spot.html : un seul fichier. Emploi, depuis la racine de la branche : python3 sources/assembler.py
L'adresse du bot Telegram n'est écrite que dans demande-spot.html : elle est reprise de la page en place.
menu.css, menu.js et aide.json viennent de la branche debits : python3 sources/commun/artefacts.py <dossier> --formulaire <racine de cette branche>."""
import base64,re,os
D=os.path.dirname(os.path.abspath(__file__))+'/'; P=D+'../demande-spot.html'
bot=re.search(r'https://api\.telegram\.org/bot[^"]+',open(P,encoding='utf-8').read())[0]
g=open(D+'gabarit.html',encoding='utf-8').read(); b64=lambda f:base64.b64encode(open(D+f,'rb').read()).decode(); tx=lambda f:open(D+f,encoding='utf-8').read()
for k,v in {'@@TELEGRAM@@':bot,'@@ICONE@@':b64('icone.jpg'),'@@BANDE@@':b64('bande.jpg'),'@@EXEMPLE@@':b64('exemple.jpg'),'@@MENUCSS@@':tx('menu.css'),'@@MENUJS@@':tx('menu.js'),'@@AIDE@@':tx('aide.json')}.items(): assert k in g,k; g=g.replace(k,v)
assert '@@' not in g; open(P,'w',encoding='utf-8').write(g); print(len(g.encode()),'octets')
