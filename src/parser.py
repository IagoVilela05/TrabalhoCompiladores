"""Analisador sintatico LALR(1), semantico e gerador de codigo MVP para uC (Trilha A)."""

from dataclasses import dataclass
import sys
import ply.yacc as yacc

from .codegen import CodeGenerator
from .lexer import build_lexer, tokenize, tokens  # noqa: F401 (PLY exige 'tokens')
from .types_sym import (
    Array,
    Bool,
    Char,
    Env,
    Float,
    Id,
    Int,
    Pointer,
    Record,
    assignable,
    build_array,
    err,
    is_numeric,
    max_type,
)

_ACTIVE_CTX = None


@dataclass
class CompileResult:
    """Artefatos completos produzidos pela compilacao (para CLI e testes)."""

    tokens: list
    derivations: list
    scopes: list
    ref_lines: list
    mepa_lines: list


def _conv_if_needed(ctx, t1, t2):
    from .types_sym import max_type

    if max_type(t1, t2) is Float and ctx.emit_conv:
        ctx.emit("CONV")


def _arith_check(ctx, p, instr):
    from .types_sym import max_type

    a, b = p[1], p[3]
    r = max_type(a, b)
    if r is None:
        err(f"linha {p.lineno(2)}: erro semântico: tipos {a} e {b} são incompatíveis")
    ctx.emit(instr)
    return r


def _cmp_check(ctx, p, instr):
    a, b = p[1], p[3]
    if is_numeric(a) and is_numeric(b):
        _conv_if_needed(ctx, a, b)
    elif a.matches(b):
        pass
    else:
        err(f"linha {p.lineno(2)}: erro semântico: tipos {a} e {b} são incompatíveis")
    ctx.emit(instr)
    return Bool


def _logic_check(ctx, p, instr, op):
    a, b = p[1], p[3]
    if a is not Bool or b is not Bool:
        err(
            f"linha {p.lineno(2)}: erro semântico: "
            f"operandos de {op} devem ser booleanos (recebeu {a} e {b})"
        )
    ctx.emit(instr)
    return Bool


start = "program"
precedence = (("nonassoc", "IFX"), ("nonassoc", "ELSE"))


def p_program_init(p):
    """program_init : """
    ctx = p.parser.ctx
    ctx.top = Env(None, scope_name="global")
    ctx.scope_history.append(ctx.top)
    ctx.emit("INPP")


def p_program(p):
    """program : program_init block"""
    ctx = p.parser.ctx
    ctx.log_rule(1, "program -> block")
    ctx.emit("PARA")
    ctx.emit("FIM")


def p_block_open(p):
    """block_open : '{'"""
    ctx = p.parser.ctx
    saved_offset = ctx.offset
    prev_top = ctx.top
    depth = len(ctx.blocks)
    ctx.top = Env(prev_top, scope_name=f"bloco_{depth}@L{p.lineno(1)}")
    ctx.scope_history.append(ctx.top)
    ctx.blocks.append({
        "env": ctx.top,
        "prev_top": prev_top,
        "saved_offset": saved_offset,
        "temp_offset": None,
    })


def p_block_close(p):
    """block_close : '}'"""
    ctx = p.parser.ctx
    ctx.log_rule(p.lineno(1), "block -> { decls stmts }")
    b = ctx.blocks.pop()
    if b["env"].usage > 0:
        ctx.emit(f"DMEM {b['env'].usage}")
    ctx.offset = b["saved_offset"]
    ctx.top = b["prev_top"]
    if ctx.top is not None and ctx.top.prev is None:
        ctx.program_closed = True


def p_block(p):
    """block : block_open decls temp_alloc stmts block_close"""
    pass


def p_temp_alloc(p):
    """temp_alloc : """
    ctx = p.parser.ctx
    if ctx.emit_temp:
        ctx.blocks[-1]["temp_offset"] = ctx.offset
        ctx.emit("AMEM 4\t; temp (ponteiro)")
        ctx.top.usage += 4
        ctx.offset += 4


