# 0008: Carry scope in frames and construct behaviour in registered rules

- Status: superseded by [0010](0010-keep-scope-lexical-and-delegate-semantic-checks.md).

## Context

- The flat scope model gained special cases for `CALL` bodies. A body can be constructed before it
  is attached, so some bindings and their identities are known only from the enclosing query.
- Comprehensions, expression subqueries and procedure calls add more places where names are
  introduced or hidden. Handling each in the main walk would add more branches to that walk.

## Decision

- Carry visibility, binding identity and whether the context is complete in immutable scope frames.
  A projection can restrict which names are visible without resolving an enclosing binding.
- Put scope transitions and validation in registered rules for each construct family, rather than
  in the walker.
- Reuse those rules at construction and render. Defer checks that need the enclosing context until
  that context is available.

## Consequences

- Builders can branch from a shared prefix without changing each other's scope. New constructs
  supply their own rules without changing the shared walker.
- Each rule must work with partial and complete scope. The library keeps both a registry and
  explicit state for deferred checks.

## Alternatives considered

- Use frames and rules, as chosen. This preserves early checks but adds separate scope state and
  registration for construct behaviour.
- Keep the flat walk. This avoids a registry but extends the shared mode flags and special cases
  whenever a new construct introduces names.
- Give syntax nodes the rules. This puts them next to the grammar but couples syntax to an analysis
  consumer, contrary to [0004](0004-reuse-syntax-through-visitors.md).
- Validate only at render. This simplifies construction but moves errors later than the builder
  contract allows.
