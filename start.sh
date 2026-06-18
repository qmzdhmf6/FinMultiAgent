#!/usr/bin/env bash
# FinMultiAgent 启动脚本 (Git Bash / Linux / macOS)

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

cleanup() {
    echo -e "\n${YELLOW}[STOP] 正在关闭服务...${NC}"
    [ -n "$BACKEND_PID" ] && kill "$BACKEND_PID" 2>/dev/null
    [ -n "$FRONTEND_PID" ] && kill "$FRONTEND_PID" 2>/dev/null
    echo -e "${GREEN}[OK] 服务已关闭${NC}"
    exit 0
}
trap cleanup SIGINT SIGTERM

echo ""
echo -e "${CYAN}============================================${NC}"
echo -e "${CYAN}  FinMultiAgent - 金融研报多智能体系统${NC}"
echo -e "${CYAN}============================================${NC}"
echo ""

# 检查依赖
command -v python >/dev/null 2>&1 || { echo -e "${RED}[ERROR] 未找到 Python${NC}"; exit 1; }
command -v node >/dev/null 2>&1 || { echo -e "${RED}[ERROR] 未找到 Node.js${NC}"; exit 1; }

# 后端
echo -e "${GREEN}[1/3] 启动后端...${NC}"
cd "$BACKEND_DIR"
poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo -e "  后端 PID: $BACKEND_PID"

# 等待后端就绪
echo -e "${YELLOW}[INFO] 等待后端就绪...${NC}"
for i in $(seq 1 15); do
    if curl -s http://localhost:8000/health >/dev/null 2>&1; then
        echo -e "${GREEN}  后端就绪!${NC}"
        break
    fi
    sleep 1
done

# 前端
echo -e "${GREEN}[2/3] 启动前端...${NC}"
cd "$FRONTEND_DIR"
pnpm dev &
FRONTEND_PID=$!
echo -e "  前端 PID: $FRONTEND_PID"

# 等待前端就绪
echo -e "${YELLOW}[INFO] 等待前端就绪...${NC}"
for i in $(seq 1 15); do
    if curl -s http://localhost:5173/ >/dev/null 2>&1; then
        echo -e "${GREEN}  前端就绪!${NC}"
        break
    fi
    sleep 1
done

echo ""
echo -e "${CYAN}============================================${NC}"
echo -e "${GREEN}  启动完成！${NC}"
echo -e "  前端:    ${CYAN}http://localhost:5173${NC}"
echo -e "  后端:    ${CYAN}http://localhost:8000${NC}"
echo -e "  API文档: ${CYAN}http://localhost:8000/docs${NC}"
echo -e "${CYAN}============================================${NC}"
echo ""
echo -e "${YELLOW}按 Ctrl+C 关闭所有服务${NC}"

# 等待子进程
wait
