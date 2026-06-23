# 树莓派部署指南

## 一、准备

### 1.1 硬件 & 系统

- 树莓派 4（2GB+），Raspbian Bookworm 64-bit
- 电视 + HDMI 线
- ESP32 整机（小智 Cube），已 patch OTA IP

### 1.2 网络拓扑

```
[ESP32] ──── WiFi ────→ [Pi :8080 ws] [Pi :8081 OTA] [Pi :5000 Flask] ──→ [TV]
                              │
                              └──→ [FunASR 子进程] ──→ STT 文本
                              │
                              └──→ [Hermes Agent]  ──→  LLM 回复
                              │
                              └──→ [Edge TTS]      ──→  音频流 → ESP32
                              │
                              └──→ [Flask :5000]   ──→  工具调用 + SSE
```

Pi 的 LAN IP 例：`192.168.31.178`（按实际改）。

## 二、Pi 上手动部署

### 2.1 安装系统依赖

```bash
sudo apt update && sudo apt install -y python3 python3-pip python3-venv \
    ffmpeg libopus0 libopus-dev opus-tools \
    chromium-browser unclutter
```

### 2.2 创建用户与目录

```bash
sudo useradd -m -s /bin/bash pi  # 如系统无 pi 用户
sudo mkdir -p /home/pi/toys_shop
sudo chown -R pi:pi /home/pi/toys_shop
```

### 2.3 拷贝项目

```bash
# 在开发机打包
cd /path/to/toys_shop
rsync -av --exclude='.git' --exclude='node_modules' --exclude='__pycache__' \
    --exclude='*.pyc' --exclude='.venv' --exclude='tmp' \
    ./ pi@192.168.31.178:/home/pi/toys_shop/
```

### 2.4 配置环境变量

```bash
cd /home/pi/toys_shop
cp .env.example .env
nano .env   # 改 INTERNAL_KEY / PARENT_TOKEN / XIAOZHI_DEVICE_ID / FUNASR_VENV_PYTHON
```

### 2.5 装 venv + 后端依赖

```bash
cd /home/pi/toys_shop/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 init_db.py
deactivate
```

### 2.6 构建前端

```bash
cd /home/pi/toys_shop/frontend
npm install
npm run build
```

### 2.7 装桥 venv（隔离 numpy）

```bash
cd /home/pi/toys_shop/xiaozhi-hermes-bridge/xiaozhi-hermes-bridge
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install funasr  # FunASR SenseVoiceSmall
deactivate
```

### 2.8 改 config.yaml 关键值

```bash
nano config.yaml
```

```yaml
server:
  ota_host: 192.168.31.178   # ← 改 Pi LAN IP（默认 127.0.0.1 不行）
asr:
  funasr_local:
    venv_python: /home/pi/toys_shop/xiaozhi-hermes-bridge/xiaozhi-hermes-bridge/.venv/bin/python3
llm:
  api_url: http://127.0.0.1:8642/v1   # Hermes Agent 本机
habits_server:
  url: http://127.0.0.1:5000
  device_id: xiaozhi-cube-default
```

### 2.9 启动 Hermes Agent

```bash
mkdir -p ~/.hermes/hermes-agent
echo 'API_SERVER_ENABLED=true' > ~/.hermes/hermes-agent/.env
python3 -m venv ~/.hermes/hermes-agent/venv
~/.hermes/hermes-agent/venv/bin/pip install --no-input hermes-cli
~/.hermes/hermes-agent/venv/bin/hermes gateway run --replace &
sleep 8
ss -tlnp | grep 8642
grep API_SERVER_KEY ~/.hermes/hermes-agent/.env
# 把 KEY 填到 config.yaml: llm.api_key
```

### 2.10 启动三个服务

```bash
# 后端
cd /home/pi/toys_shop && nohup python3 backend/app.py > /tmp/flask.log 2>&1 &

# 桥
cd /home/pi/toys_shop/xiaozhi-hermes-bridge/xiaozhi-hermes-bridge
nohup ./.venv/bin/python app.py > /tmp/bridge.log 2>&1 &

# Chromium kiosk（要等 Flask 起好）
sleep 3
DISPLAY=:0 chromium-browser --kiosk --noerrdialogs --disable-translate \
  --disable-infobars --no-first-run http://localhost:5000 &
```

### 2.11 验证

- 浏览器开 `http://192.168.31.178:5000` → 应看到 TV UI（自动切到 data-mode="tv"）
- `/admin` 登录：admin / admin123 → 应看到家长中心
- 终端：`curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:5000/api/child/today` → 200
- 终端：`tail -f /tmp/bridge.log` → 等 ESP32 连上来

## 三、systemd 长期运行

```bash
sudo cp /home/pi/toys_shop/deploy/systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now xiaozhi-bridge toys-shop chromium-kiosk

# 看状态
sudo systemctl status xiaozhi-bridge toys-shop chromium-kiosk
sudo journalctl -u xiaozhi-bridge -f
```

## 四、ESP32 配网

上电 → 屏幕显示 `AP: xiaozhi-cube-XXXX` → 手机连该 WiFi（密码 12345678）→ 浏览器开 `192.168.4.1` → 填家庭 WiFi + 桥 OTA URL（`http://192.168.31.178:8081/xiaozhi/ota/`）→ 保存 → 设备重启 → 应能连上。

## 五、常见问题

### 5.1 ESP32 OTA 连不上
- 查 `server.ota_host` 是不是 Pi LAN IP，不是 127.0.0.1
- 查 8081 端口：`sudo ss -tlnp | grep 8081`
- 查 ESP32 固件 patch 后的 IP 是否与 Pi 一致

### 5.2 ASR 一直识别不到
- 查 FunASR 子进程：`ps aux | grep funasr`（若用旧版每调用 spawn 一次则不会驻留）
- 查 venv_python 配置是否对：`cat config.yaml | grep venv_python`
- 首次启动模型加载约 5-10s，看日志等 `model loaded`

### 5.3 LLM 没回复
- 查 Hermes Agent：`ss -tlnp | grep 8642`
- 查 API key 是否对：`curl -H "Authorization: Bearer $KEY" http://127.0.0.1:8642/v1/models`
- 桥日志看 HTTP 状态码

### 5.4 TTS 静音
- 查 ffmpeg：`which ffmpeg`
- 查 libopus SILK：跑 `python3 deploy/check_opus_silk.py`

### 5.5 电视没显示
- 查 Flask 是否真起：`curl http://127.0.0.1:5000/`
- 查 Chromium：`ps aux | grep chromium` + 日志
- 远程调试：开 `http://<Pi IP>:5000` 从桌面浏览器看

## 六、安全检查

- [ ] 改 `.env` 中 `INTERNAL_KEY` / `PARENT_TOKEN`（不要保留默认值）
- [ ] Flask 关 debug：`app.run(debug=False)`（已默认）
- [ ] Herme Agent 监听 0.0.0.0 时配防火墙只允许 LAN 网段
- [ ] 家长入口：电视上默认隐藏，从 LAN 桌面访问 `/admin`
- [ ] 定期 `pip install --upgrade` 修漏洞

## 七、性能

- Pi 4 FunASR 首字延迟：~300-500ms（常驻子进程模式）
- Hermes 一次回复：~1-2s（取决于 prompt 长度）
- TTS 合成（一句 ~10字）：~500ms
- 端到端语音对话延迟：~2-3s
- Chromium 静态资源大小：~200KB JS（gzip），首屏 <1s
