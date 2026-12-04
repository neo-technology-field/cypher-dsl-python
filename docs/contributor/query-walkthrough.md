# Follow one statement from Python calls to Cypher text

This page follows one query through the package, call by call, naming the modules and
functions that run and the values they produce. It is a trace, not a specification.
[Architecture](architecture.md) states the rules that hold for every construct. This page
shows what those rules look like for one statement.

Nothing here contacts a server. Every value is a Python object, and the last stage returns
text plus parameters.

## The statement

```python
from cypher_dsl import Configuration, Renderer, match, node, param

actor = node("Actor", name="a")
movie = node("Movie", name="m")
acted = actor.relationship_to(movie, "ACTED_IN", name="acted")

statement = (
    match(acted)
    .where((actor["name"] == param("actor_name", "Emil Eifren")) & (movie["released"] >= 2000))
    .returning(movie["title"].alias("movie"), acted["roles"])
    .build()
)

rendered = Renderer.get(Configuration(server_version="5.26")).render(statement)
```

The filter carries both value kinds on purpose:

- `param("actor_name", "Emil Eifren")` is a parameter occurrence with a bound value. It
  writes a placeholder and its value travels beside the text.
- `2000` is a literal. `Expression.__ge__` coerces the Python value into a `Literal`, and a
  literal is written into the query text.

Rendering produces:

```cypher
MATCH (a:Actor)-[acted:ACTED_IN]->(m:Movie) WHERE a.`name` = $actor_name AND m.released >= 2000 RETURN m.title AS movie, acted.`roles`
```

```text
parameters            {'actor_name': 'Emil Eifren'}
unbound_parameters    frozenset()
```

`name` and `roles` are backticked because `literals.py` lists them as reserved words.
`title` and `released` are not reserved, so they stay plain.

## The objects that carry a statement

| Object | Module | Holds |
| --- | --- | --- |
| `Builder` | `builder.py` | the fluent construction facade; not a syntax node |
| `QueryDraft` | `builder.py` | an unbuilt clause tuple that a `CALL` body or `UNION` branch holds |
| `Statement` | `statement.py` | the finalised clauses, the requirements and a binding snapshot |
| `Scope` | `scope.py` | the names and bindings visible at one position |
| `WalkState` | `parameters.py` | the parameter collector and the requirements of one walk |
| `CypherWriter` | `fragment.py` | the fragments one node accumulates, and the shared `WalkState` |
| `Configuration`, `Rendered` | `statement.py` | the render options, and the result |
| `Renderer` | `renderer.py` | the facade that applies a configuration to a statement |

Every concrete syntax node is an immutable class with `__slots__`. The scope and the writer
are per-walk values, so one `Statement` can be rendered by several configurations.

## Step 1: construction

A statement factory such as `match` or `returning` returns a `Builder`, and each builder
method returns a new one. A pattern factory such as `node` returns a syntax node, which a
builder method takes as an argument. A body attached to `CALL` or `UNION` is held as a
`QueryDraft`, not as the builder. The call tree for this statement:

```text
node("Actor", name="a")
└── patterns/nodes.py: node()
    └── NodePattern(LabelName(SymbolicName("Actor")), SymbolicName("a"))

node("Movie", name="m")
└── patterns/nodes.py: node()
    └── NodePattern(LabelName(SymbolicName("Movie")), SymbolicName("m"))

actor.relationship_to(movie, "ACTED_IN", name="acted")
└── NodePattern.relationship_to()
    └── patterns/relationships.py: relationship_pattern(...)
        └── RelationshipPattern(
              relationships=(
                Relationship(left=actor, right=movie, direction=OUTGOING,
                             type_expression=LabelName("ACTED_IN"),
                             variable=SymbolicName("acted")),
              ),
            )
```

`MATCH` accepts the `RelationshipPattern`, not the `Relationship`. A pattern needs both
ends, so the chain is the grammar element. `RelationshipPattern._validate` rejects a chain
whose adjacent relationships do not meet at the same node object.

```text
match(acted)
└── clauses/match.py: match()  ->  Builder().match(acted)
    └── Builder._with_pattern_clause((acted,), optional=False)
        └── MatchClause(GraphPattern((acted,)), optional=False, where=None, search=None)
```

The filter builds two expression trees and a conjunction:

