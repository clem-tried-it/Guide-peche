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
