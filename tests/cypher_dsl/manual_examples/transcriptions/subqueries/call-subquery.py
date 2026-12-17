"""Public-DSL transcriptions for the CALL subquery page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/subqueries/call-subquery.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import (
    Builder,
    Statement,
    asc,
    assign,
    asterisk,
    call,
    count,
    create,
    desc,
    fn,
    label,
    lit,
    match,
    name,
    node,
    optional_match,
    raw,
    returning,
    set_labels,
    size,
    union,
    unwind,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the teams, players and debts the CALL subquery examples query."""
    team_a = node("Team", name="teamA", properties={"name": "Team A"})
    team_b = node("Team", name="teamB", properties={"name": "Team B"})
    team_c = node("Team", name="teamC", properties={"name": "Team C"})
    player_a = node("Player", name="playerA", properties={"name": "Player A", "age": 21})
    player_b = node("Player", name="playerB", properties={"name": "Player B", "age": 23})
    player_c = node("Player", name="playerC", properties={"name": "Player C", "age": 19})
    player_d = node("Player", name="playerD", properties={"name": "Player D", "age": 30})
    player_e = node("Player", name="playerE", properties={"name": "Player E", "age": 25})
    player_f = node("Player", name="playerF", properties={"name": "Player F", "age": 35})
    return create(
        team_a,
        team_b,
        team_c,
        player_a,
        player_b,
        player_c,
        player_d,
        player_e,
        player_f,
        player_a.relationship_to(team_a, "PLAYS_FOR"),
        player_b.relationship_to(team_a, "PLAYS_FOR"),
        player_d.relationship_to(team_b, "PLAYS_FOR"),
        player_e.relationship_to(team_c, "PLAYS_FOR"),
        player_f.relationship_to(team_c, "PLAYS_FOR"),
        team_a.relationship_to(team_b, "OWES", properties={"dollars": 1500}),
        team_a.relationship_to(team_b, "OWES", properties={"dollars": 3000}),
        team_b.relationship_to(team_c, "OWES", properties={"dollars": 1700}),
        team_c.relationship_to(team_b, "OWES", properties={"dollars": 5000}),
    ).build()


def subquery_returns_constant() -> Statement:
    """Call a body that returns one constant for every unwound row."""
    inner = returning(lit("hello").alias("innerReturn"))
    return unwind(lit([0, 1, 2]), name("x")).call(inner).returning(name("innerReturn")).build()


def subquery_increments_player_age() -> Statement:
    """Call a body once per row that increments one player's age."""
    player = node("Player", name="p", properties={"name": "Player A"})
    inner = match(player).set_(assign(player["age"], player["age"] + 1)).returning(player["age"].alias("newAge"))
    outer_player = node("Player", name="p", properties={"name": "Player A"})
    return (
        unwind(lit([1, 2, 3]), name("x"))
        .call(inner)
        .match(outer_player)
        .returning(name("x").alias("iteration"), name("newAge"), outer_player["age"].alias("totalAge"))
        .build()
    )


def subquery_collects_players_per_team() -> Statement:
    """Call a body that collects one team's players."""
    team = node("Team", name="t")
    inner = match(node("Player", name="p").relationship_to(node(name="t"), "PLAYS_FOR")).returning(
        fn("collect", name("p")).alias("players")
    )
    return match(team).call(inner, imports=("t",)).returning(name("t").alias("team"), name("players")).build()


def subquery_rates_players_per_row() -> Statement:
    """Call a body that writes a random rating and keeps one rated row."""
    imported_player = node(name="p")
    inner = (
        with_(fn("rand").alias("random"))
        .set_(assign(imported_player["rating"], name("random")))
        .returning(imported_player["name"].alias("playerName"), imported_player["rating"].alias("rating"))
    )
    player = node("Player", name="p")
    team = node("Team", name="t")
    return (
        match(player, team)
        .call(inner, imports=("p",))
        .returning(name("playerName"), name("rating"), name("t").alias("team"))
        .order_by(name("rating"))
        .limit(1)
        .build()
    )


def subquery_updates_all_timestamps() -> Statement:
    """Call a body that imports every outer name and stamps both nodes."""
    imported_player = node(name="p")
    imported_team = node(name="t")
    inner = (
        Builder()
        .set_(assign(imported_player["lastUpdated"], fn("timestamp")))
        .set_(assign(imported_team["lastUpdated"], fn("timestamp")))
    )
    player = node("Player", name="p")
    team = node("Team", name="t")
    return (
        match(player, team)
        .call(inner, import_all=True)
        .returning(
            player["name"].alias("playerName"),
            player["lastUpdated"].alias("playerUpdated"),
            team["name"].alias("teamName"),
            team["lastUpdated"].alias("teamUpdated"),
        )
        .limit(1)
        .build()
    )


