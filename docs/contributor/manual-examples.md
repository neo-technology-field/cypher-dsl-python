# The Cypher Manual examples

`tests/cypher_dsl/manual_examples/` holds example statements copied from the Neo4j Cypher
Manual and a transcription of each one this library can build. The page exists to check
rendered text: for every transcribed statement, the render must equal the manual's own
text, or the reviewed equivalent the entry records.

It is not a conformance test. It proves rendered text, offline, and nothing about what a
server does with that text. `make cypher-audit` answers the server question separately.

## The three artefacts

- `source.json` records the upstream revision: repository, branch, commit and
  `default_server_version`. Everything in `data/` was extracted from that commit.
- `data/**/*.json` holds one page file per upstream `.adoc` page. A page file is
  `{"page": "<path>.adoc", "entries": [...]}`. Its path mirrors the upstream path below
  `modules/ROOT/pages/`.
- `transcriptions/**/*.py` holds one module per page file that has at least one
  transcribed entry. A module exports `TRANSCRIPTIONS`, a mapping from entry key to a
  function that returns a finalised `Statement`.

## What an entry records

The extraction tool writes these fields, and `python -m tools.manual_examples check`
compares them with the upstream text:

- `id` — `<page path without .adoc>#<block>`, or `#<block>.<statement>` when one fenced
  block holds several statements split at `;`.
- `block` — ordinal of the fenced block within the page.
- `statement` — ordinal within the block.
- `role` — the block attribute on the source header, or `null`.
- `original` — the upstream text verbatim, including comments, indentation and semicolons.
- `status` — `unclassified` when extracted.

A reviewer replaces `status` and may add:

- `expected` — the rendered text accepted instead of `original`. Only on `modified`.
- `reason` — why the entry has this status. Required on `modified`, `untranscribed`,
  `not-yet`, `never` and `not-a-statement`.
- `gap` — the category of a missing capability. Required on `not-yet` and `never`.
- `transcription` — the `TRANSCRIPTIONS` key that builds the statement. Required on
  `unmodified` and `modified`.
- `server_version` — overrides `default_server_version` for one entry.
- `audit_rejection` — the code the server must return for the stored text, with a `reason`.
  Only for a text that is expected to fail, such as an example the page presents as an error.

## Status

- `unclassified` — no decision yet. A page is either wholly unclassified or wholly
  reviewed.
- `unmodified` — a transcription builds the statement and the render equals `original`.
- `modified` — a transcription builds the statement and the render equals `expected`, which
  must differ from `original` under the comparison below.
- `untranscribed` — the library can build the statement, and this page does not transcribe
  it. The reason says why and names another page that transcribes the same statement, where
  one does.
- `not-yet` — the library cannot build the statement yet.
- `never` — the library will not build the statement, because it is an administrative
  command or a rejected identifier rather than a statement the builders model.
- `not-a-statement` — the block is a fragment, a placeholder or a table entry.

## How the comparison works

`tools/manual_examples/lexing.py::normalise` prepares both sides. Outside quoted text it
ignores:

- comments;
- whitespace runs, which collapse to one space;
- one trailing semicolon;
- a whitespace gap that follows `(`, `[`, `{`, `,` or `:`, or that precedes `)`, `]` or
  `}`.

Everything else is compared exactly: case, quoting, function and keyword spelling, and
whitespace inside a literal. A gap between any other pair of tokens survives, so
`MATCH (n)` keeps its space and operator spacing stays significant.

The bracket rule absorbs the spacing the library adds inside maps, lists and patterns. A
reviewer does not record those differences: the entry is `unmodified`. The exact canonical
spacing is asserted by the unit suite and by the examples on the published pages, not here.

## How a page is transcribed

- The module path mirrors the page file path: `data/clauses/set.json` is transcribed by
  `transcriptions/clauses/set.py`.
- The module defines `TRANSCRIPTIONS: dict[str, Callable[[], Statement]]`.
- A key is `<page path without .adoc>#<function name>`, matching the entry's
  `transcription`.
- Every transcribed entry has exactly one key, and every key belongs to a transcribed
  entry.
