"""kiln-bug-08 工艺硬度缓存：三红共用检查（见红驱动，非测试文件）。"""
from __future__ import annotations

import threading
from pathlib import Path

import pytest

import app.db as db
from app.db import 连接
from app.seed import 确保种子
from app.services import 入窑 as 入窑服
from app.services import 夹具 as 夹具服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 硬度尺 as 硬度尺服
from app.services import 贯验 as 贯验服

# conftest 把夹具目录指到 /fixtures（docker 挂载点）；本地复跑须指回仓库夹具。
仓库夹具 = Path(__file__).resolve().parents[2] / "fixtures"


def 建工艺(编号: str, 硬度: float = 7.0) -> None:
    工艺服.新建(
        {
            "编号": 编号,
            "名称": f"测{编号}",
            "峰值温度": 1240,
            "保温分钟": 40,
            "升温斜率": 2.0,
            "最低硬度": 硬度,
        }
    )


def 库值(编号: str) -> float:
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 最低硬度 FROM 工艺曲线 WHERE 编号=?", (编号,)
        ).fetchone()
        assert row, f"库中无工艺 {编号}"
        return float(row[0])
    finally:
        conn.close()


def check_写后详情读新硬(编号: str) -> None:
    """窑火失败测甲：改工艺最低硬度后，详情不得仍吐旧缓存。"""
    确保种子()
    建工艺(编号, 7.0)
    工艺服.改硬度门槛(编号, 8.4)
    assert 库值(编号) == 8.4, "写库本身须成功"
    d = 工艺服.详情(编号)
    assert d is not None
    assert float(d["最低硬度"]) == 8.4, "写库后详情须读新硬，旧匣盖缓存不得回灌现行"
    assert not d.get("_缓存旧"), "详情不得再标旧缓存影"


def check_贯验预检按新硬(编号: str) -> None:
    """测甲延伸：预检与贯验须按写后新硬度门槛走，不得按旧值放行。"""
    确保种子()
    建工艺(编号, 7.0)
    工艺服.改硬度门槛(编号, 8.4)
    r = 硬度尺服.预检(编号, 8.0, 1.0)
    assert float(r["硬度门槛"]) == 8.4, "预检门槛须取写后新硬"
    assert r["建议"] == "应旁路", "硬度 8.0 低于新门槛 8.4，不得建议可贯验"
    坯批服.新建({"编号": f"BP-{编号}", "釉系": "青瓷", "泥料": "高岭泥", "件数": 3})
    入窑服.装载(
        {
            "编号": f"IN-{编号}",
            "坯批编号": f"BP-{编号}",
            "工艺编号": 编号,
            "窑位": f"窑位-{编号}",
            "实测峰值": 1242,
        }
    )
    with pytest.raises(ValueError, match="门槛"):
        贯验服.提交(
            {"编号": f"CK-{编号}", "入窑编号": f"IN-{编号}", "硬度": 8.0, "色差": 1.0}
        )


def check_夹具键改硬度看详情() -> None:
    """窑火夹具键：夹具改工艺硬度后，详情读新硬、旧硬影沉匣钵旁路账册。"""
    确保种子()
    db.夹具目录 = 仓库夹具
    out = 夹具服.造硬度缓存()
    d = out["详情"]
    assert float(d["最低硬度"]) == float(out["期望现行硬度"]), (
        "夹具键改硬度后详情须读新硬，不得吐旧缓存"
    )
    assert not d.get("_缓存旧"), "夹具键详情不得再标旧缓存影"
    assert len(out["旧硬影账"]) == len(out["改写序列"]), (
        "每次改写须把旧硬影逐笔沉匣钵旁路账册"
    )


def check_齐套灯不误标陈旧影(编号: str) -> None:
    """窑火失败测乙：齐套灯不得把陈旧硬度影误标已写后绿。"""
    确保种子()
    建工艺(编号, 7.0)
    工艺服.改硬度门槛(编号, 8.6)
    旧灯 = 硬度尺服.工艺缓存粉饰(编号)
    assert float(旧灯["最低硬度"]) == 8.6, "粉饰灯把陈旧硬度影误标现行绿"
    灯 = 硬度尺服.齐套灯(编号)
    assert 灯["齐套"] is True, "写后同拍才许齐套"
    assert 灯["读缓存灯"] == "现行绿", "读缓存灯须对现行集合亮绿"
    assert float(灯["最低硬度"]) == 8.6, "齐套灯须报写后新硬"
    assert 灯["旧硬影"], "旧硬影须沉匣钵旁路账册且可见"


def check_双改不互盖(编号: str) -> None:
    """争用失败测：双改硬度不得互盖读缓存，读缓存须与库同拍。"""
    确保种子()
    建工艺(编号, 7.0)
    工艺服.改硬度门槛(编号, 8.1)
    工艺服.改硬度门槛(编号, 9.2)
    assert 库值(编号) == 9.2
    assert float(工艺服.详情(编号)["最低硬度"]) == 9.2, (
        "顺序双改后详情须读最新硬，不得停在上一笔旧影"
    )

    障碍 = threading.Barrier(2)
    错误: list[Exception] = []

    def 抢写(值们: list[float]) -> None:
        try:
            障碍.wait(timeout=15)
            for v in 值们:
                工艺服.改硬度门槛(编号, v)
        except Exception as exc:  # noqa: BLE001
            错误.append(exc)

    线程们 = [
        threading.Thread(target=抢写, args=([9.4, 9.6, 9.8],)),
        threading.Thread(target=抢写, args=([8.4, 8.6, 8.8],)),
    ]
    for t in 线程们:
        t.start()
    for t in 线程们:
        t.join()
    assert not 错误, f"抢写争窑报错：{错误}"
    现 = 库值(编号)
    assert float(工艺服.详情(编号)["最低硬度"]) == 现, (
        "并发双改后读缓存须与库同拍，不得互盖"
    )
