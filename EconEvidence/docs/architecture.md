# 架构文档

## 整体架构

EconEvidence 采用前后端分离架构，由三个核心服务组成：

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend   │────▶│   Backend   │────▶│  PostgreSQL  │
│  Next.js 14  │     │  FastAPI     │     │     16       │
│  :3000       │     │  :8000      │     │  :5432       │
└─────────────┘     └──────┬──────┘     └─────────────┘
                           │
                    ┌──────▼──────┐
                    │   Storage    │
                    │  本地文件系统  │
                    └─────────────┘
```

## 后端架构（FastAPI）

后端采用分层架构，职责清晰：

```
API 层 (endpoints)
  ├── 参数校验（Pydantic schemas）
  ├── 权限检查
  └── 响应格式化

Service 层 (services)
  ├── 业务逻辑编排
  ├── 管线调度
  └── 跨模块协调

Repository 层 (repositories)
  ├── 数据库 CRUD
  ├── 查询构建
  └── 分页封装

Model 层 (models)
  ├── ORM 映射
  ├── 关系定义
  └── 约束声明
```

### 核心模块

| 模块 | 职责 |
|------|------|
| `app/api/v1/endpoints/` | REST API 端点定义 |
| `app/core/` | 配置、数据库连接、异常、ID 生成、日志、安全 |
| `app/models/` | SQLAlchemy ORM 模型（8 个文件，22 张表） |
| `app/repositories/` | 数据访问层，封装数据库操作 |
| `app/schemas/` | Pydantic v2 请求/响应模式 |
| `app/services/` | 业务逻辑层 |

### Service 子模块

| 子模块 | 职责 |
|--------|------|
| `services/ingestion/` | 文件导入、URL 导入、去重、版本管理、存储 |
| `services/parsers/` | PDF/Markdown/HTML/TXT/CSV 解析器 |
| `services/chunking/` | 章节分割、文本分块 |
| `services/entities/` | 词典实体识别、归一化 |
| `services/evidence/` | 证据片段管理、引用服务 |
| `services/search/` | 关键词搜索、TF-IDF 语义搜索、混合搜索 |
| `services/provenance/` | 来源追溯记录 |
| `services/sources/` | 数据源注册、策略验证 |

## 前端架构（Next.js 14）

前端基于 Next.js 14 App Router 构建：

- **App Router**: 服务端渲染 + 客户端交互
- **Tailwind CSS**: 原子化样式
- **TanStack Query**: 服务端状态管理
- **React Hook Form + Zod**: 表单验证
- **lucide-react**: 图标库
- **next-themes**: 主题切换

## 数据库（PostgreSQL）

共 22 张表（Phase 1: 10 张 + Phase 2: 12 张），分为 6 个领域：

### 数据源域
- `sources` — 数据来源注册表

### 文档域
- `documents` — 文档元数据
- `document_versions` — 文档版本（支持多版本）
- `document_sections` — 文档章节（树形结构）
- `document_chunks` — 文档文本块

### 证据域
- `evidence_spans` — 证据片段

### 实体域
- `entities` — 实体词典
- `entity_mentions` — 实体提及

### 运营域
- `ingestion_jobs` — 导入任务
- `provenance_records` — 来源追溯

### 政策域（Phase 2）
- `policy_profiles` — 政策档案
- `policy_issuers` — 发文机构
- `policy_issuer_links` — 发文机构关联
- `policy_classifications` — 政策分类
- `policy_relations` — 政策关系
- `policy_extraction_runs` — 抽取运行记录
- `policy_intensity_results` — 强度评分结果
- `policy_comparisons` — 政策比较
- `policy_source_sync_runs` — 同步运行记录
- `policy_source_cursors` — 同步游标
- `policy_discovered_items` — 发现的政策条目
- `policy_attachments` — 政策附件

详细数据模型参见 [数据模型文档](./data_model.md)。

## 文件存储

采用本地文件系统 + StorageService 抽象层：

```
/app/storage/
├── originals/          # 原始文件
│   └── {document_id}/
│       └── {version_id}/
│           └── {filename}
├── parsed/             # 解析结果 JSON
│   └── {document_id}/
│       └── {version_id}.json
├── text/               # 提取的纯文本
│   └── {document_id}/
│       └── {version_id}.txt
└── temp/               # 临时文件
```

StorageService 提供：
- `save_original()` — 保存原始文件
- `save_parsed()` — 保存解析结果
- `save_text()` — 保存纯文本
- `get_original_path()` — 获取原始文件路径

## Ingestion Pipeline

文档导入管线包含 16 个步骤，详见 [导入管线文档](./ingestion_pipeline.md)。

```
文件/URL → 验证 → 哈希 → 去重检查 → 存储 → 解析 → 内容哈希
→ 创建文档 → 创建版本 → 提取章节 → 创建章节记录
→ 生成文本块 → 创建文本块记录 → 创建证据片段
→ 创建来源记录 → 更新任务状态 → 返回结果
```

## Search Pipeline

检索管线支持三种模式：

### 关键词搜索（KeywordSearchService）
- 使用 PostgreSQL ILIKE 模式匹配
- 搜索文档标题和文本块内容
- 支持文档类型、来源、日期范围过滤

### 语义搜索（SemanticSearchService）
- TF-IDF 向量化 + 余弦相似度
- 基于 scikit-learn TfidfVectorizer
- 对文档文本块建立 TF-IDF 索引
- 查询向量化后计算相似度排序

### 混合搜索（HybridSearchService）
- 融合关键词和语义搜索结果
- 加权融合（可配置权重）
- 去重和重排序

## Evidence Pipeline

证据链追溯流程：

```
文档 → 章节 → 文本块 → 证据片段
                                    ↓
                              来源追溯记录
                              (ProvenanceRecord)
