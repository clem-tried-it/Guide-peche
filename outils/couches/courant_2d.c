/* courant_2d.c — petit calcul 2D de type Saint-Venant, à toit rigide, pour la couche « Courant » (niveau B).
 *
 * Compilation (faite par courant.py) :
 *     gcc -O3 -march=native -shared -fPIC -o courant_2d.so courant_2d.c -lm
 *
 * Grille décalée de pas dx (vers l'est) et dz (vers le sud), W colonnes et H lignes, indice k = j*W + i :
 *     u[k] : vitesse à travers la face est de la maille (j, i), positive vers l'est (m/s) ;
 *     v[k] : vitesse à travers la face sud, positive vers le sud (m/s) ;
 *     p[k] : pression au centre de la maille (g fois la dénivelée de la surface), en m2/s2.
 *
 * Équations (la profondeur h est fixe : niveau de l'eau moins fond relevé ; la surface est supposée plate,
 * ce qui est juste quand le nombre de Froude est petit, comme ici) :
 *     du/dt + u du/dx + v du/dz = - dp/dx - g n2 |U| u / R^(4/3)      (frottement de Manning, R = rayon hydraulique)
 *     dv/dt + u dv/dx + v dv/dz = - dp/dz - g n2 |U| v / R^(4/3)
 *     dp/dt = - (c2 / h) (div(h U) - source)                           (compressibilité artificielle, célérité c)
 * À l'état établi, div(h U) = source : le débit est conservé, et le résultat ne dépend plus de c.
 *
 * Mélange turbulent : viscosité d'Elder, nu = melange x u* x h, avec u* = n racine(g) |U| / R^(1/6) (vitesse de
 * frottement) ; « melange » est un coefficient supposé (de l'ordre de 0,2 à 1 dans les rivières), 0 pour s'en passer.
 * Schéma : advection amont, frottement implicite, pression « avant-arrière », viscosité explicite.
 *     ordre = 1 : amont d'ordre un, très robuste, mais il lisse les tourbillons (trop de mélange) ;
 *     ordre = 2 : amont d'ordre deux à pente limitée (limiteur « MC »), bien moins de mélange : les remous derrière
 *                 les obstacles apparaissent, et l'écoulement peut battre (on livre alors sa moyenne dans le temps).
 * Berges : aucun débit à travers, glissement libre le long.
 * Entrées : le débit de chaque bras est une source répartie dans sa bande d'entrée (src, en m3/s par maille).
 * Sortie : p = 0 dans la bande de sortie (puits).
 *
 * Le domaine doit rester à deux mailles au moins des bords du tableau (courant.py ajoute cette marge).
 * Renvoie 0 si le calcul va au bout, 1 s'il diverge (valeur non finie ou vitesse absurde), 2 si pas_max est atteint.
 */
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define G 9.81
#define COLONNES_JOURNAL 5 /* temps, pas, vitesse max, résidu entre deux fenêtres, pas de temps */

/* pente limitée : moyenne des deux écarts voisins, bornée par deux fois chacun, nulle à un extremum */
static inline double limite(double a, double b)
{
    double m;
    if (a * b <= 0.0) return 0.0;
    m = 0.5 * (a + b);
    if (a > 0.0) { if (2.0 * a < m) m = 2.0 * a; if (2.0 * b < m) m = 2.0 * b; }
    else { if (2.0 * a > m) m = 2.0 * a; if (2.0 * b > m) m = 2.0 * b; }
    return m;
}

/* dérivée « amont » d'une grandeur dont les valeurs voisines sont m2, m1, c0, p1, p2, transportée à la vitesse vit */
static inline double derivee_amont(double m2, double m1, double c0, double p1, double p2, double vit, double d, int ordre)
{
    double s0;
    if (ordre < 2) return (vit > 0.0) ? (c0 - m1) / d : (p1 - c0) / d;
    s0 = limite(c0 - m1, p1 - c0);
    if (vit > 0.0) return ((c0 + 0.5 * s0) - (m1 + 0.5 * limite(m1 - m2, c0 - m1))) / d;
    return ((p1 - 0.5 * limite(p1 - c0, p2 - p1)) - (c0 - 0.5 * s0)) / d;
}

