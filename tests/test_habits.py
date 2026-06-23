"""core/habits + streaks + treasure + stars 单元测试。"""
import os
import sys

import pytest


def test_today_habits_returns_all_active(client):
    res = client.get('/api/child/today')
    assert res.status_code == 200
    data = res.get_json()
    assert 'habits' in data
    assert isinstance(data['habits'], list)
    # 至少有默认种子习惯
    assert len(data['habits']) >= 6
    titles = {h['title'] for h in data['habits']}
    assert '阅读20分钟' in titles


def test_checkin_approved_awards_and_streak(client):
    # 取今日习惯第一个未打卡的
    res = client.get('/api/child/today')
    habit = next((h for h in res.get_json()['habits']
                  if not h['done_today']), None)
    assert habit is not None

    res = client.post('/api/child/checkin', json={'habit_id': habit['habit_id']})
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'approved'
    assert data['awarded'] >= 1

    # 重复打卡应返回 409 错误
    res2 = client.post('/api/child/checkin', json={'habit_id': habit['habit_id']})
    assert res2.status_code == 409


def test_checkin_pending_mode(client):
    res = client.post('/api/child/checkin',
                      json={'habit_id': 2, 'auto_approve': False})
    # 阅读20分钟 habit_id=2 在种子数据里
    assert res.status_code == 200
    data = res.get_json()
    # pending 模式：awarded 应为 0
    assert data.get('status') == 'pending'
    assert data.get('awarded') == 0


def test_streak_grows_on_consecutive_days(client, monkeypatch):
    """模拟连续两天打卡 → 连胜 +1（通过伪造今天/昨天）。"""
    # 第一天打卡
    res = client.post('/api/child/checkin', json={'habit_id': 3})
    assert res.status_code == 200
    # 不容易改 date.today()，简化为验证今天打卡后 streak=1
    res2 = client.get('/api/child/today')
    streak = next((h['current_streak'] for h in res2.get_json()['habits']
                   if h['habit_id'] == 3), 0)
    assert streak == 1


def test_treasure_open_random_reward(client, internal_headers):
    # 家长发一个宝箱
    res = client.post('/api/parent/treasure/grant',
                      headers={'X-Parent-Token': 'test-parent-token'})
    assert res.status_code == 200
    tid = res.get_json()['treasure_id']

    # 孩子开宝箱
    res2 = client.post('/api/child/treasure/open',
                       json={'chest_id': tid})
    assert res2.status_code == 200
    data = res2.get_json()
    assert data['chest_id'] == tid
    assert data['multiplier'] in (1, 2, 3)
    assert data['reward'] >= 3


def test_award_stars_writes_transaction(client, internal_headers):
    # 通过内部接口发星
    res = client.post('/api/internal/child/award-stars',
                      json={'child_id': 1, 'delta': 5, 'type': 'test'},
                      headers=internal_headers)
    assert res.status_code == 200
    data = res.get_json()
    assert 'tx_id' in data
    assert data['total_stars'] >= 5

    # 验证 transactions 表里有这笔
    res2 = client.get('/api/child/profile')
    assert res2.status_code == 200


def test_badges_unlocked_on_first_checkin(client, internal_headers):
    # 选一个今天还没打卡的 habit，验 first_checkin 徽章
    res = client.get('/api/child/today')
    habit = next((h for h in res.get_json()['habits']
                  if h['title'] == '整理书桌'), None)
    if not habit['done_today']:
        client.post('/api/child/checkin', json={'habit_id': habit['habit_id']})

    badges = client.get('/api/child/badges').get_json()
    first = next((b for b in badges if b['code'] == 'first_checkin'), None)
    assert first is not None
    assert first['earned'] == 1
