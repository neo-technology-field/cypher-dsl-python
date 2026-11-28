"""Lex Cypher text for the manual-examples extractor and the rendered-text comparison.

The scanner treats a backticked identifier as text that ends at the next backtick unless
that backtick is doubled; a backslash does not escape one. Single and double quoted strings
keep backslash escapes. Callers decide which token groups to ignore.
"""

from __future__ import annotations

import re

SCAN = re.compile(
    r"""
    (?P<comment> //[^\r\n]* | /\*[\s\S]*?(?:\*/|\Z) )
    | (?P<quoted> '(?:\\[\s\S]|[^'\\])*' | "(?:\\[\s\S]|[^"\\])*" | `(?:``|[^`])*` )
    | (?P<space> \s+ )
    | (?P<delimiter> [][(){};] )
    | .
    """,
    re.VERBOSE,
)


PLAIN_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_GAP_AFTER = frozenset("([{,:")
_GAP_BEFORE = frozenset(")]}")


def _unquoted_plain_identifier(token: str) -> str:
    """Return a backticked plain identifier without its backticks, or the token unchanged."""
    if token.startswith("`") and PLAIN_IDENTIFIER.fullmatch(token[1:-1]):
        return token[1:-1]
    return token


def normalise(cypher: str) -> str:
    """
    Ignore comments, whitespace runs, bracket spacing and a closing semicolon outside quoted text.

    A whitespace gap is dropped when it follows an opening bracket, a comma or a colon, and when
    it precedes a closing bracket. That absorbs the spacing the library adds for readability
    inside maps, lists and patterns, so ``{a:1}`` and ``{a: 1}`` compare equal. A gap between any
    other pair of tokens survives as one space, so ``MATCH (n)`` keeps its space.

    Text inside quotes is kept exactly as written, including doubled backticks and escaped
    quotes. A backticked identifier whose text is a plain name is compared without its
    backticks, because quoting a plain name does not change which name it denotes. Any other
    backticked text, including a name with a space or a doubled backtick, keeps its backticks.
    Runs of whitespace and comments collapse to one space, so the position of a gap survives
    but its width does not.
    """
    parts: list[str] = []
    pending_gap = False
    for token in SCAN.finditer(cypher):
        if token.lastgroup in {"comment", "space"}:
            pending_gap = True
            continue
        text = _unquoted_plain_identifier(token.group(0)) if token.lastgroup == "quoted" else token.group(0)
        if parts and pending_gap and parts[-1] not in _GAP_AFTER and text not in _GAP_BEFORE:
            parts.append(" ")
        parts.append(text)
        pending_gap = False
    if parts and parts[-1] == ";":
        parts.pop()
        if parts and parts[-1] == " ":
            parts.pop()
    return "".join(parts)