def p_decls(p):
    """decls : decls decl
             | empty"""
    pass


def p_record_open(p):
    """record_open : RECORD '{'"""
    ctx = p.parser.ctx
    ctx.record_stack.append((ctx.top, ctx.offset, ctx.in_record_decl))
    ctx.top = Env(None, scope_name=f"record@L{p.lineno(1)}")
    ctx.scope_history.append(ctx.top)
    ctx.offset = 0
    ctx.in_record_decl = True


def p_base_type_primitive(p):
    """base_type : INT
                 | FLOAT
                 | CHAR
                 | BOOL"""
    p[0] = {"int": Int, "float": Float, "char": Char, "bool": Bool}[p[1]]


def p_base_type_record(p):
    """base_type : record_open decls '}'"""
    ctx = p.parser.ctx
    rec_type = Record(ctx.top)
    ctx.top, ctx.offset, ctx.in_record_decl = ctx.record_stack.pop()
    ctx.log_rule(p.lineno(3), "base_type -> record { decls }")
    p[0] = rec_type


def p_dims_single(p):
    """dims : '[' NUM ']'"""
    if p[2] <= 0:
        err(f"linha {p.lineno(2)}: erro semântico: dimensão do arranjo deve ser positiva")
    p[0] = [p[2]]


def p_dims_multi(p):
    """dims : dims '[' NUM ']'"""
    if p[3] <= 0:
        err(f"linha {p.lineno(3)}: erro semântico: dimensão do arranjo deve ser positiva")
    p[0] = p[1] + [p[3]]


def p_type_base(p):
    """type : base_type"""
    p[0] = p[1]


def p_type_array(p):
    """type : base_type dims"""
    p[0] = build_array(p[1], p[2])


def p_type_pointer(p):
    """type : base_type '#'"""
    p[0] = Pointer(p[1])


def p_type_array_pointer(p):
    """type : base_type dims '#'"""
    p[0] = Pointer(build_array(p[1], p[2]))


def p_id_list_single(p):
    """id_list : ID"""
    p[0] = [(p[1], p.lineno(1))]


def p_id_list_multi(p):
    """id_list : ID ',' id_list"""
    p[0] = [(p[1], p.lineno(1))] + p[3]


def p_decl(p):
    """decl : type id_list ';'"""
    ctx = p.parser.ctx
    tipo = p[1]
    for nome, linha in p[2]:
        ctx.top.put(nome, Id(nome, tipo, ctx.offset, line=linha), linha)
        if not ctx.in_record_decl:
            ctx.emit(f"AMEM {tipo.width}\t; {nome} address: {ctx.offset}")
        ctx.offset += tipo.width
    ctx.log_rule(p.lineno(3), f"decl -> {tipo} {', '.join(n for n, _ in p[2])} ;")


def p_stmts(p):
    """stmts : stmts stmt
             | empty"""
    pass


def p_loc_id(p):
    """loc : ID"""
    ctx = p.parser.ctx
    id_ = ctx.top.get(p[1])
    if id_ is None:
        err(f"linha {p.lineno(1)}: erro semântico: variável não declarada {p[1]}")
    p[0] = {"type": id_.type, "indirect": False, "id": id_, "name": id_.name}


def p_loc_deref(p):
    """loc : '#' ID"""
    ctx = p.parser.ctx
    id_ = ctx.top.get(p[2])
    if id_ is None:
        err(f"linha {p.lineno(2)}: erro semântico: variável não declarada {p[2]}")
    if not isinstance(id_.type, Pointer):
        err(f"linha {p.lineno(2)}: erro semântico: a variável {p[2]} não é um ponteiro")
    ctx.emit(f"CRVL 0,{id_.offset}\t; {id_.name}")
    p[0] = {"type": id_.type.of, "indirect": True, "id": id_, "name": f"#{id_.name}"}


