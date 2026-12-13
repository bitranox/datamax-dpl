"""Read one JSON document from bytes with pydantic-core, under the rules label and data files are read by.

pydantic-core parses in Rust and ships free-threaded wheels, so every interpreter, 3.14t and 3.15t
included, reads with it. It refuses what JSON refuses as orjson 3.13 did: text that is not UTF-8
(a byte order mark and UTF-16 included), a control character or a lone surrogate escape in a
string, ``NaN``, ``Infinity``, a trailing comma; a repeated key keeps its last value. Two answers
differ, and the parsed document is walked to give orjson's:

- A number too large to be finite (``1e400``) is refused; pydantic-core reads it as infinity.
- An integer outside ``-2**63 .. 2**64-1`` is read as a float; pydantic-core keeps it exact.

A document nesting deeper than :data:`MAX_DEPTH` levels is refused. pydantic-core stops at 201
levels (measured, pydantic-core 2.50), so a document nested deeper is read by the standard
library's ``json`` under the same rules. On Python 3.10 and 3.11 that parser stops at Python's
recursion limit, about 995 levels; :mod:`.json_array` names that case for an array's element.

Contents:
    * :data:`MAX_DEPTH` - the deepest nesting a document may have.
    * :class:`JsonRulesError` - a refused document.
    * :func:`loads` - read one document under the rules.
"""

from __future__ import annotations

import json
import math
import sys
from typing import Final, cast

import pydantic_core

from ...domain.errors import DatamaxDplError

__all__ = ["MAX_DEPTH", "JsonRulesError", "loads"]

#: A document nesting deeper than this, its outermost array or object counted as level 1, is
#: refused: orjson's limit, which label and data files were read by.
MAX_DEPTH: Final[int] = 1024

#: The integer range read as an int; outside it an integer is read as a float.
_INT_MIN: Final[int] = -(2**63)
_INT_MAX: Final[int] = 2**64 - 1

#: Integer text longer than this is outside the range anyway; keeping it away from int() keeps it
#: away from Python's 4300-digit conversion limit.
_MAX_INT_TEXT: Final[int] = 20

#: The refusal of a document nesting deeper than MAX_DEPTH, however far past it.
_TOO_DEEP: Final[str] = f"the document nests deeper than {MAX_DEPTH} levels"

#: Whether the standard library's parser can stop short of MAX_DEPTH. On 3.10 and 3.11 it stops at
#: the recursion limit, about 995 levels; from 3.12 it reads 2000 levels and more (measured on
#: Linux and Windows), so there its RecursionError comes only past MAX_DEPTH.
_STDLIB_STOPS_SHORT: Final[bool] = sys.version_info < (3, 12)

#: The UTF-8 byte order mark, which JSON text must not start with (RFC 8259, section 8.1).
_BOM: Final[bytes] = b"\xef\xbb\xbf"

#: How a pydantic-core parse error that stopped at its own nesting limit begins.
_PYDANTIC_CORE_TOO_DEEP: Final[str] = "recursion limit exceeded"


class JsonRulesError(DatamaxDplError, ValueError):
    """The bytes are not a JSON document the rules accept.

    The CLI's own, as :class:`~.json_array.MalformedArrayError` is: every caller turns it into its
    own refusal, so no library caller meets it.
    """


def loads(data: bytes) -> object:
    """Read the JSON document ``data`` holds.

    Raises:
        JsonRulesError: For a document the rules refuse.

    Examples:
        >>> loads(b'{"a": [1, true, null]}')
        {'a': [1, True, None]}
        >>> loads(b"[18446744073709551616]")
        [1.8446744073709552e+19]
        >>> loads(b"[1e400]")
        Traceback (most recent call last):
        ...
        datamax_dpl.adapters.cli.json_rules.JsonRulesError: number is infinity when parsed as double
    """
    if data.startswith(_BOM):
        # Named, since pydantic-core reports it only as an unexpected first character.
        raise JsonRulesError("UTF-8 byte order mark (BOM) is not supported")
    try:
        # cache_strings="keys": the default also caches string values in a process-wide cache,
        # which grows with the distinct values of a data file read record by record.
        value: object = pydantic_core.from_json(data, allow_inf_nan=False, cache_strings="keys")
    except ValueError as error:
        if str(error).startswith(_PYDANTIC_CORE_TOO_DEEP):
            return _loads_with_stdlib(data)
        raise JsonRulesError(str(error)) from None
    return _apply_number_rules(value)


