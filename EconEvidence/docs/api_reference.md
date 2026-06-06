# API 参考文档

## 基础信息

- **Base URL**: `http://localhost:8000/api/v1`
- **API 文档**: `http://localhost:8000/docs`（Swagger UI）
- **内容类型**: `application/json`
- **认证**: Phase 1 无认证（开发模式）

## 通用响应格式

### 分页响应

```json
{
  "total": 100,
  "page": 1,
  "page_size": 20,
  "items": [...]
}
```

### 错误响应

```json
{
  "error": "ERROR_CODE",
  "message": "错误描述",
  "details": {}
}
```

---

## 健康检查

### GET /health/health

基本存活检查。

**响应**:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### GET /health/readiness

就绪检查，验证数据库和存储是否可用。

**响应**:
```json
{
  "status": "ready",
  "database": true,
  "storage": true
}
```

---

## 数据源管理

### GET /sources

列出所有数据源。

**查询参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `source_type` | string | 否 | 按类型过滤 |

**响应**: `list[SourceResponse]`

```json
[
  {
    "source_id": "src_gov_cn",
    "name": "中国政府网",
    "display_name": "中华人民共和国中央人民政府",
    "source_type": "government",
    "base_url": "https://www.gov.cn",
    "description": "国务院政策文件",
    "acquisition_method": "public_web",
    "access_level": "public",
    "fulltext_policy": "available",
    "redistribution_policy": "attribution_required",
    "terms_url": null,
    "robots_status": null,
    "rate_limit_per_minute": null,
    "enabled": true,
    "metadata_json": null,
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T00:00:00Z"
  }
]
```

### POST /sources

创建新数据源。

**请求体**: `SourceCreate`
```json
{
  "name": "src_gov_cn",
  "display_name": "中华人民共和国中央人民政府",
  "source_type": "government",
  "base_url": "https://www.gov.cn",
  "description": "国务院政策文件",
  "acquisition_method": "public_web",
  "access_level": "public",
  "fulltext_policy": "available",
  "redistribution_policy": "attribution_required",
  "enabled": true
}
```

**响应**: `SourceResponse`（201 Created）

### GET /sources/{source_id}

获取指定数据源详情。

**响应**: `SourceResponse`

### PATCH /sources/{source_id}

部分更新数据源。

**请求体**: `SourceUpdate`（所有字段可选）
```json
{
  "enabled": false,
  "rate_limit_per_minute": 30
}
```

**响应**: `SourceResponse`

### POST /sources/{source_id}/test

测试数据源连通性。

**响应**: `SourceTestResult`
```json
{
  "source_id": "src_gov_cn",
  "accessible": true,
  "status_code": 200,
  "content_type": "text/html",
  "latency_ms": 150,
  "error": null,
  "enabled": true
}
```

---

## 文档管理

### GET /documents

列出文档，支持过滤和分页。

**查询参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `document_type` | string | 否 | 按文档类型过滤 |
| `source_id` | string | 否 | 按数据源过滤 |
| `processing_status` | string | 否 | 按处理状态过滤 |
| `access_policy` | string | 否 | 按访问策略过滤 |
| `language` | string | 否 | 按语言过滤 |
| `is_sample` | boolean | 否 | 是否示例数据 |
| `query` | string | 否 | 标题搜索 |
| `page` | integer | 否 | 页码（默认 1） |
| `page_size` | integer | 否 | 每页条数（默认 20，最大 100） |

