"""
Interpretador para a Máquina de Execução MEPA 5.0 (Kowaltowski)
Compatível com ECOI2219 — Compiladores (UNIFEI)

Opções:
  --progfile <arquivo>  Arquivo de programa MEPA a executar
  --silent              Remove o banner e o resumo das opções
  --debug               Mostra i, s e o topo da pilha a cada instrução
  --limit N             Interrompe após N instruções (padrão: 100000)
  --step                Para em cada instrução, esperando ENTER
"""

import argparse
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass

VALID_OPS = {
    'INPP', 'PARA', 'NADA',
    'AMEM', 'DMEM',
    'CRCT', 'CRVL', 'CREN', 'CRVI',
    'ARMZ', 'ARMI',
    'SOMA', 'SUBT', 'MULT', 'DIVI', 'INVR', 'CONV',
    'CMME', 'CMMA', 'CMIG', 'CMEG', 'CMAG', 'CMDG',
    'CONJ', 'DISJ', 'NEGA',
    'DSVF', 'DSVS',
    'LEIT', 'IMPR',
    'INDX', 'CONT',
}

LABEL_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$')


def parse_program(lines):
    """
    Lê as linhas do programa MEPA até encontrar FIM.
    O MEPA 5.0 exige que o rótulo e a instrução estejam na mesma linha.
    """
    program = []
    labels = {}

    for lineno, raw_line in enumerate(lines, start=1):
        # Remove comentários iniciados por ';'
        line = raw_line.split(';', 1)[0].strip()
        if not line:
            continue

        # Extrai um ou mais rótulos no início da linha
        line_labels = []
        while True:
            m = LABEL_RE.match(line)
            if not m:
                break
            lbl, rest = m.group(1), m.group(2).strip()
            line_labels.append(lbl)
            line = rest

        if line_labels and not line:
            # Armadilha do MEPA 5.0: rótulo sozinho na linha
            lbl_str = f"{line_labels[-1]}:"
            raise RuntimeError(f"Falta código de instrução {lineno}: {lbl_str}")

        parts = line.split(None, 1)
        op = parts[0].upper()
        arg_str = parts[1].strip() if len(parts) > 1 else None

        if op == 'FIM':
            if line_labels:
                idx = len(program)
                for lbl in line_labels:
                    labels[lbl] = idx
                program.append({'op': 'NADA', 'arg': None, 'lineno': lineno, 'raw': raw_line.strip()})
            break

        if op not in VALID_OPS:
            raise RuntimeError(f"Instrução inválida ({lineno}): {op}")

        idx = len(program)
        for lbl in line_labels:
            labels[lbl] = idx

        program.append({'op': op, 'arg': arg_str, 'lineno': lineno, 'raw': raw_line.strip()})

    return program, labels


def parse_number(val_str):
    try:
        return int(val_str)
    except ValueError:
        return float(val_str)


def parse_pair(arg_str, lineno):
    if not arg_str or ',' not in arg_str:
        raise RuntimeError(f"Erro na execução (linha {lineno}: operando inválido)")
    a, b = arg_str.split(',', 1)
    return int(a.strip()), int(b.strip())


