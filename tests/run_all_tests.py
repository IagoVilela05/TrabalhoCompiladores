"""Executor unico de toda a bateria de testes (Sprint 1 + Trilha A)."""

import os
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TESTS_DIR)
# Prioriza o pacote tests deste repositório sobre pacotes homônimos do ambiente.
sys.path.insert(0, PROJECT_ROOT)

from tests.test_corpus_sprint1 import run_suite as run_sprint1  # noqa: E402
from tests.test_trilha_a import run_suite as run_trilha_a  # noqa: E402


def main():
    run_sprint1()
    run_trilha_a()
    print("\n" + "=" * 72)
    print("TODOS OS TESTES (SPRINT 1 + TRILHA A) PASSARAM COM 100% DE EXITO!")
    print("=" * 72)


if __name__ == "__main__":
    main()
