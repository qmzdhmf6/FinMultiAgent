@echo off
chcp 65001 >nul
title FinMultiAgent - 金融研报多智能体系统

echo.
echo ============================================
echo   FinMultiAgent - 金融研报多智能体系统
echo ============================================
echo.

:: 检查 Python
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] 未找到 Python，请先安装 Python 3.11+
    pause
    exit /b 1
)

:: 检查 Node
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] 未找到 Node.js，请先安装 Node.js 18+
    pause
    exit /b 1
)

echo [1/3] 检查后端依赖...
cd /d "%~dp0backend"
if not exist ".venv" (
    if not exist "poetry.lock" (
        echo [WARN] 未找到 Poetry 锁文件，尝试 pip 安装...
        pip install fastapi uvicorn pydantic pydantic-settings sqlalchemy aiosqlite httpx aiohttp dashscope python-multipart websockets beautifulsoup4 lxml jieba rank-bm25 tiktoken scikit-learn akshare pymupdf ollama langgraph langchain langchain-community redis celery alembic 2>nul
    )
)

echo [2/3] 检查前端依赖...
cd /d "%~dp0frontend"
if not exist "node_modules" (
    echo [INFO] 安装前端依赖...
    call pnpm install
)

echo [3/3] 启动服务...

:: 启动后端 (新窗口)
cd /d "%~dp0backend"
start "FinMultiAgent-Backend" cmd /c "poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload 2>&1 ^& echo. ^& echo Backend running at http://localhost:8000 ^& echo API Docs at http://localhost:8000/docs ^& pause"

:: 等待后端启动
echo [INFO] 等待后端启动...
timeout /t 5 /nobreak >nul

:: 启动前端 (新窗口)
cd /d "%~dp0frontend"
start "FinMultiAgent-Frontend" cmd /c "pnpm dev 2>&1"

:: 等待前端启动
echo [INFO] 等待前端启动...
timeout /t 5 /nobreak >nul

:: 打开浏览器
start http://localhost:5173

echo.
echo ============================================
echo   启动完成！
echo   前端: http://localhost:5173
echo   后端: http://localhost:8000
echo   API文档: http://localhost:8000/docs
echo ============================================
echo.
echo 按任意键关闭此窗口 (不会关闭后端和前端)
pause >nul
