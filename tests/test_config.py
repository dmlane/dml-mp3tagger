"""Test config functionality"""

import os
import shutil
import subprocess
import sys

import pytest

from mp3tagger import config

# import mock


HOME = os.path.expanduser("~")
OVERRIDE_DIR = "/tmp/mp3tagger.config"
TEST_CONFIG = os.path.dirname(os.path.realpath(__file__)) + "/testresources/mp3tagger.ini"
OVERRIDE_CONFIG = OVERRIDE_DIR + "/mp3tagger.ini"

EXPECTED_CONFIG_DICT = {
    "backup_dir": "/tmp/mp3_tagger/tests/backup",
    "dest_dir": "/tmp/mp3_tagger/tests/mp3",
    "log_retention_days": "7",
    "reject_dir": "/tmp/mp3_tagger/tests/rejects",
    "source_dir": "/tmp/mp3_tagger/tests/download",
}


def test_config_read_ok():
    """Test config read ok"""
    ini_path = TEST_CONFIG
    xx = config.read_config("mp3tagger", ini_path=ini_path)
    assert xx == EXPECTED_CONFIG_DICT


def test_initial_setup_ok(monkeypatch):
    """Test initial setup ok"""
    shutil.rmtree(OVERRIDE_DIR, ignore_errors=True)
    monkeypatch.setattr(config, "CONFIG_DIR", OVERRIDE_DIR)
    monkeypatch.setattr(config, "CONFIG", OVERRIDE_CONFIG)
    _ = config.read_config("mp3tagger")
    assert os.path.exists(OVERRIDE_DIR + "/mp3tagger.ini")


def test_config_not_overwritten(monkeypatch):
    """Make sure we don't overwrite the config file"""
    shutil.rmtree(OVERRIDE_DIR, ignore_errors=True)
    monkeypatch.setattr(config, "CONFIG_DIR", OVERRIDE_DIR)
    monkeypatch.setattr(config, "CONFIG", OVERRIDE_CONFIG)
    os.makedirs(OVERRIDE_DIR, exist_ok=True)
    shutil.copy(TEST_CONFIG, OVERRIDE_CONFIG)
    _ = config.read_config("mp3tagger")
    with (
        open(OVERRIDE_CONFIG, encoding="ascii") as override_file,
        open(TEST_CONFIG, encoding="ascii") as test_file,
    ):
        assert list(test_file) == list(override_file)


@pytest.mark.parametrize(
    ("platform", "xdg", "legacy_base"),
    [
        ("darwin", None, "Library/Application Support"),
        ("darwin", "absolute", "Library/Application Support"),
        ("linux", None, ".config"),
        ("linux", "absolute", "xdg"),
        ("linux", "relative", "xdg"),
        ("linux", "", "."),
    ],
)
def test_existing_config_at_legacy_location(tmp_path, monkeypatch, platform, xdg, legacy_base):
    legacy_file = tmp_path / legacy_base / "net.dmlane" / "mp3tagger.ini"
    legacy_file.parent.mkdir(parents=True)
    original = "[mp3tagger]\nlog_retention_days = 37\n"
    legacy_file.write_text(original, encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    if xdg is not None:
        monkeypatch.setenv(
            "XDG_CONFIG_HOME", {"absolute": str(tmp_path / "xdg"), "relative": "xdg", "": ""}[xdg]
        )

    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.platform = sys.argv[1]; "
            "from mp3tagger.config import read_config; "
            "assert read_config('mp3tagger')['log_retention_days'] == '37'",
            platform,
        ],
        cwd=tmp_path,
        check=True,
    )
    assert legacy_file.read_text(encoding="utf-8") == original
