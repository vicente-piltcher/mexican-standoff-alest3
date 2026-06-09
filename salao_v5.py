"""
Desafio do Salao - versao 5: backtracking com PODA FORTE.

Parte da v4 (que ja era boa: bitmask, contagem incremental, poda do aliado,
simetria de gangue) e corrige tres pontos identificados na auditoria:

1. FORWARD-CHECKING CONTINUO (o ganho principal)
   A v4 so checava o "potencial" de uma peca no instante em que ela nascia.
   Ela nunca reavaliava uma peca ANTIGA cujas direcoes sul vao "fechando"
   sem inimigo conforme o tabuleiro enche - so descobria o fracasso na folha.
   Aqui, no inicio de CADA chamada recursiva, varremos as pecas ja colocadas:
   se alguma nao consegue mais alcancar 2 inimigos (inimigos vistos + raios
   sul ainda capturaveis < 2), o ramo inteiro morre na hora.

2. CODIGO MORTO REMOVIDO
   Como as pecas entram em ordem crescente de indice, ao ver o inimigo Q mais
   proximo ao norte de uma peca nova P, o raio sul de Q esta SEMPRE vazio
   naquele instante (nada entre Q e P, nada depois de P ainda). Logo Q SEMPRE
   ganha +1 inimigo. A v4 testava isso com um AND extra de 128 bits por
   inimigo (e mantinha o array 'opposite') a toa. Aqui o incremento e
   incondicional e 'opposite' nem existe.

3. SCAN APENAS DO NORTE NO NASCIMENTO
   No nascimento de P, todas as celulas ao sul tem indice maior e estao
   vazias. So as 4 direcoes norte podem conter peca. A v4 percorria as 8.
   Aqui o laco quente percorre so 4 direcoes; o que P enxerga ao sul e
   contabilizado depois, quando cada peca sul nasce e olha para o norte.

Mantidos da v4: bitmask, line_masks pre-computadas, contagem incremental com
reversao no backtrack, poda do aliado, colocacao em ordem crescente e a
simetria de gangue (x2 quando b == c, valida porque a troca B<->C nunca tem
ponto fixo). Compativel com Python 3.10.

Uso:  python salao_v5.py n b c
"""

import sys

# indices 0..3 = "norte" (delta faz o indice da celula DIMINUIR),
# indices 4..7 = "sul"   (indice AUMENTA). A ordem importa para a poda.
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1),   # norte: NW, N, NE, W
        (0, 1),  (1, -1), (1, 0),  (1, 1)]     # sul:   E,  SW, S, SE


def precompute(n):
    """line_masks[c][d] = bitmask das celulas alcancaveis a partir de c na
    direcao d. ray_end[c][d] = maior indice de celula nesse raio (-1 se vazio);
    para as direcoes sul isso e a celula mais distante. south_open[c] = numero
    de direcoes sul nao-vazias (usado na poda de nascimento)."""
    line_masks = []
    ray_end = []
    south_open = []
    for r in range(n):
        for col in range(n):
            masks = []
            ends = []
            for (dr, dc) in DIRS:
                mask = 0
                end = -1
                rr, cc = r + dr, col + dc
                while 0 <= rr < n and 0 <= cc < n:
                    idx = rr * n + cc
                    mask |= 1 << idx
                    end = idx            # ultima celula = mais distante
                    rr += dr
                    cc += dc
                masks.append(mask)
                ends.append(end)
            line_masks.append(tuple(masks))
            ray_end.append(tuple(ends))
            south_open.append(sum(1 for d in range(4, 8) if masks[d]))
    return tuple(line_masks), tuple(ray_end), tuple(south_open)


def scan_norte(i, occupied, mine_bits, cell_masks, enemies):
    """Olha as 4 direcoes norte de uma peca nova em i (ao sul tudo vazio).
    Atualiza enemies dos inimigos vistos. Retorna (ok, novos_inimigos,
    mudancas). ok=False se viu aliado (ja revertendo o que tinha mexido)."""
    novos = 0
    mudancas = []
    for d in range(4):
        in_line = occupied & cell_masks[d]
        if in_line == 0:
            continue
        # Norte: peca mais proxima = MAIOR indice = bit mais alto.
        first = in_line.bit_length() - 1
        if (mine_bits >> first) & 1:
            # ALIADO: ramo morre. Desfaz e aborta.
            for pos in mudancas:
                enemies[pos] -= 1
            return False, 0, None
        # Inimigo: P ve este, e este (Q) ganha P como inimigo no sul.
        # Raio sul de Q esta vazio agora => +1 sempre (sem condicional).
        novos += 1
        enemies[first] += 1
        mudancas.append(first)
    return True, novos, mudancas


