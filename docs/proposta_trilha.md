# Proposta de Trilha — Módulo 5 (Sprint 1)

**Disciplina:** ECOI2219 — Compiladores  
**Equipe:** Iago Vieira Vilela, Matheus Lucas Tavares Bueno, Pedro Fernandes Aguiar, Robson Dias Carvalho Soares  
**Data:** 30/11/2026

---

## 1. Trilha Escolhida e Justificativa

**Trilha escolhida:** **Trilha A — Estender a linguagem µC**

Escolhemos a Trilha A porque queremos evoluir diretamente o núcleo do compilador construído no Módulo 4 em todas as suas fases (léxica, sintática, semântica e geração de código MVP para MEPA 5.0), mantendo o alvo estável sem introduzir dependências externas frágeis no prazo curto de fim de semestre. Acrescentar o laço `for` com escopo léxico próprio, `continue` e atribuições compostas (`+=`, `-=`, `*=`, `/=`) entrega construções reais da família C que exigem tratamento não trivial de tabela de símbolos, *backpatch* em passagem única e preservação de endereço temporário em l-values indiretos.

---

## 2. Escopo Mínimo (garantido mesmo sob restrição de tempo)

1. **Conformidade completa do compilador base (Sprint 1):** corrigir o compilador do Lab 3 para aceitar todos os **13 programas válidos** do corpus oficial (incluindo expoente negativo `3.14e-2`, arrays 1D/2D, ponteiros `#`/`&` e `record`) e rejeitar os **7 programas de erro** com linha e mensagem.
2. **Laço `for` com escopo próprio (`for (init; cond; step) stmt`):**
   - Suporte a declaração local opcional no cabeçalho (`for (int i = 0; ...)`), reutilização de variável externa ou cláusulas omitidas.
   - Escopo léxico isolado (`Env`) com `AMEM` no início e `DMEM` na saída do laço (impedindo vazamento da variável de controle para fora do `for`).
   - Integração com `break` e limpeza de blocos internos.
3. **Inspeção de fases (`--show-phases` e `--run`):** exibição de tokens, derivações LALR, entradas da tabela de símbolos por escopo, código MVP e execução no MEPA 5.0 oficial.
4. **Documentação técnica e suíte de testes automatizados.**

---

## 3. Escopo Desejado (entregue no projeto completo)

Além de todo o escopo mínimo:
1. **Comando `continue`:** suportado em `for` (saltando para o `step`), `while` e `do-while` (saltando para a condição), com desalocação automática (`DMEM`) de blocos internos antes do desvio e rejeição semântica fora de laços.
2. **Atribuições compostas (`+=`, `-=`, `*=`, `/=`):** funcionando tanto em variáveis escalares quanto em alvos indiretos (`a[i]`, `m[i][j]`, `r.campo`, `#p`) sem reavaliar expressões de índice usando o slot temporário (`ARMZ 0,tmp` + `CRVI 0,tmp` + operação + `ARMI 0,tmp`).
3. **Programa demonstrativo não trivial (`examples/demo_ordenacao_matriz.uc`):** transformação de vetor com `for` + `continue` + `*=`/`+=` seguida de Bubble Sort com `for` aninhados e `break` antecipado.

---

## 4. Riscos Identificados e Mitigações

| Risco | Impacto | Mitigação adotada |
| :--- | :--- | :--- |
| Conflitos LALR(1) no cabeçalho do `for` (`type ID` vs `loc`) | Parser PLY não compila ou fica ambíguo | Separação explícita de `for_open`, `for_decl_lhs`, `for_init`, `for_cond`, `for_step` com lookahead de 1 token (0 conflitos S/R e 0 R/R verificados). |
| Desbalanceamento de pilha no MEPA com `break`/`continue` dentro de blocos `{ ... }` | Falha em execução ou lixo na pilha | Cálculo de `inner_loop_usage(loop_ctx)` emitindo `DMEM` dos blocos internos ao laço antes de saltar, validado por teste de estresse com 50 iterações. |
| Reavaliação de índice em `a[i] += x` | Código incorreto ou consumo duplo de efeitos | Guardar endereço no slot temporário (`ARMZ 0,tmp`) uma única vez e ler via `CRVI 0,tmp` antes de gravar com `ARMI 0,tmp`. |
| Tempo curto até 09/12 para revisão por pares e vídeo | Atraso na entrega final | Modularização em `src/` desde o início, testes automatizados em comando único (`tests/run_all_tests.py`) e CLI `--show-phases` pronta para gravação em tomada única. |
