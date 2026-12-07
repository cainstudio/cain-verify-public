"""AST allowlist for program source, plus a safe compiler to the typed AST.

Nothing here calls ``eval``/``exec``. A source program is parsed with :mod:`ast`,
every node is checked against a small allowlist, and only a literal
``program(...)`` call composed of declared operators is converted into a
:class:`cain.ksr48.dsl.Program`. Anything else is rejected before execution.

This is the guard for a future model-backed synthesizer: it may emit source, but
the source can express only bounded, declared mechanism compositions.
"""
from __future__ import annotations

import ast

from .dsl import Program, ProgramError, Step, validate

ALLOWED_CALLS = {"program", "mine", "mine_again", "pairs", "ir", "trim", "repeat_mine"}
ALLOWED_NODES = (
    ast.Module, ast.Expr, ast.Call, ast.Name, ast.Load, ast.Constant,
    ast.keyword, ast.Tuple, ast.List,
)


class UnsafeProgram(ValueError):
    pass


def check_source(src: str) -> ast.Expression:
    """Parse and reject anything outside the allowlist."""
    try:
        tree = ast.parse(src, mode="exec")
    except SyntaxError as e:
        raise UnsafeProgram(f"syntax error: {e}")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise UnsafeProgram(f"node {type(node).__name__} not allowed")
        if isinstance(node, ast.Name):
            if node.id.startswith("__") or node.id not in ALLOWED_CALLS:
                raise UnsafeProgram(f"name {node.id!r} not allowed")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in ALLOWED_CALLS:
                raise UnsafeProgram("only direct calls to declared operators")
            if any(isinstance(a, ast.Starred) for a in node.args):
                raise UnsafeProgram("star args not allowed")
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.Expr):
        raise UnsafeProgram("source must be exactly one expression")
    expr = tree.body[0].value
    if not isinstance(expr, ast.Call) or getattr(expr.func, "id", None) != "program":
        raise UnsafeProgram("source must be a single program(...) call")
    return expr


def _literal(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float, bool)):
        return node.value
    raise UnsafeProgram("arguments must be numeric/boolean literals")


def compile_source(src: str) -> Program:
    """Compile a restricted ``program(op(...), ...)`` expression to a Program."""
    expr = check_source(src)
    steps = []
    for arg in expr.args:
        if not isinstance(arg, ast.Call) or not isinstance(arg.func, ast.Name):
            raise UnsafeProgram("every program argument must be an operator call")
        op = arg.func.id
        if op == "program":
            raise UnsafeProgram("nested program() not allowed")
        flags = tuple(sorted((kw.arg, bool(_literal(kw.value)))
                             for kw in arg.keywords if kw.arg))
        for kw in arg.keywords:
            if kw.arg is None:
                raise UnsafeProgram("**kwargs not allowed")
            if kw.arg != "verify":
                raise UnsafeProgram(f"unknown keyword {kw.arg!r}")
        steps.append(Step(op, tuple(_literal(a) for a in arg.args), flags))
    try:
        return validate(Program(tuple(steps)))
    except ProgramError as e:
        raise UnsafeProgram(str(e))