int saint_venant(int H, int W, double dx, double dz,
                 const double *h, const double *R, const unsigned char *dom, const unsigned char *puits,
                 const double *src, double manning, double c, double cfl, int ordre, double melange,
                 double duree, long pas_max, double fenetre,
                 double *u, double *v, double *p, double *um, double *vm,
                 double *journal, int n_journal, int *n_ecrit, long *n_pas)
{
    long n = (long)H * W, k, q;
    int j, i, statut = 0, lignes = 0, fenetres = 0;
    unsigned char *ou = calloc(n, 1), *ov = calloc(n, 1);
    double *hu = calloc(n, sizeof(double)), *hv = calloc(n, sizeof(double));
    double *cu = calloc(n, sizeof(double)), *cv = calloc(n, sizeof(double));
    double *eu = calloc(n, sizeof(double)), *ev = calloc(n, sizeof(double));
    double *ua = malloc(n * sizeof(double)), *va = malloc(n * sizeof(double));
    double *ub = calloc(n, sizeof(double)), *vb = calloc(n, sizeof(double));
    double *su = calloc(n, sizeof(double)), *sv = calloc(n, sizeof(double));
    double *mu = calloc(n, sizeof(double)), *mv = calloc(n, sizeof(double));
    long *lu = malloc(n * sizeof(long)), *lv = malloc(n * sizeof(long)), *lc = malloc(n * sizeof(long));
    long nu = 0, nv = 0, nc = 0, pas = 0;
    double t = 0.0, dt = 0.0, tf = 0.0, vmax = 0.0, residu = 1.0;
    double *un = ua, *vn = va, *uc_ = ub, *vc_ = vb, *tmp;

    if (!eu || !ev) return 3;
    if (!ou || !ov || !hu || !hv || !cu || !cv || !ua || !va || !ub || !vb || !su || !sv || !mu || !mv || !lu || !lv || !lc)
        return 3;
    for (j = 2; j < H - 2; j++)
        for (i = 2; i < W - 2; i++) {
            k = (long)j * W + i;
            if (!dom[k]) continue;
            if (!puits[k]) lc[nc++] = k;
            if (dom[k + 1]) {
                double r = 0.5 * (R[k] + R[k + 1]);
                ou[k] = 1; hu[k] = 0.5 * (h[k] + h[k + 1]);
                cu[k] = G * manning * manning / pow(r, 4.0 / 3.0);
                eu[k] = melange * manning * sqrt(G) * hu[k] / pow(r, 1.0 / 6.0);
                lu[nu++] = k;
            }
            if (dom[k + W]) {
                double r = 0.5 * (R[k] + R[k + W]);
                ov[k] = 1; hv[k] = 0.5 * (h[k] + h[k + W]);
                cv[k] = G * manning * manning / pow(r, 4.0 / 3.0);
                ev[k] = melange * manning * sqrt(G) * hv[k] / pow(r, 1.0 / 6.0);
                lv[nv++] = k;
            }
        }
    /* état de départ : faces fermées à zéro, puits à pression nulle */
    memcpy(uc_, u, n * sizeof(double));
    memcpy(vc_, v, n * sizeof(double));
    for (k = 0; k < n; k++) {
        if (!ou[k]) uc_[k] = 0.0;
        if (!ov[k]) vc_[k] = 0.0;
        if (!dom[k] || puits[k]) p[k] = 0.0;
        un[k] = 0.0; vn[k] = 0.0;
    }

    while (t < duree && pas < pas_max) {
        if (pas % 50 == 0) { /* contrôle et pas de temps */
            vmax = 0.0;
            for (q = 0; q < nu; q++) { double a = fabs(uc_[lu[q]]); if (!(a <= 1e30)) { statut = 1; break; } if (a > vmax) vmax = a; }
            for (q = 0; q < nv && !statut; q++) { double a = fabs(vc_[lv[q]]); if (!(a <= 1e30)) { statut = 1; break; } if (a > vmax) vmax = a; }
            if (statut || vmax > 100.0 * c) { statut = 1; break; }
            dt = cfl * (dx < dz ? dx : dz) / (1.4142135623730951 * c + 2.0 * vmax);
        }
        /* quantité de mouvement vers l'est */
        for (q = 0; q < nu; q++) {
            double uc, vbar, dudx, dudz, a, b, a2, b2, vit, lap;
            k = lu[q];
            uc = uc_[k];
            vbar = 0.25 * (vc_[k] + vc_[k + 1] + vc_[k - W] + vc_[k - W + 1]);
            dudx = derivee_amont(uc_[k - 2], uc_[k - 1], uc, uc_[k + 1], uc_[k + 2], uc, dx, ordre);
            a = ou[k - W] ? uc_[k - W] : uc;   /* berge : glissement libre */
            b = ou[k + W] ? uc_[k + W] : uc;
            a2 = (ou[k - W] && ou[k - 2 * W]) ? uc_[k - 2 * W] : a;
            b2 = (ou[k + W] && ou[k + 2 * W]) ? uc_[k + 2 * W] : b;
            dudz = derivee_amont(a2, a, uc, b, b2, vbar, dz, ordre);
            vit = sqrt(uc * uc + vbar * vbar);
            lap = (uc_[k - 1] + uc_[k + 1] - 2.0 * uc) / (dx * dx) + (a + b - 2.0 * uc) / (dz * dz);
            un[k] = (uc - dt * (uc * dudx + vbar * dudz + (p[k + 1] - p[k]) / dx - eu[k] * vit * lap))
                    / (1.0 + dt * cu[k] * vit);
        }
        /* quantité de mouvement vers le sud */
        for (q = 0; q < nv; q++) {
            double vc, ubar, dvdx, dvdz, a, b, a2, b2, vit, lap;
            k = lv[q];
            vc = vc_[k];
            ubar = 0.25 * (uc_[k] + uc_[k + W] + uc_[k - 1] + uc_[k + W - 1]);
            dvdz = derivee_amont(vc_[k - 2 * W], vc_[k - W], vc, vc_[k + W], vc_[k + 2 * W], vc, dz, ordre);
            a = ov[k - 1] ? vc_[k - 1] : vc;
            b = ov[k + 1] ? vc_[k + 1] : vc;
            a2 = (ov[k - 1] && ov[k - 2]) ? vc_[k - 2] : a;
            b2 = (ov[k + 1] && ov[k + 2]) ? vc_[k + 2] : b;
            dvdx = derivee_amont(a2, a, vc, b, b2, ubar, dx, ordre);
            vit = sqrt(ubar * ubar + vc * vc);
            lap = (vc_[k - W] + vc_[k + W] - 2.0 * vc) / (dz * dz) + (a + b - 2.0 * vc) / (dx * dx);
            vn[k] = (vc - dt * (ubar * dvdx + vc * dvdz + (p[k + W] - p[k]) / dz - ev[k] * vit * lap))
                    / (1.0 + dt * cv[k] * vit);
        }
        tmp = uc_; uc_ = un; un = tmp;
        tmp = vc_; vc_ = vn; vn = tmp;
        /* continuité : la pression monte là où l'eau s'accumule */
        for (q = 0; q < nc; q++) {
            double div;
            k = lc[q];
            div = (hu[k] * uc_[k] - hu[k - 1] * uc_[k - 1]) * dz + (hv[k] * vc_[k] - hv[k - W] * vc_[k - W]) * dx;
            p[k] -= dt * c * c / (h[k] * dx * dz) * (div - src[k]);
        }
        t += dt; pas++; tf += dt;
        for (q = 0; q < nu; q++) su[lu[q]] += dt * uc_[lu[q]];
        for (q = 0; q < nv; q++) sv[lv[q]] += dt * vc_[lv[q]];
        if (tf >= fenetre || (t >= duree && tf >= 0.5 * fenetre)) { /* moyenne de la fenêtre, comparée à la précédente */
            double ecart = 0.0, norme = 0.0;
            for (q = 0; q < nu; q++) { double m = su[lu[q]] / tf, d = m - mu[lu[q]]; ecart += d * d; norme += m * m; mu[lu[q]] = m; su[lu[q]] = 0.0; }
            for (q = 0; q < nv; q++) { double m = sv[lv[q]] / tf, d = m - mv[lv[q]]; ecart += d * d; norme += m * m; mv[lv[q]] = m; sv[lv[q]] = 0.0; }
            residu = (norme > 0.0) ? sqrt(ecart / norme) : 0.0;
            fenetres++; tf = 0.0;
            if (lignes < n_journal) {
                double *l = journal + (long)lignes * COLONNES_JOURNAL;
                l[0] = t; l[1] = (double)pas; l[2] = vmax; l[3] = residu; l[4] = dt;
                lignes++;
            }
        }
    }
    if (!statut && t < duree) statut = 2;
    for (k = 0; k < n; k++) { u[k] = ou[k] ? uc_[k] : 0.0; v[k] = ov[k] ? vc_[k] : 0.0; }
    if (fenetres > 0) { memcpy(um, mu, n * sizeof(double)); memcpy(vm, mv, n * sizeof(double)); }
    else { memcpy(um, u, n * sizeof(double)); memcpy(vm, v, n * sizeof(double)); }
    *n_ecrit = lignes; *n_pas = pas;
    free(eu); free(ev);
    free(ou); free(ov); free(hu); free(hv); free(cu); free(cv); free(ua); free(va); free(ub); free(vb);
    free(su); free(sv); free(mu); free(mv); free(lu); free(lv); free(lc);
    return statut;
}

