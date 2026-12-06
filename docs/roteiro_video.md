# Roteiro do Vídeo Final — Módulo 5 (Trilha A)

**Disciplina:** ECOI2219 — Compiladores (UNIFEI — Campus Avançado de Itabira)  
**Equipe:** Iago Vieira Vilela, Matheus Lucas Tavares Bueno, Pedro Fernandes Aguiar, Robson Dias Carvalho Soares  
**Formato obrigatório:** MP4 (`H.264` + `AAC`), `1920 × 1080` (`16:9`), `30 fps`, entre **6 e 8 minutos** (meta deste roteiro: **7 min 15 s**), legendas em português (`.srt` ou embutidas)  
**Arquivo:** `ECOI2219_M5_<equipe>.mp4` (e `ECOI2219_M5_<equipe>.srt`) — se passar de 10 MB no SIGAA, publicar no YouTube como **Não listado** (testado em aba anônima) e incluir o link no pacote de entrega até **09/12/2026 às 23h59**.

---

## 1. Visão Geral e Divisão de Vozes (4 Integrantes)

Pelo Adendo do Módulo 5 (Seção 5.3 e Seção 7), **todos os 4 integrantes devem narrar ao menos um bloco com a própria voz** (não é obrigatório aparecer na câmera; voz sintética nos blocos de explicação é proibida).

| Tempo | Bloco | Responsável | O que precisa aparecer na tela |
| :--- | :--- | :--- | :--- |
| **0:00–0:15** | **1. Resultado** | *(sem fala ou frase curta)* | Terminal rodando `demo_ordenacao_matriz.uc --run` e imprimindo `5, 9, 30, 32, 42, 46, 164`. |
| **0:15–0:45** | **2. Abertura** | **Iago** | Slide inicial ou `README.md` com o nome da equipe, Trilha A e o modelo de abertura em 1 frase. |
| **0:45–1:20** | **3. O Antes + Commit** | **Iago** | Terminal mostrando o compilador antigo do Lab 3 rejeitando `demo_ordenacao_matriz.uc` + `git log -1 --format='%h %s'` e tag `modulo5-final`. |
| **1:20–3:45** | **4. Demonstração Principal (TOMADA ÚNICA)** | **Matheus** | **Sem cortes:** do comando digitado até a saída: `git log -1`, `demo_ordenacao_matriz.uc --show-phases --run` e `python tests/run_all_tests.py` (13+7 do corpus + Trilha A). |
| **3:45–5:05** | **5. Cobertura das 4 Fases** | **Pedro** | Rolagem legível pela saída de `--show-phases` de `demo_ordenacao_matriz.uc`: Tokens, Derivações, Tabela de Símbolos (`for@L...`) e Código MVP. |
| **5:05–6:00** | **6. Decisões de Projeto** | **Pedro / Matheus** | Trecho curto (≤ 15 linhas) ou diagrama de `docs/arquitetura.md`: 4 rótulos do `for` em passagem única, alternativa descartada e dívida técnica. |
| **6:00–6:45** | **7. Revisão por Pares** | **Robson** | `docs/resposta_revisao_pares.md` e execução dos testes `P1a–P4b` mostrando as 5 melhorias incorporadas. |
| **6:45–7:15** | **8. Uso de IA e Fechamento** | **Robson** | Tela final com o parágrafo de declaração de uso de IA (Nível 3 AIAS) e próximo passo caso houvesse mais um sprint. |

> **Dica de gravação do Adendo (Seção 3):** Grave primeiro a **Demonstração Principal (Bloco 4)** em **tomada única real** (sem nenhum corte entre o comando digitado e a saída). Os blocos de abertura, cobertura, decisões, revisão por pares e fechamento podem ser gravados em partes e montados na edição.

---

## 2. Roteiro Detalhado Bloco a Bloco (Fala + Tela)

