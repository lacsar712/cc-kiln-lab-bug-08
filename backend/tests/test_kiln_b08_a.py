"""窑火失败测甲：改工艺最低硬度后详情仍显示旧值（kiln-bug-08）。"""
from __future__ import annotations

from _kiln_b08_shared import (
    check_写后详情读新硬,
    check_夹具键改硬度看详情,
    check_贯验预检按新硬,
)


def test_改硬度后详情须读新硬():
    check_写后详情读新硬("CRV-B08A")


def test_贯验预检须按新门槛():
    check_贯验预检按新硬("CRV-B08A2")


def test_夹具键改硬度看详情():
    check_夹具键改硬度看详情()
