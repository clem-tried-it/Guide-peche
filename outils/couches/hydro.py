"""Couche « Courant » en deux nappes (mi-hauteur et fond), zones de confluence et ligne de cisaillement. TENDANCE.

Usage (confluence Sambre–Meuse) :
    nice -n 10 python3 -I outils/couches/hydro.py DOSSIER_TIF 4.8710 50.4612 260 220 SORTIE --historique data/historique.csv \
        --entree sambre:290 --entree meuse:215 --sortie 60 --travail DOSSIER [--maille 1.5] [--prolongement-fin 300]
        [--note-niveau note.json] [--reprendre]

Ce qu'il fait, dans l'ordre :
1. Calcul 2D moyenné sur la verticale (Saint-Venant à toit rigide, courant_2d.c, fonction saint_venant_ke) avec un
   modèle de turbulence k-epsilon moyenné sur la verticale (Rastogi et Rodi, 1978), sur une maille fine (1,5 m par
   défaut), frottement de Manning supposé (non calé). Garde-fous : débit conservé à 2 %, calcul stable, zones de retour
   au même endroit quand le frottement et le coefficient de turbulence changent de -30 % et +30 %.
2. Ramené sur la grille des couches (« 2 m ») par moyenne des vitesses.
3. Traceur « eau de l'affluent » (part de Sambre) : advection-diffusion permanente sur le champ calculé.
4. Deux nappes (quasi-3D) : profil logarithmique (fond plus lent que la mi-hauteur) ; au fond, déviation par
   l'écoulement secondaire en spirale (formule d'Engelund, 1974, tan d = A h / r, r = rayon de courbure des lignes de
   courant) ; derrière une cassure à pente raide dans le sens du courant, décollement au fond (règle tirée de la
   littérature des marches et des dunes, supposée).
5. Les six zones de Best (1987), la ligne de cisaillement (interface de mélange des deux eaux et son côté lent),
   les contre-courants.
Sorties (CONTRAT_V2) : courant_mi.png, courant_fond.png, courant.png (= mi), courant_zones.png, cisaillement.png,
courant.json, apercu_<situation>_<mi|fond|zones>.png. Aucun chiffre de vitesse n'est écrit.
"""
import argparse
import json
import math
import os
import shutil
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_array
from scipy.sparse.linalg import splu

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import courant  # noqa: E402

SITUATIONS = courant.SITUATIONS
KAPPA = 0.41
C_MU, C_2E = 0.09, 1.92
TURB = 1.0                 # facteur sur c_mu dans nu_t (1 = constantes standard ; 0,7 et 1,3 pour la sensibilité)
SCHMIDT = 0.7              # traceur : diffusivité = nu_t / 0,7 (nombre de Schmidt turbulent usuel)
TRAVERSEES = 4.0
TRAVERSEES_SENSIBILITE = 1.0   # repartent du calcul de base établi (budget : environnement coupé toutes les quelques minutes)
ZETA_MI, ZETA_FOND = 0.5, 0.1   # hauteurs relatives des deux nappes au-dessus du fond (ZETA_FOND : ancienne nappe Fond, avant le 17/12/2026)
ZETA_SURFACE = 1.0             # nappe Surface (17/12/2026, Clément) : même profil, pris à la surface ; même sens qu'à mi-hauteur
Z_FOND_M = 0.07           # nappe Fond au ras du fond, à 7 cm : environ la moitié de la mi-hauteur par 4,8 m d'eau (demande de Clément, 17/12/2026)
A_ENGELUND = 7.0           # tan(delta) = 7 h / r au fond (Engelund 1974)
DEVIATION_MAX_DEG = 30.0   # borne de la déviation au fond (formule valable pour h / r petit) : supposée
SIGMA_COURBURE_M = 4.0     # lissage du champ avant de calculer la courbure des lignes de courant
PENTE_DECOLLEMENT_DEG = 18.0   # pente aval au-delà de laquelle l'écoulement décolle au fond (dunes, marches) : supposé
MARCHE_MIN_M = 0.5         # hauteur minimale de la cassure comptée
RECOLLEMENT = 6.0          # longueur du décollement = 6 fois la hauteur de la marche (marche descendante)
RETOUR_FOND_REL = 0.2      # vitesse de retour au fond dans le décollement : 0,2 fois la vitesse au-dessus (supposé)
PUR = 0.9                  # traceur : eau « pure » d'une rivière au-delà de 90 %
MELANGE_BAS, MELANGE_HAUT = 0.1, 0.9   # interface de mélange des deux eaux
ZONE_MIN = 10              # zone de moins de 10 pixels (40 m²) : non retenue
ZONES = [  # (id, clé, code B dans courant_zones.png)
    (1, "stagnation", 40), (2, "deviation", 80), (3, "decollement", 120),
    (4, "vitesse_max", 160), (5, "cisaillement", 200), (6, "recuperation", 240)]
PRIORITE = ("decollement", "stagnation", "cisaillement", "vitesse_max", "deviation", "recuperation")


# ------------------------------------------------------------------------------------------------- calcul k-epsilon

_LIB = None


def _lib():
    global _LIB
    if _LIB is None:
        import ctypes
        lib = courant._bibliotheque()
        d = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
        o = np.ctypeslib.ndpointer(dtype=np.uint8, flags="C_CONTIGUOUS")
        lib.saint_venant_ke.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double, d, d, o, o, d,
                                        ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_int,
                                        ctypes.c_double, ctypes.c_double, ctypes.c_long, ctypes.c_double,
                                        d, d, d, d, d, d, d, d, d, ctypes.c_int,
                                        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_long),
                                        ctypes.POINTER(ctypes.c_long)]
        lib.saint_venant_ke.restype = ctypes.c_int
        _LIB = lib
    return _LIB


def equilibre_ke(dom, vitesse, manning):
    """k et epsilon d'équilibre avec le frottement du fond (écoulement uniforme), pour démarrer le calcul."""
    R = np.maximum(np.where(dom["dom"], dom["R"], 1.0), 1e-3)
    h = np.maximum(np.where(dom["dom"], dom["h"], 1.0), 1e-3)
    cf = 9.81 * manning ** 2 / R ** (1.0 / 3.0)
    ck = 1.0 / np.sqrt(cf)
    ce = 3.6 * C_2E * math.sqrt(C_MU) / cf ** 0.75
    us2 = cf * vitesse ** 2
    eps = np.maximum(ck * us2 ** 1.5 / h, 1e-12)
    k = np.maximum(C_2E * ck ** 2 * us2 / ce, 1e-9)
    return k, eps


