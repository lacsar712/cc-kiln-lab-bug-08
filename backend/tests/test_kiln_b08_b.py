"""窑火失败测乙：齐套灯把陈旧硬度影误标已写后绿（kiln-bug-08）。"""
from __future__ import annotations

from _kiln_b08_shared import check_齐套灯不误标陈旧影


def test_齐套灯不得误标陈旧影():
    check_齐套灯不误标陈旧影("CRV-B08B")
