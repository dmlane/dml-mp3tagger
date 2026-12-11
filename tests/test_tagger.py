"""Test the overall functionality"""

import glob
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from mp3tagger._util import MyData, copy_to_temp, ffmpeg_recover, remove_temp_file
from mp3tagger.tagger import Mp3Tagger, main

BASE_DIR = "/tmp/mp3_tagger/tests"
BACKUP_DIR = f"{BASE_DIR}/backup"
MP3_DIR = f"{BASE_DIR}/mp3"
REJECT_DIR = f"{BASE_DIR}/rejects"
DOWNLOAD_DIR = f"{BASE_DIR}/download/testAlbum"

RESOURCE_DIR = os.path.dirname(os.path.realpath(__file__)) + "/testresources"


@pytest.fixture(autouse=True)
def run_before_and_after_tests():
    """Runs before and after each test"""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    os.makedirs(MP3_DIR, exist_ok=True)
    os.makedirs(REJECT_DIR, exist_ok=True)
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    yield
    shutil.rmtree(BASE_DIR)


def get_files():
    """Get a list of files below our BASE_DIR"""
    return sorted(glob.glob(pathname=f"{BASE_DIR}/**/*.mp3", recursive=True))


def test_good_file_keeping_original(monkeypatch):
    """Test processing of a good file"""
    shutil.copy2(src=RESOURCE_DIR + "/240229-test1.mp3", dst=DOWNLOAD_DIR + "/240229-test1.mp3")
    monkeypatch.setattr("sys.argv", ["tagger.py", "-c", RESOURCE_DIR + "/mp3tagger.ini"])
    expected_files = sorted(
        [
            f"{DOWNLOAD_DIR}/240229-test1.mp3",
            f"{MP3_DIR}/testAlbum/240229-test1.mp3",
        ]
    )
    cc = Mp3Tagger()
    cc.run()
    actual_files = get_files()
    assert actual_files == expected_files


def test_good_file_removing_original(monkeypatch):
    """Test processing of a good file"""
    shutil.copy2(src=RESOURCE_DIR + "/240229-test1.mp3", dst=DOWNLOAD_DIR + "/240229-test1.mp3")
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", RESOURCE_DIR + "/mp3tagger.ini"])
    expected_files = sorted(
        [
            f"{BACKUP_DIR}/testAlbum/pod_2024-02-29-test1.mp3",
            f"{MP3_DIR}/testAlbum/240229-test1.mp3",
        ]
    )
    cc = Mp3Tagger()
    cc.run()
    actual_files = get_files()
    assert actual_files == expected_files


def test_non_mp3(monkeypatch):
    """Test processing of a good file"""

    shutil.copy2(
        src=RESOURCE_DIR + "/240131-not_a_mp3.mp3", dst=DOWNLOAD_DIR + "/240131-not_a_mp3.mp3"
    )
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", RESOURCE_DIR + "/mp3tagger.ini"])
    expected_files = sorted(
        [
            f"{REJECT_DIR}/testAlbum/pod_2024-01-31-not_a_mp3.mp3",
        ]
    )
    assert main() == 1
    actual_files = get_files()
    assert actual_files == expected_files


def test_mp3_with_invalid_date(monkeypatch):
    """Test processing of a good file"""
    shutil.copy2(
        src=RESOURCE_DIR + "/240131-not_a_mp3.mp3", dst=DOWNLOAD_DIR + "/240230-anything.mp3"
    )
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", RESOURCE_DIR + "/mp3tagger.ini"])
    expected_files = sorted(
        [
            f"{REJECT_DIR}/testAlbum/pod_2024-02-30-anything.mp3",
        ]
    )
    cc = Mp3Tagger()
    cc.run()
    actual_files = get_files()
    assert actual_files == expected_files


def test_mp3_with_3_files(monkeypatch):
    """Test processing of 3 files"""
    shutil.copy2(src=RESOURCE_DIR + "/240229-test1.mp3", dst=DOWNLOAD_DIR + "/240310-test1.mp3")
    shutil.copy2(src=RESOURCE_DIR + "/240229-test1.mp3", dst=DOWNLOAD_DIR + "/240110-test1.mp3")
    shutil.copy2(
        src=RESOURCE_DIR + "/240131-not_a_mp3.mp3", dst=DOWNLOAD_DIR + "/240230-anything.mp3"
    )
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", RESOURCE_DIR + "/mp3tagger.ini"])
    expected_files = sorted(
        [
            f"{BACKUP_DIR}/testAlbum/pod_2024-01-10-test1.mp3",
            f"{BACKUP_DIR}/testAlbum/pod_2024-03-10-test1.mp3",
            f"{MP3_DIR}/testAlbum/240110-test1.mp3",
            f"{MP3_DIR}/testAlbum/240310-test1.mp3",
            f"{REJECT_DIR}/testAlbum/pod_2024-02-30-anything.mp3",
        ]
    )
    cc = Mp3Tagger()
    cc.run()
    actual_files = get_files()
    assert actual_files == expected_files


