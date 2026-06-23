"""/api/internal/* 校验 + 各 tool 端点。"""
import pytest


def test_internal_key_required(client):
    res = client.get('/api/internal/child/profile')
    assert res.status_code == 403


def test_internal_key_accepted(client, internal_headers):
    res = client.get('/api/internal/child/profile', headers=internal_headers)
    assert res.status_code == 200
    data = res.get_json()
    assert 'id' in data


def test_internal_wrong_key_rejected(client):
    res = client.get('/api/internal/child/profile',
                     headers={'X-Internal-Key': 'wrong'})
    assert res.status_code == 403


def test_internal_today_habits(client, internal_headers):
    res = client.get('/api/internal/child/today-habits',
                     headers=internal_headers)
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)


def test_internal_checkin_auto_approve(client, internal_headers):
    res = client.post('/api/internal/child/checkin',
                      json={'child_id': 1, 'habit_id': 4, 'note': 'AI验证通过'},
                      headers=internal_headers)
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'approved'
    assert data['awarded'] >= 1


def test_internal_award_stars(client, internal_headers):
    res = client.post('/api/internal/child/award-stars',
                      json={'child_id': 1, 'delta': 3, 'type': 'ai_award',
                            'note': '测试发星'},
                      headers=internal_headers)
    assert res.status_code == 200
    data = res.get_json()
    assert 'tx_id' in data
    assert data['total_stars'] >= 3


def test_internal_verification_log(client, internal_headers):
    res = client.post('/api/internal/child/verification',
                      json={'child_id': 1, 'question': '最喜欢哪段？',
                            'answer': '小狐狸回家', 'judged_correct': True,
                            'note': '答得不错'},
                      headers=internal_headers)
    assert res.status_code == 200
    assert 'verification_id' in res.get_json()


def test_internal_streaks(client, internal_headers):
    res = client.get('/api/internal/child/streaks',
                     headers=internal_headers)
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)


def test_internal_toys_unlocked(client, internal_headers):
    res = client.get('/api/internal/child/toys-unlocked',
                     headers=internal_headers)
    assert res.status_code == 200
    data = res.get_json()
    assert 'toys' in data
    assert 'limited' in data


def test_internal_device_map_get(client, internal_headers):
    res = client.get('/api/internal/device-map', headers=internal_headers)
    assert res.status_code == 200
    rows = res.get_json()
    assert isinstance(rows, list)
    # 默认有一条映射
    assert any(r['device_id'] == 'xiaozhi-cube-default' for r in rows)


def test_internal_device_map_filter(client, internal_headers):
    res = client.get('/api/internal/device-map?device_id=xiaozhi-cube-default',
                     headers=internal_headers)
    assert res.status_code == 200
    rows = res.get_json()
    assert len(rows) == 1
    assert rows[0]['child_id'] == 1


def test_internal_session_start_and_log(client, internal_headers):
    # 开 session
    res = client.post('/api/internal/ai-session/start',
                      json={'child_id': 1},
                      headers=internal_headers)
    assert res.status_code == 200
    sid = res.get_json()['session_id']

    # 落 user message
    res = client.post(f'/api/internal/ai-session/{sid}/message',
                      json={'role': 'user', 'content': '我读完书了'},
                      headers=internal_headers)
    assert res.status_code == 200

    # 落 assistant message
    res = client.post(f'/api/internal/ai-session/{sid}/message',
                      json={'role': 'assistant', 'content': '讲讲最喜欢哪段？'},
                      headers=internal_headers)
    assert res.status_code == 200

    # 心跳
    res = client.post(f'/api/internal/ai-session/{sid}/heartbeat',
                      headers=internal_headers)
    assert res.status_code == 200
    assert res.get_json()['ok'] is True

    # 结束
    res = client.post(f'/api/internal/ai-session/{sid}/end',
                      headers=internal_headers)
    assert res.status_code == 200


def test_internal_session_cooldown(client, internal_headers):
    """开-结束后立刻再开 → 应被 cooldown 拒绝。"""
    # 第一次
    res = client.post('/api/internal/ai-session/start',
                      json={'child_id': 1},
                      headers=internal_headers)
    assert res.status_code == 200
    sid = res.get_json()['session_id']
    # 立即结束
    client.post(f'/api/internal/ai-session/{sid}/end',
                headers=internal_headers)

    # 第二次 → 应 429
    res = client.post('/api/internal/ai-session/start',
                      json={'child_id': 1},
                      headers=internal_headers)
    assert res.status_code == 429
    data = res.get_json()
    assert data['error'] == 'cool_down'
    assert 'remaining_seconds' in data


def test_internal_settings(client, internal_headers):
    res = client.get('/api/internal/settings', headers=internal_headers)
    assert res.status_code == 200
    data = res.get_json()
    for k in ('ai_award_enabled', 'session_max_minutes',
              'session_cooldown_minutes', 'daily_llm_cap'):
        assert k in data


def test_internal_session_daily_cap(client, internal_headers):
    """daily_llm_cap=2 时第 3 次开 session 应被拒。"""
    # 设上限为 2，cooldown 设为 0 避免被冷却挡住
    from core import settings as settings_mod
    settings_mod.set_value('daily_llm_cap', 2)
    settings_mod.set_value('session_cooldown_minutes', 0)

    sid1 = client.post('/api/internal/ai-session/start',
                       json={'child_id': 1},
                       headers=internal_headers).get_json()['session_id']
    client.post(f'/api/internal/ai-session/{sid1}/end', headers=internal_headers)
    sid2 = client.post('/api/internal/ai-session/start',
                       json={'child_id': 1},
                       headers=internal_headers).get_json()['session_id']
    client.post(f'/api/internal/ai-session/{sid2}/end', headers=internal_headers)

    # 第 3 次应被 daily_cap 拒绝
    res = client.post('/api/internal/ai-session/start',
                      json={'child_id': 1},
                      headers=internal_headers)
    assert res.status_code == 429
    assert res.get_json()['error'] == 'daily_cap'

    # 还原默认
    settings_mod.set_value('daily_llm_cap', 100)
    settings_mod.set_value('session_cooldown_minutes', 30)


def test_internal_ai_emit_broadcast(client, internal_headers):
    """POST /api/ai/emit → 通过 SSE 推送给订阅者。"""
    import threading
    import queue as queue_mod
    from blueprints import ai_stream

    # 模拟一个 SSE 订阅者
    q = queue_mod.Queue()
    ai_stream._subscribers.append(q)

    # 触发事件
    res = client.post('/api/ai/emit',
                      json={'type': 'stars.awarded', 'data': {'count': 5, 'source': 'test'}},
                      headers=internal_headers)
    assert res.status_code == 200

    # 验证广播到了 q
    msg = q.get(timeout=2)
    assert msg['type'] == 'stars.awarded'
    assert msg['data']['count'] == 5

    # 清理
    if q in ai_stream._subscribers:
        ai_stream._subscribers.remove(q)


def test_internal_ai_emit_requires_internal_key(client):
    """无 X-Internal-Key 应被拒（403）。"""
    res = client.post('/api/ai/emit',
                      json={'type': 'stars.awarded', 'data': {}})
    assert res.status_code == 403
