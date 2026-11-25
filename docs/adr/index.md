# Architecture decisions

Each record states one decision whose reversal would break a supported contract or require
substantial rework across the project. Record why the choice was made, what it costs and
what it rules out. Put local design rationale next to the code or in the contributor guide.
Keep superseded records readable and link them to their replacements.

- [0001 - Record architecture decisions](0001-record-architecture-decisions.md)
- [0002 - Port the vocabulary, not the Java API](0002-port-vocabulary-not-java-api.md)
- [0003 - Select the target by declared server release](0003-select-target-by-declared-server-release.md)
- [0004 - Reuse syntax through visitors](0004-reuse-syntax-through-visitors.md)
- [0005 - Inline literals and explicit parameters](0005-inline-literals-and-explicit-parameters.md)
- [0006 - Keep the runtime independent of drivers](0006-keep-runtime-independent-of-drivers.md)
- [0007 - Support upstream-maintained Python](0007-support-upstream-maintained-python.md)
- [0008 - Carry scope in frames and construct behaviour in registered rules](0008-carry-scope-in-frames-and-registered-rules.md)
- [0009 - Use the same tree walk for finalisation and rendering](0009-build-each-node-once-instead-of-traversing-it.md)
- [0010 - Keep scope lexical and delegate semantic checks to Neo4j](0010-keep-scope-lexical-and-delegate-semantic-checks.md)

These records are repository documentation and are not part of the published Sphinx site.
New records copy `template.md` and take the next number. The template is not itself a
record, so it is not listed above.