### Bloco 1 — Resultado (`0:00–0:15`, ~15s)
- **Tela:** Terminal em fonte grande (≥ 16 pt), alto contraste, executando:
  ```bash
  python -m src.cli examples/demo_ordenacao_matriz.uc --run
  ```
  Mostra a saída no MEPA 5.0 oficial (`5, 9, 30, 32, 42, 46, 164` — `1233 instruções executadas`).
- **Áudio:** Silêncio ou apenas som ambiente mínimo (deixar o resultado falar por 5–10 segundos).

---

### Bloco 2 — Abertura (`0:15–0:45`, ~30s — **Iago**)
- **Tela:** Capa limpa ou `README.md` aberto no editor/terminal.
- **Fala sugerida (adaptada do modelo oficial da Seção 3):**
  > *"Somos a equipe formada por Iago, Matheus, Pedro e Robson, e estendemos o compilador µC pela Trilha A com o laço `for` de escopo próprio, o comando `continue` e atribuições compostas (`+=`, `-=`, `*=`, `/=`). Antes, o compilador do Módulo 4 aceitava apenas `while` e `do-while` com atribuições simples e sem escopo de cabeçalho; agora, ele compila construções completas da família C até a execução no MEPA 5.0. Nos próximos minutos, vocês vão ver o sistema funcionando."*

---

### Bloco 3 — O Antes e Identificação do Commit (`0:45–1:20`, ~35s — **Iago**)
- **Tela:** Terminal na raiz `TrabalhoCompiladores/`. Mostrar o código-fonte `examples/demo_ordenacao_matriz.uc` rapidamente e tentar compilá-lo no compilador antigo do Lab 3 (ou explicar que `for`, `continue` e `*=` geravam erro léxico/sintático no Lab 3), depois entrar em `projeto_m5/` e rodar:
  ```bash
  git log -1 --format='%h %s'
  git tag -l modulo5-final
  ```
- **Fala sugerida:**
  > *"Aqui vemos o programa de demonstração `demo_ordenacao_matriz.uc`, que usa vetor, laço `for` com declaração local, `continue`, atribuições compostas e `break` antecipado. No compilador antigo do Módulo 4, essas construções eram rejeitadas logo no analisador léxico e sintático. Já no nosso repositório `projeto_m5`, como mostra o comando `git log -1` na tela, estamos exatamente no commit da tag `modulo5-final` que será entregue no SIGAA."*

---

### Bloco 4 — Demonstração Principal em TOMADA ÚNICA (`1:20–3:45`, ~2m 25s — **Matheus**)
> **REGRA CRÍTICA (Seção 5.1):** Este bloco **NÃO PODE TER CORTES** do comando digitado até o fim da saída. Se errar algo na digitação, recomece a tomada inteira.

- **Comandos executados ao vivo em sequência no mesmo terminal:**
  ```bash
  git log -1 --format='%h %s'
  python -m src.cli examples/demo_ordenacao_matriz.uc --show-phases --run
  python tests/run_all_tests.py
  ```
- **Fala sugerida durante a execução:**
  > *"Vou rodar agora, em tomada única, o compilador sobre `demo_ordenacao_matriz.uc` com as flags `--show-phases --run`."*
  > *(aguarda imprimir as fases e a saída)*
  > *"Como vemos na saída do interpretador MEPA 5.0 oficial ao final, o programa inicializa o vetor `[42, 15, 8, 23, 4, 16]`, pula o índice zero com `continue`, aplica `*= 2` nos índices ímpares e `+= 1` nos pares, ordena com Bubble Sort usando `for` aninhados e `break` antecipado, e imprime os valores ordenados `5, 9, 30, 32, 42, 46` e a soma total `164` em `1233 instruções executadas`."*
  > *"Na sequência, executo `python tests/run_all_tests.py`. Primeiro ele verifica a gramática PLY com `debug=True`, confirmando zero conflitos shift/reduce e zero reduce/reduce. Depois valida os 13 programas válidos do corpus oficial — incluindo `array_1d`, `array_2d`, ponteiros, `record` e `3.14e-2` — e os 7 programas de erro com linha e mensagem. Por fim, executa todos os 6 programas novos da Trilha A, os 4 erros semânticos da extensão, o teste de estresse de pilha com 50 iterações e `continue` sem vazamento, e os 7 casos de regressão da revisão por pares."*

