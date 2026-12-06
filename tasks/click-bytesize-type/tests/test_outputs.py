"""Feature tests for click-bytesize-type.

Must FAIL on the pristine baseline (feature missing) and PASS with a
correct reference implementation.
"""

import click
import pytest
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0", 0),
        ("512", 512),
        ("512B", 512),
        ("512 b", 512),
        ("1kB", 1000),
        ("1 kB", 1000),
        ("1.5GB", 1_500_000_000),
        ("2TB", 2_000_000_000_000),
        ("10 PB", 10_000_000_000_000_000),
    ],
)
def test_bytesize_decimal_units(raw, expected):
    assert click.ByteSize().convert(raw, None, None) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1KiB", 1024),
        ("1 KiB", 1024),
        ("1.5GiB", 1_610_612_736),
        ("4 MiB", 4 * 1024**2),
        ("2TiB", 2 * 1024**4),
        ("1EiB", 1024**6),
    ],
)
def test_bytesize_binary_units(raw, expected):
    assert click.ByteSize().convert(raw, None, None) == expected


def test_bytesize_case_insensitive():
    assert click.ByteSize().convert("1.5GB", None, None) == click.ByteSize().convert(
        "1.5gb", None, None
    )
    assert click.ByteSize().convert("4 MIB", None, None) == 4 * 1024**2


def test_bytesize_int_passthrough():
    assert click.ByteSize().convert(42, None, None) == 42


def test_bytesize_name():
    assert click.ByteSize().name == "byte size"


def test_bytesize_exported_from_click():
    from click import types

    assert types.ByteSize is click.ByteSize


@pytest.mark.parametrize(
    "raw", ["abc", "-5GB", "1.5 XB", "GB", "1.5 GB extra", "", "1..5GB", "nan"]
)
def test_bytesize_rejects_invalid(raw):
    with pytest.raises(click.BadParameter):
        click.ByteSize().convert(raw, None, None)


def test_bytesize_via_cli():
    @click.command()
    @click.argument("size", type=click.ByteSize())
    def cli(size):
        click.echo(size)

    runner = CliRunner()

    result = runner.invoke(cli, ["1.5GB"])
    assert result.exit_code == 0
    assert result.output.strip() == "1500000000"

    result = runner.invoke(cli, ["4 MiB"])
    assert result.exit_code == 0
    assert result.output.strip() == str(4 * 1024**2)

    result = runner.invoke(cli, ["banana"])
    assert result.exit_code != 0
    assert "Invalid value" in result.output


def test_bytesize_strict_mode():
    size = click.ByteSize(strict=True)
    assert size.convert("512 B", None, None) == 512
    with pytest.raises(click.BadParameter):
        size.convert("512", None, None)
    assert click.ByteSize().convert("512", None, None) == 512


def test_bytesize_to_info_dict():
    info = click.ByteSize(strict=True).to_info_dict()
    assert info["strict"] is True
