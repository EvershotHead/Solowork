# 政策元数据抽取文档

## 概述

Policy Intelligence 的元数据抽取模块负责从政策文本中自动提取结构化元数据，包括发文机构、文号、日期、文种、效力层级、有效状态和政策方向。所有抽取结果均绑定到 EvidenceSpan，确保可追溯。

`PolicyMetadataExtractor` 是编排器，依次调用各子抽取器并合并结果：

```
PolicyMetadataExtractor.extract_all()
    ├── 1. IssuerExtractor.extract_issuers()
    ├── 2. DocumentNumberExtractor.extract()
    ├── 3. DateExtractor.extract_dates()
    ├── 4. DocumentTypeExtractor.extract()
    └── 5. ValidityService.determine_validity()
```

---

## 发文机构识别

### 单一发文

从政策文本中识别发文机构，匹配 `data/dictionaries/policy_issuers.json` 中的机构词典。

**识别流程**：

1. 从文本头部提取发文机构文本
2. 与词典中的 `canonical_name`、`short_name`、`aliases` 进行匹配
3. 匹配成功则创建 `PolicyIssuerLink` 记录
4. 未匹配的机构文本保留为原始文本

**示例**：

```
原文：各省、自治区、直辖市人民政府，国务院各部委、各直属机构：
识别结果：国务院（canonical_name），role=primary
```

### 联合发文

当政策由多个机构联合发布时，系统识别所有发文机构并标记角色：

| 角色 | 说明 |
|------|------|
| `primary` | 主发文机构（排名第一） |
| `joint` | 联合发文机构 |

**识别标志**：

- 多个机构名称以"、"分隔
- 机构名称前有"联合发文"、"会同"等关键词
- `PolicyProfile.is_jointly_issued = true`

**示例**：

```
原文：国家发展和改革委员会、财政部、中国人民银行关于...
识别结果：
  - 国家发展和改革委员会（primary）
  - 财政部（joint）
  - 中国人民银行（joint）
```

### 机构数据

`PolicyIssuer` 表存储发文机构信息：

| 字段 | 说明 |
|------|------|
| `issuer_id` | 业务 ID |
| `canonical_name` | 标准名称 |
| `short_name` | 简称 |
| `issuer_type` | 机构类型（ministry / central_bank / government / regulatory_commission / bureau / other） |
| `administrative_level` | 行政级别（central / provincial / municipal / other / unknown） |
| `parent_issuer_id` | 上级机构 ID |
| `aliases_json` | 别名列表 |
| `region_code` | 地区编码 |
| `official_url` | 官方网站 |

---

## 文号识别与标准化

### 识别规则

从政策文本中识别发文字号，支持以下格式：

| 格式 | 示例 |
|------|------|
| 标准格式 | 国发〔2024〕15号 |
| 括号变体 | 国发[2024]15号、国发（2024）15号 |
| 简写格式 | 发改〔2024〕123号 |

### 标准化处理

1. 统一使用六角括号 `〔〕`
2. 提取发文机关简称、年份、序号
3. 生成标准化文号字符串

**示例**：

```
原始：国发[2024]15号
标准化：国发〔2024〕15号
解析：{ prefix: "国发", year: 2024, number: 15 }
```

### 文号前缀映射

文号前缀对应发文机构：

| 前缀 | 机构 |
|------|------|
| 国发 | 国务院 |
| 国办发 | 国务院办公厅 |
| 发改 | 国家发改委 |
| 财 | 财政部 |
| 银发 | 中国人民银行 |
| 商 | 商务部 |
| 工信部 | 工信部 |

---

## 日期识别

### 支持的日期类型

系统识别以下 6 种日期类型：

| 类型 | 说明 | 示例 |
|------|------|------|
| `publish_date` | 发布日期 | 2024年3月15日 |
| `issue_date` | 发文日期 | 2024年3月10日 |
| `effective_date` | 生效日期 | 自2024年5月1日起施行 |
| `expiry_date` | 失效日期 | 本办法有效期至2026年12月31日 |
| `repeal_date` | 废止日期 | 自本决定发布之日起废止 |
| `reference_date` | 引用日期 | 文本中引用的其他日期 |

### 识别模式

**中文日期格式**：

```
2024年1月15日
2024年3月
2024年
```

**数字日期格式**：

```
2024-01-15
2024/01/15
20240115
```

**相对日期格式**：

```
自发布之日起
自公布之日起30日内
自2024年5月1日起施行
本办法自2025年1月1日起废止
```

### 日期优先级

当文本中出现多个日期时，按以下优先级确定 `publish_date`：

