"""配置文件读取缓存与原子替换重试（含 Windows 文件共享限制）。"""
import json
import os
import threading
import time
from unittest.mock import Mock

import pytest

from backend.core.config import SettingsService
from backend.core.logging import LogService


def make_service(tmp_path):
    return SettingsService(tmp_path, LogService(log_file_path=tmp_path / "logs" / "test.log", emit_startup=False))


def count_reads(monkeypatch, service):
    reads = []
    read_text = type(service.config_path).read_text

    def counting(path, *args, **kwargs):
        if path == service.config_path:
            reads.append(path)
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(type(service.config_path), "read_text", counting)
    return reads


def sharing_error():
    error = PermissionError("配置文件被占用")
    error.winerror = 5
    return error


# ---- 读取缓存 ----

def test_unchanged_file_is_not_reopened(tmp_path, monkeypatch):
    service = make_service(tmp_path)
    first = service.get_config()
    reads = count_reads(monkeypatch, service)
    for _ in range(50):
        assert service.get_config() == first
    assert reads == []


def test_returned_config_is_a_private_copy(tmp_path):
    service = make_service(tmp_path)
    config = service.get_config()
    config["teleop"]["leftConnected"] = not config["teleop"]["leftConnected"]
    assert service.get_config()["teleop"]["leftConnected"] != config["teleop"]["leftConnected"]


def test_save_is_read_back_once_through_the_migrating_load(tmp_path, monkeypatch):
    # get_config migrates and validates what it reads (legacy labels, work-origin checks), so a save is not served from
    # memory: the next get_config reads the file once, later ones do not.
    service = make_service(tmp_path)
    config = service.get_config()
    config["teleop"]["leftConnected"] = not config["teleop"]["leftConnected"]
    service.save_config(config, emit_log=False)
    reads = count_reads(monkeypatch, service)
    loaded = service.get_config()
    assert len(reads) == 1
    for _ in range(20):
        assert service.get_config() == loaded
    assert len(reads) == 1
    monkeypatch.undo()
    assert make_service(tmp_path).get_config() == loaded
    assert loaded["teleop"]["leftConnected"] == config["teleop"]["leftConnected"]


def test_external_edit_is_picked_up(tmp_path):
    service = make_service(tmp_path)
    config = service.get_config()
    data = json.loads(service.config_path.read_text(encoding="utf-8"))
    data["teleop"]["leftConnected"] = not config["teleop"]["leftConnected"]
    time.sleep(0.02)
    service.config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    assert service.get_config()["teleop"]["leftConnected"] == data["teleop"]["leftConnected"]


@pytest.mark.skipif(os.name != "nt", reason="Windows: an open reader makes the atomic replace fail with WinError 5")
def test_saves_survive_readers_polling_like_camera_snapshots(tmp_path):
    # 11-05 run: trial video polled each camera snapshot every 10 ms and every snapshot read the config, so the
    # gripper command's save_config replace was refused 5 times in a row and the backend latched a software e-stop.
    service = make_service(tmp_path)
    config = service.get_config()
    stop = threading.Event()
    errors = []

    def reader():
        while not stop.is_set():
            try:
                service.get_config()
            except Exception as exc:  # noqa: BLE001  (reported by the assertion below)
                errors.append(exc)

    threads = [threading.Thread(target=reader) for _ in range(4)]
    for t in threads:
        t.start()
    try:
        for i in range(150):
            config["teleop"]["leftConnected"] = bool(i % 2)
            service.save_config(config, emit_log=False)
    finally:
        stop.set()
        for t in threads:
            t.join()
    assert errors == []
    assert service.get_config()["teleop"]["leftConnected"] is True    # last save, i = 149
    assert make_service(tmp_path).get_config() == service.get_config()


# ---- 原子替换重试 ----

@pytest.mark.parametrize("failures", [2, 5])
def test_atomic_replace_retries_without_rewriting_or_losing_original(tmp_path, monkeypatch, failures):
    path = tmp_path / "config.json"
    path.write_text('{"old": true}', encoding="utf-8")
    replace = os.replace
    sources = []

    def busy_then_replace(source, target):
        sources.append(source)
        assert json.loads(path.read_text()) == {"old": True}
        if len(sources) <= failures:
            raise sharing_error()
        replace(source, target)

    monkeypatch.setattr("backend.core.config.os.replace", busy_then_replace)
    monkeypatch.setattr("backend.core.config.time.sleep", lambda _: None)
    service = SettingsService.__new__(SettingsService)
    if failures == 5:
        with pytest.raises(PermissionError):
            service._atomic_write_json(path, {"new": True})
        assert json.loads(path.read_text()) == {"old": True}
        assert len(sources) == 5
    else:
        service._atomic_write_json(path, {"new": True})
        assert json.loads(path.read_text()) == {"new": True}
        assert len(sources) == 3
    assert len(set(sources)) == 1
    assert not list(tmp_path.glob("*.tmp"))


def test_replace_retry_checks_cancellation_before_next_commit(tmp_path, monkeypatch):
    replace = Mock(side_effect=sharing_error())
    check = Mock(side_effect=[None, RuntimeError("已急停")])
    monkeypatch.setattr("backend.core.config.os.replace", replace)
    monkeypatch.setattr("backend.core.config.time.sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="已急停"):
        SettingsService.__new__(SettingsService)._atomic_write_json(
            tmp_path / "config.json", {}, before_commit=check,
        )
    assert check.call_count == 2
    replace.assert_called_once()
    assert not list(tmp_path.glob("*.tmp"))


def test_nontransient_write_error_is_not_retried(tmp_path, monkeypatch):
    replace = Mock(side_effect=OSError(28, "disk full"))
    monkeypatch.setattr("backend.core.config.os.replace", replace)
    with pytest.raises(OSError):
        SettingsService.__new__(SettingsService)._atomic_write_json(tmp_path / "config.json", {})
    replace.assert_called_once()
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.skipif(os.name != "nt", reason="验证 Windows 文件共享限制")
def test_windows_open_reader_releases_before_retry(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text("{}", encoding="utf-8")
    replace = os.replace
    errors = []
    with path.open("r", encoding="utf-8") as reader:
        def replace_with_reader(source, target):
            try:
                replace(source, target)
            except PermissionError as exc:
                errors.append(exc.winerror)
                reader.close()
                raise

        monkeypatch.setattr("backend.core.config.os.replace", replace_with_reader)
        SettingsService.__new__(SettingsService)._atomic_write_json(path, {"saved": True})
    assert len(errors) == 1
    assert errors[0] in {5, 32, 33}
    assert json.loads(path.read_text()) == {"saved": True}
