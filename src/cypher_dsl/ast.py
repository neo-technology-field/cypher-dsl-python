"""The syntax-node base and its children contract.

A node with children overrides ``children`` and returns them in the order it writes them.
A leaf inherits the empty tuple. Every node and the fluent builder are immutable after
construction.
"""

from __future__ import annotations


class Immutable:
    """Base for a value that is fixed after construction.

    A field can be assigned once, by the constructor, and cannot be reassigned or deleted
    afterwards.
    """

    __slots__ = ()

    def __setattr__(self, name: str, value: object) -> None:
        """Allow the constructor to set each field once, then refuse every assignment."""
        if hasattr(self, name):
            raise AttributeError(f"{type(self).__name__}.{name} is read-only after construction.")
        object.__setattr__(self, name, value)

    def __delattr__(self, name: str) -> None:
        """Refuse deletion, so the value stays complete for its lifetime."""
        raise AttributeError(f"{type(self).__name__}.{name} cannot be deleted.")


class AstNode(Immutable):
    """Base for a syntax node.

    A node that holds other nodes states them in ``children`` itself, so the property
    cannot fall out of step with a field it does not know about.
    """

    __slots__ = ()

    def __repr__(self) -> str:
        """Return the class name; a node with fields overrides this to include them."""
        return f"{type(self).__name__}()"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return this node's syntax children, in the order it writes them."""
        return ()


__all__ = ["AstNode"]
