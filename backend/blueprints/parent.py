from flask import Blueprint, jsonify, request
import db
import auth
from core import habits, treasure, settings as settings_mod

bp = Blueprint('parent', __name__, url_prefix='/api/parent')


@bp.post('/login')
def login():
    data = request.get_json() or {}
    user = data.get('username')
    pwd = data.get('password')
    pid = auth.parent_login(user, pwd)
    if not pid:
        return jsonify({'error': '用户名或密码错误'}), 401
    # 简化：返回固定 token（生产应基于 pid 签发）
    return jsonify({'token': auth.PARENT_TOKEN, 'parent_id': pid})


# ---------- 以下接口需家长登录 ----------
@bp.before_request
def _require_login_for_mutations():
    if request.method in ('POST', 'PUT', 'DELETE') and request.endpoint != 'parent.login':
        token = request.headers.get('X-Parent-Token', '') or request.cookies.get('parent_token', '')
        if token != auth.PARENT_TOKEN:
            return jsonify({'error': '需要家长登录'}), 401


@bp.get('/children')
def children_list():
    rows = db.query_all('SELECT * FROM children ORDER BY id')
    return jsonify([dict(r) for r in rows])


@bp.post('/children')
def child_create():
    d = request.get_json()
    cid = db.execute('INSERT INTO children (name, grade, avatar) VALUES (?, ?, ?)',
                     (d['name'], int(d['grade']), d.get('avatar', '🧸')))
    return jsonify({'id': cid}), 201


# ---------- 习惯管理 ----------
@bp.get('/habits')
def habits_list():
    rows = db.query_all('SELECT * FROM habits ORDER BY id')
    return jsonify([dict(r) for r in rows])


@bp.post('/habits')
def habit_create():
    d = request.get_json()
    hid = db.execute('''INSERT INTO habits (title, grade, difficulty, stars, schedule, icon, active, created_by)
                       VALUES (?, ?, ?, ?, ?, ?, 1, NULL)''',
                     (d['title'], int(d['grade']), d.get('difficulty', '中等'),
                      int(d.get('stars', 1)), d.get('schedule', 'daily'), d.get('icon', '✅')))
    return jsonify({'id': hid}), 201


@bp.put('/habits/<int:hid>')
def habit_update(hid):
    d = request.get_json()
    db.execute('UPDATE habits SET title=?, grade=?, difficulty=?, stars=?, schedule=?, icon=?, active=? WHERE id=?',
               (d.get('title'), int(d.get('grade', 1)), d.get('difficulty', '中等'),
                int(d.get('stars', 1)), d.get('schedule', 'daily'), d.get('icon'), int(d.get('active', 1)), hid))
    return jsonify({'ok': True})


@bp.delete('/habits/<int:hid>')
def habit_delete(hid):
    db.execute('UPDATE habits SET active = 0 WHERE id = ?', (hid,))
    return jsonify({'ok': True})


# ---------- 待审打卡 ----------
@bp.get('/pending-checkins')
def pending():
    rows = db.query_all('''SELECT c.*, h.title, ch.name as child_name
                           FROM checkins c JOIN habits h ON h.id = c.habit_id
                           JOIN children ch ON ch.id = c.child_id
                           WHERE c.status = "pending" ORDER BY c.id DESC''')
    return jsonify([dict(r) for r in rows])


@bp.post('/approve/<int:cid>')
def approve(cid):
    approved = (request.get_json() or {}).get('approve', True)
    res = habits.approve_checkin(cid, approved)
    if not res:
        return jsonify({'error': '打卡不存在'}), 404
    return jsonify(res)


# ---------- 宝箱配额发放 ----------
@bp.post('/treasure/grant')
def grant():
    d = request.get_json(silent=True) or {}
    child_id = d.get('child_id') or db.default_child_id()
    tid = treasure.grant_chest(child_id)
    return jsonify({'treasure_id': tid})


# ---------- 限定玩具上架 ----------
@bp.post('/limited/offer')
def limited_offer():
    d = request.get_json()
    toy_id = d['toy_id']
    child_id = d.get('child_id') or db.default_child_id()
    db.execute('UPDATE toys SET is_limited = 1 WHERE id = ?', (toy_id,))
    oid = db.execute('INSERT INTO limited_offers (toy_id, child_id) VALUES (?, ?)', (toy_id, child_id))
    return jsonify({'offer_id': oid})


# ---------- AI 行为回看 ----------
@bp.get('/ai-logs')
def ai_logs():
    rows = db.query_all('SELECT * FROM ai_actions ORDER BY id DESC LIMIT 200')
    return jsonify([dict(r) for r in rows])


# ---------- device map ----------
@bp.get('/device-map')
def device_map():
    rows = db.query_all('SELECT d.device_id, d.child_id, c.name FROM device_child_map d JOIN children c ON c.id = d.child_id')
    return jsonify([dict(r) for r in rows])


@bp.put('/device-map')
def device_map_set():
    d = request.get_json()
    db.execute('INSERT OR REPLACE INTO device_child_map (device_id, child_id) VALUES (?, ?)',
               (d['device_id'], d['child_id']))
    return jsonify({'ok': True})


# ---------- 家长设置（AI 行为开关 / 会话时长 / 冷却 / 每日上限）----------
@bp.get('/settings')
def settings_get():
    return jsonify(settings_mod.get_all())


@bp.post('/settings')
def settings_set():
    d = request.get_json() or {}
    settings_mod.update_many(d)
    return jsonify(settings_mod.get_all())