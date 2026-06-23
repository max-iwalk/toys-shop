"""薄广播层：core 业务调用此模块触发 SSE 事件；
后端进程内若没装 ai_stream 蓝图（如单测/纯 API 调用）也安全 fallback。"""
import json
from functools import lru_cache


@lru_cache(maxsize=1)
def _broadcasters():
    try:
        from blueprints import ai_stream
        return {
            'stars': ai_stream.emit_stars_awarded,
            'badge': ai_stream.emit_badge_unlocked,
            'checkin': ai_stream.emit_checkin_recorded,
            'redemption': ai_stream.emit_redemption_created,
        }
    except Exception:
        return {}


def emit_stars(count, source='manual'):
    fn = _broadcasters().get('stars')
    if fn: fn(count, source)


def emit_badge(code, title, icon):
    fn = _broadcasters().get('badge')
    if fn: fn(code, title, icon)


def emit_checkin(habit_id):
    fn = _broadcasters().get('checkin')
    if fn: fn(habit_id)


def emit_redemption(toy_name):
    fn = _broadcasters().get('redemption')
    if fn: fn(toy_name)