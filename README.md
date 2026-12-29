# 星宇统一门户（SSO Portal）

一次登录，免登进入 NC / CRM / SRM 等业务系统的内网门户。

- **统一入口**：一个门户账号，卡片式展示所有业务系统
- **真实免登**：NC 走官方 `ssoRegServlet` 免登（零客开），其余系统按 token 跳转 / 账密代填自动接入
- **可插拔适配器**：新接一个系统只改配置；特殊协议才需要写一个适配器类
- **完整工程化**：FastAPI + PostgreSQL + Redis + Vue3 + Nginx + Docker Compose，一条命令部署

---

## 架构

```
浏览器
  │  ① 登录门户（唯一一次输密码，JWT 写在 HttpOnly Cookie）
  ▼
Nginx :80 ── 静态托管 Vue3 前端
  │  /api 反向代理
  ▼
FastAPI :8080
  ├── 认证：JWT 签发 + Redis 会话（支持退出/踢人）
  ├── 适配器层
  │     ├── nc_sso        → ssoRegServlet 换 ssoKey → loginnc.jsp（官方免登）
  │     ├── token_redirect → 带 token 的免登 URL
  │     └── form_forward   → 加密保存账密，自动提交登录表单
  ├── APScheduler：定时聚合各系统待办（二期）
  ▼
PostgreSQL（用户/绑定/待办/审计） + Redis（会话）
  │
  ▼
NC / CRM / SRM 服务器（内网直连）
```

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | Vue3 + Vite + TypeScript + Element Plus + Pinia |
| 后端 | FastAPI + SQLAlchemy 2.0 + APScheduler |
| 数据库 | PostgreSQL 16 |
| 缓存/会话 | Redis 7 |
| 部署 | Docker Compose + Nginx |

## 快速开始

### 方式一：Docker Compose（推荐，生产用）

```bash
cd deploy
cp .env.example .env          # Windows: copy .env.example .env
# 编辑 .env：填 POSTGRES_PASSWORD / JWT_SECRET / FERNET_KEY / ADMIN_PASSWORD
docker compose up -d --build
# 浏览器打开 http://<服务器IP>/
```

### 方式二：本地开发（前后端分离热更新）

```bash
# 1) 数据库与缓存（本机已装 Docker 的话）
docker run -d --name pg -p 5432:5432 -e POSTGRES_PASSWORD=portal -e POSTGRES_USER=portal -e POSTGRES_DB=portal postgres:16-alpine
docker run -d --name rd -p 6379:6379 redis:7-alpine

# 2) 后端
cd backend
python -m venv .venv && .venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                              # 按需修改
uvicorn app.main:app --reload --port 8080
# 接口文档 http://127.0.0.1:8080/docs

# 3) 前端
cd frontend
npm install
npm run dev
# 打开 http://localhost:5173
```

初始管理员来自 `ADMIN_USERNAME / ADMIN_PASSWORD`（默认 `admin / admin123`），**首次登录后必须改密**。

## 目录结构

```
sso-portal/
├── backend/
│   ├── app/
│   │   ├── core/            配置、数据库、安全(JWT/密码/加密)、Redis
│   │   ├── models/          SQLAlchemy 模型（用户/绑定/待办/审计）
│   │   ├── schemas/         Pydantic 出入参
│   │   ├── api/             路由层（认证/系统免登/待办/用户管理）
│   │   ├── services/        业务层（适配器、待办同步、定时任务、审计）
│   │   └── main.py          应用入口
│   ├── config/systems.yaml  ★ 系统接入清单（部署时外挂，改完重启即可）
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/{api,views,components,router,stores,styles}
│   ├── nginx.conf           静态托管 + /api 反代
│   └── Dockerfile           多阶段构建
├── deploy/
│   ├── docker-compose.yml   四个容器：frontend/backend/db/cache
│   └── .env.example
└── docs/
    ├── 01-技术方案.md
    ├── 02-系统接入指南.md
    └── 03-部署运维手册.md
```

## 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/login` | 登录，写入 HttpOnly Cookie |
| POST | `/api/logout` | 退出并销毁 Redis 会话 |
| GET | `/api/me` | 当前用户信息 |
| POST | `/api/change-password` | 修改密码 |
| GET | `/api/systems` | 门户系统卡片列表 |
| POST | `/api/bindings` | 绑定某系统的账号密码 |
| DELETE | `/api/bindings/{id}` | 解除绑定 |
| GET | `/api/sso/{id}/launch` | **免登跳转**（302 或自动提交页面） |
| GET | `/api/todos` | 我的待办（二期有数据） |
| POST | `/api/todos/sync` | 手动触发待办同步 |
| GET/POST/PATCH | `/api/users` | 用户管理（仅管理员） |
| GET | `/api/health` | 健康检查 |

## 分期路线

| 期 | 内容 | 状态 |
|---|---|---|
| 一期 | 门户 + 登录 + 免登跳转（NC 已跑通链路） | ✅ 本仓库已实现 |
| 二期 | 待办聚合：适配器 `fetch_todos()` + 定时入库 + Vue3 待办工作台 | 表结构与接口已预留 |
| 三期 | 门户内嵌 AI 助手：云端 LLM + function calling 调度查待办/跳系统 | 🟡 基础版已实现（未配 Key 时降级为本地规则应答） |

## 文档

- [技术方案](docs/01-技术方案.md)
- [系统接入指南（NC/CRM/SRM）](docs/02-系统接入指南.md)
- [部署运维手册](docs/03-部署运维手册.md)
