"""Mode d'emploi d'un canal sans débit mesuré, tiré de celui du gabarit (23/12/2026).

Le mode d'emploi du gabarit reste la seule source : ce module en garde les sections qui valent partout, retire celles qui
parlent de courant, de zones, de carnassiers et de débits, et réécrit celles qui parlaient du premier spot. Tous les chiffres
viennent de META. Chaque remplacement vérifie que la phrase existe encore : si le gabarit change, la construction s'arrête
et dit laquelle, au lieu de laisser passer un texte faux.
"""
import json
import re


def _nb(v, d, lang):
    s = "%.*f" % (d, v)
    return s.replace(".", ",") if lang == "fr" else s


class Article:
    def __init__(self, html, lang, prefixe):
        self.lang, self.p, self.html = lang, prefixe, html

    def change(self, avant, apres, n=1):
        k = self.html.count(avant)
        assert k == n, "mode d'emploi du canal : %d fois au lieu de %d : %s" % (k, n, avant[:80])
        self.html = self.html.replace(avant, apres)

    def _bornes(self, cle):
        a = re.search(r'[ ]*<h2 id="%s-%s-%s">' % (self.p, cle, self.lang), self.html)
        assert a, "section absente du gabarit : " + cle
        b = re.search(r'[ ]*<h2 id="|[ ]*<p class="note">', self.html[a.end():])
        return a.start(), a.end() + b.start()

    def retire(self, *cles):
        for c in cles:
            a, b = self._bornes(c)
            self.html = self.html[:a] + self.html[b:]

    def section(self, cle, titre, corps):
        a, b = self._bornes(cle)
        haut = "↑ Sommaire" if self.lang == "fr" else "↑ Contents"
        toc = "gtoc" if self.p == "g" else "gtoc3"
        self.html = (self.html[:a] + '    <h2 id="%s-%s-%s">%s</h2>\n%s\n    <a class="gtop" href="#%s-%s">%s</a>\n\n'
                     % (self.p, cle, self.lang, titre, corps.strip("\n"), toc, self.lang, haut) + self.html[b:])

    def retire_ligne(self, *debuts):
        """Retire les lignes entières qui contiennent ces mots (puces, rangées de tableau, définitions)."""
        for d in debuts:
            L = self.html.split("\n")
            k = [n for n, x in enumerate(L) if d in x]
            assert len(k) == 1, "ligne trouvée %d fois : %s" % (len(k), d)
            self.html = "\n".join(L[:k[0]] + L[k[0] + 1:])

    def sommaire(self):
        titres = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', self.html)
        liste = "\n".join('        <li><a href="#%s">%s</a></li>' % t for t in titres)
        self.html, n = re.subn(r"(<nav class=\"gtoc\".*?<ol>\n).*?(\n      </ol>)", lambda m: m.group(1) + liste + m.group(2), self.html, count=1, flags=re.S)
        assert n == 1


