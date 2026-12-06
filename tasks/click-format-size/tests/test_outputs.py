"""Feature tests for click-format-size.

These tests define the required behaviour of the new
``click.format_size()`` utility. They must FAIL on the pristine baseline
(feature missing) and PASS with a correct reference implementation.
"""

import pytest

import click


@pytest.mark.parametrize(
    ("num_bytes", "expected"),
    [
        (0, "0 B"),
        (1, "1 B"),
        (999, "999 B"),
        (1000, "1 kB"),
        (1001, "1 kB"),
        (1153, "1.2 kB"),
        (1500000, "1.5 MB"),
        (1_000_000_000, "1 GB"),
        (123_456_789_000, "123.5 GB"),
        (999_999_999_999_999_999_999, "1000 EB"),
    ],
)
def test_format_size_decimal(num_bytes, expected):
    assert click.format_size(num_bytes) == expected


@pytest.mark.parametrize(
    ("num_bytes", "expected"),
    [
        (0, "0 B"),
        (1023, "1023 B"),
        (1024, "1 KiB"),
        (1536, "1.5 KiB"),
        (1048576, "1 MiB"),
        (5 * 1024**3, "5 GiB"),
        (1024**4, "1 TiB"),
    ],
)
def test_format_size_binary(num_bytes, expected):
    assert click.format_size(num_bytes, binary_units=True) == expected


@pytest.mark.parametrize("value", [-1, -1024, -10**9])
def test_format_size_rejects_negative(value):
    with pytest.raises(ValueError):
        click.format_size(value)


def test_format_size_is_public_api():
    from click import utils

    assert utils.format_size is click.format_size


def test_format_size_docstring_exists():
    assert click.format_size.__doc__ is not None
