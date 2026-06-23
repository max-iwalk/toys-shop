# 玩具习惯养成 + AI 语音导学系统 — 项目规划

> 原项目是一个简单的"玩具商城"电商 demo（Flask + Vue 3），现改造为面向儿童的**习惯养成激励系统**，
> 玩具作为积分兑换的奖励载体。运行于**树莓派连接电视**的展示环境，并接入 **AI 语音对话**。
>
> 语音链路复用用户已有的两份资产：**小智 ESP32 固件**（星之立方 Cube 0.96" OLED-WiFi 整机）+
> **xiaozhi-hermes-bridge**（已通工作的 Python 桥，含 OTA mock + WebSocket + FunASR STT + Edge TTS + Hermes
> OpenAI 兼容 LLM 调用）。AI 大脑用 **Hermes Agent**，通过桥的 `HermesLLMClient` 接入，引导孩子完成任务、
> 训练语言表达能力。

---

## 零、现有资产盘点（复用为本系统的语音链路）

### 0.1 `xiaozhi-esp32-ota-patch/` — ESP32 固件包

| 项 | 值 |
|---|---|
| 固件来源 | 开源 **小智 (Xiaozhi)** AI 语音助手固件，已编译好 |
| 目标板 | 星之立方 Cube 0.96" OLED-WiFi（ESP32-S3）**——用户已有整机** |
| 音频 codec 电路 | `NoAudioCodec`（裸 I2S，**无** 外部 DAC；与原假设 MAX98357A 不同） |
| 唤醒词 | **"你好小智"**（WakeNet9 烧入固件，无需自研唤醒） |
| 传输 | OTA 发现 `POST http://<bridge>:8081/xiaozhi/ota/` → 返回 `websocket.url` → `ws://<bridge>:8080` |
| 音频格式 | Opus 16kHz mono，20ms 帧（`frame_size=320`；config.yaml `frame_duration:60` 仅为声明值，代码用 20ms） |
| 协议版本 | `protocolVersion 2024-11-05`，hello `serverInfo.name=xingzhi-cube-0.96oled-wifi` |
| 已 patch 的 OTA IP | `192.168.31.185:8081`（用户局域网；换网需用 `工具/修补固件.ps1 -NewIP <新 IP>` 重 patch） |
| 端点检测 | **在 ESP32 固件侧**（不在桥），符合"P0OTA VAD"决策 |
| 配网 | 上电后连热点访问 `192.168.4.1`；`/advanced/config` 可改 ssid/password/ota_url 等 |
| 刷机 | `esptool --chip esp32s3 --baud 921600 write_flash 0x0 patched_firmware.bin` |

**P8 交付内容（因用户已有整机，简化为）**：
- 按实际 Pi IP 重新 patch OTA URL（用 `工具/修补固件.ps1 -NewIP <Pi的IP>`），或若 Pi 在 `192.168.31.185` 同网则免 patch。
- 首次配网连 `192.168.4.1` 填 WiFi。
- 不写固件源码、不焊硬件。

### 0.2 `xiaozhi-hermes-bridge/` — 语音桥（本系统核心复用件）

已是完整工作的桥，等于原计划中"从零写 `speech-gateway.py`"的工作已完成。**需补的关键件见 §7**。

**现状**：
- `app.py`：ctypes 预载 `libs/opus.dll` → `setup_logging()` → 启动 OTA mock `127.0.0.1:8081/xiaozhi/ota/` + WebSocket `0.0.0.0:8080`。
- `core/websocket_server.py`：WS 服务 + per-connection `ConnectionHandler`。
- `core/connection_handler.py`（570 行，主编排）：hello 握手 → listen start/stop/detect 状态机 → Opus 帧累积 → `process_audio()`：ASR → LLM → `_clean_text_for_tts` → TTS → 按 20ms 节奏发 Opus 帧回设备。
- `core/providers/asr/funasr_local.py`：**FunASR SenseVoiceSmall**，子进程跑 `funasr.AutoModel`，中文精度好（用户明确不换 faster-whisper）。
- `core/providers/tts/edge_tts.py`：Edge TTS（`zh-CN-XiaoxiaoNeural`），返回 MP3 → ffmpeg 转 PCM → 重新编码 Opus 20ms。
- `core/providers/llm/hermes_client.py`：`HermesLLMClient.generate_response(text)` 调 OpenAI 兼容 `/v1/chat/completions`（Hermes API Server），**单轮无 system prompt 无 history 无 tools**。
- `config.yaml`：`server.ip 0.0.0.0 / port 8080 / ota_port 8081`、`asr.provider=funasr_local`、`tts.provider=edge`、`llm.api_url/api_key/model=hermes-agent`。

