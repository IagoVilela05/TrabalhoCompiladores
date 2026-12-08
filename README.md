# Projeto Módulo 5 — Extensão do Compilador µC (Trilha A)

**Disciplina:** ECOI2219 — Compiladores (UNIFEI — Campus Avançado de Itabira)  
**Trilha escolhida:** **Trilha A — Estender a linguagem**  
**Extensões implementadas:** Laço `for` com escopo léxico próprio, comando `continue` e atribuições compostas (`+=`, `-=`, `*=`, `/=`).

---

## 1. Requisitos e Instalação

- **Python:** 3.10+ (testado em Python 3.12)
- **Dependência única:** `ply==3.11`

```bash
python -m pip install -r requirements.txt
```

Não é necessário instalar o compilador Java nem nenhum interpretador externo: o interpretador oficial **MEPA 5.0** (`mepa/mepa_pt.py`) e a versão com suporte a ponto flutuante (`mepa/mepa_float.py`) já estão incluídos no repositório.

---

## 2. Como Executar

### Compilar e rodar um programa (com inspeção de todas as fases)

```bash
python -m src.cli examples/demo_ordenacao_matriz.uc --show-phases --run
```

O comando acima exibe na tela, em sequência:
1. **Fase 1:** Tokens reconhecidos (`FOR`, `CONTINUE`, `PLUS_ASSIGN`, `TIMES_ASSIGN`, etc.)
2. **Fase 2:** Derivações sintáticas LALR(1)
3. **Fase 3:** Tabela de símbolos por escopo (incluindo os escopos `for@L...`)
4. **Fase 4:** Código MVP gerado no formato MEPA 5.0
5. **Execução:** Saída direta no interpretador oficial `mepa/mepa_pt.py`

### Outras opções da CLI

```bash
# Apenas compilar e imprimir o código MEPA 5.0
python -m src.cli examples/for_basico.uc

# Salvar o código compilado em arquivo .mepa e rodar
python -m src.cli examples/compound_assign.uc --out out.mepa --run
```

### Executar toda a suíte de testes automatizados

```bash
python tests/run_all_tests.py
```

Executa:
- **Regressão do Sprint 1 (`tests/test_corpus_sprint1.py`):** 0 conflitos S/R e R/R na gramática PLY verificados com `debug=True`, 13/13 programas válidos do corpus oficial, 9/9 inteiros no MEPA 5.0 oficial, 13/13 no MEPA com float (`CONV` suportado), e 7/7 programas de erro rejeitados com linha e mensagem.
- **Testes da Trilha A (`tests/test_trilha_a.py`):** 6 programas válidos novos (incluindo `demo_ordenacao_matriz.uc`), 4 programas de erro da extensão, validação de inspeção de fases (`--show-phases`, sem `linha 0`), teste de estresse de equilíbrio de pilha (50 iterações com `continue`) e regressão completa dos 7 casos de borda apontados na revisão por pares.

---

## 3. Estrutura do Repositório

```text
TrabalhoCompiladores/
├── src/
│   ├── types_sym.py          # Tipos (int, float, char, bool, Array, Pointer, Record) e Env
│   ├── codegen.py            # CodeGenerator, backpatch em passagem única e histórico de escopos
│   ├── lexer.py              # Analisador léxico PLY (FOR, CONTINUE, +=, -=, *=, /=)
│   ├── parser.py             # Analisador LALR(1), semântico e geração de código MVP
│   └── cli.py                # CLI (--show-phases, --run, --out)
├── mepa/                     # Interpretador MEPA 5.0 oficial + mepa_float.py
├── corpus/                   # Corpus oficial (13 válidos + 7 erros)
├── examples/                 # Programas da Trilha A (incl. demo_ordenacao_matriz.uc e errors/)
├── tests/                    # Suítes automatizadas (Sprint 1 + Trilha A)
└── docs/
    ├── proposta_trilha.md
    ├── arquitetura.md
    ├── especificacao_extensao.md
    ├── resposta_revisao_pares.md
    ├── relatorio_revisao_pares_enviado.md
    └── roteiro_video.md
```
