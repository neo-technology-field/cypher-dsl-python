"""
Static type-check fixture asserting that `NamedExpression` is a nominal contract. A class joins it by
inheriting, not by matching its members. `pytest` does not collect this module and nothing imports it at
run time.

`mypy` checks the file in strict mode and every annotation below is a claim it has to hold. The contract is
stated twice: one class inherits and is accepted, one offers the same members without inheriting and must be
rejected. The pattern nodes show that the node builders join it through inheritance.

`warn_unused_ignores = true` turns the `type: ignore[assignment]` comment into part of the check. Turning the
contract into a `typing.Protocol` would make the undeclared assignment legal, the ignore would become unused,
and `make typing` would fail.
"""

from cypher_dsl import Expression, NamedExpression, name, node


class UndeclaredNamedExpression:
    """Match the conversion signature without inheriting from `NamedExpression`."""

    def as_expression(self) -> Expression:
        """Return a variable expression."""
        return name("p")


named_node: NamedExpression = node("Person", name="p")
named_relationship: NamedExpression = node("Person", name="p").relationship_to(
    node("Movie", name="m"), "ACTED_IN", name="r"
)
# Rejected: the seam is nominal, the signature alone does not qualify.
undeclared_expression: NamedExpression = UndeclaredNamedExpression()  # type: ignore[assignment]
