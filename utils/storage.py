"""Crash-safe JSON persistence used by every cog.

Design notes
------------
* Each ``StorageManager`` owns one JSON object file under ``DATA_DIR``.
* Writes are atomic: the payload is serialised first, written to a unique
  temporary file in the same directory, flushed + fsync'ed and then moved over
  the live file with ``os.replace``. The previous good version is kept as
  ``<file>.bak``.
* A corrupted or unreadable file is never silently treated as empty. It is
  moved aside to ``<file>.corrupt-<timestamp>`` and the last good ``.bak`` copy
  is restored. Only when no usable backup exists does the store start empty,
  and the corrupted original is still preserved on disk for manual recovery.
* All public methods take a re-entrant ``threading.RLock``. The bot runs on a
  single asyncio event loop and none of these methods await, so a call is never
  interleaved with another coroutine; the lock additionally protects callers
  that use worker threads (e.g. ``asyncio.to_thread``). Read-modify-write
  sequences should use :meth:`StorageManager.update` or
  :meth:`StorageManager.transaction` so they cannot be split by another thread.
  Sequences that *await* between the read and the write are not protected by
  this lock; such call sites must re-check state after awaiting (see
  ``cogs/voting.py::finalize_vote`` for an example).

The data directory defaults to ``<project>/data`` and can be overridden with
the ``LON_DATA_DIR`` environment variable (used by the test-suite and by
operators who keep state outside the checkout).
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import shutil
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from typing import Any

log = logging.getLogger("LeagueOfNationsBot.Storage")

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.abspath(os.getenv("LON_DATA_DIR") or os.path.join(_PROJECT_ROOT, "data"))
os.makedirs(DATA_DIR, exist_ok=True)


class StorageManager:
    """Thread-safe, crash-safe JSON object store backed by a single file."""

    def __init__(self, filename: str, data_dir: str | None = None):
        base = os.path.abspath(data_dir) if data_dir else DATA_DIR
        os.makedirs(base, exist_ok=True)
        self.file_path = os.path.join(base, filename)
        self.backup_path = self.file_path + ".bak"
        self.lock = threading.RLock()
        self._ensure_file()

    # ------------------------------------------------------------------ #
    # Low-level helpers
    # ------------------------------------------------------------------ #
    def _ensure_file(self) -> None:
        with self.lock:
            if not os.path.exists(self.file_path):
                self._atomic_dump({})

    @staticmethod
    def _load_path(path: str) -> dict[str, Any]:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError(f"top-level JSON value is {type(data).__name__}, expected object")
        return data

    def _quarantine(self, reason: Exception) -> dict[str, Any]:
        """Move a corrupted file aside and fall back to the last good backup."""
        stamp = time.strftime("%Y%m%d-%H%M%S")
        corrupt_path = f"{self.file_path}.corrupt-{stamp}"
        try:
            os.replace(self.file_path, corrupt_path)
        except OSError:
            corrupt_path = "<could not move>"
        log.critical(
            "Storage file %s is unreadable (%s); quarantined to %s",
            self.file_path,
            reason,
            corrupt_path,
        )
        if os.path.exists(self.backup_path):
            try:
                data = self._load_path(self.backup_path)
            except (OSError, ValueError) as exc:
                log.critical("Backup %s is unusable as well (%s)", self.backup_path, exc)
            else:
                shutil.copy2(self.backup_path, self.file_path)
                log.warning("Restored %s from %s", self.file_path, self.backup_path)
                return data
        log.critical(
            "No usable backup for %s; starting empty. Recover manually from %s",
            self.file_path,
            corrupt_path,
        )
        self._atomic_dump({}, keep_backup=False)
        return {}

    def _atomic_dump(self, data: dict[str, Any], keep_backup: bool = True) -> None:
        payload = json.dumps(data, indent=2, ensure_ascii=False)
        directory = os.path.dirname(self.file_path)
        fd, tmp_path = tempfile.mkstemp(prefix=os.path.basename(self.file_path) + ".", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
                fh.flush()
                os.fsync(fh.fileno())
            if keep_backup and os.path.exists(self.file_path):
                try:
                    # Only rotate a file that is itself valid, so .bak always holds good data.
                    self._load_path(self.file_path)
                    shutil.copy2(self.file_path, self.backup_path)
                except (OSError, ValueError):
                    pass
            os.replace(tmp_path, self.file_path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp_path)
            raise

    # ------------------------------------------------------------------ #
    # Public API (backwards compatible with the original manager)
    # ------------------------------------------------------------------ #
    def read(self) -> dict[str, Any]:
        with self.lock:
            try:
                return self._load_path(self.file_path)
            except FileNotFoundError:
                return {}
            except (ValueError, UnicodeDecodeError) as exc:  # JSONDecodeError is a ValueError
                return self._quarantine(exc)

    def write(self, data: dict[str, Any]) -> None:
        if not isinstance(data, dict):
            raise TypeError("StorageManager.write expects a dict")
        with self.lock:
            self._atomic_dump(data)

    def get(self, key: str, default: Any = None) -> Any:
        return self.read().get(key, default)

    def set(self, key: str, value: Any) -> None:
        with self.lock:
            data = self.read()
            data[key] = value
            self.write(data)

    def delete(self, key: str) -> None:
        with self.lock:
            data = self.read()
            if key in data:
                del data[key]
                self.write(data)

    def update(self, mutator: Callable[[dict[str, Any]], Any]) -> Any:
        """Run ``mutator(data)`` under the lock and persist the result atomically."""
        with self.lock:
            data = self.read()
            result = mutator(data)
            self.write(data)
            return result

    @contextlib.contextmanager
    def transaction(self) -> Iterator[dict[str, Any]]:
        """Context-manager variant of :meth:`update` (writes only on success)."""
        with self.lock:
            data = self.read()
            yield data
            self.write(data)


def next_sequential_id(store: StorageManager, prefix: str, year: int, width: int = 3, sep: str = "-") -> str:
    """Return the next free ``{prefix}{sep}{year}/{n}`` identifier for ``store``.

    Uses the highest existing number for that year instead of ``len(store)``,
    so ids never collide after deletions and keys of other formats are ignored.
    """
    pattern = re.compile(rf"^{re.escape(prefix)}{re.escape(sep)}{year}/(\d+)$")
    highest = 0
    for key, value in store.read().items():
        candidates = [str(key)]
        if isinstance(value, dict):
            candidates.extend(str(value.get(field, "")) for field in ("id", "res_id"))
        for candidate in candidates:
            match = pattern.match(candidate)
            if match:
                highest = max(highest, int(match.group(1)))
    return f"{prefix}{sep}{year}/{highest + 1:0{width}d}"


# Singleton storage instances
votes_storage = StorageManager("active_votes.json")
resolutions_storage = StorageManager("resolutions.json")
delegates_storage = StorageManager("delegates.json")
assembly_storage = StorageManager("assembly.json")
countries_storage = StorageManager("countries.json")
gazette_storage = StorageManager("gazette.json")
embassies_storage = StorageManager("embassies.json")
ambassador_appointments_storage = StorageManager("ambassador_appointments.json")
ambassador_rooms_storage = StorageManager("ambassador_rooms.json")
translation_channels_storage = StorageManager("translation_channels.json")
treaties_storage = StorageManager("treaties.json")
icj_storage = StorageManager("icj_cases.json")
precedents_storage = StorageManager("icj_precedents.json")
prosecution_storage = StorageManager("prosecution_inquiries.json")
signatories_storage = StorageManager("charter_signatories.json")
tickets_storage = StorageManager("tickets.json")
sticky_roles_storage = StorageManager("sticky_roles.json")
moderation_storage = StorageManager("moderation.json")
applications_storage = StorageManager("applications.json")
summits_storage = StorageManager("summits.json")
guild_settings_storage = StorageManager("guild_settings.json")
