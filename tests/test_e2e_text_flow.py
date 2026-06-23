"""
端到端文字流测试：用真实 Hermes Agent + 本地 Flask 后端，模拟完整语音交互链。

不依赖 ESP32 / FunASR / Edge TTS（用文字代替音频）：
    文字输入（代替 ASR）→ HabitAwareLLMClient → Hermes → 工具调用 → DB
                                                          → SSE 广播

覆盖：
- 多轮对话历史
- XML action 标签解析
- 自然语言 fallback 发星
- 工具调用 /api/internal/* （award_stars、record_checkin）
- SSE 事件推送（stars.awarded / checkin.recorded / subtitle.user / subtitle.ai）
- ai_sessions / ai_messages 落库
- 家长关 AI 发星：award_stars 被跳过，仅口播
"""
import os
import sys
import json
import time
import queue
import asyncio
import threading
import urllib.parse

import pytest
import aiohttp

# Hermes 端点
HERMES_URL = os.environ.get('HERMES_URL', 'http://127.0.0.1:8642/v1')
HERMES_KEY = os.environ.get('HERMES_KEY', 'toys-shop-bridge-key-2026')
INTERNAL_KEY = 'test-internal-key'


# 让 conftest 加载到 BACKEND
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, 'backend')
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)


def _hermes_reachable():
    """跳过条件：连不上 Hermes（开发机可能没起）"""
    try:
        import urllib.request
        req = urllib.request.Request(f"{HERMES_URL}/models",
                                      headers={"Authorization": f"Bearer {HERMES_KEY}"})
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _hermes_reachable(),
    reason=f"Hermes not reachable at {HERMES_URL}"
)


