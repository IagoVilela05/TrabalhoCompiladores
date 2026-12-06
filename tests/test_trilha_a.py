"""Suite automatizada da Trilha A: for (com escopo), continue, +=/-=/*=/ /= e fases."""

import os
import re
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.cli import _uses_float, run_in_mepa  # noqa: E402
from src.parser import compile_source  # noqa: E402
from src.types_sym import CompileError  # noqa: E402

EXAMPLES_DIR = os.path.join(PROJECT_ROOT, "examples")
ERRORS_DIR = os.path.join(EXAMPLES_DIR, "errors")

EXPECTED_VALID = {
    "for_basico.uc": ["0", "1", "2", "3", "4"],
    "for_var_externa.uc": ["10", "7", "4", "1", "1", "2", "3"],
    "for_continue_break.uc": ["12"],  # i=0(0), i=1(skip), i=2(4), i=3(skip), i=4(8), i=5(break) -> 12
    "while_do_continue.uc": ["1", "3", "4", "10", "30"],
    "compound_assign.uc": ["6", "25", "12", "20", "10"],
    "demo_ordenacao_matriz.uc": ["5", "9", "30", "32", "42", "46", "164"],
}

EXPECTED_ERRORS = {
    "for_cond_nao_bool.uc": "não tem valor booleano",
    "for_escopo_vazado.uc": "variável não declarada i",
    "continue_fora_laco.uc": "continue fora de um laço",
    "compound_assign_tipo.uc": "incompatíveis",
}


def test_valid_examples():
    for name, expected in EXPECTED_VALID.items():
        path = os.path.join(EXAMPLES_DIR, name)
        with open(path, "r", encoding="utf-8") as f:
            res = compile_source(f.read())
        ok, values, info, err_msg = run_in_mepa(res.mepa_lines, use_float=False)
        assert ok, f"{name} falhou no MEPA 5.0 oficial: {err_msg}"
        assert values == expected, f"{name}: got={values}, exp={expected}"
        print(f"[PASS] {name:<26} -> {values} ({info[0] if info else ''})")


def test_error_examples():
    for name, substr in EXPECTED_ERRORS.items():
        path = os.path.join(ERRORS_DIR, name)
        with open(path, "r", encoding="utf-8") as f:
            src = f.read()
        try:
            compile_source(src)
            raise AssertionError(f"{name} deveria ser rejeitado")
        except CompileError as exc:
            msg = str(exc)
            assert re.search(r"linha\s+\d+", msg, re.IGNORECASE), f"{name} sem linha: {msg}"
            assert substr in msg, f"{name}: esperado {substr!r} em {msg!r}"
            print(f"[PASS] {name:<26} -> {msg}")


def test_phases_and_symbol_table():
    path = os.path.join(EXAMPLES_DIR, "demo_ordenacao_matriz.uc")
    with open(path, "r", encoding="utf-8") as f:
        res = compile_source(f.read())

    tok_types = {t[1] for t in res.tokens}
    for required in ("FOR", "CONTINUE", "BREAK", "PLUS_ASSIGN", "TIMES_ASSIGN"):
        assert required in tok_types, f"Token {required} ausente em demo_ordenacao_matriz.uc"

    assert len(res.derivations) > 10, "Log de derivacoes vazio"
    assert all("linha 0:" not in d for d in res.derivations), "Derivacao exibiu linha 0"
    for_scopes = [s for s in res.scopes if s.scope_name.startswith("for@")]
    assert len(for_scopes) == 4, f"Esperados 4 escopos de for, achados {len(for_scopes)}"
    assert all(len(s.entries) == 1 for s in for_scopes), "Cada for deve registrar sua variavel de laco"
    print(f"[PASS] Inspecao de fases (tokens={len(res.tokens)}, derivacoes={len(res.derivations)}, escopos_for={len(for_scopes)}, linha_0=0)")


