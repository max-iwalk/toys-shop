#!/bin/bash
# 玩具习惯养成系统 - 单进程部署启动脚本（Flask 托管前端 + API）
# 适用于树莓派 / Linux。生产用，无 Vite dev server。

set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "=== 玩具习惯养成系统启动 ==="

# 1. 构建前端（如 dist 不存在或源码更新过）
if [ ! -d frontend/dist ] || [ frontend/src -nt frontend/dist ]; then
  echo "1. 构建前端..."
  (cd frontend && npm install --silent && npm run build)
else
  echo "1. 前端已构建，跳过"
fi

# 2. 安装后端依赖
echo "2. 安装后端依赖..."
(cd backend && pip3 install -r requirements.txt -q)

# 3. 初始化数据库（幂等）
echo "3. 初始化数据库..."
(cd backend && python3 init_db.py)

# 4. 启动 Flask（同进程托管 SPA + API）
echo "4. 启动 Flask..."
export FLASK_PORT=${FLASK_PORT:-5000}
exec python3 backend/app.py