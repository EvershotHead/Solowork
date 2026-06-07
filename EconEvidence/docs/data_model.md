# 数据模型文档

EconEvidence 共有 22 张数据库表（Phase 1: 10 张 + Phase 2: 12 张），分布在 8 个模型文件中。

## 表总览

| 表名 | 模型文件 | 说明 |
|------|----------|------|
| `sources` | source.py | 数据来源 |
| `documents` | document.py | 文档 |
| `document_versions` | ingestion.py | 文档版本 |
| `document_sections` | evidence.py | 文档章节 |
| `document_chunks` | evidence.py | 文档文本块 |
| `evidence_spans` | evidence.py | 证据片段 |
| `entities` | entity.py | 实体 |
| `entity_mentions` | entity.py | 实体提及 |
| `ingestion_jobs` | ingestion.py | 导入任务 |
| `provenance_records` | provenance.py | 来源追溯 |
| `policy_profiles` | policy.py | 政策档案 |
| `policy_issuers` | policy.py | 发文机构 |
| `policy_issuer_links` | policy.py | 发文机构关联 |
| `policy_classifications` | policy.py | 政策分类 |
| `policy_relations` | policy.py | 政策关系 |
| `policy_extraction_runs` | policy.py | 抽取运行记录 |
| `policy_intensity_results` | policy.py | 强度评分结果 |
| `policy_comparisons` | policy.py | 政策比较 |
| `policy_source_sync_runs` | policy.py | 同步运行记录 |
| `policy_source_cursors` | policy.py | 同步游标 |
| `policy_discovered_items` | policy.py | 发现的政策条目 |
| `policy_attachments` | policy.py | 政策附件 |

---

## 1. sources — 数据来源

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `source_id` | String | UNIQUE, INDEX | 业务 ID（如 `src_gov_cn`） |
| `name` | String | INDEX | 唯一标识名 |
| `display_name` | String | NULLABLE | 展示名称 |
| `source_type` | String | INDEX | 数据源类型 |
| `base_url` | String | NULLABLE | 基础 URL |
| `description` | Text | NULLABLE | 描述 |
| `acquisition_method` | String | NOT NULL | 获取方式 |
| `access_level` | String | NOT NULL | 访问级别 |
| `fulltext_policy` | String | NOT NULL | 全文获取策略 |
| `redistribution_policy` | String | NOT NULL | 再分发策略 |
| `terms_url` | String | NULLABLE | 使用条款 URL |
| `robots_status` | String | NULLABLE | robots.txt 状态 |
| `rate_limit_per_minute` | Integer | NULLABLE | 每分钟请求限制 |
| `enabled` | Boolean | DEFAULT true | 是否启用 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `updated_at` | DateTime(tz) | DEFAULT now, ON UPDATE now | 更新时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

### 枚举值

**source_type**: `government`, `academic`, `news`, `financial`, `regulatory`, `corporate`, `international`, `other`

**acquisition_method**:
- 允许: `public_api`, `public_web`, `rss`, `sitemap`, `manual_upload`, `url_import`, `licensed_api`, `local_import`, `sample`
- 禁止: `bypass_paywall`, `bypass_captcha`, `auto_login`, `scrape_restricted`, `unauthorized_download`

**access_level**: `public`, `open_access`, `restricted`, `private`, `licensed`

**fulltext_policy**: `available`, `partial`, `unavailable`, `link_only`

**redistribution_policy**: `open`, `attribution_required`, `non_commercial`, `no_redistribution`, `unknown`

---

