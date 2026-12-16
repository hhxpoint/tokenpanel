"""实时同步：文件指纹变化后触发增量采集。"""

from __future__ import annotations

import time

from tokenpanel import ingest, runtime, watcher


def test_signature_detects_changes(tmp_path):
    d = tmp_path / "logs"
    d.mkdir()
    f = d / "a.jsonl"
    f.write_text("{}\n", encoding="utf-8")
    sig1 = watcher._sig([d])
    # 同尺寸但 mtime 变化也要被发现（改写同一行）
    time.sleep(0.02)
    f.write_text('{"x":1}\n', encoding="utf-8")
    sig2 = watcher._sig([d])
    assert sig2 != sig1
    (d / "b.jsonl").write_text("{}\n", encoding="utf-8")
    sig3 = watcher._sig([d])
    assert sig3[0] == sig2[0] + 1 and sig3 != sig2


def test_watcher_triggers_ingest_on_change(app_home, tmp_path, monkeypatch):
    d = tmp_path / "watch"
    d.mkdir()
    f = d / "session.jsonl"
    f.write_text("{}\n", encoding="utf-8")
    calls = {"n": 0}

    def fake_run(prepared=False, **kwargs):
        calls["n"] += 1
        return {"status": "ok", "elapsed_ms": 5, "sources": {"fake": {"added": 1}}}

    monkeypatch.setattr(ingest, "watch_targets", lambda: [d])
    monkeypatch.setattr(ingest, "run", fake_run)
    runtime.SCAN.update(running=False)
    w = watcher.Watcher(interval=1.0, debounce=0.05)
    w.start()
    try:
        time.sleep(0.2)
        f.write_text('{"x":1}\n', encoding="utf-8")
        deadline = time.time() + 4
        while calls["n"] == 0 and time.time() < deadline:
            time.sleep(0.1)
        assert calls["n"] >= 1, "文件变化后应自动触发采集"
        assert runtime.WATCH["enabled"] is True
        assert runtime.WATCH["triggers"] >= 1
    finally:
        w.stop()
        w.join(timeout=3)
    assert runtime.WATCH["enabled"] is False


def test_watcher_disabled_returns_none(monkeypatch):
    assert watcher.start(interval=0) is None
