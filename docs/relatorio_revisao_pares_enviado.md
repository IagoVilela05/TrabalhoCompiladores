# Relatório de Revisão por Pares — Módulo 5 (ECOI2219)

**Avaliação Técnica do Compilador µC Estendido (Trilha A — `switch`/`case`/`default`, `%`, `++`, `--`)**

---

## 1. Identificação da Revisão

| Campo | Informação |
| :--- | :--- |
| **Disciplina** | ECOI2219 — Compiladores (UNIFEI — Campus Avançado de Itabira) |
| **Atividade** | Módulo 5 — Sprint 3 (Revisão por Pares) |
| **Equipe Avaliada** | Frederico Pires de Moraes Gomes, Gustavo Felipe Ferreira Soares, João Vitor Silva, Ricardo Ruiz Rubio, Ryan Pablo Coelho Luiz |
| **Trilha Avaliada** | Trilha A — Estender a linguagem µC (`switch`/`case`/`default`, `%`, `++`, `--`) |
| **Pacote Analisado** | `modulo5_trilha_a.zip` (`src/`, `mepa/`, `corpus/`, `examples/`, `tests/`, `docs/`, `README.md`) |
| **Equipe Revisora** | Iago Vieira Vilela, Matheus Lucas Tavares Bueno, Pedro Fernandes Aguiar, Robson Dias Carvalho Soares |
| **Data da Revisão** | 06/12/2026 |

---

## 2. Síntese por Critério de Avaliação

O projeto foi extraído e executado em ambiente limpo (Python 3.12 + `ply==3.11`) seguindo integralmente as instruções de `README.md` (`python tests/run_all_tests.py` e `python -m src.cli examples/demo_classificador.uc --show-phases --run`), além de uma bateria complementar de **28 casos de borda** elaborada pela equipe revisora para testar arranjos multidimensionais, expressões encadeadas com `%`, alocação entre blocos/desvios, casos extremos do `switch`, tipos de ponto flutuante e comando `read`.

| Critério (Peso) | Estado Atual | Evidência Observada | Pontos de Atenção |
| :--- | :--- | :--- | :--- |
| **Funcionalidade (30%)** | Atendido nos casos principais; falhas em casos compostos/encadeados | `13/13` válidos e `7/7` erros do corpus oficial passam; `fib_lab3.uc` (1, 10, 20) passa; `6/6` exemplos da Trilha A (incl. `demo_classificador.uc` → `2, 2, 2, 2, 38`) e `5/5` erros passam no MEPA 5.0. | **Aliasing em matrizes 2D (`int[3][4]`)** por inversão de dimensões; **explosão $O(2^k)$ em `%` encadeado** estoura `programsize=500`. |
| **Cobertura (25%)** | Integrada às 4 fases | Novos tokens, gramática LALR(1) genuinamente com `0 S/R` e `0 R/R` (`debug=True`), tabela de símbolos e geração MVP funcionando ponta a ponta. | Semântica de `%` com negativos (`-7 % 3` = `2`); `read(bool)` aceito sem erro; `case -1:` aceito para seletora `char`. |
| **Organização (15%)** | Excelente modularização e reprodutibilidade | Separação limpa em `src/` (`types_sym.py`, `codegen.py`, `lexer.py`, `parser.py`, `cli.py`), `README.md` objetivo e suíte `tests/run_all_tests.py`. | Crescimento monotônico de `next_offset` gera `AMEM gap` morto entre blocos/switches sequenciais; ausência de `.git` no pacote. |
| **Prontidão para o Vídeo (15%)** | Pronta para roteiro | `cli.py --show-phases --run` exibe todas as 4 fases (com números de linha reais) e há roteiro estruturado para os 5 integrantes em `docs/roteiro_video.md`. | Necessário inicializar o repositório Git com tag `modulo5-final` e `git log -1` visível antes da gravação. |

---

## 3. Pontos Fortes Verificados

1. **Verificação honesta da gramática PLY (`debug=True`):** `tests/test_corpus_sprint1.py` instancia `build_parser(debug=True)` com `PlyLogger(sys.stderr)` e comprova **0 conflitos shift/reduce e 0 reduce/reduce** usando precedência explícita (`%prec IFX`), sem mascarar avisos do gerador.
2. **Tabela de despacho ao final do `switch` com *backpatching*:** a decisão de emitir os corpos dos casos em sequência e posicionar `L_dispatch` ao final do `switch` (`src/parser.py`, L477–511) viabiliza *fall-through* natural e `default:` em qualquer posição em passagem única.
3. **Equilíbrio de pilha no `break` unificado (`break_stack`):** tanto `while`/`do-while` quanto `switch` compartilham `break_stack` (`src/parser.py`, L517–529), liberando via `DMEM` os blocos internos abandonados e validando o comportamento em teste de estresse com 50 iterações (`1776 instruções executadas`).
4. **Incremento/decremento indireto sem dupla avaliação:** `p_statement_inc_dec` (`src/parser.py`, L210–234) salva o endereço calculado no slot temporário (`ARMZ 0,temp` → `CRVI 0,temp` → `CRCT 1` → `SOMA`/`SUBT` → `ARMI 0,temp`), funcionando corretamente para `cont[0]++`, `r.campo--` e `#p++`.
5. **CLI completa e didática (`src/cli.py`):** `--show-phases --run` imprime tokens, derivações com linha real (`linha_0=0`), tabela de símbolos por escopo, código MEPA e saída executada em um único comando — ideal para a demonstração em tomada única.

