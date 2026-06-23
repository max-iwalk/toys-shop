from flask import Blueprint, jsonify, request, g
from datetime import datetime, timedelta
import db
import auth
from core import habits, stars, streaks, treasure, settings as settings_mod

bp = Blueprint('internal', __name__, url_prefix='/api/internal')


def _parse_iso(s):
    """兼容 sqlite CURRENT_TIMESTAMP 的 'YYYY-MM-DD HH:MM:SS' 格式和 ISO 'T' 分隔。"""
    if not s:
        raise ValueError("empty")
    s = s.replace('T', ' ').strip()
    # 截断微秒
    if '.' in s:
        s = s.split('.')[0]
    return datetime.fromisoformat(s)


@bp.before_request
def _check():
    if request.headers.get('X-Internal-Key') != auth.INTERNAL_KEY:
        return jsonify({'error': '内部接口拒绝访问'}), 403


def _child_id():
    cid = request.args.get('child_id')
    if not cid:
        body = request.get_json(silent=True) or {}
        cid = body.get('child_id')
    return int(cid) if cid else db.default_child_id()


@bp.get('/child/profile')
def i_profile():
    cid = _child_id()
    c = db.query_one('SELECT * FROM children WHERE id = ?', (cid,))
    return jsonify(dict(c))


@bp.get('/child/today-habits')
def i_today():
    cid = _child_id()
    return jsonify(habits.today_habits(cid))


@bp.post('/child/checkin')
def i_checkin():
    d = request.get_json()
    cid = d.get('child_id') or db.default_child_id()
    hid = d['habit_id']
    note = d.get('note')
    result = habits.checkin(cid, int(hid), source='ai', note=note, auto_approve=True)
    stars._check_badges(cid)
    _log_ai_action('record_checkin', {'child_id': cid, 'habit_id': hid},
                   result, session_id=d.get('session_id'))
    return jsonify(result)


@bp.post('/child/award-stars')
def i_award():
    d = request.get_json()
    cid = d.get('child_id') or db.default_child_id()
    delta = int(d['delta'])
    type_ = d.get('type', 'ai_award')
    note = d.get('note')
    tx_id = stars.award_stars(cid, delta, type_, note=note)
    _log_ai_action('award_stars', {'child_id': cid, 'delta': delta}, {'tx_id': tx_id},
                   session_id=d.get('session_id'))
    return jsonify({'tx_id': tx_id, 'total_stars': db.query_one('SELECT total_stars FROM children WHERE id = ?', (cid,))['total_stars']})


@bp.post('/child/verification')
def i_verification():
    d = request.get_json()
    q = d['question']
    a = d.get('answer')
    correct = d.get('judged_correct')
    cid = d.get('child_id') or db.default_child_id()
    vid = db.execute('INSERT INTO verification_questions (question, answer, judged_correct, judge_note) '
                     'VALUES (?, ?, ?, ?)',
                     (q, a, 1 if correct else (0 if correct is False else None), d.get('note')))
    _log_ai_action('ask_verification_question', {'question': q, 'correct': correct}, {'vid': vid},
                   session_id=d.get('session_id'))
    return jsonify({'verification_id': vid})


@bp.get('/child/streaks')
def i_streaks():
    return jsonify(streaks.streaks_summary(_child_id()))


@bp.get('/child/toys-unlocked')
def i_toys_unlocked():
    toys, limited = habits.visible_toys(_child_id())
    return jsonify({'toys': toys, 'limited': limited})

@bp.get('/device-map')
def i_device_map():
    device_id = request.args.get('device_id')
    if device_id:
        row = db.query_one(
            'SELECT d.device_id, d.child_id, c.name FROM device_child_map d JOIN children c ON c.id = d.child_id WHERE d.device_id = ?',
            (device_id,))
        return jsonify([dict(row)] if row else [])
    rows = db.query_all('SELECT d.device_id, d.child_id, c.name FROM device_child_map d JOIN children c ON c.id = d.child_id')
    return jsonify([dict(r) for r in rows])


