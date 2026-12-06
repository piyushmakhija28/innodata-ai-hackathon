"""Feature tests for click-truncate.

Must FAIL on the pristine baseline (feature missing) and PASS with a
correct reference implementation.
"""

import pytest

import click


@pytest.mark.parametrize(
    ("s", "max_length", "expected"),
    [
        ("", 5, ""),
        ("hello", 5, "hello"),
        ("hello", 10, "hello"),
        ("hello world", 8, "hello w…"),
        ("hello world", 1, "…"),
        ("hello world", 11, "hello world"),
    ],
)
def test_truncate_default_ellipsis(s, max_length, expected):
    assert click.truncate(s, max_length) == expected


def test_truncate_custom_ellipsis():
    assert click.truncate("hello world", 7, ellipsis="...") == "hell..."
    assert click.truncate("hello world", 5, ellipsis="...") == "he..."
    assert click.truncate("abcdef", 3, ellipsis="") == "abc"


def test_truncate_counts_characters_not_bytes():
    # 'é' is one character (two bytes in UTF-8)
    assert click.truncate("héllo wörld", 6) == "héllo…"
    assert len(click.truncate("αβγδε ζηθικ", 5)) == 5


def test_truncate_returns_input_unchanged_when_short():
    s = "short"
    assert click.truncate(s, 100) is s


@pytest.mark.parametrize(
    ("max_length", "ellipsis"),
    [
        (0, "…"),
        (0, "..."),
        (2, "..."),
        (-1, "…"),
    ],
)
def test_truncate_rejects_impossible_length(max_length, ellipsis):
    with pytest.raises(ValueError):
        click.truncate("abc", max_length, ellipsis=ellipsis)


def test_truncate_is_public_api():
    import click.utils

    assert click.utils.truncate is click.truncate
