"""The one walk that writes a pattern and binds the names it declares."""

from __future__ import annotations

from cypher_dsl.fragment import CypherWriter
from cypher_dsl.patterns.nodes import PatternElement
from cypher_dsl.scope import Scope


def write_pattern(pattern: PatternElement, scope: Scope, writer: CypherWriter) -> Scope:
    """Write one pattern, binding the names it declares; the writer advances the reference context."""
    bound = frozenset(scope.visible())
    names = pattern.declared_names()
    for name in names:
        if name in bound:
            writer.read(scope, name)
    declared = tuple(name for name in names if name not in bound)
    pattern_scope = scope.declare(declared) if declared else scope
    pattern.build_cypher(pattern_scope, writer)
    return pattern_scope


__all__ = ["write_pattern"]
