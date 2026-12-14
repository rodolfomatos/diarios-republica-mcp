"""Sample test for AES project."""

from src import __version__
from src.main import main


def test_main_output(capsys):
    """Test that main() runs without error."""
    main()
    captured = capsys.readouterr()
    assert not captured.out


def test_version() -> None:
    """Test version is defined."""
    assert __version__ == "0.1.0"
