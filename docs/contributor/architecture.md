# Architecture

The package turns a statement into Cypher text with one build method per node. Each clause
receives the scope in front of it, writes itself through a `CypherWriter`, and returns the
scope the next clause reads. The same contract is called twice: once at `build()`, to
validate names and collect the requirements and parameters, and once per render, to build
the layout.

[Query walkthrough](query-walkthrough.md) follows one statement through every stage with
worked values, scopes and fragments.

## The main objects

| Object | Module | Holds |
| --- | --- | --- |
| `Builder` (`StatementBuilder`) | `builder.py` | the fluent construction facade; not a syntax node |
| `QueryDraft` | `builder.py` | an unbuilt clause tuple that a `CALL` body or `UNION` branch holds |
| `Statement` | `statement.py` | a finalised clause tuple, its requirements and a binding snapshot |
| `UnionDraft`, `UnionStatement` | `statements/composition.py` | the branches of a `UNION`, before and after finalisation |
| `Scope` | `scope.py` | the names, masks and bindings visible at one build position |
| `WalkState` | `parameters.py` | the parameter collector and the syntax requirements of one walk |
| `CypherWriter` | `fragment.py` | the fragments one node accumulates, plus the shared `WalkState` |
| `CypherFragment` | `fragment.py` | the layout tree one walk produces, before quoting and width are applied |
| `Configuration`, `Renderer`, `Rendered` | `statement.py`, `renderer.py` | the target and quoting choice, the facade, the result |

Every concrete syntax node is a plain class with `__slots__`, an explicit constructor and a
`_validate` method, built on the `AstNode`, `Clause`, `Expression` or `PatternElement` base.
`AstNode` lets the constructor assign each field once and refuses every later assignment and
deletion, so a node is immutable after construction. The fluent `Builder` is not a node;
`as_draft()` produces the `QueryDraft` a nested body needs. A builder method returns a new
builder, and `build()` finalises one. `Renderer.render` accepts a `Builder`, a `CompiledQuery`
(`Statement` or `UnionStatement`) or a `UnionDraft`, so a caller may render a builder
directly or keep the finalised form.

`build()` requires a complete query. The last clause must finalise the statement, which
means `RETURN`, a write clause, or a `CALL` whose body does not return and which reports
no status. Every
name a `Variable` reads must be bound in the scope at that position, unless a bare raw
projection marked the visible names unknown. A nested body that reads an import is therefore
attached to its owner as a builder or a draft when that import is unavailable at the body's
own root. The same rule makes an unbound name in a standalone
`match(...).returning(...).build()` fail at build rather than at render.

## The build walk

Finalising a `Statement` creates a `WalkState` and a `CypherWriter`, then calls:

```python
self.build_cypher(Scope.root(), writer)
```

`write_clauses` (`clauses/walk.py`) is the loop for a clause tuple. It creates a child
writer, calls each clause's `build_cypher(scope, writer)`, writes one `Line` between
clauses, wraps the result in a `Group`, and returns the final scope. Every nested body uses
the same function through `statements/composition.py:build_body`, which also accepts a
union.

```python
def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
    body = CypherWriter(writer.state)
    for index, clause in enumerate(clauses):
        if index:
            body.append(Line())
        scope = clause.build_cypher(scope, body)
    writer.append(Group(body.finish()))
    return scope
```

A clause contributes three things: text in the writer, bindings through the scope it
returns, and requirements through `writer.state.require`. An expression writes its
operands and resolves its names. No node is annotated, so one frozen tree can be rendered
by several configurations. Each render walks it again.

When the walk ends, `Statement` keeps three derived values:

- `requirements`: the `Requirement` values collected by `WalkState`, deduplicated by
  capability and language, keeping the highest floor.
- `parameters`: a fresh dictionary rebuilt from a `BindingSnapshot` on every access.
- `unbound_parameters`: the names no occurrence in the walk bound.

The layout tree itself is not kept. `Renderer.render` walks the clauses once more and
renders the fragment that walk produces.

