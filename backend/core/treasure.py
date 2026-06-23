import db
import random

# 宝箱倍率概率分布：60% 1x, 30% 2x, 10% 3x
RATES = [(1, 0.60), (2, 0.30), (3, 0.10)]


def roll_multiplier():
    r = random.random()
    acc = 0.0
    for mult, p in RATES:
        acc += p
        if r <= acc:
            return mult
    return 1


def available_chests(child_id):
    today = _today_str()
    rows = db.query_all(
        'SELECT * FROM treasure_chests WHERE child_id = ? AND opened = 0 AND granted_date <= ? '
        'ORDER BY granted_date DESC',
        (child_id, today))
    return rows


def grant_chest(child_id, granted_date=None):
    from datetime import date
    granted_date = granted_date or date.today().isoformat()
    return db.execute('INSERT INTO treasure_chests (child_id, granted_date, opened, reward_stars) '
                      'VALUES (?, ?, 0, 0)', (child_id, granted_date))


def open_chest(child_id, chest_id):
    chest = db.query_one('SELECT * FROM treasure_chests WHERE id = ? AND child_id = ? AND opened = 0',
                         (chest_id, child_id))
    if not chest:
        return None
    mult = roll_multiplier()
    reward = mult * 3  # 基础3星 × 倍率
    db.execute('UPDATE treasure_chests SET opened = 1, reward_stars = ? WHERE id = ?',
               (reward, chest_id))
    # 广播发星事件（让电视星星飞溅同步）
    from . import events
    from .stars import award_stars
    award_stars(child_id, reward, 'treasure', ref_id=chest_id,
                note=f"宝箱×{mult}", source='treasure')
    return {'chest_id': chest_id, 'multiplier': mult, 'reward': reward}


def _today_str():
    from datetime import date
    return date.today().isoformat()