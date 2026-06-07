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

## Phase 2: Policy Intelligence 政策智能

### 支持的政策来源类型

- 正式官方来源适配器（GovCN、PBOC、NDRC）
- 通用公开政策网页适配器（GenericPolicySiteAdapter，YAML 配置驱动）
- 用户手动导入（ManualPolicyImportAdapter）
- 离线 Sample / Fixture 来源（FixturePolicyAdapter，完全离线运行）

### 官方来源适配器

| 适配器 | 来源 | 说明 |
|--------|------|------|
| GovCNPolicyAdapter | 中国政府网 | 国务院政策文件 |
| PBOCPolicyAdapter | 中国人民银行 | 央行政策与公告 |
| NDRCPolicyAdapter | 国家发展改革委 | 发改委政策文件 |

正式来源适配器依赖公开网页结构，来源网站改版后可能需要更新适配器。

### Generic Policy Adapter

配置驱动的通用政策站点适配器，通过 YAML 配置 CSS 选择器实现列表发现和详情解析。支持简单分页、最大页数限制、最大文档数限制和 dry-run 模式。仅支持静态 HTML，不处理复杂 SPA。

### 手动同步政策来源

通过 API 手动触发政策来源同步，支持：
- 指定日期范围
- 限制同步数量
- Dry-run 模式
- 重置游标

### 增量同步

- 基于游标的增量同步，默认从上次成功位置继续
- 同一来源不允许并发同步
- 重复 external_id 自动跳过
- 内容变化时创建新 DocumentVersion
- 部分项目失败不阻塞整批同步
- 失败同步不覆盖最后成功游标

### 政策元数据

自动抽取并标准化：
- 政策标题与短标题
- 发文机构（支持联合发文识别）
- 文号（支持中文括号标准化）
- 发布日期、成文日期、生效日期、失效日期
- 政策文种（法、条例、规定、办法、意见、通知等）
- 效力层级（法律、行政法规、部门规章等）
- 有效状态（草案、未生效、有效、修订、废止等）

### 政策主题与工具分类

基于关键词和规则的多标签分类体系：
- 27 个政策主题（宏观经济、财政政策、货币金融、产业政策等）
- 35 个政策工具（财政补贴、税收优惠、信贷支持等）
- 16 个政策目标（稳定增长、科技创新、绿色转型等）
- 28 个行业分类
- 43 个地区分类

所有分类结果保留置信度和 EvidenceSpan 追溯。

### 政策方向

基于文本关键词判断政策方向：
- supportive（支持性）：鼓励、促进、扩大、降低、减免、补贴
- restrictive（限制性）：限制、禁止、暂停、压减、处罚、收紧
- neutral（中性）：监管、规范、监测、报告
- mixed（混合）：同时包含支持性和限制性内容

方向判断仅是文本研究标签，不代表真实经济效果。

### 政策强度评分

透明、规则化的 9 特征评分体系（0-100 分）：

| 特征 | 权重 |
|------|------|
| 强制性语言 | 15% |
| 财政支持 | 15% |
| 定量目标 | 15% |
| 覆盖范围 | 10% |
| 实施细节 | 15% |
| 执行机制 | 10% |
| 时间明确性 | 5% |
| 责任明确性 | 5% |
| 配套措施 | 10% |

**政策强度评分仅表示文本层面的实施力度线索，不代表政策实施效果、财政规模或市场影响。**

### 政策时间线

按时间顺序展示政策事件（发布、生效、修订、废止等），支持按发文机构、主题、行业筛选。

### 政策版本比较

支持同一政策不同版本、征求意见稿与正式稿、旧政策与替代政策之间的文本比较，展示元数据差异、章节增删和分类变化。

### Sample 政策数据

8 份虚构政策文档，覆盖单一发文、联合发文、文号、多日期、多工具、多行业、supportive/restrictive/mixed 方向、draft/effective/repealed 状态、版本关系和替代关系。

```bash
# 生成 Sample 政策数据
python scripts/generate_policy_sample_data.py

# 运行 Sample 政策同步
python scripts/run_policy_sample_sync.py
```

### 合规和访问边界

- 仅访问公开页面，不绕过登录、验证码、付费墙或访问控制
- 遵守 robots.txt，明确禁止时不自动采集
- 不保证完整收录所有政策文件
- 自动抽取结果可能存在错误，研究使用时应以官方原文为准
- EconEvidence 不替代官方政策数据库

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

```bash
# 生成 Sample 政策数据
python scripts/generate_policy_sample_data.py

# 运行 Sample 政策同步
python scripts/run_policy_sample_sync.py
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
│   │   │   ├── policy/        # 政策智能
│   │   │   │   ├── adapters/  # 政策来源适配器
│   │   │   │   ├── discovery/ # 政策发现
│   │   │   │   ├── fetching/  # 政策抓取
│   │   │   │   ├── extraction/# 政策抽取
│   │   │   │   ├── comparison/# 政策版本比较
│   │   │   │   ├── timeline/  # 政策时间线
│   │   │   │   └── export/    # 政策导出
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
│   ├── run_sample_ingestion.py
│   ├── generate_policy_sample_data.py
│   └── run_policy_sample_sync.py
├── data/                       # 数据目录
│   ├── dictionaries/          # 词典
│   ├── taxonomies/            # 分类体系
│   ├── samples/               # 样本数据
│   │   └── policy_sources/    # 政策来源样本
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

```bash
# 政策专项测试
cd backend
pytest app/tests/test_policy_*.py
```

## 与 FinResearchOS 的未来集成

后续通过 REST API、Webhook、MCP Server、JSON/CSV 导出与 FinResearchOS 集成。

## 风险与免责声明

EconEvidence 仅用于经济、金融、商业与学术研究。系统不会提供绕过付费墙、机构订阅、验证码或访问控制的功能。用户应确保其导入和处理的资料具有合法访问权限。系统生成的实体、证据、摘要和研究结果可能存在错误，需要人工核验。任何金融相关结果均不构成投资建议。

EconEvidence 仅用于经济、金融、商业、公共政策与学术研究。平台不保证完整收录所有政策文件，也不替代官方政策数据库。自动抽取的发文机构、文号、日期、政策工具、政策方向和政策强度可能存在错误，研究使用时应回到官方原文进行核验。政策强度评分仅表示文本层面的实施力度特征，不代表政策真实效果、财政规模、市场影响或投资机会。任何金融相关分析均不构成投资建议。