**缺的件（本系统要加的）**：
1. system prompt（儿童导师人设 + 今日任务上下文无处注入）
2. 对话历史（每次单轮 —— 但苏格拉底追问要**多轮**，必须补）
3. tool calling（AI 不能发星/打卡 —— 必须补）
4. device-id ↔ child_id 映射
5. 桥→电视 SSE 广播通道（动画+音效同步）
6. 两个可移植坑（见 §十七）

### 0.3 资产-API 兼容性
固件 hello `serverInfo.name=xingzhi-cube-0.96oled-wifi` 与桥的 hello 响应（取自 `config["xiaozhi"]` 注入 `session_id`）兼容——桥不按板名白名单门禁，直接接收。OTA 响应返回的 `websocket.url` 用 `ota_host` 推导，**必须把 `server.ota_host` 从 `127.0.0.1` 改成 Pi 的 LAN IP**，否则设备拿到指向 127.0.0.1 的 WS URL。

---

## 一、设计哲学

### 核心定位
这不是玩具商城，而是"习惯养成 + 积分兑换玩具"的儿童教育激励系统。玩具是奖品的视觉化载体。

### 成瘾逻辑（温和正反馈路线）

采用**温和正反馈**路线，在不依赖损失焦虑和随机赌性的前提下让孩子持续参与：

| 机制 | 心理驱动 | 风险控制 |
|---|---|---|
| 阶梯式玩具库 | "再攒 X 星就解锁"（目标梯度） | 每档目标跨度合理 |
| 限定玩具轮换 | 未知好奇（稀缺但不焦虑） | 家长控制频率 |
| 宝箱稀缺制 | 低频随机惊喜 | 每周仅 1–2 次，家长开关 |
| 连胜 + 护盾 | 习惯粘性而不施压 | 每月 1–2 枚护盾，断连胜可补救 |
| 成长可视化 | 进度感/掌控感 | 纯正向，只增不减 |
| 仅个人挑战 | 自我超越 | 不引入排行比较 |

**不采用**：严格连胜（断即清零）、每日高频随机抽卡、排行榜——这些对低龄孩子压力过大或临近赌性。

---

## 二、使用场景

- **部署目标**：树莓派 4 连接电视（Chromium kiosk 模式全屏展示）。
- **用户角色**：家长发布任务 + 孩子执行。
- **年龄梯度**：按年级（1-6）+ 难度（简单/中等/困难）双维度。
- **奖励机制**：积分兑换（星星积分 → 兑换玩具）。
- **任务类型**：日常习惯打卡 + 家长可发布的专项任务。
- **游戏化**：动画 + 音效反馈为吸引力核心。
- **社交**：仅个人挑战（多孩子各自独立，不互比）。
- **AI 语音**：提升语言表达能力，AI 引导完成任务、逻辑思考、闲聊；苏格拉底追问验证任务完成。
- **语音链路**：ESP32 整机（小智 Cube）↔ Pi 上的 `xiaozhi-hermes-bridge` ↔ Hermes Agent。

---

## 三、整体架构（修正：复用桥，不自建 speech-gateway）

```
┌────────────── 硬件层（用户已有整机）─────────────┐
│ 星之立方 Cube 0.96" OLED-WiFi (ESP32-S3)          │
│ · 唤醒词"你好小智"  · 裸 I2S（无外置 DAC）        │
│ · 端点检测在固件侧  · Opus 16kHz mono 20ms 帧    │
└───────┬───────────────────▲──────────────────────┘
   WebSocket(音频帧)         WebSocket(TTS Opus 帧)
        ▼                   │
┌────────────── Pi 服务层 (一台 Pi 4) ──────────────┐
│                                                   │
│  ① xiaozhi-hermes-bridge  (复用，不改主流程)      │
│     · OTA mock :8081 + WS :8080                    │
│     · FunASR SenseVoiceSmall 常驻子进程 STT       │
│     · Edge TTS (zh-CN-XiaoxiaoNeural)              │
│     · HabitAwareLLMClient (新增包装 HermesLLMClient)│
│        - 注入 system prompt (儿童导师 + 今日任务)   │
│        - 按 session_id 维护多轮对话历史            │
│        - OpenAI tool calling → 调 Flask internal   │
│        - 解析发星/打卡 → SSE 广播给电视前端         │
│     · device-id ↔ child_id 映射 (启动时从 Flask 拉) │
│                                                   │
│  ② backend/app.py  (Flask, 单进程)                │
│     · 托管 SPA + /api/child + /api/parent          │
│     · /api/ai/stream SSE: 字幕/发星/解锁事件       │
│     · /api/internal/* 仅供桥用 X-Internal-Key 校验  │
│                                                   │
│  ③ hermes-agent 进程 (OpenAI 兼容 API Server)      │
│     · SOUL.md = 温柔鼓励型儿童导师                  │
│     · Memory USER.md 累积孩子兴趣弱项              │
│     · Skills: 苏格拉底追问/讲故事/表扬模板          │
│     · LLM: Nous Portal 默认 (provider 可切)        │
└───────┬───────────────────▲───────────────────────┘
        │ HTTP (tools 调用)   │ SSE 事件
        ▼                   │
   Flask 习惯后端 (toys.db + 新表)    电视前端(EventSource 消费)
```

