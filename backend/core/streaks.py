import db
from datetime import date


def _today():
    return date.today().isoformat()


def get_or_create_streak(child_id, habit_id):
    row = db.query_one(
        'SELECT * FROM streaks WHERE child_id = ? AND habit_id = ?',
        (child_id, habit_id))
    if row:
        return row
    db.execute('INSERT INTO streaks (child_id, habit_id, current_streak, best_streak, shields_remaining) '
               'VALUES (?, ?, 0, 0, 2)', (child_id, habit_id))
    return db.query_one('SELECT * FROM streaks WHERE child_id = ? AND habit_id = ?',
                        (child_id, habit_id))


def on_checkin_approved(child_id, habit_id, today=None):
    """打卡通过后更新连胜。返回 (current_streak, used_shield, broken)。"""
    today = today or _today()
    row = get_or_create_streak(child_id, habit_id)
    last = row['last_checkin_date']
    cur = row['current_streak']

    used_shield = False
    broken = False
    if last == today:
        # 同一天重复打卡：不变
        return cur, False, False
    elif last is None:
        cur = 1
    else:
        # 计算与上次间隔
        from datetime import date as _d
        d_last = _d.fromisoformat(last)
        d_today = _d.fromisoformat(today)
        gap = (d_today - d_last).days
        if gap == 1:
            cur += 1
        elif gap == 2:
            # 漏一天：消耗护盾或断
            if row['shields_remaining'] > 0:
                db.execute('UPDATE streaks SET shields_remaining = shields_remaining - 1 WHERE '
                           'child_id = ? AND habit_id = ?', (child_id, habit_id))
                used_shield = True
                cur += 1
            else:
                broken = True
                cur = 1
        else:
            broken = True
            cur = 1

    best = max(row['best_streak'], cur)
    db.execute(
        'UPDATE streaks SET current_streak = ?, best_streak = ?, last_checkin_date = ? '
        'WHERE child_id = ? AND habit_id = ?',
        (cur, best, today, child_id, habit_id))
    return cur, used_shield, broken


def streaks_summary(child_id):
    rows = db.query_all('''
        SELECT s.*, h.title, h.icon, h.stars
        FROM streaks s
        LEFT JOIN habits h ON h.id = s.habit_id
        WHERE s.child_id = ?
    ''', (child_id,))
    out = []
    for r in rows:
        out.append({
            'habit_id': r['habit_id'], 'title': r['title'], 'icon': r['icon'],
            'current_streak': r['current_streak'], 'best_streak': r['best_streak'],
            'shields_remaining': r['shields_remaining'],
            'last_checkin_date': r['last_checkin_date'],
        })
    return out