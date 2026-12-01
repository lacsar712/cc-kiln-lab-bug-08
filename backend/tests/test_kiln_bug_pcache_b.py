"""窑火失败测乙（pcache 轨）：齐套灯误标陈旧硬度影为已写后绿。"""
from __future__ import annotations

from _kiln_b08_shared import check_齐套灯不误标陈旧影


def test_pcache_齐套灯不误标陈旧影():
    check_齐套灯不误标陈旧影("CRV-PC08B")
