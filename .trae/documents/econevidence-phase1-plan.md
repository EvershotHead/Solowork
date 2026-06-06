# EconEvidence Phase 1 实施计划

## 概述

从零构建 EconEvidence（经济政策与商业证据研究平台）Phase 1 MVP，包括完整后端、前端、数据库、文档解析、证据链、检索系统和 Docker 部署。

## 当前状态

- 工作区为空（仅有 Fin.txt 和空 README.md）
- 需要从零创建整个项目

## 实施步骤

### 第 1 步：项目骨架与配置

创建项目根目录结构和所有配置文件：

- `EconEvidence/` 根目录
- `backend/` - Python 后端
  - `pyproject.toml` - 依赖管理（FastAPI, SQLAlchemy, Alembic, Pydantic v2, PyMuPDF, BeautifulSoup4, httpx, scikit-learn 等）
  - `Dockerfile`
  - `pytest.ini`
- `frontend/` - Next.js 前端
  - `package.json` - 依赖（Next.js, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, React Hook Form, Zod, ECharts）
  - `Dockerfile`
- `docker-compose.yml` - PostgreSQL + Backend + Frontend
- `.env.example`
- `.gitignore`
- `Makefile`

### 第 2 步：后端核心基础设施

创建后端核心模块：

- `backend/app/core/config.py` - Pydantic Settings 配置管理
- `backend/app/core/database.py` - SQLAlchemy 2.x 异步/同步引擎 + Session 管理
- `backend/app/core/logging.py` - JSON 结构化日志
- `backend/app/core/exceptions.py` - 统一异常类（VALIDATION_ERROR, FILE_TOO_LARGE 等）
- `backend/app/core/security.py` - 文件上传安全、URL 安全校验、SSRF 防护
- `backend/app/core/ids.py` - ID 生成（`src_`, `doc_`, `evid_` 等前缀）
- `backend/app/main.py` - FastAPI 应用入口
- `backend/app/dependencies.py` - 依赖注入

### 第 3 步：数据模型与迁移

实现 10 个核心 SQLAlchemy 模型：

1. **Source** - 数据来源（含 source_type, acquisition_method, access_level 等枚举）
2. **Document** - 逻辑文档（含 document_type, content_status, processing_status 枚举）
3. **DocumentVersion** - 文档版本（content_hash, file_hash, 去重与版本控制）
4. **DocumentSection** - 文档章节（树形结构，section_type 枚举）
5. **DocumentChunk** - 文本块（800-1200 字符，100-200 重叠）
6. **EvidenceSpan** - 证据片段（核心对象，含 quoted_text, context_before/after）
7. **ProvenanceRecord** - 来源追溯记录
8. **Entity** - 实体（entity_type 枚举）
9. **EntityMention** - 实体提及
10. **IngestionJob** - 导入任务（job_type, status 枚举）

- 所有模型使用 UUID 主键 + 业务 ID（`source_id`, `document_id` 等）
- 所有模型包含 `metadata_json`、`created_at`、`updated_at`
- 创建 Alembic 迁移配置和初始迁移
- 建立必要索引（source_id, document_type, content_hash, file_hash 等）

### 第 4 步：Pydantic Schemas

为每个模型创建请求/响应 Schema：

- `backend/app/schemas/source.py`
- `backend/app/schemas/document.py`
- `backend/app/schemas/ingestion.py`
- `backend/app/schemas/evidence.py`
- `backend/app/schemas/entity.py`
- `backend/app/schemas/search.py`

### 第 5 步：Repository 层

实现数据访问层：

- `source_repository.py`
- `document_repository.py`
- `ingestion_repository.py`
- `evidence_repository.py`
- `entity_repository.py`

### 第 6 步：文档解析器

实现 BaseDocumentParser 和 5 个具体解析器：

- `backend/app/services/parsers/base.py` - 抽象基类 + ParsedDocument 模型
- `backend/app/services/parsers/pdf_parser.py` - PyMuPDF，页码、标题、章节识别，扫描 PDF 检测
- `backend/app/services/parsers/markdown_parser.py` - 标题层级、表格、代码块、YAML front matter
- `backend/app/services/parsers/text_parser.py` - UTF-8、编码 fallback、段落切分
- `backend/app/services/parsers/html_parser.py` - BeautifulSoup4，去 script/style，提取 main/article
- `backend/app/services/parsers/csv_parser.py` - 列名摘要、行数、数据类型、预览（非全文切块）

