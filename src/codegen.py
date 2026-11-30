"""Contexto de geracao de codigo MVP com backpatch em passagem unica."""

from .types_sym import err


class CodeGenerator:
    """Mantem o estado do compilador, codigo MVP, backpatch e trilhas de inspecao."""

    def __init__(self, emit_conv=True, emit_temp=True):
        self.emit_conv = emit_conv
        self.emit_temp = emit_temp

        self.top = None
        self.offset = 0
        self.blocks = []
        self.loops = []
        self.ifs = []
        self.record_stack = []
        self.in_record_decl = False
        self.program_closed = False

        self.code = []
        self.pending_labels = []
        self.label_counter = 0

        self.scope_history = []
        self.derivation_log = []

    def new_label(self):
        self.label_counter += 1
        return f"L{self.label_counter}"

    def emit_here(self, label):
        self.pending_labels.append(label)

    def _consume_pending_labels(self):
        labels = list(self.pending_labels)
        self.pending_labels = []
        return labels

    def emit(self, instr):
        self.code.append({
            "op": instr,
            "arg": "",
            "labels": self._consume_pending_labels(),
            "marked": False,
        })

    def emit_marked(self, op):
        self.code.append({
            "op": op,
            "arg": None,
            "labels": self._consume_pending_labels(),
            "marked": True,
        })
        return len(self.code) - 1

    @staticmethod
    def make_list(idx):
        return [idx]

    def patch(self, idx, label):
        if idx < 0 or idx >= len(self.code):
            raise IndexError(f"patch: indice {idx} fora dos limites de code (len={len(self.code)})")
        if not self.code[idx].get("marked", False):
            raise ValueError(f"patch: posicao {idx} ({self.code[idx]['op']}) nao e marcada")
        if self.code[idx]["arg"] is not None:
            raise ValueError(
                f"patch: indice {idx} ({self.code[idx]['op']}) ja remendado com {self.code[idx]['arg']!r}"
            )
        self.code[idx]["arg"] = label

    def backpatch(self, idx_list, label):
        for idx in idx_list:
            self.patch(idx, label)

    def current_temp_offset(self):
        for ctx in reversed(self.blocks):
            if ctx.get("temp_offset") is not None:
                return ctx["temp_offset"]
        err("erro interno: slot temporário de ponteiro não alocado (--sem-temp ativo?)")

    def inner_loop_usage(self, loop_ctx):
        """Total de bytes alocados por blocos internos abertos dentro do laco corrente."""
        depth = loop_ctx.get("block_depth", 0)
        return sum(b["env"].usage for b in self.blocks[depth:])

    def log_rule(self, line, production):
        self.derivation_log.append(f"linha {line}: {production}")

    @staticmethod
    def _render_instr(entry):
        if entry.get("marked", False):
            if entry["arg"] is None:
                raise RuntimeError(f"Instrucao pendente nao remendada: {entry}")
            return f"{entry['op']} {entry['arg']}"
        return entry["op"]

    def format_reference(self):
        out = []
        for entry in self.code:
            for lbl in entry["labels"]:
                out.append(f"{lbl}:")
            out.append(f"    {self._render_instr(entry)}")
        for lbl in self.pending_labels:
            out.append(f"{lbl}:")
        return out

    def format_mepa(self):
        out = []
        for entry in self.code:
            instr_str = self._render_instr(entry)
            if entry["labels"]:
                prefix = " ".join(f"{lbl}:" for lbl in entry["labels"])
                out.append(f"{prefix} {instr_str}")
            else:
                out.append(f"    {instr_str}")
        if self.pending_labels:
            prefix = " ".join(f"{lbl}:" for lbl in self.pending_labels)
            out.append(f"{prefix} NADA")
        return out
