# 政策版本与关系文档

## 概述

政策文件之间存在丰富的版本和关联关系。Policy Intelligence 通过 `PolicyRelation` 模型记录政策间的关系，支持政策演变追踪和版本比较。

---

## DocumentVersion 与 PolicyProfile 关系

### 关系模型

```
Document ──1:N──▶ DocumentVersion
    │
    └──1:1──▶ PolicyProfile
                   │
                   ├──1:N──▶ PolicyIssuerLink
                   ├──1:N──▶ PolicyClassification
                   ├──1:N──▶ PolicyRelation (as source)
                   └──1:N──▶ PolicyRelation (as target)
```

### 版本管理

- 每个 Document 可以有多个 DocumentVersion
- PolicyProfile 通过 `current_version_id` 指向当前版本
- 新版本导入时，旧版本的 `is_current` 自动设为 `false`
- PolicyProfile 的元数据始终基于当前版本

### 版本更新场景

| 场景 | 处理方式 |
|------|---------|
| 同一文件重新导入 | 创建新版本，更新 current_version_id |
| 政策修订版发布 | 创建新 PolicyProfile，建立 amends 关系 |
| 征求意见稿 → 正式稿 | 创建新 PolicyProfile，建立 draft_of 关系 |

---

## 政策关系类型

系统支持以下 16 种政策关系类型：

### 实施关系

| 关系类型 | 编码 | 说明 | 示例 |
|---------|------|------|------|
| 贯彻实施 | `implements` | A 贯彻实施 B | 实施意见贯彻上位法 |
| 依据制定 | `based_on` | A 依据 B 制定 | 根据《XXX法》制定本办法 |

### 修订关系

| 关系类型 | 编码 | 说明 | 示例 |
|---------|------|------|------|
| 修订 | `amends` | A 修订 B | 对《XXX》进行修订 |
| 被修订 | `amended_by` | A 被 B 修订 | — |

### 废止关系

| 关系类型 | 编码 | 说明 | 示例 |
|---------|------|------|------|
| 废止 | `repeals` | A 废止 B | 《XXX》同时废止 |
| 被废止 | `repealed_by` | A 被 B 废止 | — |

### 替代关系

| 关系类型 | 编码 | 说明 | 示例 |
|---------|------|------|------|
| 替代 | `replaces` | A 替代 B | 本通知自实施之日起替代《XXX》 |
| 被替代 | `replaced_by` | A 被 B 替代 | — |

### 解释关系

| 关系类型 | 编码 | 说明 | 示例 |
|---------|------|------|------|
| 解释 | `interprets` | A 解释 B | 现就《XXX》作如下解释 |
| 被解释 | `interpreted_by` | A 被 B 解释 | — |

### 版本关系

| 关系类型 | 编码 | 说明 | 示例 |
|---------|------|------|------|
| 征求意见稿 | `draft_of` | A 是 B 的征求意见稿 | 《XXX》（征求意见稿） |
| 正式稿 | `final_of` | A 是 B 的正式稿 | — |

### 引用关系

| 关系类型 | 编码 | 说明 | 示例 |
|---------|------|------|------|
| 引用 | `references` | A 引用 B | 依据《XXX》的有关规定 |
| 被引用 | `referenced_by` | A 被 B 引用 | — |

### 补充关系

| 关系类型 | 编码 | 说明 | 示例 |
|---------|------|------|------|
| 补充 | `supplements` | A 补充 B | 就《XXX》有关事项补充通知 |
| 被补充 | `supplemented_by` | A 被 B 补充 | — |

---

## Draft / Final 关系

### 识别规则

系统通过以下方式识别征求意见稿与正式稿的关系：

1. **标题关键词**：标题中包含"征求意见稿"
2. **文本关键词**：正文中包含"征求意见"、"公开征求意见"等

### 处理流程

1. 发现征求意见稿时，标记 `is_draft = true`
2. 提取去除"征求意见稿"后的标题
3. 尝试匹配同标题的正式稿
4. 如果匹配成功，创建 `draft_of` 关系

### 示例

