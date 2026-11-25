# 0004: Reuse syntax through visitors

- Status: superseded by [0009](0009-build-each-node-once-instead-of-traversing-it.md).

## Context

- Rendering and catalogue analysis need to read the same syntax tree in the same order. Neither
  should need to import the other.
- A shared tree must not change when a caller changes a list or mapping used to build it.

## Decision

- Put one private visitor on the syntax tree. Each consumer supplies its own behaviour, and the
  syntax nodes define the order in which their children are visited.
- Keep syntax immutable and snapshot literal containers. Keep structural comparison separate from
  expression `==`, which constructs Cypher.

## Consequences

- Consumers agree on child order without sharing behaviour. Each consumer still walks the tree.
- Copying literal containers costs work at construction and prevents later caller mutations from
  changing output. Opaque bindings remain caller-owned.

## Alternatives considered

- Share a private visitor, as chosen. Syntax owns traversal, but it must provide a callback contract
  for each consumer to follow.
- Put traversal in the renderer. This keeps the syntax base smaller but makes every other consumer
  depend on rendering.
- Export the visitor. This lets callers add consumers but makes traversal order and callbacks part
  of the public API.