def p_array_base(p):
    """array_base : ID"""
    ctx = p.parser.ctx
    id_ = ctx.top.get(p[1])
    if id_ is None:
        err(f"linha {p.lineno(1)}: erro semântico: variável não declarada {p[1]}")
    if not isinstance(id_.type, Array):
        err(f"linha {p.lineno(1)}: erro semântico: a variável {p[1]} não é um arranjo")
    ctx.emit(f"CREN 0,{id_.offset}\t; &{id_.name}[0]")
    p[0] = {"type": id_.type, "indirect": True, "id": id_, "name": id_.name}


def p_array_loc_single(p):
    """array_loc : array_base '[' bool ']'"""
    ctx = p.parser.ctx
    base = p[1]
    arr_type = base["type"]
    if p[3] is not Int:
        err(f"linha {p.lineno(2)}: erro semântico: o índice do arranjo deve ser inteiro (recebeu {p[3]})")
    ctx.emit(f"INDX {arr_type.of.width}")
    p[0] = {"type": arr_type.of, "indirect": True, "id": base["id"], "name": f"{base['name']}[]"}


def p_array_loc_multi(p):
    """array_loc : array_loc '[' bool ']'"""
    ctx = p.parser.ctx
    base = p[1]
    arr_type = base["type"]
    if not isinstance(arr_type, Array):
        err(f"linha {p.lineno(2)}: erro semântico: excesso de dimensões em {base['name']}")
    if p[3] is not Int:
        err(f"linha {p.lineno(2)}: erro semântico: o índice do arranjo deve ser inteiro (recebeu {p[3]})")
    ctx.emit(f"INDX {arr_type.of.width}")
    p[0] = {"type": arr_type.of, "indirect": True, "id": base["id"], "name": f"{base['name']}[]"}


def p_loc_array(p):
    """loc : array_loc"""
    p[0] = p[1]


def p_loc_field(p):
    """loc : loc '.' ID"""
    ctx = p.parser.ctx
    base = p[1]
    if not isinstance(base["type"], Record):
        err(f"linha {p.lineno(2)}: erro semântico: {base['name']} não é um registro")
    field_id = base["type"].env.get(p[3])
    if field_id is None:
        err(f"linha {p.lineno(3)}: erro semântico: campo {p[3]} não encontrado no registro")
    if not base["indirect"]:
        ctx.emit(f"CREN 0,{base['id'].offset}\t; &{base['id'].name}")
    ctx.emit(f"CRCT {field_id.offset}")
    ctx.emit("INDX 1")
    p[0] = {"type": field_id.type, "indirect": True, "id": base["id"], "name": f"{base['name']}.{p[3]}"}


_COMPOUND_OPS = {
    "+=": "SOMA",
    "-=": "SUBT",
    "*=": "MULT",
    "/=": "DIVI",
}


def p_assign_op(p):
    """assign_op : ASSIGN
                 | PLUS_ASSIGN
                 | MINUS_ASSIGN
                 | TIMES_ASSIGN
                 | DIVIDE_ASSIGN"""
    p[0] = (p[1], p.lineno(1))


def p_assign_lhs(p):
    """assign_lhs : loc assign_op"""
    ctx = p.parser.ctx
    loc = p[1]
    op, op_line = p[2]
    if op == "=":
        if loc["indirect"]:
            ctx.emit(f"ARMZ 0,{ctx.current_temp_offset()}\t; temp <- endereço")
    else:
        if loc["indirect"]:
            tmp = ctx.current_temp_offset()
            ctx.emit(f"ARMZ 0,{tmp}\t; temp <- endereço")
            ctx.emit(f"CRVI 0,{tmp}\t; valor atual de {loc['name']}")
        else:
            ctx.emit(f"CRVL 0,{loc['id'].offset}\t; {loc['id'].name}")
    p[0] = (loc, op, op_line)


