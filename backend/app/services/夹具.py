"""离线夹具：读 fixtures 造事故样本。"""
from __future__ import annotations

import json
from pathlib import Path

from app.db import 夹具目录
from app.services import 入窑 as 入窑服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 旁路 as 旁路服


def _读(名: str) -> dict:
    path = Path(夹具目录) / 名
    if not path.is_file():
        raise ValueError(f"夹具不存在：{名}")
    return json.loads(path.read_text(encoding="utf-8"))


def 装正常() -> dict:
    data = _读("入窑样例_正常.json")
    if not 坯批服.详情(data["坯批编号"]):
        坯批服.新建(data["坯批"])
    if not 工艺服.详情(data["工艺编号"]):
        工艺服.新建(data["工艺"])
    return 入窑服.装载(data["装载"])


def 造色差旁路() -> dict:
    data = _读("入窑样例_色差旁路.json")
    if not 坯批服.详情(data["坯批编号"]):
        坯批服.新建(data["坯批"])
    if not 工艺服.详情(data["工艺编号"]):
        工艺服.新建(data["工艺"])
    批 = 入窑服.装载(data["装载"])
    匣 = 旁路服.入匣(data["旁路"])
    return {"入窑": 批, "旁路": 匣}


def 造峰值不足() -> dict:
    """夹具意图：装载应被窑规峰值拦住。"""
    data = _读("入窑样例_峰值不足.json")
    if not 坯批服.详情(data["坯批编号"]):
        坯批服.新建(data["坯批"])
    if not 工艺服.详情(data["工艺编号"]):
        工艺服.新建(data["工艺"])
    try:
        入窑服.装载(data["装载"])
        return {"结果": "未拦住", "错误": None}
    except ValueError as exc:
        return {"结果": "已拦住", "错误": str(exc)}


def 造硬度缓存() -> dict:
    """夹具键·硬度缓存：连改工艺最低硬度，详情须读新硬、旧影沉匣账。"""
    from app.services import 硬度尺 as 硬度尺服

    data = _读("工艺硬度缓存_样例.json")
    if not 坯批服.详情(data["坯批编号"]):
        坯批服.新建(data["坯批"])
    if not 工艺服.详情(data["工艺编号"]):
        工艺服.新建(data["工艺"])
    if not 入窑服.详情(data["装载"]["编号"]):
        入窑服.装载(data["装载"])
    改写 = [float(v) for v in data.get("硬度改写") or []]
    for v in 改写:
        工艺服.改硬度门槛(data["工艺编号"], v)
    编号 = data["工艺编号"]
    期望 = 改写[-1] if 改写 else float(data["工艺"]["最低硬度"])
    return {
        "工艺编号": 编号,
        "改写序列": 改写,
        "期望现行硬度": 期望,
        "详情": 工艺服.详情(编号) or {},
        "旧硬影账": 工艺服.旧硬影账(编号),
        "齐套灯": 硬度尺服.齐套灯(编号),
    }