## 2. documents — 文档

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `document_id` | String | UNIQUE, INDEX | 业务 ID（如 `doc_xxx`） |
| `source_id` | String | FK → sources.source_id, INDEX | 所属数据源 |
| `canonical_title` | String | INDEX | 标准标题 |
| `document_type` | String | INDEX | 文档类型 |
| `language` | String | DEFAULT 'zh' | 语言 |
| `issuer` | String | NULLABLE, INDEX | 发布机构 |
| `authors_json` | JSON | NULLABLE | 作者列表 |
| `publish_date` | Date | NULLABLE, INDEX | 发布日期 |
| `effective_date` | Date | NULLABLE | 生效日期 |
| `expiry_date` | Date | NULLABLE | 失效日期 |
| `document_number` | String | NULLABLE, INDEX | 文号 |
| `source_url` | String | NULLABLE | 来源 URL |
| `canonical_url` | String | NULLABLE | 标准 URL |
| `current_version_id` | String | NULLABLE | 当前版本 ID |
| `access_policy` | String | DEFAULT 'public' | 访问策略 |
| `content_status` | String | DEFAULT 'metadata_only' | 内容状态 |
| `processing_status` | String | INDEX, DEFAULT 'pending' | 处理状态 |
| `is_sample` | Boolean | DEFAULT false | 是否为示例数据 |
| `is_deleted` | Boolean | DEFAULT false | 是否已软删除 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `updated_at` | DateTime(tz) | DEFAULT now, ON UPDATE now | 更新时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

### 关系
- `versions` → DocumentVersion（一对多）
- `sections` → DocumentSection（一对多）

### 枚举值

**document_type**: `policy`, `annual_report`, `academic_paper`, `webpage`, `news`, `regulation`, `statistical_report`, `unknown`

**content_status**: `metadata_only`, `full_text`, `parsed`, `indexed`

**processing_status**: `pending`, `processing`, `completed`, `failed`

**access_policy**: `public`, `restricted`, `private`

---

## 3. document_versions — 文档版本

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `version_id` | String | UNIQUE, INDEX | 业务 ID（如 `ver_xxx`） |
| `document_id` | String | FK → documents.document_id, INDEX | 所属文档 |
| `version_number` | Integer | DEFAULT 1 | 版本号 |
| `content_hash` | String | INDEX | 内容哈希 |
| `file_hash` | String | NULLABLE, INDEX | 文件哈希 |
| `mime_type` | String | NULLABLE | MIME 类型 |
| `file_name` | String | NULLABLE | 原始文件名 |
| `file_path` | String | NULLABLE | 存储路径 |
| `raw_text_path` | String | NULLABLE | 纯文本路径 |
| `parsed_json_path` | String | NULLABLE | 解析结果路径 |
| `source_url` | String | NULLABLE | 来源 URL |
| `retrieved_at` | DateTime(tz) | NULLABLE | 获取时间 |
| `published_at` | DateTime(tz) | NULLABLE | 发布时间 |
| `parser_name` | String | NULLABLE | 解析器名称 |
| `parser_version` | String | NULLABLE | 解析器版本 |
| `page_count` | Integer | NULLABLE | 页数 |
| `word_count` | Integer | NULLABLE | 词数 |
| `character_count` | Integer | NULLABLE | 字符数 |
| `is_current` | Boolean | DEFAULT true | 是否为当前版本 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

### 关系
- `document` → Document（多对一）

---

## 4. document_sections — 文档章节

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `section_id` | String | UNIQUE, INDEX | 业务 ID（如 `sec_xxx`） |
| `document_id` | String | FK → documents.document_id, INDEX | 所属文档 |
| `version_id` | String | FK → document_versions.version_id, INDEX | 所属版本 |
| `parent_section_id` | String | FK → document_sections.section_id, NULLABLE, INDEX | 父章节（树形结构） |
| `title` | String | NULLABLE | 章节标题 |
| `section_type` | String | DEFAULT 'unknown' | 章节类型 |
| `level` | Integer | DEFAULT 0 | 层级深度 |
| `order_index` | Integer | DEFAULT 0 | 排序索引 |
| `page_start` | Integer | NULLABLE | 起始页 |
| `page_end` | Integer | NULLABLE | 结束页 |
| `text_content` | Text | NULLABLE | 文本内容 |
| `content_hash` | String | NULLABLE | 内容哈希 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

### 关系
- `document` → Document（多对一）

### 枚举值

**section_type**: `chapter`, `section`, `subsection`, `article`, `paragraph`, `table`, `figure`, `appendix`, `reference`, `unknown`

---

