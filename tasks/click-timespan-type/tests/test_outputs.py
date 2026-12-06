"""Feature tests for click-timespan-type.

Must FAIL on the pristine baseline (feature missing) and PASS with a
correct reference implementation.
"""

import click
import pytest
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0s", 0),
        ("90s", 90),
        ("15m", 900),
        ("2h", 7200),
        ("1d", 86400),
        ("1h30m", 5400),
        ("30m1h", 5400),
        ("2d12h", 216_000),
        ("1.5h", 5400),
        ("90.6s", 91),
        ("1h 30m", 5400),
        ("1.5 h", 5400),
        ("1H30M", 5400),
    ],
)
def test_timespan_conversions(raw, expected):
    assert click.TimeSpan().convert(raw, None, None) == expected


def test_timespan_int_passthrough():
    assert click.TimeSpan().convert(45, None, None) == 45


def test_timespan_name():
    assert click.TimeSpan().name == "time span"


def test_timespan_exported_from_click():
    import click.types

    assert click.types.TimeSpan is click.TimeSpan


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "300",
        "1w",
        "1x",
        "1h30",
        "abc",
        "-1h",
        "h",
        "1..5h",
        "1h-30m",
    ],
)
def test_timespan_rejects_invalid(raw):
    with pytest.raises(click.BadParameter):
        click.TimeSpan().convert(raw, None, None)


def test_timespan_via_cli():
    @click.command()
    @click.argument("duration", type=click.TimeSpan())
    def cli(duration):
        click.echo(duration)

    runner = CliRunner()

    result = runner.invoke(cli, ["1h30m"])
    assert result.exit_code == 0
    assert result.output.strip() == "5400"

    result = runner.invoke(cli, ["90s"])
    assert result.exit_code == 0
    assert result.output.strip() == "90"

    result = runner.invoke(cli, ["300"])
    assert result.exit_code != 0
    assert "Invalid value" in result.output
