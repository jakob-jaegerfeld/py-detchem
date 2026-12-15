"""Tests for user config, binary resolution, and CLI init/activate."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from detchem.cli import main
from detchem.config import link_binaries, load_config, save_config, unlink_binaries
from detchem.utils.get_binary_path import get_binary_path


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PY_DETCHEM_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.delenv("DETCHEM_BINARY_DIR", raising=False)
    monkeypatch.delenv("DETCHEM_LICENSE_KEY", raising=False)
    return tmp_path / "cfg"


def _make_bin_dir(parent: Path, names: tuple[str, ...] = ("equil",)) -> Path:
    bin_dir = parent / "bins"
    bin_dir.mkdir(parents=True)
    for name in names:
        p = bin_dir / name
        p.write_text("#!/bin/sh\n", encoding="utf-8")
        p.chmod(0o755)
    return bin_dir


def test_link_and_resolve(config_dir, tmp_path):
    bin_dir = _make_bin_dir(tmp_path)
    link_binaries(bin_dir)
    assert load_config()["binary_dir"] == str(bin_dir.resolve())
    assert Path(get_binary_path("equil")) == bin_dir.resolve() / "equil"


def test_env_overrides_config(config_dir, tmp_path, monkeypatch):
    linked = _make_bin_dir(tmp_path / "linked", ("equil",))
    env_bins = _make_bin_dir(tmp_path / "env", ("equil",))
    link_binaries(linked)
    monkeypatch.setenv("DETCHEM_BINARY_DIR", str(env_bins))
    assert Path(get_binary_path("equil")) == env_bins / "equil"


def test_missing_binary_mentions_init(config_dir, tmp_path, monkeypatch):
    monkeypatch.setenv("DETCHEM_BINARY_DIR", str(tmp_path / "empty"))
    with pytest.raises(FileNotFoundError, match="py-detchem init"):
        get_binary_path("equil")


def test_unlink_binaries(config_dir, tmp_path):
    bin_dir = _make_bin_dir(tmp_path)
    link_binaries(bin_dir)
    unlink_binaries()
    assert "binary_dir" not in load_config()


def test_init_success_writes_license(config_dir, tmp_path):
    bin_dir = _make_bin_dir(tmp_path)
    fake = MagicMock(returncode=0, stdout="", stderr="")
    with patch("detchem.cli.subprocess.run", return_value=fake) as run:
        main(["init", str(bin_dir), "--license-key", "SECRET-KEY"])
    data = load_config()
    assert data["binary_dir"] == str(bin_dir.resolve())
    assert data["license_key"] == "SECRET-KEY"
    assert run.called
    assert run.call_args.args[0][1:3] == ["--confirm-agreement", "-k"]


def test_init_prompts_for_directory(config_dir, tmp_path, capsys):
    bin_dir = _make_bin_dir(tmp_path)
    fake = MagicMock(returncode=0, stdout="", stderr="")
    with (
        patch("detchem.cli.subprocess.run", return_value=fake),
        patch("detchem.cli.sys.stdin.isatty", return_value=True),
        patch("builtins.input", return_value=str(bin_dir)),
    ):
        main(["init", "--license-key", "PROMPTED-KEY"])
    data = load_config()
    assert data["binary_dir"] == str(bin_dir.resolve())
    assert data["license_key"] == "PROMPTED-KEY"
    out = capsys.readouterr().out
    assert "jakob.jaegerfeld@kit.edu" in out
    assert "Please provide the path to the folder with the DETCHEM binaries." in out


def test_init_skips_license_when_empty(config_dir, tmp_path, capsys):
    bin_dir = _make_bin_dir(tmp_path)
    with (
        patch("detchem.cli.subprocess.run") as run,
        patch("detchem.cli.sys.stdin.isatty", return_value=True),
        patch("detchem.cli.getpass.getpass", return_value=""),
    ):
        main(["init", str(bin_dir)])
    data = load_config()
    assert data["binary_dir"] == str(bin_dir.resolve())
    assert "license_key" not in data
    assert not run.called
    assert "License activation skipped." in capsys.readouterr().out


def test_link_binaries_missing_dir_no_traceback(config_dir, tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["link-binaries", str(tmp_path / "does-not-exist")])
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "Binary directory does not exist" in err


def test_init_failure_does_not_store_license(config_dir, tmp_path):
    bin_dir = _make_bin_dir(tmp_path)
    fake = MagicMock(returncode=1, stdout="bad", stderr="nope")
    with patch("detchem.cli.subprocess.run", return_value=fake):
        with pytest.raises(SystemExit) as exc:
            main(["init", str(bin_dir), "--license-key", "BAD"])
    assert exc.value.code == 1
    data = load_config()
    assert data["binary_dir"] == str(bin_dir.resolve())
    assert "license_key" not in data


def test_show_binaries_hides_key(config_dir, tmp_path, capsys):
    bin_dir = _make_bin_dir(tmp_path)
    link_binaries(bin_dir)
    save_config({**load_config(), "license_key": "SHOULD-NOT-APPEAR"})
    main(["show-binaries"])
    out = capsys.readouterr().out
    assert "SHOULD-NOT-APPEAR" not in out
    assert "hidden" in out


def test_help(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    assert "init" in capsys.readouterr().out
