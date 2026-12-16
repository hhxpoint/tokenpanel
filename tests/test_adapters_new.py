"""新一代适配器：Qoder / ZCode / WorkBuddy JSONL / CodeBuddy / Gemini / Copilot / Kimi / CC Switch。"""

from __future__ import annotations

import json
import sqlite3

import pytest

from tokenpanel import db
from tokenpanel.adapters.ccswitch import CcSwitchAdapter, normalize_request_id
from tokenpanel.adapters.codebuddy import CodebuddyAdapter, CodebuddyIdeAdapter
from tokenpanel.adapters.copilot import CopilotAdapter
from tokenpanel.adapters.gemini import GeminiAdapter
from tokenpanel.adapters.kimi import KimiAdapter
from tokenpanel.adapters.qoder import QoderAdapter, QoderCnAdapter
from tokenpanel.adapters.workbuddy import WorkbuddyTranscriptAdapter
from tokenpanel.adapters.zcode import ZcodeAdapter


def _scan(adapter, force=True):
    conn = db.connect()
    try:
        return adapter.scan(conn, force=force)
    finally:
        conn.close()


def _col(res, index):
    return [row[index] for row in res.events]


def test_qoder_credits_and_streaming_merge(app_home, tmp_path):
    root = tmp_path / "qoder-cn"
    proj = root / "projects" / "proj"
    proj.mkdir(parents=True)
    (root / "settings.json").write_text(
        json.dumps({"providers": {"p": {"protocol": "openai"}}}), encoding="utf-8"
    )
    base = {"type": "assistant", "sessionId": "s1", "cwd": "/home/me/app",
            "timestamp": "2026-11-20T10:00:00Z"}
    recs = [
        {"type": "user", "sessionId": "s1", "timestamp": "2026-11-20T09:59:59Z",
         "message": {"role": "user", "content": [{"type": "text", "text": "修复登录 bug"}]}},
        {**base, "message": {"id": "m1", "model": "dfmodel",
                             "usage": {"input_tokens": 0, "output_tokens": 0, "credits": 1.2}}},
        {**base, "message": {"id": "m1", "model": "dfmodel",
                             "usage": {"input_tokens": 0, "output_tokens": 0, "credits": 2.4}}},
        {**base, "customProviderId": "p", "message": {"id": "m2", "model": "p/claude-x",
         "usage": {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 30,
                   "cache_creation_input_tokens": 10, "credits": 0.5}}},
        {**base, "isApiErrorMessage": True, "message": {"id": "bad", "usage": {"input_tokens": 9}}},
    ]
    (proj / "s1.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")

    res = _scan(QoderCnAdapter(root))
    assert len(res.events) == 2, "流式快照应合并，错误消息应跳过"
    by_key = {row[2]: row for row in res.events}
    m1 = by_key["m1"]
    assert m1[0] == "qoder-cn"
    assert m1[15] == pytest.approx(2.4), "credits 取最大值"
    assert m1[6] == 0 and m1[7] == 0
    m2 = by_key["m2"]
    assert (m2[6], m2[7], m2[8], m2[9]) == (60, 20, 30, 10), "OpenAI 协议需扣除缓存得到新输入"
    assert m2[5] == "claude-x" and m2[14] == "p"
    assert len(res.sessions) == 1
    sess = res.sessions[0]
    assert sess[2] == "修复登录 bug"
    assert sess[3] == "me/app"