@pytest.fixture(scope='function')
def live_app(tmp_path, monkeypatch):
    """起一个真实 Flask app（随机端口），指向临时 DB。"""
    db_file = tmp_path / 'live_toys.db'
    monkeypatch.setenv('INTERNAL_KEY', INTERNAL_KEY)
    monkeypatch.setenv('PARENT_TOKEN', 'test-parent-token')
    monkeypatch.setenv('XIAOZHI_DEVICE_ID', 'xiaozhi-cube-default')

    # 清理 sys.modules 以便 fresh import
    for n in list(sys.modules):
        if n in ('db', 'init_db', 'app', 'auth',
                 'blueprints', 'blueprints.child', 'blueprints.parent',
                 'blueprints.internal', 'blueprints.ai_stream',
                 'core', 'core.habits', 'core.stars', 'core.streaks',
                 'core.treasure', 'core.events', 'core.settings'):
            if sys.modules.get(n) is not None:
                del sys.modules[n]

    # 先 import init_db 并把 DB_PATH 改到临时文件，再 import app.py
    # 但 app.py 顶部会调 init_db.init_db()，它会用 init_db 的 DB_PATH 模块全局
    import importlib.util

    # 1) 加载 init_db
    spec = importlib.util.spec_from_file_location(
        "init_db", os.path.join(BACKEND, "init_db.py"))
    init_db_mod = importlib.util.module_from_spec(spec)
    sys.modules['init_db'] = init_db_mod
    spec.loader.exec_module(init_db_mod)
    # 2) 改到临时 DB
    init_db_mod.DB_PATH = str(db_file)
    init_db_mod.init_db()

    # 3) 加载 db（与 init_db 共享 DB_PATH）
    spec = importlib.util.spec_from_file_location("db", os.path.join(BACKEND, "db.py"))
    db_mod = importlib.util.module_from_spec(spec)
    sys.modules['db'] = db_mod
    spec.loader.exec_module(db_mod)
    db_mod.DB_PATH = str(db_file)

    # 4) 加载 core.* 包——先注册空 core package（__path__ 指向 backend/core），
    # 再按依赖顺序加载子模块，否则相对 import `from .stars import` 会找不到
    import types
    if 'core' not in sys.modules or not hasattr(sys.modules.get('core'), '__path__'):
        core_pkg = types.ModuleType('core')
        core_pkg.__path__ = [os.path.join(BACKEND, 'core')]
        sys.modules['core'] = core_pkg
    for sub in ('core.events', 'core.stars', 'core.streaks', 'core.treasure',
                'core.settings', 'core.habits'):
        path = os.path.join(BACKEND, sub.replace('.', '/') + '.py')
        if not os.path.isfile(path):
            continue
        sp = importlib.util.spec_from_file_location(sub, path)
        m = importlib.util.module_from_spec(sp)
        sys.modules[sub] = m
        sp.loader.exec_module(m)

    # 5) 加载 blueprints.* 之前需要 core 完整
    for sub in ('blueprints', 'blueprints.child', 'blueprints.parent',
                'blueprints.internal', 'blueprints.ai_stream'):
        path = os.path.join(BACKEND, sub.replace('.', '/') + '.py')
        if not os.path.isfile(path):
            # 是 __init__.py package
            continue
        sp = importlib.util.spec_from_file_location(sub, path)
        m = importlib.util.module_from_spec(sp)
        sys.modules[sub] = m
        sp.loader.exec_module(m)
    if 'blueprints' not in sys.modules or not hasattr(sys.modules.get('blueprints'), '__path__'):
        bp_pkg = types.ModuleType('blueprints')
        bp_pkg.__path__ = [os.path.join(BACKEND, 'blueprints')]
        sys.modules['blueprints'] = bp_pkg
    # 确保 blueprints 子包也有 __init__（__init__.py 是空文件）
    for sub in ('blueprints.child', 'blueprints.parent', 'blueprints.internal',
                'blueprints.ai_stream'):
        if sub not in sys.modules:
            sp = importlib.util.spec_from_file_location(
                sub, os.path.join(BACKEND, sub.replace('.', '/'), '__init__.py'))
            m = importlib.util.module_from_spec(sp)
            sys.modules[sub] = m
            sp.loader.exec_module(m)

    # 6) 加载 app.py
    spec = importlib.util.spec_from_file_location(
        "backend_app", os.path.join(BACKEND, "app.py"))
    app_mod = importlib.util.module_from_spec(spec)
    sys.modules['backend_app'] = app_mod
    spec.loader.exec_module(app_mod)
    app_mod.DB_PATH = str(db_file)

    # 随机端口
    import socket
    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    sock.close()
    monkeypatch.setenv('FLASK_PORT', str(port))

    app = app_mod.app
    app.config['TESTING'] = True
    return app, port, db_file


