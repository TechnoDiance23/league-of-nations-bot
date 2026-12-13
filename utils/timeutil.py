"""Time helpers.

``datetime.utcnow()`` is deprecated since Python 3.12. Stored timestamps in
this project are *naive* UTC ISO strings, so :func:`utcnow` keeps returning a
naive UTC datetime to stay compatible with existing data and comparisons.
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