### 数据流要点（修正）
- **复用桥**：不重写 `speech-gateway.py`，直接在 `xiaozhi-hermes-bridge` 上扩展。
- **唯一要改的桥代码**：`core/providers/llm/hermes_client.py` 包一层 `HabitAwareLLMClient`（详见 §六）。
- **Hermes 当大脑**：用其 OpenAI 兼容 API Server 暴露 HTTP 接口；不启用 Hermes CLI Voice Mode（避免和桥音频路径冲突）。
- **Pi 上跑三件事**：① `xiaozhi-hermes-bridge`（语音）② Flask 习惯后端 ③ Hermes Agent 进程（LLM 走云）。
- **AI 直接发星**：桥通过 tool calling 调 Flask `/api/internal/*` 写库 → 同时广播 SSE 给电视前端 → 电视播星星动画+音效（视觉与 ESP32 语音同步）。
- **端点检测在 ESP32 固件侧**（设备发 `listen start/stop`，桥只触发处理）。
- **LLM provider 抽象**：`config.yaml`/`.env` 切换 Nous Portal/OpenRouter/OpenAI，默认 Nous Portal 一站式。

---

## 四、硬件清单（简化：用户已有整机）

- ✅ 星之立方 Cube 0.96" OLED-WiFi（ESP32-S3）——**用户已有**
- 树莓派 4（Pi 服务层，跑桥 + Flask + Hermes）
- 电视（HDMI 显示，Chromium kiosk）
- 可选：USB 麦克风/小音箱备用（电视 HDMI 出声，桥>TTS 默认走 ESP32 喇叭）

**P8 仅做**：按 Pi IP 重 patch OTA URL；首次配网 `192.168.4.1`。不写固件源码、不焊硬件。

### 默认决策汇总
- STT 方案：**FunASR SenseVoiceSmall 常驻子进程**（保留中文精度，消除冷启动）
- 声音输出：**ESP32 扬声器**（整机自带）
- 端点检测：**ESP32 固件侧**（桥不重复 VAD）
- 电视联动：**字幕 + 动画同步**（SSE 推事件）
- 中断逻辑：**可中断**（TTS 期间孩子开口 → 设备端 VAD → 发 abort，桥中止 TTS）
- 孩子身份：**不识别，默认孩子**（家庭单孩子；桥按 device-id 映射默认 child_id）

---

## 五、数据模型

### 5.1 扩展 toys 表（新增列）

```sql
ALTER TABLE toys ADD COLUMN difficulty TEXT DEFAULT '中等';   -- 简单/中等/困难
ALTER TABLE toys ADD COLUMN points_cost INTEGER DEFAULT 50;    -- 积分价
ALTER TABLE toys ADD COLUMN unlock_tier INTEGER DEFAULT 1;     -- 解锁档位 1..N
ALTER TABLE toys ADD COLUMN is_limited INTEGER DEFAULT 0;       -- 限定玩具
ALTER TABLE toys ADD COLUMN limited_until TEXT;                 -- 限定截止时间
```

### 5.2 习惯养成核心表

```sql
children(id, name, grade, avatar, total_stars, created_at)
parents(id, username, password_hash, created_at)
habits(id, title, grade, difficulty, stars, schedule,  -- 每日/每周N次
       icon, active, created_by)
checkins(id, child_id, habit_id, date, status,  -- 待审/通过/驳回
         note, approved_by, approved_at,
         source)  -- manual/ai  标记是 AI 发起还是孩子手动
transactions(id, child_id, delta, type,  -- 打卡/兑换/宝箱/徽章/调整
             ref_id, note, created_at)
redemptions(id, child_id, toy_id, cost, status,  -- 待领/已领
            created_at)
badges(code, title, icon, condition_json)
child_badges(child_id, badge_code, earned_at)
streaks(child_id, habit_id, current_streak, best_streak,
        shields_remaining, last_checkin_date, PRIMARY KEY(child_id, habit_id))
treasure_chests(id, child_id, granted_date, opened,  -- 宝箱配额
                reward_stars)
limited_offers(toy_id, child_id, appeared_at)  -- 限定玩具曝光记录
```