def _loads_with_stdlib(data: bytes) -> object:
    """Read a document nested past pydantic-core's limit with the standard library, under the rules.

    The bytes are decoded as strict UTF-8 here: ``json.loads`` of bytes would also take UTF-16 and
    UTF-32 and skip a byte order mark, which the rules refuse.

    Raises:
        JsonRulesError: For a document the rules refuse.
    """
    try:
        text = data.decode("utf-8")
        value: object = json.loads(
            text, parse_int=_rule_int, parse_float=_finite_float, parse_constant=_refuse_constant
        )
    except RecursionError:
        # On 3.10 and 3.11 that may be short of MAX_DEPTH; raising the recursion limit here would
        # change it for the whole process. From 3.12 it is past MAX_DEPTH, so the document gets the
        # refusal one level past the limit gets, however far past it is.
        if _STDLIB_STOPS_SHORT:
            raise JsonRulesError(
                "the document nests deeper than Python 3.10 and 3.11 read (about 995 levels)"
            ) from None
        raise JsonRulesError(_TOO_DEEP) from None
    except ValueError as error:  # UnicodeDecodeError, json.JSONDecodeError and the hooks' refusals
        raise JsonRulesError(str(error)) from None
    _refuse_too_deep_or_surrogate(value)
    return value


def _rule_int(text: str) -> int | float:
    """Read an integer literal under the rules: an int inside the 64-bit range, else a float.

    Examples:
        >>> _rule_int("18446744073709551615"), _rule_int("-9223372036854775809")
        (18446744073709551615, -9.223372036854776e+18)
    """
    if len(text) > _MAX_INT_TEXT:
        return _finite_float(text)
    number = int(text)
    return number if _INT_MIN <= number <= _INT_MAX else float(text)


def _finite_float(text: str) -> float:
    """Read a number literal as a float, refusing one too large to be finite."""
    number = float(text)
    if not math.isfinite(number):
        raise ValueError("number is infinity when parsed as double")
    return number


def _refuse_constant(name: str) -> object:
    """Refuse ``NaN``, ``Infinity`` and ``-Infinity``, which are not JSON."""
    raise ValueError(f"{name} is not a JSON value")


def _refuse_too_deep_or_surrogate(value: object) -> None:
    """Refuse a document nesting deeper than :data:`MAX_DEPTH`, or holding a lone surrogate.

    Walks with an explicit stack, since the document may nest past Python's recursion limit.

    Raises:
        JsonRulesError: For either reason.
    """
    pending: list[tuple[object, int]] = [(value, 0)]
    while pending:
        node, depth = pending.pop()
        if isinstance(node, str):
            _refuse_lone_surrogate(node)
            continue
        if not isinstance(node, (dict, list)):
            continue
        if depth + 1 > MAX_DEPTH:
            raise JsonRulesError(_TOO_DEEP)
        if isinstance(node, dict):
            mapping = cast("dict[str, object]", node)
            pending.extend((key, depth + 1) for key in mapping)
            pending.extend((item, depth + 1) for item in mapping.values())
        else:
            pending.extend((item, depth + 1) for item in cast("list[object]", node))


def _refuse_lone_surrogate(text: str) -> None:
    """Refuse text holding an unpaired surrogate, which no UTF-8 text can carry."""
    if text.isascii():
        return
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as error:
        raise JsonRulesError("the document holds a lone surrogate escape") from error


def _apply_number_rules(value: object) -> object:
    """Return ``value`` with an out-of-range integer as a float, refusing an infinite number.

    Containers are changed in place and walked with an explicit stack.

    Raises:
        JsonRulesError: For an infinite number.
    """
    if not _is_container(value):
        return _number_rule(value)
    pending: list[object] = [value]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            mapping = cast("dict[str, object]", node)
            for key, item in list(mapping.items()):
                mapping[key] = _visit(item, pending)
        elif isinstance(node, list):
            items = cast("list[object]", node)
            for index, item in enumerate(items):
                items[index] = _visit(item, pending)
    return value


def _is_container(value: object) -> bool:
    # A predicate rather than an inline isinstance: narrowing an object to dict | list leaves their
    # item types unknown, and the callers only route the value.
    return isinstance(value, (dict, list))


def _visit(item: object, pending: list[object]) -> object:
    """Queue a container on ``pending``, or return a scalar as :func:`_number_rule` reads it."""
    if _is_container(item):
        pending.append(item)
        return item
    return _number_rule(item)


def _number_rule(value: object) -> object:
    """Read one parsed scalar as the rules do.

    Raises:
        JsonRulesError: For an infinite number.
    """
    if isinstance(value, float) and math.isinf(value):
        raise JsonRulesError("number is infinity when parsed as double")
    if isinstance(value, int) and not isinstance(value, bool) and not _INT_MIN <= value <= _INT_MAX:
        return float(value)
    return value