def subquery_counts_players() -> Statement:
    """Call a body that counts every player once for each team."""
    team = node("Team", name="t")
    inner = match(node("Player", name="p")).returning(count(name("p")).alias("totalPlayers"))
    return match(team).call(inner).returning(count(name("t")).alias("totalTeams"), name("totalPlayers")).build()


def subquery_without_scope_clause() -> Statement:
    """Call a body that counts every player for each team without a scope clause."""
    team = node("Team", name="t")
    inner = match(node("Player", name="p")).returning(count(name("p")).alias("totalPlayers"))
    return match(team).call(inner).returning(count(name("t")).alias("totalTeams"), name("totalPlayers")).build()


def subquery_implicit_import() -> Statement:
    """Call a body that imports one team through its own WITH clause."""
    team = node("Team", name="t")
    inner = (
        with_(name("t"))
        .match(node("Player", name="p").relationship_to(node(name="t"), "PLAYS_FOR"))
        .returning(fn("collect", name("p")).alias("players"))
    )
    return match(team).call(inner, imports=("t",)).returning(name("t").alias("teams"), name("players")).build()


def subquery_repeats_the_import() -> Statement:
    """Call a body that repeats its imported list across two WITH clauses."""
    lists = lit([[1, 2], [1, 2, 3, 4], [1, 2, 3, 4, 5]])
    inner = with_(name("l")).with_(name("l")).where(size(name("l")) > 2).returning(name("l").alias("largeLists"))
    return unwind(lists, name("l")).call(inner, imports=("l",)).returning(name("largeLists")).build()


def subquery_rebinds_import() -> Statement:
    """Call a body that rebinds its imported name to a new value."""
    inner = (
        with_(lit("New team").alias("t"))
        .match(node("Player", name="p").relationship_to(node(name="t"), "PLAYS_FOR"))
        .returning(fn("collect", name("p")).alias("players"))
    )
    return (
        match(node("Team", name="t"))
        .call(inner, imports=("t",))
        .returning(name("t").alias("team"), name("players"))
        .build()
    )


def subquery_redeclares_outer_name() -> Statement:
    """Call a body that returns a name the outer query already holds."""
    inner = returning(lit(1).alias("t"))
    return match(node("Team", name="t")).call(inner).returning(name("t")).build()


def subquery_imports_in_both_union_branches() -> Statement:
    """Call a union body that imports the same name in each branch."""
    team_name = name("teamName")
    players = (
        with_(team_name)
        .match(node("Player", name="p").relationship_to(node(name="t", properties={"name": team_name}), "PLAYS_FOR"))
        .returning(name("p")["name"].alias("associatedName"), lit("Player").alias("relationshipType"))
    )
    owed = (
        with_(team_name)
        .match(node(name="t", properties={"name": team_name}).relationship_to(node("Team", name="other"), "OWES"))
        .returning(name("other")["name"].alias("associatedName"), lit("Owed Team").alias("relationshipType"))
    )
    return (
        with_(lit("Team A").alias("teamName"))
        .call(union(players, owed), imports=("teamName",))
        .returning(name("teamName"), name("associatedName"), name("relationshipType"))
        .build()
    )


def subquery_returns_team_per_player() -> Statement:
    """Call a body that returns each player's team."""
    player = node("Player", name="p")
    inner = match(node(name="p").relationship_to(node("Team", name="team"), "PLAYS_FOR")).returning(name("team"))
    return (
        match(player)
        .call(inner, imports=("p",))
        .returning(player["name"].alias("playerName"), name("team")["name"].alias("team"))
        .build()
    )


def subquery_returns_team_name_per_player() -> Statement:
    """Call a body that returns the name of each player's team."""
    player = node("Player", name="p")
    inner = match(node(name="p").relationship_to(node("Team", name="team"), "PLAYS_FOR")).returning(
        name("team")["name"].alias("team")
    )
    return match(player).call(inner, imports=("p",)).returning(player["name"].alias("playerName"), name("team")).build()


def optional_subquery_returns_team_per_player() -> Statement:
    """Call a body optionally that returns each player's team."""
    player = node("Player", name="p")
    inner = match(node(name="p").relationship_to(node("Team", name="team"), "PLAYS_FOR")).returning(name("team"))
    return (
        match(player)
        .optional_call(inner, imports=("p",))
        .returning(player["name"].alias("playerName"), name("team")["name"].alias("team"))
        .build()
    )


