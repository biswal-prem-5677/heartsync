import os
from collections import Counter
from datetime import date

# Kept in memory, so it resets on restart. Deleting chat history does not reset it.
used = Counter()


def allow(uid, kind):
    default = {"chat": 100, "call": 10}[kind]
    key = (date.today(), uid, kind)
    if used[key] >= int(os.getenv(f"DAILY_{kind.upper()}_LIMIT", default)):
        return False
    used[key] += 1
    return True