def p_assign_expr(p):
    """assign_expr : assign_lhs bool"""
    ctx = p.parser.ctx
    loc, op, assign_line = p[1]
    tipo_exp = p[2]

    if op == "=":
        if not assignable(loc["type"], tipo_exp):
            err(f"linha {assign_line}: erro semântico: tipos {loc['type']} e {tipo_exp} são incompatíveis")
    else:
        if not (is_numeric(loc["type"]) and is_numeric(tipo_exp)):
            err(f"linha {assign_line}: erro semântico: tipos {loc['type']} e {tipo_exp} são incompatíveis")
        if max_type(loc["type"], tipo_exp) is Float and loc["type"] is not Float:
            err(
                f"linha {assign_line}: erro semântico: "
                f"atribuição composta {op} não permite estreitamento de {tipo_exp} para {loc['type']}"
            )
        ctx.emit(_COMPOUND_OPS[op])

    if loc["indirect"]:
        ctx.emit(f"ARMI 0,{ctx.current_temp_offset()}\t; grava via temp")
    else:
        ctx.emit(f"ARMZ 0,{loc['id'].offset}\t; {loc['id'].name}")
    ctx.log_rule(assign_line, f"assign_expr -> {loc['name']} {op} bool")


def p_stmt_assign(p):
    """stmt : assign_expr ';'"""
    pass


def p_stmt_print(p):
    """stmt : PRINT '(' bool ')' ';'"""
    ctx = p.parser.ctx
    if not is_numeric(p[3]):
        err(f"linha {p.lineno(1)}: erro semântico: a expressão deveria ter valor numérico (recebeu {p[3]})")
    ctx.emit("IMPR")
    ctx.log_rule(p.lineno(1), "stmt -> print ( bool ) ;")


def p_stmt_read(p):
    """stmt : READ '(' loc ')' ';'"""
    ctx = p.parser.ctx
    loc = p[3]
    if not is_numeric(loc["type"]):
        err(f"linha {p.lineno(1)}: erro semântico: read espera um destino numérico (recebeu {loc['type']})")
    if loc["indirect"]:
        tmp = ctx.current_temp_offset()
        ctx.emit(f"ARMZ 0,{tmp}\t; temp <- endereço")
        ctx.emit("LEIT")
        ctx.emit(f"ARMI 0,{tmp}\t; grava via temp")
    else:
        ctx.emit("LEIT")
        ctx.emit(f"ARMZ 0,{loc['id'].offset}\t; {loc['id'].name}")
    ctx.log_rule(p.lineno(1), f"stmt -> read ( {loc['name']} ) ;")


def p_stmt_block(p):
    """stmt : block"""
    pass


def p_stmt_empty(p):
    """stmt : ';'"""
    pass


# --- Condicionais (if / if-else) ---

def p_if_head(p):
    """if_head : IF '(' bool ')'"""
    ctx = p.parser.ctx
    if p[3] is not Bool:
        err(f"linha {p.lineno(1)}: erro semântico: a expressão não tem valor booleano (recebeu {p[3]})")
    idx = ctx.emit_marked("DSVF")
    ctx.ifs.append({"falses": ctx.make_list(idx), "line": p.lineno(1)})


def p_stmt_if(p):
    """stmt : if_head stmt %prec IFX"""
    ctx = p.parser.ctx
    info = ctx.ifs.pop()
    l1 = ctx.new_label()
    ctx.emit_here(l1)
    ctx.backpatch(info["falses"], l1)
    ctx.log_rule(info["line"], "stmt -> if ( bool ) stmt")


def p_if_else_head(p):
    """if_else_head : if_head stmt ELSE"""
    ctx = p.parser.ctx
    idx = ctx.emit_marked("DSVS")
    l1 = ctx.new_label()
    ctx.emit_here(l1)
    ctx.backpatch(ctx.ifs[-1]["falses"], l1)
    ctx.ifs[-1]["exits"] = ctx.make_list(idx)