def _commun(a, m):
    """Ce qui se répète dans les quatre articles : tableau « mesuré ou estimé », pannes, mots."""
    f = a.lang == "fr"
    nb = lambda v, d: _nb(v, d, a.lang)
    a.change("Mesuré, calculé ou supposé" if f else "Measured, calculated or assumed", "Mesuré, estimé ou reconstitué" if f else "Measured, estimated or reconstructed", a.html.count("Mesuré, calculé ou supposé" if f else "Measured, calculated or assumed"))
    if f:
        a.retire_ligne("<tr><td>Courant, ligne de cisaillement", "<tr><td>Bouillons", "<tr><td>Lignes de courant", "<tr><td>Kolks", "<tr><td>Débits du jour", "<tr><td>Carnassiers", "<tr><td>Arrivées d'égouts",
                       "Ce qui fera progresser la page", "Les traits du courant ne bougent presque pas",
                       "<dt>Rive gauche, rive droite", "<dt>Pointe</dt>", "<dt>Étiage, crue", "<dt>Débit</dt>", "<dt>Ligne de cisaillement", "<dt>Contre-courant", "<dt>Eau morte", "<dt>Nappe", "<dt>Tendance, hypothèse")
        a.change("Une crue ou un dragage a pu changer le fond depuis.", "L'envasement ou un dragage a pu changer le fond depuis.")
        a.html, n = re.subn(r"78,71 m DNG&nbsp;: .*?</td>", "%s m DNG&nbsp;: le niveau le plus fréquent sur %d points d'eau du relevé laser aérien 2021-2022. %sDe combien il varie n'est pas mesuré ici.</td>" % (nb(m["water"], 2), m["level"]["n"], (m["mots"]["fr"].get("waterMore", "") + " ").lstrip()), a.html)
        a.change("</tbody>\n    </table></div>\n", "<tr><td>Courant, carnassiers</td><td><b>Pas montrés</b></td><td>Aucun débit n'est mesuré sur ce canal&nbsp;: la page ne montre ni courant, ni endroits probables des carnassiers.</td></tr>\n      </tbody>\n    </table></div>\n")
        a.change("<dt>Chenal</dt><dd>La partie la plus profonde du lit, là où passent les bateaux.", "<dt>Chenal</dt><dd>La partie la plus profonde du canal, là où passent les bateaux.")
    else:
        a.retire_ligne("<tr><td>Current, shear line", "<tr><td>Boils", "<tr><td>Streamlines", "<tr><td>Kolks", "<tr><td>Today's flows", "<tr><td>Predators", "<tr><td>Sewer and storm",
                       "What will improve the page", "The current streaks ",
                       "<dt>Left bank, right bank", "<dt>Point</dt>", "<dt>Low water, flood", "<dt>Flow</dt>", "<dt>Shear line", "<dt>Return current, back eddy", "<dt>Dead water", "<dt>Water layer", "<dt>Trend, hypothesis")
        a.change("A flood or dredging may have changed the bed since.", "Silting or dredging may have changed the bed since.")
        a.html, n = re.subn(r"78\.71 m DNG: .*?</td>", "%s m DNG: the most common level over %d water points of the 2021-2022 airborne laser survey. %sHow much it moves is not measured here.</td>" % (nb(m["water"], 2), m["level"]["n"], (m["mots"]["en"].get("waterMore", "") + " ").lstrip()), a.html)
        a.change("</tbody>\n    </table></div>\n", "<tr><td>Current, predators</td><td><b>Not shown</b></td><td>No flow is measured on this canal: the page shows neither current nor likely places for predators.</td></tr>\n      </tbody>\n    </table></div>\n")
        a.html = a.html.replace("Median riverbed level", "Median bed")
    assert n == 1, "niveau de l'eau absent du mode d'emploi"


FOSSE = {
    "fr": """    <p>La page cherche elle-même les fosses dans le relevé, avec les mêmes critères pour tous les spots&nbsp;:</p>
    <ul>
      <li><b>Creuse</b>&nbsp;: au moins 20&nbsp;%% plus creux que le fond médian du cadre, et jamais moins de 50 cm. Ici, %(seuil)s m de plus que les %(med)s m médians.</li>
      <li><b>Assez grande</b>&nbsp;: au moins 50 m² d'un seul tenant.</li>
      <li><b>Fermée</b>&nbsp;: il faut remonter d'au moins 50 cm pour en sortir, de tous les côtés. Si un côté est ouvert, c'est un <b>creux</b>.</li>
    </ul>
    <p><b>Dans ce cadre, il n'y en a aucune</b>&nbsp;: touchez <b>Fosses</b>, la page vous le dit. Le fond de ce canal est régulier. Ce qui s'y distingue, c'est %(lieux)s&nbsp;: la <a href="%(visite)s">visite de la 3D</a> vous y emmène.</p>""",
    "en": """    <p>The page looks for the pits in the survey by itself, with the same criteria for every spot:</p>
    <ul>
      <li><b>Deep</b>: at least 20&nbsp;%% deeper than the median bed of the frame, and never less than 50 cm. Here, %(seuil)s m more than the median %(med)s m.</li>
      <li><b>Large enough</b>: at least 50 m² in one piece.</li>
      <li><b>Closed</b>: you have to climb at least 50 cm to get out of it, on every side. If one side is open, it is a <b>hollow</b>.</li>
    </ul>
    <p><b>In this frame, there is none</b>: tap <b>Pits</b> and the page tells you so. The bed of this canal is even. What stands out is %(lieux)s: the <a href="%(visite)s">tour of the 3D view</a> takes you there.</p>"""}