### 5.3 AI 相关表

```sql
ai_sessions(id, child_id, started_at, ended_at)
ai_messages(id, session_id, role, content, tool_calls_json, created_at)
ai_actions(id, session_id, tool, payload_json, result_json)  -- AI 通过 tool calling 执行动作留痕
verification_questions(id, checkin_id, question, answer,
                       judged_correct, judge_note)
device_child_map(device_id TEXT PRIMARY KEY, child_id INTEGER)  -- 桥用：device-id ↔ child_id
```

**设计要点**：
- `transactions` 记积分流水可审计；`total_stars` 由流水汇总而非独立维护防漂移。
- `streaks` 含 `shields_remaining`（每月 1–2 枚），断连胜消耗护盾保住。
- `checkins.source` 标记 AI 发起 vs 手动，便于家长回看 AI 行为。
- 所有 AI 动作进 `ai_actions` 审计表，家长端可回看。
- `device_child_map` 让桥把 ESP32 device-id 映射到默认孩子档案。

### 5.4 种子数据
- 默认建一个示例孩子档案"小明/3 年级"，便于开发期看完整 UI；生产时由家长端新建。
- 习惯模板 6 条（按年级分难度）、徽章 8 枚、阶梯档位默认值。
- `device_child_map` 默认一行：ESP32 device-id → 小明 child_id。

---

## 六、HabitAwareLLMClient（替代原"MCP Server"方案，改在桥内实现）

**核心扩展点**：`xiaozhi-hermes-bridge/core/providers/llm/hermes_client.py::HermesLLMClient.generate_response`，
包一层 `HabitAwareLLMClient`（继承或包装）。

### 6.1 注入 system prompt
每次 LLM 调用前往 `messages` 头部插一条 `role:"system"`：
- 儿童导师人设（温柔鼓励、苏格拉底追问、禁成人话题/直接给答案/羞辱、表扬努力而非聪明）。
- **今日任务上下文**：调 Flask `/api/child/<id>/today` 拉取今日待办习惯 + 当前星数 + 连胜，拼进 system prompt 让 AI 知道有什么可发星的任务。

### 6.2 对话历史（多轮——苏格拉底追问必需）
按 `session_id` 维护一个内存 + 可选落盘的对话 array（近期 N 轮滑窗，防 token 爆）。每次调用把 array 直接作为 `messages` 发给 Hermes，让 AI 能延续追问（"刚才你说小狐狸回家了，那它怎么找到家的？"）。会话结束写 `ai_messages` 落库。

### 6.3 OpenAI tool calling（让 AI 能执行动作）
在 `/v1/chat/completions` payload 加 `tools` 字段（OpenAI 标准），声明 habit-tools：

| tool name | 作用 |
|---|---|
| `get_child_profile` | 拿默认孩子档案(年级/总星/连胜/护盾) |
| `get_today_habits` | 今日待办习惯 |
| `record_checkin` | 记一次打卡(状态=已通过，因 AI 已验证) |
| `ask_verification_question` | 登验证提问+孩子答案+AI 判定 |
| `award_stars` | 给指定类型发星(写 transactions) |
| `get_toys_unlocked` | 拿当前孩子可兑换玩具 |
| `get_streaks` | 连胜数/护盾余量 |
| `recommend_toy` | 根据孩子兴趣/星数推荐一件玩具 |

Hermes 若返回 `finish_reason:"tool_calls"` → 桥解析 `tool_calls` → 用 `aiohttp` 调 Flask `/api/internal/*`（带 `X-Internal-Key` 共享密钥）→ 把 tool result 包成 `role:"tool"` 消息回灌进 `messages` → 再请求一次 Hermes 拿最终口播文本。所有 tool 调用写 `ai_actions` 审计表。

### 6.4 SSE 广播给电视
桥执行 `award_stars`/`record_checkin` 等动作后，除了回灌 Hermes，还通过新增的桥内广播通道（向 Flask `/api/ai/stream` 发事件，或桥直接开一个 SSE 端点）推事件给电视前端：`stars.awarded` / `badge.unlocked` / `redemption.created` / `subtitle.user` / `subtitle.ai` / `ai.thinking`。电视前端 EventSource 消费触发动画+音效。

### 6.5 device-id ↔ child_id
桥启动时（或首次 hello 时）从 Flask `/api/internal/device-map?device_id=...` 拉映射，落到 `ConnectionHandler` 实例上，传给 `HabitAwareLLMClient` 作为 ctx，所有 tool 调用默认作用于该 child_id。

