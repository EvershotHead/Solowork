# 开发路线图

## Phase 1: Evidence Foundation — 证据基础设施（当前）

**目标**: 建立核心证据管理平台，支持文档导入、解析、检索和追溯。

**功能**:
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

**技术栈**:
- 后端: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, PostgreSQL
- 前端: Next.js 14, TypeScript, Tailwind CSS
- 解析: PyMuPDF, BeautifulSoup4, markdown-it-py
- 检索: scikit-learn TF-IDF

---

## Phase 2: Policy Intelligence — 政策智能（完成）

**目标**: 建立政策文档的智能分析能力。

**已完成功能**:
- 政策来源适配器统一接口（BasePolicySourceAdapter）
- 3 个正式官方来源适配器（GovCN、PBOC、NDRC）
- GenericPolicySiteAdapter（YAML 配置驱动）
- FixturePolicyAdapter（离线测试）
- ManualPolicyImportAdapter（手动导入）
- PolicyAdapterRegistry（适配器注册中心）
- 增量同步与游标管理
- 政策元数据抽取（发文机构、文号、日期、文种、效力层级、有效状态）
- 政策分类（主题、工具、目标、对象、行业、地区）
- 政策方向判断（supportive/restrictive/neutral/mixed）
- 政策强度评分（9 特征透明评分体系）
- EvidenceSpan 追溯
- 人工审核与分类修正
- 政策关系识别（修订、废止、替代、解释等）
- 政策版本比较（difflib 文本差异）
- 政策时间线
- 政策结构化导出（JSON/CSV）
- Policy Dashboard
- 8 份虚构 Sample 政策文档
- 完整测试（99 个政策专项测试用例）

**新增数据模型**:
- `policy_profiles` — 政策档案
- `policy_issuers` — 发文机构
- `policy_issuer_links` — 发文机构关联
- `policy_classifications` — 政策分类
- `policy_relations` — 政策关系
- `policy_extraction_runs` — 抽取运行
- `policy_intensity_results` — 强度评分
- `policy_comparisons` — 政策比较
- `policy_source_sync_runs` — 同步运行
- `policy_source_cursors` — 同步游标
- `policy_discovered_items` — 发现条目
- `policy_attachments` — 政策附件

---

## Phase 3: Corporate Disclosure Intelligence — 上市公司披露智能

**目标**: 解析和分析上市公司公告、年报、季报等披露文件。

**功能**:
- 上市公司公告解析（年报、季报、临时公告）
- 财务数据结构化提取（资产负债表、利润表、现金流量表）
- 披露时间线追踪
- 同业对比分析
- 关键指标变化检测
- 风险因素提取

**新增数据模型**:
- `corporate_entities` — 公司实体
- `financial_statements` — 财务报表
- `disclosure_timeline` — 披露时间线

---

## Phase 4: Academic Evidence — 学术证据系统

**目标**: 建立学术文献的证据管理能力。

**功能**:
- 论文引用网络构建
- 研究方法提取和分类
- 证据质量评估（研究设计、样本量、统计方法）
- 研究发现对比
- 系统性综述辅助
- 学术争议追踪

**新增数据模型**:
- `citations` — 引用关系
- `research_methods` — 研究方法
- `evidence_quality` — 证据质量评估

---

## Phase 5: Entity Resolution & Knowledge Graph — 实体消歧与知识图谱

**目标**: 建立实体消歧和知识图谱能力。

**功能**:
- 实体消歧（同名实体区分、别名归并）
- 关系抽取（公司-高管、机构-政策、指标-数据）
- 知识图谱构建和可视化
- 实体画像（公司、人物、机构）
- 事件抽取和时间线

**新增数据模型**:
- `entity_relations` — 实体关系
- `entity_clusters` — 实体聚类
- `events` — 事件

---

## Phase 6: Claim-Evidence Graph — 观点与证据图谱