---

### Bloco 5 — Cobertura das 4 Fases (`3:45–5:05`, ~1m 20s — **Pedro**)
- **Tela:** Rolar com calma pela saída gerada por `--show-phases` (ou exibir em split com fonte bem legível, destacando cada fase conforme a tabela da Seção 4 para a Trilha A):
  1. **Fase 1 (Tokens):** apontar `FOR`, `CONTINUE`, `PLUS_ASSIGN` (`+=`), `TIMES_ASSIGN` (`*=`).
  2. **Fase 2 (Derivações):** mostrar as reduções LALR(1) com números de linha reais (sem nenhuma ocorrência de `linha 0`), como `linha 18: stmt -> for ( for_init ; for_cond ; for_step ) stmt`.
  3. **Fase 3 (Tabela de Símbolos):** destacar os 4 escopos léxicos próprios criados para os laços (`for@L18`, `for@L28`, `for@L30`, `for@L43`), cada um contendo sua variável de controle `i` ou `j` com tipo `int`, largura 4 bytes e offset.
  4. **Fase 4 (Código MVP):** mostrar os rótulos do `for` (`L1` condição, `L2` passo, `L3` corpo, `L7` saída com `DMEM 4 ; fim escopo for@L18`), o `DMEM 4` antes de `DSVS L2` no `continue` e o padrão `ARMZ 0,41` → `CRVI 0,41` → `CRCT 2` → `MULT` → `ARMI 0,41` em `v[i] *= 2`.
- **Fala sugerida:**
  > *"Agora observamos a cobertura da mesma entrada atravessando as quatro fases do compilador. Na Fase 1, o analisador léxico reconhece os novos tokens `FOR`, `CONTINUE`, `PLUS_ASSIGN` e `TIMES_ASSIGN`. Na Fase 2, o parser LALR realiza as derivações com rastreamento exato da linha de cada comando. Na Fase 3, vemos a tabela de símbolos com os quatro escopos próprios de `for`, garantindo que `i` e `j` existam apenas dentro de cada laço. E na Fase 4, o código MEPA 5.0 gerado realiza a desalocação de blocos internos com `DMEM` antes de `continue` e `break`, e usa acesso indireto `ARMZ` seguido de `CRVI` e `ARMI` na atribuição composta de vetor para não avaliar o índice duas vezes."*

---

### Bloco 6 — Decisões de Projeto (`5:05–6:00`, ~55s — **Pedro / Matheus**)
*(Se quiserem, **Pedro** explica a decisão do `for`/alternativa descartada e **Matheus** comenta o `inner_loop_usage`/dívida técnica, reforçando a autoria individual.)*
- **Tela:** Diagrama Mermaid de `docs/arquitetura.md` (ou trecho de até 15 linhas de `src/parser.py` / `src/codegen.py`).
- **Fala sugerida:**
  > *"A decisão de projeto mais difícil foi compilar o laço `for` em passagem única. No código-fonte, o incremento `step` aparece antes do corpo, mas precisa executar depois dele. Descartamos reescrever o compilador para duas passagens com AST intermediária e optamos por estender o backpatch com quatro rótulos (`L_cond`, `L_step`, `L_body` e `L_exit`): a condição salta para `L_body` quando verdadeira e `L_exit` quando falsa, e `continue` já conhece `L_step` para executar o incremento antes de retestar a condição. Além disso, `inner_loop_usage` soma os blocos internos abertos dentro do laço para emitir `DMEM` antes de qualquer `continue` ou `break`. Como dívida técnica assumida, programas com `float` usam `mepa_float.py` porque o interpretador oficial é inteiro, e o cabeçalho do `for` declara uma variável escalar por vez."*

---