---

## 4. Problemas Identificados e Correções Recomendadas

| ID / Prioridade | Categoria | Problema | Localização |
| :--- | :--- | :--- | :--- |
| **P1 — Alta** | Semântica / Geração | Aliasing de memória em matrizes 2D por ordem invertida de construção de `Array` | `src/parser.py` (L119–123) |
| **P2 — Alta** | Geração de Código | Explosão exponencial $O(2^k)$ em `%` encadeado estoura `programsize=500` do MEPA | `src/parser.py` (L688–699) |
| **P3 — Média** | Semântica / Docs | Semântica de `%` com dividendo negativo (`-7 % 3 == 2`) não documentada nem testada | `src/parser.py` (L697), `docs/especificacao_extensao.md` |
| **P4 — Média** | Memória / Codegen | `next_offset` monotônico gera alocações mortas (`AMEM gap`) acumuladas entre blocos e `switch`es | `src/codegen.py` (L122–166), `src/parser.py` (L386–396) |
| **P5 — Baixa** | Semântica / Repo | `read(bool)` permitido; falta checagem de faixa em `case` para `char`; pacote sem `.git` | `src/parser.py` (L249–257, L436–448) |

### P1. Aliasing de memória em arranjos 2D (Prioridade Alta)

**Descrição:**  
Na regra `p_type_array` (`src/parser.py`, L119–123), a recursão à esquerda constrói `int[3][4] m;` como `Array(4, Array(3, Int))` em vez de `Array(3, Array(4, Int))`. Como resultado, a dimensão mais à esquerda (`[3]`) passa a ter passo de 12 bytes (`3 * 4`) e a dimensão interna (`[4]`) fica com passo de 4 bytes, fazendo posições distintas da matriz colidirem no mesmo endereço de memória.

**Caso de reprodução:**
```c
{
  int[3][4] m;
  m[0][3] = 11;
  m[1][0] = 22;
  print(m[0][3]);
  print(m[1][0]);
}
```
- *Código gerado:* emite `INDX 12` seguido de `INDX 4` para ambos os acessos (`m[0][3]` → `0*12 + 3*4 = 12` e `m[1][0]` → `1*12 + 0*4 = 12`).
- *Comportamento observado:* `m[1][0] = 22` sobrescreve `m[0][3]`, imprimindo **`22` e `22`**.
- *Comportamento esperado:* imprimir **`11` e `22`** (passo 16 para linhas de 4 inteiros e passo 4 para colunas).

**Sugestão de correção:**  
Construir as dimensões da direita para a esquerda (coletando uma lista `dims` ou invertendo o aninhamento de `Array` ao finalizar `type`), de modo que `int[3][4]` gere `Array(3, Array(4, Int))` — exatamente como `Parser.java` da referência. *(Observação: `array_2d.uc` do corpus não detectou o erro porque acessa apenas `m[1][2]` isoladamente).*

---

### P2. Explosão exponencial de código em `%` encadeado (Prioridade Alta)

**Descrição:**  
Em `p_term_modulo` (`src/parser.py`, L697):
```python
mod_code = left.code + left.code + right.code + ("DIVI",) + right.code + ("MULT", "SUBT")
```
Como `left.code` é duplicado **duas vezes** e `right.code` também **duas vezes**, o tamanho do código gerado cresce exponencialmente em $O(2^k)$ para expressões com $k$ operadores `%` encadeados (ex.: `a % b % c % ...`), além de reavaliar eventuais acessos indiretos.

**Casos de reprodução:**
1. Encadeamento à esquerda com 8 operadores `%`:
   ```c
   {
     int x;
     x = 1000;
     print(x % 97 % 89 % 83 % 79 % 73 % 71 % 67 % 61);
   }
   ```
   - *Comportamento observado:* gera **1.540 linhas** de código MEPA e falha na execução com `"Programa muito grande; use a opção '--programsize'"` (limite padrão `500` do `mepa_pt.py`).
2. Aninhamento à direita (`a % (b % (c % ...))`) também falha na execução com `"Valor inválido encontrado durante a interpretação da instrução 101"`.

