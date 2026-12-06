# Arquitetura do Compilador µC Estendido (Módulo 5 — Trilha A)

## 1. Visão Geral dos Módulos (`src/`)

O compilador monolítico do Laboratório 3 foi refatorado em cinco módulos coesos, encapsulando todo o estado de compilação na classe `CodeGenerator` (sem dependência de variáveis globais mutáveis entre execuções):

```mermaid
flowchart LR
    UC["Código fonte .uc"] --> LEX["src/lexer.py<br/>Tokens + FOR, CONTINUE, +=/-=/*=/ /="]
    LEX --> PAR["src/parser.py<br/>LALR(1) PLY + Semântica + Ações MVP"]
    PAR <--> SYM["src/types_sym.py<br/>Type, Array, Pointer, Record, Env, Id"]
    PAR --> CG["src/codegen.py<br/>CodeGenerator, Backpatch, scope_history"]
    CG --> CLI["src/cli.py<br/>--show-phases / --run"]
    CLI --> MEPA["mepa/mepa_pt.py<br/>Interpretador MEPA 5.0 Oficial"]
```

- **`src/types_sym.py`:** hierarquia de tipos (`Int`, `Float`, `Char`, `Bool`, `Array`, `Pointer`, `Record`), tabela de símbolos encadeada (`Env`) com registro ordenado `entries` e `scope_name` para exibição na fase semântica.
- **`src/codegen.py`:** lista `code`, emissão adiada de rótulos MEPA 5.0 (`emit_here`), remendo em passagem única (`emit_marked`, `backpatch`), controle de temporários por bloco (`current_temp_offset`) e limpeza de pilha para desvios de laço (`inner_loop_usage`).
- **`src/lexer.py`:** analisador léxico PLY com os tokens novos e correção da regex de expoente negativo (`3.14e-2`).
- **`src/parser.py`:** gramática LALR(1) livre de conflitos (`0 shift/reduce`, `0 reduce/reduce` verificados com `debug=True` e `%prec IFX`), compilando toda a linguagem µC base + Trilha A.
- **`src/cli.py`:** interface de linha de comando para inspeção das quatro fases (`--show-phases`) e execução automática no MEPA 5.0 (`--run`).

---

## 2. Decisão Central: `for` em Passagem Única com 4 Rótulos e *Backpatch*

Em um parser LALR(1) com geração de código em **passagem única**, a cláusula de passo (`step`, ex.: `i += 1`) aparece no código-fonte **antes** do corpo do laço (`stmt`), mas precisa executar **depois** do corpo.

**Alternativa descartada:** reescrever o compilador para construir toda a AST em memória antes de gerar código (exigiria refatorar todo o código do Lab 3 em duas passagens).

**Solução adotada:** manter a geração em passagem única estendendo o mecanismo de *backpatch* do Lab 3 com quatro rótulos por laço `for`:

```mermaid
flowchart TD
    INIT["1. for_init (escopo for@L):<br/>AMEM + ARMZ"] --> COND["2. L_cond:<br/>avalia bool<br/>DSVF -> exits (L_exit)<br/>DSVS -> body_jumps (L_body)"]
    COND -->|falso| EXIT["5. L_exit:<br/>DMEM escopo for"]
    COND -->|verdadeiro| BODY["4. L_body:<br/>executa stmt<br/>(continue -> DSVS L_step;<br/>break -> DSVS L_exit)"]
    BODY --> END_BODY["DSVS L_step"]
    END_BODY --> STEP["3. L_step (continue_target):<br/>executa for_step<br/>DSVS L_cond"]
    STEP --> COND
```

- A condição emite dois desvios pendentes: `DSVF` (para `L_exit`, quando falsa) e `DSVS` (para `L_body`, quando verdadeira).
- O `step` é emitido logo em seguida, rotulado por `L_step`, e termina com `DSVS L_cond` (já conhecido).
- Ao final do cabeçalho (`for_head`), cria-se `L_body`, remenda-se `body_jumps` com `L_body` e compila-se o corpo.
- Dentro do corpo, `continue` já conhece `L_step` (`continue_target`) e salta diretamente para ele (executando o `step` antes de retestar `L_cond`).
- Ao fechar `stmt : for_head stmt`, emite-se `DSVS L_step`, posiciona-se `L_exit`, remenda-se `exits` com `L_exit` e desaloca-se o escopo próprio do `for` com `DMEM`.
