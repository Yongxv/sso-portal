# 企业统一门户 · SSO Portal

企业内网「多系统统一入口 + 待办聚合 + AI 助手」。一次登录门户，卡片直达各业务系统；客户端类系统（NC、Teamcenter）给出连接信息卡；内置 AI 助手可查待办、一句话打开系统。

技术栈：**FastAPI + SQLAlchemy + PostgreSQL + Redis + APScheduler｜Vue3 + Vite + TypeScript + Element Plus + Pinia｜Nginx + Docker Compose**

> 本项目是内网工具的通用实现，配置里的系统地址均为占位示例，替换成你所在企业的地址即可使用。

---

## 界面

门户卡片墙：一个入口看全部系统，客户端系统单独标注「客户端」，点开是连接信息卡。

![门户卡片墙](docs/images/portal.png)

AI 助手：右下角悬浮窗，默认收起为胶囊，点开可查待办、列系统、直接打开某个系统。

![AI 助手](docs/images/agent.png)

## 功能一览

| 模块 | 能力 |
|---|---|
| 统一入口 | 卡片墙展示全部业务系统，点卡片新标签页直达；一行配置接入新系统 |
| 单点登录 | 门户账号 + JWT（HttpOnly Cookie）+ Redis 会话白名单，可即时踢下线 |
| 系统接入 | 适配器插件化：官方免登 / token 跳转 / 表单代填 / 直链 / 客户端说明卡 / 账密速填 |
| 客户端系统 | NC（Uclient）、TC（Teamcenter）等客户端软件生成「连接信息卡」：服务器地址、安装包路径、一键复制 |
| 待办聚合 | todos 表 + 定时任务轮询各系统未完成事项，门户与 AI 助手共用同一份数据 |
| AI 助手 | 右下角悬浮窗（默认收起），三个受控工具：查我的待办 / 列系统清单 / 打开指定系统，最多 4 轮工具调用 |
| 用户与权限 | 管理员建号、改角色；普通用户只看自己相关的系统与待办 |
| 审计 | 打开系统、绑定账号、读取凭据全量落审计，可追溯 |
| 部署 | Docker Compose 四容器（PostgreSQL / Redis / 后端 / 前端 Nginx），一条命令起服务 |

## 架构

```
浏览器
  │ ① 登录门户（唯一一次输账号密码，JWT 写在 HttpOnly Cookie）
  ▼
Nginx :80 ── 托管 Vue3 前端静态资源
  │ /api 反向代理
  ▼
FastAPI :8080
  ├── 认证：JWT 签发 + Redis 会话白名单（退出 / 踢人 / 多端控制）
  ├── 适配器层（systems.yaml 配置驱动）
  │     ├── nc_sso        → ssoRegServlet 换 ssoKey → loginnc.jsp（用友 NC 官方免登）
  │     ├── token_redirect → 带 token 的免登 URL
  │     ├── form_forward   → 加密保存账密，服务端自动提交登录表单
  │     ├── direct_link    → 直接跳转系统首页
  │     ├── client_app     → 客户端系统连接信息卡
  │     └── manual_fill    → 账密速填（托管账密 + 一键复制，适配 SPA / 验证码场景）
  ├── AI 助手：/api/chat，接 OpenAI 兼容接口 + 受控工具循环
  ├── APScheduler：定时聚合各系统待办
  ▼
PostgreSQL（用户 / 绑定 / 待办 / 审计） + Redis（会话）
```

## 目录结构

```
sso-portal/
├── backend/
│   ├── app/
│   │   ├── api/            # 接口：login / systems / bindings / todos / users / chat
│   │   ├── core/           # 配置、数据库、安全（JWT / 加密 / 密码哈希）
│   │   ├── models/         # SQLAlchemy 模型：用户、绑定、待办、审计
│   │   ├── schemas/        # Pydantic 出入参
│   │   ├── services/       # 业务：绑定、审计、待办同步、调度
│   │   │   └── adapters/   # 六种系统接入适配器
│   │   └── ai/             # AI 助手：工具定义、模型调用、Agent 循环
│   ├── config/
│   │   └── systems.yaml    # 系统接入清单（外挂挂载，改完重启即生效）
│   ├── tests/              # 安全模块单元测试
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── views/          # Login / Portal
│   │   ├── components/     # SystemCard / AgentPanel / BindDialog / AccountDialog ...
│   │   ├── stores/         # Pinia（认证状态）
│   │   └── api/            # axios 客户端
│   ├── nginx.conf
│   └── Dockerfile
├── deploy/
│   ├── docker-compose.yml
│   └── .env.example
└── docs/
    ├── 01-技术方案.md
    ├── 02-系统接入指南.md
    └── 03-部署运维手册.md
```

## 本地快速开始

前置：Python 3.11+、Node.js 18+。（本地演示可以不装 PostgreSQL / Redis，用 SQLite + 内存会话）

**后端**

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

# 本地演示用的环境变量
# Windows PowerShell
$env:DATABASE_URL="sqlite:///./dev.db"; $env:SESSION_BACKEND="memory"; $env:ENABLE_SCHEDULER="false"
# macOS / Linux
export DATABASE_URL="sqlite:///./dev.db" SESSION_BACKEND="memory" ENABLE_SCHEDULER="false"