def test_mp3_stderrwith_3_files(capfd, monkeypatch):
    """Test output processing of 3 files"""
    shutil.copy2(src=RESOURCE_DIR + "/240229-test1.mp3", dst=DOWNLOAD_DIR + "/temp.mp3")
    shutil.copy2(src=RESOURCE_DIR + "/240229-test1.mp3", dst=DOWNLOAD_DIR + "/240310-test1.mp3")
    shutil.copy2(src=RESOURCE_DIR + "/240229-test1.mp3", dst=DOWNLOAD_DIR + "/240110-test1.mp3")
    shutil.copy2(
        src=RESOURCE_DIR + "/240131-not_a_mp3.mp3", dst=DOWNLOAD_DIR + "/240230-anything.mp3"
    )
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", RESOURCE_DIR + "/mp3tagger.ini"])
    expected_stdout = (
        "Processing file testAlbum/240110-test1.mp3 - OK\n"
        "Processing file testAlbum/240230-anything.mp3\n"
        "    moved to reject ??????????\n"
        "    (Invalid release date: 240230)\n"
        "Processing file testAlbum/240310-test1.mp3 - OK\n"
        "Ignoring temporary file testAlbum/temp.mp3\n"
        "Processed 2 good files 1 bad files.\n"
        "Bad files:\n"
        f"    {DOWNLOAD_DIR}/240230-anything.mp3\n"
        "\n"
        "End of run ++++++++++\n"
        # "\n"
    )
    cc = Mp3Tagger()
    cc.run()
    out, err = capfd.readouterr()
    # actual_files = get_files()
    assert out == expected_stdout and err == ""


def test_recoverable_file(monkeypatch):
    """Test processing of a file which mutagen doesn't like, but
    ffmpeg can read"""
    shutil.copy2(
        src=RESOURCE_DIR + "/pod_2022-08-10-recoverable.mp3",
        dst=DOWNLOAD_DIR + "/pod_2022-08-10-recoverable.mp3",
    )
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", RESOURCE_DIR + "/mp3tagger.ini"])
    expected_files = sorted(
        [
            f"{BACKUP_DIR}/testAlbum/pod_2022-08-10-recoverable.mp3",
            f"{MP3_DIR}/testAlbum/220810-recoverable.mp3",
        ]
    )
    cc = Mp3Tagger()
    cc.run()
    actual_files = get_files()
    assert actual_files == expected_files


def test_unrecoverable_file(monkeypatch):
    """Test processing of a file which mutagen doesn't like, but
    ffmpeg can read"""
    shutil.copy2(
        src=RESOURCE_DIR + "/pod_2023-12-29-unrecoverable.mp3",
        dst=DOWNLOAD_DIR + "/pod_2023-12-29-unrecoverable.mp3",
    )
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", RESOURCE_DIR + "/mp3tagger.ini"])
    expected_files = sorted(
        [
            f"{REJECT_DIR}/testAlbum/pod_2023-12-29-unrecoverable.mp3",
        ]
    )
    cc = Mp3Tagger()
    cc.run()
    actual_files = get_files()
    assert actual_files == expected_files


@pytest.mark.parametrize("operation", ["move_to_final", "save_original_file"])
def test_io_failure_preserves_source(monkeypatch, operation):
    source = f"{DOWNLOAD_DIR}/240229-test1.mp3"
    shutil.copy2(f"{RESOURCE_DIR}/240229-test1.mp3", source)
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", f"{RESOURCE_DIR}/mp3tagger.ini"])

    def fail(_data):
        raise OSError("write failed")

    monkeypatch.setattr(f"mp3tagger.tagger.{operation}", fail)
    assert main() == 1
    expected_files = [source]
    if operation == "save_original_file":
        expected_files.append(f"{MP3_DIR}/testAlbum/240229-test1.mp3")
    assert get_files() == sorted(expected_files)
    assert not list(Path(MP3_DIR).rglob(".mp3tagger-*"))


def test_temp_files_are_independent_and_recovery_cleans_up(monkeypatch):
    source = f"{DOWNLOAD_DIR}/240229-test1.mp3"
    shutil.copy2(f"{RESOURCE_DIR}/240229-test1.mp3", source)
    first = MyData(source, MP3_DIR, BACKUP_DIR, REJECT_DIR)
    second = MyData(source, MP3_DIR, BACKUP_DIR, REJECT_DIR)
    first_path = Path(copy_to_temp(first))
    second_path = Path(copy_to_temp(second))
    assert first_path != second_path

    failure = FileNotFoundError(2, "No such file", "other")
    recovery_paths = []

    def fail(command, **_kwargs):
        recovery_paths.append(Path(command[-1]))
        recovery_paths[-1].touch()
        raise failure

    monkeypatch.setattr("mp3tagger._util.subprocess.run", fail)
    for data in (first, second):
        with pytest.raises(FileNotFoundError) as error:
            ffmpeg_recover(data)
        assert error.value is failure

    assert recovery_paths[0] != recovery_paths[1]
    assert all(not path.parent.exists() for path in recovery_paths)
    remove_temp_file(first)
    assert not first_path.exists()
    assert second_path.is_file()
    remove_temp_file(second)


def test_ffmpeg_output_failure_preserves_source(monkeypatch):
    filename = "pod_2022-08-10-recoverable.mp3"
    source = f"{DOWNLOAD_DIR}/{filename}"
    shutil.copy2(f"{RESOURCE_DIR}/{filename}", source)
    monkeypatch.setattr("sys.argv", ["tagger.py", "-r", "-c", f"{RESOURCE_DIR}/mp3tagger.ini"])

    def ffmpeg(command, **_kwargs):
        if command[-1] == "pipe:1":
            return subprocess.CompletedProcess(command, 0)
        return subprocess.CompletedProcess(command, 1, stderr=b"No space left on device")

    monkeypatch.setattr("mp3tagger._util.subprocess.run", ffmpeg)
    assert main() == 1
    assert get_files() == [source]
    assert not list(Path(MP3_DIR).rglob(".mp3tagger-*"))
