# Cypher Manual example statements

The JSON files under `data/` copy Cypher example blocks from the Neo4j Cypher Manual, and
the expected Cypher strings in those files adapt the same examples. This material is test
data, not part of the Apache-2.0 licensed library.

- Original material: the Neo4j Cypher Manual, in the `neo4j/docs-cypher` repository.
- Copyright holder: Neo4j, Inc. The upstream documentation is published as
  "Copyright Neo4j, Inc." and the same notice applies to the copied examples.
- Source: <https://github.com/neo4j/docs-cypher/tree/cypher-25>. The exact revision is
  recorded in `source.json` beside this notice.
- Upstream pages: `modules/ROOT/pages/**.adoc`. A file below `data/` mirrors the path
  below that directory, with `.adoc` replaced by `.json`.
- Licence: the copied example text and the adapted Cypher expectations are licensed under
  the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International licence
  (CC BY-NC-SA 4.0), <https://creativecommons.org/licenses/by-nc-sa/4.0/>.
- The Python library, its public API, the transcriptions in `transcriptions/` and the tools
  that produce this material remain under Apache-2.0. That licence does not cover the copied
  material.

## Changes

- `tools/manual_examples/extract.py` extracted the examples. It separated the source
  blocks, numbered the statements, and split a block at semicolons outside brackets,
  quoted text and comments.
- The `status`, `expected`, `reason`, `transcription` and `server_version` fields are additions by
  this project. An `expected` string on a `modified` entry is a reviewed equivalent of
  the upstream example, not verbatim upstream text. The `reason` says what differs.
- The `original` field preserves the upstream example text, including its whitespace,
  comments and markers.
- Any copyright, attribution or licence notice on copied content is retained.

## Attribution

Cypher Manual examples, copyright Neo4j, Inc., used under CC BY-NC-SA 4.0. The changes
are listed above.
