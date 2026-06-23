import db
import json
from datetime import date


import db
import json
from datetime import date
from . import events


def award_stars(child_id, delta, type_, ref_id=None, note=None, source='manual'):
    """记一笔积分流水。total_stars 由流水汇总维护。"""
    tx_id = db.execute(
        'INSERT INTO transactions (child_id, delta, type, ref_id, note) VALUES (?, ?, ?, ?, ?)',
        (child_id, delta, type_, ref_id, note))
    db.execute('UPDATE children SET total_stars = total_stars + ? WHERE id = ?',
               (delta, child_id))
    _check_badges(child_id)
    if delta > 0:
        events.emit_stars(delta, source)
    return tx_id


def spend_stars(child_id, cost, note=None):
    """兑换扣分；余额不足返回 False。"""
    child = db.query_one('SELECT total_stars FROM children WHERE id = ?', (child_id,))
    if not child or child['total_stars'] < cost:
        return False
    db.execute(
        'INSERT INTO transactions (child_id, delta, type, note) VALUES (?, ?, ?, ?)',
        (child_id, -cost, 'redemption', note))
    db.execute('UPDATE children SET total_stars = total_stars - ? WHERE id = ?', (cost, child_id))
    _check_badges(child_id)
    return True


def _check_badges(child_id):
    child = db.query_one('SELECT total_stars FROM children WHERE id = ?', (child_id,))
    if not child:
        return
    earned = {r['badge_code'] for r in
              db.query_all('SELECT badge_code FROM child_badges WHERE child_id = ?', (child_id,))}
    badges = db.query_all('SELECT * FROM badges')
    for b in badges:
        if b['code'] in earned:
            continue
        cond = {}
        try:
            cond = json.loads(b['condition_json'] or '{}')
        except Exception:
            continue
        t = cond.get('type')
        done = False
        if t == 'total_stars' and child['total_stars'] >= cond.get('min', 0):
            done = True
        elif t == 'streak':
            row = db.query_one('SELECT MAX(best_streak) m FROM streaks WHERE child_id = ?', (child_id,))
            if (row['m'] or 0) >= cond.get('min', 0):
                done = True
        elif t == 'checkin_count':
            n = db.query_one('SELECT COUNT(*) n FROM checkins WHERE child_id = ? AND status = "approved"',
                             (child_id,))['n']
            if n >= cond.get('min', 0):
                done = True
        elif t == 'redemption_count':
            n = db.query_one('SELECT COUNT(*) n FROM redemptions WHERE child_id = ?', (child_id,))['n']
            if n >= cond.get('min', 0):
                done = True
        elif t == 'treasure_opened':
            n = db.query_one('SELECT COUNT(*) n FROM treasure_chests WHERE child_id = ? AND opened = 1',
                             (child_id,))['n']
            if n >= cond.get('min', 0):
                done = True
        if done:
            exist = db.query_one('SELECT 1 FROM child_badges WHERE child_id=? AND badge_code=?',
                                 (child_id, b['code']))
            if not exist:
                db.execute('INSERT INTO child_badges (child_id, badge_code) VALUES (?, ?)',
                           (child_id, b['code']))
                events.emit_badge(b['code'], b['title'], b['icon'])


def list_unlocked_tiers(child_id):
    child = db.query_one('SELECT total_stars FROM children WHERE id = ?', (child_id,))
    stars = child['total_stars'] if child else 0
    tiers = db.query_all('SELECT * FROM tier_thresholds ORDER BY tier')
    result = []
    for t in tiers:
        result.append({
            'tier': t['tier'],
            'title': t['title'],
            'stars_required': t['stars_required'],
            'unlocked': stars >= t['stars_required'],
            'progress_pct': min(100, int(100 * stars / max(1, t['stars_required']))) if t['stars_required'] else 100,
        })
    return result, stars