### 6.6 AI 权限边界
- **习惯打卡**：AI 验证后可直接发星（`record_checkin` + `award_stars`）。
- **玩具兑换/宝箱倍率**：仍走家长审核（tool 不暴露直接兑换，只能 `recommend_toy`）。
- **大额奖励**：走家长审核。

---

## 七、教育闭环（AI 验证式发星）

```
孩子:"妈妈我读完书了"
  ↓ HabitAwareLLMClient 注入今日任务上下文 → 命中"阅读20分钟"
  ↓ Hermes 苏格拉底追问:"真好！给我讲讲你最喜欢那一段，用你自己的话"
孩子:"…小狐狸终于回家了那段…"
  ↓ Hermes 判定答得出/答得值（多轮历史让它能延续）
答得好 ─> tool record_checkin + award_stars(3) → Flask 写库
       ─> SSE 推 "stars.awarded" ─> 电视星星动画+音效 ─> ESP32 Edge TTS "叮咚 + 表扬"
答不出 ─> 温柔追问 "再想想？或者把书翻到那段读给我听" 不发星，等下一轮
```

诚实校验：AI 判定可错。所有 `ask_verification_question`+判定写库，家长端可回看干预；连续多次"答不出就放水"触发家长通知。AI 用开放问逼孩子输出完整句，答得好正向强化——这是语言表达训练的实质。

---

## 八、后端 API（Flask）重构

### 8.1 保留
玩具 CRUD、Excel 导入/模板、stats（家长端用）。

### 8.2 模块化蓝图
- `/api/child/*`：孩子端（今日习惯、打卡、积分、玩具兑换、徽章、成长记录）
- `/api/parent/*`：家长端（登录、孩子 CRUD、习惯 CRUD、待审打卡、审核、调积分、兑换发放确认、徽章管理、AI 行为日志回看、device-map 管理）
- `/api/ai/stream`：SSE 推字幕/动作事件给电视前端
- `/api/internal/*`：仅供桥用，`X-Internal-Key` 校验（child-profile/today-habits/record-checkin/award-stars/toys/streaks/device-map）

### 8.3 关键接口草案
- `POST /api/child/checkin`（打卡→待审 或 信任模式直接发星）
- `GET /api/child/today`（今日习惯 + 星数 + 连胜 + 宝箱可用）
- `POST /api/child/treasure/open`
- `GET /api/child/toys?tier=1`（按解锁档可见玩具 + 限定曝光）
- `POST /api/child/redeem`（兑换：检够分、扣分、建 redemptions 记录）
- `POST /api/parent/login`、`GET /api/parent/pending-checkins`、`POST /api/parent/approve`
- `GET /api/internal/device-map`、`GET /api/internal/child/<id>/today` 等
- `GET /api/ai/stream`（SSE）

### 8.4 沿用的架构修复
- 关闭 debug 模式（`debug=False`）
- CORS 收敛（同源后可移除全局 CORS）
- Excel 事务整体包裹修复
- SPA fallback（未知路径返回 `index.html`）
- 托管前端 `dist/` 静态文件（同源解决 `localhost:5000` 硬编码）
- admin 写接口加共享密钥校验
- 提供生产启动命令（`gunicorn -w 2 -b 0.0.0.0:5000 app:app`）

---

## 九、前端重构

### 9.1 目录结构

```
/src
 ├─ stores/
 │   ├─ cart.js         → 改造为心愿单/兑换车（保留 addToCart 语义）
 │   ├─ child.js        新：当前孩子、total_stars、todayTasks、streaks
 │   ├─ parent.js       新：登录态、待审列表
 │   └─ ui.js           新：Toast + Modal + 音效开关 + 主题
 ├─ views/
 │   ├─ Home.vue         孩子端主界面（今日任务墙 + 星星常驻 + 玩具库入口 + 成长树）
 │   ├─ Detail.vue       玩具详情 → 显示积分价/解锁条件/兑换按钮
 │   ├─ Admin.vue        家长后台（待审收件箱 + 习惯发布 + 玩具管理 + 看板）
 │   └─ ToyForm.vue      新增 difficulty/points_cost/unlock_tier/is_limited 字段
 ├─ components/
 │   ├─ TodaysTaskWall.vue   大卡片一键打卡→动画+音效
 │   ├─ StarBalance.vue      顶部常驻带光效的星星数
 │   ├─ StreakRibbon.vue     连胜+护盾显示
 │   ├─ TreasureChest.vue    宝箱（可开→开箱动画）
 │   ├─ GrowthTree.vue       成长树可视化
 │   ├─ BadgeWall.vue        徽章墙
 │   ├─ ToyLockOverlay.vue   锁定卡片+解锁进度条
 │   ├─ LimitedToyBadge.vue  限定角标
 │   ├─ Toast.vue + Modal.vue  替换原生 alert/confirm
 │   ├─ VoiceIndicator.vue   右上角常驻语音状态指示
 │   ├─ SubtitleBar.vue       语音对话字幕（SSE 消费）
 │   └─ ...现有卡片/筛选组件保留并 TV 化
 ├─ composables/
 │   ├─ useToast.js
 │   ├─ useSpatialNav.js     ↑↓←→/Enter 空间导航（遥控器+键盘底座）
 │   ├─ useVoice.js          startListening/onResult/onError 空实现（语音骨架，桥已接通语音则这层仅用于浏览器端备用）
 │   ├─ useSSE.js            EventSource 消费 /api/ai/stream
 │   └─ useSound.js          Web Audio 合成音效（打卡/开箱/徽章/兑换）
 ├─ voice/
 │   └─ voiceCommands.js     完整指令集→映射导航动作函数
 └─ ...
```