1. 明确标注"发布日期"的日期
2. 文首或文末的日期
3. 文号中的年份对应的日期

---

## 文种识别

### 支持的文种

| 文种 | 说明 | 典型标题模式 |
|------|------|-------------|
| `law` | 法律 | 《XXX法》 |
| `regulation` | 行政法规 | 《XXX条例》 |
| `rule` | 部门规章 | 《XXX规定》、《XXX办法》 |
| `opinion` | 意见 | 关于XXX的意见 |
| `notice` | 通知 | 关于XXX的通知 |
| `decision` | 决定 | 关于XXX的决定 |
| `plan` | 规划/方案 | XXX规划、XXX方案 |
| `reply` | 批复 | 关于XXX的批复 |
| `letter` | 函 | 关于XXX的函 |
| `interpretation` | 解读 | XXX解读 |
| `draft` | 征求意见稿 | XXX（征求意见稿） |
| `guideline` | 指导意见/指引 | XXX指引、XXX指南 |
| `standard` | 标准 | XXX标准 |
| `other` | 其他 | — |

### 识别依据

1. **标题关键词**：标题中包含"通知"、"意见"等文种关键词
2. **文号前缀**：不同文号前缀对应不同文种
3. **发文机构类型**：不同机构发布的文种偏好不同

---

## 效力层级

### 层级划分

| 层级 | 编码 | 说明 |
|------|------|------|
| 宪法 | `constitution` | 国家根本大法 |
| 法律 | `law` | 全国人大及其常委会制定 |
| 行政法规 | `administrative_regulation` | 国务院制定 |
| 部门规章 | `department_rule` | 各部委制定 |
| 地方性法规 | `local_regulation` | 地方人大制定 |
| 国务院文件 | `state_council_document` | 国务院发布的文件 |
| 部门文件 | `department_document` | 各部委发布的文件 |
| 地方政府文件 | `local_government_document` | 地方政府发布的文件 |
| 规范性文件 | `normative_document` | 一般规范性文件 |
| 其他 | `unknown` | 无法判断 |

### 判断依据

1. 发文机构类型 + 文种组合判断
2. 文号前缀辅助判断
3. 标题中的关键词线索

---

## 有效状态

### 状态类型

| 状态 | 编码 | 说明 |
|------|------|------|
| 有效 | `effective` | 政策当前有效 |
| 尚未生效 | `not_yet_effective` | 已发布但尚未到生效日期 |
| 已失效 | `expired` | 已过失效日期 |
| 已废止 | `repealed` | 被后续政策明确废止 |
| 部分失效 | `partially_effective` | 部分条款失效 |
| 未知 | `unknown` | 无法判断 |

### 判断逻辑

1. **已废止**：文本中包含"废止"、"同时废止"等关键词，或存在 `repeals` 类型的政策关系
2. **尚未生效**：当前日期早于 `effective_date`
3. **已失效**：当前日期晚于 `expiry_date`
4. **有效**：以上条件均不满足
5. **未知**：缺少日期信息且无废止关系

---

## 政策方向判断

### 方向类型

| 方向 | 编码 | 说明 |
|------|------|------|
| 支持性 | `supportive` | 鼓励、扶持、促进 |
| 限制性 | `restrictive` | 限制、禁止、管控 |
| 中性 | `neutral` | 规范、指导、通知 |
| 混合 | `mixed` | 同时包含支持和限制条款 |
| 未知 | `unknown` | 无法判断 |

### 判断依据

基于 `OrientationService` 的关键词匹配：

- **支持性关键词**：鼓励、支持、促进、扶持、推动、加快、扩大、优化、提升
- **限制性关键词**：限制、禁止、严禁、不得、控制、压缩、淘汰、取缔
- 混合出现时标记为 `mixed`

---

## EvidenceSpan 绑定

### 绑定原则

每个抽取结果都绑定到对应的 EvidenceSpan，确保可追溯：

1. **发文机构**：绑定到包含机构名称的文本片段
2. **文号**：绑定到包含文号的文本片段
3. **日期**：绑定到包含日期的文本片段
4. **分类标签**：绑定到包含匹配关键词的文本片段
5. **强度特征**：绑定到包含特征关键词的文本片段

### 绑定方式

通过 `evidence_ids_json` 字段存储关联的证据 ID 列表：

```json
{
    "evidence_ids": ["evi_abc123", "evi_def456"]
}
```

### 追溯链路

```
抽取结果 → evidence_ids_json → EvidenceSpan → DocumentChunk → DocumentSection → Document
```

用户可以在界面上点击任何抽取结果，查看原文中的对应片段及其上下文。
