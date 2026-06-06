# EconEvidence Phase 2 实施计划：Policy Intelligence 政策智能

## 概述

在 Phase 1 基础上扩展政策智能功能。Phase 1 基线：65 个测试全部通过，后端 FastAPI + 10 个模型 + 完整服务层，前端 Next.js + 7 个页面。本阶段增量开发，不破坏 Phase 1。

## 实施步骤

### 第 1 步：后端配置与数据模型

**更新文件：**
- `backend/app/core/config.py` - 添加 Policy 配置项（POLICY_SYNC_ENABLED, POLICY_SYNC_DEFAULT_RATE_LIMIT_PER_MINUTE, POLICY_SYNC_DEFAULT_CONCURRENCY, POLICY_FETCH_TIMEOUT_SECONDS, POLICY_FETCH_MAX_REDIRECTS, POLICY_FETCH_MAX_HTML_SIZE_MB, POLICY_ATTACHMENT_MAX_SIZE_MB, POLICY_MAX_DISCOVERY_PAGES, POLICY_MAX_ITEMS_PER_SYNC, POLICY_RESPECT_ROBOTS, POLICY_USER_AGENT, POLICY_CLASSIFICATION_MODE, POLICY_INTENSITY_SCORE_VERSION）
- `backend/app/models/__init__.py` - 注册新模型
- `backend/pyproject.toml` - 添加 pyyaml 依赖（如未包含）

**新增模型文件：**
- `backend/app/models/policy.py` - PolicyProfile, PolicyIssuer, PolicyIssuerLink, PolicyClassification, PolicyRelation, PolicyExtractionRun, PolicyIntensityResult, PolicyComparison
- `backend/app/models/policy_sync.py` - PolicySourceSyncRun, PolicySourceCursor, PolicyDiscoveredItem, PolicyAttachment

**新增 Schema 文件：**
- `backend/app/schemas/policy.py` - PolicyProfile CRUD schemas, PolicyListQuery, PolicyReviewRequest, PolicyDashboardResponse
- `backend/app/schemas/policy_source.py` - AdapterInfo, SyncRequest, SyncRunResponse, DiscoveredItemResponse
- `backend/app/schemas/policy_classification.py` - ClassificationResult, TaxonomyNode
- `backend/app/schemas/policy_comparison.py` - ComparisonRequest, ComparisonResponse, DiffSection

**新增 Repository 文件：**
- `backend/app/repositories/policy_repository.py` - PolicyProfile CRUD + 高级筛选
- `backend/app/repositories/policy_sync_repository.py` - SyncRun/Cursor/DiscoveredItem CRUD

**新增 Alembic migration**

### 第 2 步：政策来源适配器

**新增目录和文件：**
- `backend/app/services/policy/__init__.py`
- `backend/app/services/policy/adapters/__init__.py`
- `backend/app/services/policy/adapters/base.py` - BasePolicySourceAdapter + DiscoveredPolicyItem + FetchedPolicyDocument + PolicyDiscoveryResult + PolicyAdapterTestResult
- `backend/app/services/policy/adapters/registry.py` - PolicyAdapterRegistry
- `backend/app/services/policy/adapters/gov_cn.py` - GovCNPolicyAdapter
- `backend/app/services/policy/adapters/pboc.py` - PBOCPolicyAdapter
- `backend/app/services/policy/adapters/ndrc.py` - NDRCPolicyAdapter
- `backend/app/services/policy/adapters/generic.py` - GenericPolicySiteAdapter（YAML 配置驱动）
- `backend/app/services/policy/adapters/fixture.py` - FixturePolicyAdapter（离线测试）
- `backend/app/services/policy/adapters/manual.py` - ManualPolicyImportAdapter

### 第 3 步：政策同步服务

- `backend/app/services/policy/discovery/__init__.py`
- `backend/app/services/policy/discovery/discovery_service.py` - 列表发现
- `backend/app/services/policy/discovery/cursor_service.py` - 游标管理
- `backend/app/services/policy/discovery/incremental_sync.py` - IncrementalPolicySyncService
- `backend/app/services/policy/fetching/__init__.py`
- `backend/app/services/policy/fetching/fetch_service.py` - 详情获取
- `backend/app/services/policy/fetching/attachment_service.py` - 附件下载
- `backend/app/services/policy/fetching/robots_service.py` - robots 检查
- `backend/app/services/policy/fetching/rate_limiter.py` - 限速

### 第 4 步：政策元数据抽取

