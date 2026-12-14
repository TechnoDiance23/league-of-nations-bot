"""Backup and restore for the JSON data directory.

Usage (run from the project root)::

    python -m utils.backup create            # write backups/lon-data-<UTC>.zip
    python -m utils.backup list              # list available archives
    python -m utils.backup restore <zip>     # restore (current data is snapshotted first)

Stop the bot before restoring: a running bot keeps writing its in-memory view
and would overwrite restored files.

The bot also calls :func:`create_backup` on start-up and every
``BACKUP_INTERVAL_HOURS`` (see ``main.py``); ``BACKUP_KEEP`` controls retention.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
import zipfile

from utils.storage import _PROJECT_ROOT, DATA_DIR

log = logging.getLogger("LeagueOfNationsBot.Backup")

BACKUP_DIR = os.path.abspath(os.getenv("LON_BACKUP_DIR") or os.path.join(_PROJECT_ROOT, "backups"))
ARCHIVE_PREFIX = "lon-data-"


def _data_files(data_dir: str) -> list[str]:
    return sorted(
        name
        for name in os.listdir(data_dir)
        if name.endswith(".json") and os.path.isfile(os.path.join(data_dir, name))
    )


def create_backup(data_dir: str = DATA_DIR, backup_dir: str = BACKUP_DIR, keep: int | None = None) -> str:
    """Zip every ``*.json`` file in ``data_dir``; prune to the newest ``keep`` archives."""
    os.makedirs(backup_dir, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    path = os.path.join(backup_dir, f"{ARCHIVE_PREFIX}{stamp}.zip")
    suffix = 1
    while os.path.exists(path):
        path = os.path.join(backup_dir, f"{ARCHIVE_PREFIX}{stamp}-{suffix}.zip")
        suffix += 1
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in _data_files(data_dir):
            zf.write(os.path.join(data_dir, name), arcname=name)
    if keep is not None and keep > 0:
        for old in list_backups(backup_dir)[:-keep]:
            try:
                os.remove(old)
            except OSError as exc:
                log.warning("Could not prune backup %s: %s", old, exc)
    return path


def list_backups(backup_dir: str = BACKUP_DIR) -> list[str]:
    if not os.path.isdir(backup_dir):
        return []
    return sorted(
        os.path.join(backup_dir, n)
        for n in os.listdir(backup_dir)
        if n.startswith(ARCHIVE_PREFIX) and n.endswith(".zip")
    )


def restore_backup(archive: str, data_dir: str = DATA_DIR, backup_dir: str = BACKUP_DIR) -> list[str]:
    """Validate and restore ``archive`` into ``data_dir``. Returns restored file names."""
    with zipfile.ZipFile(archive) as zf:
        members = [m for m in zf.namelist() if m.endswith(".json")]
        # Validate everything before touching the live data.
        payloads: dict[str, bytes] = {}
        for member in members:
            if os.path.basename(member) != member or member.startswith("."):
                raise ValueError(f"unsafe archive member name: {member!r}")
            raw = zf.read(member)
            parsed = json.loads(raw.decode("utf-8"))
            if not isinstance(parsed, dict):
                raise ValueError(f"{member} does not contain a JSON object")
            payloads[member] = raw
    snapshot = create_backup(data_dir, backup_dir)
    log.info("Snapshot of current data written to %s before restore", snapshot)
    os.makedirs(data_dir, exist_ok=True)
    for name, raw in payloads.items():
        tmp = os.path.join(data_dir, name + ".restore.tmp")
        with open(tmp, "wb") as fh:
            fh.write(raw)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, os.path.join(data_dir, name))
    return sorted(payloads)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Back up or restore League of Nations Bot data.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_create = sub.add_parser("create", help="create a new archive")
    p_create.add_argument("--keep", type=int, default=None, help="keep only the newest N archives")
    sub.add_parser("list", help="list archives")
    p_restore = sub.add_parser("restore", help="restore an archive (stop the bot first)")
    p_restore.add_argument("archive")
    args = parser.parse_args(argv)

    if args.cmd == "create":
        print(create_backup(keep=args.keep))
    elif args.cmd == "list":
        for path in list_backups():
            print(path)
    elif args.cmd == "restore":
        restored = restore_backup(args.archive)
        print(f"Restored {len(restored)} file(s): {', '.join(restored)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