### 第 7 步：文档切块服务

- `backend/app/services/chunking/section_splitter.py` - 章节拆分
- `backend/app/services/chunking/text_chunker.py` - 文本切块（800-1200 字符，100-200 重叠，避免跨章节）

### 第 8 步：文件存储服务

- `backend/app/services/ingestion/storage.py` - StorageService
  - 本地文件系统存储
  - 文件名 sanitize
  - 路径穿越防护
  - SHA-256 哈希计算
  - originals/parsed/text/temp 目录管理

### 第 9 步：Ingestion Pipeline

- `backend/app/services/ingestion/pipeline.py` - IngestionPipeline 主流程
  - ingest_file() - 文件上传导入
  - ingest_url() - URL 导入
  - ingest_sample() - Sample 数据导入
  - reprocess_version() - 重新处理
- `backend/app/services/ingestion/file_ingestor.py` - 文件导入逻辑
- `backend/app/services/ingestion/url_ingestor.py` - URL 导入逻辑（SSRF 防护、robots 检查）
- `backend/app/services/ingestion/deduplicator.py` - 去重服务（file_hash + content_hash）
- `backend/app/services/ingestion/version_service.py` - 版本控制服务

### 第 10 步：实体识别服务

- `backend/app/services/entities/entity_extractor.py` - DictionaryEntityExtractor
  - 政府机构识别（国务院、央行等）
  - 公司后缀识别（有限公司、Inc. 等）
  - 股票代码识别（6位数字 + .SZ/.SH）
  - 国家地区识别
  - 学术概念识别
- `backend/app/services/entities/normalization.py` - 实体归一化
- `backend/app/services/entities/dictionary.py` - 词典管理
- 创建词典文件：`data/dictionaries/` 下 5 个 JSON 文件

### 第 11 步：Evidence 与 Provenance 服务

- `backend/app/services/evidence/evidence_service.py` - EvidenceSpan 创建、查询、引用格式
- `backend/app/services/evidence/citation_service.py` - 引用格式化
- `backend/app/services/provenance/provenance_service.py` - 来源追溯记录

### 第 12 步：检索系统

- `backend/app/services/search/keyword_search.py` - 关键词搜索（ILIKE + 标题/章节/Chunk/实体匹配）
- `backend/app/services/search/semantic_search.py` - TF-IDF 语义搜索 fallback
  - TfidfEmbeddingProvider
  - OptionalSentenceTransformerProvider
- `backend/app/services/search/hybrid_search.py` - 混合搜索（加权：0.45 keyword + 0.40 semantic + 0.10 title + 0.05 recency）
- `backend/app/services/search/index_service.py` - 索引管理

### 第 13 步：Source Registry 服务

- `backend/app/services/sources/registry.py` - 来源注册管理
- `backend/app/services/sources/policies.py` - 来源策略校验
- `backend/app/services/sources/validators.py` - 来源验证

### 第 14 步：API 端点

实现所有 API 端点：

- `health.py` - GET /api/v1/health, GET /api/v1/readiness
- `sources.py` - CRUD + test
- `documents.py` - 列表/详情/版本/章节/Chunks/实体/重处理/删除
- `ingestion.py` - 文件上传/URL导入/Sample导入/任务查询
- `search.py` - 搜索 + 建议
- `evidence.py` - 查询/创建/更新
- `entities.py` - 列表/详情/提及
- `settings.py` - 系统设置
- `router.py` - 路由聚合

### 第 15 步：Sample 数据生成

- `data/samples/sample_industrial_policy.md` - 虚构产业政策
- `data/samples/sample_company_annual_report.md` - 虚构年报
- `data/samples/sample_academic_paper.md` - 虚构论文
- `data/samples/sample_sources.json` - Sample Source 记录
- `data/dictionaries/` - 5 个实体词典 JSON
- `scripts/generate_sample_data.py` - Sample 数据生成脚本
- `scripts/initialize_database.py` - 数据库初始化
- `scripts/verify_sample_data.py` - 数据验证
- `scripts/run_sample_ingestion.py` - Sample 导入执行

