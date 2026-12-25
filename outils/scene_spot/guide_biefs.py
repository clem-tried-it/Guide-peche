"""Mode d'emploi commun à tous les biefs, rivières et canaux, tiré de celui du gabarit (23/12/2026).

Une seule page sert tous les biefs : ce mode d'emploi ne dit rien qui ne vaille que pour l'un d'eux. Les exemples chiffrés et les
captures viennent d'un bief nommé dans le texte (EXEMPLE, son META est passé à « adapter »). Comme guide_canal.py, dont il reprend
les outils : chaque remplacement vérifie que la phrase existe encore dans le gabarit, sinon la construction s'arrête et la nomme.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guide_canal as gc  # noqa: E402

BUT = {
    "fr": """    <p>Au bord de l'eau, on ne voit pas le fond. La page le montre d'avance&nbsp;: chenal, fosses, cassures, hauts-fonds, pente des berges. Tout vient du relevé du Service public de Wallonie (SPW), un point tous les 50 cm, surtout au sonar.</p>
    <p>Chaque page montre un <b>bief</b> entier&nbsp;: l'eau comprise entre deux écluses. Les plus longs sont coupés en parties de même longueur.</p>
    <p><b>Ce qu'elle ne montre pas.</b> Le courant n'a pas été calculé pour ces biefs&nbsp;: pas de courant, donc pas d'endroits probables des carnassiers. La page dit comment est le fond, pas où est le poisson.</p>
    <p>C'est un outil pour choisir où lancer, pas une garantie de prise.</p>""",
    "en": """    <p>From the bank, you cannot see the bed. The page shows it beforehand: channel, pits, drop-offs, shallows, slope of the banks. Everything comes from the survey of the Service public de Wallonie (SPW), one point every 50 cm, chiefly by sonar.</p>
    <p>Each page shows one whole <b>reach</b>: the water between two locks. The longest ones are cut into parts of equal length.</p>
    <p><b>What it does not show.</b> The current was not computed for these reaches: no current, so no likely places for predators either. The page says what the bed is like, not where the fish are.</p>
    <p>It is a tool for choosing where to cast, not a promise of a catch.</p>"""}
VOISIN = {
    "fr": """    <p>Dans les <b>trois points</b>, en haut à droite, <b>Amont</b> et <b>Aval</b> ouvrent le bief voisin, dans la même vue. Ils n'apparaissent que si ce bief est prêt.</p>
""",
    "en": """    <p>In the <b>three dots</b>, top right, <b>Upstream</b> and <b>Downstream</b> open the next reach, in the same view. They only appear when that reach is ready.</p>
"""}
COUCHES = {
    "fr": """    <p>Le bouton <b>Couches</b> pose quelques mots au bas de l'écran. Touchez un mot&nbsp;: la couche s'affiche. Touchez-le encore&nbsp;: elle disparaît. Vos choix restent quand vous passez de la carte à la 3D.</p>
    <h3>Réglementation (officiel)</h3>
    <p>Là où elle est proposée&nbsp;: en rouge, les endroits où la pêche est interdite, d'après la carte du Service public de Wallonie. Les règles qui valent partout sont dans <a href="#regl">Réglementation</a>. Sur place, un panneau l'emporte toujours sur cette page.</p>
    <h3>Mes repères</h3>
    <p>Les points gardés avec l'appui long. Allumez la couche pour les voir sur la carte et dans la 3D. Touchez un repère pour rouvrir sa fiche&nbsp;: vous pouvez le nommer ou le supprimer.</p>
    <h3>Pas de courant ici</h3>
    <p>Le courant n'a pas été calculé pour ces biefs. La page ne montre donc ni courant, ni endroits probables des carnassiers&nbsp;: elle s'en tient au fond, qui est mesuré.</p>""",
    "en": """    <p>The <b>Layers</b> button puts a few words at the bottom of the screen. Tap a word: the layer shows. Tap it again: it goes. Your choices stay when you switch between the map and the 3D view.</p>
    <h3>Fishing rules (official)</h3>
    <p>Where it is offered: in red, the places where fishing is banned, according to the map of the Service public de Wallonie. The rules that hold everywhere are in <a href="#regl">Fishing rules</a>. On the spot, a sign always prevails over this page.</p>
    <h3>My waypoints</h3>
    <p>The points kept with a press and hold. Turn the layer on to see them on the map and in the 3D view. Tap a waypoint to reopen its card: you can name it or delete it.</p>
    <h3>No current here</h3>
    <p>The current was not computed for these reaches. So the page shows neither current nor likely places for predators: it keeps to the bed, which is measured.</p>"""}