def _couches(lang):
    if lang == "fr":
        return """    <p>Le bouton <b>Couches</b> pose deux mots au bas de l'écran. Touchez un mot&nbsp;: la couche s'affiche. Touchez-le encore&nbsp;: elle disparaît. Vos choix restent quand vous passez de la carte à la 3D.</p>
    <h3>Réglementation (officiel)</h3>
    <p>En rouge, les endroits où la pêche est interdite. Dans ce cadre, d'après la carte du Service public de Wallonie, la pêche est autorisée, sauf du haut des ponts et passerelles&nbsp;: ce sont eux qui sont en rouge. Les règles qui valent partout sont dans <a href="#regl">Réglementation</a>.</p>
    <figure>
      <img src="guide-couche-reglementation-fr.jpg" width="780" height="940" loading="lazy" alt="Couche Réglementation, les ponts en rouge">
      <figcaption>Les ponts, en rouge.</figcaption>
    </figure>
    <h3>Mes repères</h3>
    <p>Les points gardés avec l'appui long. Allumez la couche pour les voir sur la carte et dans la 3D. Touchez un repère pour rouvrir sa fiche&nbsp;: vous pouvez le nommer ou le supprimer.</p>
    <h3>Pas de courant ici</h3>
    <p>Aucun débit n'est mesuré sur ce canal. La page ne montre donc ni courant, ni endroits probables des carnassiers&nbsp;: elle s'en tient au fond, qui est mesuré.</p>"""
    return """    <p>The <b>Layers</b> button puts two words at the bottom of the screen. Tap a word: the layer shows. Tap it again: it goes. Your choices stay when you switch between the map and the 3D view.</p>
    <h3>Fishing rules (official)</h3>
    <p>In red, the places where fishing is banned. In this frame, according to the map of the Service public de Wallonie, fishing is allowed, except from the top of bridges and footbridges: they are what you see in red. The rules that hold everywhere are in <a href="#regl">Fishing rules</a>.</p>
    <figure>
      <img src="guide-couche-reglementation-en.jpg" width="780" height="940" loading="lazy" alt="Fishing rules layer, the bridges in red">
      <figcaption>The bridges, in red.</figcaption>
    </figure>
    <h3>My waypoints</h3>
    <p>The points kept with a press and hold. Turn the layer on to see them on the map and in the 3D view. Tap a waypoint to reopen its card: you can name it or delete it.</p>
    <h3>No current here</h3>
    <p>No flow is measured on this canal. So the page shows neither current nor likely places for predators: it keeps to the bed, which is measured.</p>"""


def _but(lang):
    if lang == "fr":
        return """    <p>Au bord de l'eau, on ne voit pas le fond. La page le montre d'avance&nbsp;: chenal, cassures, hauts-fonds, pente des berges. Tout vient du relevé du Service public de Wallonie (SPW), un point tous les 50 cm, surtout au sonar.</p>
    <p><b>Ce qu'elle ne montre pas.</b> Aucun débit n'est mesuré sur ce canal&nbsp;: pas de courant, donc pas d'endroits probables des carnassiers. La page dit comment est le fond, pas où est le poisson.</p>
    <p>C'est un outil pour choisir où lancer, pas une garantie de prise.</p>"""
    return """    <p>From the bank, you cannot see the bed. The page shows it beforehand: channel, drop-offs, shallows, slope of the banks. Everything comes from the survey of the Service public de Wallonie (SPW), one point every 50 cm, chiefly by sonar.</p>
    <p><b>What it does not show.</b> No flow is measured on this canal: no current, so no likely places for predators either. The page says what the bed is like, not where the fish are.</p>
    <p>It is a tool for choosing where to cast, not a promise of a catch.</p>"""


