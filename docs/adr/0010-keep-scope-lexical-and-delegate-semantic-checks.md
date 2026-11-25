# 0010: Keep scope lexical and delegate semantic checks to Neo4j

- Status: accepted.

## Context

- [0008](0008-carry-scope-in-frames-and-registered-rules.md) tracked the identities of bindings
  across clauses and deferred some checks until a body was attached. Each new scope boundary had
  to account for both partial and complete context.
- Some semantic checks need a graph or a procedure catalogue. Others, such as matching explicit
  `UNION` column lists, can be decided in some queries without either. Keeping those checks in
  step with Neo4j still requires maintaining part of its semantic analysis.

## Decision

- Check direct grammar and literal restrictions at construction. Finalisation checks that the
  statement is complete, resolves lexical references where the syntax declares the visible
  names, and checks parameter conflicts. A nested body resolves names in the scope its parent
  supplies.
- Leave semantic legality to Neo4j, even where the DSL could infer some cases. This includes
  `UNION` column agreement, procedure output columns and write-endpoint legality. A bound name
  does not carry an inferred entity type or pattern identity across clauses.
- Keep the separate target checks in [0003](0003-select-target-by-declared-server-release.md).
  They check the declared release and language, not whether Neo4j accepts the statement.

## Consequences

- The DSL keeps less state and does not have to reproduce Neo4j's semantic rules. The cost is
  weaker local guarantees: successful rendering does not imply server acceptance.
- The public API, rendered text, parameter bindings, unbound names and documented error timing
  are observable. Tests check those rules. The [server audit](../contributor/testing.md#check-the-rendered-corpus-against-a-server)
  provides parse and plan evidence, not a compatibility contract or execution evidence.

## Alternatives considered

- Keep lexical checks and delegate semantics, as chosen. Some errors that could be detected locally
  are reported only by Neo4j.
- Keep inferring types, output columns or binding identities. This catches more errors before
  rendering but requires tracking more than visible names and keeping those checks aligned with Neo4j.
- Check grammar and names only at render. This simplifies construction but moves errors past
  finalisation, when a caller expects to have a complete query.