```text
actor["name"]
└── NodePattern.__getitem__ -> as_expression() -> Variable("a")
    └── Expression.__getitem__ -> Property(Variable("a"), "name")

actor["name"] == param(...)
└── Expression.__eq__ -> comparison_operation("=", left, Parameter)
    └── Comparison(operator="=", left=Property, right=Parameter)

movie["released"] >= 2000
└── Expression.__ge__ -> comparison_operation(">=", left, 2000)
    └── coerce_expression(2000) -> Literal(2000)
    └── Comparison(operator=">=", left=Property, right=Literal)

left & right
└── Expression.__and__ -> boolean_operation("AND", left, right)
    └── BooleanOperation(operator="AND", left=Comparison, right=Comparison)
```

Three details in that block:

- `actor["name"]` does not carry the pattern into the expression. `as_expression()`
  returns the pattern's variable, so the labels and the property map stay in the pattern.
- `Expression.__eq__` and its siblings return a `Condition`, not `bool`.
  `Expression.__bool__` raises, so a chained Python comparison fails loudly instead of
  discarding half a predicate.
- `&`, `|` and `^` build `BooleanOperation`, and `~` builds a negation. Python's `and`, `or`
  and `not` cannot be overloaded, which is why the operators are the bitwise ones.

```text
.where(condition)
└── Builder.where()
    ├── owner = the final clause, here MatchClause
    ├── owner.with_where(condition) -> MatchClause(..., where=Where(combined))
    └── Builder((updated,))
```

`WHERE` is not a clause of its own. It belongs to the clause it follows, so a filter after
`OPTIONAL MATCH` stays on the optional match, and a second filter on the same clause joins
with `AND` rather than producing a second `WHERE`.

```text
.returning(movie["title"].alias("movie"), acted["roles"])
├── movie["title"] -> Property(Variable("m"), "title")
│   └── .alias("movie") -> AliasedExpression(Property, SymbolicName("movie"))
├── acted["roles"]
│   └── RelationshipPattern.__getitem__ -> as_expression() -> Variable("acted")
│       └── Property(Variable("acted"), "roles")
└── Builder.returning()
    ├── _coerce_projection: a string becomes a Variable, an Expression passes through,
    │                       a NamedExpression becomes its variable, anything else is a literal
    └── ReturnClause(expressions=(AliasedExpression, Property))
```

A bare string in a projection is a variable name. Everywhere else, a string is a literal.
That asymmetry is deliberate: a projection item names a column, while a comparison operand
is data.

## Step 2: the build walk

`build()` calls `Statement(clauses)`. The constructor checks that the tuple is
non-empty, that every entry is a `Clause`, that no `RETURN` appears before the last
position, and that the last clause finalises a statement. Then it creates one `WalkState` and
one `CypherWriter`:

```python
state = WalkState()
writer = CypherWriter(state)
self.build_cypher(Scope.root(), writer)
self._requirements = tuple(state.requirements)
self._bindings = state.parameters.snapshot()
```

`build_cypher` calls `write_clauses` (`clauses/walk.py`). That function walks the clause
tuple, writes one `Line` between clauses, wraps the body in a `Group`, and returns the last
scope:

```text
start                 Scope()                all fields at their defaults
after MatchClause     names=('a', 'm', 'acted')
after ReturnClause    names=('movie',)
```

The names the walk leaves, abbreviated from the printed scope:

```python
scope = Scope.root()
for clause in statement.clauses:
    inner = writer.child()
    scope = clause.build_cypher(scope, inner)
    print(type(clause).__name__, scope, inner.finish().render())
```

`MatchClause.build_cypher` writes the keyword, delegates the pattern to
`GraphPattern.build_cypher`, then appends a `SEARCH` when one is attached and the filter as
`Indented(concat(Line(), ...))`. `GraphPattern` collects the pattern's names first and
declares them before writing, so a node may read a name its own pattern introduces. Here it
declares `a`, `m` and `acted`.

The fragment each clause produced:

```text
MatchClause   MATCH (a:Actor)-[acted:ACTED_IN]->(m:Movie)
              WHERE a.`name` = $actor_name AND m.released >= 2000
ReturnClause  RETURN m.title AS movie, acted.`roles`
```

The `WHERE` sits on the same fragment as the `MATCH` because the clause owns it. Its `Line`
is inside an `Indented`, which is why pretty output puts it two columns in.

