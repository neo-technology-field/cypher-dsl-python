"""
Static type-check fixture for the opt-in model.

`pytest` does not collect this module and nothing imports it at run time. `mypy` checks it
in strict mode: the `assert_type` calls prove the concrete node and relationship types, and
the two ignored expressions prove that a misspelt attribute and a wrong link target are
rejected. `warn_unused_ignores` turns either ignore into part of the check.
"""

from datetime import date
from typing import assert_type

from cypher_dsl import LabelExpression, Property, match
from cypher_dsl.model import NodeType, RelationshipType, field, rel


class ActedIn(RelationshipType, type="ACTED_IN"):
    roles = field(list[str])


class Movie(NodeType, label="Movie"):
    title = field(str)
    released = field(date)


class Person(NodeType, label="Person"):
    name = field(str)
    acted_in = rel(ActedIn, Movie)


p, m = Person.named("p"), Movie.named("m")
assert_type(m, Movie)
assert_type(m.title, Property)
assert_type(m.released, Property)
assert_type(Movie.label, LabelExpression)
assert_type(ActedIn.type, LabelExpression)
assert_type(m.with_labels("Featured"), Movie)
assert_type(m.with_labels("Featured").title, Property)
r = p.acted_in.to(m, name="r")
assert_type(r, ActedIn)
assert_type(r.roles, Property)
_ = match(r).returning(m.title, r.roles)

_ = m.titel  # type: ignore[attr-defined]
p.acted_in.to(p)  # type: ignore[arg-type]