## 5. document_chunks — 文档文本块

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `chunk_id` | String | UNIQUE, INDEX | 业务 ID（如 `chk_xxx`） |
| `document_id` | String | FK → documents.document_id, INDEX | 所属文档 |
| `version_id` | String | FK → document_versions.version_id, INDEX | 所属版本 |
| `section_id` | String | FK → document_sections.section_id, NULLABLE, INDEX | 所属章节 |
| `chunk_index` | Integer | NOT NULL | 块序号 |
| `text_content` | Text | NOT NULL | 文本内容 |
| `token_estimate` | Integer | NULLABLE | Token 估算 |
| `page_start` | Integer | NULLABLE | 起始页 |
| `page_end` | Integer | NULLABLE | 结束页 |
| `char_start` | Integer | NULLABLE | 起始字符偏移 |
| `char_end` | Integer | NULLABLE | 结束字符偏移 |
| `content_hash` | String | NULLABLE | 内容哈希 |
| `search_vector` | Text | NULLABLE | 全文搜索向量（占位） |
| `embedding_json` | JSON | NULLABLE | 向量嵌入（占位） |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

## 6. evidence_spans — 证据片段

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `evidence_id` | String | UNIQUE, INDEX | 业务 ID（如 `evi_xxx`） |
| `document_id` | String | FK → documents.document_id, INDEX | 所属文档 |
| `version_id` | String | FK → document_versions.version_id, INDEX | 所属版本 |
| `section_id` | String | FK → document_sections.section_id, NULLABLE, INDEX | 所属章节 |
| `chunk_id` | String | FK → document_chunks.chunk_id, NULLABLE, INDEX | 所属文本块 |
| `page_number` | Integer | NULLABLE | 页码 |
| `page_start` | Integer | NULLABLE | 起始页 |
| `page_end` | Integer | NULLABLE | 结束页 |
| `char_start` | Integer | NULLABLE | 起始字符偏移 |
| `char_end` | Integer | NULLABLE | 结束字符偏移 |
| `quoted_text` | Text | NOT NULL | 引用原文 |
| `context_before` | Text | NULLABLE | 前文上下文 |
| `context_after` | Text | NULLABLE | 后文上下文 |
| `evidence_type` | String | DEFAULT 'other' | 证据类型 |
| `extraction_method` | String | DEFAULT 'parser' | 提取方法 |
| `confidence` | Float | DEFAULT 1.0 | 置信度 |
| `verified` | Boolean | DEFAULT false | 是否已人工核验 |
| `created_by` | String | NULLABLE | 创建者 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

### 枚举值

**evidence_type**: `text_segment`, `data_point`, `citation`, `definition`, `claim`, `statistic`, `other`

**extraction_method**: `parser`, `manual`, `dictionary`, `rule_based`, `ml_model`

---

## 7. entities — 实体

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `entity_id` | String | UNIQUE, INDEX | 业务 ID（如 `ent_xxx`） |
| `canonical_name` | String | INDEX | 标准名称 |
| `entity_type` | String | INDEX | 实体类型 |
| `language` | String | DEFAULT 'zh' | 语言 |
| `description` | Text | NULLABLE | 描述 |
| `external_ids_json` | JSON | NULLABLE | 外部 ID 映射 |
| `aliases_json` | JSON | NULLABLE | 别名列表 |
| `normalized_name` | String | INDEX | 归一化名称 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `updated_at` | DateTime(tz) | DEFAULT now, ON UPDATE now | 更新时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

### 枚举值

**entity_type**: `company`, `government_agency`, `person`, `economic_indicator`, `policy`, `region`, `financial_product`, `industry`, `term`

---

## 8. entity_mentions — 实体提及

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `mention_id` | String | UNIQUE, INDEX | 业务 ID（如 `mnt_xxx`） |
| `entity_id` | String | FK → entities.entity_id, INDEX | 关联实体 |
| `document_id` | String | FK → documents.document_id, INDEX | 所在文档 |
| `version_id` | String | FK → document_versions.version_id, NULLABLE | 文档版本 |
| `section_id` | String | FK → document_sections.section_id, NULLABLE | 所在章节 |
| `chunk_id` | String | FK → document_chunks.chunk_id, NULLABLE | 所在文本块 |
| `evidence_id` | String | FK → evidence_spans.evidence_id, NULLABLE | 关联证据 |
| `mention_text` | String | NOT NULL | 提及原文 |
| `normalized_text` | String | NULLABLE | 归一化文本 |
| `char_start` | Integer | NULLABLE | 起始字符偏移 |
| `char_end` | Integer | NULLABLE | 结束字符偏移 |
| `page_number` | Integer | NULLABLE | 页码 |
| `confidence` | Float | DEFAULT 1.0 | 置信度 |
| `extraction_method` | String | DEFAULT 'dictionary' | 提取方法 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

