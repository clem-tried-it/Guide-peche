"""Prépare les copies locales des pages publiées comme artefacts, avec leur menu et leur aide du moment. À lancer avant les captures et les essais.
   python3 sites.py <dossier des pages publiées> <page de la Carte> <accueil>   (défauts : ceux de la session du 25/12/2026)"""
import glob,os,shutil,subprocess,sys
ICI=os.path.dirname(os.path.abspath(__file__))+'/'; S=os.environ.get('SITES','/root/w').rstrip('/')+'/'
PUB,CARTE,ACC=(sys.argv[1:]+['/home/claude/publier','/root/w/wt/outils/carte_wallonie/page','/home/claude/accueil'][len(sys.argv)-1:])[:3]
T=S+'util/artefacts'; subprocess.run([sys.executable,ICI+'../../commun/artefacts.py',T],check=True,stdout=subprocess.DEVNULL)
def pose(src,dst):
    os.makedirs(dst,exist_ok=True)
    for f in src: shutil.copy(f,dst)
pose(glob.glob(ACC+'/*.*')+glob.glob(T+'/accueil/*'),S+'accueil')
pose(glob.glob(CARTE+'/*.*')+glob.glob(T+'/carte/*'),S+'carte-site')
for k in('confluence','sambre','canaux','blaton'): pose([PUB+'/'+k+'/index.html']+glob.glob(T+'/'+k+'/*'),S+'v3d/'+k)
print('sites prêts dans',S)