```

每个证据片段（EvidenceSpan）记录：
- 所属文档、版本、章节、文本块
- 页码范围、字符偏移
- 引用原文、上下文（前/后）
- 证据类型、提取方法、置信度
- 是否已人工核验

## 与未来模块的关系

```
Phase 1 (当前)
├── Source Registry
├── Document Library
├── Ingestion Pipeline
├── Evidence Pipeline
└── Search Pipeline

Phase 2 ─ Policy Intelligence
├── 政策生命周期追踪
├── 政策关联分析
└── 政策影响评估

Phase 3 ─ Corporate Disclosure Intelligence
├── 上市公司公告解析
├── 财务数据提取
└── 披露时间线

Phase 4 ─ Academic Evidence
├── 论文引用网络
├── 研究方法提取
└── 证据质量评估

Phase 5 ─ Entity Resolution & Knowledge Graph
├── 实体消歧
├── 关系抽取
└── 知识图谱构建

Phase 6 ─ Claim-Evidence Graph
├── 观点提取
├── 证据支持/反驳关系
└── 论证结构分析

Phase 7 ─ Advanced Retrieval
├── 跨文档推理
├── RAG 增强检索
└── 多跳问答

Phase 8 ─ FinResearchOS Integration
├── REST API 对接
├── Webhook 通知
└── MCP Server

Phase 9 ─ Automation & Governance
├── 定时采集
├── 数据治理
└── 审计日志

Phase 10 ─ Final QA & Demo
├── 端到端测试
├── 性能优化
└── 作品集包装
```

## Policy Intelligence 架构

### Policy Service 子模块

| 子模块 | 职责 |
|--------|------|
| `services/policy/adapters/` | 政策来源适配器（7个适配器 + Registry） |
| `services/policy/discovery/` | 政策发现、游标管理、增量同步 |
| `services/policy/fetching/` | 政策抓取、附件下载、robots 检查、限速 |
| `services/policy/extraction/` | 政策元数据抽取（机构、文号、日期、分类、方向、强度） |
| `services/policy/comparison/` | 政策关系识别、版本比较 |
| `services/policy/timeline/` | 政策时间线 |
| `services/policy/export/` | 政策结构化导出 |

### Policy 数据流程

```
公开政策来源 → 适配器发现 → 详情获取 → 附件下载 → IngestionPipeline
→ PolicyProfile 创建 → 元数据抽取 → 分类 → 强度评分 → EvidenceSpan → 人工审核
```
