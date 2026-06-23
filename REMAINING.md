# 未完成事项（下次继续）

> 基于当前状态：P6 完成，Hermes 桥端到端发星已打通。
> 更新日期：2026-06-23

---

## 一、代码缺失

### 1.1 会话管理（15 分钟限时 + 30 分钟冷却）

- [ ] **后端**：`ai_sessions` 表已有，`_ensure_child_ctx` 中已创建 session，但**无强制结束/冷却**。
  - `internal.py` 有 `/ai-session/start` `/message` `/end`，桥发消息**未调用 `/message` 记日志**、`generate_response` 开始前不检查冷却。
  - 需在 `HabitAwareLLMClient.generate_response` 入口检查上次 `ended_at` + 冷却，超时强制 end + 拒绝回复。
- [ ] **配置**：冷却时长走配置（`.env`/`config.yaml`），默认 15min / 30min。
- [ ] **家长端 UI**：关闭开关 + 调时长。

### 1.2 Hermes action 标签不稳定

- [ ] **当前**：Hermes **有时**输出 `<action award_stars/>`（raw HTTP curl**会**），但 HabitAwareLLMClient 上下文中因 SOUL.md + 长篇 system prompt 叠加，Hermes agent 倾向保持追问不发星。
  - NL fallback 已加（自然语言"给你 N 颗星"→兜底发星）但不可靠。
- [ ] **潜在方案**：
  - a) 简化 system prompt（已做过一轮，效果有限）
  - b) 关联 session 里用不用 SOUL
  - c) **不依赖格式标签，桥做 intent + 情感分析**（TextBlob 或关键词匹配+追问轮次）判断"孩子已回答合理"即触发发星
  - d) 用额外的轻量 LLM 调用（不带 SOUL）做二次判断——但双倍成本
- [ ] **建议优先级**：实测一段时间看 NL fallback 是否够用（孩子说"给我星星"时触发），不够再上方案 c。

### 1.3 `_load_child_mapping` 异步适配

- [x] **已修复**：`set_device_id` 兼容有无 running loop 的情形；`_ensure_child_ctx` 兜底再拉一次。
- [ ] **真正消除 warning**：`HabitAwareLLMClient.__init__` 里如果 on Windows、非 asyncio 线程，`_load_child_mapping` 永远不会 await。但当前端到端已正常工作（child_id 拉到=1），日志无 warning。
- [ ] 潜在：桥的 `ConnectionHandler` 里调用 `set_device_id` 后应确保 loop 是 running 的。

### 1.4 桥 → Flask 日志记录

- [x] **已通**：`award_stars`/`record_checkin` 成功写库。
- [ ] **记录 ai_messages**：桥调 Flasks `/api/internal/ai-session/<sid>/message` 存每条 user + assistant 轮次。
- [ ] **记录 ai_actions**：已通过 `_log_ai_action` 写审计。
- [ ] **待补**：`recommend_toy` 工具未实现在 `_dispatch_action` 中的 request。

### 1.5 SSE 广播到前端

- [x] **已通**：发星/打卡后会 emit 事件（`emit_enabled=True` 时）。
- [ ] **字幕通道未实装到桥**：桥当前直接把口播当 TTS 文本，但不推 `subtitle.ai`/`subtitle.user` SSE 给 Flask。需在 `generate_response` 成功后额外 POST `/api/internal/sse/emit` 推字幕事件。
- [ ] 前端 `useSSE.js` + `SubtitleBar.vue` 组件已写，但 SSE 事件只有发星/打卡事件，缺少字幕流时，电视底部字幕区域保持空白。

### 1.6 家长端功能

- [ ] **AI 行为日志回看**：`/api/parent/ai-actions?child_id=1` → 调 `ai_actions` 表查询，前端 Tab 展示。
- [ ] **AI 直接发星开关**：`/api/parent/settings` → 控制 `HabitAwareLLMClient` 是否可调用 `award_stars`。
- [ ] **device-map 管理 UI**：当前仅后端有 `/api/parent/device-map` 但无前端页面。

### 1.7 动画 / 音效验证

- [x] **已实现**：`ConfettiRain.vue`、`CelebrationOverlay.vue`、`StarBurst.vue`、`useSound.js`（6 种音效）。
- [ ] **未验证电视实际渲染**：Pi Chromium kiosk 下 CSS transition/Canvas 性能未知（可能卡）。
- [ ] **SSE → 动画触发**：桥 emit `stars.awarded` → 前端 `Home.vue` 消费 → 播星爆动画+音效。整体链未完整测（Flask SSE 端口收到了但前端 EventSource 没配好）。