## 9. ingestion_jobs — 导入任务

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `job_id` | String | UNIQUE, INDEX | 业务 ID（如 `job_xxx`） |
| `job_type` | String | NOT NULL | 任务类型 |
| `status` | String | INDEX, DEFAULT 'pending' | 任务状态 |
| `source_id` | String | NULLABLE, INDEX | 关联数据源 |
| `input_type` | String | NULLABLE | 输入类型 |
| `input_reference` | String | NULLABLE | 输入引用 |
| `started_at` | DateTime(tz) | NULLABLE | 开始时间 |
| `completed_at` | DateTime(tz) | NULLABLE | 完成时间 |
| `current_step` | String | NULLABLE | 当前步骤 |
| `progress` | Float | DEFAULT 0.0 | 进度（0.0-1.0） |
| `result_document_id` | String | NULLABLE | 结果文档 ID |
| `result_version_id` | String | NULLABLE | 结果版本 ID |
| `error_message` | Text | NULLABLE | 错误信息 |
| `warnings_json` | JSON | NULLABLE | 警告列表 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `updated_at` | DateTime(tz) | DEFAULT now, ON UPDATE now | 更新时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

### 枚举值

**job_type**: `file_upload`, `url_import`, `sample`, `reprocess`

**status**: `pending`, `processing`, `completed`, `failed`

---

## 10. provenance_records — 来源追溯

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `provenance_id` | String | UNIQUE, INDEX | 业务 ID（如 `prov_xxx`） |
| `resource_type` | String | INDEX | 资源类型 |
| `resource_id` | String | INDEX | 资源 ID |
| `source_id` | String | NULLABLE, INDEX | 数据源 ID |
| `source_url` | String | NULLABLE | 来源 URL |
| `acquired_by` | String | NULLABLE | 获取方式 |
| `acquired_at` | DateTime(tz) | NULLABLE | 获取时间 |
| `parser_name` | String | NULLABLE | 解析器名称 |
| `parser_version` | String | NULLABLE | 解析器版本 |
| `model_name` | String | NULLABLE | 模型名称（未来） |
| `prompt_version` | String | NULLABLE | Prompt 版本（未来） |
| `input_hash` | String | NULLABLE | 输入哈希 |
| `output_hash` | String | NULLABLE | 输出哈希 |
| `parent_resource_id` | String | NULLABLE, INDEX | 父资源 ID |
| `operation` | String | NULLABLE | 操作类型 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

## Phase 2: 政策智能数据模型

### 11. policy_profiles — 政策档案

政策档案，与 Document 一对一扩展，存储政策特有的元数据。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `policy_id` | String | UNIQUE, INDEX | 业务 ID（如 `pol_xxx`） |
| `document_id` | String | FK → documents.document_id, UNIQUE | 关联文档 |
| `document_number` | String | NULLABLE, INDEX | 文号 |
| `legal_level` | String | NULLABLE | 效力层级 |
| `validity_status` | String | NULLABLE | 有效状态 |
| `orientation` | String | NULLABLE | 政策方向 |
| `manual_review_status` | String | DEFAULT 'pending' | 人工审核状态 |
| `source_id` | String | NULLABLE, INDEX | 关联数据源 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `updated_at` | DateTime(tz) | DEFAULT now, ON UPDATE now | 更新时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

### 12. policy_issuers — 发文机构

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `issuer_id` | String | UNIQUE, INDEX | 业务 ID（如 `iss_xxx`） |
| `name` | String | INDEX | 机构名称 |
| `short_name` | String | NULLABLE | 机构简称 |
| `level` | String | NULLABLE | 机构层级 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