def p_stmt_if_else(p):
    """stmt : if_else_head stmt"""
    ctx = p.parser.ctx
    info = ctx.ifs.pop()
    l2 = ctx.new_label()
    ctx.emit_here(l2)
    ctx.backpatch(info["exits"], l2)
    ctx.log_rule(info["line"], "stmt -> if ( bool ) stmt else stmt")


# --- Lacos (while, do-while, for, break, continue) ---

def p_while_start(p):
    """while_start : """
    ctx = p.parser.ctx
    l1 = ctx.new_label()
    ctx.emit_here(l1)
    ctx.loops.append({
        "kind": "while",
        "line": 1,
        "block_depth": len(ctx.blocks),
        "begin": l1,
        "continue_target": l1,
        "continues": [],
        "exits": [],
    })


def p_while_head(p):
    """while_head : WHILE '(' while_start bool ')'"""
    ctx = p.parser.ctx
    ctx.loops[-1]["line"] = p.lineno(1)
    if p[4] is not Bool:
        err(f"linha {p.lineno(1)}: erro semântico: a expressão não tem valor booleano (recebeu {p[4]})")
    idx = ctx.emit_marked("DSVF")
    ctx.loops[-1]["exits"].append(idx)


def p_stmt_while(p):
    """stmt : while_head stmt"""
    ctx = p.parser.ctx
    w = ctx.loops.pop()
    ctx.emit(f"DSVS {w['begin']}")
    l2 = ctx.new_label()
    ctx.emit_here(l2)
    ctx.backpatch(w["exits"], l2)
    ctx.log_rule(w["line"], "stmt -> while ( bool ) stmt")


def p_do_start(p):
    """do_start : DO"""
    ctx = p.parser.ctx
    l1 = ctx.new_label()
    ctx.emit_here(l1)
    ctx.loops.append({
        "kind": "do_while",
        "line": p.lineno(1),
        "while_line": p.lineno(1),
        "block_depth": len(ctx.blocks),
        "begin": l1,
        "continue_target": None,
        "continues": [],
        "exits": [],
    })


def p_do_while_cond_start(p):
    """do_while_cond_start : WHILE '('"""
    ctx = p.parser.ctx
    w = ctx.loops[-1]
    w["while_line"] = p.lineno(1)
    if w["continues"]:
        l_cond = ctx.new_label()
        ctx.emit_here(l_cond)
        ctx.backpatch(w["continues"], l_cond)


def p_stmt_do(p):
    """stmt : do_start stmt do_while_cond_start bool ')' ';'"""
    ctx = p.parser.ctx
    w = ctx.loops.pop()
    if p[4] is not Bool:
        err(f"linha {w['while_line']}: erro semântico: a expressão não tem valor booleano (recebeu {p[4]})")
    l2 = ctx.new_label()
    ctx.emit(f"DSVF {l2}")
    ctx.emit(f"DSVS {w['begin']}")
    ctx.emit_here(l2)
    if w["exits"]:
        ctx.backpatch(w["exits"], l2)
    ctx.log_rule(w["line"], "stmt -> do stmt while ( bool ) ;")


def p_for_open(p):
    """for_open : FOR '('"""
    ctx = p.parser.ctx
    prev_top = ctx.top
    saved_offset = ctx.offset
    for_env = Env(prev_top, scope_name=f"for@L{p.lineno(1)}")
    ctx.scope_history.append(for_env)
    ctx.top = for_env
    ctx.loops.append({
        "kind": "for",
        "line": p.lineno(1),
        "block_depth": len(ctx.blocks),
        "begin": None,
        "continue_target": None,
        "continues": [],
        "exits": [],
        "body_jumps": [],
        "scope": {
            "env": for_env,
            "prev_top": prev_top,
            "saved_offset": saved_offset,
        },
    })