### Bloco 7 — Revisão por Pares (`6:00–6:45`, ~45s — **Robson**)
- **Tela:** Mostrar `docs/resposta_revisao_pares.md` e destacar a linha `[PASS] Regressao da revisao por pares (P1a, P1b, P2a, P2b, P3, P4a, P4b)`.
- **Fala sugerida:**
  > *"Na revisão por pares do Sprint 3, recebemos cinco apontamentos da equipe revisora e incorporamos todos eles. Primeiro, corrigimos o escopo prematuro no inicializador do `for`, movendo a inserção na tabela de símbolos para depois da expressão inicializadora, o que bloqueia auto-referência inválida e permite sombreamento. Segundo, adicionamos a instrução `CONV` no `mepa_float.py` e corrigimos `_uses_float` na CLI para detectar declarações `FLOAT`. Terceiro, eliminamos todas as mensagens de `linha 0` na Fase 2 e no `do-while`. Quarto, bloqueamos estreitamento implícito `int += float` e inicialização direta de agregados no `for`. Quinto, explicitamos `%prec IFX` para confirmar zero conflitos reais com `debug=True` no PLY."*

---

### Bloco 8 — Uso de IA e Fechamento (`6:45–7:15`, ~30s — **Robson**)
- **Tela:** Exibir o quadro final com a declaração de uso de IA (Nível 3 AIAS) + roadmap de fechamento.
- **Fala sugerida:**
  > *"Em conformidade com o Nível 3 da Escala AIAS, declaramos o uso de ferramentas de IA (Antigravity / Gemini) como apoio na refatoração modular, revisão de casos de borda, geração do roteiro de testes e revisão deste roteiro. Todo código gerado foi compreendido pela equipe e verificado de ponta a ponta por testes automatizados no interpretador MEPA 5.0 oficial, sem uso de voz sintética ou simulação. Se houvesse mais um sprint, o próximo passo natural seria implementar funções e procedimentos com quadros de ativação usando `ENPR`, `CHPR` e `RTPR`. Obrigado!"*

---

## 3. Texto Pronto da Declaração de IA (para o Fim do Vídeo e Campo de Comentário no SIGAA)

> **Declaração de Uso de Inteligência Artificial (Nível 3 — Escala AIAS):**  
> Utilizamos assistente de IA (Google Antigravity / Gemini) para auxiliar na refatoração modular da base do Lab 3 em `src/`, na elaboração de casos de teste automatizados e casos de borda (`tests/`), na redação técnica da documentação (`docs/`) e na revisão deste roteiro de apresentação (e revisão de legendas `.srt`). Não houve uso de voz sintética na narração nem simulação de resultados. Todo o código e as saídas MVP foram inspecionados criticamente pela equipe e validados por execução real no interpretador MEPA 5.0 oficial via `python tests/run_all_tests.py`.

---

## 4. Checklist Pré-Envio (`09/12/2026`, 23h59)

- [ ] Criar tag final no repositório após os últimos ajustes: `git tag modulo5-final`
- [ ] Conferir no vídeo: `git log -1 --format='%h %s'` igual ao commit da tag `modulo5-final`
- [ ] Conferir tomada única na demonstração principal (`1:20–3:45`), áudio limpo e voz dos 4 integrantes
- [ ] Conferir duração entre **6 e 8 minutos**, resolução **1920×1080 (MP4 H.264 + AAC)** e nome `ECOI2219_M5_<equipe>.mp4`
- [ ] Revisar legendas em português (`ECOI2219_M5_<equipe>.srt` ou embutidas)
- [ ] Se enviar por link do YouTube **Não listado** (limite de 10 MB no SIGAA), testar em janela anônima sem login
- [ ] Anexar no pacote do SIGAA: link/vídeo, legendas, commit/tag `modulo5-final`, relatório de revisão enviado (`relatorio_revisao_pares_enviado.md`) e o **relato reflexivo individual** de 1 página de cada aluno (escrito **sem IA**)
- [ ] Repetir a declaração de uso de IA no campo de comentário da entrega no SIGAA
