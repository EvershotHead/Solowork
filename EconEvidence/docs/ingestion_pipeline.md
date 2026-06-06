# 导入管线文档

## 概述

EconEvidence 的导入管线（Ingestion Pipeline）是系统的核心流程，负责将外部文件或 URL 转化为可检索、可追溯的结构化数据。管线包含 16 个步骤，每一步都有明确的输入、输出和错误处理。

## 入口

管线提供三个入口：

| 入口方法 | 输入 | 说明 |
|----------|------|------|
| `ingest_file()` | 文件路径 + 元数据 | 文件上传导入 |
| `ingest_url()` | URL + 元数据 | URL 导入 |
| `ingest_sample()` | 样本类型 | 示例数据导入 |

所有入口都会先创建一个 `IngestionJob` 记录来跟踪任务状态。

## 16 步流程详解

### 步骤 1: 验证文件扩展名和大小

- **进度**: 0.05
- **步骤名**: `validating`
- **操作**:
  - 检查文件扩展名是否在允许列表中（`.pdf`, `.md`, `.txt`, `.html`, `.htm`, `.csv`）
  - 检查文件大小是否超过限制（默认 100MB）
- **失败处理**: 抛出异常，任务标记为 `failed`

### 步骤 2: 计算文件哈希

- **进度**: 0.10
- **步骤名**: `hashing`
- **操作**: 使用 SHA-256 计算文件哈希值
- **用途**: 用于去重和来源追溯

### 步骤 3: 检查文件去重

- **进度**: 0.15
- **步骤名**: `checking_duplicates`
- **操作**: 查询 `document_versions` 表中是否存在相同 `file_hash`
- **结果**: 如果发现重复，添加警告信息，但继续处理（同一文件可能来自不同来源）

### 步骤 4: 保存原始文件

- **进度**: 0.20
- **步骤名**: `saving_original`
- **操作**: 通过 `StorageService.save_original()` 将文件保存到存储目录
- **路径**: `/app/storage/originals/{document_id}/{version_id}/{filename}`

### 步骤 5: 解析文档

- **进度**: 0.30
- **步骤名**: `parsing`
- **操作**: 根据文件扩展名选择解析器并解析文档
- **解析器**:
  - PDF → `PdfParser`（PyMuPDF）
  - Markdown → `MarkdownParser`
  - HTML → `HtmlParser`（BeautifulSoup4）
  - TXT → `TextParser`
  - CSV → `CsvParser`
- **输出**: `ParsedDocument` 对象（包含标题、文本、章节、页码等）
- **失败处理**: 无对应解析器时抛出异常

### 步骤 6: 计算内容哈希

- **进度**: 0.35
- **步骤名**: `computing_content_hash`
- **操作**: 对解析后的纯文本计算 SHA-256 哈希
- **用途**: 内容级别去重和版本比较

### 步骤 7: 创建或查找文档

- **进度**: 0.40
- **步骤名**: `creating_document`
- **操作**: 创建 `Document` 记录
- **字段**: 标题（优先使用用户指定标题，其次解析标题，最后文件名）、来源、类型、语言等
- **默认来源**: 如果未指定 `source_id`，使用 `src_manual`

### 步骤 8: 创建文档版本

- **进度**: 0.45
- **步骤名**: `creating_version`
- **操作**:
  - 保存解析结果 JSON（`StorageService.save_parsed()`）
  - 保存纯文本（`StorageService.save_text()`）
  - 创建 `DocumentVersion` 记录
  - 更新文档的 `current_version_id` 和 `content_status`
- **版本管理**: 新版本会自动将旧版本的 `is_current` 设为 `false`

### 步骤 9: 提取章节

- **进度**: 0.55
- **步骤名**: `creating_sections`
- **操作**: 使用 `SectionSplitter` 从解析结果中提取章节结构
- **输出**: 章节列表（标题、层级、排序、页码范围、文本内容）
- **树形结构**: 通过 `parent_section_id` 构建章节树

### 步骤 10: 创建章节记录

- 与步骤 9 同时完成
- 为每个章节创建 `DocumentSection` 记录
- 计算章节内容的哈希值

### 步骤 11: 生成文本块