PAS = {
    ("fr", False): """    <ol>
      <li><b>Regardez les couleurs</b>. En bleu, le chenal, plus creux que le reste. En blanc et en rouge, ce qui est moins profond. Là où la couleur change vite, le fond casse.</li>
      <li>Dans les <b>trois points</b>, touchez <b>Lignes de niveau</b>&nbsp;: des lignes serrées marquent une pente raide.</li>
      <li>Touchez <b>Coupe</b>, puis l'eau devant votre poste&nbsp;: profondeur, plus forte cassure et distance à la rive. Vous savez à combien de mètres lancer.</li>
      <li>Touchez un endroit, puis <b>Plonger ici</b>&nbsp;: la 3D s'ouvre au même endroit et descend juste au-dessus du fond. Touchez <b>Vide</b>&nbsp;: le canal se vide, le relief se lit à sec.</li>
      <li>Dans <b>Couches</b>, allumez <b>Réglementation</b>&nbsp;: en rouge, là où la pêche est interdite.</li>
      <li>Faites un <b>appui long</b> sur le poste choisi&nbsp;: gardez-le comme repère, ou ouvrez Waze, Google Maps ou Plans pour y aller.</li>
    </ol>""",
    ("en", False): """    <ol>
      <li><b>Look at the colours</b>. In blue, the channel, deeper than the rest. In white and red, what is shallower. Where the colour changes fast, the bed drops off.</li>
      <li>In the <b>three dots</b>, tap <b>Contour lines</b>: lines close together mark a steep slope.</li>
      <li>Tap <b>Section</b>, then the water in front of your spot: depth, steepest break and distance to the bank. You know how far to cast.</li>
      <li>Tap a place, then <b>Dive here</b>: the 3D view opens at the same place and goes down to just above the bed. Tap <b>Empty</b>: the canal drains and the relief reads dry.</li>
      <li>In <b>Layers</b>, turn on <b>Fishing rules</b>: in red, where fishing is banned.</li>
      <li><b>Press and hold</b> the spot you chose: keep it as a waypoint, or open Waze, Google Maps or Apple Maps to go there.</li>
    </ol>""",
    ("fr", True): """    <ol>
      <li><b>Laissez passer la visite</b> une fois&nbsp;: elle montre les lieux qui se distinguent sur le fond, avec leurs chiffres.</li>
      <li>Dans les <b>trois points</b>, touchez <b>Vue d'ensemble</b> pour voir tout le secteur de haut.</li>
      <li><b>Touchez deux fois</b> le poste choisi&nbsp;: vous y êtes, à 2,5&nbsp;m du fond. Touchez <b>Vide</b>&nbsp;: le canal se vide. Tournez autour avec la manette pour lire la cassure&nbsp;: de quel côté le fond plonge, à quelle profondeur.</li>
      <li>Descendez avec la flèche du bas, jusqu'à 40 cm du fond, pour voir le poste à hauteur du leurre.</li>
      <li>Faites un <b>appui long</b> sur le poste choisi&nbsp;: gardez-le comme repère, ou ouvrez Waze, Google Maps ou Plans pour y aller.</li>
    </ol>""",
    ("en", True): """    <ol>
      <li><b>Let the tour run</b> once: it shows the places that stand out on the bed, with their figures.</li>
      <li>In the <b>three dots</b>, tap <b>Overview</b> to see the whole area from high up.</li>
      <li><b>Double-tap</b> the spot you chose: you are there, 2.5&nbsp;m above the bed. Tap <b>Empty</b>: the canal drains. Move around it with the stick to read the drop-off: which side the bed falls away, and how deep.</li>
      <li>Sink with the down arrow, to 40 cm above the bed, to see the spot at lure height.</li>
      <li><b>Press and hold</b> the spot you chose: keep it as a waypoint, or open Waze, Google Maps or Apple Maps to go there.</li>
    </ol>"""}


def _visite(lang, m):
    f = lang == "fr"
    sep = "&nbsp;: " if f else ": "
    lieux = "\n".join("      <li><b>%s</b>%s%s.</li>" % (p["nom"][lang], sep, p["dit"][lang]) for p in m.get("lieux", []))
    if f:
        return """    <p>La 3D s'ouvre sur la visite&nbsp;: la page présente l'endroit toute seule, en une minute environ. Le canal se vide et tout le reste de l'écran disparaît. Chaque lieu s'éclaire, son nom apparaît pendant que la caméra s'y rend. Dans l'ordre&nbsp;:</p>
    <figure>
      <img src="guide-3d-visite-fr.jpg" width="780" height="1688" loading="lazy" alt="Un lieu pendant la visite, avec son nom et sa profondeur">
      <figcaption>Un lieu de la visite, avec ses chiffres, mesurés sur le relevé.</figcaption>
    </figure>
    <ul>
%s
      <li>À la fin, l'eau revient.</li>
    </ul>
    <ul>
      <li><b>Touchez l'écran</b> pour prendre la main, là où vous êtes.</li>
      <li><b>Reprendre la visite</b>, sous la petite carte, repart du lieu où vous l'avez quittée. Pour la revoir en entier&nbsp;: trois points, puis <b>Visite depuis le début</b>.</li>
      <li>Vous avez choisi un endroit sur la carte&nbsp;: la 3D y va directement, sans visite. Elle ne part pas non plus seule si votre appareil demande moins d'animations.</li>
    </ul>""" % lieux
    return """    <p>The 3D view opens with the tour: the page shows the place on its own, in about a minute. The canal empties and everything else on the screen disappears. Each place lights up, and its name appears while the camera is on its way there. In order:</p>
    <figure>
      <img src="guide-3d-visite-en.jpg" width="780" height="1688" loading="lazy" alt="A place during the tour, with its name and its depth">
      <figcaption>A place of the tour, with its figures, measured on the survey.</figcaption>
    </figure>
    <ul>
%s
      <li>At the end, the water comes back.</li>
    </ul>
    <ul>
      <li><b>Touch the screen</b> to take over, where you are.</li>
      <li><b>Resume the tour</b>, below the mini-map, starts again from the place where you left it. To see it all again: three dots, then <b>Tour from the start</b>.</li>
      <li>If you picked a spot on the map, the 3D view goes straight there, with no tour. It does not start by itself either if your device asks for less motion.</li>
    </ul>""" % lieux


