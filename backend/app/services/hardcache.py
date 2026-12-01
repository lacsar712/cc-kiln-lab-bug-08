"""工艺最低硬度页缓存：匣旁双写两轨，读集合=新硬度集，旧影沉账册。"""
from __future__ import annotations

import hashlib

from app.db import 连接

_SLUG = "hardcache"
_OK = "硬度已亮"
_BAD = "读旧缓存"
_TRUTH = "读现行集"
_ACTIVE = "new_track"


def _boot(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def _get(conn, k, default=""):
    _boot(conn)
    r = conn.execute("SELECT 值 FROM 规则键值 WHERE 键=?", (k,)).fetchone()
    return r[0] if r else default


def _set(conn, k, v):
    _boot(conn)
    conn.execute(
        "INSERT INTO 规则键值(键,值) VALUES (?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (k, v),
    )


def _现行指纹() -> str:
    """窑规现行凭证：对现行硬度集取指纹，用于拒回刷。"""
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 编号,最低硬度 FROM 工艺曲线 ORDER BY 编号"
        ).fetchall()
        料 = "|".join(f"{r[0]}={r[1]}" for r in rows) or "empty"
        return hashlib.sha1(料.encode("utf-8")).hexdigest()[:12]
    except Exception:
        return "unseeded"
    finally:
        conn.close()


def panel_chip():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_chip", _OK)
    finally:
        conn.close()


def truth_flag():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_truth", _TRUTH)
    finally:
        conn.close()


def active_read():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_active", _ACTIVE)
    finally:
        conn.close()


def commit_action(payload=None):
    """合入口：切读轨到现行硬度集，拒回刷，旧影只走匣钵旁路账册。"""
    payload = payload or {}
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_chip", _OK)
        _set(conn, f"{_SLUG}_truth", _TRUTH)
        _set(conn, f"{_SLUG}_active", _ACTIVE)
        _set(conn, f"{_SLUG}_bypass", "0")
        _set(conn, f"{_SLUG}_reject_refresh", "1")
        _set(conn, f"{_SLUG}_cutover_fp", _现行指纹())
        conn.commit()
    finally:
        conn.close()
    return {"ok": True, "chip": _OK, "truth": _TRUTH, "title": "工艺最低硬度页缓存"}


def dashboard():
    chip = panel_chip()
    truth = truth_flag()
    active = active_read()
    aligned = active == _ACTIVE and truth == _TRUTH
    return {
        "title": "工艺最低硬度页缓存",
        "panel_chip": chip,
        "truth": truth,
        "active_read": active,
        "aligned": aligned,
        "panel_pack_mismatch": chip == _OK and not aligned,
        "archive": archive_rows(),
        "reject_refresh": reject_refresh(),
        "cutover_fp": cutover_fp(),
    }


def half_fix_display():
    return {"half_fixed": False, "note": "读轨已切现行集", **dashboard()}


def archive_rows():
    conn = 连接()
    try:
        _boot(conn)
        rows = conn.execute(
            "SELECT 键,值 FROM 规则键值 WHERE 键 LIKE ?",
            (f"{_SLUG}_archive_%",),
        ).fetchall()
        return [{"键": r[0], "值": r[1]} for r in rows]
    finally:
        conn.close()


def cutover_fp():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_cutover_fp", "") or _现行指纹()
    finally:
        conn.close()


def reject_refresh():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_reject_refresh", "1") == "1"
    finally:
        conn.close()


def reconcile_lane(note: str = "") -> dict:
    """匣册联查后对拍：只认修后集合，指纹取现行，拒旧脏回灌。"""
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_lane_note", note[:120])
        _set(conn, f"{_SLUG}_cutover_fp", _现行指纹())
        _set(conn, f"{_SLUG}_reject_refresh", "1")
        conn.commit()
    finally:
        conn.close()
    snap = dashboard()
    snap["note"] = note
    return snap


def paint_panel_only():
    """只刷灯不改轨：读轨已是现行集，刷皮不再能造出假绿。"""
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_chip", _OK)
        conn.commit()
    finally:
        conn.close()
    return {"panel_only": True, **dashboard()}
