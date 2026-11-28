"""Public-DSL transcriptions for the syntax/comments page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/syntax/comments.json``; these transcriptions do not restate it. The page shows
where Cypher recognises a comment, so the transcriptions render the statement without one and
the comparison ignores the comment the manual adds.
"""

from collections.abc import Callable

from cypher_dsl import Statement, match, name, node


def end_of_line_comment() -> Statement:
    """Match and return a node, leaving out the end-of-line comment."""
    return match(node(name="n")).returning(name("n")).build()


def whole_line_comment() -> Statement:
    """Match and return a node, leaving out the whole-line comment."""
    return match(node(name="n")).returning(name("n")).build()


def multi_line_comment() -> Statement:
    """Match and return a node, leaving out the multi-line comment."""
    return match(node(name="n")).returning(name("n")).build()


def comment_delimiter_in_string() -> Statement:
    """Filter a node property on a string that holds a comment delimiter."""
    return match(node(name="n")).where(name("n")["property"] == "//This is NOT a comment").returning(name("n")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "syntax/comments#end_of_line_comment": end_of_line_comment,
    "syntax/comments#whole_line_comment": whole_line_comment,
    "syntax/comments#multi_line_comment": multi_line_comment,
    "syntax/comments#comment_delimiter_in_string": comment_delimiter_in_string,
}