/* ------------------------------------------------------------------------------------------------------------------
 * saint_venant_ke — même calcul, mais la viscosité turbulente vient d'un modèle k-epsilon moyenné sur la verticale
 * (Rastogi et Rodi, 1978 ; Rodi, 1993, « Turbulence models and their application in hydraulics », IAHR) :
 *     nu_t = turb x c_mu k^2 / eps                       (turb = 1 ; 0,7 et 1,3 pour l'essai de sensibilité)
 *     dk/dt   + U.grad k   = div(nu_t/sig_k grad k)   + P_h + P_kv - eps
 *     deps/dt + U.grad eps = div(nu_t/sig_e grad eps) + c1 eps/k P_h + P_epsv - c2 eps^2/k
 *     P_h = nu_t [2 (du/dx)^2 + 2 (dv/dz)^2 + (du/dz + dv/dx)^2]   (turbulence née du cisaillement horizontal)
 *     P_kv = c_k u*^3 / h, P_epsv = c_eps u*^4 / h^2               (turbulence née du frottement sur le fond)
 *     c_k = 1/racine(c_f), c_eps = 3,6 c2 racine(c_mu) / c_f^(3/4), c_f = g n^2 / R^(1/3), u*^2 = c_f |U|^2.
 * Constantes standard : c_mu 0,09 ; c1 1,44 ; c2 1,92 ; sig_k 1,0 ; sig_e 1,3. En écoulement uniforme, ce modèle
 * redonne nu_t = u* h / 12,96 (environ 0,077 u* h, la valeur d'Elder pour la turbulence du fond).
 * k et eps : amont d'ordre un, puits implicites (restent positifs), bords à gradient nul ; dans la bande d'entrée,
 * valeurs d'équilibre avec le fond (sinon l'eau presque immobile contre le bout fermé fabrique de la turbulence sans fin).
 * kk, ee : valeurs de départ (au centre des mailles), rendues à la fin. nut_m : moyenne de nu_t sur la dernière fenêtre.
 * n_borne : nombre de mailles où nu_t a été borné (stabilité de la diffusion explicite) au dernier contrôle.
 * ------------------------------------------------------------------------------------------------------------------ */
