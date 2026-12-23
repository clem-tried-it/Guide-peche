/* Portage de pitsFind (gabarit.html, commit 526918b du 23/12/2026) : même parcours, mêmes simples précisions, mêmes règles.
   Entrée : L (profondeur moyenne sur 3 m), K (carré d'eau), grille W x H de carrés de 2 x 2 mailles. Sortie : numéro de chaque carré, et pour chaque fosse ou creux : id, fermée, hauteur à remonter. */
#include <stdlib.h>
#include <math.h>
#include <string.h>
static int W, H, N, B, nid; static const float *L; static const unsigned char *K; static float *F; static int *head, *next, *lab, *st; static double off, thr;
static void put(int o, double f){ F[o] = (float)f; int b = (int)floor((F[o] + off)*100); if(b < 0) b = 0; if(b > B - 1) b = B - 1; next[o] = head[b]; head[b] = o; }
enum { ZONE, BASSIN, TOUT };
static int ok(int c, int r){ return r == ZONE ? K[c] && L[c] >= thr : r == BASSIN ? (double)F[c] + L[c] > 0.02 : 1; }
static int piece(int s, int was, int r, int *cells){ nid++; int top = 0, m = 0; st[top++] = s; lab[s] = nid;
  while(top){ int o = st[--top], i = o % W, j = o / W; cells[m++] = o; int v[4] = { i > 0 ? o - 1 : -1, i < W - 1 ? o + 1 : -1, j > 0 ? o - W : -1, j < H - 1 ? o + W : -1 };
    for(int q = 0; q < 4; q++){ int c = v[q]; if(c >= 0 && lab[c] == was && ok(c, r)){ lab[c] = nid; st[top++] = c; } } } return m; }
int fosses(const float *L_, const unsigned char *K_, int w, int h, double usual, double seuil, double carre, double aire, double rebord, int *lab_, int *ids, int *ferme, double *rims, int maxi){
  W = w; H = h; N = w*h; L = L_; K = K_; lab = lab_; thr = seuil; nid = 0; int nb = 0; float deepest = 0; for(int o = 0; o < N; o++) if(K[o] && L[o] > deepest) deepest = L[o];
  off = (double)deepest + 1; B = (int)ceil((off + 3)*100) + 2; F = malloc(N*sizeof(float)); head = malloc(B*sizeof(int)); next = malloc(N*sizeof(int)); st = malloc((N + 1)*sizeof(int)); int *cells = malloc(N*sizeof(int)), *sub = malloc(N*sizeof(int)); char *shut = calloc(N + 2, 1);
  for(int o = 0; o < N; o++){ F[o] = 1e9f; lab[o] = 0; } for(int b = 0; b < B; b++) head[b] = -1;
  int seeds = 0; for(int o = 0; o < N; o++){ int i = o % W, j = o / W; if(K[o] && (!i || !j || i == W - 1 || j == H - 1)){ put(o, -(double)L[o]); seeds++; } }
  if(!seeds) for(int o = 0; o < N; o++) if(K[o] && L[o] <= usual) put(o, -(double)L[o]);          /* aucune eau au bord du cadre : on sort par le fond médian */
  for(int b = 0; b < B; b++) while(head[b] >= 0){ int o = head[b]; head[b] = next[o]; int i = o % W, j = o / W;
    for(int q = j ? j - 1 : 0; q <= (j < H - 1 ? j + 1 : j); q++) for(int p = i ? i - 1 : 0; p <= (i < W - 1 ? i + 1 : i); p++){ int c = q*W + p; if(K[c] && F[c] > 1e8f){ double a = -(double)L[c], f = F[o]; put(c, a > f ? a : f); } } }
#define AJOUTE(m, d, c, r) (((m)*carre < aire) ? 0 : (nb < maxi ? (ids[nb] = (d), ferme[nb] = (c), rims[nb] = (r), nb++, 1) : 1))
  for(int s = 0; s < N; s++){ if(lab[s] || !K[s] || L[s] < thr) continue; int m = piece(s, 0, ZONE, cells), me = nid, some = 0; double low = 0;
    for(int k = 0; k < m; k++){ int o = cells[k]; if(lab[o] != me || !((double)F[o] + L[o] > 0.02)) continue; int n = piece(o, me, BASSIN, sub), d = nid; double rim = 0; for(int q = 0; q < n; q++) rim = fmax(rim, (double)F[sub[q]] + L[sub[q]]);
      if(rim >= rebord && AJOUTE(n, d, 1, rim)){ some = 1; shut[d] = 1; for(int q = 0; q < n; q++) low = fmax(low, L[sub[q]]); } }
    if(!some){ double rim = 0; for(int k = 0; k < m; k++){ lab[cells[k]] = me; rim = fmax(rim, (double)F[cells[k]] + L[cells[k]]); } AJOUTE(m, me, 0, rim); }
    else { for(int k = 0; k < m; k++) if(!shut[lab[cells[k]]]) lab[cells[k]] = me;                /* le reste de la zone, s'il descend plus bas que ses fosses fermées : un creux */
      for(int k = 0; k < m; k++) if(lab[cells[k]] == me){ int n = piece(cells[k], me, TOUT, sub), d = nid; double deep = 0, rim = 0; for(int q = 0; q < n; q++){ deep = fmax(deep, L[sub[q]]); rim = fmax(rim, (double)F[sub[q]] + L[sub[q]]); } if(deep > low + 0.05) AJOUTE(n, d, 0, rim); } } }
  free(F); free(head); free(next); free(st); free(cells); free(sub); free(shut); return nb; }