def test_peer_review_regressions():
    """Casos de borda apontados na revisao por pares (P1 a P4)."""
    # P1a: auto-referencia sem variavel externa deve falhar
    try:
        compile_source("{ for (int i = i + 1; i < 3; i += 1) { print(i); } }")
        raise AssertionError("P1a deveria rejeitar auto-referencia no inicializador do for")
    except CompileError as exc:
        assert "variável não declarada i" in str(exc), f"P1a msg inesperada: {exc}"

    # P1b: shadowing for (int i = i; ...) deve ler o i externo
    src_p1b = "{ int i; int z; i = 10; z = 999; for (int i = i; i < 12; i += 1) { print(i); } }"
    res_p1b = compile_source(src_p1b)
    ok, vals, _, err_msg = run_in_mepa(res_p1b.mepa_lines, use_float=False)
    assert ok and vals == ["10", "11"], f"P1b falhou: ok={ok}, vals={vals}, err={err_msg}"

    # P2a: laco for com float (CONV suportado no mepa_float.py)
    src_p2a = "{ for (float f = 0.0; f < 2.0; f += 0.5) { print(f); } }"
    res_p2a = compile_source(src_p2a)
    assert _uses_float(res_p2a)
    ok, vals, _, err_msg = run_in_mepa(res_p2a.mepa_lines, use_float=True)
    assert ok and vals == ["0.0", "0.5", "1.0", "1.5"], f"P2a falhou: ok={ok}, vals={vals}, err={err_msg}"

    # P2b: float sem literal REAL detectado por _uses_float
    src_p2b = "{ float x; x = 1; x += 2; if (x == 3) print(x); }"
    res_p2b = compile_source(src_p2b)
    assert _uses_float(res_p2b), "P2b deveria detectar FLOAT em _uses_float"
    ok, vals, _, err_msg = run_in_mepa(res_p2b.mepa_lines, use_float=True)
    assert ok and vals == ["3"], f"P2b falhou: ok={ok}, vals={vals}, err={err_msg}"

    # P3: numero de linha real no erro semantico do do-while
    src_p3 = "{\n  int x;\n  x = 0;\n  do {\n    x += 1;\n  } while (x);\n}"
    try:
        compile_source(src_p3)
        raise AssertionError("P3 deveria rejeitar condicao int no do-while")
    except CompileError as exc:
        assert "linha 6:" in str(exc), f"P3 esperava linha 6, recebeu: {exc}"

    # P4a: rejeitar estreitamento int += float
    try:
        compile_source("{ int x; x = 5; x += 2.5; print(x); }")
        raise AssertionError("P4a deveria rejeitar estreitamento int += float")
    except CompileError as exc:
        assert "estreitamento" in str(exc), f"P4a msg inesperada: {exc}"

    # P4b: rejeitar inicializacao direta de agregado no for
    try:
        compile_source("{ int[2] a; for (int[2] b = a; false; ) { } }")
        raise AssertionError("P4b deveria rejeitar inicializacao de Array no for")
    except CompileError as exc:
        assert "tipo escalar" in str(exc), f"P4b msg inesperada: {exc}"

    print("[PASS] Regressao da revisao por pares (P1a, P1b, P2a, P2b, P3, P4a, P4b)")


def test_stack_balance_stress():
    """50 iteracoes com alocacao interna + continue nao podem vazar pilha no MEPA 5.0."""
    src = """
    {
      int acc;
      acc = 0;
      for (int i = 0; i < 50; i += 1) {
        int[4] buf;
        buf[0] = i;
        if (i < 45) {
          int extra;
          extra = 1;
          continue;
        }
        acc += buf[0];
      }
      print(acc);
    }
    """
    res = compile_source(src)
    ok, values, _, err_msg = run_in_mepa(res.mepa_lines, use_float=False)
    assert ok, f"Stress de pilha falhou no MEPA 5.0: {err_msg}"
    assert values == ["235"], f"Esperado ['235'] (45+46+47+48+49), got={values}"
    print(f"[PASS] Stress equilibrio de pilha (50 iteracoes, DMEM em continue): {values}")


def run_suite():
    print("\n" + "=" * 72)
    print("TESTE TRILHA A - EXTENSAO DE LINGUAGEM (FOR, CONTINUE, +=/-=/*=/ /=)")
    print("=" * 72)
    test_valid_examples()
    test_error_examples()
    test_phases_and_symbol_table()
    test_stack_balance_stress()
    test_peer_review_regressions()


if __name__ == "__main__":
    run_suite()
