# Explicação do código — `salao_v5.py` e `salao_v5.c`

> Acompanha o raciocínio de [`PLANO.md`](PLANO.md). Aqui o foco é **como** o código funciona,
> trecho a trecho. Também explico o oráculo `salao_brute.py`.

Índice:

1. [Modelo de dados e convenções](#1-modelo-de-dados-e-convenções)
2. [Pré-computação](#2-pré-computação)
3. [Colocar uma peça: o scan do norte](#3-colocar-uma-peça-o-scan-do-norte)
4. [A recursão e as três podas](#4-a-recursão-e-as-três-podas)
5. [Simetria de gangue](#5-simetria-de-gangue)
6. [A versão em C](#6-a-versão-em-c)
7. [O oráculo força-bruta](#7-o-oráculo-força-bruta)

---

## 1. Modelo de dados e convenções

Cada célula `(r, col)` recebe o índice `r*n + col` (0 a n²−1). O tabuleiro é um
**bitmask**: dois inteiros, `b_bits` e `c_bits`, com o bit `i` ligado quando há um Bigodudo
/ Capeta na célula `i`. `occupied = b_bits | c_bits`.

As 8 direções são ordenadas de propósito: **as 4 primeiras são "norte"** (o índice da
célula *diminui*) e **as 4 últimas são "sul"** (o índice *aumenta*):

```python
# salao_v5.py
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1),   # norte: NW, N, NE, W
        (0, 1),  (1, -1), (1, 0),  (1, 1)]     # sul:   E,  SW, S, SE
```

Essa ordenação é a base de tudo: como **colocamos as peças em ordem crescente de índice**,
quando uma peça nova entra na célula `i`, **todas as peças já no tabuleiro estão ao norte**
(índice menor) e **todo o sul está vazio**. Isso "sela" o norte e torna a contagem
incremental possível.

---

## 2. Pré-computação

Calculada **uma vez** no início. Para cada célula e cada direção, percorremos o raio até a
borda, montando três estruturas:

```python
# salao_v5.py — precompute(n)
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
```

- **`line_masks[c][d]`** — bitmask de todas as células do raio que parte de `c` na direção
  `d`. Achar a peça mais próxima vira um `AND` seguido de uma operação de bit, sem loop.
- **`ray_end[c][d]`** — maior índice de célula do raio (−1 se vazio). Para direções sul,
  como o índice cresce, é a célula **mais distante**. Usado na poda de forward-checking.
- **`south_open[c]`** — quantas direções sul de `c` são não-vazias. Usado na poda de
  nascimento.

---

## 3. Colocar uma peça: o scan do norte

Aqui mora a maior limpeza de constante. Como **o sul está sempre vazio** no nascimento de
uma peça, só precisamos olhar as **4 direções norte** (a v4 olhava as 8):

```python
# salao_v5.py — scan_norte(...)
for d in range(4):                              # <- só o norte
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
```

Três detalhes finos:

1. **`in_line.bit_length() - 1`** dá o bit ligado mais alto = a peça de **maior índice**
   dentro do raio norte = a **mais próxima** da peça nova. (No sul seria o bit mais baixo,
   mas não precisamos disso aqui.)

2. **Poda do aliado:** se a peça mais próxima é da minha gangue (`mine_bits`), o ramo morre
   imediatamente — antes de modificar o tabuleiro. É a manutenção da 2-coloração própria
   descrita no `PLANO.md`.

3. **Incremento incondicional** de `enemies[first]`. Esta é a correção do *código morto* da
   v4: a peça `Q` (mais próxima ao norte) agora vê a peça nova `P` como o inimigo mais
   próximo na sua direção sul. Como o raio sul de `Q` estava comprovadamente vazio, `Q`
   **sempre** ganha +1. A v4 testava uma condição que era sempre verdadeira. A lista
   `mudancas` registra cada `enemies[...]` mexido, para reverter no backtrack.

> Os inimigos que **`P` vê ao sul** não são contados agora: serão somados depois, quando
> cada peça do sul nascer e olhar para o norte e encontrar `P`. A contagem é simétrica e
> consistente.

---

## 4. A recursão e as três podas

A função `conta(...)` aplica, nesta ordem: **(1)** forward-checking contínuo, **(2)** caso
base, e dentro do laço **(3)** poda de nascimento.

### Poda 1 — forward-checking contínuo (a grande novidade)

Logo na entrada, varremos **todas** as peças já colocadas e checamos se alguma já é
impossível:

```python
# salao_v5.py — conta(...)
for p in placed:
    if enemies[p] >= 2:
        continue                      # ja satisfeita para sempre
    masks = line_masks[p]
    ends = ray_end[p]
    live = 0
    for d in range(4, 8):
        m = masks[d]
        if m and (occupied & m) == 0 and ends[d] >= start:
            live += 1
    if enemies[p] + live < 2:
        return 0
```

`live` conta as direções sul de `p` que **ainda podem render inimigo**: o raio precisa
existir (`m`), estar vazio (`(occupied & m) == 0`) e ter pelo menos uma célula em índice
`≥ start` (`ends[d] >= start`), pois futuras peças só entram a partir de `start`. Se
`enemies[p] + live < 2`, a peça `p` **nunca** chegará a 2 inimigos → a subárvore inteira é
podada. A v4 só descobria isso na folha.

> **O `if enemies[p] >= 2: continue` é crítico para o desempenho.** Esse forward-check roda
> em *todo* nó; sem o skip, em casos densos (ex.: `6 4 4`) ele varria as 8 direções de cada
> peça à toa e deixava a v5 **mais lenta que a v4**. Como inimigos só aumentam ao sul, uma
> peça que já vê ≥ 2 está satisfeita para sempre — pulamos o cálculo caro de bitmask e só
> reavaliamos as peças ainda "em risco".

### Poda 2 — caso base

Quando não há mais peças a colocar, validamos de verdade:

```python
# salao_v5.py — conta(...)
if b_rest == 0 and c_rest == 0:
    for p in placed:
        if enemies[p] < 2:
            return 0
    return 1
```

Esta varredura é necessária porque a poda 1 trabalha com uma **cota superior** (`live`):
um raio pode estar "vivo" mas nunca vir a ser preenchido (a recursão acabou). A checagem
na folha é a verdade-base.

### Poda 3 — nascimento, dentro do laço

Para cada célula `i` e cada cor, tentamos colocar a peça. Após o `scan_norte`:

```python
# salao_v5.py — conta(...), ramo do Bigodudo (o do Capeta é simétrico)
if b_rest:
    ok, novos, mudancas = scan_norte(i, occupied, b_bits, cell_masks, enemies)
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
```

`novos + south_open[i]` é o potencial máximo da peça recém-nascida (inimigos já vistos ao
norte + todas as direções sul abertas). Se `< 2`, ela jamais cumprirá a regra → desfaz e
pula. Repare no padrão **modifica → recursão → reverte** (`placed.append`/`pop`,
`enemies[i] = novos`/`0`, e o desfazer de `mudancas`): é o backtracking puro, sem cópia de
estado.

O `limite` do laço evita tentar células sem espaço para as peças restantes:

```python
faltando = b_rest + c_rest
limite = n2 - faltando + 1
for i in range(start, limite):
```

---

## 5. Simetria de gangue

Quando `b == c`, toda configuração válida tem uma "irmã" trocando todos os B por C. Como
essa troca **nunca** produz a mesma configuração (não há ponto fixo), basta contar metade e
multiplicar por 2. Forçamos a primeira peça a ser Bigodudo:

```python
# salao_v5.py
if b == c and b >= 1:
    resultado = 2 * conta_b_primeiro(b, c, enemies, placed,
                                      line_masks, ray_end, south_open, n2)
else:
    resultado = conta(0, b, c, 0, 0, enemies, placed,
                      line_masks, ray_end, south_open, n2)
```

```python
# salao_v5.py — conta_b_primeiro(...)
for i in range(limite):
    # Tabuleiro vazio: sem inimigos ao norte. Poda so por south_open.
    if south_open[i] < 2:
        continue
    enemies[i] = 0
    placed.append(i)
    total += conta(i + 1, b_rest - 1, c_rest, 1 << i, 0, ...)
    placed.pop()
    enemies[i] = 0
```

Como o tabuleiro começa vazio, a única peça norte não existe e a poda de nascimento se
reduz a `south_open[i] < 2`.

---

## 6. A versão em C

Porte direto, com a mesma lógica. Duas diferenças de implementação valem nota.

### 6.1 Bitmask de 128 bits

Como `n ≤ 10 ⇒ n² ≤ 100`, um inteiro de 64 bits não basta. Usamos `unsigned __int128`:

```c
// salao_v5.c
typedef unsigned __int128 u128;

static u128 line_masks[MAXC][8];
```

A peça norte mais próxima (bit mais alto) é achada com `__builtin_clzll` sobre as duas
metades de 64 bits:

```c
// salao_v5.c — indice do bit mais alto setado (v != 0)
static inline int hi_bit(u128 v) {
    uint64_t hi = (uint64_t)(v >> 64);
    if (hi) return 127 - __builtin_clzll(hi);
    return 63 - __builtin_clzll((uint64_t)v);
}
```

> `unsigned __int128` existe em **GCC/Clang** (MinGW/MSYS2 no Windows), **não** no MSVC.
> Compile com `gcc -O2 -o salao_v5.exe salao_v5.c`.

### 6.2 Ramos B e C unificados

Onde o Python repete o bloco para B e para C, o C usa um laço sobre as duas cores,
selecionando a máscara "minha gangue" por parâmetro:

```c
// salao_v5.c — conta(...)
for (int color = 0; color < 2; color++) {
    int rest = (color == 0) ? b_rest : c_rest;
    if (!rest) continue;
    u128 mine = (color == 0) ? b_bits : c_bits;

    /* scan apenas das 4 direcoes norte (sul vazio no nascimento) */
    int novos = 0, mud[4], nmud = 0, ally = 0;
    for (int d = 0; d < 4; d++) {
        u128 in_line = occupied & line_masks[i][d];
        if (in_line == 0) continue;
        int first = hi_bit(in_line);          /* mais proximo */
        if ((mine >> first) & 1) { ally = 1; break; }
        novos++;
        enemies[first]++;                      /* +1 sempre */
        mud[nmud++] = first;
    }
    if (ally || novos + south_open[i] < 2) {   /* poda aliado + nascimento */
        for (int t = 0; t < nmud; t++) enemies[mud[t]]--;
        continue;
    }
    /* ... modifica, recursão, reverte ... */
}
```

Repare que a poda do aliado e a de nascimento foram fundidas numa única condição
`if (ally || novos + south_open[i] < 2)`. O forward-checking contínuo e o caso base são
idênticos aos do Python (varredura de `placed` no topo de `conta`).

---

## 7. O oráculo força-bruta

`salao_brute.py` **não tem nenhuma esperteza** — é a verdade-base. Ele enumera todas as
escolhas de células e todas as rotulagens B/C e checa cada regra do zero:

```python
# salao_brute.py
for combo in combinations(celulas, k):          # quais celulas ocupar
    for b_idx in combinations(range(k), b):      # quais delas sao B
        b_set = set(b_idx)
        board = {cell: ('b' if i in b_set else 'c')
                 for i, cell in enumerate(combo)}
        if valido(board, n):
            total += 1
```

A checagem re-anda as 8 direções para cada peça, parando na primeira que encontra (visão
bloqueada):

```python
# salao_brute.py — primeira_peca_visivel(...)
for dr, dc in DIRS:
    rr, cc = r + dr, c + dc
    while 0 <= rr < n and 0 <= cc < n:
        g = board.get((rr, cc))
        if g is not None:
            vistas.append(g)      # so a PRIMEIRA peca de cada direcao
            break
        rr += dr
        cc += dc
```

```python
# salao_brute.py — valido(...)
inimigos = sum(1 for g in vistas if g != gang)
aliados  = sum(1 for g in vistas if g == gang)
if aliados > 0 or inimigos < 2:
    return False
```

É lento (custo combinatório pleno), mas para `n ≤ 5` e `b+c ≤ 6` roda rápido e prova a
correção tanto da v5 quanto da própria v4 — qualquer divergência aponta um bug.