def niveau_b_ke(dom, debits, frottement=1.0, turb=TURB, depart=None, traversees=TRAVERSEES, pas_max=6_000_000,
                ordre=courant.ORDRE):
    """Calcul 2D avec k-epsilon. Départ : le champ du niveau A, ou un calcul précédent (depart)."""
    import ctypes
    lib = _lib()
    a = courant.champ(dom, debits)
    m = dom["relie"]
    px, pz = dom["pas"]
    P = 2

    def marge(t):
        return np.ascontiguousarray(np.pad(t, P))

    h = marge(np.where(m, dom["h"], 0.0))
    R = np.ascontiguousarray(np.pad(np.where(m, np.maximum(dom["R"], 1e-3), 1.0), P, constant_values=1.0))
    dm = marge(m.astype(np.uint8))
    puits = marge((dom["sortie"] & m).astype(np.uint8))
    src = np.zeros(m.shape)
    for nom, s in dom["sources"].items():
        src += float(debits[nom]) * s
    total = float(src.sum())
    src = marge(src)
    n = courant.MANNING * frottement
    va = np.hypot(a["ux"], a["uz"])
    vref = float(np.percentile(va[m], 99.9))
    c = courant.C_REL * vref
    volume = float((dom["h"][m]).sum() * px * pz)
    t_tr = volume / total
    hu = np.zeros(m.shape)
    hu[:, :-1] = 0.5 * (dom["h"][:, :-1] + dom["h"][:, 1:])
    hv = np.zeros(m.shape)
    hv[:-1, :] = 0.5 * (dom["h"][:-1, :] + dom["h"][1:, :])
    fu = np.zeros(m.shape, dtype=bool)
    fu[:, :-1] = m[:, :-1] & m[:, 1:]
    fv = np.zeros(m.shape, dtype=bool)
    fv[:-1, :] = m[:-1, :] & m[1:, :]
    if depart is None:
        u0 = np.where(fu, a["qx"] / np.maximum(hu * pz, 1e-12), 0.0)
        v0 = np.where(fv, a["qz"] / np.maximum(hv * px, 1e-12), 0.0)
        Hc = np.zeros(m.shape)
        for nom, hk in dom["charges"].items():
            Hc += float(debits[nom]) * hk
        pente = va / np.maximum(np.where(m, dom["R"], 1.0), 1e-3) ** (2.0 / 3.0)
        poids = np.where(m, va * dom["h"], 0.0)
        p0 = 9.81 * n * n * float((pente * poids).sum() / max(poids.sum(), 1e-30)) * Hc
        k0, e0 = equilibre_ke(dom, va, n)
    else:
        u0, v0, p0, k0, e0 = depart["u"], depart["v"], depart["p"], depart["k"], depart["e"]
    u, v, p = marge(u0.astype(np.float64)), marge(v0.astype(np.float64)), marge(np.asarray(p0, dtype=np.float64))
    kk, ee = marge(np.asarray(k0, dtype=np.float64)), marge(np.asarray(e0, dtype=np.float64))
    um, vm, nut = np.zeros_like(u), np.zeros_like(v), np.zeros_like(u)
    lignes = int(2 * traversees) + 8
    journal = np.zeros((lignes, 5))
    n_ecrit, n_pas, n_borne = ctypes.c_int(0), ctypes.c_long(0), ctypes.c_long(0)
    t0 = time.time()
    statut = lib.saint_venant_ke(u.shape[0], u.shape[1], px, pz, h, R, dm, puits, src, n, c, courant.CFL, int(ordre),
                                 float(turb), traversees * t_tr, pas_max, 0.5 * t_tr, u, v, p, um, vm, kk, ee, nut,
                                 journal, lignes, ctypes.byref(n_ecrit), ctypes.byref(n_pas), ctypes.byref(n_borne))
    coupe = (slice(P, -P), slice(P, -P))
    um, vm = um[coupe], vm[coupe]
    qx = np.where(fu, um * hu * pz, 0.0)
    qz = np.where(fv, vm * hv * px, 0.0)
    ux, uz = courant.vitesses_aux_centres(dom, qx, qz)
    jr = [{"temps_en_traversees": round(float(l[0] / t_tr), 3), "pas": int(l[1]),
           "vitesse_max_sur_reference": round(float(l[2] / vref), 3), "residu": float(l[3])}
          for l in journal[:n_ecrit.value]]
    fini = bool(np.isfinite(um).all() and np.isfinite(vm).all())
    vmax = float(np.hypot(ux, uz)[m].max()) if fini else float("inf")
    residu = jr[-1]["residu"] if jr else 1.0
    stable = bool(statut == 0 and fini and vmax <= 5.0 * vref)
    return {"qx": qx, "qz": qz, "ux": ux, "uz": uz, "u": u[coupe], "v": v[coupe], "p": p[coupe],
            "k": kk[coupe], "e": ee[coupe], "nut": np.where(m, nut[coupe], 0.0),
            "stable": stable, "etabli": bool(stable and residu <= courant.RESIDU_MAX), "statut": int(statut),
            "journal": jr, "pas": int(n_pas.value), "residu": residu, "nut_borne_mailles": int(n_borne.value),
            "vitesse_max_sur_reference": vmax / vref, "frottement": frottement, "turb": turb, "manning": n,
            "secondes": round(time.time() - t0, 1), "traversee_s": t_tr, "debits": dict(debits)}


# ------------------------------------------------------------------------------------- calcul complet (pilote)

SENSIBILITE = (("frottement_moins_30", 0.7, 1.0), ("frottement_plus_30", 1.3, 1.0),
               ("turbulence_moins_30", 1.0, 0.7), ("turbulence_plus_30", 1.0, 1.3))


ECHEANCE = float(os.environ.get("HYDRO_ECHEANCE", "1e18"))   # heure (secondes epoch) après laquelle on ne lance rien


def _estimation(travail, quoi):
    """Durée probable d'un calcul (s), d'après les calculs de base déjà faits (330 s sinon)."""
    import glob
    durees = []
    for f in glob.glob(os.path.join(travail, "base_*.json")):
        with open(f, encoding="utf-8") as fh:
            durees.append(json.load(fh)["secondes"])
    base = 1.1 * max(durees) if durees else 330.0
    return base if quoi == "base" else base * TRAVERSEES_SENSIBILITE / TRAVERSEES * 1.15