def _ensemble(noms, lang):                       # « a, b et c », première lettre en minuscule
    n = [x[0].lower() + x[1:] for x in noms]
    return ", ".join(n[:-1]) + (" et " if lang == "fr" else " and ") + n[-1]


def carte(a, m):
    f, nb = a.lang == "fr", (lambda v, d: _nb(v, d, a.lang))
    retire = ("regles", "zones", "situations", "reglages")
    a.retire(*retire)
    med, seuil = m["depthMedian"], max(0.5, 0.2 * (m["water"] - m["usual"]))
    lieux = _ensemble([p["nom"][a.lang] for p in m["lieux"]], a.lang)
    a.section("but", "À quoi sert cette page" if f else "What this page is for", _but(a.lang))
    a.section("sortie", "Préparer une sortie, pas à pas" if f else "Planning a trip, step by step", PAS[(a.lang, False)])
    a.section("fosses", "Les fosses" if f else "The pits", FOSSE[a.lang] % {"seuil": nb(seuil, 2), "med": nb(med, 1), "lieux": lieux, "visite": "#g3-visite-" + a.lang})
    a.section("couches", "Les couches" if f else "The layers", _couches(a.lang))
    ex = m["exemple"]
    if f:
        a.change("Pour commencer, elle couvre la confluence de la Sambre et de la Meuse, à Namur, qui sert d'exemple dans tout ce mode d'emploi&nbsp;; d'autres coins de rivière suivront. Avant d'arriver au bord de l'eau, elle montre où ça tire, où c'est calme et où le poisson a le plus de chances de se tenir, selon le débit du jour.", m["mots"]["fr"]["guideLead"])
        a.change("Le fond vu du dessus, les couches, préparer une sortie", "Le fond vu du dessus, la coupe, préparer une sortie")
        a.change("Se déplacer sous l'eau, la visite, le courant en relief", "Se déplacer sous l'eau, la visite, le canal vidé")
        a.change("Il faut y être invité par Clément.", "Il faut y être invité par l'auteur.")
        a.change("avec ses dix commandes numérotées", "avec ses neuf commandes numérotées")
        a.retire_ligne("<li><b>Zones</b>&nbsp;: les carnassiers et les endroits qui comptent")
        a.change("<b>Couches</b>&nbsp;: courant, réglementation, vos repères", "<b>Couches</b>&nbsp;: réglementation, vos repères")
        a.change("<b>Fosses</b>&nbsp;: les endroits nettement plus creux que le reste (voir", "<b>Fosses</b>&nbsp;: les endroits nettement plus creux que le reste&nbsp;; ici, il n'y en a pas (voir")
        a.change("pour ne laisser que la rivière.", "pour ne laisser que le canal.")
        a.change("73,92 m dans le référentiel", nb(m["usual"], 2) + " m dans le référentiel")
        a.change("Bleu foncé&nbsp;: 1,5 m plus creux, ou davantage. Ce sont les fosses et le chenal.", "Ici, c'est le chenal, en bleu clair&nbsp;; le bleu foncé commence à 1,5 m plus creux.")
        a.change("une fosse de 50 cm se voit tout de suite", "une marche de 50 cm se voit tout de suite")
        a.change("1,1 m de fond, +3,71 m par rapport", "%s m de fond, %s m par rapport" % (nb(ex["prof"], 1), ("+" if ex["ecart"] >= 0 else "−") + nb(abs(ex["ecart"]), 2)))
        a.change("est à plus de 4,8 m sous la surface&nbsp;; le point le plus profond est à 6,5 m.", "est à plus de %s m sous la surface&nbsp;; le point le plus profond est à %s m." % (nb(med, 1), nb(m["depthMax"], 1)))
        a.change(" Avec une couche allumée, toucher un nuage ou un trait donne aussi la règle ou le courant à cet endroit.", "")
        a.change("Une coupe à travers la Meuse, en aval de la pointe.", "Une coupe à travers le canal.")
        a.change("la largeur de la rivière, le point", "la largeur du canal, le point")
        a.change("manette, visite, rivière qui se vide et se remplit d'un toucher, fosses où l'eau reste, courant qui monte et descend avec l'eau.", "manette, visite, canal qui se vide et se remplit d'un toucher.")
    else:
        a.change("To start with, it covers the confluence of the Sambre and the Meuse in Namur, used as the example throughout this guide; other stretches of river will follow. Before you reach the water, it shows where the current pulls, where it is calm and where fish are most likely to hold, for the flow of the day.", m["mots"]["en"]["guideLead"])
        a.change("The bed seen from above, the layers, planning a trip", "The bed seen from above, the section, planning a trip")
        a.change("Moving under water, the tour, the current in relief", "Moving under water, the tour, the canal drained")
        a.change("Clément has to invite you there.", "The author has to invite you there.")
        a.change("<b>Map</b>: the riverbed seen", "<b>Map</b>: the bed seen"); a.change("<b>3D</b>: the riverbed in relief", "<b>3D</b>: the bed in relief")
        a.change("with its ten numbered controls", "with its nine numbered controls")
        a.retire_ligne("<li><b>Zones</b>: the predators and the places that matter")
        a.change("<b>Layers</b>: current, fishing rules, your waypoints", "<b>Layers</b>: fishing rules, your waypoints")
        a.change("<b>Pits</b>: the places clearly deeper than the rest (see", "<b>Pits</b>: the places clearly deeper than the rest; here there are none (see")
        a.change("and leaves only the river.", "and leaves only the canal.")
        a.change("<b>median riverbed level</b>", "<b>median bed</b>"); a.change("73.92 m in the Belgian", nb(m["usual"], 2) + " m in the Belgian")
        a.change("Dark blue: 1.5 m deeper, or more. These are the holes and the channel.", "Here, it is the channel, in light blue; dark blue starts at 1.5 m deeper.")
        a.change("a 50 cm hole shows at once", "a 50 cm step shows at once")
        a.change("1.1 m deep, +3.71 m from", "%s m deep, %s m from" % (nb(ex["prof"], 1), ("+" if ex["ecart"] >= 0 else "−") + nb(abs(ex["ecart"]), 2)))
        a.change("more than 4.8 m below the surface; the deepest point is 6.5 m down.", "more than %s m below the surface; the deepest point is %s m down." % (nb(med, 1), nb(m["depthMax"], 1)))
        a.change(" With a layer on, tapping a cloud or a streak also gives the rule or the current there.", "")
        a.change("A section across the Meuse, downstream of the point.", "A section across the canal.")
        a.change("the width of the river, the deepest", "the width of the canal, the deepest")
        a.change("stick, tour, a river that empties and fills at a tap, pits where the water stays, current rising and sinking with the water.", "stick, tour, a canal that empties and fills at a tap.")
    _commun(a, m)
    a.sommaire()


