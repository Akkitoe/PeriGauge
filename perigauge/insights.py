"""Local settings, bounded history, discharge estimates and low-battery transitions."""

import json
import sqlite3
import time
from dataclasses import asdict, dataclass
from statistics import median

from .i18n import LANGUAGES
from .library import home, write_json


@dataclass
class Options:
    threshold: int = 20
    history: bool = False
    interval: int = 60
    language: str = "auto"

    def persist(self):
        write_json(home() / "settings.json", asdict(self))

    @classmethod
    def load(cls):
        try:
            x = cls(**json.loads((home() / "settings.json").read_text("utf8")))
            if (
                type(x.threshold) is int
                and 0 <= x.threshold <= 99
                and type(x.history) is bool
                and type(x.interval) is int
                and x.interval in (0, 30, 60, 120, 300, 600, 900, 1800)
            ):
                if not isinstance(x.language, str) or x.language not in LANGUAGES:
                    x.language = "auto"
                return x
        except (OSError, TypeError, ValueError):
            pass
        return cls()


class Alerts:
    def __init__(self):
        self.sent = set()

    def check(self, rows, threshold):
        if threshold == 0:
            self.sent.clear()
            return []
        notify = []
        for r in rows:
            if r.state != "live" or r.level is None:
                continue
            if r.charging or r.level >= min(100, threshold + 3):
                self.sent.discard(r.key)
            elif r.level <= threshold and r.key not in self.sent:
                self.sent.add(r.key)
                notify.append(r)
        return notify


class History:
    def __init__(self, folder=None):
        folder = folder or home()
        folder.mkdir(exist_ok=True, parents=True)
        self.db = sqlite3.connect(folder / "history.sqlite", timeout=1)
        self.db.execute("""CREATE TABLE IF NOT EXISTS sample
        (device TEXT, t INTEGER, pct INTEGER, charging INTEGER, PRIMARY KEY(device,t))""")
        self.db.execute("CREATE INDEX IF NOT EXISTS by_time ON sample(t)")
        self.prune(int(time.time()))

    def prune(self, now):
        with self.db:
            self.db.execute("DELETE FROM sample WHERE t<?", (now - 30 * 86400,))

    def record(self, rows, stamp=None):
        stamp = int(time.time() if stamp is None else stamp)
        self.prune(stamp)
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO sample VALUES(?,?,?,?)",
                [
                    (r.key, stamp, r.level, r.charging)
                    for r in rows
                    if r.key and r.state == "live" and r.level is not None
                ],
            )

    def series(self, key, hours=24, now=None):
        cutoff = (time.time() if now is None else now) - 3600 * hours
        return list(
            self.db.execute(
                "SELECT t,pct,charging FROM sample WHERE device=? AND t>=? ORDER BY t",
                (key, cutoff),
            )
        )

    def erase(self):
        with self.db:
            self.db.execute("DELETE FROM sample")

    def close(self):
        self.db.close()


def estimate(samples):
    """Estimate hours from one recent uninterrupted discharge segment."""
    segment = []
    for t, pct, charge in samples:
        if charge:
            segment.clear()
            continue
        if segment:
            dt = t - segment[-1][0]
            drop = segment[-1][1] - pct
            if dt > 2400 or dt <= 0 or drop < 0 or drop > 15:
                segment.clear()
        segment.append((t, pct))
    if (
        len(segment) < 4
        or segment[-1][0] - segment[0][0] < 1800
        or segment[0][1] - segment[-1][1] < 3
    ):
        return None
    # Bound pair count when a user refreshes unusually often.
    subset = segment[: -1 : 1 + len(segment) // 50] + [segment[-1]]
    rates = [
        (p - q) * 3600 / (u - t)
        for i, (t, p) in enumerate(subset)
        for u, q in subset[i + 1 :]
        if u - t >= 900
    ]
    rate = median(rates)
    if rate <= 0:
        return None
    return round(subset[-1][1] / rate, 1)
