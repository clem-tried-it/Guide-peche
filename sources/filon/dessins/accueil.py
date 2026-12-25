"""Le poisson creusé du bloc Filon, sur la page d'accueil : réduit en haut comme en bas pour que le texte reste sur du sombre (l'auteur, 25/12/2026).
Emploi, depuis ce dossier : python3 accueil.py 1 2 3  -> petit-bande.png (téléphone, x-bande.jpg), petit-large.png (tablette, x.jpg), petit-haut.png (ordinateur,
à recadrer de 80 à 1200 : x-haut.jpg). Les bras de la rivière gardent leur largeur, quelle que soit la taille du poisson. Le bandeau du manuel vient de petit-bande.png."""
import sys; q=sys.argv[1:]; sys.argv=sys.argv[:1]
import fossile as f2
from fossile import *
def bassin(o):
    L=9.5*.85/o.e
    g=[(-520,10),(-420,14),(-360,2),(-300,16),(-240,6),(-180,-10),(-130,4),(-92,4)]; dr=[(436,4),(478,-8),(530,6),(590,-6),(650,8),(720,0)]
    B=[(x,y-L) for x,y in g]+[(-60,-12),(-34,-22),(-12,-44),(22,-60),(70,-54),(124,-63),(190,-69),(250,-68),(302,-54),(346,-30),(384,-13),(412,-9)]+[(x,y-L) for x,y in dr]
    C=[(x,y+L) for x,y in dr][::-1]+[(412,17),(388,20),(363,37),(322,54),(276,61),(218,67),(156,57),(98,57),(44,51),(4,60),(-20,44),(-36,27),(-60,16)]+[(x,y+L) for x,y in g][::-1]
    return lisse([o.p(*q) for q in B+C],3000)
f2.bassin=bassin
if '1' in q: image('petit-bande.png',1290,620,3,104,68,.62)
if '2' in q: image('petit-large.png',1290,813,3,104,64,.62,centre=(1750,2100))
if '3' in q: image('petit-haut.png',900,1200,3,64,112,.5,centre=(1750,2420))      # bloc haut et étroit : tablette couchée, ordinateur