### 9.2 TV 适配
- 设计令牌（CSS 变量 `:root`）+ `data-mode="tv"` TV 比例尺（字号 ~22–28px、全宽、点击区 ≥48px）
- 全屏布局，去掉 1200px 上限
- 图片本地化到 `public/uploads/`、`loading="lazy"` + 失败占位 + 骨架屏
- 懒加载 Admin/ToyForm/Detail

### 9.3 电视前端对话同步
- EventSource 连 `/api/ai/stream`
- 收 `subtitle.user` → 显示孩子说的字幕（底部胶囊）
- 收 `subtitle.ai` → 显示 AI 说的字幕
- 收 `ai.thinking` → 显示"思考中…"气泡
- 收 `stars.awarded` → 播星星飞溅动画+音效，更新顶部星数
- 收 `badge.unlocked` → 徽章弹窗
- 收 `redemption.created` → 开箱动画
- 对话时不影响玩具库卡片浏览

### 9.4 动画与音效
- CSS `<Transition>` + 轻量 JS 粒子实现，**不引入重型动画库**省 Pi 资源
- 四类核心过场：星星飞溅（打卡）、彩带/烟花（审核通过）、开箱（宝箱/兑换）、徽章解锁弹窗
- 音效用 `useSound.js` 内 Web Audio 振荡器合成短提示音（默认零依赖即用），`.env` 可切本地 mp3

### 9.5 语音控制预留
桥已接通 ESP32 语音链路；前端的 `useVoice`/`voiceCommands` 仅作为**浏览器键盘/遥控器备用**入口（非主路径），主路径是 ESP32→桥→AI。

---

## 十、温和成瘾逻辑规则要点

1. **阶梯解锁**：玩具按 `unlock_tier` 分档，需累计积分达档位才解锁可见/可兑换（例：档1=0星、档2=200、档3=500…）。锁定卡片显示"再攒 X 星解锁"进度条。
2. **连胜加成**：连续打卡达阈值后单次星星 ×1.5（温和不爆表）；护盾断时仅扣护盾不重置；连胜数字只涨不主动清零。
3. **宝箱**：每周配额宝箱图标出现在今日任务墙，打开触发开箱动画+音效；倍率 1×/2×/3× 概率由后端配置（默认 60/30/10），**结果前端不可预测**但后端留痕可审计。
4. **限定玩具**：系统周期性上架限定款（数量/时间窗），带"限定"角标；错过不扣分/不掉级 → 温和错过而非损失。
5. **成长树**：用累计积分充能成长树，点亮节点解锁动画过场，纯展示性。
6. **徽章**：里程碑式（连续3天/7天/30天、累计100星、首次兑换…），解锁弹窗动画。
7. **音视频反馈阈值**：长动画（开箱/徽章）每次只播一次，避免重复高刺激疲劳。

---

## 十一、儿童安全与表达训练

- **SOUL.md（Hermes 侧）+ system prompt（桥侧双保险）**：温柔鼓励、不评判、年龄适配语言、禁危险话题、表扬努力而非聪明（成长型思维）。
- **回答约束**：禁成人话题/解题直接给答案（引导思考）/羞辱。
- **语言表达训练**：AI 优先用开放式问句（"你觉得呢""用自己的话说说"），孩子答短句时 AI 示范完整长句复述一次（不强迫纠正，避免挫败）。
- **会话超时**：单次会话最长 15 分钟自动停（防沉迷），冷却 30 分钟才能再开（家长可调）；温和反成瘾护栏。
- **家长端**：可回看 AI 行为日志、关掉"AI 直接发星"切回手动、调考验难度。
- **成本护栏**：可设每日 LLM 调用上限，触发提示"今天聊太多次啦休息一下"。

---

## 十二、LLM Provider 抽象

