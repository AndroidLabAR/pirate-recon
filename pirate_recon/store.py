"""SQLite storage: response cache, call ledger (limits), research tables."""
from __future__ import annotations

import json
import os
import sqlite3
import time
from datetime import datetime, timedelta, timezone

SCHEMA = """
create table if not exists cache(
    k text primary key, endpoint text, body text, ts real, empty integer default 0);
create table if not exists calls(
    id integer primary key autoincrement, ts real, endpoint text, category text,
    key_label text, counted integer default 1);
create table if not exists terrain(
    id integer primary key autoincrement, niche text, kind text, platform text, ref text,
    author text, title text, views integer, likes integer, score integer,
    subreddit text, meta text, ts real);
create table if not exists hooks(
    id integer primary key autoincrement, niche text, platform text, ref text, author text,
    line text, pattern text, views integer, likes integer, ts real);
create table if not exists objections(
    id integer primary key autoincrement, niche text, phrase text, sub text, title text,
    score integer, url text, kind text default 'objection', ts real);
create table if not exists gaps(
    id integer primary key autoincrement, niche text, question text, n integer,
    likes integer, url text, ts real);
create table if not exists poach(
    id integer primary key autoincrement, competitor text, platform text, author text,
    text text, likes integer, url text, ts real);
create table if not exists vetting(
    id integer primary key autoincrement, platform text, handle text, followers integer,
    median_views real, max_views integer, min_views integer, engagement real,
    spike real, verdict text, ts real);
create table if not exists mentions(
    id integer primary key autoincrement, brand text, platform text, title text,
    url text, author text, views integer, ts real);
create table if not exists snapshots(
    id integer primary key autoincrement, kind text, ref text, n integer, ts real);
"""


def utc_day_start(now: float | None = None) -> float:
    now = time.time() if now is None else now
    dt = datetime.fromtimestamp(now, tz=timezone.utc)
    return dt.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def next_utc_midnight(now: float | None = None) -> float:
    return utc_day_start(now) + 86400


class Store:
    def __init__(self, path: str | None = None):
        self.path = path or os.environ.get("PIRATE_DB", "pirate.db")
        self.db = sqlite3.connect(self.path)
        self.db.executescript(SCHEMA)
        self.db.commit()

    # ----- cache -----
    def cache_get(self, key: str, ttl: float):
        row = self.db.execute("select body, ts, empty from cache where k=?", (key,)).fetchone()
        if row and time.time() - row[1] < ttl:
            return json.loads(row[0]), bool(row[2])
        return None

    def cache_put(self, key: str, endpoint: str, data, empty: bool = False) -> None:
        self.db.execute(
            "insert or replace into cache(k, endpoint, body, ts, empty) values(?,?,?,?,?)",
            (key, endpoint, json.dumps(data, ensure_ascii=False), time.time(), int(empty)))
        self.db.commit()

    def cache_clear(self, older_than: float | None = None) -> int:
        if older_than is None:
            cur = self.db.execute("delete from cache")
        else:
            cur = self.db.execute("delete from cache where ts < ?", (time.time() - older_than,))
        self.db.commit()
        return cur.rowcount

    def cache_stats(self) -> tuple[int, int]:
        total = self.db.execute("select count(*) from cache").fetchone()[0]
        empty = self.db.execute("select count(*) from cache where empty=1").fetchone()[0]
        return total, empty

    # ----- call ledger -----
    def record_call(self, endpoint: str, category: str, key_label: str) -> int:
        cur = self.db.execute(
            "insert into calls(ts, endpoint, category, key_label, counted) values(?,?,?,?,1)",
            (time.time(), endpoint, category, key_label))
        self.db.commit()
        return int(cur.lastrowid)

    def uncount_call(self, call_id: int) -> None:
        self.db.execute("update calls set counted=0 where id=?", (call_id,))
        self.db.commit()

    def usage(self, now: float | None = None) -> dict:
        now = time.time() if now is None else now
        day = utc_day_start(now)
        q = lambda sql, args: self.db.execute(sql, args).fetchone()[0]
        by_cat = dict(self.db.execute(
            "select category, count(*) from calls where counted=1 and ts>=? group by category",
            (day,)).fetchall())
        return {
            "hour": q("select count(*) from calls where counted=1 and ts>?", (now - 3600,)),
            "day": q("select count(*) from calls where counted=1 and ts>=?", (day,)),
            "by_category": by_cat,
            "uncounted_today": q("select count(*) from calls where counted=0 and ts>=?", (day,)),
        }

    def oldest_in_hour(self, now: float | None = None) -> float | None:
        now = time.time() if now is None else now
        row = self.db.execute(
            "select min(ts) from calls where counted=1 and ts>?", (now - 3600,)).fetchone()
        return row[0] if row else None

    # ----- generic helpers -----
    def execute(self, sql: str, args=()):
        cur = self.db.execute(sql, args)
        self.db.commit()
        return cur

    def query(self, sql: str, args=()):
        return self.db.execute(sql, args).fetchall()

    def close(self) -> None:
        self.db.close()
