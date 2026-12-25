"""Le menu, son style et l'aide des pages publiées comme artefacts : menu.css, menu.js, aide.js ; et mesurer.js pour la Carte et les vues 3D.
   python3 artefacts.py <dossier>                        écrit <dossier>/<artefact>/… pour accueil, carte, confluence, sambre, canaux, blaton
   python3 artefacts.py <dossier> --formulaire <racine>  écrit aussi sources/{menu.css,menu.js,aide.json} de la branche formulaire
   À relancer, puis à republier, chaque fois que le manuel ou le menu change."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode=True
import assemblage
NAMUR_SEULE=['niveaux','courant','simulation','zones','traque']          # ce que seule la confluence de Namur a
AUTOUR=['distance','lire']                                            # rubriques d'autres parties, utiles dans une vue 3D
PAGES={'accueil':dict(partie='debut',sans=['manuel']),'carte':dict(partie='carte',plus=['sources']),
 'confluence':dict(partie='v3d',plus=AUTOUR),**{k:dict(partie='v3d',sans=NAMUR_SEULE,plus=AUTOUR) for k in('sambre','canaux','blaton')}}
def ecrire(d,f,t): os.makedirs(d,exist_ok=True); open(os.path.join(d,f),'w',encoding='utf-8').write(t)
if __name__=='__main__':
    for k,o in PAGES.items():
        d=os.path.join(sys.argv[1],k); ecrire(d,'menu.css',assemblage.MENU_CSS); ecrire(d,'menu.js',assemblage.MENU_JS)
        if k!='accueil': ecrire(d,'mesurer.js',assemblage.lire(assemblage.C+'mesurer.js'))
        ecrire(d,'aide.js','/* Aide de la page, tirée du manuel (sources/manuel du dépôt Guide-peche, branche debits). */\nwindow.AIDE='+assemblage.aide(**o)+';\n'); print(k,os.path.getsize(os.path.join(d,'aide.js')),'octets')
    if '--formulaire' in sys.argv:
        d=os.path.join(sys.argv[sys.argv.index('--formulaire')+1],'sources'); ecrire(d,'menu.css',assemblage.MENU_CSS); ecrire(d,'menu.js',assemblage.MENU_JS); ecrire(d,'aide.json',assemblage.aide('demande')); print('formulaire')
