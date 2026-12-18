"""Grille des lignes de courant étendue (18/12/2026) : garde au pixel près les 20 couples déjà publiés (tuiles de lignes.png),
ajoute les couples nouveaux calculés par grille_debits.py (Sambre 190, Meuse 1 000), dans l'ordre de lignes_page.paquet.
Usage : python3 -I lignes_etendre.py PAGE.html ANCIEN_lignes.png NOUVEAU_lignes.png GRILLE.npz [GRILLE.npz ...]
Les GRILLE.npz viennent de couches/grille_debits.py, lancé seulement pour les couples nouveaux (le 18/12/2026 :
--sambre 190 --meuse 20,60,180,450,900,1000 puis --sambre 5,15,45,140 --meuse 1000). Réécrit META.layers.lignes de PAGE.html."""
import json, sys
import numpy as np
from PIL import Image

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import lignes_page

page, ancien, nouveau = sys.argv[1:4]
t = open(page, encoding="utf-8").read(); i = t.index("const META = ") + 13; j = t.index(";\n", i); M = json.loads(t[i:j])
L = M["layers"]["lignes"]; W2, H2, COL = M["layers"]["w2"], M["layers"]["h2"], L["colonnes"]
old = np.asarray(Image.open(ancien).convert("RGB"))
tuiles, infos = {}, {}
for k, c in enumerate(L["cas"]):
    cx, cy = (k % COL) * W2, (k // COL) * 2 * H2
    tuiles[(c["sambre"], c["meuse"])] = old[cy:cy + 2 * H2, cx:cx + W2].copy(); infos[(c["sambre"], c["meuse"])] = c
anciens = set(tuiles)
for g in sys.argv[4:]:
    img, Lg = lignes_page.paquet(g)
    for k, c in enumerate(Lg["cas"]):
        cle = (c["sambre"], c["meuse"])
        if cle in anciens:
            continue                                   # un couple déjà publié reste tel quel
        cx, cy = (k % COL) * W2, (k // COL) * 2 * H2
        tuiles[cle] = img[cy:cy + 2 * H2, cx:cx + W2].copy(); infos[cle] = c
S = sorted({s for s, _ in tuiles}); Mq = sorted({m for _, m in tuiles})
cas = [(s, m) for s in S for m in Mq]
manque = [c for c in cas if c not in tuiles]
assert not manque, manque
R = -(-len(cas) // COL)
out = np.zeros((R * 2 * H2, COL * W2, 3), np.uint8)
for k, c in enumerate(cas):
    cx, cy = (k % COL) * W2, (k // COL) * 2 * H2
    out[cy:cy + 2 * H2, cx:cx + W2] = tuiles[c]
Image.fromarray(out, "RGB").save(nouveau)
L["sambre"], L["meuse"] = S, Mq
L["cas"] = [infos[c] for c in cas]
open(page, "w", encoding="utf-8").write(t[:i] + json.dumps(M, ensure_ascii=False, separators=(",", ":")) + t[j:])
print("couples :", len(cas), "dont nouveaux :", len(cas) - len(anciens), "| Sambre", S, "| Meuse", Mq, "| image", out.shape)
