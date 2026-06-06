# Policy Intelligence 模块文档

## 定位和功能概述

Policy Intelligence 是 EconEvidence Phase 2 的核心模块，在 Phase 1 文档导入和证据管线的基础上，为经济政策研究提供结构化、可追溯、可比较的政策分析能力。

### 核心定位

- **政策结构化**：将非结构化的政策文本转化为结构化的 PolicyProfile，提取发文机构、文号、日期、文种、效力层级等元数据
- **政策分类**：基于多维度分类体系（主题、工具、目标、对象、行业、地区）对政策进行多标签分类
- **政策关联**：自动识别政策间的引用、修订、废止、替代等关系，构建政策关联网络
- **政策强度**：基于文本线索的量化评分，辅助研究者快速判断政策文本的力度特征
- **政策时间线**：按时间轴展示政策演变轨迹
- **政策比较**：支持两份政策的逐条对比分析
- **政策导出**：支持将政策数据导出为结构化格式

### 与 Phase 1 的关系

Policy Intelligence 复用 Phase 1 的以下基础设施：

| Phase 1 模块 | 复用方式 |
|-------------|---------|
| Source Registry | 政策来源注册和管理 |
| Document Library | 政策文档存储和版本管理 |
| Ingestion Pipeline | 政策文本解析和分块 |
| Evidence Pipeline | 证据片段绑定和追溯 |
| Search Pipeline | 政策全文检索 |

---

## 数据流程

Policy Intelligence 的完整数据流程如下：

```
来源配置 → 政策发现 → 内容获取 → 元数据抽取 → 政策分类 → 证据绑定 → 时间线 → 导出
   │           │           │           │           │          │          │        │
   ▼           ▼           ▼           ▼           ▼          ▼          ▼        ▼
PolicySource  Discovered  Fetched     PolicyProfile  Policy   Evidence   Timeline  Export
  Adapter     Item        Document    + Issuers     Class.    Span       Service   Service
              + Cursor    + Attach.   + Dates       + Score
                                     + DocNumber
                                     + DocType
                                     + Validity
                                     + Orientation
                                     + Intensity
```

### 各阶段说明

#### 1. 来源配置

通过 PolicySourceAdapter 配置政策数据来源。系统内置了以下适配器：

- **GovCNAdapter**：中国政府网
- **PBOCAdapter**：中国人民银行
- **NDRCAdapter**：国家发改委
- **GenericAdapter**：通用网页适配器
- **FixtureAdapter**：离线测试适配器

详见 [政策来源适配器文档](./policy_source_adapters.md)。

#### 2. 政策发现

适配器的 `discover()` 方法从来源网站发现政策条目，返回 `DiscoveredPolicyItem` 列表。支持基于游标（cursor）的增量同步，避免重复发现。

#### 3. 内容获取

对发现的条目，通过 `fetch_detail()` 获取完整内容（HTML + 附件），创建 Document 和 DocumentVersion 记录。

#### 4. 元数据抽取

`PolicyMetadataExtractor` 编排所有抽取器，依次执行：

1. **发文机构识别**（IssuerExtractor）
2. **文号识别与标准化**（DocumentNumberExtractor）
3. **日期识别**（DateExtractor）
4. **文种识别**（DocumentTypeExtractor）
5. **效力层级判断**（LegalLevel）
6. **有效状态判断**（ValidityExtractor）
7. **政策方向判断**（OrientationService）

详见 [政策元数据抽取文档](./policy_extraction.md)。

#### 5. 政策分类

`PolicyClassificationService` 基于关键词规则对政策进行多维度分类，支持主题、工具、目标、对象、行业、地区六大分类维度。

详见 [政策分类体系文档](./policy_taxonomy.md)。

#### 6. 证据绑定

每个抽取结果（发文机构、分类标签、强度特征等）都绑定到 EvidenceSpan，确保可追溯性。用户可以点击任何抽取结果，查看原文中的对应片段。

#### 7. 时间线

`PolicyTimelineService` 按时间顺序组织政策事件，支持按主题、机构、地区等维度筛选。

#### 8. 导出

`PolicyExportService` 支持将政策数据导出为 JSON 和 CSV 格式，包含元数据、分类、强度评分等信息。

---

## 政策数据模型

### 核心表

| 表名 | 说明 |
|------|------|
| `policy_profiles` | 政策档案，核心主表 |
| `policy_issuers` | 政策发文机构 |
| `policy_issuer_links` | 政策-机构关联（支持联合发文） |
| `policy_classifications` | 政策分类标签 |
| `policy_relations` | 政策间关系 |
| `policy_intensity_results` | 政策强度评分结果 |
| `policy_extraction_runs` | 抽取运行记录 |
| `policy_comparisons` | 政策比较记录 |

