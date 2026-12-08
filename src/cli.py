"""Interface CLI do compilador uC (Modulo 5 - Trilha A) com inspecao de fases e execucao MEPA."""

import argparse
import os
import re
import subprocess
import sys
import tempfile

from .parser import compile_source
from .types_sym import CompileError

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEPA_OFFICIAL = os.path.join(PROJECT_ROOT, "mepa", "mepa_pt.py")
MEPA_FLOAT = os.path.join(PROJECT_ROOT, "mepa", "mepa_float.py")

# Resumo que o interpretador imprime ao final ("12 instrucoes executadas"): e
# informativo, nao e erro. O miolo da palavra fica tolerante a acentuacao para
# que um locale inesperado no computador de quem roda nao quebre a deteccao.
_INFO_RE = re.compile(r"^\d+\s+instru\S+es\s+executadas$")


def _uses_float(result):
    return any(tok_type in ("REAL", "FLOAT") for _, tok_type, _ in result.tokens)


def run_in_mepa(mepa_lines, stdin_text="", use_float=False):
    """Executa linhas MEPA no interpretador oficial (ou mepa_float para reais)."""
    script = MEPA_FLOAT if use_float else MEPA_OFFICIAL
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".mepa", encoding="utf-8", delete=False
    ) as tmp:
        tmp.write("\n".join(mepa_lines) + "\n")
        tmp_path = tmp.name

    try:
        # mepa_float.py reconfigura os proprios fluxos para UTF-8, mas o mepa_pt.py
        # oficial nao: ele escreve no encoding do locale (cp1252 no Windows PT-BR).
        # Sem forcar PYTHONIOENCODING o resumo "N instrucoes executadas" chega com
        # bytes invalidos, deixa de casar com _INFO_RE e e tratado como erro real.
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.run(
            [sys.executable, script, "--silent", f"--progfile={tmp_path}"],
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            env=env,
        )
        stdout_lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        stderr_lines = [ln.strip() for ln in proc.stderr.splitlines() if ln.strip()]
        if use_float:
            info = [ln for ln in stdout_lines if _INFO_RE.match(ln)]
            values = [ln for ln in stdout_lines if not _INFO_RE.match(ln)]
            ok = proc.returncode == 0
            return ok, values, info, "\n".join(stderr_lines)
        non_info = [ln for ln in stderr_lines if not _INFO_RE.match(ln)]
        info = [ln for ln in stderr_lines if _INFO_RE.match(ln)]
        ok = (proc.returncode == 0) and (len(non_info) == 0)
        return ok, stdout_lines, info, "\n".join(non_info)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def print_phases(result):
    """Exibe tokens, derivacao sintatica, tabela de simbolos e codigo MVP."""
    print("=" * 72)
    print("FASE 1 - ANALISE LEXICA (TOKENS)")
    print("=" * 72)
    for line, ttype, val in result.tokens:
        print(f"  L{line:<3d} | {ttype:<14} | {val!r}")

    print("\n" + "=" * 72)
    print("FASE 2 - ANALISE SINTATICA (DERIVACOES LALR)")
    print("=" * 72)
    for step in result.derivations:
        print(f"  {step}")

    print("\n" + "=" * 72)
    print("FASE 3 - TABELA DE SIMBOLOS POR ESCOPO")
    print("=" * 72)
    for env in result.scopes:
        if not env.entries and env.scope_name == "global":
            continue
        parent_name = env.prev.scope_name if env.prev else "-"
        print(f"  Escopo: {env.scope_name} (pai={parent_name}, uso={env.usage} bytes)")
        if not env.entries:
            print("    (sem variaveis declaradas)")
        for sym in env.entries:
            decl_line = f"L{sym.line}" if sym.line is not None else "?"
            print(
                f"    {sym.name:<12} | tipo={str(sym.type):<14} | "
                f"largura={sym.type.width:<3d} | offset={sym.offset:<3d} | decl={decl_line}"
            )

    print("\n" + "=" * 72)
    print("FASE 4 - CODIGO MVP GERADO (MEPA 5.0)")
    print("=" * 72)
    for line in result.mepa_lines:
        print(line)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Compilador uC (Modulo 5 - Trilha A: for, continue, +=/-=/*=/ /=)"
    )
    ap.add_argument("source", help="Arquivo .uc de entrada")
    ap.add_argument("--show-phases", action="store_true", help="Mostra tokens, derivacoes, simbolos e MVP")
    ap.add_argument("--run", action="store_true", help="Executa o codigo gerado no interpretador MEPA 5.0")
    ap.add_argument("--stdin", default="", help="Entrada padrao enviada ao LEIT no MEPA")
    ap.add_argument("--ref-format", action="store_true", help="Imprime MVP no formato de referencia Java")
    ap.add_argument("--sem-conv", action="store_true", help="Desativa emissao de CONV")
    ap.add_argument("--sem-temp", action="store_true", help="Desativa slot temporario por bloco")
    ap.add_argument("--out", help="Caminho opcional para salvar o .mepa gerado")
    args = ap.parse_args(argv)

    with open(args.source, "r", encoding="utf-8") as f:
        src = f.read()

    try:
        result = compile_source(
            src,
            emit_conv=not args.sem_conv,
            emit_temp=not args.sem_temp,
        )
    except CompileError as exc:
        print(exc, file=sys.stderr)
        return 1

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("\n".join(result.mepa_lines) + "\n")

    if args.show_phases:
        print_phases(result)
    elif not args.run:
        lines = result.ref_lines if args.ref_format else result.mepa_lines
        print("\n".join(lines))

    if args.run:
        use_float = _uses_float(result)
        ok, values, info, err_msg = run_in_mepa(
            result.mepa_lines, stdin_text=args.stdin, use_float=use_float
        )
        print("\n" + "=" * 72)
        interp_label = "MEPA 5.0 (mepa_float.py)" if use_float else "MEPA 5.0 (oficial mepa_pt.py)"
        print(f"EXECUCAO - {interp_label}")
        print("=" * 72)
        if not ok:
            print(f"Erro na execucao MEPA: {err_msg}", file=sys.stderr)
            return 1
        if values:
            for val in values:
                print(val)
        else:
            print("(sem saida)")
        if info:
            print(f"[{info[0]}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
