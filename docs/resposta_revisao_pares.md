# Resposta à Revisão por Pares (Sprint 3 → Sprint 4)

Registro das ações tomadas pela equipe (**Iago Vieira Vilela, Matheus Lucas Tavares Bueno, Pedro Fernandes Aguiar, Robson Dias Carvalho Soares**) frente ao relatório recebido de **Frederico Pires de Moraes Gomes, Gustavo Felipe Ferreira Soares, João Vitor Silva, Ricardo Ruiz Rubio e Ryan Pablo Coelho Luiz** (06/12/2026).

---

## Síntese das Correções Aplicadas

Todos os **5 pontos (P1 a P5)** apontados no relatório foram **aceitos e corrigidos**, com testes automatizados de regressão adicionados em `tests/test_trilha_a.py` (`test_peer_review_regressions`) e `tests/test_corpus_sprint1.py`:

| ID | Problema Apontado | Decisão | Correção Implementada |
| :--- | :--- | **Corrigido** | **`P1` — Escopo prematuro no inicializador do `for`** | `p_for_decl_lhs` não insere mais o identificador na tabela de símbolos antes da expressão inicializadora; `ctx.top.put(...)` foi movido para `p_for_init_decl_assign` após avaliar `bool`. Agora `for (int i = i + 1; ...)` gera erro semântico e `for (int i = i; ...)` lê o `i` externo corretamente (`10, 11`). |
| **`P2`** | **Falha em `float` com `CONV` e detecção parcial em `_uses_float`** | **Corrigido** | Adicionado suporte à instrução `CONV` em `mepa/mepa_float.py` e atualizado `_uses_float` em `src/cli.py` para verificar `tok_type in ("REAL", "FLOAT")`. Laços e comparações com `float` agora executam corretamente. |
| **`P3`** | **`"linha 0"` em erro do `do-while` e nas derivações LALR** | **Corrigido** | Persistido o número de linha do token terminal em `ctx.ifs[-1]["line"]`, `ctx.loops[-1]["line"]` e `w["while_line"]`. Validado por `assert all("linha 0:" not in d for d in res.derivations)` e teste de erro na linha 6 do `do-while`. |
| **`P4`** | **`int += float` e inicialização agregada no `for`** | **Corrigido** | `p_assign_expr` agora rejeita estreitamento implícito de `float` para `int`/`char` em atribuições compostas (`+=`, `-=`, `*=`, `/=`), e `p_for_decl_lhs` exige tipo escalar na inicialização direta no `for`. |
| **`P5`** | **Conflito S/R mascarado, texto em `docs/` e `__pycache__`** | **Corrigido** | Declarada precedência explícita `precedence = (("nonassoc", "IFX"), ("nonassoc", "ELSE"))` com `%prec IFX` em `p_stmt_if`; `build_parser(debug=True)` passa a usar `PlyLogger(sys.stderr)` e `test_corpus_sprint1.py` valida `S/R=0, R/R=0` com `debug=True`. Atualizada a Seção 3 de `docs/especificacao_extensao.md` e removidos `__pycache__/` do empacotamento final. |

---

## Roteiro para o Bloco "Revisão por Pares" no Vídeo (6:20–7:10)

> *"Na revisão por pares do Sprint 3, a equipe revisora apontou cinco melhorias importantes — nenhuma foi recusada, todas foram incorporadas e testadas no Sprint 4:*
> *1. No `for (int i = expr; ...)`, movemos o `put` na tabela de símbolos para depois da avaliação de `expr`, evitando auto-referência e permitindo sombrear variáveis externas.*
> *2. Implementamos `CONV` no `mepa_float.py` e ajustamos `_uses_float` para detectar `FLOAT` sem literal decimal.*
> *3. Guardamos a linha dos tokens iniciais nos contextos de `if`, `while` e `do-while`, eliminando o `linha 0` da Fase 2 e de erros semânticos.*
> *4. Bloqueamos estreitamento `int += float` e inicialização direta de `Array`/`Record` no `for`, alinhando o código à especificação formal e resolvendo o dangling-else com `%prec IFX` para `0` conflitos reais no PLY."*