**响应**: `DocumentListResponse`
```json
{
  "total": 50,
  "page": 1,
  "page_size": 20,
  "items": [
    {
      "document_id": "doc_xxx",
      "source_id": "src_gov_cn",
      "canonical_title": "关于加强经济监测预警的通知",
      "document_type": "policy",
      "language": "zh",
      "processing_status": "completed",
      "is_sample": false,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

### GET /documents/{document_id}

获取文档详情，包含版本和章节信息。

**响应**: `DocumentDetailResponse`
```json
{
  "document_id": "doc_xxx",
  "source_id": "src_gov_cn",
  "canonical_title": "关于加强经济监测预警的通知",
  "document_type": "policy",
  "language": "zh",
  "issuer": "国务院",
  "publish_date": "2024-01-01",
  "processing_status": "completed",
  "content_status": "full_text",
  "current_version": {
    "version_id": "ver_xxx",
    "version_number": 1,
    "is_current": true,
    "page_count": 5,
    "word_count": 2000
  },
  "versions": [...],
  "sections": [...]
}
```

### GET /documents/{document_id}/versions

列出文档所有版本。

**响应**: `list[DocumentVersionResponse]`

### GET /documents/{document_id}/sections

列出文档所有章节。

**响应**: `list[DocumentSectionResponse]`

### GET /documents/{document_id}/chunks

列出文档所有文本块。

**响应**: `list[DocumentChunkResponse]`

### GET /documents/{document_id}/entities

列出文档关联的实体提及。

**查询参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | 否 | 页码 |
| `page_size` | integer | 否 | 每页条数 |

**响应**: `EntityMentionListResponse`

### DELETE /documents/{document_id}

软删除文档。

**响应**: 204 No Content

### POST /documents/{document_id}/reprocess

重新处理文档（重新解析和索引）。

**响应**: `DocumentResponse`

---

## 导入

### POST /ingestion/files

上传文件进行导入。

**请求**: `multipart/form-data`
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file` | File | 是 | 上传的文件 |
| `source_id` | string | 否 | 关联数据源 ID |
| `document_type` | string | 否 | 文档类型 |
| `title` | string | 否 | 文档标题 |
| `access_policy` | string | 否 | 访问策略（默认 public） |
| `tags` | string | 否 | 标签（逗号分隔） |

**响应**: `FileUploadResponse`（201 Created）
```json
{
  "job_id": "job_xxx",
  "status": "processing",
  "file_name": "report.pdf"
}
```

### POST /ingestion/url

从 URL 导入文档。

**请求体**: `UrlImportRequest`
```json
{
  "url": "https://example.com/article.html",
  "source_id": "src_xxx",
  "document_type": "webpage",
  "access_policy": "public",
  "respect_robots": true
}
```

**响应**: `UrlImportResponse`（201 Created）
```json
{
  "job_id": "job_xxx",
  "status": "processing",
  "url": "https://example.com/article.html"
}
```

### POST /ingestion/samples

导入示例数据。

**请求体**: `SampleImportRequest`
```json
{
  "sample_type": "all"
}
```

**sample_type 可选值**: `policy`, `annual_report`, `academic_paper`, `all`

**响应**: `SampleImportResponse`（201 Created）
```json
{
  "job_ids": ["job_xxx", "job_yyy", "job_zzz"],
  "status": "processing"
}
```

### GET /ingestion/jobs

列出导入任务。

**查询参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `status` | string | 否 | 按状态过滤 |
| `source_id` | string | 否 | 按数据源过滤 |
| `page` | integer | 否 | 页码 |
| `page_size` | integer | 否 | 每页条数 |

**响应**: `IngestionJobListResponse`

### GET /ingestion/jobs/{job_id}

获取导入任务详情。

**响应**: `IngestionJobResponse`
```json
{
  "job_id": "job_xxx",
  "job_type": "file_upload",
  "status": "completed",
  "current_step": "completed",
  "progress": 1.0,
  "result_document_id": "doc_xxx",
  "result_version_id": "ver_xxx",
  "started_at": "2024-01-01T00:00:00Z",
  "completed_at": "2024-01-01T00:00:05Z"
}
```

---

## 检索

### POST /search

搜索文档。

**请求体**: `SearchRequest`
```json
{
  "query": "货币政策传导机制",
  "mode": "hybrid",
  "document_types": ["policy", "academic_paper"],
  "source_ids": null,
  "entity_types": null,
  "date_from": null,
  "date_to": null,
  "top_k": 20
}
```

**mode 可选值**: `keyword`, `semantic`, `hybrid`