`UnionStatement` runs the same steps at finalisation. `UnionDraft` keeps the branches as
syntax until `build()` is called.

## The lexical scope

`Scope` is a frozen value with eight fields. It is not an AST node and it contributes no
text. A clause reads the scope it receives and returns the one the next clause receives.

| Field | Meaning |
| --- | --- |
| `names` | the names this position can read, in first-declaration order |
| `masked` | names a structured read must reject here |
| `reserved` | imported names a body may not rebind |
| `carried` | names an owning filter may read beside the projected ones |
| `outer` | names fixed by an enclosing query |
| `unknown` | later reads are not checked, because a raw item supplies names this build cannot list |
| `read_only_outer` | fixed names this query part reads but does not contribute |

`Scope.resolve` is the only name check:

- A masked name is rejected.
- A name in `names` or `carried` is accepted.
- An `unknown` scope accepts every name after the mask check.
- Any other name is rejected with `Name 'x' is not bound at this position.`

A write pattern's declaration state is the `WriteContext` on the writer, not a scope
field: it records which endpoints the current write clause has already written.

The deriving methods are small and each states one rule:

- `with_bound` merges names, keeping the first declaration's position, and drops each newly
  bound name from `read_only_outer`.
- `declare` binds a name, so an element may read a name its own pattern declares. It
  rejects a masked name and a reserved name that no earlier clause bound.
- `closed` keeps the projected names and the `outer` names this position still owes. A
  projection ends a query part through this method. Every fixed name it omits joins
  `read_only_outer`, and every name it projects leaves it, including after successive
  projections.
- `with_local` marks names the current query part contributes, so `RETURN *` projects them.
- `exported` ends the query part: it keeps exactly the projected columns, so an import the
  projection did not project is not a column. A terminal `RETURN` and a returning `UNION`
  leave through it.
- `correlated` copies every visible name into `outer` for a subquery expression, so a
  nested body can read the enclosing names without an import clause.
- `with_carried`, `with_masked` and `with_locals` derive the narrower positions a filter,
  a distinct projection and a comprehension body need.

A `CALL` body's imports are readable but not contributed, so `RETURN *` leaves them out
until the body reads one directly. A clause records each structured read of a name in its
own writer frame, and the clause walk applies those reads through `with_local`. `child` and
`expression` writers share the frame, `isolated` starts a new one for a lexical child such
as a comprehension body or a quantified path and its predicate, and `WITH` decides
membership by its projection alone. A raw item states no name, so the build infers none.

What a child may read is exactly what its parent hands it. `MATCH` collects its pattern
names through `GraphPattern.build_cypher`, declares them, and then writes its elements. A
write pattern declares the names that are not already visible and treats the
rest as references. A `CALL` body receives a seed built from its imports, with those names
reserved. A subquery expression body receives `scope.correlated()`. Each union branch
receives the same incoming scope. A child never walks upwards to discover a name.

A `REPORT STATUS` name joins the scope the call returns, after the body and the modifier
are written. Neither can read it, and it conflicts with an enclosing name and with a body
export.

## Fragments and layout

A `CypherFragment` is text with break opportunities, not a finished string. The node types
are:

| Type | Writes |
| --- | --- |
| `Text` | literal query text |
| `Name` | one identifier, quoted at render time |
| `LiteralValue` | one frozen literal, rendered at render time |
| `Concatenation` | its parts in order with no separator |
| `Line` | one space flat, a line break in pretty output |
| `Break` | nothing flat, a line break in pretty output |
| `Indented` | its child one level deeper |
| `Group` | its child kept flat while it fits the remaining width |

`CypherWriter` accumulates fragments for one node. `child()` shares the `WalkState` and, when
the clause has one, the write context. `expression()` shares only the `WalkState`, because an
expression cannot write a graph pattern. `finish()` returns the accumulated fragment.