### 第 16 步：前端项目初始化

- Next.js + TypeScript + App Router 项目
- Tailwind CSS + shadcn/ui 配置
- 深色/浅色模式支持
- API 客户端封装（TanStack Query）
- 类型定义（`src/types/`）
- 通用组件（Layout, Loading, Error, Empty State, Status Badge 等）

### 第 17 步：前端页面实现

7 个主要页面：

1. **Dashboard** (`/`) - Summary Cards + Recent Documents + Recent Jobs + 类型分布 + Quick Actions
2. **Document Library** (`/library`) - 文档列表 + 筛选 + 分页
3. **Document Detail** (`/library/[documentId]`) - 7 个 Tab（Overview/Content/Sections/Evidence/Entities/Versions/Provenance）
4. **Ingest** (`/ingest`) - Upload File/Import URL/Load Sample 三个 Tab
5. **Sources** (`/sources`) - 来源列表 + 新增/编辑/测试 + 合规说明
6. **Search** (`/search`) - 搜索框 + 模式选择 + 筛选 + 结果卡片 + 引用
7. **Entities** (`/entities`) - 实体列表 + 类型筛选 + 详情

### 第 18 步：后端测试

8 类测试：

1. Source 测试 - CRUD + 合规枚举 + test
2. Parser 测试 - 5 种格式解析 + 空 PDF + 不支持格式
3. Ingestion 测试 - 上传/去重/版本/大小限制/扩展名限制
4. URL Import 测试 - SSRF 防护 + 超时 + 大小限制
5. Evidence 测试 - 创建/定位/引用格式
6. Entity 测试 - 5 类识别 + 归一化
7. Search 测试 - 3 种模式 + 筛选 + 空索引
8. API 测试 - 核心端点集成测试

### 第 19 步：Docker Compose 与部署

- `docker-compose.yml` - postgres + backend + frontend
- Backend Dockerfile（Python 3.11+）
- Frontend Dockerfile（Node.js）
- PostgreSQL healthcheck
- Volume 持久化
- `.env.example`

### 第 20 步：文档

- `README.md` - 项目说明 + 快速启动 + 合规声明
- `docs/architecture.md` - 架构说明
- `docs/data_model.md` - 数据模型说明
- `docs/ingestion_pipeline.md` - 导入流程说明
- `docs/source_policy.md` - 来源策略说明
- `docs/api_reference.md` - API 参考
- `docs/development_roadmap.md` - 开发路线图
- `docs/getting_started.md` - 入门指南

## 关键设计决策

1. **ID 策略**：UUID 主键 + 带前缀业务 ID（`src_`, `doc_`, `ver_`, `sec_`, `chk_`, `evid_`, `prov_`, `ent_`, `mnt_`, `job_`）
2. **去重策略**：SHA-256 file_hash 文件去重 + 标准化 content_hash 内容去重
3. **语义搜索 fallback**：TF-IDF + cosine similarity，可选 sentence-transformers
4. **实体识别**：词典 + 规则，不依赖外部 LLM
5. **文件存储**：本地文件系统，通过 StorageService 抽象，后续可替换 MinIO/S3
6. **异步扩展**：API 和数据模型支持异步，Phase 1 同步执行
7. **软删除**：Document 删除采用软删除/归档

## 验证步骤

1. `docker compose up --build` 成功启动
2. `cd backend && pytest` 全部通过
3. `cd frontend && npm run lint && npm run build` 通过
4. `cd backend && alembic upgrade head` 迁移成功
5. Sample 数据生成和导入成功
6. API 端点可用（health, dashboard, sources, documents, search, entities）
7. 前端页面可访问且功能正常

## 假设与约束

- 不需要外部 API key 即可完整运行
- Phase 1 不引入 Celery、Redis、MinIO
- Phase 1 不实现 OCR
- Phase 1 只做单 URL 导入，不做整站爬取
- 实体识别基于词典和规则
- 语义搜索默认 TF-IDF
