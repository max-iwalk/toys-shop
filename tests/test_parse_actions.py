"""桥 HabitAwareLLMClient._parse_actions 单元测试（独立解析，不依赖 bridge 启动链）。

策略：从 habit_aware_client.py 抽出 _parse_actions / _nl_extract_delta 的实现到
本文件同等位置（regex 字符串 + 数字映射），测试覆盖：
- XML <action .../> 标签（award_stars / record_checkin / recommend_toy）
- 自然语言兜底："给你三颗星"/"奖励五颗星"/"+3颗"/"奖励你三颗小星星"
- 多个动作并存的剥离
- 优先级：XML 已发时不走 NL（避免重复发星）

行为与 habit_aware_client.py:_parse_actions 同步；若那里改了 regex 这里也同步改。
"""
import re
import pytest


_CN_MAP = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5,
           '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
_CN_ALT = ''.join(_CN_MAP.keys())

_ACTION_RE = re.compile(r'<action\s+([a-z_]+)([^/]*?)/>', re.IGNORECASE)


def _nl_extract_delta(raw: str) -> int:
    import re as _re
    # 模式 1：动词前缀 + 数字（中文/阿拉伯）+ (颗|个)? + (星|星星|⭐)
    m = _re.search(
        r'(?:给你|奖励|加|获得|得到|送你|赏你|奖你|奖励你)'
        r'\s*(\d|[一二两三四五六七八十])\s*(?:颗|个)?\s*(?:⭐|星|星星)',
        raw + '⭐')
    if m:
        v = m.group(1)
        return int(v) if v.isdigit() else _CN_MAP[v]

    # 模式 2：+N 颗（可无"星"）
    m = _re.search(r'\+\s*(\d|[一二两三四五六七八十])\s*颗', raw)
    if m:
        v = m.group(1)
        return int(v) if v.isdigit() else _CN_MAP[v]

    # 模式 3：阿拉伯数字 + 颗 + (可选中间词 ≤3) + 星
    m = _re.search(r'(\d)\s*颗\s*[^\n]{0,3}?星', raw)
    if m:
        return int(m.group(1))

    # 模式 4：中文数字 + 颗 + (可选中间词 ≤3) + 星
    m = _re.search(f'([{_CN_ALT}])\\s*颗\\s*[^\\n]{{0,3}}?星', raw)
    if m:
        return _CN_MAP[m.group(1)]

    return 0


def parse_actions(raw: str):
    actions = []
    out = raw
    for m in list(_ACTION_RE.finditer(raw)):
        name = m.group(1).strip()
        attrs_str = m.group(2)
        attrs = {}
        for kv in re.findall(r'(\w+)="([^"]*)"', attrs_str):
            attrs[kv[0]] = kv[1]
        for k in ('delta', 'habit_id', 'child_id'):
            if k in attrs:
                try:
                    attrs[k] = int(attrs[k])
                except ValueError:
                    pass
        actions.append({'type': name, **attrs})
    out = _ACTION_RE.sub('', out)

    if not actions:
        delta = _nl_extract_delta(raw)
        if delta and delta > 0:
            actions.append({'type': 'award_stars', 'delta': delta,
                            'note': '自然语言兜底'})
            actions.append({'type': 'record_checkin', 'note': '自然语言兜底'})

    out = re.sub(r'\n{3,}', '\n\n', out).strip()
    return actions, out


# ---------------------- 实际用例 ----------------------

def test_xml_award_stars():
    raw = '读得真好！<action award_stars delta="3" note="答得好"/>给你加三颗星'
    actions, spoken = parse_actions(raw)
    assert len(actions) == 1
    assert actions[0]['type'] == 'award_stars'
    assert actions[0]['delta'] == 3
    assert actions[0]['note'] == '答得好'
    assert '<action' not in spoken
    assert '读得真好' in spoken
    assert '给你加三颗星' in spoken


