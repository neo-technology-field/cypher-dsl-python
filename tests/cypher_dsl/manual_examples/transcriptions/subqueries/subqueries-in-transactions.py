"""Public-DSL transcriptions for the IN TRANSACTIONS page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/subqueries/subqueries-in-transactions.json``; these transcriptions do not restate
it. Statements that load from a file, select a database with ``USE``, or administer the
server have no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Builder,
    InTransactions,
    OnError,
    RetryOnError,
    Statement,
    assign,
    create,
    fn,
    lit,
    match,
    merge,
    name,
    node,
    param,
    unwind,
)


def _delete_every_node(in_transactions: InTransactions) -> Statement:
    """Call a body that detaches and deletes each imported node."""
    body = Builder().detach_delete(name("n"))
    return match(node(name="n")).call(body, imports=("n",), in_transactions=in_transactions).build()


def _person_per_row(in_transactions: InTransactions) -> Builder:
    """Call a body that creates a person holding the row's quotient and returns it."""
    i = name("i")
    body = create(node("Person", name="n", properties={"num": 100 / i})).returning(name("n"))
    return unwind(lit([1, 0, 2, 4]), name("i")).call(body, imports=("i",), in_transactions=in_transactions)


def _merge_users(in_transactions: InTransactions) -> Statement:
    """Call a body that merges one user per row and stamps the creation time."""
    i = name("i")
    user = node("User", name="u", properties={"id": i})
    body = merge(user).on_create(assign(user["created"], fn("timestamp")))
    return unwind(fn("range", 1, 100), name("i")).call(body, imports=("i",), in_transactions=in_transactions).build()


def _clear_graph() -> Statement:
    """Match every node and delete it with its relationships."""
    n = node(name="n")
    return match(n).detach_delete(n).build()


def delete_every_node() -> Statement:
    """Delete every node in the server's default batches."""
    return _delete_every_node(InTransactions())


def delete_every_node_of_two_rows() -> Statement:
    """Delete every node in batches of two rows."""
    return _delete_every_node(InTransactions(rows=2))


def delete_labelled_nodes_above_threshold() -> Statement:
    """Delete each labelled node whose property exceeds a literal, in default batches."""
    n = node("Label", name="n")
    body = Builder().detach_delete(name("n"))
    return match(n).where(n["prop"] > 100).call(body, imports=("n",), in_transactions=InTransactions()).build()


def create_person_per_row_of_four() -> Statement:
    """Create one unlabelled person per row in two-row batches and keep the row index."""
    i = name("i")
    body = create(node("Person", properties={"num": 100 / i}))
    return (
        unwind(lit([4, 2, 1, 0]), name("i"))
        .call(body, imports=("i",), in_transactions=InTransactions(rows=2))
        .returning(name("i"))
        .build()
    )


def read_person_number() -> Statement:
    """Read the numeric property the failed batches left behind."""
    person = node("Person", name="e")
    return match(person).returning(person["num"]).build()


def continue_after_one_row_batches() -> Statement:
    """Create a person per row in single-row batches and continue after a failure."""
    return _person_per_row(InTransactions(rows=1, on_error=OnError.CONTINUE)).returning(name("n")["num"]).build()


def continue_after_two_row_batches() -> Statement:
    """Create a person per row in two-row batches and continue after a failure."""
    return _person_per_row(InTransactions(rows=2, on_error=OnError.CONTINUE)).returning(name("n")["num"]).build()


def break_after_one_row_batches() -> Statement:
    """Create a person per row in single-row batches and stop after a failure."""
    return _person_per_row(InTransactions(rows=1, on_error=OnError.BREAK)).returning(name("n")["num"]).build()


def break_after_two_row_batches() -> Statement:
    """Create a person per row in two-row batches and stop after a failure."""
    return _person_per_row(InTransactions(rows=2, on_error=OnError.BREAK)).returning(name("n")["num"]).build()


def fail_after_one_row_batches() -> Statement:
    """Create a person per row in single-row batches and raise on a failure."""
    return _person_per_row(InTransactions(rows=1, on_error=OnError.FAIL)).returning(name("n")["num"]).build()


def retry_merge_users() -> Statement:
    """Merge users in default batches, retrying a transient failure without a limit."""
    return _merge_users(InTransactions(on_error=RetryOnError()))