- A module without a matching page file is rejected by the loader.
- Modules are loaded by file path, not imported, because the file names contain hyphens.
- The function takes no arguments and returns a finalised `Statement`. It uses the public
  API only, so the rendered text is the library's answer rather than a copied string.

## What the tests enforce

`tests/cypher_dsl/test_manual_examples.py` renders every `unmodified` and `modified` entry
and compares the text. It also enforces the contract:

- entry identifiers are unique;
- a page names its own path and every identifier carries that prefix;
- transcription keys and transcribed entries are the same set, one key per entry, and no
  key ends in an entry number;
- an entry that is not transcribed carries no `transcription`, and only a `modified` entry
  carries `expected`;
- `modified` differs from `original` under the comparison;
- `reason` and `gap` are present where the status requires them;
- a page is wholly reviewed or wholly unclassified.

## Tool modules

`tools/manual_examples/` holds the tooling, split by consumer:

- `lexing.py` tokenises Cypher text and provides `normalise`, the comparison rule. The unit
  suite imports it, so it carries no CLI or network dependency.
- `review.py` compares two extractions and carries a status forward. It performs no I/O.
- `extract.py` fetches the archive, extracts pages, writes candidates and provides the
  commands.

Run the package as `python -m tools.manual_examples`.

## Maintaining the examples

Run `python -m tools.manual_examples <command>`. With no command it runs `update`. Each
step has a Make target: `manual-check`, `manual-update`, `manual-diff`, `manual-dump`,
`manual-audit` and `manual-report`. `make help` lists them with their variables.

- `update` compares the commit in `source.json` with the branch head on GitHub and writes
  a candidate: a complete proposed replacement for `data/` and `source.json`, carrying
  every existing status forward by matching `original` text. It never writes the committed
  copy.
- `dump DEST` writes the same layout, wholly unclassified, for a commit you name. It
  refuses an existing destination.
- `diff CANDIDATE` reports how a candidate differs from the committed copy, and writes
  nothing.
- `check` re-extracts the commit in `source.json` and compares the committed copy with it:
  the page set, the entry identifiers and the five copied fields. It prints one line per
  difference and exits non-zero. It reads no status field and renders nothing.
- `audit` sends every stored text to Neo4j as `EXPLAIN`. An `unmodified` entry sends
  `original`; a `modified` entry sends `expected`. Entries are grouped by the release they
  declare and each group runs on `neo4j:<version>-enterprise`. A text the entry marks with
  `audit_rejection` must be rejected with that code; every other text must be accepted. It
  prints one line per release and every unexpected outcome, and exits non-zero if anything
  does not match.
- `report` prints the status totals, the pages that still need work and the largest
  `not-yet` gaps. `--verbose` adds every page and every gap group. `--status NAME` prints
  the entries of that status instead, with their text and fields, and can be repeated.

A candidate is a directory outside the repository holding `source.json` and
`data/**/*.json`. Without `--candidate`, `update` creates a temporary directory and prints
its path. To adopt one, copy its `source.json` and page files over the committed ones, give
any new entry a status, then run the tests and `check`.

## What the examples do not establish

- That Neo4j accepts the statement, in the comparison test. That test renders offline; the
  acceptance question belongs to `manual-audit`, which sends each stored text as `EXPLAIN`
  on the release the entry declares. `make cypher-audit` does the same for the unit suite's
  renders.
- That a status is sound. `check` proves the copied text is intact and the tests prove
  internal consistency; whether a status, `reason` or `gap` is correct is a review
  judgement.
- That a feature is covered by the library. `docs/support.rst` is the published inventory;
  a `not-yet` entry here records a gap, it does not decide the published position.

## Adding a page

- Keep the page file path identical to the upstream `.adoc` path, and make `page` that
  path.
- Give every identifier the page prefix.
- Transcribe the entries the library can build, one function per entry, keyed
  `<page>#<function name>`.
- Use `unmodified` when the render needs no exception, and `modified` with `expected` and
  `reason` only when the render differs under the comparison above.
- Give the remaining entries `untranscribed`, `not-yet`, `never` or `not-a-statement` with
  a `reason`.
- Run the tests and `check` before handing over.