### 1.8 session/device 与 bridge 对接

- [ ] **无完整模拟脚本**：`test2.py`/`test3.py` 跳过 WS、直接从 HabitAwareLLMClient 调 Hermes。未模拟：
  - 实际 ESP32 → WS → `ConnectionHandler._ensure_providers` → `HabitAwareLLMClient.generate_response`
  - `process_audio()` 中 ASR 文本回调 LLM → 口播 → TTS → 回设备
  - 设备端端点检测 + 音频帧累积

---

## 二、测试缺失

### 2.1 无任何自动化测试（项目零测试文件）

```
backend/blueprints/  ─── 0 tests
backend/core/          ─── 0 tests
frontend/src/          ─── 0 tests
bridge/                 ─── 0 tests
```

- [ ] **后端单元测试**（pytest，最小化）：
  - `/mnt/e/opencodeproject/toys_shop/tests/test_habits.py` — core/habits + streaks + treasure + stars
  - `/mnt/e/opencodeproject/toys_shop/tests/test_api_child.py` — Flask test client → `/api/child/today` / `/api/child/checkin` / `award-stars`
  - `/mnt/e/opencodeproject/toys_shop/tests/test_api_internal.py` — `X-Internal-Key` 校验 / 各 tool 端点
  - `/mnt/e/opencodeproject/toys_shop/tests/test_api_parent.py` — 登录 + 审批 + settings
- [ ] **桥测试**：
  - `test_habit_aware_client.py` — `_parse_actions`（XML + NL fallback）、`_dispatch_action` mock、multi-turn history 滑窗
  - 集成测试：`test_habit_aware_client_e2e.py` → 调真实 Hermes（代价高，可仅 mark `e2e`）
- [ ] **前端测试**（Vitest + @vue/test-utils，最小化）：
  - stores: `child.store.spec.js` `parent.store.spec.js`
  - composables: `useSSE.spec.js` `useSound.spec.js`
  - components: `StarBalance.spec.js` `TodaysTaskWall.spec.js`

### 2.2 手动验证清单（需硬件）

- [ ] **Pi 首次部署**：Python venv + `pip install -r requirements.txt` 确认全依赖
- [ ] **FunASR 常驻子进程**：桥启动 3s 后 `ps aux|grep funasr` 确认进程存活；说一句中文看 ASR 返回
- [ ] **Edge TTS**：桥内 `edge-tts --voice zh-CN-XiaoxiaoNeural --text "你好" --write-media /tmp/test.mp3` 正常
- [ ] **opus SILK**：Pi 上 `python3 -c "import opuslib_next; print(opuslib_next.__version__)"`；实测 WS 音频帧收发
- [ ] **device 发现 OTA**：Pi 起桥 → ESP32 连同 WiFi → 设备应打印 OTA URL → WS 自动连接
- [ ] **语音对话**：唤醒"你好小智" → 说"我今天读完书了" → AI 追问 → 答完 → 收到"给你 N 颗星" → 电视同步字幕+星爆动画
- [ ] **sophisticated：桌面浏览 localhost:5000 切 data-mode="tv" 控制台；看不清文字时调整 CSS 变量**
- [ ] **家长入口**：电视端点"家长入口" → 切角色登录 → 6 个 Tab 可操作

---

## 三、部署相关工作

### P7 — 桥可移植收尾

- [ ] **Linux libopus SILK 验证**：`python3 -c "import ctypes; lib=ctypes.CDLL('libopus.so.0'); print('OK')"`。标准 debian libopus 是否含 SILK？不含则需自编译（`--enable-intrinsics`...）。参考 `libs/` 下的旧 `.dll` 需要对应的 `.so` 版。
- [ ] **`server.ota_host` 从 `127.0.0.1` 改 Pi LAN IP**：`config.yaml` 中 `server.ota_host: 192.168.x.x`
- [ ] **FunASR venv 路径配置化**：`config.yaml.asr.funasr.venv_python` → Pi 上指向 `/home/pi/venv/bin/python3`。**代码层面已改好**（`funasr_local.py:23` 读 yaml 配置），但需确认 Pi 上 yaml 值正确。
- [ ] **FunASR 常驻子进程预热**：当前桥已改常驻模式（fork 子进程+JSON stdin/stdout 协议），但 Pi 上未测。模型首次加载约 5-10s，需 confirm 不超时。
- [ ] **确认 ffmpeg**：`which ffmpeg` 正常，Edge TTS 输出 MP3 转换需要它。

