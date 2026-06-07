# 快速入门指南

## 环境要求

### Docker 部署（推荐）

- Docker 20.10+
- Docker Compose v2+

### 本地开发

- Python 3.11+
- Node.js 20+
- PostgreSQL 16+
- npm 或 pnpm

## Docker 启动

### 1. 克隆项目

```bash
git clone <repo-url>
cd EconEvidence
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，根据需要修改配置：

```env
# 数据库配置
POSTGRES_DB=econevidence
POSTGRES_USER=econevidence
POSTGRES_PASSWORD=change_me    # 生产环境请使用强密码

# 应用配置
APP_ENV=development
DEBUG=true
LOG_LEVEL=INFO

# 存储配置
STORAGE_ROOT=/app/storage
MAX_UPLOAD_SIZE_MB=100

# 前端配置
NEXT_PUBLIC_API_URL=http://localhost:8000
CORS_ALLOWED_ORIGINS=http://localhost:3000
```

### 3. 启动服务

```bash
docker compose up --build
```

首次启动会自动：
1. 拉取 PostgreSQL 镜像
2. 构建后端镜像并安装依赖
3. 构建前端镜像
4. 运行数据库迁移（alembic upgrade head）
5. 启动所有服务

### 4. 验证启动

访问以下地址确认服务正常：

| 服务 | URL | 说明 |
|------|-----|------|
| 前端 | http://localhost:3000 | Next.js 前端 |
| 后端 API | http://localhost:8000 | FastAPI 后端 |
| API 文档 | http://localhost:8000/docs | Swagger UI |
| 健康检查 | http://localhost:8000/api/v1/health/health | 存活检查 |
| 就绪检查 | http://localhost:8000/api/v1/health/readiness | 就绪检查 |

### 5. 停止服务

```bash
docker compose down
```

保留数据停止：
```bash
docker compose down    # 数据保留在 Docker volumes 中
```

清除数据停止：
```bash
docker compose down -v  # 删除 volumes，数据将丢失
```

## 本地开发

### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -e ".[dev]"

# 配置环境变量
cp ../.env.example .env
# 编辑 .env 中的 DATABASE_URL 指向本地 PostgreSQL

# 运行数据库迁移
alembic upgrade head

# 启动开发服务器
uvicorn app.main:app --reload --port 8000
```

### 前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

## 导入示例数据

### 方式一：通过 API

```bash
# 导入所有示例数据
curl -X POST http://localhost:8000/api/v1/ingestion/samples \
  -H "Content-Type: application/json" \
  -d '{"sample_type": "all"}'

# 仅导入政策示例
curl -X POST http://localhost:8000/api/v1/ingestion/samples \
  -H "Content-Type: application/json" \
  -d '{"sample_type": "policy"}'

# 仅导入年度报告示例
curl -X POST http://localhost:8000/api/v1/ingestion/samples \
  -H "Content-Type: application/json" \
  -d '{"sample_type": "annual_report"}'

# 仅导入学术论文示例
curl -X POST http://localhost:8000/api/v1/ingestion/samples \
  -H "Content-Type: application/json" \
  -d '{"sample_type": "academic_paper"}'
```

### 方式二：通过脚本

```bash
# 在 backend 目录下
python scripts/generate_sample_data.py
python scripts/verify_sample_data.py
python scripts/run_sample_ingestion.py
```

### 方式三：通过前端

在前端 "数据导入" 页面点击 "加载示例数据" 按钮。

## 上传文件

### 通过 API

```bash
curl -X POST http://localhost:8000/api/v1/ingestion/files \
  -F "file=@/path/to/document.pdf" \
  -F "title=我的文档" \
  -F "document_type=policy"
```

### 支持的文件格式

| 格式 | 扩展名 | 说明 |
|------|--------|------|
| PDF | `.pdf` | 文本型 PDF |
| Markdown | `.md` | Markdown 文档 |
| 纯文本 | `.txt` | 纯文本 |
| HTML | `.html`, `.htm` | 网页 |
| CSV | `.csv` | 表格数据 |

