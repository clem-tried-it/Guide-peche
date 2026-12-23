/* Éclairage précalculé du fond, maille par maille, à partir du relief mesuré (rien n'y est inventé).
 *
 * Entrée  : hauteurs float32 (L x H mailles, 0 = surface de l'eau, berges = hauteur du plateau).
 * Sortie  : 9 plans d'octets L x H, dans l'ordre
 *           ciel x1, ciel x2, ciel x3            part du ciel visible depuis la maille (occlusion ambiante)
 *           ombre mouillée x1, x2, x3            ombre portée, soleil dévié par la surface de l'eau
 *           ombre à sec x1, x2, x3               ombre portée, soleil direct
 * « xN » : relief sous l'eau multiplié par N, comme le bouton « Relief » de la page.
 *
 * Compilation : gcc -O3 -march=native -ffast-math -fopenmp -o lumiere lumiere.c -lm
 * Usage : lumiere hauteurs.f32 L H pas_x pas_z sx sy sz  mx my mz  sortie.u8 [masque.u8]
 * masque.u8 (un octet par maille) : relief x3 seulement, et seulement là où le masque n'est pas nul (255 ailleurs) ;
 *         la sortie n'a alors que 3 plans : ciel, ombre mouillée, ombre à sec (grands cadres, scene_bief.py).
 *         (sx,sy,sz) : direction du soleil hors de l'eau ; (mx,my,mz) : la même, déviée sous l'eau.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static int L, H;
static float *h0, *hk;
static float px, pz;
static unsigned char *masque = NULL;

static inline float haut(float fi, float fj) {
    if (fi < 0) fi = 0; if (fj < 0) fj = 0;
    if (fi > L - 1.001f) fi = L - 1.001f; if (fj > H - 1.001f) fj = H - 1.001f;
    int i = (int)fi, j = (int)fj; float a = fi - i, b = fj - j; const float *p = hk + (size_t)j * L + i;
    return (p[0] * (1 - a) + p[1] * a) * (1 - b) + (p[L] * (1 - a) + p[L + 1] * a) * b;
}

/* Part du ciel visible : 24 azimuts, horizon cherché jusqu'à 45 m. */
static void ciel(unsigned char *out) {
    enum { NA = 24, NP = 34 };
    float dist[NP]; float d = 0.5f; for (int k = 0; k < NP; k++) { dist[k] = d; d += (d < 4.0f) ? 0.5f : d * 0.16f; }
    #pragma omp parallel for schedule(dynamic, 8)
    for (int j = 0; j < H; j++) for (int i = 0; i < L; i++) {
        if (masque && !masque[(size_t)j * L + i]) { out[(size_t)j * L + i] = 255; continue; }
        float z0 = hk[(size_t)j * L + i], s = 0;
        for (int a = 0; a < NA; a++) {
            float an = (a + 0.5f) * 6.2831853f / NA, cx = cosf(an), cz = sinf(an), tmax = 0;
            for (int k = 0; k < NP; k++) {
                float fi = i + cx * dist[k] / px, fj = j + cz * dist[k] / pz;
                if (fi < 0 || fj < 0 || fi > L - 1 || fj > H - 1) break;
                float t = (haut(fi, fj) - z0) / dist[k]; if (t > tmax) tmax = t;
            }
            s += 1.0f / (1.0f + tmax * tmax);
        }
        out[(size_t)j * L + i] = (unsigned char)(255.0f * s / NA + 0.5f);
    }
}