@bp.post('/ai-session/start')
def i_session_start():
    """开启一次 AI 会话。

    检查项（任一不通过返回 429 + reason）：
    - 该孩子上次会话 ended_at 距今 < cooldown_minutes → 冷却中
    - 今日该孩子的 ai_sessions 行数（started_at 当天）>= daily_llm_cap → 限额
    """
    d = request.get_json() or {}
    cid = d.get('child_id') or db.default_child_id()
    cooldown = settings_mod.get('session_cooldown_minutes', 30)
    daily_cap = settings_mod.get('daily_llm_cap', 100)

    last = db.query_one(
        'SELECT id, started_at, ended_at FROM ai_sessions WHERE child_id = ? '
        'ORDER BY id DESC LIMIT 1', (cid,))
    if last and last['ended_at']:
        try:
            ended = _parse_iso(last['ended_at'])
            # sqlite CURRENT_TIMESTAMP 是 UTC；用 utcnow 比较避免时区错位
            remain = timedelta(minutes=cooldown) - (datetime.utcnow() - ended)
            if remain.total_seconds() > 0:
                return jsonify({
                    'error': 'cool_down',
                    'message': f'休息一下，{int(remain.total_seconds() // 60) + 1} 分钟后再聊吧',
                    'remaining_seconds': int(remain.total_seconds()),
                }), 429
        except Exception:
            pass

    today = datetime.now().date().isoformat()
    n = db.query_one(
        'SELECT COUNT(*) c FROM ai_sessions WHERE child_id = ? '
        'AND date(started_at) = ?', (cid, today))['c']
    if n >= daily_cap:
        return jsonify({
            'error': 'daily_cap',
            'message': '今天聊太多啦休息一下，明天再来吧',
        }), 429

    sid = db.execute('INSERT INTO ai_sessions (child_id) VALUES (?)', (cid,))
    return jsonify({'session_id': sid, 'max_minutes': settings_mod.get('session_max_minutes', 15)})


@bp.post('/ai-session/<int:sid>/heartbeat')
def i_session_heartbeat(sid):
    """每轮 LLM 调用前心跳：检查是否超时或超额。
    返回 ok=True 继续；返回 ok=False + reason 让桥拒绝回复。
    """
    sess = db.query_one('SELECT * FROM ai_sessions WHERE id = ?', (sid,))
    if not sess:
        return jsonify({'ok': False, 'reason': 'session_not_found'}), 404
    if sess['ended_at']:
        return jsonify({'ok': False, 'reason': 'session_ended'})
    max_min = settings_mod.get('session_max_minutes', 15)
    try:
        started = _parse_iso(sess['started_at'])
        # sqlite CURRENT_TIMESTAMP 是 UTC；用 utcnow 比较
        elapsed = (datetime.utcnow() - started).total_seconds() / 60.0
        if elapsed > max_min:
            db.execute(
                'UPDATE ai_sessions SET ended_at = CURRENT_TIMESTAMP WHERE id = ?', (sid,))
            return jsonify({
                'ok': False,
                'reason': 'timeout',
                'message': '今天聊够久了休息一下吧',
                'elapsed_minutes': round(elapsed, 1),
            })
    except Exception:
        pass
    return jsonify({'ok': True})


@bp.get('/settings')
def i_settings():
    """桥读设置（只读）。"""
    return jsonify(settings_mod.get_all())


@bp.post('/ai-session/<int:sid>/message')
def i_session_message(sid):
    d = request.get_json()
    db.execute('INSERT INTO ai_messages (session_id, role, content, tool_calls_json) VALUES (?, ?, ?, ?)',
               (sid, d['role'], d.get('content'), d.get('tool_calls_json')))
    return jsonify({'ok': True})


@bp.post('/ai-session/<int:sid>/end')
def i_session_end(sid):
    db.execute('UPDATE ai_sessions SET ended_at = CURRENT_TIMESTAMP WHERE id = ?', (sid,))
    return jsonify({'ok': True})


def _log_ai_action(tool, payload, result, session_id=None):
    import json
    db.execute('INSERT INTO ai_actions (session_id, tool, payload_json, result_json) VALUES (?, ?, ?, ?)',
               (session_id, tool, json.dumps(payload, ensure_ascii=False), json.dumps(result, ensure_ascii=False)))