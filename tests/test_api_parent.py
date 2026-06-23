"""/api/parent/* 登录 + 习惯管理 + 待审 + 设置 + 设备映射。"""
import pytest


def test_login_success(client, parent_headers):
    res = client.post('/api/parent/login',
                      json={'username': 'admin', 'password': 'admin123'})
    assert res.status_code == 200
    assert 'token' in res.get_json()


def test_login_failure(client):
    res = client.post('/api/parent/login',
                      json={'username': 'admin', 'password': 'wrong'})
    assert res.status_code == 401


def test_habits_list_no_auth(client):
    # GET 不要求 token
    res = client.get('/api/parent/habits')
    assert res.status_code == 200


def test_habits_create_requires_auth(client):
    res = client.post('/api/parent/habits',
                      json={'title': '新习惯', 'grade': 1})
    assert res.status_code == 401


def test_habits_create_with_auth(client, parent_headers):
    res = client.post('/api/parent/habits',
                      json={'title': '测试习惯', 'grade': 3,
                            'difficulty': '中等', 'stars': 2},
                      headers=parent_headers)
    assert res.status_code == 201
    hid = res.get_json()['id']
    # 更新
    res = client.put(f'/api/parent/habits/{hid}',
                     json={'title': '测试习惯改名', 'grade': 3, 'stars': 3},
                     headers=parent_headers)
    assert res.status_code == 200
    # 删除（实际是停用）
    res = client.delete(f'/api/parent/habits/{hid}',
                        headers=parent_headers)
    assert res.status_code == 200


def test_children_crud(client, parent_headers):
    res = client.get('/api/parent/children')
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)

    res = client.post('/api/parent/children',
                      json={'name': '小红', 'grade': 2},
                      headers=parent_headers)
    assert res.status_code == 201
    cid = res.get_json()['id']
    assert cid > 0


def test_pending_checkins(client, parent_headers):
    res = client.get('/api/parent/pending-checkins')
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)


def test_approve_requires_auth(client):
    res = client.post('/api/parent/approve/1', json={'approve': True})
    assert res.status_code == 401


def test_approve_nonexistent(client, parent_headers):
    res = client.post('/api/parent/approve/999999', json={'approve': True},
                      headers=parent_headers)
    assert res.status_code == 404


def test_treasure_grant(client, parent_headers):
    res = client.post('/api/parent/treasure/grant',
                      json={'child_id': 1},
                      headers=parent_headers)
    assert res.status_code == 200
    assert 'treasure_id' in res.get_json()


def test_limited_offer(client, parent_headers):
    # 先取一个 toy_id
    res = client.get('/api/parent/habits')
    assert res.status_code == 200
    toys_res = client.get('/api/child/toys')
    toy_id = toys_res.get_json()['toys'][0]['id']
    res = client.post('/api/parent/limited/offer',
                      json={'toy_id': toy_id, 'child_id': 1},
                      headers=parent_headers)
    assert res.status_code == 200
    assert 'offer_id' in res.get_json()


def test_ai_logs(client, parent_headers):
    res = client.get('/api/parent/ai-logs', headers=parent_headers)
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)


def test_device_map_get(client, parent_headers):
    res = client.get('/api/parent/device-map', headers=parent_headers)
    assert res.status_code == 200
    rows = res.get_json()
    assert isinstance(rows, list)


def test_device_map_set(client, parent_headers):
    res = client.put('/api/parent/device-map',
                     json={'device_id': 'esp32-test-01', 'child_id': 1},
                     headers=parent_headers)
    assert res.status_code == 200

    # 列表里能查到
    rows = client.get('/api/parent/device-map',
                      headers=parent_headers).get_json()
    assert any(r['device_id'] == 'esp32-test-01' for r in rows)


def test_settings_get(client, parent_headers):
    res = client.get('/api/parent/settings', headers=parent_headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data['ai_award_enabled'] is True
    assert data['session_max_minutes'] == 15
    assert data['session_cooldown_minutes'] == 30


def test_settings_update(client, parent_headers):
    res = client.post('/api/parent/settings',
                      json={'ai_award_enabled': False,
                            'session_max_minutes': 10,
                            'session_cooldown_minutes': 5},
                      headers=parent_headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data['ai_award_enabled'] is False
    assert data['session_max_minutes'] == 10
    assert data['session_cooldown_minutes'] == 5
    # 验证落库
    res2 = client.get('/api/parent/settings', headers=parent_headers)
    assert res2.get_json()['ai_award_enabled'] is False

    # 还原默认值避免污染其他测试
    client.post('/api/parent/settings',
                json={'ai_award_enabled': True,
                      'session_max_minutes': 15,
                      'session_cooldown_minutes': 30,
                      'daily_llm_cap': 100},
                headers=parent_headers)
