"""温曲线工艺：峰值/保温/硬度门槛。

kiln-bug-08 修法（拍板：合入走匣旁）：
- 写口：改硬度门槛写库后，读缓存与库同拍（只许钉新值）；
- 旧硬影双写沉「匣钵旁路账册」（规则键值 hardcache_archive_ 前缀，第二轨）；
- 读轨：详情读集合=现行硬度集，旧影禁回灌，账册分查（禁合并查询）。
"""
from __future__ import annotations

import threading
from datetime import datetime

from app.db import 连接, 初始化库

_硬度页缓存: dict[str, float] = {}
_缓存锁 = threading.RLock()

_影账前缀 = "hardcache_archive_"


def _确保影账(conn) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def 列表() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute("SELECT * FROM 工艺曲线 ORDER BY 编号").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def _库现行(编号: str) -> dict | None:
    """只读现行集合（工艺曲线表），不并旧轨。"""
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 工艺曲线 WHERE 编号=?", (编号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def _沉旧影(编号: str, 旧硬: float, 新硬: float) -> None:
    """旧硬影双写进匣钵旁路账册（独立第二轨，禁回灌现行读集合）。"""
    conn = 连接()
    try:
        _确保影账(conn)
        序 = len(
            conn.execute(
                "SELECT 键 FROM 规则键值 WHERE 键 LIKE ?",
                (f"{_影账前缀}{编号}_%",),
            ).fetchall()
        ) + 1
        现 = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO 规则键值(键,值) VALUES (?,?) "
            "ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
            (f"{_影账前缀}{编号}_{序}", f"旧硬{旧硬}->新硬{新硬}@{现}"),
        )
        conn.commit()
    finally:
        conn.close()


def 旧硬影账(编号: str) -> list[str]:
    """匣册联查：只认修后集合归档的旧硬影，独立查询，禁合并进现行读。"""
    conn = 连接()
    try:
        _确保影账(conn)
        rows = conn.execute(
            "SELECT 值 FROM 规则键值 WHERE 键 LIKE ? ORDER BY 键",
            (f"{_影账前缀}{编号}_%",),
        ).fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def 详情(编号: str) -> dict | None:
    d = _库现行(编号)
    if d is None:
        return None
    现行 = float(d.get("最低硬度") or 0)
    with _缓存锁:
        if _硬度页缓存.get(编号) != 现行:
            _硬度页缓存[编号] = 现行  # 同拍：缓存只许镜像现行硬度集
    d["最低硬度"] = 现行
    d["_缓存同步"] = True
    影账 = 旧硬影账(编号)
    if 影账:
        d["_旧硬影"] = 影账[-1]  # 旧值在账册轨可见，禁回灌现行集合
    return d


def 新建(payload: dict) -> dict:
    编号 = str(payload.get("编号") or "").strip()
    名称 = str(payload.get("名称") or "").strip()
    峰值温度 = int(payload.get("峰值温度") or 0)
    保温分钟 = int(payload.get("保温分钟") or 0)
    升温斜率 = float(payload.get("升温斜率") or 0)
    最低硬度 = float(payload.get("最低硬度") or 0)
    备注 = str(payload.get("备注") or "")
    if not 编号 or not 名称:
        raise ValueError("编号名称必填")
    if 峰值温度 < 800 or 峰值温度 > 1400:
        raise ValueError("峰值温度须在 800～1400")
    if 保温分钟 < 1:
        raise ValueError("保温分钟须为正")
    if 升温斜率 <= 0:
        raise ValueError("升温斜率须为正")
    if 最低硬度 <= 0:
        raise ValueError("最低硬度须为正")
    conn = 连接()
    try:
        if conn.execute("SELECT 1 FROM 工艺曲线 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("工艺编号已存在")
        conn.execute(
            "INSERT INTO 工艺曲线(编号,名称,峰值温度,保温分钟,升温斜率,最低硬度,状态,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (编号, 名称, 峰值温度, 保温分钟, 升温斜率, 最低硬度, "启用", 备注),
        )
        conn.execute(
            "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
            ("新建工艺", 编号, 名称, datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    finally:
        conn.close()
    with _缓存锁:
        _硬度页缓存[编号] = 最低硬度
    return 详情(编号) or {}


def 改状态(编号: str, 状态: str) -> dict:
    if 状态 not in {"启用", "停用"}:
        raise ValueError("工艺状态只能启用或停用")
    conn = 连接()
    try:
        if not conn.execute("SELECT 1 FROM 工艺曲线 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("工艺不存在")
        conn.execute("UPDATE 工艺曲线 SET 状态=? WHERE 编号=?", (状态, 编号))
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


def 改硬度门槛(编号: str, 最低硬度: float) -> dict:
    if 最低硬度 <= 0:
        raise ValueError("最低硬度须为正")
    with _缓存锁:
        conn = 连接()
        try:
            row = conn.execute(
                "SELECT * FROM 工艺曲线 WHERE 编号=?", (编号,)
            ).fetchone()
            if not row:
                raise ValueError("工艺不存在")
            旧硬 = float(row["最低硬度"] or 0)
            conn.execute(
                "UPDATE 工艺曲线 SET 最低硬度=? WHERE 编号=?", (最低硬度, 编号)
            )
            conn.commit()
        finally:
            conn.close()
        _沉旧影(编号, 旧硬, 最低硬度)  # 旧影沉匣钵旁路账册（双写第二轨）
        _硬度页缓存[编号] = float(最低硬度)  # 写后与读缓存同拍，禁钉旧值
        return 详情(编号) or {}  # 锁内读回：响应与库、账册同一拍