/* Ombre portée adoucie : 21 rayons dans un cône de 2,2 degrés autour du soleil. */
static void ombre(unsigned char *out, float sx, float sy, float sz, float hmax) {
    enum { NR = 21 };
    float dx[NR], dy[NR], dz[NR];
    float ux = -sz, uz = sx, un = sqrtf(ux * ux + uz * uz); ux /= un; uz /= un;         /* axe horizontal du cône */
    float vx = sy * uz, vy = sz * ux - sx * uz, vz = -sy * ux;                          /* axe perpendiculaire    */
    const float rayon = tanf(2.2f * 3.14159265f / 180.0f);
    for (int r = 0; r < NR; r++) {
        float rr = (r == 0) ? 0 : rayon * sqrtf((r - 0.5f) / (NR - 1)), an = r * 2.3999632f;
        float ox = rr * cosf(an), oy = rr * sinf(an);
        float x = sx + ox * ux + oy * vx, y = sy + oy * vy, z = sz + ox * uz + oy * vz, n = sqrtf(x * x + y * y + z * z);
        dx[r] = x / n; dy[r] = y / n; dz[r] = z / n;
    }
    #pragma omp parallel for schedule(dynamic, 8)
    for (int j = 0; j < H; j++) for (int i = 0; i < L; i++) {
        if (masque && !masque[(size_t)j * L + i]) { out[(size_t)j * L + i] = 255; continue; }
        float z0 = hk[(size_t)j * L + i] + 0.03f; int libres = 0;
        for (int r = 0; r < NR; r++) {
            float hl = sqrtf(dx[r] * dx[r] + dz[r] * dz[r]), pas = 0.25f;               /* pas horizontal de 25 cm */
            float ex = dx[r] / hl * pas / px, ez = dz[r] / hl * pas / pz, ey = dy[r] / hl * pas;
            float fi = i, fj = j, y = z0; int cache = 0;
            int nmax = (int)((hmax - z0) / ey) + 2; if (nmax > 600) nmax = 600;
            for (int k = 0; k < nmax; k++) {
                fi += ex; fj += ez; y += ey;
                if (fi < 0 || fj < 0 || fi > L - 1 || fj > H - 1) break;
                if (haut(fi, fj) > y) { cache = 1; break; }
            }
            libres += !cache;
        }
        out[(size_t)j * L + i] = (unsigned char)(255.0f * libres / NR + 0.5f);
    }
}

int main(int argc, char **argv) {
    if (argc != 13 && argc != 14) { fprintf(stderr, "usage: lumiere hauteurs.f32 L H pas_x pas_z sx sy sz mx my mz sortie.u8\n"); return 2; }
    L = atoi(argv[2]); H = atoi(argv[3]); px = atof(argv[4]); pz = atof(argv[5]);
    float s[3] = { atof(argv[6]), atof(argv[7]), atof(argv[8]) }, m[3] = { atof(argv[9]), atof(argv[10]), atof(argv[11]) };
    size_t n = (size_t)L * H;
    h0 = malloc(n * sizeof(float)); hk = malloc(n * sizeof(float));
    int seul = argc == 14, plans = seul ? 1 : 3;
    unsigned char *out = malloc((size_t)3 * plans * n);
    FILE *f = fopen(argv[1], "rb"); if (!f || fread(h0, sizeof(float), n, f) != n) { fprintf(stderr, "lecture impossible\n"); return 1; } fclose(f);
    if (seul) { masque = malloc(n); f = fopen(argv[13], "rb"); if (!f || fread(masque, 1, n, f) != n) { fprintf(stderr, "masque illisible\n"); return 1; } fclose(f); }
    for (int e = seul ? 3 : 1; e <= 3; e++) {
        int q = seul ? 0 : e - 1;
        float hmax = -1e9f;
        for (size_t k = 0; k < n; k++) { hk[k] = h0[k] < 0 ? h0[k] * e : h0[k]; if (hk[k] > hmax) hmax = hk[k]; }
        ciel(out + (size_t)q * n);
        ombre(out + (size_t)(plans + q) * n, m[0], m[1], m[2], hmax);
        ombre(out + (size_t)(2 * plans + q) * n, s[0], s[1], s[2], hmax);
        fprintf(stderr, "relief x%d fait\n", e);
    }
    f = fopen(argv[12], "wb"); fwrite(out, 1, (size_t)3 * plans * n, f); fclose(f);
    return 0;
}