最大文件大小: 100MB

## URL 导入

```bash
curl -X POST http://localhost:8000/api/v1/ingestion/url \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/public-article.html",
    "document_type": "webpage",
    "respect_robots": true
  }'
```

**注意**: 仅导入公开可访问的页面，请勿导入需要登录或付费的内容。

## 检索文档

### 关键词搜索

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "货币政策",
    "mode": "keyword",
    "top_k": 10
  }'
```

### 语义搜索（TF-IDF）

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "经济增长趋势分析",
    "mode": "semantic",
    "top_k": 10
  }'
```

### 混合搜索（推荐）

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "货币政策传导机制",
    "mode": "hybrid",
    "document_types": ["policy", "academic_paper"],
    "top_k": 20
  }'
```

## 政策智能

### 导入政策 Sample 数据

```bash
# 生成政策 Sample 数据
python scripts/generate_policy_sample_data.py

# 运行政策 Sample 同步
python scripts/run_policy_sample_sync.py
```

### 同步政策来源

```bash
# 触发政策来源同步
curl -X POST http://localhost:8000/api/v1/policy-sources/{source_id}/sync \
  -H "Content-Type: application/json" \
  -d '{"limit": 100, "dry_run": false}'
```

### 查看政策 Dashboard

```bash
curl http://localhost:8000/api/v1/policies/dashboard
```

### 导出政策数据

```bash
curl -X POST http://localhost:8000/api/v1/policies/export \
  -H "Content-Type: application/json" \
  -d '{"format": "csv", "filters": {}, "include_evidence": true}'
```

### 政策专项测试

```bash
cd backend
pytest app/tests/test_policy_*.py
```

## 查看导入任务状态

```bash
# 列出所有任务
curl http://localhost:8000/api/v1/ingestion/jobs

# 查看特定任务
curl http://localhost:8000/api/v1/ingestion/jobs/{job_id}
```

## 运行测试

```bash
cd backend
pytest

# 带覆盖率
pytest --cov=app --cov-report=html

# 运行特定测试
pytest app/tests/test_ingestion.py -v
```

## 常见问题

### Q: Docker 启动后前端无法访问后端

检查以下几点：
1. 后端服务是否正常启动：`docker compose logs backend`
2. `CORS_ALLOWED_ORIGINS` 是否包含前端地址
3. `NEXT_PUBLIC_API_URL` 是否正确指向后端

### Q: 数据库迁移失败

```bash
# 查看当前迁移状态
docker compose exec backend alembic current

# 重新运行迁移
docker compose exec backend alembic upgrade head

# 查看迁移历史
docker compose exec backend alembic history
```

### Q: 文件上传失败

检查：
1. 文件格式是否在允许列表中（`.pdf`, `.md`, `.txt`, `.html`, `.htm`, `.csv`）
2. 文件大小是否超过 100MB
3. 存储目录是否有写入权限

### Q: PDF 解析结果为空

- 确认 PDF 是文本型而非扫描型（图片 PDF）
- 扫描型 PDF 需要先进行 OCR 处理
- 当前版本不支持 OCR

### Q: URL 导入超时

- 默认超时时间为 20 秒，可通过 `URL_IMPORT_TIMEOUT_SECONDS` 调整
- 目标网站可能限制访问
- 确认 URL 是公开可访问的

### Q: 搜索结果不相关

- 尝试使用混合搜索模式（`hybrid`）
- 添加文档类型过滤缩小范围
- 使用更具体的搜索词

### Q: 如何重置所有数据

```bash
# 停止服务并删除数据卷
docker compose down -v

# 重新启动
docker compose up --build
```

### Q: 如何查看日志

```bash
# 查看所有服务日志
docker compose logs

# 查看后端日志
docker compose logs backend

# 查看前端日志
docker compose logs frontend

# 实时跟踪日志
docker compose logs -f backend
```
