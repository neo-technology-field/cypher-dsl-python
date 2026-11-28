# Testing the package

Most of this library is testable without a database. Text, parameters and structure are
values, so the unit suite asserts them directly. Nothing in `src/cypher_dsl` imports a
driver or installs schema.

## What the unit suite guarantees

`pytest` discovers `tests/cypher_dsl` and `tests/tools`. Many tests assert the complete
rendered text and the parameter containers of one statement, offline and in milliseconds, so
no Docker and no driver are needed for a unit run.

`tests/cypher_dsl/test_public_surface.py` is the exception. It checks that every frozen
export exists on the package and is listed in ``__all__``, that the builder exposes exactly
the frozen set of public method names, and that ``cypher_dsl.api`` re-exports the same
objects. It is a contract record for the deliberately frozen surface, not a check of every
current ``__all__`` name.

## Which interpreters run the tests

`make test` runs the suite on the current interpreter only. `make matrix` runs every Nox
session once on each supbuilt CPython minor, 3.11 to 3.15, plus quality, docs and
package. The checks workflow runs the same matrix.

Run the matrix before pushing a change that touches interpreter-sensitive code such as
`typing`, `inspect` or `dataclasses`. A single-interpreter run cannot see behaviour that
moved between versions, as when Python 3.14 unified `typing.Union` with `types.UnionType`.

## Check the rendered corpus against a server

The unit suite proves what the text is, not that Neo4j parses it. `make cypher-audit`
answers that second question. It records every statement the suite renders and sends each
distinct statement with its effective bindings to a server as `EXPLAIN <statement>`. An
unbound name is sent as `None`. The outcome is compared with the expectation recorded
beside the render. `EXPLAIN` parses and plans without executing, so missing labels and
missing data do not matter. That makes the audit parse and plan evidence, not execution
evidence.

Docker must be running. You do not start a server or supply credentials:

```sh
make cypher-audit                       # uv run --group audit python -m tools.check_cypher
```

The command starts one disposable container from the rolling `neo4j:enterprise` tag and
removes it when the audit ends. Testcontainers pulls the tag only when the image is absent
from the local Docker daemon. The report names the tag and the image identity. The identity
is the repository digest, or the image ID when there is no repository digest. It also names
the Neo4j release and edition that answered. Enterprise is required, and the tag is defined
once in `tools/check_cypher.py`. APOC and other plugins are not installed and the audit
does not seed data.

The audit creates its driver with `notifications_min_severity="OFF"`. Server notifications
such as absent labels or properties are not validity findings, and their volume would bury
the counts and mismatches. Rejections and their status codes are unaffected.

Acceptance is the default. A test that deliberately renders text that Neo4j must reject
marks that one render with `expect_server_reject(code)` from `tools.record_cypher`. The
code is the exact Neo4j status code and the only value compared. An optional second
argument is a note for the report; it is not matched against the server message. Outside a
recording session the marker has no effect, so the unit suite stays offline. A marker
covers one render and cannot nest.

The report separates four outcomes:

- Accepted: the server parsed and planned the statement.
- Expected rejections: the server returned the marked code. They are counted only.
- Unexpected rejections: the server rejected a render that expects acceptance, or returned
  a different code.
- Unexpected acceptances: the server accepted a render marked as a rejection.

The exit status is non-zero on a mismatch or an infrastructure failure. Records that share
the same statement and effective bindings are checked once, and every source is kept with
that check. The report prints detail only for mismatches. Each mismatch shows its
statement, effective bindings, expected and actual outcome, every source and any marker
reason. Accepted statements and expected rejections contribute counts only.

A rejection with no marker is a finding, not a reason to add a baseline. There is no
allowlist and no fallback to an older server. If Docker cannot pull or start the image,
the command fails instead of reporting on a different release.

The `audit` dependency group holds Testcontainers and the driver. It is tooling: neither the
unit suite nor the runtime needs it. Run the audit when a rendering rule, a documented
example or a rendered-query test changes, and report the release, the digest and the four
counts with the change.

## Test examples from the Cypher Manual

`tests/cypher_dsl/manual_examples/` holds the Cypher Manual examples copied at the commit
in `source.json`. [The manual examples](manual-examples.md) describe how an entry is
reviewed, how a transcription renders it and how the comparison works.

## Packaging sessions

`uv run nox -s package` builds an sdist, asserts the contributor documentation is
inside it, builds the wheel from that sdist, installs only the wheel with `--no-deps`, and
runs `tests/smoke/check_install.py` under `python -I` from a temporary directory. The
smoke check asserts an empty `Requires-Dist` and that the installed distribution imports
without the checkout, which catches a missing file in the sdist and an accidental
dependency on the working tree.

## What not to test here

- Do not assert server semantics such as constraint enforcement without a server. `EXPLAIN`
  evidence is parse and plan evidence, not execution evidence.
- Do not treat a rendering assertion as proof that a server accepts the statement.
- Do not treat an unexpected rejection as a reason to change the render or add an
  exemption. Report it with the source, the statement and the server diagnostic.
