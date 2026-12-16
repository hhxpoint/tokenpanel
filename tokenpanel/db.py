"""SQLite 存储层。

三张核心表，刻意分开：
- usage_event      逐次调用的 token 事件（可多次累加），并携带耗时/状态/积分等请求级细节
- credit_snapshot  会话级累计快照（WorkBuddy 的 credit/上下文占用，只能覆盖不能累加）
- session_meta     会话元信息（标题、项目、时间范围），供会话浏览使用

混在一起会导致重复计数，这是本设计最重要的约束。
"""

from __future__ import annotations

import sqlite3
import time
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS usage_event (
    client         TEXT    NOT NULL,
    session_id     TEXT    NOT NULL,
    event_key      TEXT    NOT NULL,
    ts             INTEGER NOT NULL,
    project        TEXT,
    model          TEXT,
    input          INTEGER NOT NULL DEFAULT 0,
    output         INTEGER NOT NULL DEFAULT 0,
    cache_read     INTEGER NOT NULL DEFAULT 0,
    cache_write    INTEGER NOT NULL DEFAULT 0,
    reasoning      INTEGER NOT NULL DEFAULT 0,
    cost_usd       REAL,
    cost_src       TEXT,
    precision      TEXT    NOT NULL DEFAULT 'exact',
    provider       TEXT,
    credits        REAL,
    latency_ms     INTEGER,
    first_token_ms INTEGER,
    status         TEXT    NOT NULL DEFAULT 'ok',
    source         TEXT,
    PRIMARY KEY (client, session_id, event_key)
);
CREATE INDEX IF NOT EXISTS idx_ev_ts ON usage_event(ts);
CREATE INDEX IF NOT EXISTS idx_ev_client_ts ON usage_event(client, ts);
CREATE INDEX IF NOT EXISTS idx_ev_project ON usage_event(project);

CREATE TABLE IF NOT EXISTS credit_snapshot (
    client       TEXT    NOT NULL,
    session_id   TEXT    NOT NULL,
    ts           INTEGER NOT NULL,
    project      TEXT,
    model        TEXT,
    used         INTEGER NOT NULL DEFAULT 0,
    size         INTEGER NOT NULL DEFAULT 0,
    credits      REAL,
    detail_json  TEXT,
    PRIMARY KEY (client, session_id)
);
CREATE INDEX IF NOT EXISTS idx_cs_ts ON credit_snapshot(ts);

