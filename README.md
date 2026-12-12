# 标注平台系统

基于 FastAPI + Vue 3 的生物活性分子数据标注与质量管理平台。

## 项目结构

```
label_new_/
├─ backend/                 # FastAPI 后端
│  ├─ app/
│  │  ├─ api/               # 路由（auth / admin / user / dashboard / annotation / file / scanner）
│  │  ├─ models/            # SQLAlchemy 模型
│  │  ├─ schemas/           # Pydantic 模型
│  │  ├─ services/          # 业务逻辑
│  │  ├─ middleware/        # 请求日志中间件
│  │  └─ utils/             # 安全、日志、依赖
│  ├─ data/json_files/      # 标注数据（每个数据集一个子目录：data.json + reference.pdf）
│  ├─ data/uploads/         # 上传的 PDF
│  ├─ migrations/           # 数据库迁移脚本
│  ├─ init_db.py            # 数据库初始化脚本
│  ├─ requirements.txt
│  └─ run.py                # 后端启动入口
└─ frontend/                # Vue 3 + Vite + TypeScript 前端
   ├─ src/pages/            # 页面
   ├─ src/components/       # 组件
   ├─ src/stores/           # Pinia 状态
   └─ package.json
```

## 环境要求

- Python 3.10+（推荐使用 conda 环境 `label`）
- Node.js 18+
- MySQL 8+

## 后端启动

```bash
conda activate label
cd backend
pip install -r requirements.txt

# 1. 修改 .env 中的 DATABASE_URL 指向实际数据库
# 2. 初始化数据库（建库、建表、演示数据）
python init_db.py

# 3. 启动服务（默认 http://localhost:8000）
python run.py
```

API 文档：http://localhost:8000/docs

默认账户（密码在 `backend/.env` 中通过 `INIT_ADMIN_PASSWORD`、`INIT_ANNOTATOR_PASSWORD` 配置）：

- 管理员：`admin`
- 标注员：`annotator1` ~ `annotator3`

## 前端启动

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

生产构建：

```bash
npm run build
```

## 路径与端口配置

后端 `backend/.env`（不填写则使用默认值）：

```ini
# 数据与日志目录，支持绝对路径；相对路径以 backend 目录为基准
DATA_DIR=./data
JSON_DIR=./data/json_files
PDF_DIR=./data/uploads
LOG_DIR=./logs

# 服务监听
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000

# 允许跨域的前端地址
CORS_ORIGINS=http://localhost:5173,http://localhost:8080
```

前端 `frontend/.env`：

```ini
# 留空表示通过 Vite 代理访问后端（同源 /api）
VITE_API_BASE_URL=
VITE_API_PROXY_TARGET=http://127.0.0.1:8000
# 监听所有网卡，局域网可通过服务器 IP 访问
VITE_DEV_HOST=0.0.0.0
VITE_DEV_PORT=5173
```

局域网访问：其他机器打开 `http://<服务器局域网IP>:5173` 即可，API 请求会由 Vite 代理到本机后端，无需填写 IP。

项目迁移到其他机器时，只需修改上述 `.env` 文件，无需改动代码。

## 数据文件格式

`backend/data/json_files/` 下每个数据集一个子目录：

```
data/json_files/
└─ sample001/
   ├─ data.json        # 必需，UTF-8 JSON
   └─ reference.pdf    # 可选，关联 PDF
```

后端启动时自动扫描导入；也可在管理端「数据扫描」页手动触发扫描。

## 数据库迁移

历史数据库如需补充锁定字段，可执行：

```bash
cd backend
python migrations/run_migration.py
```

## 运行测试

```bash
cd backend
python -m pytest tests -q
```
