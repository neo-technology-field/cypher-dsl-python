# 0006: Keep the runtime independent of drivers

- Status: accepted.

## Context

- The library builds syntax and renders Cypher text plus parameters. It does not need a connection to do
  that.
- A driver dependency would add a version constraint, connection lifecycle and error types to every
  consumer, including projects that use a different driver or no database at all.
- Consumers still need to pass driver-compatible values, such as types the server accepts as parameter
  values, without the library importing the driver.

## Decision

- Ship no runtime dependencies. Connections, transactions, retries, result streaming and schema
  installation stay outside the library.
- Keep the Neo4j driver in optional audit tooling. The unit suite and runtime need no driver or
  server.
- Allow bound parameter values to carry opaque, driver-compatible objects. Such an object remains
  caller-owned, is not inspected or mutated by the library, and the caller must not change it during
  rendering.

## Consequences

- Consumers choose their driver and its version independently of this library.
- Capability decisions use the declared server release and language rather than probing a live server.
- Server-side parse evidence comes from the optional audit, run against a server the contributor starts
  and owns. The unit suite never needs Docker or a driver.
- Opaque values can defeat the guarantee of deeply immutable syntax. The documentation has to state the
  caller's obligation rather than weaken the parameter API.
- The installed wheel must work without test or driver packages.

## Alternatives considered

- Keep the runtime independent, as chosen. The library cannot interpret driver-specific values and
  passes them through instead.
- Depend on the Neo4j driver for value types and errors. This lets the library recognise those types
  directly but puts a driver version constraint on every install.
- Publish an optional extra such as `cypher-dsl[neo4j]`. It narrows the default install but still couples
  the documented integration path to one driver and duplicates what the extra would contain.
- Copy the driver's value classes. It duplicates a public API this project does not own and creates
  conversion problems at the parameter boundary.
