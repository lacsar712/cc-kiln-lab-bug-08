"""工艺最低硬度页缓存切流：只报修后现行轨，不再硬编陈旧指纹。"""
from __future__ import annotations

from app.services import hardcache as core


def board():
    return core.dashboard()


def append_cutover(ref_id: int, note: str = "") -> dict:
    core.reconcile_lane(note or f"cutover-{ref_id}")
    d = board()
    d["ref_id"] = ref_id
    return d


def stale_refresh_guard() -> dict:
    return {
        "reject_refresh": core.reject_refresh(),
        "stale": False,
        "chip": core.panel_chip(),
    }
