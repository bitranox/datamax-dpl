"""The JSON reader gives the same answers on both of its paths, and the answers the rules pin."""

from __future__ import annotations

from typing import cast

import pytest

from datamax_dpl.adapters.cli import json_rules

#: Wrapping a document this deep sends it past pydantic-core's own limit (201 levels, measured),
#: so it is read by the standard library's parser instead.
_PAST_PYDANTIC_CORE = 205

#: (document, the value read, or None for a refusal). The answers orjson 3.13 gave, which label and
#: data files were read by.
_ANSWERS: list[tuple[bytes, object]] = [
    (b'{"a": [1, true, null, "x"]}', {"a": [1, True, None, "x"]}),
    (b"[18446744073709551615]", [18446744073709551615]),
    (b"[18446744073709551616]", [1.8446744073709552e19]),
    (b"[-9223372036854775808]", [-9223372036854775808]),
    (b"[-9223372036854775809]", [-9.223372036854776e18]),
    (b"[123456789012345678901234567890]", [1.2345678901234568e29]),
    (b"[1e308, -0, 0.5]", [1e308, 0, 0.5]),
    (b"[1e400]", None),
    (b"[-1e400]", None),
    (b"[NaN]", None),
    (b"[Infinity]", None),
    (b"[-Infinity]", None),
    (b'["\\ud83d\\ude00"]', [chr(0x1F600)]),
    (b'["\\ud800"]', None),
    (b'["a\xff"]', None),
    (b'["a\x01"]', None),
    (b"[1,]", None),
    (b'{"a": 1, "a": 2}', {"a": 2}),
    (b"[1] x", None),
]


def _read(data: bytes) -> object:
    try:
        return json_rules.loads(data)
    except json_rules.JsonRulesError:
        return None


def _same(actual: object, expected: object) -> bool:
    # repr, not ==: 2**64 == float(2**64) holds, so == cannot tell an int from the float the rules give.
    return repr(actual) == repr(expected)


def _unwrapped(value: object, levels: int) -> object:
    for _ in range(levels):
        assert isinstance(value, list)
        items = cast("list[object]", value)
        assert len(items) == 1
        value = items[0]
    return value


@pytest.mark.os_agnostic
@pytest.mark.parametrize(("data", "expected"), _ANSWERS)
def test_a_document_reads_as_the_rules_say(data: bytes, expected: object) -> None:
    assert _same(_read(data), expected)


@pytest.mark.os_agnostic
@pytest.mark.parametrize(("data", "expected"), _ANSWERS)
def test_a_document_past_pydantic_cores_limit_reads_the_same(data: bytes, expected: object) -> None:
    deep = b"[" * _PAST_PYDANTIC_CORE + data + b"]" * _PAST_PYDANTIC_CORE
    read = _read(deep)
    assert (read is None) is (expected is None)
    if expected is not None:
        assert _same(_unwrapped(read, _PAST_PYDANTIC_CORE), expected)


@pytest.mark.os_agnostic
def test_a_byte_order_mark_is_refused_by_name() -> None:
    with pytest.raises(json_rules.JsonRulesError, match="byte order mark"):
        json_rules.loads(b"\xef\xbb\xbf[1]")


@pytest.mark.os_agnostic
def test_text_that_is_not_utf8_is_refused_on_both_paths() -> None:
    utf16 = "[1]".encode("utf-16-le")
    assert _read(utf16) is None
    assert _read(b"[" * _PAST_PYDANTIC_CORE + utf16 + b"]" * _PAST_PYDANTIC_CORE) is None
