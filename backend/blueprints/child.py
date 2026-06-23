from flask import Blueprint, jsonify, request, g
import db
from core import habits, streaks, stars, treasure

bp = Blueprint('child', __name__, url_prefix='/api/child')


@bp.before_request
def _set_child():
    g.child_id = db.default_child_id()
    if g.child_id is None:
        return jsonify({'error': '尚未创建孩子档案'}), 503


@bp.get('/profile')
def profile():
    c = db.query_one('SELECT * FROM children WHERE id = ?', (g.child_id,))
    tiers, stars_total = stars.list_unlocked_tiers(g.child_id)
    return jsonify({
        'id': c['id'], 'name': c['name'], 'grade': c['grade'], 'avatar': c['avatar'],
        'total_stars': stars_total, 'tiers': tiers,
    })


@bp.get('/today')
def today():
    """今日任务墙：习惯 + 已打卡 + 连胜 + 宝箱可用 + 星数"""
    data = {
        'habits': habits.today_habits(g.child_id),
        'streaks': streaks.streaks_summary(g.child_id),
        'chests_available': [dict(c) for c in treasure.available_chests(g.child_id)],
        'total_stars': db.query_one('SELECT total_stars FROM children WHERE id = ?', (g.child_id,))['total_stars'],
    }
    return jsonify(data)


@bp.post('/checkin')
def checkin():
    habit_id = request.json.get('habit_id')
    if not habit_id:
        return jsonify({'error': '缺少 habit_id'}), 400
    note = request.json.get('note')
    # 中国前台直接信任打卡；家长可切换为待审模式（后续 .env 开关）
    auto = request.json.get('auto_approve', True)
    result = habits.checkin(g.child_id, int(habit_id), source='manual', note=note, auto_approve=auto)
    if 'error' in result:
        return jsonify(result), 409
    # 触发徽章检查
    stars._check_badges(g.child_id)
    return jsonify(result)


@bp.get('/treasures')
def treasures():
    return jsonify([dict(c) for c in treasure.available_chests(g.child_id)])


@bp.post('/treasure/open')
def open_treasure():
    chest_id = request.json.get('chest_id')
    res = treasure.open_chest(g.child_id, int(chest_id))
    if not res:
        return jsonify({'error': '宝箱无效或已开'}), 404
    return jsonify(res)


@bp.get('/toys')
def toys_list():
    toys, limited = habits.visible_toys(g.child_id)
    tiers, stars_total = stars.list_unlocked_tiers(g.child_id)
    return jsonify({'toys': toys, 'limited': limited, 'tiers': tiers, 'total_stars': stars_total})


@bp.get('/toys/<int:toy_id>')
def toy_detail(toy_id):
    t = db.query_one('SELECT * FROM toys WHERE id = ?', (toy_id,))
    if not t:
        return jsonify({'error': '玩具不存在'}), 404
    return jsonify(dict(t))


@bp.post('/redeem')
def redeem():
    toy_id = request.json.get('toy_id')
    if not toy_id:
        return jsonify({'error': '缺少 toy_id'}), 400
    res = habits.redeem_toy(g.child_id, int(toy_id))
    if 'error' in res:
        return jsonify(res), 402
    return jsonify(res)


@bp.get('/redemptions')
def redemptions():
    rows = db.query_all('SELECT r.*, t.name as toy_name, t.image FROM redemptions r '
                        'JOIN toys t ON t.id = r.toy_id WHERE r.child_id = ? ORDER BY r.id DESC',
                        (g.child_id,))
    return jsonify([dict(r) for r in rows])


@bp.get('/badges')
def badges():
    rows = db.query_all('''
        SELECT b.code, b.title, b.icon, CASE WHEN cb.child_id IS NOT NULL THEN 1 ELSE 0 END earned
        FROM badges b
        LEFT JOIN child_badges cb ON cb.badge_code = b.code AND cb.child_id = ?
    ''', (g.child_id,))
    return jsonify([dict(r) for r in rows])


@bp.get('/streaks')
def streaks_list():
    return jsonify(streaks.streaks_summary(g.child_id))


@bp.get('/stats')
def stats():
    """孩子成长看板：总星数、累计打卡、最长连胜、兑换数"""
    total_stars = db.query_one('SELECT total_stars FROM children WHERE id = ?', (g.child_id,))['total_stars']
    checkin_n = db.query_one('SELECT COUNT(*) n FROM checkins WHERE child_id = ? AND status="approved"',
                             (g.child_id,))['n']
    best = db.query_one('SELECT MAX(best_streak) m FROM streaks WHERE child_id = ?', (g.child_id,))['m'] or 0
    redeem_n = db.query_one('SELECT COUNT(*) n FROM redemptions WHERE child_id = ?', (g.child_id,))['n']
    return jsonify({
        'total_stars': total_stars, 'checkin_count': checkin_n,
        'best_streak': best, 'redemption_count': redeem_n,
    })