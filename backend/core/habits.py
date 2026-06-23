import db
from .stars import award_stars
from .streaks import on_checkin_approved
from . import events


def today_habits(child_id):
    """今日待办习惯 + 是否已打卡 + 连胜。"""
    today = _today_str()
    rows = db.query_all('SELECT * FROM habits WHERE active = 1 ORDER BY id')
    out = []
    for h in rows:
        c = db.query_one(
            'SELECT * FROM checkins WHERE child_id = ? AND habit_id = ? AND date = ? '
            'ORDER BY id DESC LIMIT 1',
            (child_id, h['id'], today))
        s = db.query_one('SELECT * FROM streaks WHERE child_id = ? AND habit_id = ?',
                         (child_id, h['id']))
        out.append({
            'habit_id': h['id'], 'title': h['title'], 'grade': h['grade'],
            'difficulty': h['difficulty'], 'stars': h['stars'], 'icon': h['icon'],
            'schedule': h['schedule'],
            'done_today': bool(c),
            'status': c['status'] if c else None,
            'current_streak': s['current_streak'] if s else 0,
        })
    return out


def checkin(child_id, habit_id, source='manual', note=None, auto_approve=True):
    """打卡。
    auto_approve=True（信任模式）：直接通过并发星；
    False：状态 pending 等家长审。
    AI 调用走 internal 路径，auto_approve=True 视为已由 AI 验证。
    """
    today = _today_str()
    existing = db.query_one(
        'SELECT id FROM checkins WHERE child_id = ? AND habit_id = ? AND date = ?',
        (child_id, habit_id, today))
    if existing:
        return {'error': '今日已打卡', 'checkin_id': existing['id']}

    status = 'approved' if auto_approve else 'pending'
    checkin_id = db.execute(
        'INSERT INTO checkins (child_id, habit_id, date, status, source, note) '
        'VALUES (?, ?, ?, ?, ?, ?)',
        (child_id, habit_id, today, status, source, note))

    habit = db.query_one('SELECT * FROM habits WHERE id = ?', (habit_id,))
    awarded = 0
    used_shield = False
    broken = False
    if status == 'approved':
        cur, used_shield, broken = on_checkin_approved(child_id, habit_id, today)
        # 连胜加成：>=3 天 ×1.5（向下取整，温和）
        base = habit['stars'] if habit else 1
        if cur >= 3:
            base = int(base * 1.5)
        awarded = base
        award_stars(child_id, awarded, 'checkin', ref_id=checkin_id,
                    note=f"打卡:{habit['title'] if habit else ''}", source=source)
        events.emit_checkin(habit_id)
    return {
        'checkin_id': checkin_id, 'status': status, 'awarded': awarded,
        'used_shield': used_shield, 'broken': broken,
    }


def approve_checkin(checkin_id, approved=True):
    """家长审核待审打卡。"""
    c = db.query_one('SELECT * FROM checkins WHERE id = ?', (checkin_id,))
    if not c:
        return None
    if c['status'] != 'pending':
        return {'error': '该打卡已审', 'status': c['status']}
    status = 'approved' if approved else 'rejected'
    db.execute('UPDATE checkins SET status = ?, approved_at = CURRENT_TIMESTAMP WHERE id = ?',
               (status, checkin_id))
    if approved:
        cur, used_shield, broken = on_checkin_approved(c['child_id'], c['habit_id'], c['date'])
        habit = db.query_one('SELECT stars, title FROM habits WHERE id = ?', (c['habit_id'],))
        base = habit['stars'] if habit else 1
        if cur >= 3:
            base = int(base * 1.5)
        award_stars(c['child_id'], base, 'checkin', ref_id=checkin_id,
                    note=f"家长审通过:{habit['title'] if habit else ''}", source='parent')
        events.emit_checkin(c['habit_id'])
        return {'status': status, 'awarded': base, 'used_shield': used_shield, 'broken': broken}
    return {'status': status}


def redeem_toy(child_id, toy_id):
    toy = db.query_one('SELECT * FROM toys WHERE id = ?', (toy_id,))
    if not toy:
        return {'error': '玩具不存在'}
    # 解锁档校验
    from .stars import list_unlocked_tiers
    tiers, stars = list_unlocked_tiers(child_id)
    tier = next((t for t in tiers if t['tier'] == toy['unlock_tier']), None)
    if tier and not tier['unlocked']:
        return {'error': f"该玩具需 {tier['stars_required']} 星解锁"}
    cost = toy['points_cost'] or 0
    if stars < cost:
        return {'error': '星星不够'}
    import db as _db
    _db.execute('INSERT INTO transactions (child_id, delta, type, ref_id, note) VALUES (?, ?, ?, ?, ?)',
                (child_id, -cost, 'redemption', toy_id, f"兑换:{toy['name']}"))
    _db.execute('UPDATE children SET total_stars = total_stars - ? WHERE id = ?', (cost, child_id))
    rid = _db.execute('INSERT INTO redemptions (child_id, toy_id, cost, status) VALUES (?, ?, ?, ?)',
                      (child_id, toy_id, cost, 'pending'))
    from .stars import _check_badges
    _check_badges(child_id)
    events.emit_redemption(toy['name'])
    return {'redemption_id': rid, 'cost': cost, 'toy_name': toy['name']}


def visible_toys(child_id):
    """孩子可看见的玩具：按解锁档过滤；限定玩具一起返。"""
    from .stars import list_unlocked_tiers
    tiers, stars = list_unlocked_tiers(child_id)
    unlocked_max = max([t['tier'] for t in tiers if t['unlocked']] or [0])
    rows = db.query_all('SELECT * FROM toys WHERE unlock_tier <= ? ORDER BY unlock_tier, grade, id',
                        (unlocked_max,))
    limited = db.query_all('SELECT t.* FROM limited_offers lo JOIN toys t ON t.id = lo.toy_id '
                           'WHERE lo.child_id = ? AND (t.is_limited = 1)', (child_id,))
    return [dict(r) for r in rows], [dict(r) for r in limited]


def _today_str():
    from datetime import date
    return date.today().isoformat()