- `backend/app/services/policy/extraction/__init__.py`
- `backend/app/services/policy/extraction/metadata_extractor.py` - 编排所有抽取器
- `backend/app/services/policy/extraction/title_extractor.py` - 标题清洗
- `backend/app/services/policy/extraction/issuer_extractor.py` - 发文机构+联合发文
- `backend/app/services/policy/extraction/document_number_extractor.py` - 文号识别+标准化
- `backend/app/services/policy/extraction/date_extractor.py` - 多类型日期识别
- `backend/app/services/policy/extraction/document_type_extractor.py` - 文种识别
- `backend/app/services/policy/extraction/validity_extractor.py` - 有效状态
- `backend/app/services/policy/extraction/classification_service.py` - 分类编排
- `backend/app/services/policy/extraction/policy_tool_extractor.py` - 政策工具
- `backend/app/services/policy/extraction/policy_target_extractor.py` - 政策目标
- `backend/app/services/policy/extraction/industry_mapper.py` - 行业映射
- `backend/app/services/policy/extraction/region_mapper.py` - 地区映射
- `backend/app/services/policy/extraction/orientation_service.py` - 方向判断
- `backend/app/services/policy/extraction/intensity_service.py` - 强度评分

### 第 5 步：政策关系、比较、时间线、导出

- `backend/app/services/policy/comparison/__init__.py`
- `backend/app/services/policy/comparison/policy_relation_service.py` - 关系识别+unresolved
- `backend/app/services/policy/comparison/policy_diff_service.py` - 文本比较
- `backend/app/services/policy/timeline/__init__.py`
- `backend/app/services/policy/timeline/policy_timeline_service.py` - 时间线
- `backend/app/services/policy/export/__init__.py`
- `backend/app/services/policy/export/policy_export_service.py` - JSON/CSV 导出
- `backend/app/services/policy/policy_service.py` - 主服务入口

### 第 6 步：后端 API 端点

- `backend/app/api/v1/endpoints/policies.py` - Dashboard/列表/详情/抽取/审核/时间线/比较/导出/分类体系
- `backend/app/api/v1/endpoints/policy_sources.py` - 适配器列表/测试
- `backend/app/api/v1/endpoints/policy_sync.py` - 同步/历史/详情
- 更新 `backend/app/api/v1/router.py` - 注册新路由

### 第 7 步：分类体系与词典数据

- `data/taxonomies/policy_topics.yaml` - 主题体系（25+ 一级主题）
- `data/taxonomies/policy_tools.yaml` - 工具体系（30+ 工具）
- `data/taxonomies/policy_targets.yaml` - 目标体系
- `data/taxonomies/policy_objects.yaml` - 对象体系
- `data/taxonomies/industries.yaml` - 行业体系
- `data/dictionaries/policy_issuers.json` - 发文机构词典
- `data/dictionaries/regions.json` - 地区词典

### 第 8 步：Sample 数据与脚本

- 8 份虚构政策 Markdown 文档
- Fixture HTML 文件（gov_cn/pboc/ndrc 各含 list_page + detail 页面）
- `scripts/generate_policy_sample_data.py`
- `scripts/run_policy_sample_sync.py`

### 第 9 步：前端页面

- `frontend/src/app/policies/page.tsx` - Policy Dashboard
- `frontend/src/app/policies/[policyId]/page.tsx` - Policy Detail（10 Tab）
- `frontend/src/app/policies/timeline/page.tsx` - 时间线
- `frontend/src/app/policies/compare/page.tsx` - 比较
- `frontend/src/app/policy-sources/page.tsx` - 来源管理
- `frontend/src/app/policy-sync/page.tsx` - 同步历史
- 更新 sidebar 导航
- 新增 Policy 组件（20 个）
- 更新 API 客户端和类型定义

### 第 10 步：后端测试

12 个测试文件：test_policy_adapters.py, test_policy_sync.py, test_policy_document_number.py, test_policy_dates.py, test_policy_issuers.py, test_policy_classification.py, test_policy_orientation.py, test_policy_intensity.py, test_policy_relations.py, test_policy_comparison.py, test_policy_timeline.py, test_policy_api.py

### 第 11 步：文档与配置更新

- 新增 7 个文档（policy_intelligence.md, policy_source_adapters.md, policy_taxonomy.md, policy_extraction.md, policy_intensity.md, policy_versioning.md, policy_compliance.md）
- 更新 6 个现有文档
- 更新 README.md
- 更新 .env.example
- 更新 Makefile

## 关键设计决策

1. 所有 Policy 模型与 Phase 1 Document 通过 document_id 关联，不修改现有模型
2. 适配器测试完全基于 Fixture，不依赖真实互联网
3. 分类使用 YAML 配置的规则+关键词匹配，不依赖 ML 模型
4. 强度评分透明可解释，9 个特征加权求和（mandatory_language 15, financial_support 15, quantitative_target 15, coverage_scope 10, implementation_detail 15, enforcement 10, timeline_clarity 5, responsibility_clarity 5, supporting_measures 10）
5. 所有抽取结果绑定 EvidenceSpan
6. 人工审核使用 override 机制，不删除自动结果
7. 政策方向判断考虑否定词和 mixed 情况
8. 日期推导标记 derived=true，不伪装为原文日期
9. 关系识别低 confidence 标记 needs_review
10. 导出包含 taxonomy_version 和 extractor_version
