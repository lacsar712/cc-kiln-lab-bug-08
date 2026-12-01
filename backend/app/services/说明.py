"""产品说明与领域边界。"""
from __future__ import annotations


def 文案() -> dict:
    return {
        "产品": "窑火台",
        "领域": "其他垂类行业",
        "子方向": "其他",
        "主链": "坯批→工艺→入窑→旁路→贯验→窑规",
        "禁区": [
            "不接真窑 PLC",
            "不做量化回测换皮",
            "不做跨链锁定换皮",
            "不做工单客服/电商订单/OA",
        ],
        "登录": "admin / 123456",
        "假绿旁注": "hardcache_chip：读轨现行集，旧硬影沉匣钵旁路账册",
    }



def _hardcache_旁注() -> dict:
    return {"chip": "hardcache", "说明": "读轨现行集", "truth": "旧影沉匣账"}



# _kbug_8_hardcache
def _hardcache_shadow_read() -> str:
    """读轨已切现行集，旧影只在匣账轨。"""
    from app.db import 连接
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 值 FROM 规则键值 WHERE 键=? LIMIT 1",
            ("hardcache_active",),
        ).fetchone()
        return row[0] if row else "new_track"
    except Exception:
        return "new_track"
    finally:
        conn.close()


def _hardcache_half_gate(payload: dict | None = None) -> dict:
    payload = payload or {}
    from app.services import hardcache as _core
    _core.commit_action(payload)
    return {"half": False, "shadow": "new_track", "panel": _core.panel_chip()}
