# 0009: Use the same tree walk for finalisation and rendering

- Status: accepted.

## Context

- [0004](0004-reuse-syntax-through-visitors.md) gave each consumer a private visitor. Analysis and
  rendering still walked the tree separately, and other readers did not need callbacks.
- Scope resolution, binding collection and target requirements all depend on the syntax being
  written. During the migration, the separate paths disagreed on scope and parameters.

## Decision

- Finalisation and rendering use the same tree-walk contract. Each node writes its fragment,
  resolves the names it uses and states any requirements. A parent supplies the scope for its
  children, and a clause provides the scope for the next clause.
- Collect bindings and requirements through that walk, not in a separate analysis pass. The syntax
  that needs a release or language floor declares it. The target policy in
  [0003](0003-select-target-by-declared-server-release.md) still applies.
- Retain the query and its binding and requirement summaries, not the layout tree. Each render
  builds the fragments again and formats them afterwards.

## Consequences

- A construct has one place to keep syntax-specific checks and fragment writing in agreement.
  New syntax with a target floor must declare it there.
- Finalisation followed by one render takes two walks using the same contract. Each further render
  takes another walk.
- Syntax stays immutable and inspectable. Inspection does not drive the build, and there is no
  public visitor to extend. See [The build walk](../contributor/architecture.md#the-build-walk).

## Alternatives considered

- Share the walk, as chosen. Nodes take on fragment writing and scope behaviour instead of leaving
  those concerns entirely to visitors.
- Keep separate analysis and rendering passes. This separates the consumers but requires them to
  agree independently on traversal, scope and bindings.
- Cache the layout tree. This saves a walk on every render but retains both trees for the lifetime
  of the finalised query.