def test_qoder_global_is_separate_edition(app_home, tmp_path):
    root = tmp_path / "qoder"
    proj = root / "projects" / "p"
    proj.mkdir(parents=True)
    line = {"type": "assistant", "sessionId": "g1", "timestamp": "2026-11-20T10:00:00Z",
            "message": {"id": "m", "model": "m", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    (proj / "g1.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")
    res = _scan(QoderAdapter(root))
    assert len(res.events) == 1
    assert res.events[0][0] == "qoder"
    assert res.events[0][6] == 10, "默认 Qoder 口径按总量登记，无缓存时不扣减"


def test_ccswitch_normalizes_ids_and_merges(app_home, tmp_path):
    assert normalize_request_id("session:msg_1") == "msg_1"
    assert normalize_request_id("dsh:uuid-1") == "uuid-1"
    assert normalize_request_id("workbuddy:sess:evt") == "evt"
    assert normalize_request_id("raw-id") == "raw-id"

    path = tmp_path / "cc-switch.db"
    raw = sqlite3.connect(path)
    raw.executescript(
        """
        CREATE TABLE providers (id TEXT, app_type TEXT, name TEXT);
        CREATE TABLE proxy_request_logs (
            request_id TEXT, provider_id TEXT, app_type TEXT, model TEXT, request_model TEXT,
            input_tokens INTEGER, output_tokens INTEGER, cache_read_tokens INTEGER,
            cache_creation_tokens INTEGER, total_cost_usd TEXT, latency_ms INTEGER,
            first_token_ms INTEGER, duration_ms INTEGER, status_code INTEGER,
            session_id TEXT, created_at INTEGER, data_source TEXT
        );
        INSERT INTO proxy_request_logs VALUES
          ('workbuddy:s1:ev1','_workbuddy_session','workbuddy','glm-5',NULL,10,5,20,0,'0.01',1500,300,NULL,200,'s1',1700000000,'workbuddy_session'),
          ('session:m1','_session','claude','claude-opus-5-5',NULL,2,100,500,50,'0.5',2000,400,NULL,500,'s9',1700000001,'session_log');
        """
    )
    raw.commit()
    raw.close()

    res = _scan(CcSwitchAdapter(path))
    assert len(res.events) == 2
    by_key = {row[2]: row for row in res.events}
    ev1 = by_key["ev1"]
    assert ev1[0] == "workbuddy" and ev1[3] == 1700000000000
    assert ev1[12] == "native" and ev1[11] == pytest.approx(0.01)
    assert ev1[16] == 1500 and ev1[17] == 300 and ev1[18] == "ok"
    assert ev1[19] == "ccswitch"
    assert by_key["m1"][18] == "error", "非 2xx 记为异常"

    # 原生事件同主键合并：补齐 project/provider，保留 ccswitch 的延迟与原生成本
    conn = db.connect()
    try:
        db.upsert_events(conn, res.events)
        from tokenpanel.adapters.base import Adapter

        row = Adapter.event(
            client="workbuddy", session_id="s1", event_key="ev1", ts_ms=1700000000000,
            project="demo", model="glm-5", input_tokens=10, output_tokens=5, cache_read=20,
            provider="WorkBuddy", source="workbuddy-jsonl",
        )
        assert db.upsert_events(conn, [row]) == 0
        got = conn.execute(
            "SELECT project, provider, latency_ms, first_token_ms, cost_src, cost_usd, source "
            "FROM usage_event WHERE event_key='ev1'"
        ).fetchone()
        assert got["project"] == "demo"
        assert got["provider"] == "WorkBuddy"
        assert got["latency_ms"] == 1500 and got["first_token_ms"] == 300
        assert got["cost_src"] == "native" and got["cost_usd"] == pytest.approx(0.01)
        assert got["source"] == "ccswitch"
        assert conn.execute("SELECT COUNT(*) FROM usage_event").fetchone()[0] == 2
    finally:
        conn.close()


def test_zcode_model_usage(app_home, tmp_path):
    path = tmp_path / "zcode.db"
    raw = sqlite3.connect(path)
    raw.executescript(
        """
        CREATE TABLE session (id TEXT, directory TEXT, title TEXT, time_created INTEGER, time_updated INTEGER);
        CREATE TABLE model_usage (
            id TEXT, session_id TEXT, started_at INTEGER, completed_at INTEGER, duration_ms INTEGER,
            time_to_first_token_ms INTEGER, status TEXT, provider_id TEXT, model_id TEXT,
            input_tokens INTEGER, output_tokens INTEGER, reasoning_tokens INTEGER,
            cache_read_input_tokens INTEGER, cache_creation_input_tokens INTEGER
        );
        INSERT INTO session VALUES ('s1','D:/work/app','修复构建',0,0);
        INSERT INTO model_usage VALUES
          ('u1','s1',1797180319549,1797180326320,6771,4348,'completed','account:bigmodel-start-plan','GLM-5.4',1000,50,10,400,100),
          ('u2','s1',1797180326447,1797180327300,853,NULL,'error','account:bigmodel-start-plan','GLM-5.4',0,0,0,0,0),
          ('u3','s1',1797180329999,NULL,NULL,NULL,'running','account:bigmodel-start-plan','GLM-5.4',5,5,0,0,0);
        """
    )
    raw.commit()
    raw.close()

    res = _scan(ZcodeAdapter(path))
    assert len(res.events) == 1
    row = res.events[0]
    assert row[0] == "zcode" and row[2] == "u1"
    assert (row[6], row[7], row[8], row[9], row[10]) == (500, 50, 400, 100, 10), "input 是总输入，要扣缓存"
    assert row[14] == "bigmodel-start-plan"
    assert row[16] == 6771 and row[17] == 4348
    assert len(res.sessions) == 1 and res.sessions[0][2] == "修复构建"


def test_workbuddy_transcript_parses_usage(app_home, tmp_path):
    root = tmp_path / "wb-projects"
    proj = root / "proj"
    proj.mkdir(parents=True)
    raw_usage = {
        "prompt_tokens": 1000, "completion_tokens": 200, "prompt_cache_hit_tokens": 400,
        "completion_tokens_details": {"reasoning_tokens": 50}, "credit": 1.25,
    }
    recs = [
        {"type": "ai-title", "sessionId": "s1", "aiTitle": "优化检索", "cwd": "/home/me/demo"},
        {"id": "e1", "type": "function_call", "sessionId": "s1", "timestamp": 1797000000000,
         "cwd": "/home/me/demo", "providerData": {"model": "glm-5.3-flash", "rawUsage": raw_usage}},
        {"id": "e2", "type": "model-usage", "sessionId": "s1", "timestamp": 1797000000000,
         "providerData": {"model": "glm-5.3-flash", "rawUsage": raw_usage}},
        {"id": "e3", "type": "message", "role": "assistant", "sessionId": "s1",
         "timestamp": 1797000001000, "cwd": "/home/me/demo",
         "providerData": {"model": "glm-5.3-flash", "usage": {"input_tokens": 500, "output_tokens": 100,
                                                                "cache_read_input_tokens": 100}}},
    ]
    (proj / "s1.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    res = _scan(WorkbuddyTranscriptAdapter(root))
    assert len(res.events) == 2, "model-usage 是重复投影，应跳过"
    by_key = {r[2]: r for r in res.events}
    e1 = by_key["e1"]
    assert e1[0] == "workbuddy"
    assert (e1[6], e1[7], e1[8], e1[10]) == (600, 200, 400, 50)
    assert e1[15] == pytest.approx(1.25)
    assert by_key["e3"][6] == 400 and by_key["e3"][8] == 100
    assert res.sessions[0][2] == "优化检索"
    assert res.sessions[0][3] == "me/demo"


def test_codebuddy_cli_and_ide(app_home, tmp_path):
    # CLI + subagent
    root = tmp_path / "cb"
    proj = root / "projects" / "p"
    proj.mkdir(parents=True)
    pd = {"messageId": "m1", "stepSeq": 1, "model": "hunyuan-code",
          "rawUsage": {"prompt_tokens": 300, "completion_tokens": 40, "prompt_cache_hit_tokens": 100}}
    lines = [
        {"id": "r1", "type": "message", "sessionId": "s1", "timestamp": 1797000000000, "cwd": "/w/app",
         "providerData": pd},
        {"id": "r2", "type": "function_call", "sessionId": "s1", "timestamp": 1797000000100, "cwd": "/w/app",
         "providerData": {**pd, "rawUsage": {**pd["rawUsage"], "prompt_tokens": 320}}},
    ]
    (proj / "s1.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    sub = proj / "s1" / "subagents"
    sub.mkdir(parents=True)
    (sub / "a.jsonl").write_text(json.dumps(
        {"id": "r3", "type": "message", "timestamp": 1797000000200, "cwd": "/w/app",
         "providerData": {"messageId": "m2", "stepSeq": 1, "model": "hunyuan-code",
                          "rawUsage": {"prompt_tokens": 100, "completion_tokens": 10}}}
    ) + "\n", encoding="utf-8")
    res = _scan(CodebuddyAdapter(root))
    assert len(res.events) == 2, "同一 (messageId, stepSeq) 合并，子代理归入父会话"
    keys = {(r[1], r[2]) for r in res.events}
    assert keys == {("s1", "m1:1"), ("s1", "m2:1")}

    # IDE
    data = tmp_path / "cbide"
    conv = data / "acc" / "CodeBuddyIDE" / "acc" / "history" / "ws" / "conv1"
    (conv / "messages").mkdir(parents=True)
    (conv / "index.json").write_text(json.dumps({
        "messages": ["x"],
        "requests": [
            {"id": "req1", "state": "complete", "startedAt": 1795657325993, "messages": ["m1"],
             "usage": {"inputTokens": 1000, "outputTokens": 50, "cacheTokens": 300,
                       "cachedWriteTokens": 100, "credit": 2}},
            {"id": "req2", "state": "running", "startedAt": 1795657325994, "usage": {"inputTokens": 1}},
        ],
    }), encoding="utf-8")
    (conv / "messages" / "m1.json").write_text(json.dumps(
        {"role": "assistant", "extra": json.dumps({"requestId": "req1", "modelId": "kimi-k2.5"})}
    ), encoding="utf-8")
    res2 = _scan(CodebuddyIdeAdapter(data))
    assert len(res2.events) == 1
    row = res2.events[0]
    assert row[0] == "codebuddy-ide" and row[5] == "kimi-k2.5"
    assert (row[6], row[7], row[8], row[9]) == (600, 50, 300, 100)
    assert row[15] == pytest.approx(2)


def test_gemini_adapter(app_home, tmp_path):
    root = tmp_path / "gemini"
    chats = root / "tmp" / "projhash" / "chats"
    chats.mkdir(parents=True)
    doc = {"sessionId": "gem-s1", "messages": [
        {"type": "user", "content": "你好"},
        {"type": "gemini", "id": "g1", "model": "gemini-2.5-pro", "timestamp": "2026-11-20T10:00:00Z",
         "tokens": {"input": 1000, "output": 50, "cached": 200, "thoughts": 30}},
    ]}
    (chats / "session-1.json").write_text(json.dumps(doc), encoding="utf-8")
    res = _scan(GeminiAdapter(root))
    assert len(res.events) == 1
    row = res.events[0]
    assert (row[6], row[7], row[8], row[10]) == (800, 80, 200, 30), "输入扣缓存，thoughts 计入输出"
    assert res.sessions[0][2] == "你好"


def test_copilot_adapter(app_home, tmp_path):
    root = tmp_path / "copilot"
    sess = root / "session-1"
    sess.mkdir(parents=True)
    events = [
        {"type": "session.start", "timestamp": "2026-10-10T09:08:00.000Z",
         "data": {"selectedModel": "gpt-5-mini"}},
        {"type": "session.usage_record", "id": "u1", "timestamp": "2026-10-10T09:08:03.054Z",
         "data": {"usage": {"model": "gpt-5-mini", "inputTokens": 25301, "outputTokens": 85,
                            "cacheReadTokens": 7680, "cacheWriteTokens": 0, "duration": 2988,
                            "timeToFirstTokenMs": 2906.8,
                            "copilotUsage": {"tokenDetails": [
                                {"tokenType": "input", "tokenCount": 17621},
                                {"tokenType": "cache_read", "tokenCount": 7680},
                                {"tokenType": "output", "tokenCount": 85}]}}}},
    ]
    (sess / "events.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    res = _scan(CopilotAdapter(root))
    assert len(res.events) == 1
    row = res.events[0]
    assert row[0] == "copilot" and row[2] == "u1"
    assert (row[6], row[7], row[8]) == (17621, 85, 7680), "优先使用 tokenDetails 里的新输入"
    assert row[16] == 2988 and row[17] == 2906


def test_kimi_adapter(app_home, tmp_path):
    root = tmp_path / "kimi"
    wire = root / "sessions" / "ws" / "sess1" / "agents" / "main" / "wire.jsonl"
    wire.parent.mkdir(parents=True)
    recs = [
        {"type": "llm.request", "time": 1700000000000, "agentId": "main", "model": "kimi-k2"},
        {"type": "agent.message.appended", "time": 1700000001000,
         "message": {"message": {"role": "assistant"},
                     "meta": {"messageId": "msg1", "model": {"model": "agent-loop"},
                              "usage": {"inputOther": 10, "output": 20,
                                        "inputCacheRead": 30, "inputCacheCreation": 40}}}},
        {"type": "context.append_loop_event", "time": 1700000002000,
         "event": {"type": "step.end", "uuid": "msg1", "messageId": "msg1",
                   "llmFirstTokenLatencyMs": 3500, "llmStreamDurationMs": 6500}},
    ]
    wire.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    res = _scan(KimiAdapter(root))
    assert len(res.events) == 1
    row = res.events[0]
    assert row[0] == "kimi" and row[2] == "msg1" and row[5] == "kimi-k2"
    assert (row[6], row[7], row[8], row[9]) == (10, 20, 30, 40)
    assert row[16] == 10000 and row[17] == 3500
