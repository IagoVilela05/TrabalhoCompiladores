"""Sistema de tipos e tabela de simbolos com escopos encadeados para uC."""


class CompileError(Exception):
    """Erro em qualquer fase da compilacao: lexica, sintatica ou semantica."""


def err(msg):
    """Dispara um CompileError com a mensagem formatada."""
    raise CompileError(msg)


class Type:
    """Representa um tipo da linguagem uC e sua largura em bytes."""

    def __init__(self, name, width, numeric):
        self.name = name
        self.width = width
        self.numeric = numeric

    def matches(self, other):
        return self is other

    def __str__(self):
        return self.name

    __repr__ = __str__


Char = Type("char", 1, True)
Bool = Type("bool", 1, False)
Int = Type("int", 4, True)
Float = Type("float", 8, True)


class Array(Type):
    """Tipo arranjo homogêneo (row-major)."""

    def __init__(self, of, size):
        super().__init__(f"{of}[{size}]", of.width * size, False)
        self.of = of
        self.size = size

    def matches(self, other):
        return (
            isinstance(other, Array)
            and self.size == other.size
            and self.of.matches(other.of)
        )


class Pointer(Type):
    """Tipo ponteiro (#T) com largura fixa de 4 bytes."""

    def __init__(self, of):
        super().__init__(f"#{of}", 4, False)
        self.of = of

    def matches(self, other):
        return isinstance(other, Pointer) and self.of.matches(other.of)


class Record(Type):
    """Tipo registro (struct) com comparacao nominal como na referencia Java."""

    def __init__(self, env):
        super().__init__(f"record({env.usage})", env.usage, False)
        self.env = env
        self.size = env.usage

    def matches(self, other):
        return self is other


def build_array(base_type, dims):
    """Constroi tipos Array aninhados em row-major (int[3][4] -> Array(Array(Int, 4), 3))."""
    t = base_type
    for size in reversed(dims):
        t = Array(t, size)
    return t


def is_numeric(t):
    return isinstance(t, Type) and t.numeric


def max_type(t1, t2):
    if not (is_numeric(t1) and is_numeric(t2)):
        return None
    if t1 is Float or t2 is Float:
        return Float
    if t1 is Int or t2 is Int:
        return Int
    return Char


def assignable(target, source):
    if is_numeric(target) and is_numeric(source):
        return True
    return target.matches(source)


class Id:
    """Entrada de simbolo declarada em um escopo."""

    def __init__(self, name, type_, offset, line=None):
        self.name = name
        self.type = type_
        self.offset = offset
        self.line = line

    def __str__(self):
        return f"{self.name} address: {self.offset}"


class Env:
    """Tabela de simbolos de um escopo lexico (bloco, record ou laco for)."""

    def __init__(self, prev=None, scope_name="global"):
        self.table = {}
        self.entries = []
        self.prev = prev
        self.usage = 0
        self.scope_name = scope_name

    def put(self, name, id_, line):
        if name in self.table:
            err(f"linha {line}: erro semântico: variável redeclarada {name}")
        self.table[name] = id_
        self.entries.append(id_)
        self.usage += id_.type.width

    def get(self, name):
        env = self
        while env is not None:
            if name in env.table:
                return env.table[name]
            env = env.prev
        return None