**Sugestão de correção:**  
Reservar dois temporários escalares no frame (ou reutilizar slots temporários dedicados para `lhs` e `rhs` em `%`), avaliando `left.code` e `right.code` **apenas uma vez** cada (`ARMZ 0,tmp_a`, `ARMZ 0,tmp_b`, depois `CRVL 0,tmp_a`, `CRVL 0,tmp_a`, `CRVL 0,tmp_b`, `DIVI`, `CRVL 0,tmp_b`, `MULT`, `SUBT`). Isso reduz o crescimento de $O(2^k)$ para linear $O(k)$.

---

### P3. Semântica de `%` com operandos negativos (Prioridade Média)

**Descrição:**  
O interpretador `mepa/mepa_interp.py` executa `DIVI` em Python usando divisão inteira truncada em direção a $-\infty$ (`a // b`), e não em direção a zero (como em C). Consequentemente, `-7 / 3` resulta em `-3` no MEPA, fazendo `a - (a / b) * b` para `-7 % 3` produzir **`2`** (em vez de `-1`, esperado na sintaxe C).

**Caso de reprodução:**
```c
{ int a; int b; a = -7; b = 3; print(a % b); print((-7) / 3); }
```
- *Comportamento observado:* imprime `2` e `-3`.

**Sugestão de correção:**  
Documentar explicitamente em `docs/especificacao_extensao.md` (Seção 3 e 4) que `%` herda a semântica de divisão *floor* do interpretador MEPA 5.0 (`DIVI`), ou adicionar um caso de teste cobrindo operandos negativos para explicitar o contrato adotado.

---

### P4. Alocações mortas acumuladas (`AMEM gap`) entre blocos e `switch`es sequenciais (Prioridade Média)

**Descrição:**  
Em `src/codegen.py` (`begin_block`, L122–126) e `src/parser.py` (`p_switch_head`, L387–390), `next_offset` nunca retrocede quando um bloco fecha (`end_block` restaura `active_offset`, mas mantém `next_offset`). Ao abrir um novo bloco ou `switch` subsequente, o compilador preenche `gap = next_offset - active_offset` emitindo `AMEM gap`.

**Caso de reprodução:**
```c
{
  int x;
  { int[100] a; a[0] = 1; }
  { int[100] b; b[0] = 2; }
  x = 1;
  switch (x) { case 1: print(x); break; }
}
```
- *Comportamento observado:* o `switch` emite `AMEM 808` (`reserva de offsets anteriores`) + `AMEM 4` (`switch_val`), alocando **812 células na pilha** para armazenar apenas 1 inteiro (`switch_val`), o que pode atingir `stacksize=500` em programas com poucos blocos sequenciais grandes.

**Sugestão de correção:**  
Restaurar `next_offset = saved_active` (ou `block_offsets[-1]`) no encerramento de blocos (`end_block`) e de `switch` (`p_statement_switch`), já que as variáveis locais daquele escopo foram formalmente liberadas pelo `DMEM`.

---

### P5. Checagens semânticas pontuais e empacotamento Git (Prioridade Baixa)

- **`read(bool)` aceito sem erro (`src/parser.py`, L249–257):** `p_statement_read` rejeita apenas `(Array, Record, Pointer)`, permitindo `bool b; read(b);`. Uma entrada inteira como `5` é gravada em `b`, tornando `if (b)` verdadeiro. Recomenda-se restringir `read` a tipos numéricos (`numeric(location.type_name)`), alinhado ao comportamento de `print` e do compilador de referência.
- **Faixa de `case` para seletora `char` (`src/parser.py`, L436–448):** `switch (c)` com `char c;` aceita `case -1:` ou constantes fora de `[0..255]` sem aviso ou validação de tipo/faixa entre seletora `char` e constante `const_val`.
- **Repositório Git ausente no pacote:** `modulo5_trilha_a.zip` não inclui o diretório `.git`. Lembrem-se de manter o histórico Git ativo na máquina da gravação para exibir `git log -1 --format='%h %s'` e a tag `modulo5-final` na entrega final.

---

## 5. Checklist para a Entrega Final (09/12/2026)

1. Corrigir **P1** (ordem de dimensões em `Array` 2D) e **P2** (avaliar `left` e `right` uma única vez em `%` para evitar explosão $O(2^k)$), adicionando os respectivos testes em `tests/test_trilha_a.py`.
2. Avaliar a correção de **P4** (`next_offset` ao fechar blocos/`switch`), **P5** (`read(bool)`) e documentar **P3** (`%` com negativos).
3. Preparar a resposta no bloco **6:00–6:50** do vídeo (`docs/roteiro_video.md`) explicando o que foi corrigido e o que foi eventualmente mantido com justificativa técnica.
4. Garantir `git tag modulo5-final` no commit exibido no vídeo, legendas `.srt` em português, declaração AIAS Nível 3 ao fim do vídeo/comentário do SIGAA e os relatos reflexivos individuais de cada integrante.