def retry_merge_users_for_seconds() -> Statement:
    """Merge users and retry a failed batch for 2.5 seconds."""
    return _merge_users(InTransactions(on_error=RetryOnError(for_seconds=lit(2.5))))


def retry_merge_users_for_parameter_seconds() -> Statement:
    """Merge users and retry a failed batch for the duration held by a parameter."""
    return _merge_users(InTransactions(on_error=RetryOnError(for_seconds=param("duration"))))


def retry_then_continue() -> Statement:
    """Merge users, retry for a second, then continue with the remaining batches."""
    return _merge_users(InTransactions(on_error=RetryOnError(for_seconds=1, then=OnError.CONTINUE)))


def retry_then_break() -> Statement:
    """Merge users, retry for a second, then stop the call."""
    return _merge_users(InTransactions(on_error=RetryOnError(for_seconds=1, then=OnError.BREAK)))


def retry_then_fail() -> Statement:
    """Merge users, retry for a second, then raise."""
    return _merge_users(InTransactions(on_error=RetryOnError(for_seconds=1, then=OnError.FAIL)))


def continue_and_report_status() -> Statement:
    """Create a person per row in single-row batches, continue, and return the status."""
    return (
        _person_per_row(InTransactions(rows=1, on_error=OnError.CONTINUE, report_status="s"))
        .returning(name("n")["num"], name("s"))
        .build()
    )


def break_and_report_status() -> Statement:
    """Create a person per row in single-row batches, stop, and return the status fields."""
    return (
        _person_per_row(InTransactions(rows=1, on_error=OnError.BREAK, report_status="s"))
        .returning(
            name("n")["num"],
            name("s")["started"],
            name("s")["committed"],
            name("s")["errorMessage"],
        )
        .build()
    )


def clear_graph_before_csv_example() -> Statement:
    """Delete every node and relationship before the CSV loading example."""
    return _clear_graph()


def clear_graph_before_movie_constraint() -> Statement:
    """Delete every node and relationship before the movie constraint is dropped."""
    return _clear_graph()


def clear_graph_before_title_constraint() -> Statement:
    """Delete every node and relationship before the title constraint is dropped."""
    return _clear_graph()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "subqueries/subqueries-in-transactions#delete_every_node": delete_every_node,
    "subqueries/subqueries-in-transactions#delete_labelled_nodes_above_threshold": (
        delete_labelled_nodes_above_threshold
    ),
    "subqueries/subqueries-in-transactions#delete_every_node_of_two_rows": delete_every_node_of_two_rows,
    "subqueries/subqueries-in-transactions#create_person_per_row_of_four": create_person_per_row_of_four,
    "subqueries/subqueries-in-transactions#read_person_number": read_person_number,
    "subqueries/subqueries-in-transactions#continue_after_one_row_batches": continue_after_one_row_batches,
    "subqueries/subqueries-in-transactions#continue_after_two_row_batches": continue_after_two_row_batches,
    "subqueries/subqueries-in-transactions#break_after_one_row_batches": break_after_one_row_batches,
    "subqueries/subqueries-in-transactions#break_after_two_row_batches": break_after_two_row_batches,
    "subqueries/subqueries-in-transactions#fail_after_one_row_batches": fail_after_one_row_batches,
    "subqueries/subqueries-in-transactions#retry_merge_users": retry_merge_users,
    "subqueries/subqueries-in-transactions#retry_merge_users_for_seconds": retry_merge_users_for_seconds,
    "subqueries/subqueries-in-transactions#retry_merge_users_for_parameter_seconds": (
        retry_merge_users_for_parameter_seconds
    ),
    "subqueries/subqueries-in-transactions#retry_then_continue": retry_then_continue,
    "subqueries/subqueries-in-transactions#retry_then_break": retry_then_break,
    "subqueries/subqueries-in-transactions#retry_then_fail": retry_then_fail,
    "subqueries/subqueries-in-transactions#continue_and_report_status": continue_and_report_status,
    "subqueries/subqueries-in-transactions#break_and_report_status": break_and_report_status,
    "subqueries/subqueries-in-transactions#clear_graph_before_csv_example": clear_graph_before_csv_example,
    "subqueries/subqueries-in-transactions#clear_graph_before_movie_constraint": (clear_graph_before_movie_constraint),
    "subqueries/subqueries-in-transactions#clear_graph_before_title_constraint": (clear_graph_before_title_constraint),
}