`.env`（Pi 上）：
```
HERMES_PROVIDER=nous_portal      # 默认
# openrouter / openai 可切
```

切换只需改 Hermes 配置，业务代码不变。Nous Portal 一站式（模型+web+TTS+图）开箱即用。LLM 选型倾向中文儿童友好模型；后续实测可换。

桥的 `config.yaml` `llm.api_url/api_key/model` 同样可在三种部署场景间切：
- Pi 本地：`http://127.0.0.1:8642/v1`
- Windows 同 LAN：`http://192.168.31.178:8642/v1`（需 `hermes gateway` 监听 0.0.0.0）
- Windows SSH tunnel：`http://127.0.0.1:18642/v1`

---

## 十三、部署工程化

- `npm run build` → Flask 托管 `frontend/dist/` + `/api`，单进程同源（端口 5000）→ 解决 `localhost:5000` 硬编码无法 LAN 访问
- `systemd` 三个单元：
  1. `xiaozhi-hermes-bridge.service`（语音桥 + 常驻 FunASR 子进程）
  2. `flask.service`（习惯后端 + 托管 SPA）
  3. `chromium-kiosk.service`（全屏浏览器 → `http://localhost:5000`）
  外加 Hermes Agent（若 Pi 跑则为第四单元，或 LLM 走云则不需要）
- venv 预装依赖，避免每次开机 `pip3 install`
- Chromium kiosk：`--kiosk --noerrdialogs --disable-translate http://localhost:5000`，无桌面自动登录
- `.env` 运行时开关：端口、家长入口是否在电视端显示、音效开关、唤醒词、宝箱频率/倍率、护盾数、LLM provider、AI 会话时长/冷却、**FunASR venv 路径**、`server.ota_host=Pi的LAN IP`

---

## 十四、分阶段交付（修正）

| 阶段 | 内容 | 价值 |
|---|---|---|
| **P1** | 架构地基：Flask 托管 SPA + URL 修复 + 关 debug + 构建链 | 能跑上 Pi |
| **P2** | 数据 & 习惯 API：toys 扩列 + 习惯/AI 各表 + parent/child/internal 蓝图 + 校验 + 成瘾规则后端 | 激励后端就绪 |
| **P3** | 孩子端 TV UI：今日任务墙 + 星星常驻 + 解锁档玩具库 + 成长树 + 徽章 + Toast/Modal + 设计令牌 + 空间导航 + SSE 消费 | 电视可用 |
| **P4** | 家长端：待审收件箱 + 习惯发布器 + 扩展玩具管理 + 配额发放 + AI 行为日志回看 + device-map 管理 + 看板 | 闭环运营 |
| **P5** | 动画音效：打卡/审核/兑换/宝箱/徽章四类过场 + 合成音效 | 吸引孩子 |
| **P6** | Hermes + 桥扩展：Hermes 安装 + API Server + SOUL.md + Memory + Skills + provider 抽象；桥内 `HabitAwareLLMClient`（system prompt + 多轮 history + tool calling + SSE 广播 + device-map） | AI 大脑上线 + 桥可发星 |
| **P7** | 桥可移植性：FunASR 常驻子进程 + venv 路径配置化 + Linux libopus(SILK) 验证 + `ota_host` 改 LAN IP | 桥跑上 Pi |
| **P8** | ESP32 整机：按 Pi IP 重 patch OTA URL（用 `修补固件.ps1`）+ 首次配网 `192.168.4.1` | 硬件落地（用户已有整机） |
| **P9** | 部署：systemd 三单元 + venv + .env + 安全 | 长期稳定 |
| **P10** | 调优：Hermes prompt 苏格拉底追问语气 + FunASR 常驻进程预热 + 安全/成本护栏实测 | 体验打磨 |

---

## 十五、待确认事项

1. **AI 直接发星的边界**：建议习惯打卡 AI 可发星，但玩具兑换/宝箱倍率仍走家长审核。
2. **反沉迷护栏**：是否启用会话限 15 分钟 + 30 分钟冷却（默认开，可关）。
3. **种子孩子档案**："小明/3年级"是否默认建以便开发期看完整 UI。
4. **"购物车"语义**：复用 `cart.js` 改造为心愿单/兑换车，保留 `addToCart` 命名以减少改动量；还是彻底重命名为 `wishlist`/`redemptionCart`。
5. **音效素材**：Web Audio 合成短提示音（零依赖即用）还是本地 mp3（听感更好）。
6. **图片本地化**：现有 24 张 icons8 图直接下载转化，还是用户提供本地素材。
7. **家长入口访问方式**：电视上切角色登录，还是仅限 LAN 内另一台设备访问后台。
8. **Pi 与固件现 patch 的 `192.168.31.185` 是否同网**：同网免 patch，否则需重 patch。

