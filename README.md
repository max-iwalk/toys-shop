# 玩具习惯养成 + AI 语音导学系统

面向儿童的**习惯养成激励系统**，运行于树莓派连接电视的展示环境，并接入 **AI 语音对话**（小智 ESP32 整机 + Hermes LLM）。

## 系统架构

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   前端      │────▶│  Flask 后端   │────▶│  Hermes LLM │
│  (Vue/TV)  │     │  (port 5000) │     │  (本地 8642) │
└─────────────┘     └──────┬───────┘     └─────────────┘
                          │
                    ┌─────▼──────┐     ┌──────────────┐
                    │  小智 Bridge │────▶│  小智设备    │
                    │  (桥接服务)  │     │  (Pi/ESP32)  │
                    └────────────┘     └──────────────┘
```

## 快速启动

### 1. 后端

```bash
cd backend
pip3 install -r requirements.txt
cp ../.env.example .env   # 填入 INTERNAL_KEY 等
python3 app.py
# 输出: 数据库初始化完成，已插入示例数据
#       * Running on http://0.0.0.0:5000
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev
# 访问 http://localhost:5173
```

### 3. 小智 Bridge（可选，语音功能）

```bash
cd xiaozhi-hermes-bridge/xiaozhi-hermes-bridge
cp ../../../.env.example .env
python3 app.py
```

## 环境变量 (.env)

```bash
INTERNAL_KEY=your-internal-api-key
PARENT_TOKEN=your-parent-dashboard-token
XIAOZHI_DEVICE_ID=xiaozhi-cube-001
HERMES_URL=http://127.0.0.1:8642
HERMES_API_KEY=your-hermes-key
```

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Vue Router + Pinia |
| 后端 | Python Flask + flask-cors + sqlite3 |
| AI 语音 | xiaozhi-hermes-bridge + Hermes LLM |
| 硬件 | 星之立方 ESP32-S3 + 树莓派 4 |

## 主要页面

| 路径 | 页面 |
|------|------|
| `/` | 孩子端主界面（任务打卡、星星余额、连胜、宝箱） |
| `/toys` | 玩具库（按年级/难度筛选） |
| `/toy/:id` | 玩具详情 |
| `/admin` | 家长管理后台 |

## 测试

```bash
python3 -m pytest tests/ -q          # 完整测试套件
python3 -m pytest tests/ -q -n 4    # 并行加速
```

## 部署（树莓派）

详见 [README_STARTUP.md](README_STARTUP.md)