VISITE = {
    "fr": """    <p>La 3D s'ouvre sur la visite&nbsp;: la page présente le bief toute seule, de l'amont vers l'aval, en deux minutes environ. L'eau s'en va, seules les fosses gardent la leur, et tout le reste de l'écran disparaît. Le nom de chaque lieu apparaît pendant que la caméra s'y rend.</p>
    <figure>
      <img src="guide-3d-visite-fr.jpg" width="780" height="1688" loading="lazy" alt="Une fosse pendant la visite, avec son nom">
      <figcaption>Une fosse de la visite&nbsp;: d'abord où elle est, puis ses chiffres.</figcaption>
    </figure>
    <ul>
      <li>Quatre à huit lieux qui se distinguent sur le relevé&nbsp;: où ils sont, puis leurs chiffres.</li>
      <li><b>Une fosse</b> est pleine à votre arrivée, puis se vide en une seconde&nbsp;: il ne reste que le fond.</li>
      <li><b>Un autre lieu</b> (marche, haut-fond, endroit étroit…) s'éclaire doucement.</li>
      <li>À la fin, l'eau revient.</li>
    </ul>
    <ul>
      <li><b>Touchez l'écran</b> pour prendre la main, là où vous êtes.</li>
      <li><b>Reprendre la visite</b>, sous la petite carte, repart du lieu où vous l'avez quittée. Pour la revoir en entier&nbsp;: <b>Réglages</b>, puis <b>Visite depuis le début</b>.</li>
      <li>Vous avez choisi un endroit sur la carte, ou les fosses sont affichées&nbsp;: la 3D y va directement, sans visite. Elle ne part pas non plus seule si votre appareil demande moins d'animations.</li>
    </ul>""",
    "en": """    <p>The 3D view opens with the tour: the page shows the reach on its own, from upstream to downstream, in about two minutes. The water runs out, only the pits keep theirs, and everything else on the screen disappears. The name of each place appears while the camera is on its way there.</p>
    <figure>
      <img src="guide-3d-visite-en.jpg" width="780" height="1688" loading="lazy" alt="A pit during the tour, with its name">
      <figcaption>A pit of the tour: first where it is, then its figures.</figcaption>
    </figure>
    <ul>
      <li>Four to eight places that stand out on the survey: where they are, then their figures.</li>
      <li><b>A pit</b> is full as you arrive, then drains in one second: only the bed is left.</li>
      <li><b>Another place</b> (a step, a shallow, a narrow stretch…) lights up softly.</li>
      <li>At the end, the water comes back.</li>
    </ul>
    <ul>
      <li><b>Touch the screen</b> to take over, where you are.</li>
      <li><b>Resume the tour</b>, below the mini-map, starts again from the place where you left it. To see it all again: <b>Settings</b>, then <b>Tour from the start</b>.</li>
      <li>If you picked a spot on the map, or if the pits are on, the 3D view goes straight there, with no tour. It does not start by itself either if your device asks for less motion.</li>
    </ul>"""}