def conta(start, b_rest, c_rest, b_bits, c_bits,
          enemies, placed, line_masks, ray_end, south_open, n2):
    occupied = b_bits | c_bits

    # ---- FORWARD-CHECKING: alguma peca ja colocada virou impossivel? ----
    # Futuras pecas entram em indices >= start, entao um raio sul so pode
    # render inimigo se estiver vazio E ainda tiver celula em indice >= start.
    # SKIP: peca com >= 2 inimigos esta satisfeita para sempre (inimigos so
    # crescem ao sul), entao nem calculamos seu potencial - so as "em risco".
    for p in placed:
        if enemies[p] >= 2:
            continue
        masks = line_masks[p]
        ends = ray_end[p]
        live = 0
        for d in range(4, 8):
            m = masks[d]
            if m and (occupied & m) == 0 and ends[d] >= start:
                live += 1
        if enemies[p] + live < 2:
            return 0

    # ---- Caso base: todas as pecas colocadas. ----
    if b_rest == 0 and c_rest == 0:
        # A poda contínua nao cobre raios "vivos" que nunca serao preenchidos
        # (a recursao acabou). A verdade-base e esta varredura final.
        for p in placed:
            if enemies[p] < 2:
                return 0
        return 1

    total = 0
    faltando = b_rest + c_rest
    limite = n2 - faltando + 1

    for i in range(start, limite):
        cell_masks = line_masks[i]

        # ===== Tentativa de Bigodudo (B) em i =====
        if b_rest:
            ok, novos, mudancas = scan_norte(i, occupied, b_bits,
                                              cell_masks, enemies)
            if ok:
                if novos + south_open[i] < 2:
                    # poda de nascimento: nunca chegaria a 2 inimigos
                    for pos in mudancas:
                        enemies[pos] -= 1
                else:
                    enemies[i] = novos
                    placed.append(i)
                    total += conta(i + 1, b_rest - 1, c_rest,
                                   b_bits | (1 << i), c_bits,
                                   enemies, placed, line_masks,
                                   ray_end, south_open, n2)
                    placed.pop()
                    enemies[i] = 0
                    for pos in mudancas:
                        enemies[pos] -= 1

        # ===== Tentativa de Capeta (C) em i =====
        if c_rest:
            ok, novos, mudancas = scan_norte(i, occupied, c_bits,
                                              cell_masks, enemies)
            if ok:
                if novos + south_open[i] < 2:
                    for pos in mudancas:
                        enemies[pos] -= 1
                else:
                    enemies[i] = novos
                    placed.append(i)
                    total += conta(i + 1, b_rest, c_rest - 1,
                                   b_bits, c_bits | (1 << i),
                                   enemies, placed, line_masks,
                                   ray_end, south_open, n2)
                    placed.pop()
                    enemies[i] = 0
                    for pos in mudancas:
                        enemies[pos] -= 1

    return total


def conta_b_primeiro(b_rest, c_rest, enemies, placed,
                     line_masks, ray_end, south_open, n2):
    """Top-level que coloca BIGODUDO como primeira peca. Simetria de gangue:
    chama isso e multiplica por 2 (a troca B<->C nao tem ponto fixo)."""
    total = 0
    faltando = b_rest + c_rest
    limite = n2 - faltando + 1
    for i in range(limite):
        # Tabuleiro vazio: sem inimigos ao norte. Poda so por south_open.
        if south_open[i] < 2:
            continue
        enemies[i] = 0
        placed.append(i)
        total += conta(i + 1, b_rest - 1, c_rest, 1 << i, 0,
                       enemies, placed, line_masks, ray_end, south_open, n2)
        placed.pop()
        enemies[i] = 0
    return total


def main():
    n, b, c = (int(x) for x in sys.argv[1:4])
    n2 = n * n
    line_masks, ray_end, south_open = precompute(n)
    enemies = [0] * n2
    placed = []

    if b == c and b >= 1:
        resultado = 2 * conta_b_primeiro(b, c, enemies, placed,
                                          line_masks, ray_end, south_open, n2)
    else:
        resultado = conta(0, b, c, 0, 0, enemies, placed,
                          line_masks, ray_end, south_open, n2)
    print(resultado)


if __name__ == '__main__':
    main()
