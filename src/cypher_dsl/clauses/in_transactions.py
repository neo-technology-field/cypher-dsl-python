"""The IN TRANSACTIONS modifier of a CALL subquery."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression, ExpressionInput, coerce_expression
from cypher_dsl.expressions.functions import Asterisk
from cypher_dsl.fragment import Group, Indented, Line, Name, Text, concat, join
from cypher_dsl.literals import validate_name

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope


class DisjointBy(Enum):
    """The keyword forms of the DISJOINT BY transaction option."""

    AUTO = "AUTO"
    NONE = "NONE"


class OnError(Enum):
    """
    What a failing inner transaction does to the batches that follow it.

    ``CONTINUE`` skips the failed batch and runs the remaining ones. ``BREAK`` stops
    scheduling new batches and keeps the output rows already produced, with null inner
    results for the failed and skipped batches. ``FAIL`` stops the call and raises.

    Whatever the mode, a batch that committed is not rolled back and a failed batch rolls
    back in full. Under concurrent batches, stopping or rolling back a batch that is
    already running is not guaranteed, so those batches may still commit. Where
    ``REPORT STATUS`` is eligible, the status, not the row order, identifies the batches
    that committed.

    A retry that reaches its time limit uses its ``then`` policy, which is ``FAIL`` when it
    states none.
    """

    CONTINUE = "CONTINUE"
    BREAK = "BREAK"
    FAIL = "FAIL"


@dataclass(frozen=True, slots=True, eq=False)
class RetryOnError:
    """
    The retry error policy, with an optional limit and fallback.

    Neo4j retries a batch only when it fails with a transient error, waiting longer between
    attempts. ``for_seconds`` writes ``FOR <expression> SECONDS`` and sets the time limit
    for one batch; zero allows a single retry. It is rendered, not evaluated, so Neo4j
    decides whether the value is a legal time limit. ``then`` writes the policy applied when
    the limit is reached; an omitted fallback is the server's ``FAIL``.

    The value is immutable, is not a syntax node, and compares by identity. Its duration
    operand appears in `InTransactions.children` in render order.
    """

    for_seconds: Expression | None
    then: OnError | None

    def __init__(self, for_seconds: ExpressionInput | None = None, then: OnError | None = None) -> None:
        seconds = None if for_seconds is None else _coerce_value_operand(for_seconds, "for_seconds")
        object.__setattr__(self, "for_seconds", seconds)
        object.__setattr__(self, "then", None if then is None else _require_on_error(then))

    def _build_fragment(self, scope: Scope, writer: CypherWriter) -> CypherFragment:
        """Write the retry policy and record the release that introduced it."""
        writer.state.require("ON ERROR RETRY", (2025, 3))
        parts: list[CypherFragment] = [Text("ON ERROR RETRY")]
        if self.for_seconds is not None:
            seconds = writer.expression()
            self.for_seconds.build_cypher(scope, seconds)
            parts.extend((Text(" FOR "), seconds.finish(), Text(" SECONDS")))
        if self.then is not None:
            parts.append(Text(f" THEN {self.then.value}"))
        return concat(*parts)


class InTransactions(AstNode):
    """
    The transaction modifier of a CALL subquery.

    ``rows`` writes ``OF ... ROWS`` and defaults to no row count, so the server default
    applies. ``concurrency`` accepts a boolean or a count. ``True`` writes ``CONCURRENT``
    without a count, ``False`` adds no concurrency keyword, and any other value writes its
    count before ``CONCURRENT`` as the maximum number of batches that may run at once.
    ``on_error`` writes the failure policy: one of the `OnError` modes or a
    `RetryOnError`. ``report_status`` writes ``REPORT STATUS AS <name>`` and binds that
    name in the scope after the call, so the status cannot be used inside the body and the
    call no longer finalises a statement on its own.

    ``disjoint_by`` writes ``DISJOINT BY (<key>, ...)`` and accepts a non-empty tuple of
    key expressions, or ``DisjointBy.AUTO`` and ``DisjointBy.NONE``. It requires the
    concurrent form, so a literal ``False`` for ``concurrency`` raises `DslError`. The keys
    are built against the names the call imports, not the outer scope, the body or the
    status.

    When ``report_status`` is set to a name, ``on_error`` must be ``OnError.CONTINUE``,
    ``OnError.BREAK``, or a `RetryOnError` whose ``then`` is one of those modes. Neo4j
    checks the evaluated counts and duration.
    """

    rows: Expression | None
    concurrency: bool | Expression
    report_status: str | None
    on_error: OnError | RetryOnError | None
    disjoint_by: tuple[Expression, ...] | DisjointBy | None

    __slots__ = ("rows", "concurrency", "report_status", "on_error", "disjoint_by")

    def __init__(
        self,
        rows: ExpressionInput | None = None,
        concurrency: bool | ExpressionInput = False,
        report_status: str | None = None,
        on_error: OnError | RetryOnError | None = None,
        disjoint_by: tuple[ExpressionInput, ...] | DisjointBy | None = None,
    ) -> None:
        self.rows = None if rows is None else _coerce_value_operand(rows, "rows")
        self.concurrency = (
            concurrency if isinstance(concurrency, bool) else _coerce_value_operand(concurrency, "concurrency")
        )
        self.report_status = _coerce_report_status(report_status)
        self.on_error = _coerce_on_error(on_error)
        self.disjoint_by = _coerce_disjoint_by(disjoint_by)
        if self.disjoint_by is not None and self.concurrency is False:
            raise DslError(
                "DISJOINT BY needs concurrent transactions. Set concurrency=True or supply a count expression."
            )
        self._validate_reporting()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(rows={self.rows!r}, concurrency={self.concurrency!r}, "
            f"report_status={self.report_status!r}, on_error={self.on_error!r}, "
            f"disjoint_by={self.disjoint_by!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the explicit operands in render order: count, rows, keys, then retry duration."""
        keys = self.disjoint_by if isinstance(self.disjoint_by, tuple) else ()
        present = (
            self.concurrency if isinstance(self.concurrency, Expression) else None,
            self.rows,
            *keys,
            self.on_error.for_seconds if isinstance(self.on_error, RetryOnError) else None,
        )
        return tuple(operand for operand in present if operand is not None)

    def _validate_reporting(self) -> None:
        if self.report_status is None or _continues_after_failure(self.on_error):
            return
        raise DslError(
            "REPORT STATUS needs a policy that keeps going after a failed batch: "
            "OnError.CONTINUE, OnError.BREAK, or a RetryOnError whose then is CONTINUE or BREAK."
        )

    def _build_fragment(self, scope: Scope, import_scope: Scope, writer: CypherWriter) -> CypherFragment:
        """Write the modifier, with the count before the row count and the keys against the imports."""
        parts: list[CypherFragment] = [Text("IN ")]
        concurrent = True
        if isinstance(self.concurrency, Expression):
            workers = writer.expression()
            self.concurrency.build_cypher(scope, workers)
            parts.extend((workers.finish(), Text(" ")))
        else:
            concurrent = self.concurrency
        if concurrent:
            parts.append(Text("CONCURRENT "))
        parts.append(Text("TRANSACTIONS"))
        if self.rows is not None:
            rows = writer.expression()
            self.rows.build_cypher(scope, rows)
            parts.extend((Text(" OF "), rows.finish(), Text(" ROWS")))
        return concat(concat(*parts), self._option_suffix(scope, import_scope, writer))

    def _option_suffix(self, scope: Scope, import_scope: Scope, writer: CypherWriter) -> CypherFragment:
        """Write the keys, the failure policy and the status binding, one per line when the layout breaks."""
        options: list[CypherFragment] = []
        if self.disjoint_by is not None:
            options.append(_disjoint_by_fragment(self.disjoint_by, import_scope, writer.isolated()))
        if isinstance(self.on_error, RetryOnError):
            options.append(self.on_error._build_fragment(scope, writer))
        elif isinstance(self.on_error, OnError):
            options.append(Text(f"ON ERROR {self.on_error.value}"))
        if self.report_status is not None:
            options.append(concat(Text("REPORT STATUS AS "), Name(self.report_status)))
        if not options:
            return Text("")
        return Group(Indented(concat(Line(), join(options, Line()))))


