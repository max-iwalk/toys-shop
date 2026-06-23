"""家长设置（key-value）：AI 行为 / 会话时长 / 冷却 / 每日上限。

桥端通过 /api/internal/settings 读取（只读），无需家长登录；
家长端 /api/parent/settings 读写，需要 X-Parent-Token。
"""
import json
from typing import Any, Union
import db

DEFAULTS = {
    'ai_award_enabled': '1',         # AI 是否可调用 award_stars（'0' 关闭）
    'session_max_minutes': '15',     # 单次会话最大时长（分钟）
    'session_cooldown_minutes': '30',# 两次会话冷却（分钟）
    'daily_llm_cap': '100',          # 每日 LLM 调用上限
}


def _coerce(key: str, raw: str) -> Union[bool, int, str]:
    """根据 key 类型把字符串值转成 bool/int/str。"""
    if key in ('ai_award_enabled',):
        return raw == '1' or raw.lower() == 'true'
    if key in ('session_max_minutes', 'session_cooldown_minutes', 'daily_llm_cap'):
        try:
            return int(raw)
        except (TypeError, ValueError):
            return int(DEFAULTS.get(key, '0'))
    return raw


def get(key: str, default: Any = None) -> Any:
    row = db.query_one('SELECT value FROM settings WHERE key = ?', (key,))
    if not row:
        return default if default is not None else DEFAULTS.get(key)
    return _coerce(key, row['value'])


def get_all() -> dict:
    """返回所有家长设置的 dict（类型已 coerce）。"""
    rows = db.query_all('SELECT key, value FROM settings')
    out = {}
    for k, v in DEFAULTS.items():
        out[k] = _coerce(k, v)
    for r in rows:
        out[r['key']] = _coerce(r['key'], r['value'])
    return out


def set_value(key: str, value: Any) -> None:
    """家长写设置：bool→'1'/'0'，int→str，其他→str。"""
    if isinstance(value, bool):
        sv = '1' if value else '0'
    elif isinstance(value, int):
        sv = str(value)
    elif value is None:
        return
    else:
        sv = str(value)
    db.execute(
        'INSERT INTO settings (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) '
        'ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP',
        (key, sv))


def update_many(d: dict) -> None:
    """批量更新（家长端表单提交用）。"""
    for k, v in d.items():
        if k in DEFAULTS:
            set_value(k, v)
