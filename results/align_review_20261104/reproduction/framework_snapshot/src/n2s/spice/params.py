"""Parameter evaluator and scope binding of the strict front end (WP-A; I7 §4.2 "Parameter evaluator", "Scope
precedence", "Flatten"; I8 §4.2 hierarchical parameter binding; I1 §4.4 qualified names).

  * Safe evaluator: a small recursive-descent parser (no eval, no Python ast execution) over a whitelisted grammar:
    numbers through spice.numbers (dialect scale tables; ambiguous tokens raise), names, operators
    + - * / ^ ** %, comparisons == != < <= > >=, && || !, the ternary a ? b : c and the functions in FUNCTIONS
    (plus `if(c, a, b)`). Values are exact Decimals (50 significant digits); transcendental functions go through
    Decimal's own exp/ln/sqrt or, for trigonometry, float. Unresolvable values raise ParamError; callers keep the raw
    text.
  * Two lookup orders (global-first: HSPICE PARHIER=GLOBAL; local-first: hspice parhier=local, ngspice, spectre,
    ltspice). If they disagree and neither the dialect nor an `.option parhier=` decides, the statement is rejected
    naming the parameter (`evaluate_param` raises ParamError).
  * Scope collisions of one .param name across scopes are renamed '<name>__<scope>' (deterministic, checked).

Scopes. A Scope is one instance level: '<top>' (whose `local` holds the global .param texts) or an instance path
('X1/', 'X1/X2/'). Instance parameters are texts written on the X line and are evaluated in the PARENT scope; subckt
defaults and subckt-local .param texts are evaluated in the scope itself. Lookup walks the instance chain upwards
(HSPICE-style inheritance) and ends at the global .param values.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, localcontext, Context

from . import numbers as NUM

FUNCTIONS = ("sqrt", "exp", "log", "ln", "log10", "abs", "min", "max", "pow", "pwr", "int", "floor", "ceil", "sin",
             "cos", "tan", "atan", "if", "sgn")
ORDERS = ("global_first", "local_first")
_CTX = Context(prec=50)
_MAX_DEPTH = 64


class ParamError(ValueError):
    """Unresolvable, cyclic or precedence-ambiguous parameter (names the parameter and the statement)."""

    def __init__(self, message: str, name: str | None = None, kind: str = "unresolved"):
        super().__init__(message)
        self.name = name
        self.kind = kind            # 'unresolved' | 'cycle' | 'precedence' | 'syntax' | 'number' | 'math'


@dataclass
class Scope:
    """One evaluation scope: '<top>' or an instance path ('X1/')."""
    path: str = "<top>"
    instance: dict = field(default_factory=dict)      # X-instance overrides (raw), evaluated in `parent`
    local: dict = field(default_factory=dict)         # subckt-local .param (raw); at <top>: the global .param
    defaults: dict = field(default_factory=dict)      # .subckt line defaults (raw)
    parent: "Scope | None" = None
    cell: str | None = None                           # subckt name of this instance level

    def __post_init__(self):
        self.instance = {k.lower(): v for k, v in self.instance.items()}
        self.local = {k.lower(): v for k, v in self.local.items()}
        self.defaults = {k.lower(): v for k, v in self.defaults.items()}

    def top(self) -> "Scope":
        s = self
        while s.parent is not None:
            s = s.parent
        return s


def num_dialect(dialect: str | None) -> str:
    """The spice.numbers dialect of a front-end dialect ('spectre_inst' reads numbers like Spectre; 'auto' = spice)."""
    if dialect in (None, "auto"):
        return "spice"
    if dialect == "spectre_inst":
        return "spectre"
    return dialect if dialect in NUM.DIALECTS else "spice"


def precedence(dialect: str, options: dict | None = None):
    """'global_first' or 'local_first' for a dialect and its applied options (parhier); None when undecided
    (generic 'spice': the deck must state a dialect or an `.option parhier=` when the two orders disagree)."""
    opts = {str(k).lower(): str(v).lower() for k, v in (options or {}).items()}
    ph = opts.get("parhier")
    if ph in ("local",):
        return "local_first"
    if ph in ("global",):
        return "global_first"
    d = dialect or "spice"
    if d == "hspice":
        return "global_first"                      # HSPICE default PARHIER=GLOBAL
    if d in ("ngspice", "spectre", "spectre_inst", "ltspice"):
        return "local_first"
    return None


# ---------------------------------------------------------------------------------------------------- expressions
_TOK_RE = re.compile(r"""
    (?P<ws>\s+)
  | (?P<num>(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?[A-Za-z%]*)
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>\*\*|==|!=|<=|>=|&&|\|\||[-+*/^%(),?:<>!])
""", re.X)


def strip_delims(text: str) -> str:
    """Remove enclosing {...}, '...' or "..." (repeatedly) and surrounding whitespace."""
    t = (text or "").strip()
    while len(t) >= 2 and ((t[0] == "{" and t[-1] == "}") or (t[0] == t[-1] and t[0] in "'\"")):
        inner = t[1:-1].strip()
        if t[0] == "{" and _unbalanced(inner):
            break
        t = inner
    return t


def _unbalanced(s: str) -> bool:
    d = 0
    for ch in s:
        if ch in "{(":
            d += 1
        elif ch in "})":
            d -= 1
            if d < 0:
                return True
    return d != 0


def _lex_expr(text: str, ndialect: str):
    out = []
    i = 0
    while i < len(text):
        m = _TOK_RE.match(text, i)
        if not m:
            raise ParamError(f"unsupported character {text[i]!r} in expression {text!r}", kind="syntax")
        i = m.end()
        kind = m.lastgroup
        if kind == "ws":
            continue
        tok = m.group(kind)
        if kind == "num":
            st, val, why = NUM.classify(tok, ndialect)
            if st != "num":
                raise ParamError(f"ambiguous number {tok!r} in expression {text!r}: {why or 'not a number'}",
                                 kind="number")
            out.append(("num", val))
        elif kind == "name":
            out.append(("name", tok.lower()))
        else:
            out.append(("op", tok))
    out.append(("end", None))
    return out


def _b(x: bool) -> Decimal:
    return Decimal(1) if x else Decimal(0)


def _f2d(x: float) -> Decimal:
    if math.isnan(x) or math.isinf(x):
        raise ParamError("non-finite result", kind="math")
    return Decimal(repr(x))


def _pow(a: Decimal, b: Decimal) -> Decimal:
    with localcontext(_CTX):
        try:
            if b == b.to_integral_value() and abs(b) <= 1000:
                return a ** int(b)
            return a ** b
        except (InvalidOperation, ZeroDivisionError) as e:
            raise ParamError(f"invalid power {a}^{b}", kind="math") from e


def _call(fn: str, args: list) -> Decimal:
    def need(n):
        if len(args) != n:
            raise ParamError(f"{fn}() takes {n} argument(s), got {len(args)}", kind="syntax")
    with localcontext(_CTX):
        try:
            if fn == "sqrt":
                need(1)
                return args[0].sqrt()
            if fn == "exp":
                need(1)
                return args[0].exp()
            if fn in ("log", "ln"):
                need(1)
                return args[0].ln()
            if fn == "log10":
                need(1)
                return args[0].log10()
            if fn == "abs":
                need(1)
                return abs(args[0])
            if fn == "sgn":
                need(1)
                return Decimal(0) if args[0].is_zero() else Decimal(-1 if args[0] < 0 else 1)
            if fn == "min":
                if not args:
                    raise ParamError("min() needs arguments", kind="syntax")
                return min(args)
            if fn == "max":
                if not args:
                    raise ParamError("max() needs arguments", kind="syntax")
                return max(args)
            if fn == "pow":
                need(2)
                return _pow(args[0], args[1])
            if fn == "pwr":
                need(2)
                v = _pow(abs(args[0]), args[1])
                return -v if args[0] < 0 else v
            if fn == "int":
                need(1)
                return args[0].to_integral_value(rounding="ROUND_DOWN")
            if fn == "floor":
                need(1)
                return args[0].to_integral_value(rounding="ROUND_FLOOR")
            if fn == "ceil":
                need(1)
                return args[0].to_integral_value(rounding="ROUND_CEILING")
            if fn in ("sin", "cos", "tan", "atan"):
                need(1)
                return _f2d(getattr(math, fn)(float(args[0])))
            if fn == "if":
                need(3)
                return args[1] if not args[0].is_zero() else args[2]
        except (InvalidOperation, ZeroDivisionError, ValueError, OverflowError) as e:
            if isinstance(e, ParamError):
                raise
            raise ParamError(f"{fn}({', '.join(str(a) for a in args)}) is undefined", kind="math") from e
    raise ParamError(f"unsupported function {fn}()", kind="syntax")


class _Parser:
    def __init__(self, toks, lookup, text):
        self.t = toks
        self.i = 0
        self.lookup = lookup
        self.text = text

    def peek(self):
        return self.t[self.i]

    def take(self, op=None):
        tok = self.t[self.i]
        if op is not None and tok != ("op", op):
            raise ParamError(f"expected {op!r} in expression {self.text!r}", kind="syntax")
        self.i += 1
        return tok

    def parse(self):
        v = self.ternary()
        if self.peek()[0] != "end":
            raise ParamError(f"unexpected {self.peek()[1]!r} in expression {self.text!r}", kind="syntax")
        return v

    def ternary(self):
        c = self.oror()
        if self.peek() == ("op", "?"):
            self.take()
            a = self.ternary()
            self.take(":")
            b = self.ternary()
            return a if not c.is_zero() else b
        return c

    def oror(self):
        v = self.andand()
        while self.peek() == ("op", "||"):
            self.take()
            w = self.andand()
            v = _b(not v.is_zero() or not w.is_zero())
        return v

    def andand(self):
        v = self.equality()
        while self.peek() == ("op", "&&"):
            self.take()
            w = self.equality()
            v = _b(not v.is_zero() and not w.is_zero())
        return v

    def equality(self):
        v = self.compare()
        while self.peek() in (("op", "=="), ("op", "!=")):
            op = self.take()[1]
            w = self.compare()
            v = _b(v == w) if op == "==" else _b(v != w)
        return v

    def compare(self):
        v = self.additive()
        while self.peek() in (("op", "<"), ("op", ">"), ("op", "<="), ("op", ">=")):
            op = self.take()[1]
            w = self.additive()
            v = _b({"<": v < w, ">": v > w, "<=": v <= w, ">=": v >= w}[op])
        return v

    def additive(self):
        v = self.multiplicative()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            w = self.multiplicative()
            with localcontext(_CTX):
                v = v + w if op == "+" else v - w
        return v

    def multiplicative(self):
        v = self.unary()
        while self.peek() in (("op", "*"), ("op", "/"), ("op", "%")):
            op = self.take()[1]
            w = self.unary()
            with localcontext(_CTX):
                try:
                    if op == "*":
                        v = v * w
                    elif op == "/":
                        v = v / w
                    else:
                        v = v % w
                except (InvalidOperation, ZeroDivisionError) as e:
                    raise ParamError(f"division by zero in {self.text!r}", kind="math") from e
        return v

    def unary(self):
        if self.peek() == ("op", "-"):
            self.take()
            return -self.unary()
        if self.peek() == ("op", "+"):
            self.take()
            return self.unary()
        if self.peek() == ("op", "!"):
            self.take()
            return _b(self.unary().is_zero())
        return self.power()

    def power(self):
        base = self.primary()
        if self.peek() in (("op", "**"), ("op", "^")):
            self.take()
            exp = self.unary()                    # right associative; -2 allowed as exponent
            return _pow(base, exp)
        return base

    def primary(self):
        kind, val = self.peek()
        if kind == "num":
            self.take()
            return val
        if kind == "name":
            self.take()
            if self.peek() == ("op", "("):
                self.take()
                args = []
                if self.peek() != ("op", ")"):
                    args.append(self.ternary())
                    while self.peek() == ("op", ","):
                        self.take()
                        args.append(self.ternary())
                self.take(")")
                if val not in FUNCTIONS:
                    raise ParamError(f"unsupported function {val}() in {self.text!r}", name=val, kind="syntax")
                return _call(val, args)
            return self.lookup(val)
        if (kind, val) == ("op", "("):
            self.take()
            v = self.ternary()
            self.take(")")
            return v
        raise ParamError(f"unexpected {val!r} in expression {self.text!r}", kind="syntax")


def eval_text(text: str, lookup, dialect: str = "spice") -> Decimal:
    """Value of one expression text with name lookup `lookup(name) -> Decimal` (raises ParamError)."""
    src = strip_delims(text)
    if not src:
        raise ParamError("empty expression", kind="syntax")
    nd = num_dialect(dialect)
    toks = _lex_expr(src, nd)
    v = _Parser(toks, lookup, src).parse()
    with localcontext(_CTX):
        return +v


def safe_eval(expr: str, env: dict, dialect: str = "spice"):
    """Evaluate a parameter expression with the whitelisted evaluator; returns a Decimal or raises ParamError.
    `env` maps names (case-insensitive) to Decimal, Canon (its value) or raw text (evaluated recursively in `env`)."""
    envl = {str(k).lower(): v for k, v in (env or {}).items()}
    cache: dict = {}
    active: list = []

    def lookup(name):
        if name in cache:
            return cache[name]
        if name not in envl:
            raise ParamError(f"unknown parameter {name!r}", name=name)
        v = envl[name]
        if isinstance(v, Decimal):
            out = v
        elif hasattr(v, "value") and hasattr(v, "text"):          # semantics.Canon
            if v.value is not None:
                out = v.value
            else:
                out = _rec(name, v.text)
        elif isinstance(v, (int, float)):
            out = Decimal(str(v))
        else:
            out = _rec(name, str(v))
        cache[name] = out
        return out

    def _rec(name, text):
        if name in active or len(active) > _MAX_DEPTH:
            raise ParamError(f"cyclic parameter definition {' -> '.join(active + [name])}", name=name, kind="cycle")
        active.append(name)
        try:
            return eval_text(text, lookup, dialect)
        finally:
            active.pop()

    return eval_text(expr, lookup, dialect)


# ---------------------------------------------------------------------------------------------------- scopes
def resolve(name: str, scope: Scope, globals_: dict, order: str):
    """Look `name` up through the scope chain in the given order; returns (raw_text, scope_where_it_is_evaluated)
    or None when no scope defines it. Instance texts are evaluated in the parent scope."""
    n = name.lower()
    g = {k.lower(): v for k, v in (globals_ or {}).items()}
    s = scope
    while s is not None:
        if s.parent is None:                      # top: the global .param
            if n in s.local:
                return s.local[n], s
            if n in g:
                return g[n], s
            return None
        if n in s.instance:
            return s.instance[n], s.parent
        if order == "global_first" and n in g:
            return g[n], s.top()
        if n in s.local:
            return s.local[n], s
        if n in s.defaults:
            return s.defaults[n], s
        s = s.parent
    return None


class _ScopedEval:
    """Memoized evaluation of names and texts in a scope chain under one lookup order."""

    def __init__(self, globals_: dict, order: str, dialect: str):
        self.g = {k.lower(): v for k, v in (globals_ or {}).items()}
        self.order = order
        self.dialect = dialect
        self.memo = {}
        self.active = []

    def name_value(self, name: str, scope: Scope) -> Decimal:
        r = resolve(name, scope, self.g, self.order)
        if r is None:
            raise ParamError(f"unknown parameter {name!r} in scope {scope.path}", name=name)
        text, where = r
        # The binding being requested and the scope where its expression is evaluated are different for instance
        # overrides. X1 ... p=p reads the parent's p; it is not the child's p referring to itself.
        key = (id(scope), name.lower())
        if key in self.memo:
            return self.memo[key]
        if key in self.active or len(self.active) > _MAX_DEPTH:
            raise ParamError(f"cyclic parameter definition of {name!r}", name=name, kind="cycle")
        self.active.append(key)
        try:
            if hasattr(text, "value") and hasattr(text, "text") and text.value is not None:
                v = text.value
            else:
                raw = text.text if hasattr(text, "text") else str(text)
                v = eval_text(raw, lambda n, w=where: self.name_value(n, w), self.dialect)
        finally:
            self.active.pop()
        self.memo[key] = v
        return v

    def text_value(self, text: str, scope: Scope) -> Decimal:
        return eval_text(text, lambda n: self.name_value(n, scope), self.dialect)


def names_in(text: str) -> list:
    """Parameter names referenced by an expression text (function names excluded), lower case, in order."""
    src = strip_delims(text)
    out = []
    for m in re.finditer(r"(?<![\w.])([A-Za-z_][A-Za-z0-9_]*)\s*(\()?", src):
        if m.group(2) and m.group(1).lower() in FUNCTIONS:
            continue
        if re.match(r"\d", src[max(0, m.start() - 1):m.start()] or "x"):
            continue
        n = m.group(1).lower()
        if n not in out:
            out.append(n)
    return out


def evaluate_both(text: str, scope: Scope, globals_: dict, dialect: str = "spice", options: dict | None = None):
    """(value | None, order_used, detail) of one parameter text in a scope. Raises ParamError(kind='precedence') when
    the two orders give different values and neither the dialect nor `.option parhier` decides."""
    decided = precedence(dialect, options)
    vals = {}
    errs = {}
    for order in ORDERS:
        try:
            vals[order] = _ScopedEval(globals_, order, dialect).text_value(text, scope)
        except ParamError as e:
            vals[order] = None
            errs[order] = e
    if decided is not None:
        v = vals[decided]
        if v is None:
            raise errs[decided]
        return v, decided, ""
    a, b = vals["global_first"], vals["local_first"]
    if a is None and b is None:
        raise errs.get("local_first") or errs.get("global_first")
    if a is not None and b is not None and a == b:
        return a, None, ""
    names = [n for n in names_in(text)]
    hit = None
    for n in names:
        ra = resolve(n, scope, globals_, "global_first")
        rb = resolve(n, scope, globals_, "local_first")
        if (ra is None) != (rb is None) or (ra and rb and (ra[1] is not rb[1] or str(ra[0]) != str(rb[0]))):
            hit = n
            break
    hit = hit or (names[0] if names else text)
    fa = NUM.format_eng(a) if a is not None else "unresolved"
    fb = NUM.format_eng(b) if b is not None else "unresolved"
    raise ParamError(f"parameter {hit} in {text!r} (scope {scope.path}) is {fa} under global-first precedence "
                     f"(HSPICE PARHIER=GLOBAL) but {fb} under local-first precedence (parhier=local, ngspice, "
                     f"Spectre); the dialect does not decide: give dialect= or .option parhier=", name=hit,
                     kind="precedence")


def evaluate_param(text: str, scope: Scope, globals_: dict, dialect: str = "spice", options: dict | None = None):
    """Canonical value (semantics.Canon) of one parameter text in a scope, computing both orders (I7 §4.2).
    Plain numbers give Canon('num'); expressions and parameter references Canon('expr') with the evaluated value.
    Raises ParamError when the text cannot be evaluated or the precedence is ambiguous."""
    from ..semantics import Canon
    nd = num_dialect(dialect)
    t = (text or "").strip()
    st, val, why = NUM.classify(t, nd)
    if st == "num":
        return Canon("num", t, val, scope.path, nd)
    if st == "ambiguous":
        raise ParamError(f"ambiguous number {t!r}: {why}", kind="number")
    v, _order, _ = evaluate_both(t, scope, globals_, dialect, options)
    return Canon("expr", t, v, scope.path, nd)


def qualify_collisions(params_by_scope: dict) -> dict:
    """Rename colliding scoped .param names to '<name>__<scope>'; returns {(scope, name): qualified_name}.
    `params_by_scope` = {scope: {name: text}} with scope '<top>' for the global .param. Global names stay plain;
    a name defined in two or more scopes is qualified in every non-top scope. Raises ValueError if a qualified name
    collides with an existing one."""
    seen: dict = {}
    for scope, ps in params_by_scope.items():
        for n in ps:
            seen.setdefault(n.lower(), []).append(scope)
    out = {}
    taken = set()
    for scope, ps in params_by_scope.items():
        for n in ps:
            if scope == "<top>" or len(seen[n.lower()]) == 1:
                q = n
            else:
                q = f"{n}__{scope}"
            if q.lower() in taken:
                raise ValueError(f"qualified parameter name {q!r} collides")
            taken.add(q.lower())
            out[(scope, n)] = q
    return out


__all__ = ["FUNCTIONS", "ORDERS", "ParamError", "Scope", "precedence", "safe_eval", "resolve", "evaluate_param",
           "evaluate_both", "qualify_collisions", "eval_text", "strip_delims", "names_in", "num_dialect"]