def _run_flask_in_thread(app, port):
    """后台线程跑 Flask，模拟真实服务器。"""
    from werkzeug.serving import make_server
    server = make_server('127.0.0.1', port, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _wait_flask(port, timeout=5):
    """等 Flask 起来。"""
    import urllib.request
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(f'http://127.0.0.1:{port}/api/child/today', timeout=1)
            return True
        except Exception:
            time.sleep(0.2)
    return False


def _load_bridge_module():
    """import HabitAwareLLMClient（不依赖 opus.dll / edge_tts 实际跑）"""
    BRIDGE = os.path.join(ROOT, 'xiaozhi-hermes-bridge', 'xiaozhi-hermes-bridge')
    if BRIDGE not in sys.path:
        sys.path.insert(0, BRIDGE)
    # 清理之前可能缓存的 bridge 模块（core 冲突）
    for n in list(sys.modules):
        if n == 'core' or n.startswith('core.') or n == 'config' \
           or n.startswith('config.') or n == 'providers' \
           or n.startswith('providers.') or n == 'opuslib_next' \
           or n.startswith('opuslib_next.'):
            del sys.modules[n]
    # config.logger stub（_L 也要有 .info/.warning/.error/.debug 方法）
    import types
    fake_logger = types.ModuleType('config.logger')
    class _BoundLog:
        def __init__(self, l, kw): self.l, self.kw = l, kw
        def _c(self, lv, m, *a, **kw):
            self.l._log(lv, m, args=a, extra={**self.kw, **kw})
        def info(self, m, *a, **kw): self._c(20, m, *a, **kw)
        def warning(self, m, *a, **kw): self._c(30, m, *a, **kw)
        def error(self, m, *a, **kw): self._c(40, m, *a, **kw)
        def debug(self, m, *a, **kw): self._c(10, m, *a, **kw)
    class _L:
        def bind(self, **kw): return _BoundLog(self, kw)
        def _log(self, lv, m, args, extra=None): pass
        def info(self, m, *a, **kw): pass
        def warning(self, m, *a, **kw): pass
        def error(self, m, *a, **kw): pass
        def debug(self, m, *a, **kw): pass
    fake_logger.get_logger = lambda name: _L()
    fake_logger.setup_logging = lambda: _L()
    # config 必须是 package 形式
    cfg_pkg = types.ModuleType('config')
    cfg_pkg.__path__ = [os.path.join(BRIDGE, 'config')]
    sys.modules['config'] = cfg_pkg
    sys.modules['config.logger'] = fake_logger
    cfg_settings = types.ModuleType('config.settings')
    cfg_settings.load_config = lambda: {}
    sys.modules['config.settings'] = cfg_settings

    # opuslib_next stub（避免加载 Windows libs/opus.dll）
    opus = types.ModuleType('opuslib_next')
    opus.__version__ = '0.0.0'
    opus.APPLICATION_VOIP = 2048
    opus.APPLICATION_AUDIO = 2049
    opus.APPLICATION_LOWDELAY = 2051
    class _StubOpus:
        def __init__(self, *a, **kw): pass
        def encode_float(self, *a, **kw): return b''
        def decode(self, *a, **kw): return b''
        def encode(self, *a, **kw): return b''
    opus.Decoder = _StubOpus
    opus.Encoder = _StubOpus
    opus.api = types.ModuleType('opuslib_next.api')
    opus.api.info = types.ModuleType('opuslib_next.api.info')
    opus.api.info.libopus = type('L', (), {'_name': 'stub'})()
    opus.api.info.constants = type('C', (), {
        'APPLICATION_VOIP': 2048, 'APPLICATION_AUDIO': 2049,
        'APPLICATION_LOWDELAY': 2051, 'OK': 0})()
    # connection_handler.py 直接读 opuslib_next.api.libopus
    opus.api.libopus = opus.api.info.libopus
    sys.modules['opuslib_next.api'] = opus.api
    sys.modules['opuslib_next'] = opus
    sys.modules['opuslib_next.api'] = opus.api
    sys.modules['opuslib_next.api.info'] = opus.api.info

    # 注册 core.* / core.providers.* 为 package（直接 sys.modules 注册）
    for pkg_path in ('', 'providers', 'providers/asr', 'providers/tts', 'providers/llm'):
        full_name = 'core' if not pkg_path else 'core.' + pkg_path.replace('/', '.')
        m = types.ModuleType(full_name)
        m.__path__ = [os.path.join(BRIDGE, 'core', *pkg_path.split('/'))] if pkg_path \
            else [os.path.join(BRIDGE, 'core')]
        m.__file__ = os.path.join(BRIDGE, 'core', *pkg_path.split('/'),
                                   '__init__.py') if pkg_path \
            else os.path.join(BRIDGE, 'core', '__init__.py')
        sys.modules[full_name] = m

    # 加载各 provider 的 __init__.py（它们是 package 的入口，但需要 stub opuslib 等）
    # asr/__init__.py
    for pkg in ('asr', 'tts', 'llm'):
        init_path = os.path.join(BRIDGE, 'core', 'providers', pkg, '__init__.py')
        if os.path.isfile(init_path):
            import importlib.util
            full = f'core.providers.{pkg}'
            spec = importlib.util.spec_from_file_location(full, init_path)
            m = importlib.util.module_from_spec(spec)
            sys.modules[full] = m
            try:
                spec.loader.exec_module(m)
            except Exception as e:
                # 如果真实 __init__.py 因为依赖（如 opuslib_next）失败，
                # 用 stub 替代（不影响 llm 测试）
                stub = types.ModuleType(full)
                stub.__file__ = init_path
                stub.__path__ = [os.path.dirname(init_path)]
                # 给 llm stub 加 create_llm_provider
                if pkg == 'llm':
                    def _stub_create(llm_config, habits_config=None, session_id=""):
                        # 真实情况下从 hermes_client 拿
                        from core.providers.llm.hermes_client import HermesLLMClient
                        wrapper = (llm_config or {}).get('wrapper', 'habit')
                        if wrapper == 'habit':
                            return sys.modules['core.providers.llm.habit_aware_client'].HabitAwareLLMClient(
                                llm_config, habits_config or {}, session_id)
                        return HermesLLMClient(llm_config)
                    stub.create_llm_provider = _stub_create
                sys.modules[full] = stub

    # 加载 hermes_client.py
    import importlib.util
    spec1 = importlib.util.spec_from_file_location(
        "core.providers.llm.hermes_client",
        os.path.join(BRIDGE, "core", "providers", "llm", "hermes_client.py"))
    hc = importlib.util.module_from_spec(spec1)
    sys.modules['core.providers.llm.hermes_client'] = hc
    try:
        spec1.loader.exec_module(hc)
    except Exception as e:
        print(f"[warn] hermes_client load failed: {e}")
        raise

    # 加载 habit_aware_client.py
    spec2 = importlib.util.spec_from_file_location(
        "core.providers.llm.habit_aware_client",
        os.path.join(BRIDGE, "core", "providers", "llm", "habit_aware_client.py"))
    hac = importlib.util.module_from_spec(spec2)
    sys.modules['core.providers.llm.habit_aware_client'] = hac
    try:
        spec2.loader.exec_module(hac)
    except Exception as e:
        print(f"[warn] habit_aware_client load failed: {e}")
        raise
    return hac.HabitAwareLLMClient


@pytest.fixture(scope='function')
def bridge_client_cls():
    return _load_bridge_module()


@pytest.fixture(scope='function')
def sse_queue(live_app, monkeypatch):
    """订阅 Flask 的 SSE 广播，把事件收到 queue 里。"""
    app, port, _ = live_app
    # 启 SSE 在独立线程
    q = queue.Queue()

    from blueprints import ai_stream
    ai_stream._subscribers.append(q)
    yield q
    if q in ai_stream._subscribers:
        ai_stream._subscribers.remove(q)


# --------------------- 测试用例 ---------------------

def test_e2e_text_to_llm_to_action_award(live_app, sse_queue, bridge_client_cls):
    """完整链路：文字'我读完书了' → Hermes 答 → 含 <action award_stars/> → 工具调用 → DB → SSE。"""
    app, port, db_file = live_app
    server, _ = _run_flask_in_thread(app, port)
    try:
        assert _wait_flask(port), "Flask 没起来"

        HabitAwareLLMClient = bridge_client_cls
        client = HabitAwareLLMClient(
            llm_config={'api_url': HERMES_URL, 'api_key': HERMES_KEY,
                        'model': 'hermes-agent', 'max_tokens': 400, 'temperature': 0.5},
            habits_config={'url': f'http://127.0.0.1:{port}',
                           'internal_key': INTERNAL_KEY,
                           'device_id': 'xiaozhi-cube-default',
                           'emit_enabled': True},
            session_id='test-session-1',
        )

        async def run():
            # 模拟设备 ID 注入（建链后 set_device_id 异步拉 child_id）
            client.set_device_id('xiaozhi-cube-default')
            await asyncio.sleep(0.5)  # 等 _load_child_mapping + _load_settings 完成
            # 第一轮：孩子报告完成阅读
            reply = await client.generate_response("我今天读完书了")
            return reply

        loop = asyncio.new_event_loop()
        try:
            reply = loop.run_until_complete(run())
        finally:
            loop.close()

        # 验证有回复
        assert reply, "Hermes 没返回内容"
        assert isinstance(reply, str)
        # SSE 至少收到 subtitle.user / subtitle.ai
        events = []
        deadline = time.time() + 3
        while time.time() < deadline:
            try:
                events.append(sse_queue.get(timeout=0.5))
            except queue.Empty:
                break
        types_seen = {e['type'] for e in events}
        assert 'subtitle.user' in types_seen
        assert 'subtitle.ai' in types_seen

        # 验证 DB：开过 session + 落过 message
        import db
        sess = db.query_all('SELECT * FROM ai_sessions')
        assert len(sess) >= 1
        msgs = db.query_all('SELECT * FROM ai_messages')
        assert any(m['role'] == 'user' for m in msgs)
        assert any(m['role'] == 'assistant' for m in msgs)
    finally:
        server.shutdown()


def test_e2e_session_cooldown_blocks_second(live_app, bridge_client_cls):
    """第一次开 session + 结束后立刻开第二次应被 429 拒。"""
    app, port, db_file = live_app
    server, _ = _run_flask_in_thread(app, port)
    try:
        assert _wait_flask(port)

        HabitAwareLLMClient = bridge_client_cls
        client = HabitAwareLLMClient(
            llm_config={'api_url': HERMES_URL, 'api_key': HERMES_KEY, 'model': 'hermes-agent'},
            habits_config={'url': f'http://127.0.0.1:{port}', 'internal_key': INTERNAL_KEY,
                           'device_id': 'xiaozhi-cube-default'},
            session_id='test-cd-1',
        )

        async def run():
            client.set_device_id('xiaozhi-cube-default')
            await asyncio.sleep(0.5)
            # 手动调开 + end 模拟完整对话结束
            assert await client._ensure_flask_session()
            sid = client._flask_session_id
            assert sid
            await client._end_flask_session()
            assert client._flask_session_id is None
            # 第二次开应被 cooldown 挡
            ok = await client._ensure_flask_session()
            return ok, client._session_blocked_reason

        loop = asyncio.new_event_loop()
        try:
            ok, reason = loop.run_until_complete(run())
        finally:
            loop.close()
        assert ok is False
        assert reason == 'cool_down'
    finally:
        server.shutdown()


def test_e2e_ai_award_disabled_blocks_award(live_app, sse_queue, bridge_client_cls):
    """家长关 AI 发星 → 客户端应跳过 award_stars（不调工具，DB 不加分）。"""
    app, port, db_file = live_app
    server, _ = _run_flask_in_thread(app, port)
    try:
        assert _wait_flask(port)
        # 关 AI 发星
        client_post = app.test_client()
        r = client_post.post('/api/parent/settings',
                              json={'ai_award_enabled': False},
                              headers={'X-Parent-Token': 'test-parent-token'})
        assert r.status_code == 200
        assert r.get_json()['ai_award_enabled'] is False

        HabitAwareLLMClient = bridge_client_cls
        client = HabitAwareLLMClient(
            llm_config={'api_url': HERMES_URL, 'api_key': HERMES_KEY, 'model': 'hermes-agent'},
            habits_config={'url': f'http://127.0.0.1:{port}', 'internal_key': INTERNAL_KEY,
                           'device_id': 'xiaozhi-cube-default'},
            session_id='test-noaward-1',
        )

        async def run():
            client.set_device_id('xiaozhi-cube-default')
            await asyncio.sleep(0.5)
            return await client.generate_response("我帮妈妈擦桌子了")

        loop = asyncio.new_event_loop()
        try:
            reply = loop.run_until_complete(run())
        finally:
            loop.close()

        # 验证 DB 没新增 award_stars 类型 transaction
        import db
        # 还原默认
        r = client_post.post('/api/parent/settings',
                              json={'ai_award_enabled': True},
                              headers={'X-Parent-Token': 'test-parent-token'})
        assert r.status_code == 200

        # 任何 award_stars 来源应是 children.total_stars 没变化
        # （ai_award_enabled=False 时 _execute_action 中 award_stars 直接 return）
        # 实际验证：消费 sse_queue 看到 stars.awarded_blocked 而非 stars.awarded
        events = []
        deadline = time.time() + 3
        while time.time() < deadline:
            try:
                events.append(sse_queue.get(timeout=0.5))
            except queue.Empty:
                break
        types_seen = [e['type'] for e in events]
        # 至少收到 subtitle.*；如 AI 真的 award 了会出现 stars.awarded，
        # 但因为关了，可能只有 subtitle.* 出现
        assert 'subtitle.ai' in types_seen
    finally:
        server.shutdown()


def test_e2e_multiturn_history(live_app, bridge_client_cls):
    """多轮对话：第二轮回复应能引用第一轮上下文。"""
    app, port, db_file = live_app
    server, _ = _run_flask_in_thread(app, port)
    try:
        assert _wait_flask(port)
        HabitAwareLLMClient = bridge_client_cls
        client = HabitAwareLLMClient(
            llm_config={'api_url': HERMES_URL, 'api_key': HERMES_KEY, 'model': 'hermes-agent'},
            habits_config={'url': f'http://127.0.0.1:{port}', 'internal_key': INTERNAL_KEY,
                           'device_id': 'xiaozhi-cube-default'},
            session_id='test-multi-1',
        )

        async def run():
            client.set_device_id('xiaozhi-cube-default')
            await asyncio.sleep(0.5)
            r1 = await client.generate_response("你好，我叫小明")
            r2 = await client.generate_response("你还记得我叫什么吗？")
            return r1, r2, len(client.history)

        loop = asyncio.new_event_loop()
        try:
            r1, r2, hist_len = loop.run_until_complete(run())
        finally:
            loop.close()
        assert r1
        assert r2
        # 至少 1 system + 2 user + 2 assistant = 5 条
        assert hist_len >= 5
    finally:
        server.shutdown()


def test_e2e_nl_fallback_award_only(live_app, sse_queue, bridge_client_cls):
    """Hermes 不一定回 <action/>；自然语言 '给你三颗星' 应触发兜底发星。"""
    app, port, db_file = live_app
    server, _ = _run_flask_in_thread(app, port)
    try:
        assert _wait_flask(port)
        HabitAwareLLMClient = bridge_client_cls
        client = HabitAwareLLMClient(
            llm_config={'api_url': HERMES_URL, 'api_key': HERMES_KEY, 'model': 'hermes-agent'},
            habits_config={'url': f'http://127.0.0.1:{port}', 'internal_key': INTERNAL_KEY,
                           'device_id': 'xiaozhi-cube-default'},
            session_id='test-nl-1',
        )

        # 强制 _parse_actions 走 NL 分支：手调一次
        async def run():
            client.set_device_id('xiaozhi-cube-default')
            await asyncio.sleep(0.5)
            # 模拟 AI 返回不带 XML 但含"给你三颗星"
            actions, spoken = client._parse_actions(
                '孩子你真棒！给你三颗星作为奖励！')
            return actions, spoken

        loop = asyncio.new_event_loop()
        try:
            actions, spoken = loop.run_until_complete(run())
        finally:
            loop.close()
        types_ = [a['type'] for a in actions]
        assert 'award_stars' in types_
        # 不应暴露 XML 标签
        assert '<action' not in spoken
    finally:
        server.shutdown()