def subquery_marks_older_player() -> Statement:
    """Call a body that relinks a linked list of players by age."""
    player = node("Player", name="player")
    next_player = node(label("Player") & ~label("ListHead"), name="nextPlayer")
    current = node("ListHead", name="current")
    inner = (
        match(current)
        .remove(set_labels(name("current"), "ListHead"))
        .set_(set_labels(name("nextPlayer"), "ListHead"))
        .create(node(name="current").relationship_to(node(name="nextPlayer"), "IS_YOUNGER_THAN"))
        .returning(name("current").alias("from"), name("nextPlayer").alias("to"))
    )
    return (
        match(player)
        .with_(player)
        .order_by(asc(player["age"]))
        .limit(1)
        .set_(set_labels(player, "ListHead"))
        .with_(raw("*"))
        .match(next_player)
        .with_(next_player)
        .order_by(asc(next_player["age"]))
        .call(inner, imports=("nextPlayer",))
        .returning(
            name("from")["name"].alias("name"),
            name("from")["age"].alias("age"),
            name("to")["name"].alias("closestOlderName"),
            name("to")["age"].alias("closestOlderAge"),
        )
        .build()
    )


def subquery_unions_two_extremes() -> Statement:
    """Call a union body that returns the youngest and the oldest player."""
    youngest = match(node("Player", name="p")).returning(name("p")).order_by(asc(name("p")["age"])).limit(1)
    oldest = match(node("Player", name="p")).returning(name("p")).order_by(desc(name("p")["age"])).limit(1)
    return (
        call(union(youngest, oldest))
        .returning(name("p")["name"].alias("playerName"), name("p")["age"].alias("age"))
        .build()
    )


def subquery_nets_debts_between_teams() -> Statement:
    """Call a union body that nets each team's debts in both directions."""
    owed = optional_match(node(name="t").relationship_to(node("Team", name="other"), "OWES", name="o")).returning(
        (name("o")["dollars"] * -1).alias("moneyOwed")
    )
    owing = optional_match(node(name="other").relationship_to(node(name="t"), "OWES", name="o")).returning(
        name("o")["dollars"].alias("moneyOwed")
    )
    team = node("Team", name="t")
    return (
        match(team)
        .call(union(owed, owing, all=True), imports=("t",))
        .returning(team["name"].alias("team"), fn("sum", name("moneyOwed")).alias("amountOwed"))
        .order_by(desc(name("amountOwed")))
        .build()
    )


def subquery_sums_debts_per_team() -> Statement:
    """Call a body that sums what one team owes each other team."""
    team = node("Team", name="t")
    inner = match(node(name="t").relationship_to(node("Team", name="t2"), "OWES", name="o")).returning(
        fn("sum", name("o")["dollars"]).alias("owedAmount"),
        name("t2")["name"].alias("owedTeam"),
    )
    return (
        match(team)
        .call(inner, imports=("t",))
        .returning(team["name"].alias("owingTeam"), name("owedAmount"), name("owedTeam"))
        .build()
    )


def subquery_creates_people() -> Statement:
    """Call a body that unwinds a range and creates one person per row."""
    player = node("Player", name="p")
    inner = unwind(fn("range", 1, 3), name("i")).create(node("Person", properties={"name": player["name"]}))
    return match(player).call(inner, imports=("p",)).returning(count(asterisk())).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "subqueries/call-subquery#setup_example_graph": setup_example_graph,
    "subqueries/call-subquery#subquery_returns_constant": subquery_returns_constant,
    "subqueries/call-subquery#subquery_increments_player_age": subquery_increments_player_age,
    "subqueries/call-subquery#subquery_collects_players_per_team": subquery_collects_players_per_team,
    "subqueries/call-subquery#subquery_rates_players_per_row": subquery_rates_players_per_row,
    "subqueries/call-subquery#subquery_updates_all_timestamps": subquery_updates_all_timestamps,
    "subqueries/call-subquery#subquery_counts_players": subquery_counts_players,
    "subqueries/call-subquery#subquery_without_scope_clause": subquery_without_scope_clause,
    "subqueries/call-subquery#subquery_rebinds_import": subquery_rebinds_import,
    "subqueries/call-subquery#subquery_redeclares_outer_name": subquery_redeclares_outer_name,
    "subqueries/call-subquery#subquery_implicit_import": subquery_implicit_import,
    "subqueries/call-subquery#subquery_repeats_the_import": subquery_repeats_the_import,
    "subqueries/call-subquery#subquery_imports_in_both_union_branches": subquery_imports_in_both_union_branches,
    "subqueries/call-subquery#subquery_returns_team_per_player": subquery_returns_team_per_player,
    "subqueries/call-subquery#subquery_returns_team_name_per_player": subquery_returns_team_name_per_player,
    "subqueries/call-subquery#optional_subquery_returns_team_per_player": optional_subquery_returns_team_per_player,
    "subqueries/call-subquery#subquery_marks_older_player": subquery_marks_older_player,
    "subqueries/call-subquery#subquery_unions_two_extremes": subquery_unions_two_extremes,
    "subqueries/call-subquery#subquery_nets_debts_between_teams": subquery_nets_debts_between_teams,
    "subqueries/call-subquery#subquery_sums_debts_per_team": subquery_sums_debts_per_team,
    "subqueries/call-subquery#subquery_creates_people": subquery_creates_people,
}