def trois_d(a, m):
    f, nb = a.lang == "fr", (lambda v, d: _nb(v, d, a.lang))
    a.retire("regles", "zones", "situations", "reglages", "analyse")
    seuil = max(0.5, 0.2 * (m["water"] - m["usual"]))
    lieux = _ensemble([p["nom"][a.lang] for p in m["lieux"]], a.lang)
    a.section("but", "À quoi sert la 3D" if f else "What the 3D view is for", _but(a.lang))
    a.section("sortie", "Préparer une sortie, pas à pas" if f else "Planning a trip, step by step", PAS[(a.lang, True)])
    a.section("visite", "La visite" if f else "The tour", _visite(a.lang, m))
    a.section("fosses", "Les fosses" if f else "The pits", FOSSE[a.lang] % {"seuil": nb(seuil, 2), "med": nb(m["depthMedian"], 1), "lieux": lieux, "visite": "#g3-visite-" + a.lang})
    a.section("couches", "Les couches" if f else "The layers", _couches(a.lang))
    if f:
        a.change("La 3D montre le fond de la rivière en relief", "La 3D montre le fond du canal en relief")
        a.change("la forme d'une cassure, la profondeur d'une fosse, le chemin du courant près du fond. Exemple dans tout ce mode d'emploi&nbsp;: la confluence de la Sambre et de la Meuse, à Namur.", "la forme d'une cassure, le bord du chenal, la profondeur devant vous.")
        a.change("Le fond vu du dessus, les couches, préparer une sortie", "Le fond vu du dessus, la coupe, préparer une sortie")
        a.change("Se déplacer sous l'eau, la visite, le courant en relief", "Se déplacer sous l'eau, la visite, le canal vidé")
        a.change("la rivière se vide et la visite vous présente l'endroit", "le canal se vide et la visite vous présente l'endroit")
        a.change("avec ses treize commandes numérotées", "avec ses douze commandes numérotées")
        a.change('<b>Visite</b> et <b>Analyse automatique</b>&nbsp;: la page montre l\'endroit à votre place (voir <a href="#g3-visite-fr">La visite</a> et <a href="#g3-analyse-fr">L\'analyse automatique</a>).', '<b>Visite</b>&nbsp;: la page montre l\'endroit à votre place (voir <a href="#g3-visite-fr">La visite</a>).')
        a.change("«&nbsp;Vide&nbsp;»&nbsp;: la rivière descend et disparaît", "«&nbsp;Vide&nbsp;»&nbsp;: l'eau descend et disparaît")
        a.change("<b>Fosses</b>&nbsp;: la rivière se vide et l'eau ne reste que dans les fosses (voir", "<b>Fosses</b>&nbsp;: les endroits nettement plus creux que le reste&nbsp;; ici, il n'y en a pas (voir")
        a.retire_ligne("<li><b>Zones</b>&nbsp;: les carnassiers et les endroits qui comptent")
        a.change("<b>Couches</b>&nbsp;: courant, réglementation, vos repères", "<b>Couches</b>&nbsp;: réglementation, vos repères")
        a.change("rouvre la fiche d'un repère, ou, avec la couche Carnassiers allumée, affiche la règle du nuage touché.", "rouvre la fiche d'un repère.")
        a.change("«&nbsp;Vide&nbsp;» fait descendre la rivière jusqu'à disparaître", "«&nbsp;Vide&nbsp;» fait descendre l'eau jusqu'à disparaître")
        a.change("un mur d'eau rappelle que la rivière continue", "un mur d'eau rappelle que le canal continue")
        a.change("un creux de 1 m ne se verrait pas", "une marche de 1 m ne se verrait pas")
    else:
        a.html, n = re.subn(r'(<p class="lead">).*?(</p>)', lambda k: k.group(1) + "The 3D view shows the bed of the canal in relief, and you move through it as if swimming. It helps you understand a spot before you go: the shape of a drop-off, the edge of the channel, the depth in front of you." + k.group(2), a.html, count=1, flags=re.S)
        a.change("The bed seen from above, the layers, planning a trip", "The bed seen from above, the section, planning a trip")
        a.change("Moving under water, the tour, the current in relief", "Moving under water, the tour, the canal drained")
        a.change("the river empties and the tour shows you the place", "the canal empties and the tour shows you the place")
        a.change("with its thirteen numbered controls", "with its twelve numbered controls")
        a.change('<b>Tour</b> and <b>Automatic analysis</b>: the page shows the place for you (see <a href="#g3-visite-en">The tour</a> and <a href="#g3-analyse-en">The automatic analysis</a>).', '<b>Tour</b>: the page shows the place for you (see <a href="#g3-visite-en">The tour</a>).')
        a.change("“Empty”: the river goes down and disappears", "“Empty”: the water goes down and disappears")
        a.change("<b>Pits</b>: the river runs out and the water stays in the pits only (see", "<b>Pits</b>: the places clearly deeper than the rest; here there are none (see")
        a.retire_ligne("<li><b>Zones</b>: the predators and the places that matter")
        a.change("<b>Layers</b>: current, fishing rules, your waypoints", "<b>Layers</b>: fishing rules, your waypoints")
        a.change("reopens a waypoint's card, or, with the Predators layer on, shows the rule of the cloud you tapped.", "reopens a waypoint's card.")
        a.change("“Empty” lowers the river until it disappears", "“Empty” lowers the water until it disappears")
        a.change("a wall of water recalls that the river goes on", "a wall of water recalls that the canal goes on")
        a.change("a 1 m hole would not show", "a 1 m step would not show")
    a.retire_ligne("<dt>Bouillon</dt>" if f else "<dt>Boil</dt>", "<dt>Kolk</dt>")
    _commun(a, m)
    a.sommaire()