### 13. policy_issuer_links — 发文机构关联

支持联合发文，多对多关联 policy_profiles 与 policy_issuers。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `policy_id` | String | FK → policy_profiles.policy_id, INDEX | 关联政策 |
| `issuer_id` | String | FK → policy_issuers.issuer_id, INDEX | 关联机构 |
| `role` | String | NULLABLE | 发文角色（牵头/联合） |
| `order` | Integer | DEFAULT 0 | 排序 |

---

### 14. policy_classifications — 政策分类

政策的分类标签，支持主题、工具、目标、对象、行业、地区等维度。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `classification_id` | String | UNIQUE, INDEX | 业务 ID（如 `cls_xxx`） |
| `policy_id` | String | FK → policy_profiles.policy_id, INDEX | 关联政策 |
| `taxonomy_type` | String | INDEX | 分类类型 |
| `code` | String | INDEX | 分类编码 |
| `name` | String | NULLABLE | 分类名称 |
| `confidence` | Float | DEFAULT 1.0 | 置信度 |
| `source` | String | NULLABLE | 分类来源 |

---

### 15. policy_relations — 政策关系

政策之间的关系，如修订、废止、替代、解释等。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `relation_id` | String | UNIQUE, INDEX | 业务 ID（如 `rel_xxx`） |
| `from_policy_id` | String | FK → policy_profiles.policy_id, INDEX | 源政策 |
| `to_policy_id` | String | FK → policy_profiles.policy_id, INDEX | 目标政策 |
| `relation_type` | String | NOT NULL | 关系类型 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

### 16. policy_extraction_runs — 抽取运行记录

记录每次元数据抽取的运行信息。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `extraction_id` | String | UNIQUE, INDEX | 业务 ID（如 `ext_xxx`） |
| `policy_id` | String | FK → policy_profiles.policy_id, INDEX | 关联政策 |
| `status` | String | INDEX | 运行状态 |
| `started_at` | DateTime(tz) | NULLABLE | 开始时间 |
| `completed_at` | DateTime(tz) | NULLABLE | 完成时间 |
| `error_message` | Text | NULLABLE | 错误信息 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

### 17. policy_intensity_results — 强度评分结果

政策的 9 特征透明评分体系结果。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `intensity_id` | String | UNIQUE, INDEX | 业务 ID（如 `int_xxx`） |
| `policy_id` | String | FK → policy_profiles.policy_id, INDEX | 关联政策 |
| `overall_score` | Float | NULLABLE | 综合评分 |
| `feature_scores_json` | JSON | NULLABLE | 各特征评分 |
| `extraction_id` | String | NULLABLE | 关联抽取运行 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

### 18. policy_comparisons — 政策比较

记录两个政策之间的比较结果。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `comparison_id` | String | UNIQUE, INDEX | 业务 ID（如 `cmp_xxx`） |
| `policy_a_id` | String | FK → policy_profiles.policy_id, INDEX | 政策 A |
| `policy_b_id` | String | FK → policy_profiles.policy_id, INDEX | 政策 B |
| `diff_result_json` | JSON | NULLABLE | 差异结果 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

### 19. policy_source_sync_runs — 同步运行记录

政策来源同步的运行记录。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `sync_run_id` | String | UNIQUE, INDEX | 业务 ID（如 `syn_xxx`） |
| `source_id` | String | FK → sources.source_id, INDEX | 关联数据源 |
| `status` | String | INDEX | 运行状态 |
| `started_at` | DateTime(tz) | NULLABLE | 开始时间 |
| `completed_at` | DateTime(tz) | NULLABLE | 完成时间 |
| `items_discovered` | Integer | DEFAULT 0 | 发现条目数 |
| `items_new` | Integer | DEFAULT 0 | 新增条目数 |
| `items_updated` | Integer | DEFAULT 0 | 更新条目数 |
| `error_message` | Text | NULLABLE | 错误信息 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

### 20. policy_source_cursors — 同步游标