### 已确认决策
- ✅ STT 方案：**FunASR SenseVoiceSmall 常驻子进程**（不换 faster-whisper，因中文识别差）
- ✅ 星之立方 Cube 0.96 OLED-WiFi：**用户已有整机**，P8 仅做 OTA patch + 配网
- ✅ Hermes + LLM：**Hermes 跑 Pi + 云端 LLM**（Nous Portal 默认，provider 可切）
- ✅ AI 行动权限：**AI 验证后可直接发星**，大额/兑换走家长审核
- ✅ 任务验证：**苏格拉底追问**（要实现多轮对话历史）
- ✅ 电视联动：**字幕 + 动画同步**
- ✅ 可中断
- ✅ 孩子身份：**不识别，默认孩子**
- ✅ 声音输出：**ESP32 扬声器**
- ✅ 端点检测：**ESP32 固件侧**
- ✅ 语音链路：**复用 xiaozhi-hermes-bridge，不自建 speech-gateway**

---

## 十六、技术栈

### 后端
- Python 3 / Flask 3.0 / Flask-CORS / openpyxl（现有）
- Hermes Agent（AI 大脑，OpenAI 兼容 API Server）
- sqlite3（现有，扩展表）
- gunicorn（生产）

### 语音桥（复用现有 + 扩展）
- `xiaozhi-hermes-bridge`（Python，aiohttp + websockets）
- FunASR SenseVoiceSmall（中文 STT，常驻子进程模式）
- Edge TTS（TTS，免费云，`zh-CN-XiaoxiaoNeural`）
- opuslib_next + libs/opus（SILK-capable，Windows .dll / Pi 需 .so）
- ffmpeg（MP3↔PCM 转换）

### 前端
- Vue 3.5 / Vite 8 / Pinia 3 / Vue Router 4 / Axios（现有）
- Web Audio API（合成音效）
- EventSource（SSE 消费）

### 硬件
- 树莓派 4（Pi 服务层）
- 星之立方 Cube 0.96" OLED-WiFi（ESP32-S3，用户已有整机）
- 电视（HDMI 显示）

### 部署
- systemd（三单元：桥 / flask / chromium-kiosk）
- Chromium kiosk 模式

---

## 十七、移植坑与已知问题（聚焦 Pi 部署）

### 17.1 FunASR venv 硬编码路径（必须修）
`xiaozhi-hermes-bridge/core/providers/asr/funasr_local.py:23` 硬编码
`E:\PycharmProject\xiaozhi-esp32-server\main\xiaozhi-server\.venv\Scripts\python.exe`。
**修法**：从 `config.yaml.asr.funasr.venv_python` 读，Pi 上指向 Pi 的 venv。P7 处理。

### 17.2 FunASR 冷启动慢（必须修）
当前每次 ASR 调用 spawn 新进程加载模型（~秒级）。
**修法**：改为**常驻子进程**——桥启动时 fork 一个子进程加载 SenseVoiceSmall 常驻，
stdin/stdout JSON 协议通信（`{"wav":"/tmp/xxx.wav"} → {"text":"..."}`）。
保留中文精度，消除重复冷启动。P7 处理。

### 17.3 opus 库跨平台（需实测）
`libs/opus.dll` 是 Windows 二进制（SILK-capable，从 py-xiaozhi 拷贝）。
Pi 上需 SILK-capable 的 `libopus.so`——标准 Linux 发行版的 libopus 通常含 SILK 模式，
但需实测；若不行需自编译带有 SILK 的 libopus。P7 处理。

### 17.4 桥 `server.ota_host` 默认 127.0.0.1（必须改）
OTA 响应返回的 `websocket.url` 用 `ota_host` 推导，若留 127.0.0.1 则设备拿到指向
127.0.0.1 的 WS URL（在自己上连不到桥）。
**修法**：`config.yaml` 的 `server.ota_host` 改成 Pi 的 LAN IP。P9 处理。

### 17.5 config.yaml 含真实 API key（安全卫生）
`config.yaml` 已 commit 真实 `llm.api_key`（虽然 .gitignore 排除了）。
**修法**：仅用 `config.yaml.example` 占位，真实 key 走 `.env`。P9 处理。

### 17.6 桥无连接级超时看门狗
`timeout_seconds` 计算了但无 task 实际 enforce 空闲断连。
低优先级，P10 视情况补。

### 17.7 端点检测在设备侧
桥不做 VAD；ESP32 固件做端点检测后发 `listen stop`。`models/snakers4_silero-vad/`
在桥里是下载了但未使用的死文件。可忽略。

---

_文档最后更新：复用 xiaozhi 两份资产后_