def adapter(page, m):
    """Remplace, dans la page, les quatre articles du mode d'emploi par ceux du canal."""
    def un(k):
        cls, lang, html = k.group(1), k.group(2), k.group(0)
        a = Article(html, lang, "g" if cls == "gcarte" else "g3")
        (carte if cls == "gcarte" else trois_d)(a, m)
        return a.html
    page, n = re.subn(r'<article class="(gcarte|g3d)" data-lang="(fr|en)".*?</article>', un, page, flags=re.S)
    assert n == 4, "articles du mode d'emploi : %d" % n
    # réglementation : les règles qui valent partout restent ; la liste des lieux nommés, tous sur d'autres eaux, est résumée
    for lang, debut, resume in (
            ("fr", "<p>S'y ajoutent des lieux nommés&nbsp;:</p>", "<p>S'y ajoutent des lieux nommés, sur la Meuse, l'Ourthe, l'Amblève, la Semois et quelques autres cours d'eau et lacs, et les frayères cartographiées par le SPW. Aucun n'est sur ce canal&nbsp;; la liste complète est à la source ci-dessous.</p>"),
            ("en", "<p>Named places are added:</p>", "<p>Named places are added, on the Meuse, the Ourthe, the Amblève, the Semois and a few other rivers and lakes, and the spawning grounds mapped by the SPW. None is on this canal; the full list is at the source below.</p>")):
        assert page.count(debut) == 1, debut
        a = page.index(debut)
        b = page.index("</ul>", a) + len("</ul>")
        page = page[:a] + resume + page[b:]
        ou = "Partout en Wallonie, sans" if lang == "fr" else "Everywhere in Wallonia, with no sign"
        assert page.count("<p>" + ou) == 1
        page = page.replace("<p>" + ou, "<p>%s</p><p>%s" % (m["mots"][lang]["reglIci"], ou))
    for avant, apres in (("frayères et zones en rouge sur la carte et dans la 3D&nbsp;: SPW, carte de la législation sur la pêche, lue le 18&nbsp;décembre 2026.", "règles de ce canal et ponts en rouge&nbsp;: SPW, carte de la législation sur la pêche, lue le %s, et plan des ponts (PICC), CC BY 4.0." % m["mots"]["fr"]["reglDate"]),
                         ("spawning grounds and red areas on the map and in the 3D view: SPW, map of fishing legislation, read on 18 December 2026.", "rules of this canal and bridges in red: SPW, map of fishing legislation, read on %s, and bridge outlines (PICC), CC BY 4.0." % m["mots"]["en"]["reglDate"])):
        assert page.count(avant) == 1, avant
        page = page.replace(avant, apres)
    i = page.index("const META = ")      # les textes anglais écrits en dur dans la page, avant que le script ne les remplace
    fixe = page[:i]
    for avant, apres in (("Loading the riverbed", "Loading the canal bed"), ("The riverbed, in 3D", "The canal bed, in 3D"), ("Riverbed survey", "Canal bed survey"),
                         ("Map of the riverbed", "Map of the canal bed"), ("3D view of the riverbed", "3D view of the canal bed"), ("Riverbed relief: measured", "Relief of the bed: measured"),
                         ("Current: computed trend", "Current: not shown"), ("Map, 3D, layers, settings: what each one is for", "Map, 3D, section, tour: what each one is for")):
        assert avant in fixe, avant
        fixe = fixe.replace(avant, apres)
    page = fixe + page[i:]
    page, n = re.subn(r'<script[^>]*today\.js[^>]*></script>\n?', "", page)      # débits du jour : aucun ici, et le fichier manquerait
    assert n == 1, "today.js"
    for lang in ("en", "fr"):      # la phrase d'accueil du premier spot ne reste pas dans la source
        avant = re.search(r'    homeLead: "Science & Pêche, [^"]*",', page)
        assert avant, "homeLead"
        page = page.replace(avant.group(0), "    homeLead: %s," % json.dumps(m["mots"][lang]["homeLead"], ensure_ascii=False), 1).replace("    homeLead: ", "    homeLead : ", 1)
    page = page.replace("    homeLead : ", "    homeLead: ").replace("for pairs of flows (Sambre, Meuse)", "for pairs of flows")
    return page
