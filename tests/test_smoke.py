"""Basic project initialization tests."""

from microcell_dataset import __version__
from microcell_dataset.cli import main


def test_package_version():
    """Check whether the package version is available."""

    assert __version__ == "0.1.0"


def test_cli_info(capsys):
    """Check whether the CLI info command works."""

    result = main(["info"])

    captured = capsys.readouterr()

    assert result == 0
    assert "MicroCell AI Dataset Manager" in captured.out
    assert "Python:" in captured.out