`CypherFragment.render(pretty, always_escape_names)` applies the target. Compact output
prints every `Line` as a space and every `Break` as nothing. Pretty output starts in break
mode, prints each `Line` or `Break` as a newline plus `INDENT_WIDTH` spaces per level, and
lets a `Group` stay flat while `_fits` says the group and the rest of the line stay within
`WIDTH`.

Both constants are in `fragment.py`: `WIDTH` is 120 columns and `INDENT_WIDTH` is 2.

Indentation is relative, not absolute. `Indented` adds one level to whatever nesting the
fragment already has, and a newline writes `indent * INDENT_WIDTH` spaces, where `indent`
is that nesting level. The fit test is separate: it measures the remaining columns from the
column where the group starts, not from the line start. The two consequences a contributor
must expect:

- Pretty output starts each clause on a new line. A group stays flat while it fits the
  remaining width, so a short pattern or modifier list stays inline. A single token longer
  than the width is not broken.
- A group that overflows breaks only its own `Line` and `Break` fragments. Its parent's
  indentation is unchanged, so a nested body is indented relative to its nesting level, not
  to an absolute column.

`always_escape_names` is applied when a `Name` or `LiteralValue` becomes text, so one
fragment serves every configuration. Identifier quoting is structural: `literals.py`
decides from the name's characters and the `always_escape_names` flag, never by textual
search and replacement.

## The validation boundary

The walk checks what the syntax states and what the current scope can prove:

- Clause order: `RETURN` last and only once, no clause after it.
- The final clause: `RETURN`, a write clause, or a `CALL` whose body does not return and
  which reports no status.
- Shape rules that belong to a node: a non-empty pattern or projection, a supported
  operator, an `InTransactions` modifier for the transaction suffix, no alias where a
  transaction operand is required, and a reported status only with a non-failing policy.
- Name visibility through `Scope.resolve`, including a reserved import that a body tries
  to rebind.
- Parameter conflicts: one name with two different bindings.
- `UNION` draft shape: at least two branches, every branch holds clauses, and all branches
  end in `RETURN` or none do.
- Nested bodies: a `CALL` body ends in `RETURN`, a write clause, or a `CALL` that returns
  nothing and reports no status. `COLLECT` takes a `RETURN` with exactly one projection
  expression, which is not a guarantee that the body yields one column.
- `YIELD` items bind distinct names, and none of them repeats a name the outer query holds.
- Target floors: every `Requirement` the walk recorded is checked against the declared
  release and language.

The following are deliberately left to Neo4j, because the library holds no catalogue, no
data and no server connection:

- Whether a write endpoint that names an already bound pattern is legal. The reference
  occurrence renders as the bare name and sends no labels or property map, while a
  declaration renders its own labels and map. There is no second declaration for the server
  to compare, so the check is on the text it receives.
- Column agreement across `UNION` branches, by count and by name.
- The output columns a procedure produces, and therefore whether a `YIELD` item names a
  real column.
- Whether a grouping key and the projected aggregates form a legal `GROUP BY`, and which
  alias a grouping expression may read.
- Whether a read pattern or a property value makes sense for the graph: node versus path,
  label existence, property types and the `IN TRANSACTIONS` row count, concurrency count
  and retry duration.
- What a failing inner transaction rolls back, and what an error policy reports for a
  batch the library never runs.
- `MERGE` identity and creation semantics, including an undirected relationship.
- Whether a `SEARCH` binding names an index of the right kind, whether the pattern around
  it has the shape a search accepts, and whether its query, limit, analyzer, skip and
  filter operands have the types the server requires.

A rendering test proves text, not acceptance. The audit in
[Testing the package](testing.md) sends the text to `EXPLAIN` when acceptance matters.

## Syntax inspection

`AstNode.children` is a property that returns a node's children in the order the node
writes them. Each node that holds children overrides the property and returns them itself;
a leaf inherits an empty tuple. `MatchClause` returns its patterns, then its `SEARCH` when
present, then its filter. `NodePattern` returns its label expression, property map and
predicate, in that order.
`RelationshipPattern` returns the start node once and then each relationship, and
`Relationship` returns its type, properties, predicate, quantifier and reached node.