def test_xml_record_checkin_with_habit_id():
    raw = '完成阅读 <action record_checkin habit_id="2" note="阅读验证"/>'
    actions, spoken = parse_actions(raw)
    assert len(actions) == 1
    assert actions[0]['type'] == 'record_checkin'
    assert actions[0]['habit_id'] == 2


def test_xml_recommend_toy():
    raw = '想看看有什么玩具吗？<action recommend_toy/>'
    actions, spoken = parse_actions(raw)
    assert len(actions) == 1
    assert actions[0]['type'] == 'recommend_toy'


def test_multiple_xml_actions():
    raw = ('太棒了！<action record_checkin habit_id="2" note="阅读20分钟"/>'
           '<action award_stars delta="3" note="表达流利"/>')
    actions, spoken = parse_actions(raw)
    types_ = [a['type'] for a in actions]
    assert 'record_checkin' in types_
    assert 'award_stars' in types_
    assert '<action' not in spoken


def test_nl_fallback_gei_ni_n_kexing():
    """中文数字"给你三颗星" → 应命中 fallback"""
    raw = '答得真好呀！给你三颗星✨继续努力'
    actions, _ = parse_actions(raw)
    types_ = [a['type'] for a in actions]
    assert 'award_stars' in types_
    aw = next(a for a in actions if a['type'] == 'award_stars')
    assert aw['delta'] == 3


def test_nl_fallback_jiangli():
    """中文数字"奖励你五颗星" → 应命中"""
    raw = '奖励你五颗星，太厉害了！'
    actions, _ = parse_actions(raw)
    aw = next((a for a in actions if a['type'] == 'award_stars'), None)
    assert aw is not None
    assert aw['delta'] == 5


def test_nl_fallback_plus_n_kexing():
    """"真棒 +3颗" → 应命中"""
    raw = '真棒 +3颗 你太厉害了'
    actions, _ = parse_actions(raw)
    aw = next((a for a in actions if a['type'] == 'award_stars'), None)
    assert aw is not None
    assert aw['delta'] == 3


def test_nl_fallback_san_kexiaoxingxing_matches():
    """改进版：'奖励你三颗小星星' 应命中（regex 放宽：颗 + ≤3 任意字符 + 星）"""
    raw = '奖励你三颗小星星，继续努力！'
    actions, _ = parse_actions(raw)
    aw = [a for a in actions if a['type'] == 'award_stars']
    assert len(aw) == 1
    assert aw[0]['delta'] == 3


def test_nl_fallback_emoji():
    """'获得一颗⭐' → 应命中（unicode emoji）"""
    raw = '好棒！获得一颗⭐'
    actions, _ = parse_actions(raw)
    aw = [a for a in actions if a['type'] == 'award_stars']
    assert len(aw) == 1
    assert aw[0]['delta'] == 1


def test_xml_priority_over_nl():
    """XML 存在时不走 NL（避免重复发星）"""
    raw = '<action award_stars delta="2" note="验证通过"/>给你三颗星'
    actions, _ = parse_actions(raw)
    aw = [a for a in actions if a['type'] == 'award_stars']
    assert len(aw) == 1
    assert aw[0]['delta'] == 2


def test_no_action_returns_empty():
    raw = '今天我们去公园玩吧！'
    actions, spoken = parse_actions(raw)
    assert actions == []
    assert spoken == raw.strip()


def test_excessive_newlines_collapsed():
    raw = '好的\n\n\n\n\n继续吧'
    _, spoken = parse_actions(raw)
    assert '\n\n\n' not in spoken
    assert spoken == '好的\n\n继续吧'


def test_nl_no_match_for_random_text():
    raw = '今天我们讲了小狐狸回家的故事很有趣呢'
    actions, _ = parse_actions(raw)
    assert actions == []


def test_nl_match_arabic_digit_with_kexing():
    """数字 + 颗 + 星（标准格式）"""
    raw = '给你2颗星作为奖励'
    actions, _ = parse_actions(raw)
    aw = [a for a in actions if a['type'] == 'award_stars']
    assert len(aw) == 1
    assert aw[0]['delta'] == 2
