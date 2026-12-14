import json
import os
import threading
import zipfile
from pathlib import Path

import pytest

from utils import backup
from utils.storage import StorageManager, next_sequential_id


@pytest.fixture
def store(tmp_path):
    return StorageManager("sample.json", data_dir=str(tmp_path))


def test_set_get_delete_roundtrip(store):
    store.set("a", {"x": 1})
    assert store.get("a") == {"x": 1}
    store.delete("a")
    assert store.get("a") is None


def test_write_is_atomic_and_keeps_previous_good_version(store):
    store.write({"v": 1})
    store.write({"v": 2})
    assert json.loads(Path(store.file_path).read_text()) == {"v": 2}
    assert json.loads(Path(store.backup_path).read_text()) == {"v": 1}
    leftovers = [n for n in os.listdir(os.path.dirname(store.file_path)) if n.endswith(".tmp")]
    assert leftovers == []


def test_write_rejects_non_dict(store):
    with pytest.raises(TypeError):
        store.write(["not", "a", "dict"])


def test_corrupted_file_is_quarantined_and_backup_restored(store, tmp_path):
    store.write({"v": 1})
    store.write({"v": 2})  # .bak now holds {"v": 1}
    with open(store.file_path, "w") as fh:
        fh.write("{ broken json")
    assert store.read() == {"v": 1}
    quarantined = [n for n in os.listdir(tmp_path) if ".corrupt-" in n]
    assert len(quarantined) == 1
    assert (tmp_path / quarantined[0]).read_text() == "{ broken json"
    # The live file is valid again, so the next write cannot wipe data.
    store.set("w", 3)
    assert store.read() == {"v": 1, "w": 3}


def test_corruption_without_backup_preserves_original(tmp_path):
    s = StorageManager("lonely.json", data_dir=str(tmp_path))
    with open(s.file_path, "w") as fh:
        fh.write("[1, 2, 3]")  # valid JSON, wrong type
    assert s.read() == {}
    assert any(".corrupt-" in n for n in os.listdir(tmp_path))


def test_update_and_transaction_are_atomic_under_threads(store):
    store.write({"n": 0})

    def bump():
        for _ in range(50):
            store.update(lambda d: d.__setitem__("n", d["n"] + 1))

    threads = [threading.Thread(target=bump) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert store.get("n") == 400

    with store.transaction() as data:
        data["n"] += 1
    assert store.get("n") == 401


def test_next_sequential_id_uses_highest_number(store):
    store.write({"ICJ-2026/001": {}, "ICJ-2026/007": {}, "ICJ-2025/050": {}, "other": {"id": "ICJ-2026/009"}})
    assert next_sequential_id(store, "ICJ", 2026) == "ICJ-2026/010"
    assert next_sequential_id(store, "ICJ", 2027) == "ICJ-2027/001"
    store.write({"MC-KARAR/2026/003": {"res_id": "MC-KARAR/2026/003"}})
    assert next_sequential_id(store, "MC-KARAR", 2026, sep="/") == "MC-KARAR/2026/004"


def test_backup_create_and_restore_roundtrip(tmp_path):
    data_dir = tmp_path / "data"
    backup_dir = tmp_path / "backups"
    s = StorageManager("x.json", data_dir=str(data_dir))
    s.write({"keep": True})
    archive = backup.create_backup(str(data_dir), str(backup_dir))
    s.write({"keep": False})
    restored = backup.restore_backup(archive, str(data_dir), str(backup_dir))
    assert restored == ["x.json"]
    assert s.read() == {"keep": True}
    # Restore snapshots the pre-restore state first.
    assert len(backup.list_backups(str(backup_dir))) == 2


def test_backup_prunes_to_keep(tmp_path):
    data_dir = tmp_path / "d"
    StorageManager("x.json", data_dir=str(data_dir)).write({})
    for _ in range(4):
        backup.create_backup(str(data_dir), str(tmp_path / "b"), keep=2)
    assert len(backup.list_backups(str(tmp_path / "b"))) == 2


def test_restore_rejects_unsafe_or_invalid_archives(tmp_path):
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("../evil.json", "{}")
    with pytest.raises(ValueError):
        backup.restore_backup(str(bad), str(tmp_path / "d"), str(tmp_path / "b"))
    invalid = tmp_path / "invalid.zip"
    with zipfile.ZipFile(invalid, "w") as zf:
        zf.writestr("x.json", "[]")
    with pytest.raises(ValueError):
        backup.restore_backup(str(invalid), str(tmp_path / "d"), str(tmp_path / "b"))