CREATE TABLE IF NOT EXISTS source_file (
    path       TEXT PRIMARY KEY,
    client     TEXT,
    mtime      REAL,
    size       INTEGER,
    last_scan  INTEGER,
    events     INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS scan_log (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ts      INTEGER,
    client  TEXT,
    files   INTEGER,
    added   INTEGER,
    errors  TEXT
);

CREATE TABLE IF NOT EXISTS session_meta (
    client       TEXT    NOT NULL,
    session_id   TEXT    NOT NULL,
    title        TEXT,
    project      TEXT,
    model        TEXT,
    first_ts     INTEGER,
    last_ts      INTEGER,
    source       TEXT,
    path         TEXT,
    extra_json   TEXT,
    PRIMARY KEY (client, session_id)
);
CREATE INDEX IF NOT EXISTS idx_sm_last_ts ON session_meta(last_ts);
"""

# 20 列，顺序必须与 Adapter.event() 的返回值严格一致
EVENT_COLUMNS = (
    "client", "session_id", "event_key", "ts", "project", "model",
    "input", "output", "cache_read", "cache_write", "reasoning",
    "cost_usd", "cost_src", "precision",
    "provider", "credits", "latency_ms", "first_token_ms", "status", "source",
)
EVENT_COLS_SQL = ", ".join(EVENT_COLUMNS)
EVENT_PLACEHOLDERS = ",".join("?" * len(EVENT_COLUMNS))

# 兼容旧调用：只有前 14 列的事件补齐请求级字段
_LEGACY_DEFAULTS = (None, None, None, None, "ok", None)


def _norm_event(row: tuple | list) -> tuple:
    n = len(row)
    if n == len(EVENT_COLUMNS):
        return tuple(row)
    if n == 14:
        return tuple(row) + _LEGACY_DEFAULTS
    if n < 14:
        return tuple(row) + (0,) * (14 - n) + _LEGACY_DEFAULTS
    return tuple(row[: len(EVENT_COLUMNS)])


def connect(path: Path | None = None) -> sqlite3.Connection:
    """打开数据库；文件损坏时隔离并重建，避免用户直接卡死。"""
    target = Path(path or config.DB_PATH)
    try:
        return _open(target)
    except sqlite3.DatabaseError:
        quarantine(target)
        return _open(target)


def _open(target: Path) -> sqlite3.Connection:
    config.ensure_dirs()
    conn = sqlite3.connect(target)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA busy_timeout=8000")  # 多进程并发时等待而不是立刻失败
        conn.executescript(SCHEMA)
        _migrate(conn)
        return conn
    except Exception:
        # 必须释放句柄，否则后面无法改名隔离损坏文件
        conn.close()
        raise


def quarantine(target: Path) -> Path | None:
    """把损坏的库改名保留（便于排查），并清掉 wal/shm。"""
    if not target.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest: Path | None = target.with_name(f"{target.stem}.corrupt-{stamp}{target.suffix}")
    try:
        if dest is None:
            return None
        target.rename(dest)
    except OSError:
        try:
            target.unlink()
        except OSError:
            return None
        dest = None
    for suffix in ("-wal", "-shm"):
        side = Path(str(target) + suffix)
        if side.exists():
            try:
                side.unlink()
            except OSError:
                pass
    return dest


SCHEMA_VERSION = 4


def schema_version(conn: sqlite3.Connection) -> int:
    return int(conn.execute("PRAGMA user_version").fetchone()[0])


def _migrate(conn: sqlite3.Connection) -> None:
    """按 `PRAGMA user_version` 逐级升级，避免用户删库重扫。

    v1：初始四张表（由 SCHEMA 的 CREATE IF NOT EXISTS 保证）
    v2：usage_event 补 cost_src，区分「原生成本」与「按价格表回算」
    v3：补查询索引，热力图与趋势不再全表扫
    v4：请求级细节（provider/credits/延迟/首字/状态/来源）+ session_meta 表

    每一步都必须幂等：老库可能停在任意版本，也可能被手工改过。
    """
    version = schema_version(conn)

    if version < 2:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(usage_event)")}
        if "cost_src" not in cols:
            conn.execute("ALTER TABLE usage_event ADD COLUMN cost_src TEXT")

    if version < 3:
        # (client, ts) 与 (ts) 已由初始 schema 建好，这里只补缺的那个，
        # 顺手清掉早期试做时的重复索引
        conn.execute("DROP INDEX IF EXISTS idx_usage_ts")
        conn.execute("DROP INDEX IF EXISTS idx_usage_client_ts")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_credit_client ON credit_snapshot(client)")

    if version < 4:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(usage_event)")}
        additions = (
            ("provider", "TEXT"),
            ("credits", "REAL"),
            ("latency_ms", "INTEGER"),
            ("first_token_ms", "INTEGER"),
            ("status", "TEXT DEFAULT 'ok'"),
            ("source", "TEXT"),
        )
        for name, ddl in additions:
            if name not in cols:
                conn.execute(f"ALTER TABLE usage_event ADD COLUMN {name} {ddl}")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS session_meta ("
            " client TEXT NOT NULL, session_id TEXT NOT NULL, title TEXT, project TEXT,"
            " model TEXT, first_ts INTEGER, last_ts INTEGER, source TEXT, path TEXT,"
            " extra_json TEXT, PRIMARY KEY (client, session_id))"
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sm_last_ts ON session_meta(last_ts)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ev_provider ON usage_event(provider)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ev_client_status ON usage_event(client, status)")

    if version != SCHEMA_VERSION:
        # PRAGMA 不支持参数绑定，这里是整数常量
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.commit()


@contextmanager
def session(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------- 写入

_EVENT_UPSERT = f"""
INSERT INTO usage_event ({EVENT_COLS_SQL}) VALUES ({EVENT_PLACEHOLDERS})
ON CONFLICT(client, session_id, event_key) DO UPDATE SET
    ts = CASE
        WHEN usage_event.ts IS NULL OR usage_event.ts = 0 THEN excluded.ts
        WHEN excluded.ts IS NULL OR excluded.ts = 0 THEN usage_event.ts
        ELSE MIN(usage_event.ts, excluded.ts)
    END,
    project = COALESCE(usage_event.project, excluded.project),
    model = COALESCE(NULLIF(usage_event.model, ''), excluded.model),
    input = MAX(usage_event.input, excluded.input),
    output = MAX(usage_event.output, excluded.output),
    cache_read = MAX(usage_event.cache_read, excluded.cache_read),
    cache_write = MAX(usage_event.cache_write, excluded.cache_write),
    reasoning = MAX(usage_event.reasoning, excluded.reasoning),
    credits = CASE
        WHEN usage_event.credits IS NULL THEN excluded.credits
        WHEN excluded.credits IS NULL THEN usage_event.credits
        ELSE MAX(usage_event.credits, excluded.credits)
    END,
    provider = CASE
        WHEN usage_event.provider IS NULL OR usage_event.provider = '' THEN excluded.provider
        WHEN excluded.provider IS NOT NULL AND excluded.provider != ''
             AND usage_event.provider LIKE '%本地会话' AND excluded.provider NOT LIKE '%本地会话'
            THEN excluded.provider
        ELSE usage_event.provider
    END,
    latency_ms = CASE
        WHEN usage_event.latency_ms IS NULL OR usage_event.latency_ms <= 0 THEN excluded.latency_ms
        ELSE usage_event.latency_ms
    END,
    first_token_ms = CASE
        WHEN usage_event.first_token_ms IS NULL OR usage_event.first_token_ms <= 0 THEN excluded.first_token_ms
        ELSE usage_event.first_token_ms
    END,
    status = CASE
        WHEN excluded.status IS NOT NULL AND excluded.status != 'ok' THEN excluded.status
        ELSE usage_event.status
    END,
    source = CASE
        WHEN excluded.cost_src = 'native' AND excluded.source IS NOT NULL THEN excluded.source
        ELSE COALESCE(usage_event.source, excluded.source)
    END,
    precision = CASE
        WHEN usage_event.precision = 'exact' THEN 'exact'
        ELSE COALESCE(excluded.precision, usage_event.precision)
    END,
    cost_usd = CASE
        WHEN excluded.cost_src = 'native' AND (usage_event.cost_src IS NULL OR usage_event.cost_src != 'native')
            THEN excluded.cost_usd
        WHEN usage_event.cost_src = 'native' THEN usage_event.cost_usd
        ELSE COALESCE(usage_event.cost_usd, excluded.cost_usd)
    END,
    cost_src = CASE
        WHEN excluded.cost_src = 'native' AND (usage_event.cost_src IS NULL OR usage_event.cost_src != 'native')
            THEN 'native'
        ELSE usage_event.cost_src
    END
"""


def upsert_events(conn: sqlite3.Connection, rows: Iterable[tuple]) -> int:
    """写入或合并事件，返回实际新增的条数。

    冲突合并规则：token 取较大值（流式快照补全）、项目/供应商等缺失字段互补、
    延迟与首字优先取有效值、原生成本（如 CC Switch 请求日志）覆盖回算成本。
    """
    data = [_norm_event(r) for r in rows]
    if not data:
        return 0
    before = conn.execute("SELECT COUNT(*) FROM usage_event").fetchone()[0]
    conn.executemany(_EVENT_UPSERT, data)
    after = conn.execute("SELECT COUNT(*) FROM usage_event").fetchone()[0]
    return int(after - before)


def upsert_credits(conn: sqlite3.Connection, rows: Iterable[tuple]) -> int:
    before = conn.total_changes
    conn.executemany(
        """INSERT INTO credit_snapshot
           (client, session_id, ts, project, model, used, size, credits, detail_json)
           VALUES (?,?,?,?,?,?,?,?,?)
           ON CONFLICT(client, session_id) DO UPDATE SET
             ts=excluded.ts, project=excluded.project, model=excluded.model,
             used=excluded.used, size=excluded.size, credits=excluded.credits,
             detail_json=excluded.detail_json""",
        rows,
    )
    return conn.total_changes - before


def upsert_sessions(conn: sqlite3.Connection, rows: Iterable[tuple]) -> int:
    """写入会话元信息，返回新增条数。

    行格式：(client, session_id, title, project, model, first_ts, last_ts, source, path, extra_json)
    """
    data = list(rows)
    if not data:
        return 0
    before = conn.execute("SELECT COUNT(*) FROM session_meta").fetchone()[0]
    conn.executemany(
        """INSERT INTO session_meta
           (client, session_id, title, project, model, first_ts, last_ts, source, path, extra_json)
           VALUES (?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(client, session_id) DO UPDATE SET
             title = COALESCE(NULLIF(excluded.title, ''), session_meta.title),
             project = COALESCE(NULLIF(excluded.project, ''), session_meta.project),
             model = COALESCE(NULLIF(excluded.model, ''), session_meta.model),
             first_ts = CASE
                 WHEN session_meta.first_ts IS NULL THEN excluded.first_ts
                 WHEN excluded.first_ts IS NULL THEN session_meta.first_ts
                 ELSE MIN(session_meta.first_ts, excluded.first_ts)
             END,
             last_ts = CASE
                 WHEN session_meta.last_ts IS NULL THEN excluded.last_ts
                 WHEN excluded.last_ts IS NULL THEN session_meta.last_ts
                 ELSE MAX(session_meta.last_ts, excluded.last_ts)
             END,
             source = COALESCE(excluded.source, session_meta.source),
             path = COALESCE(NULLIF(excluded.path, ''), session_meta.path),
             extra_json = COALESCE(excluded.extra_json, session_meta.extra_json)""",
        data,
    )
    after = conn.execute("SELECT COUNT(*) FROM session_meta").fetchone()[0]
    return int(after - before)


def mark_file(conn: sqlite3.Connection, path: str, client: str, mtime: float, size: int, events: int) -> None:
    conn.execute(
        """INSERT INTO source_file (path, client, mtime, size, last_scan, events)
           VALUES (?,?,?,?,?,?)
           ON CONFLICT(path) DO UPDATE SET
             client=excluded.client,
             mtime=excluded.mtime, size=excluded.size,
             last_scan=excluded.last_scan, events=excluded.events""",
        (path, client, mtime, size, int(time.time()), events),
    )


def should_scan(conn: sqlite3.Connection, path: str, mtime: float, size: int) -> bool:
    row = conn.execute("SELECT mtime, size FROM source_file WHERE path=?", (path,)).fetchone()
    if row is None:
        return True
    # mtime 相同且大小相同视为未变
    return not (abs(row["mtime"] - mtime) < 1e-6 and row["size"] == size)


def log_scan(conn: sqlite3.Connection, client: str, files: int, added: int, errors: str = "") -> None:
    conn.execute(
        "INSERT INTO scan_log (ts, client, files, added, errors) VALUES (?,?,?,?,?)",
        (int(time.time()), client, files, added, errors[:2000]),
    )


# ---------------------------------------------------------------- 读取（通用聚合）

def totals_by_client(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT client,
                  COUNT(*)                    AS calls,
                  SUM(input)                  AS input,
                  SUM(output)                 AS output,
                  SUM(cache_read)             AS cache_read,
                  SUM(cache_write)            AS cache_write,
                  SUM(reasoning)              AS reasoning,
                  SUM(cost_usd)               AS cost_usd,
                  SUM(COALESCE(credits,0))    AS credits,
                  MIN(ts) AS first_ts, MAX(ts) AS last_ts
           FROM usage_event
           GROUP BY client ORDER BY SUM(input+output+cache_read+cache_write) DESC"""
    ).fetchall()


def daily_by_client(conn: sqlite3.Connection, since_ms: int) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT client, ts/86400000 AS day,
                  SUM(input) AS input, SUM(output) AS output,
                  SUM(cache_read) AS cache_read, SUM(cache_write) AS cache_write,
                  SUM(cost_usd) AS cost_usd
           FROM usage_event WHERE ts >= ?
           GROUP BY client, day ORDER BY day""",
        (since_ms,),
    ).fetchall()


def by_model(conn: sqlite3.Connection, since_ms: int) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT client, COALESCE(model,'(unknown)') AS model,
                  COUNT(*) AS calls,
                  SUM(input+output+cache_read+cache_write) AS tokens,
                  SUM(cost_usd) AS cost_usd
           FROM usage_event WHERE ts >= ?
           GROUP BY client, model ORDER BY tokens DESC LIMIT 50""",
        (since_ms,),
    ).fetchall()


def by_project(conn: sqlite3.Connection, since_ms: int, limit: int = 30) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT client, COALESCE(project,'(unknown)') AS project,
                  SUM(input+output+cache_read+cache_write) AS tokens,
                  SUM(cost_usd) AS cost_usd,
                  MAX(ts) AS last_ts
           FROM usage_event WHERE ts >= ?
           GROUP BY client, project ORDER BY tokens DESC LIMIT ?""",
        (since_ms, limit),
    ).fetchall()


def recent_sessions(conn: sqlite3.Connection, since_ms: int, limit: int = 60) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT client, session_id, project, model,
                  MIN(ts) AS start_ts, MAX(ts) AS end_ts, COUNT(*) AS calls,
                  SUM(input+output+cache_read+cache_write) AS tokens,
                  SUM(cost_usd) AS cost_usd
           FROM usage_event WHERE ts >= ?
           GROUP BY client, session_id
           ORDER BY end_ts DESC LIMIT ?""",
        (since_ms, limit),
    ).fetchall()


def credit_rows(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT client, session_id, ts, project, model, used, size, credits
           FROM credit_snapshot ORDER BY ts DESC"""
    ).fetchall()