**响应**: `SearchResponse`
```json
{
  "query": "货币政策传导机制",
  "mode": "hybrid",
  "total": 5,
  "results": [
    {
      "document_id": "doc_xxx",
      "version_id": "ver_xxx",
      "chunk_id": "chk_xxx",
      "evidence_id": "evi_xxx",
      "title": "中国货币政策传导机制研究",
      "document_type": "academic_paper",
      "source_name": null,
      "publish_date": null,
      "score": 0.85,
      "snippet": "本文基于2010-2023年季度数据...",
      "page_number": 1,
      "section_title": "摘要",
      "source_url": null,
      "entities": [
        {"entity_id": "ent_xxx", "name": "货币政策", "type": "economic_indicator"}
      ]
    }
  ],
  "warnings": []
}
```

### GET /search/suggestions

获取搜索建议。

**查询参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `query` | string | 是 | 搜索文本 |
| `limit` | integer | 否 | 返回数量（默认 10，最大 50） |

**响应**: `list[SearchSuggestion]`
```json
[
  {"query": "货币政策传导机制", "count": 3},
  {"query": "货币政策工具", "count": 2}
]
```

---

## 证据

### GET /evidence/{evidence_id}

获取证据详情，包含文档信息和位置。

**响应**: `EvidenceResponse`
```json
{
  "evidence_id": "evi_xxx",
  "document_id": "doc_xxx",
  "version_id": "ver_xxx",
  "section_id": "sec_xxx",
  "chunk_id": "chk_xxx",
  "page_number": 1,
  "quoted_text": "建立覆盖主要经济指标的监测体系",
  "context_before": "第三条",
  "context_after": "包括但不限于",
  "evidence_type": "text_segment",
  "extraction_method": "parser",
  "confidence": 1.0,
  "verified": false,
  "title": "关于加强经济监测预警的通知",
  "section_title": "第二章 监测体系"
}
```

### POST /evidence

手动创建证据片段。

**请求体**: `EvidenceCreate`
```json
{
  "document_id": "doc_xxx",
  "version_id": "ver_xxx",
  "section_id": "sec_xxx",
  "quoted_text": "关键引用文本",
  "evidence_type": "citation",
  "page_number": 5
}
```

**响应**: `EvidenceResponse`（201 Created）

### PATCH /evidence/{evidence_id}

更新证据（如标记已核验）。

**请求体**: `EvidenceUpdate`
```json
{
  "verified": true,
  "metadata_json": {"reviewer": "user1"}
}
```

**响应**: `EvidenceResponse`

---

## 实体

### GET /entities

列出实体。

**查询参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `entity_type` | string | 否 | 按实体类型过滤 |
| `query` | string | 否 | 名称搜索 |
| `page` | integer | 否 | 页码 |
| `page_size` | integer | 否 | 每页条数 |

**响应**: `EntityListResponse`
```json
{
  "total": 30,
  "page": 1,
  "page_size": 20,
  "items": [
    {
      "entity_id": "ent_xxx",
      "canonical_name": "中国人民银行",
      "entity_type": "government_agency",
      "normalized_name": "中国人民银行",
      "mention_count": 15,
      "document_count": 8
    }
  ]
}
```

### GET /entities/{entity_id}

获取实体详情。

**响应**: `EntityResponse`

### GET /entities/{entity_id}/mentions

获取实体的提及记录。

**查询参数**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `page` | integer | 否 | 页码 |
| `page_size` | integer | 否 | 每页条数 |

**响应**: `EntityMentionListResponse`

---

## 仪表盘

### GET /dashboard/summary

获取仪表盘汇总统计。

**响应**: `DashboardSummary`
```json
{
  "total_documents": 50,
  "parsed_documents": 45,
  "processing_jobs": 2,
  "failed_jobs": 1,
  "source_count": 5,
  "evidence_count": 200,
  "entity_count": 80
}
```

---

## 设置

### GET /settings

获取非敏感应用设置。

**响应**: `AppSettingsResponse`
```json
{
  "app_name": "EconEvidence",
  "app_env": "development",
  "api_v1_prefix": "/api/v1",
  "max_upload_size_mb": 100,
  "allowed_upload_extensions": [".pdf", ".md", ".txt", ".html", ".htm", ".csv"],
  "semantic_search_provider": "tfidf",
  "url_import_timeout_seconds": 20,
  "url_import_max_size_mb": 20
}
```
