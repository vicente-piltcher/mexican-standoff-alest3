# Plano e Análise — Desafio do Salão (versão 5)

> Documento de planejamento e raciocínio de especialista por trás de `salao_v5.py`
> e `salao_v5.c`. A explicação detalhada do código fica em [`CODIGO.md`](CODIGO.md).

---

## 1. Contexto

`salao_v4.py` resolve o desafio descrito em `quest.txt`: **contar** de quantas formas
se pode posicionar `b` Bigodudos (B) e `c` Capetas (C) num tabuleiro `n×n` de modo que
**todo** pistoleiro, olhando nas 8 direções de rainha mas **com a visão bloqueada pela
primeira peça** em cada direção, enxergue:

- **zero aliados** (peças da própria gangue), e
- **pelo menos 2 inimigos** (peças da outra gangue).

A v4 já era uma solução **competente** — não ingênua. O trabalho de especialista pedido foi:

1. entender o problema a fundo;
2. identificar lógica que gasta processamento à toa;
3. apontar as *gafes de raciocínio*;
4. propor uma versão própria, com excelência.

**Decisão tomada com o usuário:** entregar em **C** (velocidade máxima) **e** em
**Python 3.10** (mesma faixa da v4, para comparação justa), com foco em **poda forte +
limpezas de constante** — sem implementar simetria de tabuleiro (justificativa na seção 4).

---

## 2. Entendimento do problema (a reformulação que guia tudo)

As peças colocadas formam um **grafo de visibilidade** `G`:

- **vértices** = células ocupadas;
- **arestas** = pares de peças consecutivas numa mesma linha / coluna / diagonal, **sem
  outra peça entre elas** (é o efeito do bloqueio de visão).

As duas regras viram então duas condições sobre `G` + a rotulação B/C:

| Regra do enunciado | Tradução em teoria dos grafos |
|---|---|
| Nenhum aliado visível | A rotulação B/C é uma **2-coloração própria** de `G` (vizinhos têm cores distintas) ⇒ `G` precisa ser **bipartido**. |
| Pelo menos 2 inimigos | Como todo vizinho é inimigo, equivale a **grau ≥ 2** em todo vértice. |

> **Por que isso importa:** essa visão mostra que a poda do aliado da v4 nada mais é do
> que *manter a coloração própria durante a construção*, e que a colocação em ordem
> crescente de índice é uma **escolha acertada** (não uma limitação) — ela permite contar
> incrementalmente sem reprocessar.

### Confirmação manual da regra

Primeiro tabuleiro-exemplo de `quest.txt`:

```
. . . . b      <- B em (0,4)
. b c . .
. . . b c      <- C em (2,4)
b c . . .      <- C em (3,1)
. . b . .
```

O B em `(0,4)` enxerga, com visão bloqueada: o C em `(2,4)` (descendo a coluna 4) e o C
em `(3,1)` (descendo a diagonal sudoeste). Dois inimigos, nenhum aliado → **válido**.
A regra de visão bloqueada + 2 inimigos confere.

---

## 3. Auditoria da v4

### 3.1 O que estava certo (mantido na v5)

- Tabuleiro em **bitmask** (inteiro com 1 bit por célula).
- `line_masks` **pré-computadas** (máscara de cada raio de visão).
- Peça mais próxima achada por operação de bit (`bit_length()` / `x & -x`).
- **Contagem incremental** de inimigos com reversão no backtrack.
- **Poda do aliado** durante a recursão (mata o ramo antes de descer).
- **Colocação em ordem crescente** de índice de célula (sela o "norte").
- **Simetria de gangue** ×2 quando `b == c` — válida porque a troca B↔C **não tem ponto
  fixo** (nenhuma configuração é igual a si mesma após trocar todas as cores).

### 3.2 Falhas de lógica / processamento desnecessário

**(1) Código morto na direção oposta** *(linhas 144–149 e 190–193 da v4)*

