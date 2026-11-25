Describe nodes and relationships
================================

.. meta::
   :description: Explains how to describe nodes and relationships with labels, properties,
      variables, chains and quantified path patterns

.. _variable:

``node()`` builds a node pattern, and the three relationship factories connect patterns
into a chain. The variable is the pattern's identity: other code refers to the node
through it, and a write clause can reuse an already-bound pattern as a relationship
endpoint.

``name("p")`` builds that variable on its own, without a pattern. Every factory that takes
a variable accepts it, so a clause can read a name that another clause introduced, and a
later ``name("p")`` is the same variable as the ``name="p"`` on the pattern. The name is
checked as an identifier, which is why a keyword or a name with a space renders
backticked rather than failing.

.. _expression:

An expression is anything that can stand where Cypher expects a value: a variable, a
property read such as ``person["display_name"]``, a parameter, a
:ref:`literal <literal>` or a function call. Expressions appear in filters, projections,
function arguments and property maps. A pattern is not itself an expression. A named
pattern stands in for its variable wherever one is needed, and an anonymous pattern has
nothing to stand in.

Build a node pattern
--------------------

``node()`` takes an optional primary label or label expression, an optional variable and
an optional property map:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p", properties={"email": param("email")})
    statement = match(person).returning(person["display_name"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person {email: $email}) RETURN p.display_name

The variable is optional. ``node("Movie")`` renders ``(:Movie)``, and using a pattern with
no variable where an expression is expected fails instead of inventing a name:

.. code-block:: python

    from cypher_dsl import node
    from cypher_dsl.errors import DslError

    try:
        node("Movie").as_expression()
    except DslError as error:
        print(error)

.. code-block:: text

    An anonymous node pattern has no variable. Give the pattern a name before
      using it as an expression.

Property values are expressions. ``param("email")`` renders ``$email``, and a bare
string stays a literal value:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node(
        "Person",
        name="p",
        properties={"email": param("email"), "kind": "actor"},
    )
    statement = match(person).returning(person["display_name"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person {email: $email, kind: 'actor'}) RETURN p.display_name

The map is snapshotted when the pattern is built, so changing the caller's dictionary
afterwards does not change the pattern. A value that should read a variable needs
``name()`` or a property access, not a bare string.

.. _reference-a-bound-node:

Refer to a node without its label
---------------------------------

Leave the label out to write ``(p)`` or ``()``. An unlabelled pattern matches a node of
any label, so it is the form for a node the query does not filter by label. A name the
clause already holds is a reference, and a reference carries no label. The first pattern
declares the node and a later pattern names it:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    acted = node(name="p").relationship_to(node("Movie"), "ACTED_IN")
    statement = match(person).match(acted).returning("p")

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person) MATCH (p)-[:ACTED_IN]->(:Movie) RETURN p

The DSL rejects a label on a name the clause already binds, because the DSL reads that
name as a reference and a reference states no label. Cypher itself accepts the repeated
variable and reads its label as a predicate, so this restriction belongs to the DSL. To
filter the label, name the node without one and add the predicate in Python with
:func:`~cypher_dsl.has_label`. A path selector can make the two differ; :ref:`Test a label
on a bound node <test-a-bound-node-label>` explains when.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, has_label, match, node

    person = node("Person", name="p")
    statement = (
        match(person)
        .optional_match(node(name="p").relationship_to(node("Movie"), "DIRECTED"))
        .where(has_label(person, "Director"))
        .returning("p")
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person) OPTIONAL MATCH (p)-[:DIRECTED]->(:Movie)
      WHERE p:Director RETURN p

A dynamic label needs a newer release in this position than in the pattern:
:ref:`Test labels and types in a filter or projection <label-expression-predicate>` states
the floor.

The rule covers ``MATCH`` and ``OPTIONAL MATCH``, an alias introduced by ``WITH`` and a
name imported into a ``CALL`` body. A name that a ``WITH`` dropped is free again, so a
pattern may introduce it with a label. A node inside a quantified path pattern becomes a
group variable, and a group name is not a reference, so its pattern may still state a
label.

.. _test-a-bound-node-label:

Test a label on a bound node
----------------------------

A label reaches a query in one of two places, and they run at different points. A label
written on the pattern occurrence that introduces a node is tested while the pattern
matches. A label tested with :func:`~cypher_dsl.has_label` is a clause ``WHERE``
predicate, applied to the rows the clause returns.

Without a path selector the two return the same rows. With a selector they can differ: the
pattern label is applied before the selector picks a path, and a ``WHERE`` is applied
afterwards, so it can discard the path the selector picked even though another path would
have satisfied the filter. :ref:`Not yet <support-not-yet>` records the same split for a
node or relationship predicate inside a pattern.

For ``ANY 1``, take a path from ``a`` to ``b`` whose interior ``p`` is written
``(p:Station)`` and then ``(p:Hub)``. Cypher reads the second label as a predicate applied
while matching, so only a hub path competes for selection. ``WHERE p:Hub`` is applied to
the chosen path instead, so a non-hub path can be picked and then discarded even though a
hub path between the same endpoints exists.

The DSL rejects a label on a reference, so a label that must be tested before selection
belongs on the occurrence that introduces the node. When one path introduces the node and
repeats it, write every term there and leave the later occurrence unlabelled:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        any_paths,
        label,
        match,
        name,
        node,
        path_phrase,
    )

    start = node("Station", name="a")
    hub = node(label("Station") & label("Hub"), name="p")
    middle = node("Station", name="q")
    loop = (
        start.relationship_to(hub, "LINK")
        .relationship_to(middle, "LINK")
        .relationship_to(node(name="p"), "LINK")
        .relationship_to(node("Station", name="b"), "LINK")
    )
    statement = match(
        path_phrase(loop, variable=name("route"), selector=any_paths(1))
    ).returning(name("route"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH route = ANY 1 (a:Station)-[:LINK]->(p:Station&Hub)-[:LINK]->(q:Station)-[:LINK]->(p)-[:LINK]->(b:Station)
    RETURN route

The first occurrence carries both label terms, so the pattern still requires a hub before
the selector picks. The later ``node(name="p")`` is an unlabelled reference to the same
interior node, and the endpoints ``a`` and ``b`` stay distinct.

When the node is already bound before the selective path, the DSL has no general inline
node-predicate form for it: a reference carries no label, and a node pattern has no
predicate slot. A clause ``WHERE`` can then change which rows are returned, unless the
bound node's label is the same for every candidate path. A quantified path pattern is the
exception, because ``quantified(..., where=...)`` takes a predicate that runs inside the
repetition.

:func:`~cypher_dsl.has_label` takes label terms, not the colon list ``with_labels()``
builds, so write the terms with ``&``. This example tests the two static labels on the
same ``OPTIONAL MATCH``:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        has_label,
        label,
        match,
        node,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .optional_match(
            node(name="p").relationship_to(node("Movie"), "ACTED_IN")
        )
        .where(has_label(name("p"), label("Person") & label("Premium")))
        .returning("p")
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person) OPTIONAL MATCH (p)-[:ACTED_IN]->(:Movie)
      WHERE p:Person&Premium RETURN p

``label("Person") & label("Premium")`` renders as ``p:Person&Premium``, which requires
both labels. The ``Person`` term repeats the label the first clause bound.

Add labels to an existing pattern
---------------------------------

``with_labels`` returns a copy with additional labels, so two statements can share a
base pattern and extend it differently:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    statement = match(person.with_labels("Premium")).returning(
        person["display_name"]
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person:Premium) RETURN p.display_name

Only static label names are de-duplicated: a duplicate or a label already present is
ignored. A ``$()`` term is appended in call order and is never de-duplicated. The
original pattern is unchanged.

.. _label-expression:

Match labels with an expression
-------------------------------

A label expression is a predicate over a node's labels or a relationship's type, built
from :func:`~cypher_dsl.label` terms and the dynamic label factories with ``&`` (both),
``|`` (either) and ``~`` (not, which renders as ``!``), plus the ``ANY_LABEL`` wildcard
for ``%``. Python's operator precedence matches Cypher's: ``~`` binds tightest, then
``&``, then ``|``. Parentheses in Python group exactly the way they render:

.. list-table::
   :header-rows: 1

   * - Python
     - Renders in a node pattern
   * - ``label("A")``
     - ``:A``
   * - ``label("A") & label("B")``
     - ``:A&B``
   * - ``label("A") | label("B")``
     - ``:A|B``
   * - ``~label("A")``
     - ``:!A``
   * - ``ANY_LABEL``
     - ``:%``
   * - ``label("A") & (label("B") | label("C"))``
     - ``:A&(B|C)``
   * - ``(label("A") & label("B")) & ~(label("B") & label("C"))``
     - ``:A&B&!(B&C)``
   * - ``~(~label("A"))``
     - ``:!!A``

In a relationship detail the same term text follows the colon inside the brackets, so
``label("R") | label("S")`` renders ``-[:R|S]->``.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, label, match, node

    pattern = node(label("Movie") | label("Person"), name="n")
    statement = match(pattern).returning(pattern["title"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (n:Movie|Person) RETURN n.title

The same terms express relationship types. A relationship has exactly one type, so a
union is the useful form, and ``ANY_LABEL`` matches any typed relationship:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, label, match, node

    credits = node("Person", name="p").relationship_to(
        node("Movie"), label("ACTED_IN") | label("DIRECTED"), name="r"
    )
    statement = match(credits).returning(credits["character"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)-[r:ACTED_IN|DIRECTED]->(:Movie) RETURN r.character

.. _dynamic-label:

Dynamic labels decide the label or the relationship type at run time. ``dynamic_label``
writes ``$(...)``; ``label_any`` and ``label_all`` write ``$any(...)`` and ``$all(...)``:

.. list-table::
   :header-rows: 1

   * - Python
     - Renders in a node pattern
   * - ``dynamic_label(param("label"))``
     - ``:$($label)``
   * - ``label_any(name("tags"))``
     - ``:$any(tags)``
   * - ``label_all(name("tags"))``
     - ``:$all(tags)``
   * - ``label("Person") & label_any(name("tags"))``
     - ``:Person&$any(tags)``

Each factory takes an expression, never a bare string: wrap the value with ``param()``,
``name()`` or ``lit()``. ``$any()`` and ``$all()`` are read forms. In a read pattern a
dynamic label combines with ``&`` or ``|``, while a write uses the colon form described in
:doc:`writing`:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        label,
        label_any,
        match,
        node,
        param,
    )

    pattern = node(label("Person") & label_any(param("tags")), name="n")
    statement = match(pattern).returning(pattern["display_name"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (n:Person&$any($tags)) RETURN n.display_name

- ``node("A")`` and ``with_labels`` keep the colon form, ``:A`` and ``:A:B``, for label
  names. ``with_labels`` rejects a pattern whose labels are already a predicate
  expression; combine the terms with ``&`` or ``|`` instead.
- ``CREATE`` and ``MERGE`` attach labels, so they take label names and ``$()`` terms. A
  ``&``, ``|``, ``!`` or ``%`` term states what to match, not what to attach, and is
  rejected with a remedy. ``$any()`` and ``$all()`` are read forms.
- The legacy ``:A|:B`` spelling is not a union: it is one type name, so it renders quoted
  and matches only a type with that literal name.

The same terms test an element that is already bound, in an expression position such as
``WHERE`` or ``RETURN``: see
:ref:`label expression predicates <label-expression-predicate>`.

Connect two patterns
--------------------

The three factories differ only in the arrow they render. ``relationship_to`` points away
from the node they are called on, ``relationship_from`` points towards it, and
``relationship_with`` renders no arrow:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p")
    movie = node("Movie", name="m")

    acted_in = person.relationship_to(
        movie, "ACTED_IN", name="r", properties={"since": param("since")}
    )
    directed = person.relationship_from(movie, "DIRECTED", name="d")
    related = person.relationship_with(movie, "ACTED_IN")

    renderer = Renderer.get(Configuration(server_version="5.26"))
    outgoing = match(acted_in).returning(person["display_name"])
    incoming = match(directed).returning(person["display_name"])
    undirected = match(related).returning(person["display_name"])

    print(renderer.render(outgoing).cypher)
    print(renderer.render(incoming).cypher)
    print(renderer.render(undirected).cypher)

.. code-block:: cypher

    MATCH (p:Person)-[r:ACTED_IN {since: $since}]->(m:Movie)
    RETURN p.display_name
    MATCH (p:Person)<-[d:DIRECTED]-(m:Movie) RETURN p.display_name
    MATCH (p:Person)-[:ACTED_IN]-(m:Movie) RETURN p.display_name

A chain is built from relationships. The variable is optional in read and write patterns
alike, as the third line shows. The type is optional in a read pattern; several types are
written as one :ref:`label expression <label-expression>`.

The three methods are the fluent form of ``relationship_pattern()``, which takes the same
``target``, ``relationship_type``, ``name``, ``properties`` and ``quantifier`` arguments
after a ``direction`` of ``RelationshipDirection.OUTGOING``,
``RelationshipDirection.INCOMING`` or ``RelationshipDirection.UNDIRECTED``. Use the
factory when the direction is data, such as a table of edges or a request field, so the
three cases stay one call site.

.. _untyped-relationship:

Omit ``relationship_type`` to match a relationship of any type. The arrow then renders
bare, and the variable and property map stay optional inside the brackets:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    movie = node("Movie", name="m")

    any_type = person.relationship_with(movie)
    named = person.relationship_to(movie, name="r")
    dated = person.relationship_from(movie, properties={"since": 1})

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(match(any_type).returning(movie["title"])).cypher)
    print(renderer.render(match(named).returning(movie["title"])).cypher)
    print(renderer.render(match(dated).returning(movie["title"])).cypher)

.. code-block:: text

    MATCH (p:Person)--(m:Movie) RETURN m.title
    MATCH (p:Person)-[r]->(m:Movie) RETURN m.title
    MATCH (p:Person)<-[{since: 1}]-(m:Movie) RETURN m.title

Extend a chain across several relationships
-------------------------------------------

The factories on a relationship pattern extend the chain from its current endpoint, which
is how a path across multiple relationships stays one pattern instead of several:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    series = node("Series", name="s")

    path = (
        person.relationship_to(movie, "ACTED_IN")
        .relationship_to(series, "IN_SERIES")
    )
    statement = match(path).returning(movie["title"], series["title"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)-[:ACTED_IN]->(m:Movie)-[:IN_SERIES]->(s:Series)
    RETURN m.title, s.title

Adjacent relationships must meet at the same node pattern object, so a chain cannot
accidentally describe two different nodes with one name. Build chains by extending from
the endpoint rather than by constructing relationships separately.

.. _quantified-relationship:

Quantify a relationship
-----------------------

A relationship pattern followed by a quantifier repeats that relationship pattern a
variable number of times. A supplied type constraint repeats with it, and an untyped
relationship repeats without one. ``Quantifier`` builds the quantifier and the trailing
``quantifier`` argument attaches it. The quantifier follows the closing direction marker,
``->`` or ``-``, and applies to the relationship, not to the node patterns on either side.

.. list-table::
   :header-rows: 1

   * - Python
     - Renders
   * - ``Quantifier.exactly(3)``
     - ``{3}``
   * - ``Quantifier.between(1, 5)``
     - ``{1,5}``
   * - ``Quantifier.at_least(2)``
     - ``{2,}``
   * - ``Quantifier.at_most(4)``
     - ``{,4}``
   * - ``Quantifier.zero_or_more()``
     - ``*``
   * - ``Quantifier.one_or_more()``
     - ``+``

``Quantifier.source_text()`` returns that text directly, so a caller that needs the
quantifier's spelling does not repeat the factory rules. It is the text a pattern
renderer writes.

.. code-block:: python

    from cypher_dsl import Quantifier

    print(Quantifier.between(2, 2).source_text())
    print(Quantifier(2, 2).source_text())

.. code-block:: text

    {2,2}
    {2}

Every bound must be a non-negative integer that fits a Cypher integer, and a finite upper
bound must be positive, so ``{0}`` and ``{0,0}`` are refused. A lower bound of zero stays
valid, so ``{,4}`` repeats up to four times or not at all, and ``zero_or_more()`` writes
the zero-or-more range in its short form. ``between`` keeps the closed-range spelling at
equal bounds, so ``between(2, 2)`` renders ``{2,2}``.

.. code-block:: python

    from cypher_dsl import Configuration, Quantifier, Renderer, match, node

    person = node("Person", name="p")
    friend = node("Person", name="f")
    knows = person.relationship_to(
        friend, "KNOWS", quantifier=Quantifier.between(1, 5)
    )
    statement = match(knows).returning(person["name"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person)-[:KNOWS]->{1,5}(f:Person) RETURN p.`name`

The same argument sits on ``relationship_from`` and ``relationship_with``, so an incoming
or undirected quantified relationship renders ``<-[:KNOWS]-{2}`` or ``-[:KNOWS]-{,3}``. A
quantified relationship can also sit in the middle of a chain, between two unquantified
relationships.

A named quantified relationship is a group variable: it is a list of the relationships
matched in each repetition. Use it in a list expression such as ``reduce`` or a
comprehension. A later ``MATCH`` cannot rebind it, because a pattern rejects a group name
as an element. A write clause renders the name as a plain reference, and Neo4j rejects an
endpoint or an update target that holds a list.

.. _quantified-path-pattern:

Quantify a path pattern
-----------------------

``quantified`` wraps a whole relationship chain in parentheses and applies a quantifier to
the repetition. The optional ``where`` predicate is evaluated for each repetition. It
reads the names inside the chain as singletons and may read names from the enclosing
scope.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Quantifier,
        Renderer,
        match,
        name,
        node,
    )

    source = node("Station", name="s")
    target = node("Station", name="t")
    segment = source.relationship_to(target, "LINK")
    route = segment.quantified(
        Quantifier.between(1, 3),
        where=source["departs"] < target["departs"],
    )
    statement = match(route).returning(name("s"), name("t"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH ((s:Station)-[:LINK]->(t:Station) WHERE s.departs < t.departs){1,3}
    RETURN s, t

Every named node and relationship inside the parentheses is a group variable outside them.
In the example ``s`` and ``t`` are lists of the nodes matched in each repetition. The
predicate is the place where the same names are single nodes. A nested ``EXISTS``,
comprehension or ``reduce`` can read them there, and the next clause sees the lists.

Inside the pattern, each name is a singleton. A group declaration cannot repeat another
name declared anywhere in the same ``MATCH`` clause, whether that name is a singleton or a
group variable. A name an earlier clause bound is not checked, so the server decides
whether the repetition may restate it.

To write one, start from the fixed path you would write without a quantifier. Identify the
segment that repeats, build that segment as a chain, call ``quantified`` on it, and place
it between the segments that do not repeat with ``path_phrase``. The nodes at the two ends
of the repeated segment are the boundary nodes. Leave them anonymous unless you need the
group list.

Three rules follow from the grammar:

- A quantified path pattern cannot contain another quantified relationship. Put the
  repetition on the outer pattern.
- A name cannot be declared twice inside one quantified path pattern. That is a rule
  of this DSL, narrower than Cypher: the server accepts some repeated-name forms, but
  the DSL gives every inner name exactly one group variable, and an equijoin belongs
  outside a quantified path pattern.
- The complete path pattern must match at least one element. A quantified path pattern
  with a lower bound of zero is valid only if another segment anywhere in the same path
  has a positive minimum: a simple segment, or a quantified segment with a positive lower
  bound. Adjacent quantified segments are allowed, and the minimum is taken over the whole
  path.

``CREATE`` and ``MERGE`` do not accept quantified relationships or quantified path
patterns. Use a ``MATCH`` to traverse a variable-length path.

.. _path-variable:

Name a path
-----------

``path_phrase`` builds one path pattern. Its positional arguments are that pattern's
segments, rendered next to each other in the order given; each is a node pattern, a
relationship chain or a quantified path pattern. ``variable`` names the whole path, and
``selector`` chooses which of its matches a ``MATCH`` returns. A single segment is a path
pattern too, so naming a plain chain is the same call. A phrase without a selector renders
none, so it returns every matching path. ``variable`` takes a ``name()``, never a bare
string, so a later ``name("route")`` reads the same path:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        match,
        name,
        node,
        nodes,
        path_phrase,
    )

    route = name("route")
    acted = node("Person", name="a").relationship_to(node("Movie"), "ACTED_IN")
    statement = match(path_phrase(acted, variable=route)).returning(
        route, nodes(route)
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH route = (a:Person)-[:ACTED_IN]->(:Movie) RETURN route, nodes(route)

``nodes()``, ``relationships()`` and ``length()`` take the path; any other function
receives it through ``fn()`` unchecked.

Two named paths may share one ``MATCH`` clause. Each phrase binds its own path, and a
simple segment may refer to a node an earlier pattern in the same clause bound. That
:ref:`reference <reference-a-bound-node>` carries no label:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, name, node, path_phrase

    person = node("Person", name="a")
    acted = person.relationship_to(node("Movie"), "ACTED_IN")
    statement = match(
        path_phrase(acted, variable=name("p")),
        path_phrase(node(name="a").relationship_to(node("Movie"), "ACTED_IN"),
                    variable=name("q")),
    ).returning(name("p"), name("q"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH p = (a:Person)-[:ACTED_IN]->(:Movie),
        q = (a)-[:ACTED_IN]->(:Movie) RETURN p, q

.. _path-phrase:

Trace a path across segments
----------------------------

A path pattern can concatenate a simple pattern, a quantified path pattern and another
simple pattern.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Quantifier,
        Renderer,
        match,
        node,
        path_phrase,
    )

    start = node("Station", name="a")
    link = node("Station").relationship_to(node("Station"), "LINK")
    end = node("Station", name="d")
    statement = match(
        path_phrase(start, link.quantified(Quantifier.between(1, 2)), end)
    ).returning(end["name"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (a:Station) ((:Station)-[:LINK]->(:Station)){1,2} (d:Station)
    RETURN d.`name`

A named node inside a quantified segment is a group variable. A name an earlier clause
bound is not rejected, and Neo4j decides whether that restatement is legal. Leave it
anonymous or give it a fresh name. A simple segment may refer to a node an earlier clause
bound, without a label.

Two simple path patterns cannot sit next to each other. Put them in one chain, or place a
quantified path pattern between them. A node pattern is a simple segment, so a lower bound
of zero can be written with a node segment beside it:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Quantifier,
        Renderer,
        match,
        node,
        path_phrase,
    )

    start = node("Station", name="s")
    optional = (
        node("Station")
        .relationship_to(node("Station"), "LINK")
        .quantified(Quantifier.at_most(1))
    )
    end = node("Station", name="e")
    statement = match(path_phrase(start, optional, end)).returning(end["name"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (s:Station) ((:Station)-[:LINK]->(:Station)){,1} (e:Station)
    RETURN e.`name`

.. _path-selector:

Select which paths a ``MATCH`` returns
--------------------------------------

A path selector decides which paths the pattern returns. ``selector`` takes one, and the
selector comes after the name and before the segments. Every form but ``ALL`` must be the
only pattern of its ``MATCH`` clause.

.. list-table::
   :header-rows: 1

   * - Python
     - Renders
   * - ``shortest(2)``
     - ``SHORTEST 2``
   * - ``shortest(3, groups=True)``
     - ``SHORTEST 3 GROUPS``
   * - ``all_shortest()``
     - ``ALL SHORTEST``
   * - ``any_paths(3)``
     - ``ANY 3``
   * - ``all_paths()``
     - ``ALL``

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Quantifier,
        Renderer,
        match,
        name,
        node,
        path_phrase,
        shortest,
    )

    knows = node("Person", name="a").relationship_to(
        node("Person"), "KNOWS", quantifier=Quantifier.one_or_more()
    )
    statement = match(
        path_phrase(knows, variable=name("p"), selector=shortest(2))
    ).returning(name("p"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH p = SHORTEST 2 (a:Person)-[:KNOWS]->+(:Person) RETURN p

``CREATE`` and ``MERGE`` refuse a path phrase, so neither a name nor a selector reaches a
write clause.

.. _reuse-in-write:

Reuse a bound pattern in a write
--------------------------------

A pattern bound by a ``MATCH`` can be an endpoint of a relationship a ``CREATE`` or
``MERGE`` writes:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    statement = match(person).create(person.relationship_to(movie, "ACTED_IN"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) CREATE (p)-[:ACTED_IN]->(m:Movie)

A write pattern decides reference or declaration from the name alone. A node is a
reference when its name is visible at the clause or was already written earlier in the
same graph pattern. Any other node declares its name. A declaration renders its own labels
and property map. A reference renders the bare name only. Because the decision is lexical,
a repeat inside one ``CREATE`` renders the first occurrence as a declaration and the
second as a reference:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    router = node("Router", name="a")
    peer = node("Router", name="b")
    link = router.relationship_to(peer, "LINK")
    statement = match(router).create(link, link)

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (a:Router) CREATE (a)-[:LINK]->(b:Router), (a)-[:LINK]->(b)

A standalone write pattern follows the same rule. A name the preceding clauses bound is a
reference, so ``match(person).merge(person)`` renders ``MERGE (p)`` rather than
redeclaring the node:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    statement = match(person).merge(person)

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) MERGE (p)

Whether that statement is useful is Neo4j's decision. The library checks the name, not the
identity of the value behind it.

A ``WITH`` that drops a name removes it from the visible set, so a write pattern after
that ``WITH`` declares the name again and writes its labels:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    statement = (
        match(person)
        .with_(person["uid"].alias("uid"))
        .create(person.relationship_to(movie, "LINK"))
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WITH p.uid AS uid CREATE (p:Person)-[:LINK]->(m:Movie)

The second ``(p:Person)`` is a new declaration, not the ``p`` from before the ``WITH``.
That ``WITH`` dropped the name, so the write declares it again with the syntax the node
carries. Keep the variable in the ``WITH`` when the write must reference the earlier
``p``.

In a read pattern, the first occurrence of a name declares the node and a later occurrence
is a reference, so it carries no label. Restating a label on a bound name is rejected when
the statement is built; :ref:`Test a label on a bound node <test-a-bound-node-label>`
shows where a clause ``WHERE`` gives the same rows. In a write pattern, a later occurrence
of a bound name is also a reference and sends only the name, so any labels or property map
on that occurrence are not part of the query. The DSL drops that syntax before Neo4j sees
the statement.

What to watch out for
---------------------

- A node pattern takes an optional label, and a name that cannot be an identifier is
  rejected when the pattern is built. A label on a name the clause already holds is
  rejected too; use an unlabelled reference and :ref:`test the label
  <test-a-bound-node-label>` in ``WHERE``.
- A read pattern may leave the relationship type out (:ref:`untyped relationship
  <untyped-relationship>`). ``CREATE`` and ``MERGE`` require exactly one type. ``CREATE``
  additionally requires a direction, while ``MERGE`` accepts an undirected relationship:
  it matches either direction and creates left to right, as the `MERGE manual
  <https://neo4j.com/docs/cypher-manual/5/clauses/merge/#undirected-relationships>`_
  defines.
- A write pattern decides reference or declaration by name. A name visible at the clause,
  or already written earlier in the same graph pattern, renders as the bare reference, so
  its labels and property map are not sent. A new name declares its labels and property
  map. Endpoint legality is Neo4j's check on the text it receives.
- A name that matches a Cypher keyword, such as ``role``, renders backticked. The
  renderer decides that, so the text stays valid without the caller tracking keywords.
- A group variable is a list. A later ``MATCH`` cannot rebind it, because a pattern
  rejects a group name as an element. A write clause writes the name as a reference, and
  Neo4j rejects an endpoint or update target that holds a list.
- A quantified path pattern cannot nest a quantified relationship. The DSL also rejects
  a name repeated inside one quantified path pattern; Cypher accepts some of those
  forms, the DSL does not, because each inner name becomes one group variable.
- A quantified path pattern with a lower bound of zero needs another segment that always
  matches: a simple segment or a quantified segment with a positive lower bound. The
  minimum is taken over the complete path, and adjacent quantified segments are allowed.
- ``CREATE`` and ``MERGE`` reject both quantified forms. Use a ``MATCH`` to traverse.

With pretty printing on, the layout keeps a group flat while it fits the 120-column width,
so a pattern that fits stays on one line. A path phrase offers a break before each later
segment, a relationship chain before each later relationship, and a ``MATCH`` pattern list
before each later comma item. Each continuation is indented by two spaces per nesting
level of the fragment that owns the break. A top-level ``MATCH`` chain sits at nesting
level 0, so an overflowing chain continues at column 0. A comma list inside that clause
adds one level, so its continuation starts two spaces in. A quantified path pattern writes
its inline predicate after the inner chain with spaces only, so the predicate is not a
break position.