def run_mepa(program, labels, silent=False, debug=False, limit=100000, step=False, input_stream=None):
    if input_stream is None:
        input_stream = sys.stdin

    input_tokens = []

    def next_input():
        while not input_tokens:
            line = input_stream.readline()
            if not line:
                raise RuntimeError("Erro na execução: fim de entrada inesperado em LEIT")
            input_tokens.extend(line.strip().split())
        return parse_number(input_tokens.pop(0))

    M = [0] * 65536
    D = [0] * 16
    i = 0
    s = -1
    executed = 0

    def pop():
        nonlocal s
        if s < 0:
            raise RuntimeError("Erro na execução: pilha desbalanceada (underflow)")
        val = M[s]
        s -= 1
        return val

    def push(val):
        nonlocal s
        s += 1
        if s >= len(M):
            raise RuntimeError("Erro na execução: estouro de pilha (overflow)")
        M[s] = val

    while 0 <= i < len(program):
        if executed >= limit:
            raise RuntimeError("Número máximo de instruções excedido")

        instr = program[i]
        op = instr['op']
        arg = instr['arg']
        lineno = instr['lineno']
        executed += 1

        if debug:
            top_val = M[s] if s >= 0 else None
            print(f"[DEBUG] i={i:03d} (linha {lineno:02d}) | {op:<5} {arg or '':<8} | s={s} | topo={top_val}",
                  file=sys.stderr)

        if step:
            sys.stderr.write(f"[STEP] i={i} ({op} {arg or ''}) > Pressione ENTER...")
            sys.stderr.flush()
            sys.stdin.readline()

        if op == 'INPP':
            s = -1
            D[0] = 0
            i += 1
        elif op == 'PARA':
            break
        elif op == 'NADA':
            i += 1
        elif op == 'AMEM':
            m = int(arg)
            s += m
            i += 1
        elif op == 'DMEM':
            m = int(arg)
            s -= m
            if s < -1:
                raise RuntimeError("Erro na execução: pilha desbalanceada em DMEM")
            i += 1
        elif op == 'CRCT':
            push(parse_number(arg))
            i += 1
        elif op == 'CRVL':
            m, n = parse_pair(arg, lineno)
            push(M[D[m] + n])
            i += 1
        elif op == 'CREN':
            m, n = parse_pair(arg, lineno)
            push(D[m] + n)
            i += 1
        elif op == 'CRVI':
            m, n = parse_pair(arg, lineno)
            addr = int(M[D[m] + n])
            push(M[addr])
            i += 1
        elif op == 'ARMZ':
            m, n = parse_pair(arg, lineno)
            val = pop()
            M[D[m] + n] = val
            i += 1
        elif op == 'ARMI':
            m, n = parse_pair(arg, lineno)
            val = pop()
            addr = int(M[D[m] + n])
            M[addr] = val
            i += 1
        elif op == 'INDX':
            k = int(arg)
            idx_val = pop()
            base_addr = pop()
            push(base_addr + idx_val * k)
            i += 1
        elif op == 'CONT':
            addr = int(pop())
            push(M[addr])
            i += 1
        elif op == 'SOMA':
            b, a = pop(), pop()
            push(a + b)
            i += 1
        elif op == 'SUBT':
            b, a = pop(), pop()
            push(a - b)
            i += 1
        elif op == 'MULT':
            b, a = pop(), pop()
            push(a * b)
            i += 1
        elif op == 'DIVI':
            b, a = pop(), pop()
            if b == 0:
                raise RuntimeError("Erro na execução: divisão por zero")
            if isinstance(a, int) and isinstance(b, int):
                push(int(a / b))
            else:
                push(a / b)
            i += 1
        elif op == 'INVR':
            a = pop()
            push(-a)
            i += 1
        elif op == 'CONV':
            if s >= 1:
                M[s] = float(M[s])
                M[s - 1] = float(M[s - 1])
            elif s == 0:
                M[s] = float(M[s])
            i += 1
        elif op == 'CMME':
            b, a = pop(), pop()
            push(1 if a < b else 0)
            i += 1
        elif op == 'CMMA':
            b, a = pop(), pop()
            push(1 if a > b else 0)
            i += 1
        elif op == 'CMIG':
            b, a = pop(), pop()
            push(1 if a == b else 0)
            i += 1
        elif op == 'CMEG':
            b, a = pop(), pop()
            push(1 if a <= b else 0)
            i += 1
        elif op == 'CMAG':
            b, a = pop(), pop()
            push(1 if a >= b else 0)
            i += 1
        elif op == 'CMDG':
            b, a = pop(), pop()
            push(1 if a != b else 0)
            i += 1
        elif op == 'CONJ':
            b, a = pop(), pop()
            push(1 if (a != 0 and b != 0) else 0)
            i += 1
        elif op == 'DISJ':
            b, a = pop(), pop()
            push(1 if (a != 0 or b != 0) else 0)
            i += 1
        elif op == 'NEGA':
            a = pop()
            push(0 if a != 0 else 1)
            i += 1
        elif op == 'DSVF':
            cond = pop()
            if cond == 0:
                if arg not in labels:
                    raise RuntimeError(f"Erro na execução: rótulo indefinido {arg}")
                i = labels[arg]
            else:
                i += 1
        elif op == 'DSVS':
            if arg not in labels:
                raise RuntimeError(f"Erro na execução: rótulo indefinido {arg}")
            i = labels[arg]
        elif op == 'LEIT':
            push(next_input())
            i += 1
        elif op == 'IMPR':
            val = pop()
            print(val)
            i += 1

    print(f"{executed} instruções executadas")


def main():
    parser = argparse.ArgumentParser(description="Interpretador MEPA 5.0")
    parser.add_argument('--progfile', '-p', required=True, help="Arquivo MEPA a executar")
    parser.add_argument('--silent', '-s', action='store_true', help="Remove o banner e o resumo das opções")
    parser.add_argument('--debug', '-d', action='store_true', help="Mostra i, s e o topo da pilha a cada instrução")
    parser.add_argument('--limit', '-l', type=int, default=100000, help="Limite máximo de instruções")
    parser.add_argument('--step', action='store_true', help="Para em cada instrução esperando ENTER")
    args = parser.parse_args()

    if not args.silent:
        print("MEPA 5.0 - Máquina de Execução à Pilha", file=sys.stderr)
        print(f"Arquivo: {args.progfile} | Limite: {args.limit}", file=sys.stderr)

    with open(args.progfile, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    try:
        program, labels = parse_program(lines)
        run_mepa(program, labels, silent=args.silent, debug=args.debug,
                 limit=args.limit, step=args.step)
    except RuntimeError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
