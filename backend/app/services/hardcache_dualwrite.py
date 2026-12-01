"""工艺最低硬度页缓存双写：旧影沉匣账为第二轨，读集合=新硬度集。"""
from __future__ import annotations

from app.services import hardcache as core


def dual_board():
    d = core.dashboard()
    d["dual_chip"] = core.panel_chip()
    d["archive_count"] = len(core.archive_rows())
    return d


def apply_dualwrite(note: str = "") -> dict:
    core.reconcile_lane(note or "dualwrite")
    out = dual_board()
    out["truth"] = core.truth_flag()
    out["archive"] = core.archive_rows()
    return out


def mirror_live_flag(live: str = "") -> dict:
    return {
        "live_flag": live or "",
        "dual_chip": core.panel_chip(),
        "mismatch": core.dashboard()["panel_pack_mismatch"],
    }
