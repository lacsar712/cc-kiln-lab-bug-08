"""窑火失败测甲（pcache 轨）：改工艺最低硬度后详情仍吐旧缓存。"""
from __future__ import annotations

from _kiln_b08_shared import (
    check_写后详情读新硬,
    check_夹具键改硬度看详情,
    check_贯验预检按新硬,
)


def test_pcache_写后详情读新硬():
    check_写后详情读新硬("CRV-PC08A")


def test_pcache_贯验预检按新硬():
    check_贯验预检按新硬("CRV-PC08A2")


def test_pcache_夹具键改硬度看详情():
    check_夹具键改硬度看详情()
