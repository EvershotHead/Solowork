# EconEvidence

> 经济政策与商业证据研究平台

## 项目定位

EconEvidence 是一个面向经济学、金融学、国际贸易、工商管理、公共政策和学术研究的私有证据智能平台。它接入用户有权访问的公开资料和私有文件，保存原始材料与来源信息，解析文档结构，提取章节、表格、实体、事件和证据片段，建立可追溯的研究证据链，提供检索、比较、问答和研究工作台。

## 为什么不替代金融终端和商业数据库

EconEvidence 不是 Wind、Choice、同花顺、知网或商业新闻数据库的替代品，也不是未经授权的全文聚合平台。它专注于用户有权访问的材料的证据提取和追溯。

## 核心原则

- 仅处理公开资料、开放获取资料和用户有权访问的材料
- 不提供绕过付费墙、验证码、机构订阅或网站访问控制的功能
- 所有证据均可追溯到原始文档、版本、章节和页码
- 数据获取方式符合合法、公开和用户授权原则

## Phase 1 功能

- 数据来源管理（Source Registry）
- 文档库（Document Library）
- 文件上传（PDF、Markdown、TXT、HTML、CSV）
- URL 导入（公开网页）
- 文档解析与版本控制
- 内容指纹和去重
- 证据片段（Evidence Span）
- 来源追溯（Provenance）
- 基础实体识别（词典+规则）
- 关键词全文检索
- TF-IDF 语义检索
- 混合检索
- Sample 数据
- Docker Compose 部署

## 长期 Roadmap

- Phase 2: Policy Intelligence 政策智能
- Phase 3: Corporate Disclosure Intelligence 上市公司披露智能
- Phase 4: Academic Evidence 学术证据系统
- Phase 5: Entity Resolution 与知识图谱
- Phase 6: Claim-Evidence Graph 观点与证据图谱
- Phase 7: Advanced Retrieval 与跨文档研究
- Phase 8: FinResearchOS Integration
- Phase 9: Automation、Governance 与 Production Hardening
- Phase 10: Final QA、Demo 与作品集包装

## 技术栈

**后端**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, PostgreSQL, PyMuPDF, BeautifulSoup4, scikit-learn

**前端**: Next.js 14, TypeScript, App Router, Tailwind CSS, TanStack Query, React Hook Form, Zod

**部署**: Docker, Docker Compose, PostgreSQL

## 快速启动

### Docker 启动

```bash
# 克隆项目
git clone <repo-url>
cd EconEvidence

# 复制环境变量
cp .env.example .env

# 启动所有服务
docker compose up --build
```

启动后访问：
- 前端: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

### 本地开发

**后端**:
```bash
cd backend
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

**前端**:
```bash
cd frontend
npm install
npm run dev
```

## Sample 数据

```bash
# 生成 Sample 数据
python scripts/generate_sample_data.py

# 验证 Sample 数据
python scripts/verify_sample_data.py

# 通过 API 导入 Sample
python scripts/run_sample_ingestion.py
```

或在前端 "数据导入" 页面点击 "加载示例数据"。

## 文件上传

支持格式: PDF, Markdown, TXT, HTML, CSV
最大文件大小: 100MB

## URL 导入

仅适用于公开页面。请勿导入需要绕过登录、付费墙或访问限制的内容。

## 检索

支持三种模式：
- 关键词搜索（ILIKE 匹配）
- 语义搜索（TF-IDF + cosine similarity）
- 混合搜索（加权融合）

## 数据来源与合规边界

EconEvidence 不提供绕过付费墙、验证码、机构订阅或网站访问控制的能力。用户应确保其导入和处理的资料具有合法访问权限。

## 项目目录

```
EconEvidence/
├── backend/                    # 后端服务
│   ├── alembic/               # 数据库迁移
│   ├── app/
│   │   ├── api/v1/endpoints/  # API 端点
│   │   ├── core/              # 核心配置与工具
│   │   ├── models/            # SQLAlchemy 模型
│   │   ├── repositories/      # 数据访问层
│   │   ├── schemas/           # Pydantic 模式
│   │   ├── services/          # 业务逻辑
│   │   │   ├── chunking/      # 文档分块
│   │   │   ├── entities/      # 实体识别
│   │   │   ├── evidence/      # 证据服务
│   │   │   ├── ingestion/     # 导入管线
│   │   │   ├── parsers/       # 文档解析器
│   │   │   ├── provenance/    # 来源追溯
│   │   │   ├── search/        # 检索服务
│   │   │   └── sources/       # 数据源管理
│   │   └── tests/             # 测试
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/                   # 前端服务
│   ├── src/                   # Next.js 源码
│   ├── Dockerfile
│   └── package.json
├── scripts/                    # 脚本工具
│   ├── generate_sample_data.py
│   ├── verify_sample_data.py
│   └── run_sample_ingestion.py
├── data/                       # 数据目录
│   ├── dictionaries/          # 词典
│   ├── samples/               # 样本数据
│   └── raw/                   # 原始数据
├── docs/                       # 文档
├── docker-compose.yml
├── .env.example
└── Makefile
```

## 测试

```bash
cd backend
pytest
```

## 与 FinResearchOS 的未来集成

后续通过 REST API、Webhook、MCP Server、JSON/CSV 导出与 FinResearchOS 集成。

## 风险与免责声明

EconEvidence 仅用于经济、金融、商业与学术研究。系统不会提供绕过付费墙、机构订阅、验证码或访问控制的功能。用户应确保其导入和处理的资料具有合法访问权限。系统生成的实体、证据、摘要和研究结果可能存在错误，需要人工核验。任何金融相关结果均不构成投资建议。