uvicorn app.main:app --host 127.0.0.1 --port 8080
```

**前端**

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

打开 <http://localhost:5173>，默认账号 `admin / admin123`（首次登录会强制改密码）。

接口文档：<http://127.0.0.1:8080/docs>

> 注意：本地演示用内存会话，**重启后端后需要重新登录**。

## 配置系统接入

编辑 `backend/config/systems.yaml`，重启后端生效（前端无需重新构建）。示例：

```yaml
portal:
  title: "统一门户"
  subtitle: "一次登录 · 通行各业务系统"

systems:
  - id: crm
    name: CRM
    desc: 客户关系管理 · 客户声音 / 销售流程
    icon: "CRM"
    color: "#7c3aed"
    adapter: direct_link          # 打开方式见下表
    config:
      url: "https://crm.example.com/"

  - id: nc
    name: NC
    desc: ERP · 总账 / 供应链 / 报表（Uclient 客户端）
    icon: "NC"
    color: "#2563eb"
    adapter: client_app
    config:
      client: "用友 Uclient 客户端"
      server_address: "10.0.0.10:80"
      download_path: "\\\\10.0.0.20\\soft"
      note: "账号由信息中心发放，密码区分大小写，输错 3 次锁定。"
```

### 适配器说明

| adapter | 说明 | 必填配置 | 是否需要绑定账号 |
|---|---|---|---|
| `nc_sso` | 用友 NC 官方免登（`ssoRegServlet` → `loginnc.jsp`） | `base_url` | 可选 |
| `token_redirect` | 目标系统支持带 token 的免登 URL | `url_template`（支持 `{token}` `{account}`） | 可选 |
| `form_forward` | 传统表单登录：服务端渲染自动提交页 | `login_url`、`username_field`、`password_field` | 必须 |
| `manual_fill` | 账密速填：门户托管账密，弹面板一键复制（适合 SPA / 有验证码的系统） | `url` | 必须 |
| `direct_link` | 只跳转到系统首页，登录由系统自己做 | `url` | 否 |
| `client_app` | 客户端软件说明卡（服务器地址、安装包路径、复制） | `server_address` 等 | 否 |

> 新接一个系统：能用上面六种之一 → 只改 yaml；协议特殊（如自定义签名）→ 在 `backend/app/services/adapters/` 加一个类并在 `__init__.py` 注册。

## AI 助手配置

AI 助手走 OpenAI 兼容的 `/chat/completions` 接口（默认指向火山方舟）。配了 key 就走模型 + 工具调用；不配则降级为本地规则应答，功能不瘫。

```bash
LLM_API_KEY=your-key
LLM_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
LLM_MODEL=your-endpoint-id
```

设计边界：**模型只能"查"和"跳转"，不能改数据**；写操作一律走接口自身鉴权。

## Docker 一键部署

```bash
cd deploy
cp .env.example .env        # Windows: copy .env.example .env
# 编辑 .env：至少配置 JWT_SECRET、POSTGRES_PASSWORD；建议配置 FERNET_KEY
docker compose up -d --build
# 访问 http://<服务器IP>/
```

四个服务：`db`(PostgreSQL 16) / `cache`(Redis 7) / `backend`(FastAPI) / `frontend`(Nginx)。
`systems.yaml` 以只读方式挂载进后端容器，改完执行 `docker compose restart backend` 即可。

生产环境请务必：`COOKIE_SECURE=true`（HTTPS）、更换 `JWT_SECRET`、生成独立的 `FERNET_KEY`、修改默认管理员密码。生成密钥：

```bash
python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())"
```

## 主要接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/login` / `/api/logout` | 门户登录 / 退出 |
| GET | `/api/me` | 当前用户 |
| POST | `/api/change-password` | 修改密码 |
| GET | `/api/systems` | 系统清单（含 ready / 绑定状态） |
| GET | `/api/sso/{id}/launch` | 点击卡片：302 到目标系统或返回代填页 |
| POST/GET/DELETE | `/api/bindings`、`/api/bindings/{id}` | 账号绑定与解绑 |
| GET | `/api/todos`、`POST /api/todos/sync` | 待办查询 / 手动同步 |
| GET/POST/PATCH | `/api/users` | 用户管理（管理员） |
| POST | `/api/chat`、`GET /api/chat/status` | AI 助手 |
| GET | `/api/health` | 健康检查 |

完整定义见运行后的 `/docs`。

## 已知限制

- **免登深度取决于目标系统**：多数企业系统是前端 SPA + 图形验证码，服务端无法代替用户提交登录。真实的一键免登需要目标系统提供 SSO 接口（OIDC / CAS / 私有免登 URL）。本项目已内置 `token_redirect`、`nc_sso` 两种协议级接入方式，对方给接口即可切换。
- **客户端系统无法网页打开**：NC、Teamcenter 属客户端软件，门户只能提供连接信息与安装指引。
- 本地演示默认使用 SQLite + 内存会话，重启后会话失效；生产请用 PostgreSQL + Redis。

## 文档

- [技术方案](docs/01-技术方案.md)
- [系统接入指南](docs/02-系统接入指南.md)
- [部署运维手册](docs/03-部署运维手册.md)

## License

内部项目示例，未附开源协议；如需复用请自行评估。
