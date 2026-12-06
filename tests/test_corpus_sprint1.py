"""Suite de regressao do Sprint 1: corpus oficial (13 validos + 7 erros) e MEPA 5.0."""

import glob
import os
import re
import subprocess
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.cli import run_in_mepa  # noqa: E402
from src.parser import compile_source  # noqa: E402
from src.types_sym import CompileError  # noqa: E402

CORPUS_VALID = os.path.join(PROJECT_ROOT, "corpus", "valid")
CORPUS_ERRORS = os.path.join(PROJECT_ROOT, "corpus", "errors")

FLOAT_FILES = {
    "real_eof.uc",
    "real_expr.uc",
    "real_expo_comentarios.uc",
    "record_two_fields.uc",
}

EXPECTED_VALID = {
    "array_1d.uc": ["7"],
    "array_2d.uc": ["9"],
    "assign_int.uc": [],
    "bool_expr.uc": ["1"],
    "do_while.uc": [],
    "empty.uc": [],
    "pointer_basic.uc": [],
    "print_int.uc": ["5"],
    "real_eof.uc": [],
    "real_expo_comentarios.uc": ["42"],
    "real_expr.uc": [],
    "record_basic.uc": ["10"],
    "record_two_fields.uc": [],
}


def check_ply_conflicts():
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; sys.path.insert(0, r'" + PROJECT_ROOT + "'); "
                "from src.parser import build_parser; build_parser(debug=True)"
            ),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    log_text = proc.stdout + "\n" + proc.stderr
    sr = sum(int(x) for x in re.findall(r"(\d+)\s+shift/reduce\s+conflict", log_text))
    rr = sum(int(x) for x in re.findall(r"(\d+)\s+reduce/reduce\s+conflict", log_text))
    assert sr == 0, f"Conflitos shift/reduce no PLY (debug=True): {sr}\n{log_text}"
    assert rr == 0, f"Conflitos reduce/reduce no PLY (debug=True): {rr}\n{log_text}"
    print(f"[PASS] Gramatica PLY verificada com debug=True (S/R={sr}, R/R={rr})")


def check_mepa_format(mepa_lines):
    assert any(ln.strip().endswith("FIM") for ln in mepa_lines), "Ausencia de FIM"
    for line in mepa_lines:
        stripped = line.split(";", 1)[0].strip()
        while ":" in stripped and stripped.split(":", 1)[0].strip().isalnum():
            stripped = stripped.split(":", 1)[1].strip()
        for op in ("CRVL", "ARMZ", "CREN", "CRVI", "ARMI"):
            if stripped.startswith(op + " ") or stripped == op:
                assert "," in stripped, f"Aridade invalida em {stripped}"


def run_suite():
    print("=" * 72)
    print("TESTE SPRINT 1 - CORPUS OFICIAL (13 VALIDOS + 7 ERROS)")
    print("=" * 72)
    check_ply_conflicts()

    valid_files = sorted(glob.glob(os.path.join(CORPUS_VALID, "*.uc")))
    assert len(valid_files) == 13, f"Esperado 13 validos, achou {len(valid_files)}"

    official_count = 0
    for path in valid_files:
        name = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            res = compile_source(f.read())
        check_mepa_format(res.mepa_lines)
        expected = EXPECTED_VALID[name]

        ok_f, vals_f, _, err_f = run_in_mepa(res.mepa_lines, use_float=True)
        assert ok_f, f"{name} falhou no mepa_float: {err_f}"
        assert vals_f == expected, f"{name} mepa_float: got={vals_f}, exp={expected}"

        if name not in FLOAT_FILES:
            official_count += 1
            ok_o, vals_o, _, err_o = run_in_mepa(res.mepa_lines, use_float=False)
            assert ok_o, f"{name} falhou no MEPA 5.0 oficial: {err_o}"
            assert vals_o == expected, f"{name} MEPA oficial: got={vals_o}, exp={expected}"

        print(f"[PASS] {name:<26} -> saida={expected}")

    error_files = sorted(glob.glob(os.path.join(CORPUS_ERRORS, "*.uc")))
    assert len(error_files) == 7, f"Esperado 7 erros, achou {len(error_files)}"

    for path in error_files:
        name = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            src = f.read()
        try:
            compile_source(src)
            raise AssertionError(f"{name} deveria ter sido rejeitado")
        except CompileError as exc:
            msg = str(exc)
            assert re.search(r"linha\s+\d+", msg, re.IGNORECASE), f"{name} sem linha: {msg}"
            print(f"[PASS] {name:<26} -> {msg}")

    print(
        f"\nResumo Sprint 1: {len(valid_files)}/13 validos, "
        f"{official_count}/9 inteiros no MEPA oficial, {len(error_files)}/7 erros com linha."
    )


if __name__ == "__main__":
    run_suite()
