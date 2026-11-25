Call subqueries
===============

.. meta::
   :description: Explains how to call a subquery, import its variables and use batch
      writes, unions and exists, count or collect expressions

A ``CALL`` subquery runs a query body once for every row the outer query holds at that
point, in its own scope. This library always renders the variable scope clause, so outer
variables enter the body only through it. The names the body returns become available to
the clauses after the call.

The body is written by the call, under a seed scope built from the imports. A body must
stay a builder or a union draft when standalone validation cannot resolve a name it reads.
That can happen when the body reads an import it does not declare and nothing in its own
text accounts for that name, as in the example below. A body that needs no such binding
may also be a finalised ``Statement`` or ``UnionStatement``; the call accepts both. Only
the call knows what it imports.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, name, node

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    body = (
        match(movie)
        .where(movie["title"] == person["favourite"])
        .returning(movie["title"].alias("title"))
    )
    statement = match(person).call(body, imports=("p",)).returning(name("title"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) CALL (p) { MATCH (m:Movie)
        WHERE m.title = p.favourite RETURN m.title AS title } RETURN title

These statements render on one line. Pretty output does not wrap a short statement either:
it keeps a group flat while it fits the remaining 120 columns.

A read pattern inside the body names an imported node with an unlabelled
:ref:`reference <reference-a-bound-node>`, so ``MATCH (p)`` names the node the call
imported. The DSL rejects a label on that occurrence when the body is built; the rule
belongs to the DSL, not to Cypher. To filter the label, add a predicate in Python with
``.where(has_label(name("p"), "Person"))``; that renders as ``WHERE p:Person``. See the
:ref:`label-predicate rules <label-expression-predicate>` for the release floor, which is
higher for a dynamic label in ``has_label()`` than in the pattern. A write pattern treats
an imported name as a bound reference as well and sends only the name, so endpoint
legality is Neo4j's check on that rendered reference.

A body that ends in ``RETURN`` is a returning subquery: its output rows become the rows
after the call. A body that ends in a write clause is a unit subquery: it changes the
graph without changing the number of rows.

Import all, some or no variables
--------------------------------

``imports`` names the outer variables the body receives. ``import_all=True`` renders
``(*)`` and passes every outer variable in. An omitted ``imports`` renders ``()`` and
passes nothing, so the body is independent of the outer row.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, call, match, name, node

    person = node("Person", name="p")
    team = node("Team", name="t")
    player = node("Player", name="pl")
    body = match(player).returning(player["name"].alias("player"))

    every = (
        match(person, team)
        .call(body, import_all=True)
        .returning(name("player"))
    )
    none = call(body).returning(name("player"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(every).cypher)
    print(renderer.render(none).cypher)

.. code-block:: cypher

    MATCH (p:Person), (t:Team)
    CALL (*) { MATCH (pl:Player) RETURN pl.`name` AS player } RETURN player
    CALL () { MATCH (pl:Player) RETURN pl.`name` AS player } RETURN player

The imports are plain variable names. Aliases are not part of the scope clause, and an
import must be bound by the clauses in front of the call.

Keep rows the subquery drops
----------------------------

``optional_call`` renders ``OPTIONAL CALL``. When the body produces no rows for an
incoming row, that row survives with ``null`` bindings for the returned names, the same
way ``OPTIONAL MATCH`` keeps a row without a match.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, name, node

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    body = (
        match(movie)
        .where(movie["title"] == person["favourite"])
        .returning(movie["title"].alias("title"))
    )
    statement = (
        match(person)
        .optional_call(body, imports=("p",))
        .returning(name("title"))
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) OPTIONAL CALL (p) { MATCH (m:Movie)
        WHERE m.title = p.favourite RETURN m.title AS title } RETURN title

Write in batches
----------------

``in_transactions`` appends ``IN TRANSACTIONS`` and runs the body in separate inner
transactions. It defaults to ``False`` and renders no modifier. Pass ``True`` for the
bare modifier, or a positive integer literal, a parameter or an expression to set the
input rows per transaction with ``OF ... ROWS``. The server uses 1000 rows when the
modifier carries no row count.

Neo4j requires the row count to evaluate to a positive integer without referring to
query variables or reading the graph. A row count that breaks either rule can fail
semantic checking before execution, so a statement that renders is not proof that a
server accepts it. The transactions manual linked below states both constraints.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, create, fn, name, node, unwind

    body = create(node("Clone", properties={"uid": name("item")}))
    statement = (
        unwind(fn("range", 1, 100_000), name("item"))
        .call(body, imports=("item",), in_transactions=5_000)
        .returning(name("item"))
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    UNWIND range(1, 100000) AS item
    CALL (item) { CREATE (:Clone {uid: item}) }
    IN TRANSACTIONS OF 5000 ROWS RETURN item

The example writes 100,000 clones in twenty transactions of 5,000 rows.

A server runs ``IN TRANSACTIONS`` only in an implicit transaction, so driver users send
these statements outside an explicit transaction. That is an execution concern: the
library renders the text and checks nothing about the transaction it will run in.

The builder has no concurrency, error-handling or status options. Full server semantics,
including what a failure rolls back, are not certified by this library. The
`CALL subqueries in transactions manual
<https://neo4j.com/docs/cypher-manual/5/subqueries/subqueries-in-transactions/>`_ states
the server rules.

Process a UNION
---------------

``union`` returns a draft, and a draft is a valid call body. This is how a query keeps
processing rows after a ``UNION``.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, call, match, name, node, union

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    left = match(person).returning(person["uid"].alias("uid"))
    right = match(movie).returning(movie["uid"].alias("uid"))
    statement = call(union(left, right)).returning(name("uid"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CALL () { MATCH (p:Person) RETURN p.uid AS uid
    UNION MATCH (m:Movie) RETURN m.uid AS uid } RETURN uid

What the library checks
-----------------------

- An import must name a variable the clauses in front of the call bind.
- Named imports and ``import_all`` cannot be combined.
- A body must end in ``RETURN``, a write clause, or a ``CALL`` that exports no explicitly
  known name.
- A returning body cannot bind a name the outer query already holds. Rename the returned
  value instead.
- A ``WITH`` inside the body cannot rebind an imported name to another value. Passing it
  through unchanged is allowed. An ``UNWIND`` target is not checked against the import
  set.
- A statement may end with a subquery call when the body states no export name. A
  ``RETURN`` of an item that states a name exports it, so that body needs a clause after
  the call.

The unit-subquery test reads the export names the final ``RETURN`` states, not whether the
body has a ``RETURN`` at all. ``returning(lit(1))`` states no name, so a call with that
body can end the statement. ``returning(lit(1).alias("a"))`` states ``a`` and needs a
consumer. Cypher still decides whether a returning subquery may stand alone, and the
server rejects the statement if it may not.

Cypher 5 requires a ``WITH`` between a write clause and a following ``MATCH``,
``UNWIND`` or ``CALL``. The
`WITH manual <https://neo4j.com/docs/cypher-manual/current/clauses/with/>`_ states that
Cypher 25 no longer requires it. The library does not model query parts, so it renders the
sequence without a boundary in either language mode and leaves the rule to the server.

Imported names stay readable after a body ``WITH`` that drops them, because the seed
records them as outer bindings. A name the body declared itself is dropped by that
``WITH``, as usual. A body ``WITH`` that binds an imported name to a new value is rejected
by the rule above. The DSL rejects a label on an enclosing name, so a read pattern cannot
shadow one: it refers to that name without a label. Test the label with ``has_label()`` in
``WHERE`` instead. A write pattern treats the imported name as a bound reference and sends
only the name.

.. _exists-subquery:

Test whether a subquery matches
-------------------------------

``exists`` builds an ``EXISTS { ... }`` subquery expression. Its value is a predicate, so
it filters in ``WHERE``, projects in ``RETURN`` and combines with ``&``, ``|``, ``^`` and
``~``. Unlike a ``CALL`` subquery, the body reads the enclosing scope without a scope
clause, because ``Scope.correlated()`` copies the visible names into the body's scope. The
names the body binds stay inside the expression. For a chain that only references names
the outer query already binds, :ref:`path pattern expressions <path-pattern-expression>`
are the concise form without a body.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, exists, match, node, param

    person = node("Person", name="p")
    dog = node("Dog", name="d")
    walked = match(node(name="p").relationship_to(dog, "HAS_DOG")).where(
        dog["name"] == param("dog_name")
    )
    statement = match(person).where(exists(walked)).returning(person["name"])

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE EXISTS { MATCH (p)-[:HAS_DOG]->(d:Dog)
        WHERE d.`name` = $dog_name } RETURN p.`name`

A pattern element is accepted where the body is one pattern, and the rendered text names
the ``MATCH`` keyword. A final ``RETURN`` in the body is optional and its columns are
discarded: ``EXISTS`` tests only whether the body produces a row. A union body follows the
rule the ``UNION`` builder applies to branches.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, exists, match, node

    person = node("Person", name="p")
    keeps_dog = exists(node(name="p").relationship_to(node("Dog"), "HAS_DOG"))
    statement = match(person).returning(person["name"], keeps_dog.alias("keeps_dog"))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN p.`name`,
        EXISTS { MATCH (p)-[:HAS_DOG]->(:Dog) } AS keeps_dog

The library applies four rules to this construct:

- A body ``WITH`` keeps the enclosing names visible, because the nested scope records them
  as outer bindings. A name the body declared itself is dropped by that ``WITH``, as
  usual. Carry a body variable through the ``WITH`` when a later body clause needs it.
- The names the body binds do not become available outside the expression.
- The body reads the names it binds itself and the names the enclosing query has bound.
  Where the library knows the enclosing clause's names, a name it has not bound gets the
  usual ``not in scope`` rejection.
- A body pattern that names an enclosing node is an unlabelled reference. A label on that
  name is rejected, so a body cannot restate an enclosing node as a new labelled element.

The library does not reject a writing body for ``EXISTS``. Cypher defines which bodies
each subquery expression accepts, and a ``CREATE`` inside ``EXISTS`` renders and is
rejected by the server.

.. _count-subquery:

Count the rows of a subquery
----------------------------

``count_subquery`` builds a ``COUNT { ... }`` subquery expression. Its value is an
integer, so it compares in ``WHERE``, projects in ``RETURN`` and assigns in ``SET``.
The body is a read query that sees the enclosing scope without a scope clause, and a
final ``RETURN`` is optional: its columns are discarded, because the value is the
number of rows.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        count_subquery,
        lit,
        match,
        node,
    )

    person = node("Person", name="p")
    walked = match(node(name="p").relationship_to(node("Dog"), "HAS_DOG"))
    statement = (
        match(person)
        .where(count_subquery(walked) > lit(1))
        .returning(person["name"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE COUNT { MATCH (p)-[:HAS_DOG]->(:Dog) } > 1
    RETURN p.`name`

A pattern element is accepted where the body is one pattern, and the rendered text
names the ``MATCH`` keyword, as ``exists`` does. The manual's form without the keyword
is not produced.

A union body is checked for one shape rule. A ``UNION ALL`` body without ``RETURN`` is
accepted, because counting rows does not need columns. A plain ``UNION`` body needs
``RETURN`` in every branch, because duplicate removal does. The scope rules are the ones
``EXISTS`` follows above.

.. _collect-subquery:

Collect a subquery into a list
------------------------------

``collect_subquery`` builds a ``COLLECT { ... }`` subquery expression. Its value is a
list with one element per body row. Every branch must end in a ``RETURN`` with exactly one
expression, so a body without one is rejected when the expression is built. The body sees
the enclosing scope without a scope clause, like the other subquery expressions.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        collect_subquery,
        in_,
        lit,
        match,
        node,
    )

    person = node("Person", name="p")
    dog = node("Dog", name="d")
    dogs = match(node(name="p").relationship_to(dog, "HAS_DOG")).returning(dog["name"])
    statement = (
        match(person)
        .where(in_(lit("Ozzy"), collect_subquery(dogs)))
        .returning(person["name"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE 'Ozzy' IN COLLECT { MATCH (p)-[:HAS_DOG]->(d:Dog)
        RETURN d.`name` } RETURN p.`name`

The column check is syntactic. ``RETURN *`` is one expression and passes, although it
expands to every column in scope at run time. Neo4j decides whether the body produces the
one column ``COLLECT`` needs, and the library does not attempt that check.

Calling procedures
------------------

A procedure call is a whole clause built with ``call_procedure``, not a subquery: it
invokes a stored procedure by name and binds the columns it yields. :doc:`procedures`
documents the call, its :ref:`yield items <procedure-yield>` and the filter after them.