Ao colocar uma peça nova `P` e ver o inimigo mais próximo `Q` ao norte, a v4 testava
`if (occupied & line_opp) == 0` antes de incrementar `counts[Q]`. Mas, como as peças
entram em **ordem crescente**, e `Q` é a peça mais próxima (nada entre `Q` e `P`, e nada
depois de `P` ainda foi colocado), o raio sul de `Q` está **sempre** vazio nesse instante.
A condição é **sempre verdadeira** e o `else` é **inalcançável**.

> Custo desperdiçado: a cada inimigo, um AND de 128 bits e o índice `opposite[d]`, além de
> manter o array `opposite` inteiro. **Solução:** incremento incondicional; `opposite`
> deixa de existir.

**(2) Poda de potencial só no nascimento da peça** — *a maior perda*

A v4 só verificava `novos_inimigos + open_southern < 2` no **instante em que a peça
nascia**. Ela **nunca reavaliava** uma peça **antiga** cujas direções sul vão "fechando"
sem inimigo conforme o tabuleiro enche. Resultado: ela mergulha em subárvores **já
condenadas** por uma peça antiga e só descobre o fracasso lá na folha (a varredura final
`counts[i] < 2`). Em casos esparsos e difíceis (ex.: `10 5 5`), isso visita um mar de
estados inúteis.

**(3) Scan das 8 direções no nascimento**

No nascimento de `P`, todas as células ao **sul** têm índice maior e estão vazias. Só as
**4 direções norte** podem conter peça. A v4 percorria as 8 (computando `in_line` do sul
só para sempre dar 0 e contar `open_southern`).

**(4) Duplicação dos blocos B e C** no laço quente — mesma lógica copiada, custa
manutenção e esconde oportunidades de otimização.

### 3.3 Gafes de raciocínio nas anotações (`sugestão.txt`)

- **"Simetrias do tabuleiro: divide por até 8" — gafe.** Rotações/reflexões **não**
  aceleram a *contagem exata* de forma trivial: configurações simétricas são **pontos
  fixos**, então as órbitas **não** têm todas tamanho 8. O lema de Burnside conta
  *órbitas*, não o total pedido; o termo da identidade (= a resposta que queremos) não é
  reduzido. Diferente da gangue, a simetria de tabuleiro **tem pontos fixos** ⇒ não dá
  fator limpo. **Por isso a v5 não a implementa.**

- **"MRV / ordenar por restrição" — gafe de contexto.** MRV (*Minimum Remaining Values*)
  serve para *achar uma* solução / problemas de satisfação. Aqui é **contagem exaustiva**
  (visitar todas as soluções). Reordenar quebraria a invariante "norte selado" que torna a
  contagem incremental correta e barata, **sem ganho**.

- A tabela de explosão combinatória das anotações está **correta** e é útil; o equívoco é
  a conclusão de que "toda otimização tira a simplicidade" — é o que abre espaço para a v5.

---

## 4. A versão 5 — algoritmo proposto

Mesma espinha da v4, com **uma mudança grande** e **duas de constante**, mais validação
independente.

### A. Forward-checking contínuo *(contribuição central)*

Mantemos, por peça já colocada `P`:

- `enemies[P]`: inimigos vistos até agora (norte no nascimento + sul acumulado);
- `ray_end[cell][d]` (pré-computado): maior índice de célula de cada raio sul.

Na **fronteira** `start` (futuras peças entram em índices `≥ start`), definimos:

```
potencial(P) = enemies[P] + (nº de raios sul de P vazios E com ray_end ≥ start)
```

Cada direção rende **no máximo 1** inimigo no futuro (a 1ª peça do raio bloqueia o resto),
logo isso é uma **cota superior válida**.