NEUTRE = (("le canal se vide, le relief se lit à sec", "l'eau s'en va, le relief se lit à sec"), ("le canal se vide. Tournez", "l'eau s'en va. Tournez"), ("elle montre les lieux qui se distinguent sur le fond, avec leurs chiffres", "elle montre les fosses et les lieux qui se distinguent sur le fond, de l'amont vers l'aval"),
          ("pour voir tout le secteur de haut", "pour voir la rivière ou le canal de haut"),
          ("the canal drains and the relief reads dry", "the water runs out and the relief reads dry"), ("the canal drains. Move", "the water runs out. Move"), ("it shows the places that stand out on the bed, with their figures", "it shows the pits and the places that stand out on the bed, from upstream to downstream"),
          ("to see the whole area from high up", "to see the river or the canal from high up"))


def _pas(lang, trois):
    t = gc.PAS[(lang, trois)]
    for a, b in NEUTRE:
        t = t.replace(a, b)
    if not trois:
        t = t.replace("    <ol>\n", "    <ol>\n" + ("      <li>Touchez <b>Fosses</b>&nbsp;: les endroits nettement plus creux ressortent, avec leur profondeur. Touchez-en une pour sa fiche.</li>\n" if lang == "fr"
                                                      else "      <li>Tap <b>Pits</b>: the places clearly deeper stand out, with their depth. Tap one to open its card.</li>\n"), 1)
    assert "canal se" not in t and "canal drains" not in t
    return t


def _fiable(a, ex):
    f = a.lang == "fr"
    k = a.html.count("Mesuré, calculé ou supposé" if f else "Measured, calculated or assumed")
    a.change("Mesuré, calculé ou supposé" if f else "Measured, calculated or assumed", "Mesuré, estimé ou reconstitué" if f else "Measured, estimated or reconstructed", k)
    a.change("pixels de 25 cm" if f else "25 cm pixels", "pixels de 25 à 65 cm selon la longueur du bief" if f else "25 to 65 cm pixels depending on the length of the reach")
    if f:
        a.retire_ligne("<tr><td>Courant, ligne de cisaillement", "<tr><td>Bouillons", "<tr><td>Lignes de courant", "<tr><td>Kolks", "<tr><td>Débits du jour", "<tr><td>Carnassiers", "<tr><td>Arrivées d'égouts",
                       "Ce qui fera progresser la page", "Les traits du courant ne bougent presque pas",
                       "<dt>Rive gauche, rive droite", "<dt>Pointe</dt>", "<dt>Étiage, crue", "<dt>Débit</dt>", "<dt>Ligne de cisaillement", "<dt>Contre-courant", "<dt>Eau morte", "<dt>Nappe", "<dt>Tendance, hypothèse", "<dt>Bouillon</dt>" if a.p == "g3" else "<dt>Chenal</dt>")
        a.change("Une crue ou un dragage a pu changer le fond depuis.", "Une crue, l'envasement ou un dragage a pu changer le fond depuis.")
        a.html, n = re.subn(r"78,71 m DNG&nbsp;: .*?</td>", "Un seul niveau par page, lu dans le relevé laser aérien 2021-2022. Il est écrit dans <b>Sources et limites</b>, avec le nombre de points. Le jour où vous y allez, l'eau peut être plus haute ou plus basse.</td>", a.html)
        a.change("</tbody>\n    </table></div>\n", "<tr><td>Courant, carnassiers</td><td><b>Pas montrés</b></td><td>Le courant n'a pas été calculé pour ces biefs.</td></tr>\n      </tbody>\n    </table></div>\n")
        a.html = a.html.replace("du fond relevé dans le cadre est plus haute", "du fond relevé dans le bief est plus haute").replace("</dl>", "  <dt>Bief</dt><dd>L'eau comprise entre deux écluses (ou deux barrages) qui se suivent.</dd>\n    </dl>", 1)
    else:
        a.retire_ligne("<tr><td>Current, shear line", "<tr><td>Boils", "<tr><td>Streamlines", "<tr><td>Kolks", "<tr><td>Today's flows", "<tr><td>Predators", "<tr><td>Sewer and storm",
                       "What will improve the page", "The current streaks ",
                       "<dt>Left bank, right bank", "<dt>Point</dt>", "<dt>Low water, flood", "<dt>Flow</dt>", "<dt>Shear line", "<dt>Return current, back eddy", "<dt>Dead water", "<dt>Water layer", "<dt>Trend, hypothesis", "<dt>Boil</dt>" if a.p == "g3" else "<dt>Channel</dt>")
        a.change("A flood or dredging may have changed the bed since.", "A flood, silting or dredging may have changed the bed since.")
        a.html, n = re.subn(r"78\.71 m DNG: .*?</td>", "One level per page, read in the 2021-2022 airborne laser survey. It is given in <b>Sources &amp; limits</b>, with the number of points. On the day you go, the water may stand higher or lower.</td>", a.html)
        a.change("</tbody>\n    </table></div>\n", "<tr><td>Current, predators</td><td><b>Not shown</b></td><td>The current was not computed for these reaches.</td></tr>\n      </tbody>\n    </table></div>\n")
        a.html = a.html.replace("Median riverbed level", "Median bed").replace("surveyed bed in the frame lies higher", "surveyed bed in the reach lies higher").replace("</dl>", "  <dt>Reach</dt><dd>The water between two locks (or two weirs) that follow each other.</dd>\n    </dl>", 1)
    assert n == 1, "niveau de l'eau absent du mode d'emploi"


