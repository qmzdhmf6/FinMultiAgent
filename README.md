# 📊 FinMultiAgent — 金融研报多智能体协作系统

> AI-powered financial research with multi-agent debate — 为简历而生的LLM应用开发项目

## 🎯 项目亮点

- **4个AI分析师智能体**：价值投资者、成长股猎手、技术分析师、宏观经济学家
- **交叉辩论机制**：分析师互相质疑与回应，发现分歧和共识
- **RAG增强**：实时检索最新财报、新闻、行情数据
- **混合模型架构**：百炼Qwen-Max(主力) + 本地Ollama(辅助) + 可选Claude(增强)
- **流式实时交互**：WebSocket推送辩论全过程
- **现代技术栈**：FastAPI + Vue 3 + LangGraph + ChromaDB + Docker

## 🏗️ 技术架构

```
Vue 3 Frontend ←→ FastAPI Backend ←→ Multi-Agent Orchestration
                        ↓                    ↓
                   REST + WebSocket      LangGraph Flow
                        ↓                    ↓
              ┌──────────────┐    ┌──────────────────┐
              │  Model Router│    │  RAG Pipeline     │
              │  ├ DeepSeek  │    │  ├ sklearn向量库  │
              │  ├ Ollama 7B │    │  ├ 混合检索        │
              │  └ 自动切换   │    │  └ 文档解析        │
              └──────────────┘    └──────────────────┘
```

## 📁 项目结构

```
fin-multi-agent/
├── backend/                    # Python FastAPI 后端
│   ├── app/
│   │   ├── agents/            # 5个AI智能体
│   │   ├── orchestration/     # LangGraph辩论流程编排
│   │   ├── rag/               # 向量检索增强生成
│   │   ├── models/            # 多模型路由
│   │   ├── data/              # 金融数据采集
│   │   ├── api/               # REST + WebSocket
│   │   └── core/              # 配置/数据库/Redis
│   └── pyproject.toml
├── frontend/                   # Vue 3 + TypeScript 前端
│   ├── src/
│   │   ├── components/        # 5个核心组件
│   │   ├── views/             # 3个页面
│   │   ├── composables/       # 组合式API
│   │   └── stores/            # Pinia状态管理
│   └── package.json
├── docker-compose.yml          # 一键部署
└── README.md
```

## 🚀 快速启动

### 前置条件
- Python 3.11+
- Node.js 18+
- **二选一**：DeepSeek API key ([免费注册](https://platform.deepseek.com)) **或** 本地 Ollama (需要 8GB+ 显存)

### 0. 选择运行模式

系统自动检测：设置了 `DEEPSEEK_API_KEY` 就用云端，否则用本地 Ollama。

**方案A：云端模式 (推荐，效果最好)**
```bash
# 在 backend/.env 中设置
DEEPSEEK_API_KEY=sk-your_key_here
```
DeepSeek 便宜（约 ¥1/百万token），注册即送额度。

**方案B：本地模式 (无需API key，需要4060+显卡)**
```bash
# 安装 Ollama
# Windows/Mac: https://ollama.com 下载安装
# Linux: curl -fsSL https://ollama.com/install.sh | sh

# 拉取模型
ollama pull qwen2.5:7b
ollama pull nomic-embed-text

# backend/.env 中留空 API key 即可自动切换
DEEPSEEK_API_KEY=
```
本地模式用 Qwen2.5-7B，效果略逊于 DeepSeek 但完全可用。

### 1. 启动后端

```bash
cd backend
cp .env.example .env   # 编辑 .env 填入配置
pip install poetry
poetry install
uvicorn app.main:app --reload --port 8000
```
cd backend

# 安装依赖
pip install poetry
poetry install

# 配置环境变量 (已预配置百炼API Key)
cp .env.example .env

# 启动FastAPI
uvicorn app.main:app --reload --port 8000
```

访问 http://localhost:8000/docs 查看API文档

### 2. 启动前端

```bash
cd frontend

# 安装依赖
pnpm install

# 启动开发服务器
pnpm dev
```

访问 http://localhost:5173

### 3. (可选) 启动本地Ollama模型

```bash
# 安装Ollama后
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

### 4. Docker一键部署

```bash
docker-compose up -d
```

## 📡 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/research` | 创建研报任务 |
| GET | `/api/v1/research/{id}` | 查询任务状态 |
| GET | `/api/v1/research/{id}/report` | 获取最终研报 |
| WS | `/ws/research/{id}` | 实时流式推送 |

## 🔧 配置说明

配置通过 `backend/.env` 管理（复制 `.env.example` 修改），或在界面右上角 ⚙ 设置。

## 🎓 面试可讲的技术点

1. **多Agent协作架构** — 为什么单一模型有认知偏见，多角色如何碰撞出更可靠的结论
2. **混合模型路由** — 本地7B vs 云端API的成本/延迟/质量权衡
3. **RAG落地实践** — 分块策略、混合检索(BM25+向量)、Rerank
4. **流式架构** — WebSocket逐Token推送，打字机效果的用户体验设计
5. **工程化** — Docker部署、异步架构、错误处理、LangGraph状态管理

## 📝 技术栈汇总

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3, TypeScript, Pinia, ECharts, Element Plus |
| 后端 | FastAPI, LangGraph, Pydantic, SQLAlchemy |
| AI/ML | DeepSeek/OpenAI API, Ollama, sklearn, BM25 |
| 数据 | akshare, PyMuPDF, aiohttp, BeautifulSoup |
| 基础设施 | Docker, PostgreSQL, Redis, Nginx |

## 🔒 安全声明

- **API Key 不入库**：`.env` 已加入 `.gitignore`，所有 Key 通过环境变量或界面设置
- **本地优先**：无 API Key 时自动切换本地 Ollama，数据不出本机
- **不收集数据**：本系统不向任何第三方发送用户数据，不包含遥测/统计代码
- **代理支持**：内置代理配置，不强制要求网络环境

## ⚠️ 免责声明

本项目仅供**学习、研究和简历展示**使用。系统生成的研报由 AI 模型自动产出，**不构成任何投资建议**，不对其准确性、完整性做任何保证。使用者基于研报做出的任何投资决策，**风险自担**。投资有风险，入市需谨慎。
