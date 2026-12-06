"""Feature tests for click-hidden-arguments.

Must FAIL on the pristine baseline (feature missing) and PASS with a
correct reference implementation.
"""

import click
import pytest
from click.testing import CliRunner


def make_command():
    @click.command()
    @click.argument("target", hidden=True)
    @click.argument("dest")
    def cli(target, dest):
        click.echo(f"{target}->{dest}")

    return cli


def test_hidden_argument_defaults_to_false():
    arg = click.Argument(["target"])
    assert arg.hidden is False


def test_hidden_argument_accepts_hidden_kwarg():
    arg = click.Argument(["target"], hidden=True)
    assert arg.hidden is True


def test_hidden_argument_still_binds_values():
    result = CliRunner().invoke(make_command(), ["secret-value", "out.json"])
    assert result.exit_code == 0
    assert result.output.strip() == "secret-value->out.json"


def test_hidden_argument_excluded_from_help():
    result = CliRunner().invoke(make_command(), ["--help"])
    assert result.exit_code == 0
    assert "TARGET" not in result.output
    assert "DEST" in result.output


def test_non_hidden_argument_still_listed():
    @click.command()
    @click.argument("alpha")
    @click.argument("beta")
    def cli(alpha, beta):
        click.echo(alpha)

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "ALPHA" in result.output
    assert "BETA" in result.output


def test_hidden_required_argument_missing_still_errors():
    result = CliRunner().invoke(make_command(), ["only-dest"])
    assert result.exit_code != 0
    assert "Missing argument" in result.output


def test_argument_hidden_via_decorator():
    @click.command()
    @click.argument("legacy", hidden=True, required=False, default="")
    def cli(legacy):
        click.echo(f"legacy={legacy!r}")

    # decorator plumbing works: constructing the command does not raise
    assert cli.params[0].hidden is True