def p_for_decl_lhs(p):
    """for_decl_lhs : type ID ASSIGN"""
    ctx = p.parser.ctx
    tipo, nome, linha_id, linha_eq = p[1], p[2], p.lineno(2), p.lineno(3)
    if isinstance(tipo, (Array, Record)):
        err(
            f"linha {linha_eq}: erro semântico: "
            f"inicialização direta no for exige tipo escalar (recebeu {tipo})"
        )
    id_ = Id(nome, tipo, ctx.offset, line=linha_id)
    ctx.emit(f"AMEM {tipo.width}\t; {nome} address: {ctx.offset}")
    ctx.offset += tipo.width
    p[0] = (id_, linha_eq)


def p_for_init_decl_assign(p):
    """for_init : for_decl_lhs bool"""
    ctx = p.parser.ctx
    id_, linha_eq = p[1]
    tipo_exp = p[2]
    if not assignable(id_.type, tipo_exp):
        err(f"linha {linha_eq}: erro semântico: tipos {id_.type} e {tipo_exp} são incompatíveis")
    ctx.top.put(id_.name, id_, id_.line)
    ctx.emit(f"ARMZ 0,{id_.offset}\t; {id_.name}")


def p_for_init_decl_only(p):
    """for_init : type ID"""
    ctx = p.parser.ctx
    tipo, nome, linha_id = p[1], p[2], p.lineno(2)
    id_ = Id(nome, tipo, ctx.offset, line=linha_id)
    ctx.top.put(nome, id_, linha_id)
    ctx.emit(f"AMEM {tipo.width}\t; {nome} address: {ctx.offset}")
    ctx.offset += tipo.width


def p_for_init_assign(p):
    """for_init : assign_expr"""
    pass


def p_for_init_empty(p):
    """for_init : empty"""
    pass


def p_for_init_end(p):
    """for_init_end : for_open for_init ';'"""
    ctx = p.parser.ctx
    l_cond = ctx.new_label()
    ctx.emit_here(l_cond)
    ctx.loops[-1]["begin"] = l_cond


def p_for_cond_bool(p):
    """for_cond : bool"""
    ctx = p.parser.ctx
    if p[1] is not Bool:
        err(f"linha {ctx.loops[-1]['line']}: erro semântico: a expressão do for não tem valor booleano (recebeu {p[1]})")
    idx_exit = ctx.emit_marked("DSVF")
    idx_body = ctx.emit_marked("DSVS")
    ctx.loops[-1]["exits"].append(idx_exit)
    ctx.loops[-1]["body_jumps"].append(idx_body)


def p_for_cond_empty(p):
    """for_cond : empty"""
    ctx = p.parser.ctx
    idx_body = ctx.emit_marked("DSVS")
    ctx.loops[-1]["body_jumps"].append(idx_body)


def p_for_cond_end(p):
    """for_cond_end : for_init_end for_cond ';'"""
    ctx = p.parser.ctx
    l_step = ctx.new_label()
    ctx.emit_here(l_step)
    ctx.loops[-1]["continue_target"] = l_step


def p_for_step_assign(p):
    """for_step : assign_expr"""
    pass


def p_for_step_empty(p):
    """for_step : empty"""
    pass


def p_for_head(p):
    """for_head : for_cond_end for_step ')'"""
    ctx = p.parser.ctx
    f = ctx.loops[-1]
    ctx.emit(f"DSVS {f['begin']}")
    l_body = ctx.new_label()
    ctx.emit_here(l_body)
    ctx.backpatch(f["body_jumps"], l_body)


