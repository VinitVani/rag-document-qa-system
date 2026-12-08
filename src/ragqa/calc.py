"""Let the model write calculations; compute them in code.

Language models are unreliable at arithmetic on large numbers: in one observed answer,
₹134,255 million / 227,181 employees came out as ₹59.1 lakh instead of ₹5.9 lakh. So the
prompt asks the model to write each calculation as {{calc: 134255 * 1000000 / 227181}}
in base units, and `fill` replaces it with the computed value. Only numbers, + - * /,
parentheses and unary minus are evaluated (by walking the AST, never eval), so a
malformed or hostile expression is left visibly unevaluated instead of being run.
"""

from __future__ import annotations

import ast
import operator
import re

_CALC = re.compile(r"\{\{\s*calc\s*:\s*(.*?)\s*\}\}", re.I | re.S)
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def evaluate(expression: str) -> float:
    """Value of an arithmetic expression; ValueError for anything else."""
    cleaned = expression.replace(",", "").replace("×", "*").replace("÷", "/")
    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"not arithmetic: {expression!r}") from e

    def walk(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        raise ValueError(f"not arithmetic: {expression!r}")

    try:
        return walk(tree)
    except ZeroDivisionError as e:
        raise ValueError(f"division by zero: {expression!r}") from e


def format_number(value: float) -> str:
    if abs(value) >= 1000:
        return f"{value:,.0f}"
    if abs(value) >= 10:
        return f"{value:,.1f}"
    return f"{value:,.2f}".rstrip("0").rstrip(".") if value != int(value) else f"{value:.0f}"


def fill(text: str) -> tuple[str, int]:
    """Replace every {{calc: ...}} with its value; returns (text, number evaluated)."""
    count = 0

    def sub(m: re.Match) -> str:
        nonlocal count
        try:
            value = evaluate(m.group(1))
        except ValueError:
            return f"[could not compute: {m.group(1)}]"
        count += 1
        return format_number(value)

    return _CALC.sub(sub, text), count
