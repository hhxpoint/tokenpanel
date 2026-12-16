"""桌面端端口选择：复用已有实例、避开被其他程序占用的端口。"""

from __future__ import annotations

from tokenpanel import desktop


def test_resolve_port_prefers_free(monkeypatch):
    monkeypatch.setattr(desktop, "_port_open", lambda p: False)
    monkeypatch.setattr(desktop, "_is_tokenpanel", lambda p: False)
    assert desktop._resolve_port(8765) == 8765


def test_resolve_port_reuses_existing_tokenpanel(monkeypatch):
    monkeypatch.setattr(desktop, "_port_open", lambda p: p in (8765,))
    monkeypatch.setattr(desktop, "_is_tokenpanel", lambda p: p == 8765)
    assert desktop._resolve_port(8765) == 8765


def test_resolve_port_skips_foreign_service(monkeypatch):
    monkeypatch.setattr(desktop, "_port_open", lambda p: p in (8765, 8766))
    monkeypatch.setattr(desktop, "_is_tokenpanel", lambda p: False)
    assert desktop._resolve_port(8765) == 8767


def test_resolve_port_finds_tokenpanel_behind_foreign(monkeypatch):
    monkeypatch.setattr(desktop, "_port_open", lambda p: p in (8765, 8766))
    monkeypatch.setattr(desktop, "_is_tokenpanel", lambda p: p == 8766)
    assert desktop._resolve_port(8765) == 8766
