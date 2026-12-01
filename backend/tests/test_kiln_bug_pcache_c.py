"""争用失败测（pcache 轨）：双改硬度互盖读缓存。"""
from __future__ import annotations

from _kiln_b08_shared import check_双改不互盖


def test_pcache_双改不互盖读缓存():
    check_双改不互盖("CRV-PC08C")