def _une_situation(args):
    """Calcul de base (4 traversées) puis les quatre calculs de sensibilité, repartis du calcul de base."""
    dom, ident, debits, travail = args
    t0 = time.time()
    fichier = os.path.join(travail, f"info_{ident}.json")
    if os.path.exists(fichier):          # déjà fait (reprise après une coupure)
        with open(fichier, encoding="utf-8") as fh:
            return json.load(fh)
    champ_f, base_f = os.path.join(travail, f"champ_{ident}.npz"), os.path.join(travail, f"base_{ident}.json")
    if os.path.exists(champ_f) and os.path.exists(base_f):
        z = np.load(champ_f)
        base = {k: z[k] for k in z.files}
        with open(base_f, encoding="utf-8") as fh:
            info = json.load(fh)
    else:
        if time.time() + _estimation(travail, "base") > ECHEANCE:
            print("échéance : base", ident, "remise à la tranche suivante", flush=True)
            return None
        base = niveau_b_ke(dom, debits)
        np.savez_compressed(champ_f, **{k: base[k] for k in ("qx", "qz", "ux", "uz", "u", "v", "p", "k", "e", "nut")})
        info = {"id": ident, "debits": debits, **{k: base[k] for k in ("stable", "etabli", "statut", "pas", "secondes",
                                                                        "residu", "nut_borne_mailles", "journal")},
                "vitesse_max_sur_reference": round(base["vitesse_max_sur_reference"], 3),
                **{k: round(v, 4) for k, v in courant.controle(dom, base).items()}}
        with open(base_f, "w", encoding="utf-8") as fh:
            json.dump(info, fh, ensure_ascii=False, indent=1)
    print("base", ident, info["secondes"], "s", flush=True)
    for cle, f, t in SENSIBILITE:
        sf, si = os.path.join(travail, f"sens_{ident}_{cle}.npz"), os.path.join(travail, f"sens_{ident}_{cle}.json")
        if os.path.exists(sf) and os.path.exists(si):
            with open(si, encoding="utf-8") as fh:
                info[cle] = json.load(fh)
            continue
        if time.time() + _estimation(travail, "sens") > ECHEANCE:
            print("échéance :", ident, cle, "remis à la tranche suivante", flush=True)
            return None
        b2 = niveau_b_ke(dom, debits, frottement=f, turb=t, depart=base, traversees=TRAVERSEES_SENSIBILITE)
        np.savez_compressed(sf, ux=b2["ux"], uz=b2["uz"])
        info[cle] = {"stable": b2["stable"], "etabli": b2["etabli"], "residu": b2["residu"], "secondes": b2["secondes"],
                     "frottement": f, "turbulence": t, "nut_borne_mailles": b2["nut_borne_mailles"]}
        with open(si, "w", encoding="utf-8") as fh:
            json.dump(info[cle], fh, ensure_ascii=False, indent=1)
        print("sens", ident, cle, info[cle]["secondes"], "s", flush=True)
    info["secondes_total"] = round(time.time() - t0, 1)
    with open(os.path.join(travail, f"info_{ident}.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, ensure_ascii=False, indent=1)
    print("fini", ident, info["secondes_total"], "s", flush=True)
    return info


def calculer_tout(domF, cas, travail, processus=2):
    os.makedirs(travail, exist_ok=True)
    _lib()
    # d'abord les situations sans calcul de base (les plus longs), puis par débit décroissant
    ordre = sorted(cas, key=lambda c: (os.path.exists(os.path.join(travail, f"base_{c[0]}.json")), -sum(c[1].values())))
    taches = [(domF, ident, debits, travail) for ident, debits in ordre]
    if processus > 1:
        import multiprocessing
        with multiprocessing.get_context("fork").Pool(processus) as bassin:
            bassin.map(_une_situation, taches, chunksize=1)
    else:
        for t in taches:
            _une_situation(t)


def lire_domaines(a):
    """Domaine fin (calcul) et domaine « 2 m » (grille des couches, niveau A, abris), mêmes bouts."""
    bloc = int(round(a.maille / 0.5))
    domF = courant.lire_domaine(a.dossier_tif, a.lon, a.lat, a.dx, a.dy, a.prolongement_fin, a.niveau_eau, bloc=bloc)
    courant.affecter_bouts(domF, dict(a.entree), a.sortie_cap)
    courant.niveau_a(domF)
    dom2 = courant.lire_domaine(a.dossier_tif, a.lon, a.lat, a.dx, a.dy, a.prolongement, a.niveau_eau)
    courant.affecter_bouts(dom2, dict(a.entree), a.sortie_cap)
    courant.niveau_a(dom2)
    return domF, dom2


def arguments(argv=None):
    p = argparse.ArgumentParser(description="Courant en deux nappes, zones de confluence, cisaillement (tendance).")
    for nom in ("dossier_tif",):
        p.add_argument(nom)
    for nom in ("lon", "lat", "dx", "dy"):
        p.add_argument(nom, type=float)
    p.add_argument("sortie")
    p.add_argument("--historique", required=True)
    p.add_argument("--entree", action="append", default=[], type=courant._paire, metavar="NOM:CAP")
    p.add_argument("--sortie-cap", "--sortie", dest="sortie_cap", type=float, required=True)
    p.add_argument("--niveau-eau", type=float, default=78.71)
    p.add_argument("--note-niveau")
    p.add_argument("--prolongement", type=float, default=600.0, help="domaine de la grille « 2 m » (niveau A)")
    p.add_argument("--prolongement-fin", type=float, default=300.0, help="domaine du calcul fin (m)")
    p.add_argument("--maille", type=float, default=1.5, help="maille du calcul fin : 1, 1.5 ou 2 m")
    p.add_argument("--affluent", default=None, help="entrée suivie par le traceur (défaut : la plus petite)")
    p.add_argument("--travail", required=True)
    p.add_argument("--calcul-seul", action="store_true")
    p.add_argument("--reprendre", action="store_true")
    p.add_argument("--processus", type=int, default=2)
    return p.parse_args(argv)


# --------------------------------------------------------------------------------- grille fine -> grille « 2 m »

def fine_vers_2m(fin, eau_fin, geo, eau2):
    """Moyenne d'un champ de la grille fine sur chaque pixel « 2 m » (sous-mailles de 50 cm du relevé).

    geo = {"fin": {"cadre": (j0, i0, H, W), "bloc": b}, "gros": {"cadre": ..., "bloc": 4}} : les deux cadres
    commencent à la même maille du relevé. Un pixel d'eau sans eau fine reçoit la valeur fine la plus proche.
    """
    j0f, i0f = geo["fin"]["cadre"][:2]
    bf = geo["fin"]["bloc"]
    j0g, i0g = geo["gros"]["cadre"][:2]
    bg = geo["gros"]["bloc"]
    H, W = eau2.shape
    somme, n = np.zeros((H, W)), np.zeros((H, W))
    J, I = np.arange(H), np.arange(W)
    for a in range(bg):
        jf = j0f + np.floor_divide((J - j0g) * bg + a, bf)
        okj = (jf >= 0) & (jf < fin.shape[0])
        jj = np.clip(jf, 0, fin.shape[0] - 1)[:, None]
        for b in range(bg):
            if_ = i0f + np.floor_divide((I - i0g) * bg + b, bf)
            oki = (if_ >= 0) & (if_ < fin.shape[1])
            ii = np.clip(if_, 0, fin.shape[1] - 1)[None, :]
            ok = okj[:, None] & oki[None, :] & eau_fin[jj, ii]
            somme += np.where(ok, fin[jj, ii], 0.0)
            n += ok
    out = np.where(n > 0, somme / np.maximum(n, 1), 0.0)
    manque = eau2 & (n == 0)
    if manque.any() and (n > 0).any():
        idx = ndimage.distance_transform_edt(n == 0, return_distances=False, return_indices=True)
        out = np.where(manque, out[idx[0], idx[1]], out)
    return np.where(eau2, out, 0.0)


# ---------------------------------------------------------------------------------------------------- traceur

def traceur(dom, b, affluent):
    """Part de l'eau de l'affluent (0 à 1) : advection-diffusion permanente sur les débits des faces du calcul.

    Amont d'ordre un, diffusivité nu_t / 0,7, eau entrante de l'affluent à 1, des autres entrées à 0 ;
    l'eau sort par le puits de la sortie (et par les petits déséquilibres) avec sa concentration.
    """
    m = dom["relie"]
    px, pz = dom["pas"]
    idx = -np.ones(m.shape, dtype=np.int64)
    N = int(m.sum())
    idx[m] = np.arange(N)
    qx, qz = b["qx"], b["qz"]
    nut = np.where(m, b.get("nut", np.zeros(m.shape)), 0.0) / SCHMIDT
    h = dom["h"]
    lig, col, val = [], [], []
    diag = np.zeros(N)
    net = np.zeros(N)
    for (sa, sb, F, rapport, hf) in (
            ((slice(None), slice(None, -1)), (slice(None), slice(1, None)), qx[:, :-1], pz / px,
             0.5 * (h[:, :-1] + h[:, 1:])),
            ((slice(None, -1), slice(None)), (slice(1, None), slice(None)), qz[:-1, :], px / pz,
             0.5 * (h[:-1, :] + h[1:, :]))):
        ia, ib = idx[sa], idx[sb]
        ok = (ia >= 0) & (ib >= 0)
        ia, ib, f = ia[ok], ib[ok], F[ok]
        dfa = 0.5 * (nut[sa][ok] + nut[sb][ok]) * hf[ok] * rapport
        # face orientée de a vers b, débit f (positif de a vers b)
        out_a, out_b = np.maximum(f, 0.0), np.maximum(-f, 0.0)
        np.add.at(diag, ia, out_a + dfa)
        np.add.at(diag, ib, out_b + dfa)
        np.add.at(net, ia, f)
        np.add.at(net, ib, -f)
        lig += [ia, ib]
        col += [ib, ia]
        val += [-(out_b + dfa), -(out_a + dfa)]
    src = np.zeros(m.shape)
    rhs = np.zeros(m.shape)
    for nom, s in dom["sources"].items():
        src += s * 1.0
    total = np.zeros(m.shape)
    debits = b["debits"]
    for nom, s in dom["sources"].items():
        total += float(debits[nom]) * s
        if nom == affluent:
            rhs += float(debits[nom]) * s
    srcv = total[m]
    puits = np.maximum(srcv - net, 0.0)
    diag += puits
    A = coo_array((np.concatenate(val + [diag]), (np.concatenate(lig + [np.arange(N)]),
                                                   np.concatenate(col + [np.arange(N)]))), shape=(N, N)).tocsc()
    x = splu(A).solve(rhs[m])
    c = np.zeros(m.shape)
    c[m] = np.clip(x, 0.0, 1.0)
    return c


# ----------------------------------------------------------------------------------------------- deux nappes

def facteur_profil(h, manning, zeta):
    """Vitesse à la hauteur relative zeta divisée par la vitesse moyenne : profil logarithmique rugueux.

    Rugosité tirée du Manning par la relation de Strickler (ks = (21,1 n)^6), z0 = ks / 30.
    """
    z0 = (21.1 * manning) ** 6 / 30.0
    h = np.maximum(np.asarray(h, dtype=float), 4.0 * z0 / max(zeta, 1e-6))
    return np.maximum(np.log(zeta * h / z0), 0.0) / np.maximum(np.log(h / z0) - 1.0, 1e-6)


def _lisse(champ, masque, sigma):
    poids = ndimage.gaussian_filter(masque.astype(float), sigma)
    return ndimage.gaussian_filter(np.where(masque, champ, 0.0), sigma) / np.maximum(poids, 1e-9)


def facteur_profil_au_ras(h, manning, z_m):
    """Comme facteur_profil, mais à une hauteur fixe z_m (mètres) au-dessus du fond, quelle que soit la profondeur.

    Même rugosité (Strickler, z0 = ks / 30). En eau de moins de 2 z_m, la hauteur est ramenée à mi-profondeur.
    """
    z0 = (21.1 * manning) ** 6 / 30.0
    h = np.maximum(np.asarray(h, dtype=float), 8.0 * z0)
    z = np.minimum(z_m, 0.5 * h)
    return np.maximum(np.log(z / z0), 0.0) / np.maximum(np.log(h / z0) - 1.0, 1e-6)


def mouvement_vertical(z, eau, ux, uz, k, e, pas):
    """Mouvement vertical de l'eau, tiré du même calcul (17/12/2026, demande de Clément : les bouillons).

    - w : vitesse verticale moyenne au fond (m/s), condition cinématique : l'eau suit le fond. Positive quand le
      courant grimpe une pente du fond, négative quand il plonge ; elle décroît jusqu'à 0 à la surface (toit rigide).
    - wt : intensité de l'agitation verticale (m/s), turbulence supposée isotrope : racine de 2 k / 3 (modèle k-epsilon).
    - tl : durée de vie lagrangienne des tourbillons (s) : 0,3 k / epsilon.
    Ce sont des grandeurs moyennes : la page en tire des montées et descentes au hasard, pas la forme de chaque bouillon.
    """
    zz = _lisse(np.where(eau, z, 0.0), eau, 1.0)             # fond lissé sur une maille, sans le bruit du relevé
    gz, gx = np.gradient(zz, pas)
    w = np.where(eau, ux * gx + uz * gz, 0.0)
    wt = np.where(eau, np.sqrt(np.maximum(2.0 * k / 3.0, 0.0)), 0.0)
    tl = np.where(eau, 0.3 * np.maximum(k, 0.0) / np.maximum(e, 1e-12), 0.0)
    return w, wt, tl


def direction_au_fond(ux, uz, h, eau, pas):
    """Direction près du fond : écoulement secondaire en spirale (Engelund 1974 : tan d = 7 h / r).

    r = rayon de courbure des lignes de courant (champ lissé sur quelques mètres) ; près du fond l'eau penche vers le
    centre de courbure. Renvoie la direction unitaire au fond (bx, bz) et l'angle de déviation (radians, positif).
    """
    s = SIGMA_COURBURE_M / pas
    sx, sz = _lisse(ux, eau, s), _lisse(uz, eau, s)
    vn = np.hypot(sx, sz)
    ref = float(np.percentile(vn[eau], 99)) if eau.any() else 0.0
    ok = eau & (vn > 0.05 * ref)
    tx, tz = np.where(ok, sx / np.maximum(vn, 1e-30), 0.0), np.where(ok, sz / np.maximum(vn, 1e-30), 0.0)
    dtx_dz, dtx_dx = np.gradient(tx, pas)
    dtz_dz, dtz_dx = np.gradient(tz, pas)
    ax = tx * dtx_dx + tz * dtx_dz
    az = tx * dtz_dx + tz * dtz_dz
    kap = ax * (-tz) + az * tx                    # courbure signée (1/m) ; centre du côté de n = (-tz, tx) si > 0
    # près des berges et de l'eau immobile, le gradient lit le bord du masque : pas de courbure fiable
    interieur = ndimage.binary_erosion(ok, structure=np.ones((3, 3)), iterations=1)
    kap = np.where(interieur, kap, 0.0)
    delta = np.minimum(np.arctan(A_ENGELUND * np.where(eau, h, 0.0) * np.abs(kap)), math.radians(DEVIATION_MAX_DEG))
    v = np.hypot(ux, uz)
    t0x, t0z = np.where(v > 0, ux / np.maximum(v, 1e-30), 0.0), np.where(v > 0, uz / np.maximum(v, 1e-30), 0.0)
    sg = np.sign(kap)
    bx = np.cos(delta) * t0x + np.sin(delta) * sg * (-t0z)
    bz = np.cos(delta) * t0z + np.sin(delta) * sg * t0x
    return np.where(eau, bx, 0.0), np.where(eau, bz, 0.0), np.where(eau, delta, 0.0)


def decollement_au_fond(z, eau, ux, uz, pas):
    """Décollement au fond derrière une cassure : le fond descend dans le sens du courant plus raide que 18°.

    Hauteur de la marche = dénivelé de la cassure (et de ses voisines) ; bulle de retour sur 6 fois cette hauteur
    en aval (marche descendante). Règle tirée de la littérature, appliquée telle quelle (supposée).
    """
    zz = np.where(eau, z, np.nan)
    if not np.isfinite(zz).any():
        return np.zeros(eau.shape, bool)
    idx = ndimage.distance_transform_edt(~np.isfinite(zz), return_distances=False, return_indices=True)
    zf = zz[idx[0], idx[1]]
    gz, gx = np.gradient(zf, pas)
    v = np.hypot(ux, uz)
    tx, tz = np.where(v > 0, ux / np.maximum(v, 1e-30), 0.0), np.where(v > 0, uz / np.maximum(v, 1e-30), 0.0)
    pente = tx * gx + tz * gz
    raide = eau & (v > 0) & (pente < -math.tan(math.radians(PENTE_DECOLLEMENT_DEG)))
    sortie = np.zeros(eau.shape, bool)
    etiq, n = ndimage.label(raide, structure=np.ones((3, 3)))
    if not n:
        return sortie
    H, W = eau.shape
    for k, sl in enumerate(ndimage.find_objects(etiq), start=1):
        comp = etiq == k
        autour = ndimage.binary_dilation(comp, structure=np.ones((3, 3))) & eau
        marche = float(np.nanmax(zz[autour]) - np.nanmin(zz[autour]))
        if marche < MARCHE_MIN_M:
            continue
        longueur = RECOLLEMENT * marche
        jj, ii = np.nonzero(comp)
        pj, pi = jj.astype(float), ii.astype(float)
        dj, di = tz[jj, ii], tx[jj, ii]
        vivant = np.ones(len(jj), bool)
        sortie[jj, ii] = True
        for _ in range(int(math.ceil(longueur / (0.5 * pas)))):
            pj += 0.5 * dj
            pi += 0.5 * di
            rj, ri = np.clip(np.rint(pj).astype(int), 0, H - 1), np.clip(np.rint(pi).astype(int), 0, W - 1)
            vivant &= eau[rj, ri] & (np.hypot(pj - jj, pi - ii) * pas <= longueur)
            sortie[rj[vivant], ri[vivant]] = True
    return sortie & eau


# ------------------------------------------------------------------------------------ zones de Best, cisaillement

def _comp(masque, mini=ZONE_MIN):
    return courant._sans_miettes(masque, mini=mini)


def _disque(r):
    r = max(int(math.ceil(r)), 1)
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def analyser(dom, debits, b, affluent, c=None):
    """Zones de Best, ligne de cisaillement, contre-courants et deux nappes, sur la grille du domaine `dom`.

    b : champ moyenné sur la verticale (ux, uz, et qx, qz, nut pour le traceur). Tout est rendu sur la grille entière.
    """
    m = dom["dom"]
    pas = dom["pas"][0]
    j0, i0, H2, W2 = dom["cadre"]
    cad = np.zeros_like(m)
    cad[j0:j0 + H2, i0:i0 + W2] = True
    a = courant.champ(dom, debits)
    ux, uz = np.where(m, b["ux"], 0.0), np.where(m, b["uz"], 0.0)
    v = np.hypot(ux, uz)
    ec = m & cad
    ref = float(np.percentile(v[ec], 98)) if ec.any() else 0.0
    retour = _comp(courant.zones_de_retour(dom, a, {"ux": ux, "uz": uz}) & m)
    if c is None:
        c = traceur(dom, dict(b, debits=debits), affluent) if affluent else np.zeros(m.shape)
    zones = {cle: np.zeros(m.shape, bool) for _, cle, _ in ZONES}
    force = np.zeros(m.shape)
    lent = np.zeros(m.shape, bool)
    info = {"apex": None}
    terre = ~dom["eau"]
    d_terre = ndimage.distance_transform_edt(~terre) * pas
    if affluent and ref > 0:
        pur_a, pur_m = m & (c >= PUR), m & (c <= 1 - PUR)
        pres_a = ndimage.binary_dilation(pur_a, structure=_disque(12.0 / pas))
        pres_m = ndimage.binary_dilation(pur_m, structure=_disque(12.0 / pas))
        cand = m & pres_a & pres_m & (d_terre <= 6.0)
        d_out = courant._distance_dans_l_eau(m, dom["sortie"] & m, 1e9) * pas
        if cand.any():
            etiq, n = ndimage.label(cand, structure=np.ones((3, 3)))
            moy = ndimage.mean(d_out, etiq, index=np.arange(1, n + 1))
            k = 1 + int(np.argmax(moy))
            apex = etiq == k
            aj, ai = [float(t.mean()) for t in np.nonzero(apex)]
            s_apex = float(moy[k - 1])
            s = s_apex - d_out                         # distance en aval de la pointe, le long de l'eau
            aval = m & (s > 0) & np.isfinite(s)
            w_aff = 2.0 * float(np.percentile(d_terre[pur_a & (s < 0)], 90)) if (pur_a & (s < 0)).any() else 0.0
            w_av = 2.0 * float(np.percentile(d_terre[aval & cad], 95)) if (aval & cad).any() else 2.0 * w_aff
            w_aff = max(w_aff, 2 * pas)
            dist_apex = np.hypot(np.arange(m.shape[0])[:, None] - aj, np.arange(m.shape[1])[None, :] - ai) * pas
            bief = aval & (s <= 3.0 * w_av)
            info = {"apex": [aj, ai], "largeur_affluent_m": w_aff, "largeur_aval_m": w_av, "s_apex": s_apex}
            # vitesse et direction de chaque courant entrant, loin en amont de la pointe
            fenetres = []
            for pur in (pur_a, pur_m):
                fen = pur & (s >= -3.0 * w_av) & (s <= -2.0 * w_av)
                if not fen.any():
                    fen = pur & (s >= -2.0 * w_av) & (s <= -1.0 * w_av)
                fenetres.append(fen)
            v_entrees = [float(v[f].mean()) for f in fenetres if f.any()]
            entrees = []
            for nom_e, fen in zip(("affluent", "principal"), fenetres):
                if not fen.any():
                    continue
                longueur = max(float(s[fen].max() - s[fen].min()), pas)
                dx_, dz_ = float(ux[fen].mean()), float(uz[fen].mean())
                entrees.append({"nom": nom_e, "cap_deg": round((math.degrees(math.atan2(dx_, -dz_)) + 360) % 360, 1),
                                "section_m2": round(float(dom["h"][fen].sum()) * pas * pas / longueur, 1),
                                "direction": [dx_, dz_]})
            info_entrees = entrees
            v_ent = min(v_entrees) if v_entrees else ref
            # 1. stagnation : eau collée à la pointe, bien plus lente que les deux courants qui arrivent
            lente = m & (v < 0.25 * v_ent)
            et2, n2 = ndimage.label(lente, structure=np.ones((3, 3)))
            touche = np.unique(et2[ndimage.binary_dilation(apex, structure=np.ones((3, 3))) & lente])
            stag = np.isin(et2, touche[touche > 0]) & (dist_apex <= w_aff)
            zones["stagnation"] = _comp(stag, mini=courant.ZONE_MIN_MAILLES)
            # 3. décollement : contre-courant collé à une berge dans le bief en aval de la jonction
            et3, n3 = ndimage.label(retour, structure=np.ones((3, 3)))
            for k3 in range(1, n3 + 1):
                z3 = et3 == k3
                if (z3 & bief).sum() >= 0.5 * z3.sum() and (ndimage.binary_dilation(z3, iterations=2) & terre).any():
                    zones["decollement"] |= z3
            # 4. vitesse maximale dans le bief de confluence
            if bief.any():
                vmx = float(np.percentile(v[bief], 99))
                zones["vitesse_max"] = _comp(bief & (v >= 0.9 * vmx))
            # 5. cisaillement : interface de mélange des deux eaux, là où la vitesse change à travers le courant
            sig = 1.0
            vx, vz = _lisse(ux, m, sig), _lisse(uz, m, sig)
            dvx_dz, dvx_dx = np.gradient(vx, pas)
            dvz_dz, dvz_dx = np.gradient(vz, pas)
            t = np.maximum(v, 1e-30)
            nx_, nz_ = -uz / t, ux / t
            gx = nx_ * dvx_dx + nz_ * dvx_dz            # dérivée du vecteur vitesse à travers le courant
            gz = nx_ * dvz_dx + nz_ * dvz_dz
            S = np.hypot(gx, gz) * 10.0 / ref           # relatif : vitesse de référence par dizaine de mètres
            interieur = ndimage.binary_erosion(m, structure=np.ones((3, 3)))
            bande = m & interieur & (c >= MELANGE_BAS) & (c <= MELANGE_HAUT) & (v >= 0.1 * ref) & (s > -w_aff)
            if bande.any():
                bande &= S >= 0.1 * float(np.percentile(S[bande], 99))
                bande = _comp(bande)
            force = np.where(bande, S, 0.0)
            if bande.any():
                vloc = _lisse(v, bande, 3.0)
                lent = bande & (v < vloc)
            zones["cisaillement"] = bande.copy()
            # 2. déviation : eau pure de chaque rivière qui tourne en entrant dans la jonction
            dev = np.zeros(m.shape, bool)
            for pur, fen in zip((pur_a, pur_m), fenetres):
                if not fen.any():
                    continue
                dx_, dz_ = ux[fen].mean(), uz[fen].mean()
                nn = math.hypot(dx_, dz_)
                cosang = (ux * dx_ + uz * dz_) / np.maximum(v * nn, 1e-30)
                dev |= pur & (dist_apex <= 1.5 * w_av) & (s <= w_aff) & (v >= 0.25 * ref) & (cosang < math.cos(math.radians(10)))
            zones["deviation"] = _comp(dev & ~zones["stagnation"])
            # 6. récupération : en aval du décollement, sur deux largeurs
            if zones["decollement"].any():
                s_fin = float(s[zones["decollement"]].max())
                zones["recuperation"] = _comp(aval & (s > s_fin) & (s <= s_fin + 2.0 * w_av) & ~bande)
            info.update({"s": s, "entrees": info_entrees})
    # deux nappes
    manning = courant.MANNING
    f_mi = facteur_profil(np.where(m, dom["h"], 1.0), manning, ZETA_MI)
    f_fd = facteur_profil_au_ras(np.where(m, dom["h"], 1.0), manning, Z_FOND_M)
    f_su = facteur_profil(np.where(m, dom["h"], 1.0), manning, ZETA_SURFACE)
    bx, bz, delta = direction_au_fond(ux, uz, dom["h"], m, pas)
    bulle = decollement_au_fond(dom["z"], m, ux, uz, pas) & ~retour
    t = np.maximum(v, 1e-30)
    fx = np.where(bulle, -ux / t, bx)
    fz = np.where(bulle, -uz / t, bz)
    v_mi = np.where(m, f_mi * v, 0.0)
    v_fond = np.where(m, np.where(bulle, RETOUR_FOND_REL * v, f_fd * v), 0.0)
    # remontée : convergence de l'eau du fond dans une zone de décollement
    remontee = False
    if zones["decollement"].any():
        dgx = np.gradient(v_fond * fx, pas, axis=1) + np.gradient(v_fond * fz, pas, axis=0)
        remontee = bool(dgx[zones["decollement"]].mean() < 0)
    return {"zones": zones, "retour": retour, "bulle": bulle, "traceur": c, "cisaillement_force": force,
            "cisaillement_lent": lent, "v": v, "reference": ref, "ux": ux, "uz": uz, "fx": fx, "fz": fz,
            "v_mi": v_mi, "v_fond": v_fond, "v_surf": np.where(m, f_su * v, 0.0), "deviation_fond": delta, "remontee": remontee, "info": info}


# ------------------------------------------------------------------------------------------------ sorties

TEXTES = {
    "methode": {"fr": "Calcul d'écoulement en deux dimensions sur le fond relevé, avec un modèle de turbulence, non calé ; "
                      "mi-hauteur et fond déduits de profils classiques ; tendance, pas une mesure.",
                "en": "Two-dimensional flow calculation over the surveyed bed, with a turbulence model, not calibrated; "
                      "mid-depth and bed layers from standard profiles; a trend, not a measurement."},
    "turbulence": {
        "modele": {"fr": "Modèle k-epsilon moyenné sur la verticale (Rastogi et Rodi, 1978).",
                   "en": "Depth-averaged k-epsilon model (Rastogi and Rodi, 1978)."},
        "pourquoi": {"fr": "Il tient compte à la fois de la turbulence née du fond et de celle née de la rencontre des "
                           "deux courants, qui domine à une confluence.",
                     "en": "It accounts both for turbulence from the riverbed and for turbulence from the two flows "
                           "meeting, which dominates at a confluence."}},
    "zones": {
        "stagnation": ({"fr": "Stagnation", "en": "Stagnation"},
                       {"fr": "Eau presque arrêtée au bout de la pointe, là où les deux rivières se rencontrent.",
                        "en": "Almost still water at the tip of the point, where the two rivers meet."}),
        "deviation": ({"fr": "Déviation", "en": "Deflection"},
                      {"fr": "Chaque rivière tourne pour laisser passer l'autre en entrant dans la jonction.",
                       "en": "Each river bends to make room for the other as it enters the junction."}),
        "decollement": ({"fr": "Décollement", "en": "Separation"},
                        {"fr": "Le courant quitte la berge en aval de la jonction et laisse un tourbillon de retour.",
                         "en": "The flow leaves the bank below the junction, leaving a back eddy."}),
        "vitesse_max": ({"fr": "Vitesse maximale", "en": "Maximum velocity"},
                        {"fr": "Là où l'eau des deux rivières, réunie et resserrée, va le plus vite.",
                         "en": "Where the combined, squeezed flow of both rivers runs fastest."}),
        "cisaillement": ({"fr": "Cisaillement", "en": "Shear layer"},
                         {"fr": "Bande où l'eau rapide frotte l'eau lente : remous, nourriture qui passe.",
                          "en": "Band where fast water rubs against slow water: eddies, food drifting past."}),
        "recuperation": ({"fr": "Récupération", "en": "Flow recovery"},
                         {"fr": "Plus en aval, le courant se remet d'aplomb sur toute la largeur.",
                          "en": "Further down, the flow evens out again across the channel."})},
    "absente": {"fr": "pas trouvée dans ce cadre pour cette situation", "en": "not found in this frame for this flow"},
    "cisaillement": {"fr": "Ligne de cisaillement : là où la Meuse rapide frotte la Sambre plus lente ; le côté lent est "
                           "marqué, c'est là que le poisson se poste pour taper ce qui passe.",
                     "en": "Shear line: where the fast Meuse rubs against the slower Sambre; the slow side is marked, "
                           "where fish hold to strike whatever drifts past."},
    "retour_oui": {"fr": "Contre-courants trouvés par le calcul ou derrière une cassure du fond ; ils restent en place "
                         "quand le frottement et la turbulence supposés changent.",
                   "en": "Return currents found by the calculation or behind a drop in the bed; they stay put when "
                         "the assumed friction and turbulence change."},
    "retour_non": {"fr": "Le calcul ne trouve aucun contre-courant notable dans ce cadre : l'eau ralentit le long de la "
                         "ligne de cisaillement et derrière la pointe, sans repartir vers l'amont.",
                   "en": "The calculation finds no notable return current in this frame: the water slows along the "
                         "shear line and behind the point, without flowing back upstream."},
    "retour_cassure_seul": {
        "fr": "Le calcul d'écoulement ne trouve aucun contre-courant notable ; ceux dessinés sont au fond, juste derrière "
              "une cassure du relevé (bout de la pointe, talus) : règle tirée de la littérature, supposée.",
        "en": "The flow calculation finds no notable return current; those shown are near the bed, just behind a drop "
              "in the surveyed bed (tip of the point, banks): a rule from the literature, assumed."},
    "source": {"fr": "Zones de confluence d'après Best (1987) ; turbulence : k-epsilon moyenné de Rastogi et Rodi "
                     "(1978) ; spirale au fond : Engelund (1974).",
               "en": "Confluence zones after Best (1987); turbulence: depth-averaged k-epsilon of Rastogi and Rodi "
                     "(1978); bed spiral flow: Engelund (1974)."},
    "nappes": {"fr": {"mi": "mi-hauteur", "fond": "fond", "surface": "surface"}, "en": {"mi": "mid-depth", "fond": "bed", "surface": "surface"}},
}


def _vmax_commun(res):
    return max([float(np.percentile(s["v_mi"][s["eau"]], 99.5)) for s in res["cas"] if s["eau"].any()], default=1.0)


def ecrire_images(res, dossier):
    """courant_mi.png, courant_fond.png, courant.png (= mi), courant_zones.png, cisaillement.png (CONTRAT_V2)."""
    from PIL import Image
    os.makedirs(dossier, exist_ok=True)
    vmax = max(_vmax_commun(res), 1e-30)
    forces = [s["cisaillement_force"][s["cisaillement_force"] > 0] for s in res["cas"]]
    fmax = max([float(np.percentile(f, 99)) for f in forces if f.size], default=1.0)
    mi, fd, zo, ci, su = [], [], [], [], []
    surface = all("v_surf" in s for s in res["cas"])
    codes = {cle: code for _, cle, code in ZONES}
    for s in res["cas"]:
        e = s["eau"]
        for vx, vz, vv, liste in ((s["ux"], s["uz"], s["v_mi"], mi), (s["fx"], s["fz"], s["v_fond"], fd)) + (((s["ux"], s["uz"], s["v_surf"], su),) if surface else ()):
            n = np.hypot(vx, vz)
            ok = e & (n > 1e-12)
            r = np.where(ok, np.rint(128 + 127 * vx / np.maximum(n, 1e-30)), 128)
            g = np.where(ok, np.rint(128 + 127 * vz / np.maximum(n, 1e-30)), 128)
            bl = np.where(e, 1 + np.rint(254 * np.clip(vv / vmax, 0.0, 1.0)), 0)   # proportionnelle à la vitesse
            liste.append(np.dstack([r, g, bl]).astype(np.uint8))
        zr = np.array([0, 85, 170, 255], dtype=np.uint8)[s["classe"]]
        zg = np.where(e, np.array([0, 128, 255], dtype=np.uint8)[s["type"]], 0)
        zb = np.zeros(e.shape, np.uint8)
        for cle in reversed(PRIORITE):
            zb[s["zones"][cle] & e] = codes[cle]
        zo.append(np.dstack([zr, zg, zb]).astype(np.uint8))
        f = s["cisaillement_force"]
        cr = np.where(f > 0, 1 + np.rint(254 * np.sqrt(np.clip(f / fmax, 0.0, 1.0))), 0)
        cg = np.where((f > 0) & s["cisaillement_lent"], 255, 0)
        ci.append(np.dstack([cr, cg, np.zeros_like(cr)]).astype(np.uint8))
    ve, echelles = [], None
    if all("w_b" in s for s in res["cas"]):
        wmax = max([float(np.percentile(np.abs(s["w_b"][s["eau"]]), 99.5)) for s in res["cas"] if s["eau"].any()], default=1e-3)
        wtmax = max([float(np.percentile(s["w_t"][s["eau"]], 99.5)) for s in res["cas"] if s["eau"].any()], default=1e-3)
        tlmax = 60.0
        for s in res["cas"]:
            e = s["eau"]
            r = np.where(e, np.rint(128 + 127 * np.clip(s["w_b"] / max(wmax, 1e-6), -1, 1)), 128)
            g = np.where(e, 1 + np.rint(254 * np.clip(s["w_t"] / max(wtmax, 1e-6), 0, 1)), 0)
            b = np.where(e, 1 + np.rint(254 * np.clip(s["t_l"] / tlmax, 0, 1)), 0)
            ve.append(np.dstack([r, g, b]).astype(np.uint8))
        echelles = {"png": "courant_vertical.png", "w_max_m_s": round(wmax, 5), "wt_max_m_s": round(wtmax, 5), "tl_max_s": tlmax,
                    "v_max_m_s": round(vmax, 4), "manning": courant.MANNING,
                    "codage": "R = 128 + 127 x w / w_max (w : vitesse verticale moyenne au fond, positive vers le haut) ; "
                              "G = 1 + 254 x wt / wt_max (agitation verticale, racine de 2k/3) ; B = 1 + 254 x tl / tl_max "
                              "(durée de vie des tourbillons, 0,3 k / epsilon) ; 4 panneaux, un par situation"}
    for nom, liste in (("courant_mi.png", mi), ("courant_fond.png", fd), ("courant_zones.png", zo),
                       ("cisaillement.png", ci)) + ((("courant_vertical.png", ve),) if ve else ()) + ((("courant_surface.png", su),) if su else ()):
        Image.fromarray(np.vstack(liste), "RGB").save(os.path.join(dossier, nom), optimize=True)
    shutil.copyfile(os.path.join(dossier, "courant_mi.png"), os.path.join(dossier, "courant.png"))
    return echelles


def bloc_json_v2(res, criteres, tab, niveau_eau, controles, plus=None):
    """courant.json : format du contrat V1 complété (CONTRAT_V2). Aucun chiffre dans les textes de la couche."""
    zb = []
    for i, cle, _ in ZONES:
        nom, explique = TEXTES["zones"][cle]
        zb.append({"id": i, "cle": cle, "nom": nom, "explique": explique,
                   "trouvee": {s["id"]: bool((s["zones"][cle] & s["eau"]).any()) for s in res["cas"]}})
    retours = {s["id"]: int(((s["type"] == 1) & s["eau"]).sum()) for s in res["cas"]}
    trouves = bool(sum(retours.values()) > 0)
    d = {"niveau": "B", "situations": tab.get("situations", []), "methode": TEXTES["methode"],
         "pour_aller_plus_loin": courant.TEXTES["plus_loin"], "niveau_eau": niveau_eau,
         "controle": {"par_situation": controles},
         "mot": courant.TEXTES["mot"], "info": courant.TEXTES["info"],
         "niveau_dit": {"fr": "Niveau B : calcul d'écoulement en deux dimensions avec modèle de turbulence, non calé.",
                        "en": "Level B: two-dimensional flow calculation with a turbulence model, not calibrated."},
         "classes": courant.TEXTES["classes"], "types": courant.TEXTES["types"],
         "intensite": {"echelle": "proportionnelle à la vitesse calculée : B = 1 + 254 x vitesse / vitesse de "
                                  "référence (centile 99,5 de la mi-hauteur, toutes situations) ; une seule échelle pour "
                                  "toutes les nappes (la surface, plus rapide, est plafonnée à cette référence) et les quatre situations ; 1 = eau immobile ; pas de renormalisation "
                                  "par situation : la grosse crue va nettement plus vite que l'étiage",
                       "fonction": "lineaire"},
         "nappes": ["mi", "fond"] + (["surface"] if all("v_surf" in s for s in res["cas"]) else []), "nappes_nom": TEXTES["nappes"],
         "turbulence": TEXTES["turbulence"], "zones_best": zb, "zone_absente": TEXTES["absente"],
         "cisaillement": {"note": TEXTES["cisaillement"]},
         "contre_courants": {"trouves": trouves, "note": TEXTES["retour_oui" if trouves else "retour_non"],
                             "pixels_par_situation": retours},
         "source_scientifique": TEXTES["source"],
         "criteres": criteres}
    d.update(plus or {})
    return d


def _fond_gris(ax, prof):
    ax.set_facecolor("#e9e4d8")
    ax.imshow(prof, cmap="Greys", vmin=-4, vmax=np.nanmax(prof) * 1.9, interpolation="nearest")


def apercu_nappe(prof, s, nappe, chemin, vmax, langue="fr"):
    """Lignes de courant d'une nappe : épaisseur et couleur selon l'intensité (échelle commune), contre-courants
    teintés, ligne de cisaillement en nuage de points (côté lent en orange)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    H2, W2 = prof.shape
    e = s["eau"]
    vx, vz, vv = (s["ux"], s["uz"], s["v_mi"]) if nappe == "mi" else (s["fx"], s["fz"], s["v_fond"])
    inten = np.clip(vv / vmax, 0, 1)
    fig = plt.figure(figsize=(W2 * 4 / 100, H2 * 4 / 100 + 0.9), dpi=100)
    ax = fig.add_axes([0, 0, 1, H2 * 4 / (H2 * 4 + 90)])
    _fond_gris(ax, prof)
    teinte = np.zeros((H2, W2, 4))
    teinte[(s["type"] == 2) & e] = (0.10, 0.55, 0.85, 0.45)
    teinte[(s["type"] == 1) & e] = (0.80, 0.15, 0.75, 0.75)
    ax.imshow(teinte, interpolation="nearest")
    u = np.where(e, vx, np.nan)
    w = np.where(e, vz, np.nan)
    ax.streamplot(np.arange(W2), np.arange(H2), u, w, density=(2.2 * W2 / 260, 2.2 * H2 / 260),
                  color=np.where(e, inten, 0), cmap="YlOrRd", norm=matplotlib.colors.Normalize(0.0, 0.9),
                  linewidth=np.where(e, 0.35 + 2.8 * inten, 0.35), arrowsize=0.9, minlength=0.04)
    f = s["cisaillement_force"]
    jj, ii = np.nonzero(f > 0)
    if len(jj):
        rng = np.random.default_rng(1)
        garde = rng.random(len(jj)) < np.sqrt(f[jj, ii] / max(float(f.max()), 1e-30))
        lent = s["cisaillement_lent"][jj, ii]
        ax.scatter(ii[garde & ~lent], jj[garde & ~lent], s=2.0, c="#1d3557", linewidths=0)
        ax.scatter(ii[garde & lent], jj[garde & lent], s=2.5, c="#ff7f11", linewidths=0)
    ax.set_xlim(-0.5, W2 - 0.5)
    ax.set_ylim(H2 - 0.5, -0.5)
    ax.set_axis_off()
    sit = courant.TEXTES["situations"][langue].get(s["id"], s["id"])
    fig.text(0.012, 0.975, f"Courant — tendance — {sit} — {TEXTES['nappes'][langue][nappe]}", fontsize=13,
             weight="bold", va="top")
    fig.text(0.012, 0.93, "Flèches épaisses et rouges = ça tire ; fines et jaunes = calme (même échelle pour les deux "
             "nappes et les quatre situations).", fontsize=8.5, va="top")
    lg = [Line2D([0], [0], color="#ffffb2", lw=0.8, label="calme"), Line2D([0], [0], color="#fd8d3c", lw=1.8, label="moyen"),
          Line2D([0], [0], color="#bd0026", lw=2.8, label="ça tire"),
          Line2D([0], [0], marker="o", color="w", markerfacecolor="#ff7f11", markersize=5, label="cisaillement, côté lent"),
          Line2D([0], [0], marker="o", color="w", markerfacecolor="#1d3557", markersize=5, label="cisaillement, côté rapide")]
    if ((s["type"] == 1) & e).any():
        lg.append(Patch(color=(0.80, 0.15, 0.75, 0.75), label="contre-courant"))
    if ((s["type"] == 2) & e).any():
        lg.append(Patch(color=(0.10, 0.55, 0.85, 0.45), label="abritée ou morte"))
    fig.legend(handles=lg, loc="upper right", ncol=4, fontsize=8, frameon=False, bbox_to_anchor=(0.995, 0.905))
    fig.savefig(chemin, dpi=100, facecolor="white")
    plt.close(fig)


COULEURS_ZONES = {"stagnation": "#e63946", "deviation": "#2a9d8f", "decollement": "#9b5de5",
                  "vitesse_max": "#f4a261", "cisaillement": "#1d3557", "recuperation": "#90be6d"}


def apercu_zones(prof, s, chemin, langue="fr"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import to_rgba
    from matplotlib.patches import Patch
    H2, W2 = prof.shape
    e = s["eau"]
    fig = plt.figure(figsize=(W2 * 4 / 100, H2 * 4 / 100 + 0.9), dpi=100)
    ax = fig.add_axes([0, 0, 1, H2 * 4 / (H2 * 4 + 90)])
    _fond_gris(ax, prof)
    teinte = np.zeros((H2, W2, 4))
    for cle in reversed(PRIORITE):
        teinte[s["zones"][cle] & e] = to_rgba(COULEURS_ZONES[cle], 0.65)
    teinte[(s["type"] == 1) & e] = to_rgba("#ff006e", 0.9)
    ax.imshow(teinte, interpolation="nearest")
    ax.streamplot(np.arange(W2), np.arange(H2), np.where(e, s["ux"], np.nan), np.where(e, s["uz"], np.nan),
                  density=(1.4 * W2 / 260, 1.4 * H2 / 260), color="#555555", linewidth=0.5, arrowsize=0.6)
    ax.set_xlim(-0.5, W2 - 0.5)
    ax.set_ylim(H2 - 0.5, -0.5)
    ax.set_axis_off()
    sit = courant.TEXTES["situations"][langue].get(s["id"], s["id"])
    fig.text(0.012, 0.975, f"Zones de confluence (Best, 1987) — {sit}", fontsize=13, weight="bold", va="top")
    absentes = [TEXTES["zones"][c][0][langue] for _, c, _ in ZONES if not (s["zones"][c] & e).any()]
    fig.text(0.012, 0.93, "Pas trouvées dans ce cadre : " + (", ".join(absentes) if absentes else "aucune"),
             fontsize=8.5, va="top")
    lg = [Patch(color=COULEURS_ZONES[c], label=TEXTES["zones"][c][0][langue]) for _, c, _ in ZONES
          if (s["zones"][c] & e).any()]
    if ((s["type"] == 1) & e).any():
        lg.append(Patch(color="#ff006e", label="contre-courant"))
    fig.legend(handles=lg, loc="upper right", ncol=4, fontsize=8, frameon=False, bbox_to_anchor=(0.995, 0.905))
    fig.savefig(chemin, dpi=100, facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------------------------------- post-traitement

def geometrie_confluence(info, debits, affluent):
    """Angle de jonction (entre les directions des deux courants entrants, loin en amont), sections mesurées sur le
    relevé, rapport des débits et rapport de quantité de mouvement Mr = (Qa Ua) / (Qp Up), U = Q / section."""
    e = {x["nom"]: x for x in info.get("entrees", [])}
    if "affluent" not in e or "principal" not in e:
        return None
    da, dp = np.array(e["affluent"]["direction"]), np.array(e["principal"]["direction"])
    ang = math.degrees(math.acos(float(np.clip(da @ dp / (np.linalg.norm(da) * np.linalg.norm(dp)), -1, 1))))
    principal = [n for n in debits if n != affluent][0]
    qa, qp = float(debits[affluent]), float(debits[principal])
    aa, ap = e["affluent"]["section_m2"], e["principal"]["section_m2"]
    return {"angle_jonction_deg": round(ang, 1), "section_affluent_m2": aa, "section_principal_m2": ap,
            "q_affluent_sur_total": round(qa / (qa + qp), 3), "q_affluent_sur_principal": round(qa / qp, 3),
            "rapport_quantite_mouvement": round((qa * qa / aa) / (qp * qp / ap), 3),
            "largeur_affluent_m": round(info["largeur_affluent_m"], 1), "largeur_aval_m": round(info["largeur_aval_m"], 1)}


def post_traitement(domF, dom2, cas, travail, sortie, affluent, tab, niveau_eau):
    geo = {"fin": {"cadre": domF["cadre"], "bloc": domF["bloc"]}, "gros": {"cadre": dom2["cadre"], "bloc": dom2["bloc"]}}
    eauF, eau2 = domF["dom"], dom2["dom"]
    j0, i0, H2, W2 = dom2["cadre"]
    c = (slice(j0, j0 + H2), slice(i0, i0 + W2))
    ec = eau2[c]
    sorties, crit, controles, details = [], [], [], {}
    for ident, debits in cas:
        z = np.load(os.path.join(travail, f"champ_{ident}.npz"))
        base = {k: z[k] for k in z.files}
        base["debits"] = debits
        with open(os.path.join(travail, f"info_{ident}.json"), encoding="utf-8") as fh:
            info = json.load(fh)
        a2 = courant.champ(dom2, debits)

        def vers2(t):
            return fine_vers_2m(t, eauF, geo, eau2)

        def retour2(uxF, uzF):
            return _comp(courant.zones_de_retour(dom2, a2, {"ux": vers2(uxF), "uz": vers2(uzF)}) & eau2)[c]

        r0 = retour2(base["ux"], base["uz"])
        ok = bool(info["stable"] and abs(info["debit_sortant"] / info["debit_entrant"] - 1) < 0.02
                  and abs(info["sortant_cadre"] / info["entrant_cadre"] - 1) < 0.02)
        s_crit = {k: info[k] for k in ("id", "stable", "etabli", "residu", "secondes", "nut_borne_mailles",
                                       "debit_entrant", "debit_sortant", "entrant_cadre", "sortant_cadre")}
        s_crit["retour_pixels"] = int(r0.sum())
        for cle, f, t in SENSIBILITE:
            zz = np.load(os.path.join(travail, f"sens_{ident}_{cle}.npz"))
            me = courant.meme_endroit(r0, retour2(zz["ux"], zz["uz"]))
            s_crit[cle] = {**info[cle], **me}
            ok = ok and info[cle]["stable"] and me["ok"]
        s_crit["ok"] = bool(ok)
        crit.append(s_crit)
        controles.append({"id": ident, "debit_entrant": round(info["debit_entrant"], 2),
                          "debit_sortant": round(info["debit_sortant"], 2),
                          "entrant_cadre": round(info["entrant_cadre"], 2), "sortant_cadre": round(info["sortant_cadre"], 2),
                          "ecart_pct": round(100 * abs(info["debit_sortant"] / info["debit_entrant"] - 1), 3)})
        cF = traceur(domF, base, affluent)
        ch2 = {"ux": vers2(base["ux"]), "uz": vers2(base["uz"]), "nut": vers2(base["nut"])}
        an = analyser(dom2, debits, ch2, affluent, c=vers2(cF))
        # classes et types : même règle que courant.py (abris compris), contre-courants du calcul + bulles au fond
        zq = np.zeros(eau2.shape)
        r1 = courant.calculer(dom2, [(ident, debits)], champs_b={ident: {"ux": an["ux"], "uz": an["uz"], "qx": zq,
                                                                         "qz": zq}})["cas"][0]
        typ = r1["type"].copy()
        typ[(an["bulle"][c]) & ec] = 1
        w_b, w_t, t_l = mouvement_vertical(dom2["z"], eau2, an["ux"], an["uz"], vers2(base["k"]), vers2(base["e"]), dom2["pas"][0])
        vmi = an["v_mi"][c]
        ref = float(np.percentile(vmi[ec], 98))
        classe = np.zeros(ec.shape, np.uint8)
        classe[ec] = 1 + (vmi[ec] >= courant.SEUIL_MOYEN * ref) + (vmi[ec] >= courant.SEUIL_TIRE * ref)
        v = np.maximum(an["v"][c], 1e-30)
        bouge = ec & (an["v"][c] > 1e-9)
        sorties.append({"id": ident, "eau": ec, "ux": np.where(bouge, an["ux"][c] / v, 0.0),
                        "uz": np.where(bouge, an["uz"][c] / v, 0.0), "fx": an["fx"][c], "fz": an["fz"][c],
                        "v_mi": vmi, "v_fond": an["v_fond"][c], "v_surf": an["v_surf"][c], "classe": classe, "type": typ,
                        "zones": {k: m_[c] & ec for k, m_ in an["zones"].items()},
                        "cisaillement_force": np.where(ec, an["cisaillement_force"][c], 0.0),
                        "cisaillement_lent": an["cisaillement_lent"][c] & ec, "traceur": an["traceur"][c],
                        "w_b": np.where(ec, w_b[c], 0.0), "w_t": np.where(ec, w_t[c], 0.0), "t_l": np.where(ec, t_l[c], 0.0)})
        f = sorties[-1]["cisaillement_force"] > 0
        lent = sorties[-1]["cisaillement_lent"]
        tr = an["traceur"][c]
        det = {"geometrie": geometrie_confluence(an["info"], debits, affluent),
               "zones_pixels": {k: int(sorties[-1]["zones"][k].sum()) for k in sorties[-1]["zones"]},
               "retour_calcul_pixels": int(((r1["type"] == 1) & ec).sum()),
               "retour_cassure_pixels": int((an["bulle"][c] & ec & ~(r1["type"] == 1)).sum()),
               "cisaillement_pixels": int(f.sum()),
               "cote_lent_part_affluent": round(float(tr[f & lent].mean()), 3) if (f & lent).any() else None,
               "cote_rapide_part_affluent": round(float(tr[f & ~lent].mean()), 3) if (f & ~lent).any() else None,
               "deviation_fond_moyenne_deg": round(float(np.degrees(an["deviation_fond"][c][ec]).mean()), 1),
               "deviation_fond_p95_deg": round(float(np.percentile(np.degrees(an["deviation_fond"][c][ec]), 95)), 1),
               "fond_sur_mi_median": round(float(np.median((an["v_fond"][c] / np.maximum(vmi, 1e-30))[bouge])), 3),
               "remontee": an["remontee"]}
        if "s" in an["info"]:
            s_ = an["info"]["s"]
            wd = an["info"]["largeur_aval_m"]
            sec = eau2 & (np.abs(s_ - wd) <= 2.0)
            det["part_largeur_eau_affluent_a_une_largeur_aval"] = round(float((an["traceur"][sec] >= 0.5).mean()), 3) \
                if sec.any() else None
        details[ident] = det
        print(ident, "critères", "ok" if ok else "REFUSÉ", det, flush=True)
    res = {"cas": sorties, "eau": ec}
    retenu = bool(all(s["ok"] for s in crit))
    criteres = {"maille_m": round(domF["pas"][0], 3), "prolongement_m": domF["prolongement"],
                "manning_suppose": courant.MANNING, "turbulence": "k-epsilon moyenné (Rastogi et Rodi 1978)",
                "traversees": TRAVERSEES, "traversees_sensibilite": TRAVERSEES_SENSIBILITE,
                "criteres": {"debit": "sortant = entrant à 2 % près, aux bouts du domaine et aux bords du cadre",
                             "stable": "calcul allé au bout, vitesses finies et bornées",
                             "retour": "zones de retour du cadre (grille 2 m) : 60 % de chacune à moins de 4 m de l'autre "
                                       "quand le frottement ou le coefficient de turbulence change de -30 % et +30 %"},
                "situations": crit, "retenu": retenu}
    with open(os.path.join(travail, "criteres.json"), "w", encoding="utf-8") as fh:
        json.dump(criteres, fh, ensure_ascii=False, indent=1)
    resume = {"retenu": retenu, "maille_m": criteres["maille_m"],
              "situations": [{"id": s["id"], "ok": s["ok"], "residu": s["residu"], "retour_pixels": s["retour_pixels"],
                              **{k: s[k]["recouvrement"] for k, _, _ in SENSIBILITE}} for s in crit]}
    os.makedirs(sortie, exist_ok=True)
    vertical = ecrire_images(res, sortie)
    prof = np.where(ec, dom2["h"][c], np.nan)
    vmax = _vmax_commun(res)
    for s in sorties:
        for nappe in ("mi", "fond"):
            apercu_nappe(prof, s, nappe, os.path.join(sortie, f"apercu_{s['id']}_{nappe}.png"), vmax)
        apercu_zones(prof, s, os.path.join(sortie, f"apercu_{s['id']}_zones.png"))
    plus = {"maille_calcul_m": criteres["maille_m"], "debits_m3s": {i: d for i, d in cas},
            "detail_par_situation": details, "remontee": {i: details[i]["remontee"] for i in details},
            "grille": {"W2": W2, "H2": H2}}
    if vertical:
        plus["vertical"] = vertical
    d = bloc_json_v2(res, resume, tab, niveau_eau, controles, plus)
    calc = {i: details[i]["retour_calcul_pixels"] for i in details}
    cass = {i: details[i]["retour_cassure_pixels"] for i in details}
    d["contre_courants"].update({"pixels_calcul_ecoulement": calc, "pixels_fond_derriere_cassure": cass})
    if d["contre_courants"]["trouves"] and not any(calc.values()):
        d["contre_courants"]["note"] = TEXTES["retour_cassure_seul"]
    with open(os.path.join(sortie, "courant.json"), "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    return res, d


def main(argv=None):
    a = arguments(argv)
    import situations
    t0 = time.time()
    domF, dom2 = lire_domaines(a)
    print("domaine fin :", int(domF["dom"].sum()), "mailles de", round(domF["pas"][0], 2), "m ; grille 2 m :",
          int(dom2["dom"].sum()), flush=True)
    tab = situations.situations(a.historique)
    cas = list(situations.debits_des_situations(tab).items())
    affluent = a.affluent or min(cas[0][1], key=lambda n: sum(q[n] for _, q in cas))
    if not a.reprendre:
        calculer_tout(domF, cas, a.travail, processus=a.processus)
    if a.calcul_seul:
        return
    manque = [i for i, _ in cas if not os.path.exists(os.path.join(a.travail, f"info_{i}.json"))]
    if manque:
        sys.exit(f"Calcul inachevé pour {manque} : relancer sans --reprendre (il reprend où il s'est arrêté).")
    note = {"fr": "Niveau d'eau gardé identique dans les quatre situations.",
            "en": "Same water level kept for all four situations."}
    niveau_eau = {"valeur_m_dng": a.niveau_eau, "note": note}
    if a.note_niveau:
        with open(a.note_niveau, encoding="utf-8") as fh:
            nn = json.load(fh)
        niveau_eau = {"valeur_m_dng": a.niveau_eau, "note": {"fr": nn["fr"], "en": nn["en"]}}
        if nn.get("mesures"):
            niveau_eau["mesures"] = nn["mesures"]
    post_traitement(domF, dom2, cas, a.travail, a.sortie, affluent, tab, niveau_eau)
    print("fini en", round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()