#define C_MU 0.09
#define C_1E 1.44
#define C_2E 1.92
#define SIG_K 1.0
#define SIG_E 1.3
#define K_MIN 1e-9
#define E_MIN 1e-12

int saint_venant_ke(int H, int W, double dx, double dz,
                    const double *h, const double *R, const unsigned char *dom, const unsigned char *puits,
                    const double *src, double manning, double c, double cfl, int ordre, double turb,
                    double duree, long pas_max, double fenetre,
                    double *u, double *v, double *p, double *um, double *vm,
                    double *kk, double *ee, double *nut_m,
                    double *journal, int n_journal, int *n_ecrit, long *n_pas, long *n_borne)
{
    long n = (long)H * W, k, q;
    int j, i, statut = 0, lignes = 0, fenetres = 0;
    unsigned char *ou = calloc(n, 1), *ov = calloc(n, 1);
    double *hu = calloc(n, sizeof(double)), *hv = calloc(n, sizeof(double));
    double *cu = calloc(n, sizeof(double)), *cv = calloc(n, sizeof(double));
    double *ua = malloc(n * sizeof(double)), *va = malloc(n * sizeof(double));
    double *ub = calloc(n, sizeof(double)), *vb = calloc(n, sizeof(double));
    double *su = calloc(n, sizeof(double)), *sv = calloc(n, sizeof(double));
    double *mu = calloc(n, sizeof(double)), *mv = calloc(n, sizeof(double));
    double *nu = calloc(n, sizeof(double)), *snu = calloc(n, sizeof(double));
    double *uce = calloc(n, sizeof(double)), *vce = calloc(n, sizeof(double));
    double *k2 = calloc(n, sizeof(double)), *e2 = calloc(n, sizeof(double));
    double *cf = calloc(n, sizeof(double)), *ckv = calloc(n, sizeof(double)), *cev = calloc(n, sizeof(double));
    long *lu = malloc(n * sizeof(long)), *lv = malloc(n * sizeof(long)), *lc = malloc(n * sizeof(long));
    long *ld = malloc(n * sizeof(long));
    long nfu = 0, nfv = 0, nc = 0, nd = 0, pas = 0, borne = 0;
    double t = 0.0, dt = 0.0, tf = 0.0, vmax = 0.0, residu = 1.0, numax = 1e30;
    double *un = ua, *vn = va, *uc_ = ub, *vc_ = vb, *tmp;
    double dmin = dx < dz ? dx : dz;

    if (!ou || !ov || !hu || !hv || !cu || !cv || !ua || !va || !ub || !vb || !su || !sv || !mu || !mv || !lu || !lv
        || !lc || !ld || !nu || !snu || !uce || !vce || !k2 || !e2 || !cf || !ckv || !cev)
        return 3;
    for (j = 2; j < H - 2; j++)
        for (i = 2; i < W - 2; i++) {
            k = (long)j * W + i;
            if (!dom[k]) continue;
            ld[nd++] = k;
            cf[k] = G * manning * manning / pow(R[k], 1.0 / 3.0);
            ckv[k] = 1.0 / sqrt(cf[k]);
            cev[k] = 3.6 * C_2E * sqrt(C_MU) / pow(cf[k], 0.75);
            if (!puits[k]) lc[nc++] = k;
            if (dom[k + 1]) {
                double r = 0.5 * (R[k] + R[k + 1]);
                ou[k] = 1; hu[k] = 0.5 * (h[k] + h[k + 1]);
                cu[k] = G * manning * manning / pow(r, 4.0 / 3.0);
                lu[nfu++] = k;
            }
            if (dom[k + W]) {
                double r = 0.5 * (R[k] + R[k + W]);
                ov[k] = 1; hv[k] = 0.5 * (h[k] + h[k + W]);
                cv[k] = G * manning * manning / pow(r, 4.0 / 3.0);
                lv[nfv++] = k;
            }
        }
    memcpy(uc_, u, n * sizeof(double));
    memcpy(vc_, v, n * sizeof(double));
    for (k = 0; k < n; k++) {
        if (!ou[k]) uc_[k] = 0.0;
        if (!ov[k]) vc_[k] = 0.0;
        if (!dom[k] || puits[k]) p[k] = 0.0;
        if (!dom[k]) { kk[k] = K_MIN; ee[k] = E_MIN; }
        if (kk[k] < K_MIN) kk[k] = K_MIN;
        if (ee[k] < E_MIN) ee[k] = E_MIN;
        un[k] = 0.0; vn[k] = 0.0;
    }

    while (t < duree && pas < pas_max) {
        if (pas % 50 == 0) {
            vmax = 0.0;
            for (q = 0; q < nfu; q++) { double a = fabs(uc_[lu[q]]); if (!(a <= 1e30)) { statut = 1; break; } if (a > vmax) vmax = a; }
            for (q = 0; q < nfv && !statut; q++) { double a = fabs(vc_[lv[q]]); if (!(a <= 1e30)) { statut = 1; break; } if (a > vmax) vmax = a; }
            if (statut || vmax > 100.0 * c) { statut = 1; break; }
            dt = cfl * dmin / (1.4142135623730951 * c + 2.0 * vmax);
            numax = 0.2 * dmin * dmin / dt;   /* diffusion explicite stable (limite 0,25) */
            borne = 0;
            for (q = 0; q < nd; q++) { k = ld[q]; if (turb * C_MU * kk[k] * kk[k] / ee[k] > numax) borne++; }
        }
        /* viscosité turbulente au centre des mailles */
        for (q = 0; q < nd; q++) {
            double x;
            k = ld[q];
            x = turb * C_MU * kk[k] * kk[k] / ee[k];
            nu[k] = x < numax ? x : numax;
        }
        /* quantité de mouvement vers l'est */
        for (q = 0; q < nfu; q++) {
            double uc, vbar, dudx, dudz, a, b, a2, b2, vit, lap, nf;
            k = lu[q];
            uc = uc_[k];
            vbar = 0.25 * (vc_[k] + vc_[k + 1] + vc_[k - W] + vc_[k - W + 1]);
            dudx = derivee_amont(uc_[k - 2], uc_[k - 1], uc, uc_[k + 1], uc_[k + 2], uc, dx, ordre);
            a = ou[k - W] ? uc_[k - W] : uc;
            b = ou[k + W] ? uc_[k + W] : uc;
            a2 = (ou[k - W] && ou[k - 2 * W]) ? uc_[k - 2 * W] : a;
            b2 = (ou[k + W] && ou[k + 2 * W]) ? uc_[k + 2 * W] : b;
            dudz = derivee_amont(a2, a, uc, b, b2, vbar, dz, ordre);
            vit = sqrt(uc * uc + vbar * vbar);
            lap = ((ou[k - 1] ? uc_[k - 1] : uc) + (ou[k + 1] ? uc_[k + 1] : uc) - 2.0 * uc) / (dx * dx)
                  + (a + b - 2.0 * uc) / (dz * dz);
            nf = 0.5 * (nu[k] + nu[k + 1]);
            un[k] = (uc - dt * (uc * dudx + vbar * dudz + (p[k + 1] - p[k]) / dx - nf * lap)) / (1.0 + dt * cu[k] * vit);
        }
        /* quantité de mouvement vers le sud */
        for (q = 0; q < nfv; q++) {
            double vc, ubar, dvdx, dvdz, a, b, a2, b2, vit, lap, nf;
            k = lv[q];
            vc = vc_[k];
            ubar = 0.25 * (uc_[k] + uc_[k + W] + uc_[k - 1] + uc_[k + W - 1]);
            dvdz = derivee_amont(vc_[k - 2 * W], vc_[k - W], vc, vc_[k + W], vc_[k + 2 * W], vc, dz, ordre);
            a = ov[k - 1] ? vc_[k - 1] : vc;
            b = ov[k + 1] ? vc_[k + 1] : vc;
            a2 = (ov[k - 1] && ov[k - 2]) ? vc_[k - 2] : a;
            b2 = (ov[k + 1] && ov[k + 2]) ? vc_[k + 2] : b;
            dvdx = derivee_amont(a2, a, vc, b, b2, ubar, dx, ordre);
            vit = sqrt(ubar * ubar + vc * vc);
            lap = ((ov[k - W] ? vc_[k - W] : vc) + (ov[k + W] ? vc_[k + W] : vc) - 2.0 * vc) / (dz * dz)
                  + (a + b - 2.0 * vc) / (dx * dx);
            nf = 0.5 * (nu[k] + nu[k + W]);
            vn[k] = (vc - dt * (ubar * dvdx + vc * dvdz + (p[k + W] - p[k]) / dz - nf * lap)) / (1.0 + dt * cv[k] * vit);
        }
        tmp = uc_; uc_ = un; un = tmp;
        tmp = vc_; vc_ = vn; vn = tmp;
        /* continuité */
        for (q = 0; q < nc; q++) {
            double div;
            k = lc[q];
            div = (hu[k] * uc_[k] - hu[k - 1] * uc_[k - 1]) * dz + (hv[k] * vc_[k] - hv[k - W] * vc_[k - W]) * dx;
            p[k] -= dt * c * c / (h[k] * dx * dz) * (div - src[k]);
        }
        /* k-epsilon : vitesses au centre, puis transport et sources */
        for (q = 0; q < nd; q++) {
            k = ld[q];
            uce[k] = 0.5 * (uc_[k] + uc_[k - 1]);
            vce[k] = 0.5 * (vc_[k] + vc_[k - W]);
        }
        for (q = 0; q < nd; q++) {
            double uc, vc, dudx, dvdz, dudz, dvdx, s2, ph, us2, us, pkv, pev, kx, kz, ex, ez, dk, de, kc, ec, nc_, r;
            int de_, dw, dn, ds;
            k = ld[q];
            uc = uce[k]; vc = vce[k]; kc = kk[k]; ec = ee[k]; nc_ = nu[k];
            de_ = dom[k + 1]; dw = dom[k - 1]; dn = dom[k - W]; ds = dom[k + W];
            dudx = (uc_[k] - uc_[k - 1]) / dx;
            dvdz = (vc_[k] - vc_[k - W]) / dz;
            dudz = (ds && dn) ? (uce[k + W] - uce[k - W]) / (2.0 * dz) : ds ? (uce[k + W] - uc) / dz : dn ? (uc - uce[k - W]) / dz : 0.0;
            dvdx = (de_ && dw) ? (vce[k + 1] - vce[k - 1]) / (2.0 * dx) : de_ ? (vce[k + 1] - vc) / dx : dw ? (vc - vce[k - 1]) / dx : 0.0;
            s2 = 2.0 * dudx * dudx + 2.0 * dvdz * dvdz + (dudz + dvdx) * (dudz + dvdx);
            ph = nc_ * s2;
            us2 = cf[k] * (uc * uc + vc * vc);
            us = sqrt(us2);
            pkv = ckv[k] * us2 * us / h[k];
            pev = cev[k] * us2 * us2 / (h[k] * h[k]);
            /* advection amont d'ordre un, gradient nul contre la berge */
            if (uc > 0.0) { kx = dw ? (kc - kk[k - 1]) / dx : 0.0; ex = dw ? (ec - ee[k - 1]) / dx : 0.0; }
            else { kx = de_ ? (kk[k + 1] - kc) / dx : 0.0; ex = de_ ? (ee[k + 1] - ec) / dx : 0.0; }
            if (vc > 0.0) { kz = dn ? (kc - kk[k - W]) / dz : 0.0; ez = dn ? (ec - ee[k - W]) / dz : 0.0; }
            else { kz = ds ? (kk[k + W] - kc) / dz : 0.0; ez = ds ? (ee[k + W] - ec) / dz : 0.0; }
            /* diffusion : viscosité moyenne de chaque face */
            dk = 0.0; de = 0.0;
            if (de_) { r = 0.5 * (nc_ + nu[k + 1]) / (dx * dx); dk += r * (kk[k + 1] - kc); de += r * (ee[k + 1] - ec); }
            if (dw) { r = 0.5 * (nc_ + nu[k - 1]) / (dx * dx); dk += r * (kk[k - 1] - kc); de += r * (ee[k - 1] - ec); }
            if (ds) { r = 0.5 * (nc_ + nu[k + W]) / (dz * dz); dk += r * (kk[k + W] - kc); de += r * (ee[k + W] - ec); }
            if (dn) { r = 0.5 * (nc_ + nu[k - W]) / (dz * dz); dk += r * (kk[k - W] - kc); de += r * (ee[k - W] - ec); }
            if (src[k] > 0.0) {   /* bande d'entrée : k et eps d'équilibre avec le fond (condition d'entrée usuelle) */
                k2[k] = C_2E * ckv[k] * ckv[k] * us2 / cev[k];
                e2[k] = pkv;
            } else {
                k2[k] = (kc + dt * (-(uc * kx + vc * kz) + dk / SIG_K + ph + pkv)) / (1.0 + dt * ec / kc);
                e2[k] = (ec + dt * (-(uc * ex + vc * ez) + de / SIG_E + C_1E * ec / kc * ph + pev)) / (1.0 + dt * C_2E * ec / kc);
            }
            if (!(k2[k] > K_MIN)) k2[k] = K_MIN;
            if (!(e2[k] > E_MIN)) e2[k] = E_MIN;
        }
        for (q = 0; q < nd; q++) { k = ld[q]; kk[k] = k2[k]; ee[k] = e2[k]; }
        t += dt; pas++; tf += dt;
        for (q = 0; q < nfu; q++) su[lu[q]] += dt * uc_[lu[q]];
        for (q = 0; q < nfv; q++) sv[lv[q]] += dt * vc_[lv[q]];
        for (q = 0; q < nd; q++) snu[ld[q]] += dt * nu[ld[q]];
        if (tf >= fenetre || (t >= duree && tf >= 0.5 * fenetre)) {
            double ecart = 0.0, norme = 0.0;
            for (q = 0; q < nfu; q++) { double m = su[lu[q]] / tf, d = m - mu[lu[q]]; ecart += d * d; norme += m * m; mu[lu[q]] = m; su[lu[q]] = 0.0; }
            for (q = 0; q < nfv; q++) { double m = sv[lv[q]] / tf, d = m - mv[lv[q]]; ecart += d * d; norme += m * m; mv[lv[q]] = m; sv[lv[q]] = 0.0; }
            for (q = 0; q < nd; q++) { nut_m[ld[q]] = snu[ld[q]] / tf; snu[ld[q]] = 0.0; }
            residu = (norme > 0.0) ? sqrt(ecart / norme) : 0.0;
            fenetres++; tf = 0.0;
            if (lignes < n_journal) {
                double *l = journal + (long)lignes * COLONNES_JOURNAL;
                l[0] = t; l[1] = (double)pas; l[2] = vmax; l[3] = residu; l[4] = dt;
                lignes++;
            }
        }
    }
    if (!statut && t < duree) statut = 2;
    for (k = 0; k < n; k++) { u[k] = ou[k] ? uc_[k] : 0.0; v[k] = ov[k] ? vc_[k] : 0.0; }
    if (fenetres > 0) { memcpy(um, mu, n * sizeof(double)); memcpy(vm, mv, n * sizeof(double)); }
    else { memcpy(um, u, n * sizeof(double)); memcpy(vm, v, n * sizeof(double)); memcpy(nut_m, nu, n * sizeof(double)); }
    *n_ecrit = lignes; *n_pas = pas; *n_borne = borne;
    free(ou); free(ov); free(hu); free(hv); free(cu); free(cv); free(ua); free(va); free(ub); free(vb);
    free(su); free(sv); free(mu); free(mv); free(lu); free(lv); free(lc); free(ld);
    free(nu); free(snu); free(uce); free(vce); free(k2); free(e2); free(cf); free(ckv); free(cev);
    return statut;
}