`ProjectionClause.build_cypher`, which `ReturnClause` inherits, calls `_emit` and then
returns `scope.closed(self.output_names(), self.output_groups(scope))`. `output_names`
returns the names the items state: `movie` from the alias, and nothing from
`acted["roles"]`, because a bare property states no column name. `groups` is empty because
no quantified pattern bound a list. The walk therefore ends with `names=('movie',)`.

The walk is the only pass over the tree at build time. `Renderer.render` calls the same
method again to build the layout, so no fragment is kept between the two.

## Step 3: what the statement keeps

After the walk, `Statement` holds two immutable summaries:

```text
requirements ()                            no clause needed a release or language floor
parameters   {'actor_name': 'Emil Eifren'} rebuilt fresh on each access
unbound      frozenset()
```

`WalkState.parameters` is a `ParameterCollector`. `Parameter.build_cypher` records each
occurrence by name and typed binding, and rejects two different bindings for one name with
`ConflictingParameterError`. `snapshot()` freezes the result, and the `parameters` property
thaws a new dictionary from it, so mutating one render's dictionary cannot reach the
statement or a later render.

`WalkState.require` records a `Requirement(capability, minimum_version, language)`. The
comparison and the projection in this statement require nothing, so the tuple is empty and
`Language.AUTO` will add no prefix.

## Step 4: rendering

```text
Renderer.get(Configuration(server_version="5.26"))
└── Renderer(Configuration(...))
    └── Configuration.__post_init__: parse the release, refuse anything below 5.26,
                                     validate the language against that release

Renderer.render(statement)
├── _statement(statement)        a CompiledQuery passes through; a Builder or UnionDraft is built
├── _Target(...)                 the declared release and language
├── target.resolve(requirements) checks every floor and returns the pinned language, or None
├── statement.build_cypher(Scope.root(), writer)   a second walk under the root scope
├── writer.finish().render(pretty=False, always_escape_names=False)
└── Rendered(cypher, statement.parameters, statement.unbound_parameters)
```

`resolve` finds no requirement, so no prefix is added and the body renders alone. A
statement that records `GROUP BY` carries a floor of Neo4j 2026.07 and a `CYPHER 25` pin, so
on that release the same call returns `CYPHER 25` and the text gains that prefix. On 5.26 the
same statement raises `UnsupportedFeatureError` before any text is produced, which is the
floor check rather than a rendering failure.

### The layout

`CypherFragment.render` walks the fragment tree with a stack of `(indent, mode, fragment)`
entries. In compact mode every `Line` becomes a space and every `Break` becomes nothing, so
the statement is one line. In pretty mode the walk starts in break mode and a `Group`
becomes flat only when `_fits` says it and the rest of its line stay within `WIDTH`, which
is 120 columns.

The same statement with `pretty_print=True`:

```cypher
MATCH (a:Actor)-[acted:ACTED_IN]->(m:Movie)
  WHERE a.`name` = $actor_name AND m.released >= 2000
RETURN m.title AS movie, acted.`roles`
```

The `WHERE` line is two columns deep because `Indented` added one level of
`INDENT_WIDTH` (2) to a `Line` that follows the `MATCH`. The `RETURN` starts a new clause
at column 0 because `write_clauses` puts a `Line` between clauses at nesting level 0.

Pretty output is fit-first. A statement that fits within 120 columns on one line stays on
one line even with `pretty_print=True`. A nested body that fits stays inline too, which is
why a short `CALL` body is not always expanded.

### The result

```python
Rendered(
    cypher="MATCH (a:Actor)-[acted:ACTED_IN]->(m:Movie) "
    "WHERE a.`name` = $actor_name AND m.released >= 2000 "
    "RETURN m.title AS movie, acted.`roles`",
    parameters={"actor_name": "Emil Eifren"},
    unbound_parameters=frozenset(),
)
```

## A nested body

A `CALL` body is written by its owner, which supplies the seed scope. The body here reads
the imported `p` without declaring it:

```python
person = node("Person", name="p")
movie = node("Movie", name="m")
body = match(movie).where(movie["title"] == person["favourite"]).returning(movie["title"].alias("title"))
statement = match(person).call(body, imports=("p",)).returning(name("title"))
```

```cypher
MATCH (p:Person) CALL (p) { MATCH (m:Movie) WHERE m.title = p.favourite RETURN m.title AS title } RETURN title
```