def _disjoint_by_fragment(
    keys: tuple[Expression, ...] | DisjointBy, scope: Scope, writer: CypherWriter
) -> CypherFragment:
    """Write the transaction option and resolve its keys against the CALL imports."""
    writer.state.require("DISJOINT BY", (2026, 6), "CYPHER 25")
    if isinstance(keys, DisjointBy):
        return Text(f"DISJOINT BY {keys.value}")
    fragments: list[CypherFragment] = []
    for key in keys:
        operand = writer.expression()
        key.build_cypher(scope, operand)
        fragments.append(operand.finish())
    return concat(Text("DISJOINT BY ("), join(fragments, Text(", ")), Text(")"))


def _coerce_value_operand(value: ExpressionInput, argument: str) -> Expression:
    """Coerce a scalar operand and reject the projection asterisk in that position."""
    expression = coerce_expression(value)
    if isinstance(expression, Asterisk):
        raise DslError(
            f"{argument} takes a value expression, not a bare asterisk. "
            "The asterisk is a projection item or a count(*) argument, so pass the expression that holds the value."
        )
    return expression


def _require_on_error(value: object) -> OnError:
    if isinstance(value, OnError):
        return value
    raise DslError(
        f"then takes an OnError, not {type(value).__name__}. Use OnError.CONTINUE, OnError.BREAK or OnError.FAIL."
    )


def _coerce_disjoint_by(value: object) -> tuple[Expression, ...] | DisjointBy | None:
    """Accept an explicit key tuple or one of the keyword forms."""
    if value is None or isinstance(value, DisjointBy):
        return value
    if not isinstance(value, tuple) or not value:
        raise DslError("disjoint_by takes a non-empty tuple of expressions, DisjointBy.AUTO or DisjointBy.NONE.")
    return tuple(_coerce_value_operand(key, "disjoint_by") for key in value)


def _coerce_on_error(value: object) -> OnError | RetryOnError | None:
    if value is None or isinstance(value, (OnError, RetryOnError)):
        return value
    raise DslError(
        f"on_error takes an OnError or a RetryOnError, not {type(value).__name__}. "
        "Use OnError.CONTINUE, OnError.BREAK, OnError.FAIL, or a RetryOnError."
    )


def _coerce_report_status(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise DslError(f"report_status takes a name as a string, not {type(value).__name__}.")
    validate_name(value)
    return value


def _continues_after_failure(policy: OnError | RetryOnError | None) -> bool:
    """Return whether a policy keeps the call running after a failed batch."""
    if isinstance(policy, RetryOnError):
        return policy.then in (OnError.CONTINUE, OnError.BREAK)
    return policy in (OnError.CONTINUE, OnError.BREAK)


__all__ = ["DisjointBy", "InTransactions", "OnError", "RetryOnError"]
