"""
Static type-check fixture asserting that a renderer's input is tied to query syntax, not to any object.
`pytest` does not collect this module and nothing imports it at run time.

`Renderer.render` takes the `RenderInput` union of a builder, a compiled query and a union draft, and returns
`Rendered`. A compiled `Statement` is accepted and its text is a `str`. An arbitrary object is rejected with
`[arg-type]`, because the union is closed.

`warn_unused_ignores = true` turns the `type: ignore[arg-type]` comment into part of the check. Widening
`RenderInput` to `object` would make the rejection legal, the ignore would become unused, and `make typing`
would fail.
"""

from typing import assert_type

from cypher_dsl import Configuration, Rendered, Renderer, match, name, node

person = node("Person", name="p")
statement = match(person).returning(name("p")).build()
renderer = Renderer.get(Configuration(server_version="5.26"))

assert_type(renderer.render(statement), Rendered)


def render_an_arbitrary_object(renderer: Renderer) -> Rendered:
    """Rejected statically: only query syntax can be rendered."""
    return renderer.render(object())  # type: ignore[arg-type]