每个政策来源一条游标记录，用于增量同步。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `source_id` | String | FK → sources.source_id, UNIQUE | 关联数据源 |
| `cursor_value` | String | NULLABLE | 游标值 |
| `last_sync_at` | DateTime(tz) | NULLABLE | 上次同步时间 |
| `updated_at` | DateTime(tz) | DEFAULT now, ON UPDATE now | 更新时间 |

---

### 21. policy_discovered_items — 发现的政策条目

同步过程中发现的政策条目。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `item_id` | String | UNIQUE, INDEX | 业务 ID（如 `dsc_xxx`） |
| `sync_run_id` | String | FK → policy_source_sync_runs.sync_run_id, INDEX | 关联同步运行 |
| `title` | String | NULLABLE | 标题 |
| `url` | String | NULLABLE | 来源 URL |
| `status` | String | INDEX | 处理状态 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

### 22. policy_attachments — 政策附件

政策文档的附件文件。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | UUID | PK | 内部主键 |
| `attachment_id` | String | UNIQUE, INDEX | 业务 ID（如 `att_xxx`） |
| `document_id` | String | FK → documents.document_id, INDEX | 关联文档 |
| `filename` | String | NOT NULL | 文件名 |
| `file_path` | String | NULLABLE | 存储路径 |
| `file_size` | Integer | NULLABLE | 文件大小 |
| `mime_type` | String | NULLABLE | MIME 类型 |
| `created_at` | DateTime(tz) | DEFAULT now | 创建时间 |
| `metadata_json` | JSON | NULLABLE | 附加元数据 |

---

## 实体关系图

```
sources ──1:N──▶ documents ──1:N──▶ document_versions
                    │                      │
                    ├──1:N──▶ document_sections ◀──┘
                    │              │
                    ├──1:N──▶ document_chunks
                    │              │
                    ├──1:N──▶ evidence_spans
                    │              │
                    └──1:N──▶ entity_mentions ◀── N:1 ── entities

policy_profiles ──1:1──▶ documents
policy_profiles ──1:N──▶ policy_issuer_links ──N:1──▶ policy_issuers
policy_profiles ──1:N──▶ policy_classifications
policy_profiles ──1:N──▶ policy_relations
policy_profiles ──1:N──▶ policy_extraction_runs
policy_profiles ──1:N──▶ policy_intensity_results
policy_source_sync_runs ──1:N──▶ policy_discovered_items
policy_attachments (独立，关联 document)
policy_comparisons (独立，记录比较结果)
policy_source_cursors (独立，每来源一条)

ingestion_jobs (独立，记录导入过程)
provenance_records (独立，记录来源追溯链)
```

## ID 生成规则

所有业务 ID 使用前缀 + 随机字符串格式：

| 前缀 | 用途 | 示例 |
|------|------|------|
| `src_` | 数据源 | `src_gov_cn` |
| `doc_` | 文档 | `doc_a1b2c3d4` |
| `ver_` | 版本 | `ver_e5f6g7h8` |
| `sec_` | 章节 | `sec_i9j0k1l2` |
| `chk_` | 文本块 | `chk_m3n4o5p6` |
| `evi_` | 证据 | `evi_q7r8s9t0` |
| `ent_` | 实体 | `ent_u1v2w3x4` |
| `mnt_` | 实体提及 | `mnt_y5z6a7b8` |
| `job_` | 任务 | `job_c9d0e1f2` |
| `prov_` | 来源追溯 | `prov_g3h4i5j6` |
| `pol_` | 政策 | `pol_a1b2c3d4` |
| `iss_` | 发文机构 | `iss_e5f6g7h8` |
| `cls_` | 政策分类 | `cls_i9j0k1l2` |
| `rel_` | 政策关系 | `rel_m3n4o5p6` |
| `ext_` | 抽取运行 | `ext_q7r8s9t0` |
| `int_` | 强度结果 | `int_u1v2w3x4` |
| `cmp_` | 政策比较 | `cmp_y5z6a7b8` |
| `syn_` | 同步运行 | `syn_c9d0e1f2` |
| `dsc_` | 发现条目 | `dsc_g3h4i5j6` |
| `att_` | 政策附件 | `att_k7l8m9n0` |
