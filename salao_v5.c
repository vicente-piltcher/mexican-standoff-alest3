/*
 * Desafio do Salao - versao 5 em C: backtracking com PODA FORTE.
 *
 * Porte direto de salao_v5.py. Mesma logica:
 *   - tabuleiro em bitmask (unsigned __int128, pois n<=10 => n*n<=100 bits);
 *   - line_masks pre-computadas; peca mais proxima ao norte via bit mais alto;
 *   - contagem incremental de inimigos com reversao no backtrack;
 *   - poda do aliado durante a recursao;
 *   - colocacao em ordem crescente de indice (sela o "norte");
 *   - FORWARD-CHECKING continuo: no inicio de cada chamada, se alguma peca ja
 *     colocada nao consegue mais ver 2 inimigos, o ramo morre;
 *   - poda de nascimento (novos_inimigos + south_open < 2);
 *   - simetria de gangue (x2 quando b == c).
 *
 * Compilar:  gcc -O2 -o salao_v5 salao_v5.c    (ou clang -O2 ...)
 * Uso:       ./salao_v5 n b c
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

typedef unsigned __int128 u128;

#define MAXC 100   /* n*n maximo (n=10) */

static const int DR[8] = {-1, -1, -1, 0,  0, 1, 1, 1};
static const int DC[8] = {-1,  0,  1, -1, 1, -1, 0, 1};

static int   n, n2;
static u128  line_masks[MAXC][8];
static int   ray_end[MAXC][8];     /* maior indice no raio, -1 se vazio */
static int   south_open[MAXC];     /* nº de direcoes sul nao-vazias     */

static int   enemies[MAXC];        /* inimigos vistos por cada peca      */
static int   placed[MAXC];         /* pilha das celulas colocadas        */
static int   nplaced;

/* indice do bit mais alto setado (v != 0): peca norte mais proxima */
static inline int hi_bit(u128 v) {
    uint64_t hi = (uint64_t)(v >> 64);
    if (hi) return 127 - __builtin_clzll(hi);
    return 63 - __builtin_clzll((uint64_t)v);
}

static void precompute(void) {
    for (int r = 0; r < n; r++) {
        for (int col = 0; col < n; col++) {
            int cell = r * n + col;
            for (int d = 0; d < 8; d++) {
                u128 mask = 0;
                int end = -1;
                int rr = r + DR[d], cc = col + DC[d];
                while (rr >= 0 && rr < n && cc >= 0 && cc < n) {
                    int idx = rr * n + cc;
                    mask |= ((u128)1) << idx;
                    end = idx;               /* ultima = mais distante */
                    rr += DR[d];
                    cc += DC[d];
                }
                line_masks[cell][d] = mask;
                ray_end[cell][d] = end;
            }
            int so = 0;
            for (int d = 4; d < 8; d++)
                if (line_masks[cell][d]) so++;
            south_open[cell] = so;
        }
    }
}

static long long conta(int start, int b_rest, int c_rest,
                       u128 b_bits, u128 c_bits) {
    u128 occupied = b_bits | c_bits;

    /* forward-checking: alguma peca ja colocada virou impossivel?
     * SKIP: peca com >= 2 inimigos esta satisfeita para sempre (inimigos so
     * crescem ao sul), entao so checamos as que ainda estao "em risco". */
    for (int k = 0; k < nplaced; k++) {
        int p = placed[k];
        if (enemies[p] >= 2) continue;
        int live = 0;
        for (int d = 4; d < 8; d++) {
            u128 m = line_masks[p][d];
            if (m && (occupied & m) == 0 && ray_end[p][d] >= start)
                live++;
        }
        if (enemies[p] + live < 2)
            return 0;
    }

    if (b_rest == 0 && c_rest == 0) {
        for (int k = 0; k < nplaced; k++)
            if (enemies[placed[k]] < 2)
                return 0;
        return 1;
    }

    long long total = 0;
    int faltando = b_rest + c_rest;
    int limite = n2 - faltando + 1;

    for (int i = start; i < limite; i++) {
        /* color 0 = Bigodudo (B), color 1 = Capeta (C) */
        for (int color = 0; color < 2; color++) {
            int rest = (color == 0) ? b_rest : c_rest;
            if (!rest) continue;
            u128 mine = (color == 0) ? b_bits : c_bits;

            /* scan apenas das 4 direcoes norte (sul vazio no nascimento) */
            int novos = 0;
            int mud[4];
            int nmud = 0;
            int ally = 0;
            for (int d = 0; d < 4; d++) {
                u128 in_line = occupied & line_masks[i][d];
                if (in_line == 0) continue;
                int first = hi_bit(in_line);          /* mais proximo */
                if ((mine >> first) & 1) { ally = 1; break; }
                novos++;
                enemies[first]++;                     /* +1 sempre */
                mud[nmud++] = first;
            }
            if (ally || novos + south_open[i] < 2) {
                for (int t = 0; t < nmud; t++) enemies[mud[t]]--;
                continue;
            }

            enemies[i] = novos;
            placed[nplaced++] = i;
            if (color == 0)
                total += conta(i + 1, b_rest - 1, c_rest,
                               b_bits | (((u128)1) << i), c_bits);
            else
                total += conta(i + 1, b_rest, c_rest - 1,
                               b_bits, c_bits | (((u128)1) << i));
            nplaced--;
            enemies[i] = 0;
            for (int t = 0; t < nmud; t++) enemies[mud[t]]--;
        }
    }
    return total;
}

static long long conta_b_primeiro(int b_rest, int c_rest) {
    long long total = 0;
    int faltando = b_rest + c_rest;
    int limite = n2 - faltando + 1;
    for (int i = 0; i < limite; i++) {
        if (south_open[i] < 2) continue;       /* tabuleiro vazio */
        enemies[i] = 0;
        placed[nplaced++] = i;
        total += conta(i + 1, b_rest - 1, c_rest, ((u128)1) << i, 0);
        nplaced--;
        enemies[i] = 0;
    }
    return total;
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "uso: %s n b c\n", argv[0]);
        return 1;
    }
    n = atoi(argv[1]);
    int b = atoi(argv[2]);
    int c = atoi(argv[3]);
    n2 = n * n;

    precompute();

    long long resultado;
    if (b == c && b >= 1)
        resultado = 2 * conta_b_primeiro(b, c);
    else
        resultado = conta(0, b, c, 0, 0);

    printf("%lld\n", resultado);
    return 0;
}