def p_stmt_for(p):
    """stmt : for_head stmt"""
    ctx = p.parser.ctx
    f = ctx.loops.pop()
    ctx.emit(f"DSVS {f['continue_target']}")
    l_exit = ctx.new_label()
    ctx.emit_here(l_exit)
    ctx.backpatch(f["exits"], l_exit)

    scope = f["scope"]
    if scope["env"].usage > 0:
        ctx.emit(f"DMEM {scope['env'].usage}\t; fim escopo {scope['env'].scope_name}")
    ctx.offset = scope["saved_offset"]
    ctx.top = scope["prev_top"]
    ctx.log_rule(f["line"], "stmt -> for ( for_init ; for_cond ; for_step ) stmt")


def p_stmt_break(p):
    """stmt : BREAK ';'"""
    ctx = p.parser.ctx
    if not ctx.loops:
        err(f"linha {p.lineno(1)}: erro semântico: break fora de um laço")
    inner_usage = ctx.inner_loop_usage(ctx.loops[-1])
    if inner_usage > 0:
        ctx.emit(f"DMEM {inner_usage}\t; limpa bloco interno antes de break")
    idx = ctx.emit_marked("DSVS")
    ctx.loops[-1]["exits"].append(idx)
    ctx.log_rule(p.lineno(1), "stmt -> break ;")


def p_stmt_continue(p):
    """stmt : CONTINUE ';'"""
    ctx = p.parser.ctx
    if not ctx.loops:
        err(f"linha {p.lineno(1)}: erro semântico: continue fora de um laço")
    top_loop = ctx.loops[-1]
    inner_usage = ctx.inner_loop_usage(top_loop)
    if inner_usage > 0:
        ctx.emit(f"DMEM {inner_usage}\t; limpa bloco interno antes de continue")
    if top_loop["continue_target"] is not None:
        ctx.emit(f"DSVS {top_loop['continue_target']}")
    else:
        idx = ctx.emit_marked("DSVS")
        top_loop["continues"].append(idx)
    ctx.log_rule(p.lineno(1), "stmt -> continue ;")


# --- Cascata de expressoes ---

def p_bool_or(p):
    """bool : bool OR join"""
    p[0] = _logic_check(p.parser.ctx, p, "DISJ", "||")


def p_bool_join(p):
    """bool : join"""
    p[0] = p[1]


def p_join_and(p):
    """join : join AND equality"""
    p[0] = _logic_check(p.parser.ctx, p, "CONJ", "&&")


def p_join_equality(p):
    """join : equality"""
    p[0] = p[1]


def p_equality_eq(p):
    """equality : equality EQ rel"""
    p[0] = _cmp_check(p.parser.ctx, p, "CMIG")


def p_equality_ne(p):
    """equality : equality NE rel"""
    p[0] = _cmp_check(p.parser.ctx, p, "CMDG")


def p_equality_rel(p):
    """equality : rel"""
    p[0] = p[1]


def p_rel_lt(p):
    """rel : expr LT expr"""
    p[0] = _cmp_check(p.parser.ctx, p, "CMME")


def p_rel_le(p):
    """rel : expr LE expr"""
    p[0] = _cmp_check(p.parser.ctx, p, "CMEG")


def p_rel_gt(p):
    """rel : expr GT expr"""
    p[0] = _cmp_check(p.parser.ctx, p, "CMMA")


def p_rel_ge(p):
    """rel : expr GE expr"""
    p[0] = _cmp_check(p.parser.ctx, p, "CMAG")


def p_rel_expr(p):
    """rel : expr"""
    p[0] = p[1]


def p_expr_plus(p):
    """expr : expr PLUS term"""
    p[0] = _arith_check(p.parser.ctx, p, "SOMA")


def p_expr_minus(p):
    """expr : expr MINUS term"""
    p[0] = _arith_check(p.parser.ctx, p, "SUBT")


def p_expr_term(p):
    """expr : term"""
    p[0] = p[1]


def p_term_times(p):
    """term : term TIMES unary"""
    p[0] = _arith_check(p.parser.ctx, p, "MULT")


def p_term_divide(p):
    """term : term DIVIDE unary"""
    p[0] = _arith_check(p.parser.ctx, p, "DIVI")


