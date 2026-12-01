"""争用失败测：双改硬度互盖读缓存（kiln-bug-08）。"""
from __future__ import annotations

from _kiln_b08_shared import check_双改不互盖


def test_双改硬度不互盖读缓存():
    check_双改不互盖("CRV-B08C")
