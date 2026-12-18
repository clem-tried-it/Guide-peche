"""Grille de débits pour les « lignes de courant » (17/12/2026, oracle « lignes de courant et débit du jour »).

Même calcul que hydro.py (k-epsilon moyenné, maille fine), mais pour une grille de couples (Sambre, Meuse) au lieu
des quatre situations, sans les calculs de sensibilité. Sortie : grille.npz, un jeu de champs par couple, sur la
grille « 2 m » du cadre :
  dx, dz : direction du courant à mi-hauteur ; v : vitesse à mi-hauteur (m/s) ;
  wb : vitesse verticale moyenne au fond (m/s, l'eau suit le fond) ; tl : durée de vie des tourbillons (s) ;
  s : intensité du cisaillement (0..1) ; eau : masque.
Usage : python3 -I grille_debits.py DOSSIER_TIF 4.8710 50.4612 260 220 SORTIE --historique data/historique.csv \
        --entree sambre:290 --entree meuse:215 --sortie 60 --travail DOSSIER --sambre 5,15,45,140 --meuse 20,60,180,450,900
"""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hydro

def main():
    argv = sys.argv[1:]
    qs = [float(v) for v in argv[argv.index("--sambre") + 1].split(",")]; del argv[argv.index("--sambre"):argv.index("--sambre") + 2]
    qm = [float(v) for v in argv[argv.index("--meuse") + 1].split(",")]; del argv[argv.index("--meuse"):argv.index("--meuse") + 2]
    seul = "--un" in argv
    if seul: argv.remove("--un")
    a = hydro.arguments(argv)
    hydro.SENSIBILITE = ()                     # pas de calculs de sensibilité pour la grille
    domF, dom2 = hydro.lire_domaines(a)
    cas = [(f"s{int(s)}_m{int(m)}", {"sambre": s, "meuse": m}) for s in qs for m in qm]
    if seul: cas = cas[:1]
    t0 = time.time()
    hydro.calculer_tout(domF, cas, a.travail, processus=a.processus)
    print("calculs", round(time.time() - t0, 1), "s", flush=True)
    champs = {}
    def capter(res, sortie):                   # remplace ecrire_images : on garde les champs en flottants
        for s in res["cas"]:
            champs[s["id"]] = s
        return None
    hydro.ecrire_images = capter
    hydro.bloc_json_v2 = lambda *x, **k: {}
    try:
        hydro.post_traitement(domF, dom2, cas, a.travail, a.sortie, min(cas[0][1], key=lambda n: sum(q[n] for _, q in cas)), {"situations": []}, {"valeur_m_dng": a.niveau_eau, "note": {"fr": "", "en": ""}})
    except Exception as e:
        print("post-traitement interrompu après capture :", repr(e)[:300], flush=True)
    out = {"sambre": np.array(qs), "meuse": np.array(qm)}
    for ident, _ in cas:
        s = champs[ident]
        out[ident + "_dx"] = s["ux"].astype(np.float32); out[ident + "_dz"] = s["uz"].astype(np.float32)
        out[ident + "_v"] = s["v_mi"].astype(np.float32)
        out[ident + "_wb"] = s.get("w_b", np.zeros_like(s["v_mi"])).astype(np.float32)
        out[ident + "_tl"] = s.get("t_l", np.full_like(s["v_mi"], 5.0)).astype(np.float32)
        out[ident + "_s"] = s["cisaillement_force"].astype(np.float32)
        out["eau"] = s["eau"]
    os.makedirs(a.sortie, exist_ok=True)
    np.savez_compressed(os.path.join(a.sortie, "grille.npz"), **out)
    print("fini", round(time.time() - t0, 1), "s ;", len(cas), "couples", flush=True)

if __name__ == "__main__":
    main()