def p_term_unary(p):
    """term : unary"""
    p[0] = p[1]


def p_unary_not(p):
    """unary : NOT unary"""
    if p[2] is not Bool:
        err(f"linha {p.lineno(1)}: erro semântico: operando de ! deve ser booleano (recebeu {p[2]})")
    p.parser.ctx.emit("NEGA")
    p[0] = Bool


def p_unary_neg(p):
    """unary : MINUS unary"""
    if not is_numeric(p[2]):
        err(f"linha {p.lineno(1)}: erro semântico: operando de - deve ser numérico (recebeu {p[2]})")
    p.parser.ctx.emit("INVR")
    p[0] = p[2]


def p_unary_factor(p):
    """unary : factor"""
    p[0] = p[1]


def p_factor_group(p):
    """factor : '(' bool ')'"""
    p[0] = p[2]


def p_factor_loc(p):
    """factor : loc"""
    ctx = p.parser.ctx
    loc = p[1]
    if loc["indirect"]:
        ctx.emit("CONT")
    else:
        ctx.emit(f"CRVL 0,{loc['id'].offset}\t; {loc['id'].name}")
    p[0] = loc["type"]


def p_factor_addr(p):
    """factor : '&' ID"""
    ctx = p.parser.ctx
    id_ = ctx.top.get(p[2])
    if id_ is None:
        err(f"linha {p.lineno(2)}: erro semântico: variável não declarada {p[2]}")
    ctx.emit(f"CREN 0,{id_.offset}\t; &{id_.name}")
    p[0] = Pointer(id_.type)


def p_factor_num(p):
    """factor : NUM"""
    p.parser.ctx.emit(f"CRCT {p[1]}")
    p[0] = Int


def p_factor_real(p):
    """factor : REAL"""
    p.parser.ctx.emit(f"CRCT {p[1]}")
    p[0] = Float


def p_factor_charlit(p):
    """factor : CHARLIT"""
    p.parser.ctx.emit(f"CRCT {p[1]}\t; literal de caractere")
    p[0] = Char


def p_factor_true(p):
    """factor : TRUE"""
    p.parser.ctx.emit("CRCT 1")
    p[0] = Bool


def p_factor_false(p):
    """factor : FALSE"""
    p.parser.ctx.emit("CRCT 0")
    p[0] = Bool


def p_empty(p):
    """empty :"""
    pass


def p_error(p):
    if p is None:
        err("erro de sintaxe: fim inesperado de arquivo")
    if _ACTIVE_CTX is not None and _ACTIVE_CTX.program_closed:
        err(
            f"linha {p.lineno}: erro de sintaxe: "
            f"token inesperado após o fim do programa: {p.value!r}"
        )
    err(f"linha {p.lineno}: erro de sintaxe: token inesperado {p.value!r}")


_PARSER = None


def build_parser(debug=False):
    global _PARSER
    if _PARSER is None or debug:
        _PARSER = yacc.yacc(
            debug=debug,
            write_tables=False,
            errorlog=yacc.PlyLogger(sys.stderr) if debug else yacc.NullLogger(),
        )
    return _PARSER


def compile_source(source, emit_conv=True, emit_temp=True, debug=False):
    """Compila codigo-fonte uC e retorna CompileResult com todas as fases."""
    global _ACTIVE_CTX
    token_list = tokenize(source)
    ctx = CodeGenerator(emit_conv=emit_conv, emit_temp=emit_temp)
    parser = build_parser(debug=debug)
    parser.ctx = ctx
    _ACTIVE_CTX = ctx
    try:
        lexer = build_lexer()
        parser.parse(source, lexer=lexer)
    finally:
        _ACTIVE_CTX = None

    return CompileResult(
        tokens=token_list,
        derivations=ctx.derivation_log,
        scopes=ctx.scope_history,
        ref_lines=ctx.format_reference(),
        mepa_lines=ctx.format_mepa(),
    )