**Poda:** no início de **cada** chamada recursiva, se **algum** `P` colocado tem
`potencial(P) < 2`, retorna 0 — a subárvore inteira está condenada (futuras peças só entram
em índices `≥ start` e a fronteira nunca recua). Custo `~ (peças colocadas) × 4` por nó:
desprezível, e poda subárvores inteiras assim que a fronteira passa do último raio sul de
uma peça antiga.

> Aplicada à peça recém-nascida com `start = i+1`, essa fórmula reproduz exatamente a poda
> de nascimento da v4 — então as duas convivem coerentemente.

### B. Limpezas de constante

- Incremento **incondicional** de `enemies[Q]` (item 3.2.1) — `opposite` eliminado.
- **Scan só das 4 direções norte** no nascimento (item 3.2.3) — metade do laço quente.
- Pilha `placed` (push ao colocar, pop no backtrack) para iterar as peças colocadas.
- Mantida a **checagem na folha** (`enemies[P] ≥ 2`): é a verdade-base que cobre o caso de
  a recursão terminar com raios sul ainda "vivos" porém nunca preenchidos.
- Mantida a **simetria de gangue** ×2 e a colocação em ordem crescente.
- No C, os ramos B e C foram **unificados** num laço `for (color = 0; color < 2; ...)`.

### C. Detalhes do porte em C

- `n ≤ 10 ⇒ n² ≤ 100 bits`: máscaras em **`unsigned __int128`** (cabe em 128 bits).
- Bit mais alto (peça norte mais próxima) via `__builtin_clzll` sobre as duas metades de
  64 bits.
- `line_masks`, `ray_end`, `south_open` pré-computados; `enemies[]` e a pilha `placed[]`
  como buffers globais reutilizados.
- Mesma interface da v4: `salao_v5 n b c`.

> **Observação:** `unsigned __int128` é suportado por **GCC/Clang** (MinGW/MSYS2 no
> Windows), **não** pelo MSVC.

---

## 5. Arquivos produzidos

| Arquivo | Papel |
|---|---|
| `salao_v5.py` | Versão Python 3.10 (legível, poda forte). |
| `salao_v5.c` | Versão C (`__int128`, máxima velocidade). |
| `salao_brute.py` | **Oráculo** força-bruta independente: enumera tudo e checa as regras do zero. Verdade-base para casos pequenos — valida inclusive a própria v4. |

---

## 6. Plano de verificação (end-to-end)

1. **Correção contra o oráculo** — para `n ∈ {1..5}` e `b, c` pequenos (`b+c ≤ 6`),
   comparar `salao_brute.py` × `salao_v5.py` × `salao_v4.py`. Os três devem **bater** em
   todos os casos (detecta tanto bug meu quanto eventual bug da v4).

2. **C × Python idênticos** — compilar com `gcc -O2 -o salao_v5 salao_v5.c` e conferir que
   `salao_v5` == `salao_v5.py` na bateria acima e nos casos do enunciado (`5 3 5`, `6 4 2`).

3. **Performance** — cronometrar `6 4 4`, `6 4 2` e tentar `10 5 5`, comparando
   v4 × v5(py) × v5(C). Esperado: v5(py) mais rápida que a v4 nos casos esparsos pela poda
   contínua; v5(C) resolve `10 5 5` em tempo viável.

4. **Sanidade da regra** — confirmar que cada tabuleiro-exemplo de `quest.txt` é
   classificado como válido pelo checador do `salao_brute.py`.

### Comandos (PowerShell)

```powershell
# 1. correção (oráculo é lento: fique em n<=5, b+c<=6)
python salao_brute.py 5 2 2
python salao_v4.py    5 2 2
python salao_v5.py    5 2 2
.\salao_v5.exe        5 2 2

# 2. C vs Python em casos maiores
python salao_v5.py 6 4 4 ;  .\salao_v5.exe 6 4 4

# 3. performance
Measure-Command { python salao_v4.py 6 4 4 }
Measure-Command { python salao_v5.py 6 4 4 }
Measure-Command { .\salao_v5.exe      6 4 4 }
```