def _article(a, m, ex, nom):
    f, trois = a.lang == "fr", a.p == "g3"
    nb = lambda v, d: gc._nb(v, d, a.lang)  # noqa: E731
    seuil, med = nb(max(0.5, 0.2 * (m["water"] - m["usual"])), 2), nb(m["depthMedian"], 1)
    a.retire("regles", "zones", "situations", "reglages", *(["analyse"] if trois else []))
    a.section("but", ("À quoi sert la 3D" if trois else "À quoi sert cette page") if f else ("What the 3D view is for" if trois else "What this page is for"), BUT[a.lang] + "\n" + VOISIN[a.lang])
    a.section("sortie", "Préparer une sortie, pas à pas" if f else "Planning a trip, step by step", _pas(a.lang, trois))
    a.section("couches", "Les couches" if f else "The layers", COUCHES[a.lang])
    if trois:
        a.section("visite", "La visite" if f else "The tour", VISITE[a.lang])
    if f:
        a.change("la langue, l'Aide, le manuel complet et la législation.", "la langue, l'Aide, le manuel complet et la législation. <b>Amont</b> et <b>Aval</b> ouvrent le bief voisin.")
        a.change("Le fond vu du dessus, les couches, préparer une sortie", "Le fond vu du dessus, les fosses, la coupe")
        a.change("Se déplacer sous l'eau, la visite, le courant en relief", "Se déplacer sous l'eau, la visite, l'eau qui s'en va")
        a.change("<b>Couches</b>&nbsp;: courant, réglementation, vos repères", "<b>Couches</b>&nbsp;: réglementation, vos repères")
        a.retire_ligne("<li><b>Zones</b>&nbsp;: les carnassiers et les endroits qui comptent")
        if not trois:
            a.change("Pour commencer, elle couvre la confluence de la Sambre et de la Meuse, à Namur, qui sert d'exemple dans tout ce mode d'emploi&nbsp;; d'autres coins de rivière suivront. Avant d'arriver au bord de l'eau, elle montre où ça tire, où c'est calme et où le poisson a le plus de chances de se tenir, selon le débit du jour.",
                     "Elle couvre un bief entier. Avant d'arriver au bord de l'eau, elle montre comment est le fond, d'un bout à l'autre. Exemple dans tout ce mode d'emploi&nbsp;: la " + nom["fr"] + ".")
            a.change("En bas&nbsp;: la source de chaque donnée.", "En bas&nbsp;: le bief voisin, la carte de Wallonie, et la source de chaque donnée.")
            a.change("Elle vous est offerte par Clément.", "Elle vous est offerte par l'auteur.")
            a.change("Dans le cadre, la moitié du fond", "Dans l'exemple, la moitié du fond")
            a.change("avec ses onze commandes numérotées", "avec ses dix commandes numérotées")
            a.change("pour ne laisser que la rivière.", "pour ne laisser que l'eau.")
            a.change("73,92 m dans le référentiel", nb(m["usual"], 2) + " m, dans l'exemple, dans le référentiel")
            a.change("1,1 m de fond, +3,71 m par rapport", "%s m de fond, %s m par rapport" % (nb(ex["prof"], 1), ("+" if ex["ecart"] >= 0 else "−") + nb(abs(ex["ecart"]), 2)))
            a.change("est à plus de 4,8 m sous la surface&nbsp;; le point le plus profond est à 6,5 m.", "est à plus de %s m sous la surface&nbsp;; le point le plus profond est à %s m." % (med, nb(m["depthMax"], 1)))
            a.change(" Avec une couche allumée, toucher un nuage ou un trait donne aussi la règle ou le courant à cet endroit.", "")
            a.change("Une coupe à travers la Meuse, en aval de la pointe.", "Une coupe à travers la Sambre.")
            a.change("la largeur de la rivière, le point", "la largeur de l'eau, le point")
            a.change("manette, visite, rivière qui se vide et se remplit d'un toucher, fosses où l'eau reste, courant qui monte et descend avec l'eau.", "manette, visite, eau qui s'en va et revient d'un toucher, fosses où elle reste.")
            a.change("les mêmes pour tous les spots", "les mêmes pour tous les biefs")
            a.change("que le fond médian du cadre, et jamais moins de 50 cm. Ici, 0,96 m de plus que les 4,8 m médians.", "que le fond médian du bief, et jamais moins de 50 cm. Dans l'exemple, %s m de plus que les %s m médians." % (seuil, med))
            a.change("Si un côté est ouvert, c'est un <b>creux</b>, trait pointillé&nbsp;: il est montré aussi, il est intéressant.", "Quand un long bief est coupé en parties, une fosse qui touche la coupure est appelée <b>creux</b>, trait pointillé&nbsp;: la page ne sait pas si elle se referme plus loin.")
            a.change("Cela dit où le fond est creux, pas si le poisson y est.", "Cela dit où le fond est creux, pas si le poisson y est. Une fosse peut se trouver dans une écluse, où la pêche est interdite.")
        else:
            a.change("La 3D montre le fond de la rivière en relief", "La 3D montre le fond en relief")
            a.change("la forme d'une cassure, la profondeur d'une fosse, le chemin du courant près du fond. Exemple dans tout ce mode d'emploi&nbsp;: la confluence de la Sambre et de la Meuse, à Namur.", "la forme d'une cassure, la profondeur d'une fosse, le bord du chenal. Exemple dans tout ce mode d'emploi&nbsp;: la " + nom["fr"] + ".")
            a.change("la rivière se vide et la visite vous présente l'endroit", "l'eau s'en va et la visite vous présente le bief")
            a.change("avec ses quatorze commandes numérotées", "avec ses treize commandes numérotées")
            a.change('<b>Visite</b> et <b>Analyse automatique</b>&nbsp;: la page montre l\'endroit à votre place (voir <a href="#g3-visite-fr">La visite</a> et <a href="#g3-analyse-fr">L\'analyse automatique</a>).', '<b>Visite</b>&nbsp;: la page montre le bief à votre place (voir <a href="#g3-visite-fr">La visite</a>).')
            a.change("«&nbsp;Vide&nbsp;»&nbsp;: la rivière descend et disparaît", "«&nbsp;Vide&nbsp;»&nbsp;: l'eau descend et disparaît")
            a.change("<b>Fosses</b>&nbsp;: la rivière se vide et l'eau ne reste que dans les fosses (voir", "<b>Fosses</b>&nbsp;: l'eau s'en va et ne reste que dans les fosses (voir")
            a.change("rouvre la fiche d'un repère, ou, avec la couche Carnassiers allumée, affiche la règle du nuage touché.", "rouvre la fiche d'un repère.")
            a.change("«&nbsp;Vide&nbsp;» fait descendre la rivière jusqu'à disparaître", "«&nbsp;Vide&nbsp;» fait descendre l'eau jusqu'à disparaître")
            a.change("un mur d'eau rappelle que la rivière continue", "l'eau des biefs voisins, elle, reste opaque")
            a.change("Touchez <b>Fosses</b>&nbsp;: la rivière se vide et l'eau ne reste que là où", "Touchez <b>Fosses</b>&nbsp;: l'eau s'en va et ne reste que là où")
            a.change("(ici 0,96 m, jamais moins de 50 cm), 50 m² au moins, et 50 cm à remonter pour en sortir de tous les côtés&nbsp;; ouverte d'un côté, c'est un <b>creux</b>.", "(%s m dans l'exemple, jamais moins de 50 cm), 50 m² au moins, et 50 cm à remonter pour en sortir de tous les côtés." % seuil)
            a.change("Pour remettre la rivière, touchez", "Pour remettre l'eau, touchez")
    else:
        a.change("the language, the Help, the full manual and the regulations.", "the language, the Help, the full manual and the regulations. <b>Upstream</b> and <b>Downstream</b> open the next reach.")
        a.change("The bed seen from above, the layers, planning a trip", "The bed seen from above, the pits, the section")
        a.change("Moving under water, the tour, the current in relief", "Moving under water, the tour, the water running out")
        a.change("<b>Layers</b>: current, fishing rules, your waypoints", "<b>Layers</b>: fishing rules, your waypoints")
        a.retire_ligne("<li><b>Zones</b>: the predators and the places that matter")
        if not trois:
            a.change("To start with, it covers the confluence of the Sambre and the Meuse in Namur, used as the example throughout this guide; other stretches of river will follow. Before you reach the water, it shows where the current pulls, where it is calm and where fish are most likely to hold, for the flow of the day.",
                     "It covers one whole reach. Before you get to the water, it shows what the bed is like, from one end to the other. Example throughout this guide: the " + nom["en"] + ".")
            a.change("At the bottom: the source of each dataset.", "At the bottom: the next reach, the map of Wallonia, and the source of each dataset.")
            a.change("Brought to you by Clément.", "Brought to you by the author.")
            a.change("<b>Map</b>: the riverbed seen", "<b>Map</b>: the bed seen"); a.change("<b>3D</b>: the riverbed in relief", "<b>3D</b>: the bed in relief")
            a.change("with its eleven numbered controls", "with its ten numbered controls")
            a.change("and leaves only the river.", "and leaves only the water.")
            a.change("<b>median riverbed level</b>", "<b>median bed</b>"); a.change("73.92 m in the Belgian", nb(m["usual"], 2) + " m, in the example, in the Belgian"); a.change("the median level of the bed in the frame", "the median level of the bed in the reach")
            a.change("1.1 m deep, +3.71 m from", "%s m deep, %s m from" % (nb(ex["prof"], 1), ("+" if ex["ecart"] >= 0 else "−") + nb(abs(ex["ecart"]), 2)))
            a.change("more than 4.8 m below the surface; the deepest point is 6.5 m down.", "more than %s m below the surface; the deepest point is %s m down." % (med, nb(m["depthMax"], 1)))
            a.change(" With a layer on, tapping a cloud or a streak also gives the rule or the current there.", "")
            a.change("A section across the Meuse, downstream of the point.", "A section across the Sambre.")
            a.change("the width of the river, the deepest", "the width of the water, the deepest")
            a.change("stick, tour, a river that empties and fills at a tap, pits where the water stays, current rising and sinking with the water.", "stick, tour, water that runs out and comes back at a tap, pits where it stays.")
            a.change("the same for every spot", "the same for every reach")
            a.change("than the median bed of the frame, and never less than 50 cm. Here, 0.96 m more than the median 4.8 m.", "than the median bed of the reach, and never less than 50 cm. In the example, %s m more than the median %s m." % (seuil, med))
            a.change("If one side is open, it is a <b>hollow</b>, a dashed line: it is shown too, it is worth a look.", "When a long reach is cut into parts, a pit that touches the cut is called a <b>hollow</b>, a dashed line: the page cannot tell whether it closes further on.")
            a.change("It tells where the bed is deep, not whether fish are there.", "It tells where the bed is deep, not whether fish are there. A pit can lie inside a lock, where fishing is banned.")
        else:
            a.html, n = re.subn(r'(<p class="lead">).*?(</p>)', lambda k: k.group(1) + "The 3D view shows the bed in relief, and you move through it as if swimming. It helps you understand a spot before you go: the shape of a drop-off, the depth of a pit, the edge of the channel. Example throughout this guide: the " + nom["en"] + "." + k.group(2), a.html, count=1, flags=re.S)
            a.change("the river empties and the tour shows you the place", "the water runs out and the tour shows you the reach")
            a.change("with its fourteen numbered controls", "with its thirteen numbered controls")
            a.change('<b>Tour</b> and <b>Automatic analysis</b>: the page shows the place for you (see <a href="#g3-visite-en">The tour</a> and <a href="#g3-analyse-en">The automatic analysis</a>).', '<b>Tour</b>: the page shows the reach for you (see <a href="#g3-visite-en">The tour</a>).')
            a.change("“Empty”: the river goes down and disappears", "“Empty”: the water goes down and disappears")
            a.change("<b>Pits</b>: the river runs out and the water stays in the pits only", "<b>Pits</b>: the water runs out and stays in the pits only")
            a.change("reopens a waypoint's card, or, with the Predators layer on, shows the rule of the cloud you tapped.", "reopens a waypoint's card.")
            a.change("“Empty” lowers the river until it disappears", "“Empty” lowers the water until it disappears")
            a.change("a wall of water recalls that the river goes on", "the water of the next reaches stays opaque")
            a.change("Tap <b>Pits</b>: the river runs out and the water stays only where", "Tap <b>Pits</b>: the water runs out and stays only where")
            a.change("(here 0.96 m, never less than 50 cm), at least 50 m², and 50 cm to climb to get out on every side; open on one side, it is a <b>hollow</b>.", "(%s m in the example, never less than 50 cm), at least 50 m², and 50 cm to climb to get out on every side." % seuil)
            a.change("To bring the river back, tap", "To bring the water back, tap")
    a.retire_ligne("<dt>Kolk</dt>") if trois else None
    _fiable(a, ex)
    a.sommaire()


def adapter(page, m, ex, nom):
    """m : META du bief qui sert d'exemple ; ex : une maille lue sur sa carte ; nom : son nom dans chaque langue."""
    def un(k):
        cls, lang, html = k.group(1), k.group(2), k.group(0)
        a = gc.Article(html, lang, "g" if cls == "gcarte" else "g3")
        _article(a, m, ex, nom)
        return a.html
    page, n = re.subn(r'<article class="(gcarte|g3d)" data-lang="(fr|en)".*?</article>', un, page, flags=re.S)
    assert n == 4, "articles du mode d'emploi : %d" % n
    return page


def restes(page):
    """Mots qui ne devraient plus être dans le mode d'emploi d'un bief : pour relire."""
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", "".join(re.findall(r'<article class="(?:gcarte|g3d)".*?</article>', page, flags=re.S))))
    return [t[max(0, k.start() - 60):k.end() + 60] for k in re.finditer(r"Namur|Meuse|[Cc]onfluence|Clément|débit|shear|kolk|Kolk|bouillon|predator|carnassier|4,8 m|0,96|cadre\b|\bframe\b", t)]