### P8 — ESP32 固件

- [ ] **按 Pi 实际 IP 重 patch OTA URL**：`powershell -File 工具/修补固件.ps1 -NewIP <Pi的IP>`。若 Pi 在 `192.168.31.185` 同网则免。
- [ ] **首次配网**：ESP32 上电 → 连热点 `192.168.4.1` → 填 WiFi + 桥 IP。

### P9 — systemd + 安全

- [ ] **三个 systemd unit**：
  - `/etc/systemd/system/xiaozhi-bridge.service` — 指定 venv + `config.yaml` 路径
  - `/etc/systemd/system/toys-shop.service` — `execstart=/home/pi/toys_shop/start.sh`
  - `/etc/systemd/system/chromium-kiosk.service` — `--kiosk http://localhost:5000`
- [ ] **`.env` 文件**：替换所有默认值（`INTERNAL_KEY` `PARENT_TOKEN` `XIAOZHI_DEVICE_ID` `FUNASR_VENV_PYTHON`）
- [ ] **chromium 退出默认打开**：`/home/pi/.config/lxsession/LXDE-pi/autostart @chromium-browser`
- [ ] **Flask debug=False 确认**：已关，但 `app.py` 中 `app.run(debug=False)`，start.sh 不应再传 `--debug`。

### P10 — 调优

- [ ] **Hermes prompt 迭代**：当前 SOUL.md.example 引导的 agent 在人设上很好但不输出 `<action>`。试在 SOUL 中也加 strict XML constraint（但 SOUL 是 agent behavior 文件，不宜加太 rigid 规则）。
- [ ] **FunASR 预热后首次 ASR 延迟**：应 ≤ 300ms（子进程常驻+模型常驻）。若 >1s 需排查。
- [ ] **每日 LLM 调用上限**：`/api/parent/settings` 存 `daily_llm_cap=100`，桥统计本日调用数超限返回"今天聊太多啦休息一下"。
- [ ] **安全审计**：所有 `X-Internal-Key` == `change-me-internal-key` 必须改生产。

---

## 四、已知问题 / 技术债

| # | 问题 | 影响 | 优先级 |
|---|------|------|--------|
| 1 | `_load_child_mapping` 在同步 init 中 create_task 可能不 await 导致 child_id None（已加兜底） | 低（已兜底但日志可能报 warning） | Medium |
| 2 | Hermes 输出 `<action/>` 标签一致性差；NL fallback 对"给你三颗星 🌟"目前能匹配"给你(N)颗(星)"模式的 regex。但若 AI 说"奖励你三颗小星星"→**无法触发**（"奖励N颗小星星" 不含"⭐"emoji且第三轮 r'(\d)\s*颗\s*星' 会命中——测试已覆盖 `奖励你三颗小星星` 格式？regex 要求数字紧跟"颗" > `星星` 不参与。实际：`(d)颗\s*星` 对"三颗小星星"不会命中（"小"在"颗"和"星"之间）。 | 中 | Low |
| 3 | `/api/internal/device-map` 之前被 SPA fallback 截获返回 index.html（已修：加 `/api/` 前检查 + 蓝图注册路由）| 已解决 | — |
| 4 | 桥 `HabitAwareLLMClient` 的 `max_history_rounds=10` 滑窗——但 `/v1/chat/completions` 有 `max_tokens=400`，长对话回灌后 AI 可能遗忘前文。 | 低（Hermes 本身有 context window） | Low |
| 5 | 桥 `recommend_toy` 工具未实现 handler（在 `TOOL_HANDLERS` 中只 `pass`） | 不影响主链路 | Low |
| 6 | 桥无连接超时看门狗 | TTS 卡住时连接悬空 | Low |
| 7 | 前端 `useSSE.js` import `useUIStore` 可能不存在于 store 导出 | 需 `npm run build` 检查 | Medium |

---

## 五、快速启动建议（下次回来）

1. **优先级最高**：Liunx libopus SILK 验证 → 改 `ota_host` → 填 `.env` → 首次 Pi 上启动看桥+Flask 两个进程都起来。
2. **测试**：`pytest` 装好后补：`test_parse_actions`（NL fallback 测试 "奖励你三颗小星星" 这种格式）、`test_award_stars_api`（Flask test client）。
3. **前端**：`npm run build` → Pi 刷新就能看到 TV UI。检查 `data-mode="tv"` 选择器生效。
4. **端到端**：Pi 上跑 `python3` test 模拟语音对话（调 Hermes 真实 API）看发星。
