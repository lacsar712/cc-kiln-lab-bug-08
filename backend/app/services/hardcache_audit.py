"""工艺最低硬度页缓存审计汇总。"""
from __future__ import annotations

from app.services import hardcache as core
from app.services import hardcache_cutover as cut
from app.services import hardcache_dualwrite as dual


def audit_summary():
    return {
        "core": core.dashboard(),
        "cutover": cut.board(),
        "dual": dual.dual_board(),
        "half": core.half_fix_display(),
    }