### 同步相关表

| 表名 | 说明 |
|------|------|
| `policy_source_sync_runs` | 同步运行记录 |
| `policy_source_cursors` | 来源游标（增量同步） |
| `policy_discovered_items` | 发现的政策条目 |
| `policy_attachments` | 政策附件 |

### PolicyProfile 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `policy_id` | String | 业务 ID（如 `pol_xxx`） |
| `document_id` | String | FK → documents.document_id |
| `current_version_id` | String | 当前版本 ID |
| `source_id` | String | 数据来源 ID |
| `source_external_id` | String | 来源外部 ID |
| `policy_title` | String | 政策标题 |
| `short_title` | String | 简称 |
| `document_number` | String | 文号 |
| `document_type` | String | 文种 |
| `legal_level` | String | 效力层级 |
| `validity_status` | String | 有效状态 |
| `policy_orientation` | String | 政策方向 |
| `policy_intensity_score` | Float | 强度评分 |
| `policy_intensity_version` | String | 评分版本 |
| `primary_issuer_id` | String | 主发文机构 |
| `publish_date` | Date | 发布日期 |
| `issue_date` | Date | 发文日期 |
| `effective_date` | Date | 生效日期 |
| `expiry_date` | Date | 失效日期 |
| `repeal_date` | Date | 废止日期 |
| `geographic_scope` | String | 地域范围 |
| `is_jointly_issued` | Boolean | 是否联合发文 |
| `is_interpretation` | Boolean | 是否解读文件 |
| `is_draft` | Boolean | 是否征求意见稿 |
| `is_sample` | Boolean | 是否示例数据 |
| `manual_review_status` | String | 人工审核状态 |

---

## 人工审核流程

Policy Intelligence 的抽取结果均基于规则，可能存在误判。系统提供人工审核机制：

### 审核状态

| 状态 | 说明 |
|------|------|
| `unreviewed` | 未审核（默认） |
| `in_review` | 审核中 |
| `approved` | 已通过 |
| `rejected` | 已驳回 |
| `corrected` | 已修正 |

### 审核范围

以下字段支持人工审核和修正：

- **发文机构**（PolicyIssuerLink.verified）
- **分类标签**（PolicyClassification.verified）
- **政策关系**（PolicyRelation.verified）
- **强度评分**（可人工覆盖）

### 审核操作

1. 标记为需审核（confidence < 0.7 或自动标记）
2. 研究者查看原文和抽取结果
3. 确认（approved）或修正（corrected）
4. 修正后的结果标记 `verified = true`

---

## 时间线功能

### 时间线事件类型

| 事件类型 | 说明 |
|---------|------|
| `published` | 政策发布 |
| `effective` | 政策生效 |
| `amended` | 政策修订 |
| `repealed` | 政策废止 |
| `expired` | 政策失效 |
| `replaced` | 政策被替代 |
| `interpreted` | 发布解读 |

### 时间线查询

支持以下筛选条件：

- 日期范围
- 主题分类
- 发文机构
- 地域范围
- 政策方向

---

## 政策比较

### 比较类型

| 类型 | 说明 |
|------|------|
| `manual` | 手动选择两份政策进行比较 |
| `version_diff` | 同一政策的不同版本比较 |
| `relation_diff` | 有关系的两份政策比较 |

### 比较内容

- 元数据对比（发文机构、文号、日期等）
- 分类标签对比
- 强度评分对比
- 正文差异（基于 PolicyDiffService）

---

## 导出功能

### 导出格式

| 格式 | 说明 |
|------|------|
| JSON | 完整结构化数据 |
| CSV | 表格数据（适合 Excel） |

### 导出内容

- 政策元数据
- 发文机构列表
- 分类标签
- 强度评分及特征
- 政策关系
- 证据片段引用

---

## 免责声明

> EconEvidence Policy Intelligence 模块提供的所有政策分析结果（包括但不限于分类标签、强度评分、政策关系、有效状态判断等）均基于文本规则自动生成，仅供参考，不构成任何法律意见或政策解读。
>
> 政策的正式文本、效力状态和适用范围应以官方发布的原文为准。研究者在使用本系统分析结果时，应回到官方原文进行核验。
>
> 系统不保证政策收录的完整性、时效性和准确性。来源网站改版、政策更新等因素可能导致数据滞后或缺失。
