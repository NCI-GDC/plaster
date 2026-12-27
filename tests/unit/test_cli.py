import pathlib

from click.testing import CliRunner

from plaster import cli


def write_config(directory: pathlib.Path, dictionary_dir: pathlib.Path) -> pathlib.Path:
    """Write a minimal plaster config pointing at the given dictionary directory."""
    config_file = directory / "plaster.toml"
    config_file.write_text(
        "\n".join(
            [
                'title = "plaster cli test configuration"',
                "",
                "[logging]",
                'level = "INFO"',
                'log_file = "plaster.log"',
                "",
                "[profiles]",
                "",
                "[profiles.dictionary]",
                'version = "0.1.0"',
                f'local_directory = "{dictionary_dir.as_posix()}"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    return config_file


def test_echo_without_config(tmp_path: pathlib.Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(cli.app, ["echo"])

    assert result.exit_code == 0, result.output
    assert result.exception is None


def test_echo_with_missing_explicit_config(tmp_path: pathlib.Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(cli.app, ["-c", str(tmp_path / "missing.toml"), "echo"])

    assert result.exit_code != 0
    assert "does not exist" in result.output


def test_generate_no_profile_without_config(
    tmp_path: pathlib.Path, monkeypatch, test_data_location: pathlib.Path
) -> None:
    monkeypatch.chdir(tmp_path)
    output_dir = tmp_path / "generated"

    result = CliRunner().invoke(
        cli.app,
        [
            "generate-no-profile",
            "-i",
            str(test_data_location / "dictionary/0.1.0"),
            "--dict-name",
            "dictionary",
            "--dict-version",
            "0.1.0",
            "-o",
            str(output_dir),
        ],
    )

    assert result.exit_code == 0, result.output
    assert (output_dir / "program.py").exists()
    assert (output_dir / "project.py").exists()
    assert (output_dir / "case.py").exists()
    assert (output_dir / "sample.py").exists()
    assert (output_dir / "annotationrelatestocase.py").exists()


def test_generate_without_config_reports_error(tmp_path: pathlib.Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    output_dir = tmp_path / "generated"

    result = CliRunner().invoke(
        cli.app, ["generate", "-p", "dictionary", "-o", str(output_dir)]
    )

    assert result.exit_code != 0
    assert "Config file 'plaster.toml' not found" in result.output
    assert "Traceback" not in result.output
    assert not output_dir.exists()


def test_generate_with_explicit_config_outside_cwd(
    tmp_path: pathlib.Path, monkeypatch, test_data_location: pathlib.Path
) -> None:
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    config_file = write_config(config_dir, test_data_location / "dictionary/0.1.0")
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    monkeypatch.chdir(work_dir)
    output_dir = work_dir / "generated"

    result = CliRunner().invoke(
        cli.app,
        ["-c", str(config_file), "generate", "-p", "dictionary", "-o", str(output_dir)],
    )

    assert result.exit_code == 0, result.output
    assert (output_dir / "program.py").exists()
    assert (output_dir / "case.py").exists()


def test_generate_uses_default_config_when_present(
    tmp_path: pathlib.Path, monkeypatch, test_data_location: pathlib.Path
) -> None:
    write_config(tmp_path, test_data_location / "dictionary/0.1.0")
    monkeypatch.chdir(tmp_path)
    output_dir = tmp_path / "generated"

    result = CliRunner().invoke(
        cli.app, ["generate", "-p", "dictionary", "-o", str(output_dir)]
    )

    assert result.exit_code == 0, result.output
    assert (output_dir / "program.py").exists()
    assert (output_dir / "case.py").exists()