```
征求意见稿：《关于XXX的实施意见》（征求意见稿）
正式稿：《关于XXX的实施意见》
关系：draft_of
```

---

## Amendment 关系

### 识别模式

系统通过正则表达式从政策文本中提取修订关系：

| 模式 | 关系类型 | 置信度 |
|------|---------|--------|
| 根据《XXX》制定 | implements | 0.8 |
| 对《XXX》进行修订 | amends | 0.85 |
| 《XXX》同时废止 | repeals | 0.85 |
| 本通知自实施之日起替代《XXX》 | replaces | 0.8 |
| 现就《XXX》作如下解释 | interprets | 0.85 |
| 征求意见稿 | draft_of | 0.6 |

### 解析流程

1. 使用正则表达式扫描政策全文
2. 提取被引用的政策标题
3. 尝试从引用文本中提取文号
4. 在本地数据库中查找匹配的政策
5. 创建 PolicyRelation 记录

---

## Replacement 关系

### 替代 vs 废止

| 情况 | 关系类型 | 说明 |
|------|---------|------|
| 新政策明确替代旧政策 | `replaces` | 旧政策被新政策替代 |
| 新政策明确废止旧政策 | `repeals` | 旧政策被废止 |
| 新政策未提及旧政策 | 无关系 | 需人工判断 |

### 自动识别

系统通过文本模式自动识别替代关系：

```
"本通知自实施之日起替代《XXX》"
"本决定自实施之日起替代《XXX》"
"本规定自实施之日起替代《XXX》"
```

---

## Diff 比较

### 比较类型

| 类型 | 编码 | 说明 |
|------|------|------|
| 手动比较 | `manual` | 用户选择两份政策进行比较 |
| 版本比较 | `version_diff` | 同一政策的不同版本比较 |
| 关联比较 | `relation_diff` | 有关系的两份政策比较 |

### 比较内容

`PolicyDiffService` 提供以下比较维度：

1. **元数据对比**：发文机构、文号、日期、效力层级等
2. **分类标签对比**：主题、工具、目标等分类差异
3. **强度评分对比**：各特征评分差异
4. **正文差异**：基于文本块级别的差异检测

### 比较结果存储

比较结果存储在 `policy_comparisons` 表中：

| 字段 | 说明 |
|------|------|
| `comparison_id` | 比较 ID |
| `left_policy_id` | 左侧政策 ID |
| `right_policy_id` | 右侧政策 ID |
| `left_version_id` | 左侧版本 ID |
| `right_version_id` | 右侧版本 ID |
| `comparison_type` | 比较类型 |
| `summary_json` | 比较摘要 |
| `diff_path` | 差异文件路径 |

---

## Unresolved Reference

### 什么是未解析引用

当系统从政策文本中提取到对其他政策的引用，但无法在本地数据库中找到对应政策时，该引用标记为"未解析"（unresolved）。

### 解析策略

系统按以下优先级尝试解析引用：

1. **精确标题匹配**：`policy_title == referenced_title`
2. **文号匹配**：`document_number ILIKE referenced_document_number`
3. **模糊标题匹配**：`policy_title ILIKE %referenced_title%`

### 解析状态

| 状态 | 编码 | 说明 |
|------|------|------|
| 已解析 | `resolved` | 找到了目标政策 |
| 未解析 | `unresolved` | 未找到目标政策 |
| 需审核 | `needs_review` | 低置信度匹配，需人工确认 |

### 处理未解析引用

1. 保留引用信息（标题、文号、原文）
2. 标记 `resolution_status = unresolved`
3. 研究者可以：
   - 手动导入被引用的政策
   - 手动创建关联关系
   - 忽略该引用

### PolicyRelation 中的未解析引用

```json
{
    "relation_type": "implements",
    "referenced_title": "关于XXX的若干意见",
    "referenced_document_number": "国发〔2023〕10号",
    "raw_text": "根据《关于XXX的若干意见》制定本实施方案",
    "confidence": 0.8,
    "resolution_status": "unresolved",
    "target_policy_id": null,
    "needs_review": false
}
```

当被引用政策后续被导入系统时，可以重新运行解析流程，将未解析引用更新为已解析。
