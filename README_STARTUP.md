# 启动与问题排查指南

## 系统架构

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   前端      │────▶│  Flask 后端   │────▶│  Hermes LLM │
│  (Vue/Admin)│     │  (port 5000) │     │  (本地 8642) │
└─────────────┘     └──────┬───────┘     └─────────────┘
                          │
                    ┌─────▼──────┐     ┌──────────────┐
                    │  小智 Bridge │────▶│  小智设备    │
                    │  (桥接服务)  │     │  (Pi/硬件)   │
                    └────────────┘     └──────────────┘
```

## 快速启动

### 1. 后端（开发机）

```bash
cd backend
cp ../.env.example .env       # 填入真实密钥
python3 app.py
# 输出: 数据库初始化完成，已插入示例数据
#       * Running on http://127.0.0.1:5000
```

### 2. 小智 Bridge（开发机调试用）

```bash
cd xiaozhi-hermes-bridge/xiaozhi-hermes-bridge
cp ../../../.env.example .env   # 填入 INTERNAL_KEY 与后端一致
python3 app.py
```

### 3. 前端（开发机）

```bash
cd frontend
npm install
npm run dev
```

### 4. 真实树莓派部署

```bash
# 复制到 Pi
scp -r deploy pi@raspberry:~/

# 在 Pi 上
cd deploy
chmod +x *.sh *.service
./install.sh        # 按提示配置 .env
sudo systemctl enable xiaozhi-bridge.service toys-shop.service
sudo systemctl start xiaozhi-bridge.service toys-shop.service
```

## 环境变量 (.env)

```bash
# 后端 / Bridge 共享
INTERNAL_KEY=your-internal-api-key
PARENT_TOKEN=your-parent-dashboard-token
XIAOZHI_DEVICE_ID=xiaozhi-cube-001

# Bridge 专用
HERMES_URL=http://127.0.0.1:8642
HERMES_API_KEY=your-hermes-key

# TTS/STT（可选，无设备时 bridge 会跳过）
FUNASR_VENV_PYTHON=/path/to/venv/bin/python
EDGE_TTS_VOICE=zh-CN-XiaoxiaoNeural
```

## 测试

```bash
# 完整测试套件（推荐，先确保无其他服务占用端口）
cd toys_shop
python3 -m pytest tests/ -q

# 带并行加速（需安装 pytest-xdist）
python3 -m pytest tests/ -q -n 4

# 只跑 API 测试（快速验证后端）
python3 -m pytest tests/test_api_*.py tests/test_habits.py -q

# E2E 测试（需要 Hermes LLM 正在运行）
python3 -m pytest tests/test_e2e_text_flow.py -q
```

---

## 常见问题

### 1. `ModuleNotFoundError: No module named 'init_db'`

**原因：** 从非 backend 目录运行 Python。

**解决：**
```bash
cd backend
python3 app.py
```

### 2. `Port 5000 is already in use`

**原因：** 端口被占用。

**解决：**
```bash
# 查找占用进程
lsof -i :5000

# 杀掉或换端口
# 修改 backend/app.py 中的 port
```

### 3. Bridge 连接不上 Hermes (`Connection refused 127.0.0.1:8642`)

**原因：** Hermes LLM 服务未启动。

**解决：**
```bash
# 确认 Hermes 正在运行
curl -H "Authorization: Bearer your-hermes-key" http://127.0.0.1:8642/models

# 如果没运行，启动 Hermes Agent
# （参考 Hermes 官方文档）
```

### 4. Bridge 报 `OSError: invalid ELF header` (opus.dll)

**现象：** Linux 上 bridge 启动时警告 `invalid ELF header`。

**原因：** `opus.dll` 是 Windows DLL，不能在 Linux 上运行。

**解决：** 这是已知警告，不影响功能。Bridge 已内置 stub 绕过。如需 SILK 语音功能，在树莓派上运行（使用系统 opus 库）。

### 5. TTS/STT 设备不存在

**现象：** Bridge 日志警告 `No asr_device found` 或 `No tts_device found`。

**原因：** 未配置语音设备。

**解决：** 在 `.env` 中配置 `FUNASR_VENV_PYTHON` 和 `EDGE_TTS_VOICE`。无设备时系统以纯文字模式运行，不影响星星奖励等核心功能。

### 6. pytest 并行测试 (`-n 4`) 报错 `AttributeError: module 'core'`

**原因：** pytest-xdist 的 worker 进程间共享文件系统，`live_app` fixture 加载的 bridge stub 模块与 backend 模块冲突。

**解决：** 使用 `-n 2` 或不用 `-n` 参数：
```bash
python3 -m pytest tests/ -q          # 顺序运行，全部通过
python3 -m pytest tests/ -q -n 2      # 2 并行，也较稳定
```

### 7. AI 语音发星没有生效

**排查步骤：**

```bash
# 1. 确认开关已开启
curl -H "X-Parent-Token: your-token" http://127.0.0.1:5000/api/parent/settings
# 应返回 {"ai_award_enabled": true, ...}

# 2. 确认 session 已创建
curl -H "X-Internal-Key: your-key" http://127.0.0.1:5000/api/internal/ai-session/1
# 应返回 session 状态

# 3. 查看 bridge 日志是否有 award_stars 动作
# Bridge 日志中应有类似: [action] award_stars child_id=1 stars=1

# 4. 确认数据库中星星已增加
sqlite3 toys_shop.db "SELECT total_stars FROM children WHERE id=1;"
```

### 8. 数据库初始化失败 (`CREATE TABLE IF NOT EXISTS`)

**原因：** 旧版本数据库缺少 `settings` 表。

**解决：**
```bash
# 删除旧数据库，重新初始化
rm toys_shop.db
cd backend
python3 app.py   # 会重新 init_db
```

### 9. Cooldown 没过就收到 AI 回复

**原因：** `datetime.utcnow()` 和 `datetime.now()` 时区不一致导致超时判断错误。

**解决：** 确保使用最新代码。后端已统一用 `datetime.utcnow()` 比较 UTC 时间戳。

### 10. 前端 Admin 看不到 AI 设置 Tab

**原因：** 前端未重新编译或 API 不可达。

**解决：**
```bash
cd frontend
npm run build
# 或 npm run dev 实时预览
```

---

## 端口参考

| 服务 | 端口 | 说明 |
|------|------|------|
| Flask 后端 | 5000 | 主 API |
| Hermes LLM | 8642 | 本地 LLM 服务 |
| Bridge WebSocket | 8000 | 小智设备连接 |
| 前端 Dev | 5173 | Vite 开发服务器 |

---

## 日志位置（Pi 部署）

```bash
# Bridge 日志（systemd）
journalctl -u xiaozhi-bridge.service -f

# 后端日志
journalctl -u toys-shop.service -f

# 浏览器 Chromium 日志（如使用 kiosk 模式）
/home/pi/.config/chromium/chromium.log
```
