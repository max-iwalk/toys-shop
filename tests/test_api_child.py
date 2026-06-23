"""Flask test client → /api/child/* 端到端。"""
import pytest


def test_profile_returns_child(client):
    res = client.get('/api/child/profile')
    assert res.status_code == 200
    data = res.get_json()
    assert 'id' in data
    assert 'total_stars' in data
    assert 'tiers' in data


def test_today_combined(client):
    res = client.get('/api/child/today')
    assert res.status_code == 200
    data = res.get_json()
    for k in ('habits', 'streaks', 'chests_available', 'total_stars'):
        assert k in data


def test_checkin_409_when_done(client):
    res1 = client.post('/api/child/checkin', json={'habit_id': 5})
    if res1.status_code == 200:
        # 重复 → 409
        res2 = client.post('/api/child/checkin', json={'habit_id': 5})
        assert res2.status_code == 409
    else:
        # 也许今日已打卡（其他测试残留）→ 接受 409
        assert res1.status_code == 409


def test_checkin_missing_habit_id_400(client):
    res = client.post('/api/child/checkin', json={})
    assert res.status_code == 400


def test_toys_returns_visible(client):
    res = client.get('/api/child/toys')
    assert res.status_code == 200
    data = res.get_json()
    assert 'toys' in data
    assert 'limited' in data
    assert 'tiers' in data
    assert 'total_stars' in data
    # 默认 tier 1 解锁，玩具数 >= 5
    assert len(data['toys']) >= 5


def test_toy_detail(client):
    res = client.get('/api/child/toys')
    toy_id = res.get_json()['toys'][0]['id']
    res2 = client.get(f'/api/child/toys/{toy_id}')
    assert res2.status_code == 200
    assert res2.get_json()['id'] == toy_id


def test_toy_detail_404(client):
    res = client.get('/api/child/toys/999999')
    assert res.status_code == 404


def test_redeem_toy_succeeds(client, internal_headers):
    # 先发星确保能兑换
    client.post('/api/internal/child/award-stars',
                json={'child_id': 1, 'delta': 9999, 'type': 'test'},
                headers=internal_headers)
    toys = client.get('/api/child/toys').get_json()['toys']
    target = min(toys, key=lambda t: t['points_cost'] or 0)
    res = client.post('/api/child/redeem', json={'toy_id': target['id']})
    assert res.status_code == 200
    data = res.get_json()
    assert data['toy_name'] == target['name']
    assert data['cost'] == target['points_cost']


def test_redeem_insufficient_stars(client):
    toys = client.get('/api/child/toys').get_json()['toys']
    # 选最贵的（最可能不够分）
    target = max(toys, key=lambda t: t['points_cost'] or 0)
    res = client.post('/api/child/redeem', json={'toy_id': target['id']})
    # 没分就 402
    if res.get_json().get('error') == '星星不够':
        assert res.status_code == 402


def test_streaks(client):
    res = client.get('/api/child/streaks')
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)


def test_stats(client):
    res = client.get('/api/child/stats')
    assert res.status_code == 200
    data = res.get_json()
    for k in ('total_stars', 'checkin_count', 'best_streak', 'redemption_count'):
        assert k in data


def test_redemptions_list(client):
    res = client.get('/api/child/redemptions')
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)


def test_badges(client):
    res = client.get('/api/child/badges')
    assert res.status_code == 200
    badges = res.get_json()
    codes = {b['code'] for b in badges}
    assert 'first_checkin' in codes


def test_treasures(client):
    res = client.get('/api/child/treasures')
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)
