# Especificação da Extensão — Trilha A (ECOI2219)

Este documento formaliza as extensões adicionadas à linguagem µC (léxico, gramática, semântica e tradução para MEPA 5.0).

---

## 1. Extensão Léxica (`src/lexer.py`)

- **Novas palavras reservadas:**
  - `for` → token `FOR`
  - `continue` → token `CONTINUE`
- **Novos operadores de atribuição composta:**
  - `+=` → `PLUS_ASSIGN`
  - `-=` → `MINUS_ASSIGN`
  - `*=` → `TIMES_ASSIGN`
  - `/=` → `DIVIDE_ASSIGN`
- **Correção de conformidade:** `t_BAD_EXPONENT` ajustada para aceitar expoentes sinalizados válidos (`3.14e-2`, `1e+5`) mantendo erro léxico quando não há dígitos após o expoente/sinal (`3.14e`, `3.14e-`).

---

## 2. Extensão Gramatical (`src/parser.py`)

```ebnf
stmt          ::= assign_expr ';'
                | for_head stmt
                | 'continue' ';'
                | ...

assign_expr   ::= loc assign_op bool
assign_op     ::= '=' | '+=' | '-=' | '*=' | '/='

for_head      ::= for_cond_end for_step ')'
for_cond_end  ::= for_init_end for_cond ';'
for_init_end  ::= 'for' '(' for_init ';'

for_init      ::= type ID '=' bool
                | type ID
                | assign_expr
                | ε

for_cond      ::= bool | ε
for_step      ::= assign_expr | ε
```

Todos os laços (`for`, `while`, `do-while`) e `if`/`if-else` existentes foram preservados com **0 conflitos shift/reduce** e **0 conflitos reduce/reduce** no analisador LALR(1), resolvendo explicitamente o *dangling-else* via `%prec IFX` e verificando com `yacc.yacc(debug=True)`.

---

## 3. Regras Semânticas

1. **Escopo do laço `for`:**
   - `for (` cria um novo ambiente `Env` filho do escopo atual (identificado como `for@L<linha>`).
   - Se `for_init` declara uma variável com inicializador (`for (int i = expr; ...)`), a expressão `expr` é avaliada **antes** da inserção de `i` na tabela de símbolos do `for`:
     - Permite sombreamento seguro de variável externa (`for (int i = i; ...)` lê o `i` externo).
     - Rejeita auto-referência sem variável externa (`for (int i = i + 1; ...)` gera `erro semântico: variável não declarada i`).
   - A inicialização direta no cabeçalho do `for` exige **tipo escalar** (`int`, `float`, `char`, `bool` ou ponteiro); tentar inicializar `Array` ou `Record` gera erro semântico.
   - Após a inicialização, `i` pertence exclusivamente ao escopo do `for` e é visível em `for_cond`, `for_step` e no corpo `stmt`.
   - Ao sair do laço, o escopo do `for` é encerrado e `i` deixa de existir: referenciar `i` após o `for` gera `erro semântico: variável não declarada i`.
2. **Condição do `for`:**
   - Quando presente (`for_cond`), deve possuir tipo `bool`; caso contrário gera `erro semântico: a expressão do for não tem valor booleano (recebeu <tipo>)`.
   - Quando omitida (`for (;;)`), equivale semanticamente a `true`.
3. **Comando `continue`:**
   - Só é válido dentro de `for`, `while` ou `do-while`. Fora de um laço gera `linha <n>: erro semântico: continue fora de um laço`.
4. **Atribuição composta (`+=`, `-=`, `*=`, `/=`):**
   - Exige que tanto o l-value `loc` quanto o lado direito `bool` sejam de tipos numéricos (`int`, `float` ou `char`); caso contrário gera `erro semântico: tipos <t1> e <t2> são incompatíveis`.
   - Não permite estreitamento implícito (*narrowing*) de `float` para `int`/`char` (ex.: `int x; x += 2.5;` gera erro semântico de estreitamento).

---

## 4. Tradução para MEPA 5.0

1. **`for (init; cond; step) body`:**
   - `for_init` com declaração: `AMEM width`, opcionalmente seguido de `bool` e `ARMZ 0,off`.
   - `L_cond:` avalia `cond`; `DSVF L_exit`, `DSVS L_body`.
   - `L_step:` executa `for_step`; `DSVS L_cond`.
   - `L_body:` executa `body`; ao final, `DSVS L_step`.
   - `L_exit:` emite `DMEM <uso_do_for>` (se `> 0`), liberando as variáveis declaradas no cabeçalho.
2. **`continue` e `break` com blocos internos:**
   - Antes de emitir `DSVS L_step` (em `for`), `DSVS L_cond` (em `while`/`do-while`) ou `DSVS L_exit` (`break`), o compilador soma o `usage` de todos os blocos `{ ... }` abertos **dentro** do laço corrente (`inner_loop_usage`) e emite `DMEM <bytes>` quando `> 0`, garantindo equilíbrio exato da pilha do MEPA 5.0 em qualquer profundidade de aninhamento.
3. **Atribuição composta sem dupla avaliação de endereço:**
   - Para alvo direto (`x += expr`): `CRVL 0,off` → código de `expr` → `SOMA`/`SUBT`/`MULT`/`DIVI` → `ARMZ 0,off`.
   - Para alvo indireto (`a[i] += expr`, `m[i][j] *= expr`, `r.v /= expr`, `#p += expr`): calcula endereço → `ARMZ 0,tmp` → `CRVI 0,tmp` → código de `expr` → `SOMA`/`SUBT`/`MULT`/`DIVI` → `ARMI 0,tmp`.