The property supports callers that need to inspect a tree. The build walk does not consult
it: each node writes its own children.

## Target policy

`WalkState.require` records a capability with a release floor and, where the syntax needs a
language, a language pin. `Renderer` checks every recorded requirement against the
declared release. The floors in the source are:

| Capability | Minimum language | Minimum release |
| --- | --- | --- |
| `IN TRANSACTIONS` | none | 4.4 |
| `ON ERROR RETRY` | none | 2025.03 |
| `OPTIONAL CALL` | none | 5.24 |
| `DYNAMIC PROPERTY WRITES` | none | 5.24 |
| `DYNAMIC LABELS` | none | 5.26 |
| `DISJOINT BY` | Cypher 25 | 2026.06 |
| `DYNAMIC LABEL PREDICATES` | Cypher 25 | 2025.07 |
| `GROUP BY` | Cypher 25 | 2026.07 |
| `IS LABELED` | Cypher 25 | 2026.04 |
| `PARAMETERISED PATH SELECTOR` | Cypher 25 | 2025.06 |
| `SEARCH FULLTEXT INDEX` | Cypher 25 | 2026.09 |
| `SEARCH IN FILTER` | none | 2026.06 |
| `SEARCH VECTOR INDEX` | Cypher 25 | 2026.01 |

`PARAMETERISED PATH SELECTOR` covers a parameter count passed to `shortest()` or
`any_paths()`. `DYNAMIC LABELS` covers a node label, a relationship type and a `SET` or
`REMOVE` label write. A dynamic term in the colon-form predicate is Cypher 25 only from
2025.07, and a dynamic property write keeps its own 5.24 floor. `ON ERROR RETRY` records
no language pin: Neo4j 2025.03 accepts the clause under the default language and under
`CYPHER 5`. `SEARCH IN FILTER` records no pin of its own, because the vector search that
carries the filter already pins Cypher 25.

- `Language.AUTO` returns the language a requirement pins, or no prefix when none pins one.
- A pinned language must match every pinned requirement. A mismatch is refused.
- `Language.NONE` suppresses the prefix but not the release floors. The application then
  owns the risk that the database default cannot parse the text.
- `CYPHER 25` requires Neo4j 2025.06 and is checked when `Configuration` is built.
  `CYPHER 5` arrived in 5.21, below the 5.26 minimum, so every supported target accepts it.

## How to add a construct

1. Define the syntax node under `clauses/`, `expressions/` or `patterns/`, with a
   `build_cypher(scope, writer)` that writes its text and returns the scope it leaves.
2. Coerce its inputs at construction and reject what the grammar forbids with `DslError`.
   State the remedy in the message.
3. Export the node and its factory from `cypher_dsl/__init__.py` and `cypher_dsl/api.py`,
   then add the name to `__all__` in both.
4. Record a `writer.state.require` when the syntax needs a release or language floor.
5. Derive the next scope in the clause or pattern that owns the construct. A nested body
   takes the seed its owner builds, never a scope of its own.
6. Add a docstring that states what the caller writes, what comes back and the limit the
   signature hides. Add a test that asserts the complete rendered text and the parameter
   containers.
7. Update the user page that documents the construct, and `docs/support.rst` when the
   cheat-sheet coverage changes.

## Grouping, quoting and raw text

`write_operand` (`expressions/base.py`) reads `Expression.precedence` and the parent
precedence to decide whether an operand needs parentheses. `Precedence` is an `IntEnum`
from `OR` to `ATOM`, so the comparison is numeric.

Identifiers are quoted from syntax values. `Name` and `LiteralValue` defer quoting to
`CypherFragment.render`, which applies `literals.py`. Every identifier is backticked only
when it needs one, or when `always_escape_names=True`.

`RawExpression` is different. Its text is trusted and returned unchanged, without escaping
or validation. Raw text can bypass the structural rules and can contain syntax the library
does not model. It is not a parser or a security boundary.
