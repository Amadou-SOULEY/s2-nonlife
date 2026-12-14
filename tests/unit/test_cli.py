from pathlib import Path

from typer.testing import CliRunner

from s2nonlife.cli import app

runner = CliRunner()


def test_reserve_command(root: Path) -> None:
    result = runner.invoke(app, ["reserve", str(root / "data" / "sample" / "raa.csv")])
    assert result.exit_code == 0
    assert "52,135" in result.stdout


def test_run_command(root: Path, tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["run", "--closing", "2025Q4"])
    assert result.exit_code == 0, result.output
    assert (root / "outputs" / "2025Q4" / "reserves_raa_demo.csv").exists()


def test_abeille_command(root: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["abeille"])
    assert result.exit_code == 0, result.output
    assert "931,326,706" in result.stdout
    assert (root / "outputs" / "2025Q4" / "entite_publique" / "rapport.md").exists()
