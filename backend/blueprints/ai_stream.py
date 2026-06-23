from flask import Blueprint, Response, stream_with_context, jsonify, request
import queue
import json
import time

bp = Blueprint('ai_stream', __name__)

# 简单内存广播中心：单订阅者（电视）+ 多生产者（桥可后续 HTTP 注入）
_subscribers = []  # list of queue.Queue


def _broadcast(event_type, data):
    msg = {'type': event_type, 'data': data}
    for q in _subscribers:
        q.put(msg)


@bp.get('/api/ai/stream')
def stream():
    q = queue.Queue()
    _subscribers.append(q)
    def gen():
        try:
            # 首发连上事件让前端确认在线
            yield 'event: connected\ndata: {}\n\n'
            keepalive = time.time()
            while True:
                try:
                    msg = q.get(timeout=15)
                    yield f'event: {msg["type"]}\ndata: {json.dumps(msg["data"], ensure_ascii=False)}\n\n'
                except queue.Empty:
                    # 心跳保活
                    if time.time() - keepalive > 25:
                        yield ': ping\n\n'
                        keepalive = time.time()
        finally:
            if q in _subscribers:
                _subscribers.remove(q)
    return Response(stream_with_context(gen()),
                    mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


def emit_subtitle_user(text):
    _broadcast('subtitle.user', {'text': text})

def emit_subtitle_ai(text):
    _broadcast('subtitle.ai', {'text': text})

def emit_thinking():
    _broadcast('ai.thinking', {})

def emit_stars_awarded(count, source='ai'):
    _broadcast('stars.awarded', {'count': count, 'source': source})

def emit_badge_unlocked(code, title, icon):
    _broadcast('badge.unlocked', {'code': code, 'title': title, 'icon': icon})

def emit_checkin_recorded(habit_id):
    _broadcast('checkin.recorded', {'habit_id': habit_id})

def emit_redemption_created(toy_name):
    _broadcast('redemption.created', {'toy_name': toy_name})


# 内部注入接口（供 xiaozhi-hermes-bridge 通过 HTTP 推事件到电视）
@bp.post('/api/ai/emit')
def emit():
    # 简易保护：用 internal key
    from auth import INTERNAL_KEY
    if request.headers.get('X-Internal-Key') != INTERNAL_KEY:
        return jsonify({'error': '权限'}), 403
    d = request.get_json() or {}
    et = d.get('type')
    data = d.get('data', {})
    _broadcast(et, data)
    return jsonify({'ok': True})