`SubqueryCallClause.build_cypher` builds the seed and calls `build_body`:

```text
outer before CALL   names=('p',)
body seed           names=('p',), reserved={'p'}, outer={'p'}, read_only_outer={'p'}
body after MATCH    names=('p', 'm')
body after RETURN   names=('title',)
outer after CALL    names=('p', 'title')
```

The body's `MATCH` declares only `m`. `p` resolves against the seed, which is what lets the
filter read it. The body's `RETURN` leaves exactly the columns it projects, so `('title',)`
joins the outer scope and the import `p` does not. A wildcard adds every name it
projects.

This body reads `p`, which it does not declare, so standalone validation cannot resolve it
and the body is attached as a builder. Calling
`body.build()` on its own reaches `Person.favourite` with no `p` in the root scope and
raises `Name 'p' is not bound at this position.` That is the lexical rule, not a defect:
only the `CALL` knows which names it imports.

A subquery expression body gets the enclosing names through `scope.correlated()` instead
of an import clause. The body is written by the expression node, and the names it binds
stay inside the expression.

## Parameters: bound, unbound and why the text is stable

A parameter is a node in the tree, not a slot in a dictionary:

```text
Parameter(symbol=SymbolicName("actor_name"), binding="Emil Eifren")
```

- `param(name, value)` freezes the value at construction. `param(name)` stores `UNBOUND`.
- The collector records every occurrence during the build.
- A bound occurrence resolves an unbound occurrence of the same name. Two different
  bindings for one name raise `ConflictingParameterError`.
- `parameters` rebuilds a fresh dictionary from the frozen values.
- `unbound_parameters` names what the caller must supply.

Replacing the bound value with an unbound occurrence:

```python
.where((actor["name"] == param("actor_name")) & (movie["released"] >= 2000))
```

renders the same text and moves the name into `unbound_parameters`:

```text
parameters            {}
unbound_parameters    frozenset({'actor_name'})
```

The text is identical across request values, which is what makes it cacheable and loggable.
The value is supplied at execution, for example
`session.run(rendered.cypher, {"actor_name": "Emil Eifren"})`.

A bare Python string is not a parameter. `actor["name"] == "Emil Eifren"` builds a
`Literal` and writes the value into the query text.

## Where each concern lives

| Concern | Module |
| --- | --- |
| Expression construction, operators, precedence | `expressions/base.py`, `expressions/operators.py` |
| Properties and subscripts | `expressions/properties.py` |
| Values, parameters, literals, aliases | `expressions/values.py` |
| Node patterns, labels, chains, quantified patterns | `patterns/` |
| Clauses and the `WHERE` each owns | `clauses/` |
| The clause loop and its layout | `clauses/walk.py` |
| Fluent construction | `builder.py` |
| `Statement`, `Configuration`, `Rendered` | `statement.py` |
| `UnionDraft`, `UnionStatement`, nested bodies | `statements/composition.py` |
| Lexical scope | `scope.py` |
| Fragments, the writer and the layout algorithm | `fragment.py` |
| Requirement checks, language prefix, result | `renderer.py` |
| Parameter collection and frozen values | `parameters.py` |
| Identifier quoting and literal escaping | `literals.py` |

## Reproducing this page

Every scope and fragment above came from a local run without a server:

```python
from cypher_dsl import Configuration, Renderer, match, node, param
from cypher_dsl.clauses.walk import write_clauses
from cypher_dsl.fragment import CypherWriter
from cypher_dsl.parameters import WalkState
from cypher_dsl.scope import Scope

actor = node("Actor", name="a")
movie = node("Movie", name="m")
acted = actor.relationship_to(movie, "ACTED_IN", name="acted")
statement = (
    match(acted)
    .where((actor["name"] == param("actor_name", "Emil Eifren")) & (movie["released"] >= 2000))
    .returning(movie["title"].alias("movie"), acted["roles"])
    .build()
)

state = WalkState()
writer = CypherWriter(state)
scope = Scope.root()
for clause in statement.clauses:
    inner = writer.child()
    scope = clause.build_cypher(scope, inner)
    print(type(clause).__name__, scope, inner.finish().render())

print(Renderer.get(Configuration(server_version="5.26")).render(statement))
print(Renderer.get(Configuration(server_version="5.26", pretty_print=True)).render(statement))
print(Renderer.get(Configuration(server_version="5.26")).render(statement))
```
