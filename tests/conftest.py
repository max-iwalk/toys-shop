"""
Pytest fixtures: 临时 toys.db，导入 app 前 patch db.DB_PATH；
每次测试新建独立数据库，避免污染开发库。
"""
import os
import sys
import shutil
import tempfile
import importlib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, 'backend')
BRIDGE = os.path.join(ROOT, 'xiaozhi-hermes-bridge', 'xiaozhi-hermes-bridge')

# conftest 加载时把 BACKEND 加入 sys.path（test_parse_actions 走独立路径不依赖 sys.path）
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)


@pytest.fixture(scope='function')
def backend_app(tmp_path, monkeypatch):
    """返回带临时 DB 的 Flask app + Flask test client。"""
    db_file = tmp_path / 'test_toys.db'
    monkeypatch.setenv('INTERNAL_KEY', 'test-internal-key')
    monkeypatch.setenv('PARENT_TOKEN', 'test-parent-token')
    monkeypatch.setenv('XIAOZHI_DEVICE_ID', 'xiaozhi-cube-default')

    # 把 backend 加入 sys.path 并重置 db / init_db 模块
    if BACKEND not in sys.path:
        sys.path.insert(0, BACKEND)
    for mod_name in list(sys.path):
        pass
    # 删干净所有可能跨测试污染的模块（包括 bridge 的 core stub）
    to_purge = [
        'db', 'init_db', 'app', 'auth', 'backend_app',
        'blueprints', 'blueprints.child', 'blueprints.parent',
        'blueprints.internal', 'blueprints.ai_stream',
        'core', 'core.events', 'core.habits', 'core.stars',
        'core.streaks', 'core.treasure', 'core.settings',
        'providers', 'core.providers', 'core.providers.asr',
        'core.providers.tts', 'core.providers.llm',
        'core.providers.llm.hermes_client', 'core.providers.llm.habit_aware_client',
        'config', 'config.logger', 'config.settings',
    ]
    for n in to_purge:
        if n in sys.modules:
            del sys.modules[n]
    # 删 core.* 通配
    for n in list(sys.modules):
        if n.startswith('core.') or n.startswith('blueprints.') or n.startswith('config.'):
            del sys.modules[n]
    # 清理 sys.path 中的 bridge 路径（E2E 测试会加入，导致后续 import app 找到 bridge/app.py）
    if BRIDGE in sys.path:
        sys.path.remove(BRIDGE)

    import db as db_mod
    db_mod.DB_PATH = str(db_file)
    import init_db
    init_db.DB_PATH = str(db_file)
    init_db.init_db()

    import app as app_mod
    app_mod.DB_PATH = str(db_file)

    return app_mod.app, app_mod


@pytest.fixture(scope='function')
def client(backend_app):
    app, _ = backend_app
    app.config['TESTING'] = True
    # 每个 test 前清理脏状态表（保留 toys / children / habits / parents / badges / settings）
    import db
    for tbl in ('checkins', 'transactions', 'redemptions',
                'ai_sessions', 'ai_messages', 'ai_actions',
                'verification_questions', 'child_badges',
                'treasure_chests', 'limited_offers', 'streaks'):
        try:
            db.execute(f'DELETE FROM {tbl}')
        except Exception:
            pass
    db.execute('UPDATE children SET total_stars = 0')
    return app.test_client()


@pytest.fixture(scope='function')
def internal_headers():
    return {'X-Internal-Key': 'test-internal-key'}


@pytest.fixture(scope='function')
def parent_headers():
    return {'X-Parent-Token': 'test-parent-token'}


@pytest.fixture(scope='function')
def bridge_dir(tmp_path, monkeypatch):
    """把 bridge 目录加入 sys.path；返回 module-like 命名空间。"""
    if BRIDGE not in sys.path:
        sys.path.insert(0, BRIDGE)
    # 重置可能已加载的 bridge 模块
    for n in list(sys.modules):
        if n.startswith(('config', 'core', 'core.providers', 'core.providers.llm',
                         'core.providers.asr', 'core.providers.tts')):
            del sys.modules[n]
    return BRIDGE