**目标**: 建立观点-证据的论证结构分析。

**功能**:
- 观点（Claim）提取
- 证据支持/反驳关系识别
- 论证结构分析（前提→推理→结论）
- 观点冲突检测
- 证据强度评估
- 论证链可视化

**新增数据模型**:
- `claims` — 观点
- `claim_evidence_links` — 观点-证据关联
- `argument_structures` — 论证结构

---

## Phase 7: Advanced Retrieval & Cross-Document Research — 高级检索与跨文档研究

**目标**: 提供更智能的检索和跨文档推理能力。

**功能**:
- RAG（检索增强生成）集成
- 多跳问答
- 跨文档推理
- 语义嵌入升级（Sentence Transformers）
- 向量数据库集成（pgvector / Qdrant）
- 研究工作台（多文档对比、标注、笔记）
- 智能摘要生成

**技术升级**:
- 向量检索替代/补充 TF-IDF
- LLM 集成用于摘要和问答
- 流式响应支持

---

## Phase 8: FinResearchOS Integration — FinResearchOS 集成

**目标**: 与 FinResearchOS 生态系统集成。

**功能**:
- REST API 对接
- Webhook 事件通知
- MCP Server 模式
- JSON/CSV 数据导出
- 批量操作接口
- 实时数据同步

**集成方式**:
```
EconEvidence ←→ FinResearchOS
    │                  │
    ├── REST API ──────┤
    ├── Webhook ───────┤
    ├── MCP Server ────┤
    └── Export/Import ─┘
```

---

## Phase 9: Automation, Governance & Production Hardening — 自动化、治理与生产加固

**目标**: 提升系统自动化水平和生产就绪度。

**功能**:
- 定时采集调度
- 数据质量监控
- 审计日志完善
- 访问控制和认证
- 速率限制
- 备份和恢复
- 性能优化
- 缓存层
- 监控和告警

**技术改进**:
- Redis 缓存
- Celery 异步任务
- Prometheus 监控
- 结构化日志

---

## Phase 10: Final QA, Demo & Portfolio Packaging — 最终 QA、Demo 与作品集包装

**目标**: 确保系统质量，准备演示和展示。

**功能**:
- 端到端测试完善
- 性能基准测试
- 用户体验优化
- Demo 数据集准备
- 演示脚本编写
- 文档完善
- 作品集包装

**交付物**:
- 完整的演示环境
- 视频演示
- 技术博客文章
- 架构决策记录
- 性能报告

---

## 时间线概览

```
Phase 1  ████████░░░░░░░░░░░░  完成
Phase 2  ████████████░░░░░░░░  完成
Phase 3  ░░░░░░░░░░░░░░████████  下一步
Phase 4  ░░░░░░░░░░░░░░░░░░████████
Phase 5  ░░░░░░░░░░░░░░░░░░░░░░████████
Phase 6  ░░░░░░░░░░░░░░░░░░░░░░░░░░████████
Phase 7  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░████████
Phase 8  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░████████
Phase 9  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░████████
Phase 10 ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░████████
```

## 依赖关系

```
Phase 1 (基础)
  ├── Phase 2 (政策智能) ← 依赖 Phase 1 的文档解析和检索
  ├── Phase 3 (披露智能) ← 依赖 Phase 1 的文档解析和实体识别
  └── Phase 4 (学术证据) ← 依赖 Phase 1 的证据和追溯

Phase 5 (实体消歧) ← 依赖 Phase 1-4 的实体数据
  └── Phase 6 (观点图谱) ← 依赖 Phase 5 的实体关系

Phase 7 (高级检索) ← 依赖 Phase 1-6 的数据积累
  └── Phase 8 (FinResearchOS) ← 依赖 Phase 7 的 API 能力

Phase 9 (生产加固) ← 依赖所有功能模块
  └── Phase 10 (最终 QA) ← 依赖 Phase 9 的稳定性
```