- **进度**: 0.65
- **步骤名**: `creating_chunks`
- **操作**: 使用 `TextChunker` 将文档文本切分为固定大小的块
- **参数**: 默认块大小约 500 字符，重叠约 50 字符
- **输出**: 文本块列表（文本内容、Token 估算、页码、字符偏移）

### 步骤 12: 创建文本块记录

- 与步骤 11 同时完成
- 为每个文本块创建 `DocumentChunk` 记录
- 关联到对应的章节

### 步骤 13: 创建证据片段

- **进度**: 0.75
- **步骤名**: `creating_evidence`
- **操作**: 为每个文本块创建一个 `EvidenceSpan` 记录
- **内容**:
  - 引用原文（文本块内容）
  - 前后上下文（从章节文本中提取）
  - 页码和字符偏移
  - 证据类型默认为 `text_segment`
  - 提取方法默认为 `parser`

### 步骤 14: 创建来源追溯记录

- **进度**: 0.85
- **步骤名**: `creating_provenance`
- **操作**: 创建 `ProvenanceRecord` 记录
- **内容**:
  - 资源类型和 ID
  - 数据源信息
  - 获取方式和时间
  - 解析器名称和版本
  - 输入/输出哈希
  - 父资源 ID
  - 操作类型

### 步骤 15: 更新任务状态

- **进度**: 0.95
- **步骤名**: `finalizing`
- **操作**:
  - 将文档 `processing_status` 更新为 `completed`
  - 将任务状态更新为 `completed`
  - 记录完成时间和进度 1.0

### 步骤 16: 返回结果

- **输出**:
  ```json
  {
    "document_id": "doc_xxx",
    "version_id": "ver_xxx",
    "warnings": [],
    "section_count": 5,
    "chunk_count": 12
  }
  ```

## URL 导入流程

URL 导入（`UrlIngestor`）在步骤 1-4 有所不同：

1. **验证 URL**: 检查 URL 格式，可选遵守 robots.txt
2. **获取内容**: HTTP GET 请求，设置超时和大小限制
3. **内容类型检测**: 根据响应 Content-Type 选择处理方式
4. **保存内容**: 将获取的内容保存为临时文件

后续步骤与文件导入相同（步骤 5-16）。

## 示例数据导入

示例数据导入（`ingest_sample()`）支持三种类型：

| 类型 | 说明 | 文档类型 |
|------|------|----------|
| `policy` | 示例政策文件 | `policy` |
| `annual_report` | 示例年度报告 | `annual_report` |
| `academic_paper` | 示例学术论文 | `academic_paper` |
| `all` | 导入以上全部 | — |

示例数据会自动标记 `is_sample = true`。

## 失败处理

### 任务级别

- 任何步骤抛出异常时，整个事务回滚
- 任务状态标记为 `failed`
- 错误信息记录到 `error_message` 字段
- 不抛出异常给调用方，而是返回包含 `error` 的结果字典

### 警告级别

- 文件哈希重复（不阻断流程）
- 解析器产生的警告（如 PDF 部分页面无法解析）
- 警告信息记录到 `warnings_json` 字段

## 版本控制

### 新版本创建

当同一文档被重新导入时：

1. 旧版本的 `is_current` 设为 `false`
2. 创建新版本，`is_current` 设为 `true`
3. 文档的 `current_version_id` 更新为新版本 ID
4. 版本号自增

### 重新处理

`reprocess_version()` 方法允许对已有文档重新解析：

1. 获取当前版本的原始文件路径
2. 创建新的导入任务
3. 使用 `FileIngestor` 重新处理
4. 生成新版本

## 进度跟踪

每个步骤都会更新 `IngestionJob` 的进度信息：

| 步骤 | 进度 | 步骤名 |
|------|------|--------|
| 验证 | 0.05 | validating |
| 哈希 | 0.10 | hashing |
| 去重检查 | 0.15 | checking_duplicates |
| 保存原始 | 0.20 | saving_original |
| 解析 | 0.30 | parsing |
| 内容哈希 | 0.35 | computing_content_hash |
| 创建文档 | 0.40 | creating_document |
| 创建版本 | 0.45 | creating_version |
| 创建章节 | 0.55 | creating_sections |
| 创建文本块 | 0.65 | creating_chunks |
| 创建证据 | 0.75 | creating_evidence |
| 创建追溯 | 0.85 | creating_provenance |
| 完成 | 0.95 | finalizing |
