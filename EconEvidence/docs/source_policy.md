# 数据来源策略文档

## 概述

EconEvidence 严格遵守数据来源合规原则，仅处理用户有权访问的公开资料和私有文件。本文档定义了允许的数据来源类型、获取方式、访问策略和合规边界。

## 核心原则

1. **合法性**: 所有数据获取方式必须合法、公开且经用户授权
2. **可追溯性**: 所有数据必须记录来源、获取方式和时间
3. **尊重访问控制**: 不绕过任何形式的访问限制
4. **用户责任**: 用户需确保其导入和处理的资料具有合法访问权限

## 允许的数据来源类型

| 来源类型 | 说明 | 示例 |
|----------|------|------|
| `government` | 政府公开信息 | 国务院文件、统计局数据 |
| `academic` | 学术资源 | 开放获取论文、预印本 |
| `news` | 新闻媒体 | 公开新闻报道 |
| `financial` | 金融数据 | 公开市场数据 |
| `regulatory` | 监管信息 | 证监会公告、交易所规则 |
| `corporate` | 企业信息 | 上市公司公告 |
| `international` | 国际组织 | IMF、世界银行公开报告 |
| `other` | 其他 | 用户自有文档 |

## 允许的获取方式

| 方式 | 说明 |
|------|------|
| `public_api` | 公开 API 接口 |
| `public_web` | 公开网页 |
| `rss` | RSS 订阅 |
| `sitemap` | 站点地图 |
| `manual_upload` | 手动上传 |
| `url_import` | URL 导入 |
| `licensed_api` | 已授权 API |
| `local_import` | 本地导入 |
| `sample` | 示例数据 |

## 禁止的获取方式

以下获取方式**严格禁止**，系统不会提供相关功能：

| 方式 | 说明 |
|------|------|
| `bypass_paywall` | 绕过付费墙 |
| `bypass_captcha` | 绕过验证码 |
| `auto_login` | 自动登录（未经授权） |
| `scrape_restricted` | 抓取受限内容 |
| `unauthorized_download` | 未授权下载 |

## 访问级别策略

| 级别 | 说明 | 处理方式 |
|------|------|----------|
| `public` | 完全公开 | 可自由导入和处理 |
| `open_access` | 开放获取 | 遵循开放获取许可 |
| `restricted` | 受限访问 | 仅用户有权访问时可导入 |
| `private` | 私有 | 仅用户自有文件 |
| `licensed` | 已授权 | 需持有有效许可 |

## 全文获取策略

| 策略 | 说明 |
|------|------|
| `available` | 全文可获取 |
| `partial` | 部分可获取（如摘要+部分正文） |
| `unavailable` | 全文不可获取（仅保存元数据和链接） |
| `link_only` | 仅保存链接，不保存内容 |

## 再分发策略

| 策略 | 说明 |
|------|------|
| `open` | 可自由再分发 |
| `attribution_required` | 需注明出处 |
| `non_commercial` | 仅限非商业用途 |
| `no_redistribution` | 禁止再分发 |
| `unknown` | 未知（需用户确认） |

## 合规验证

系统通过 `SourcePolicyValidator` 对数据源进行合规检查：

### 创建数据源时

1. 检查 `acquisition_method` 是否在允许列表中
2. 检查 `acquisition_method` 是否在禁止列表中
3. 验证 `access_level` 是否为有效值
4. 验证 `fulltext_policy` 是否为有效值
5. 验证 `redistribution_policy`（如提供）是否为有效值

### 合规通知

系统在相关界面显示合规提示：

> EconEvidence 仅处理公开资料、开放获取资料和用户有权访问的材料。请勿配置绕过登录、付费墙或访问限制的采集方式。

## URL 导入策略

### 允许的 URL 导入

- 公开可访问的网页
- 不需要登录即可查看的内容
- 不需要付费即可获取的内容
- robots.txt 允许抓取的页面

### 禁止的 URL 导入

- 需要登录才能访问的页面
- 付费墙后的内容
- 需要绕过验证码的页面
- robots.txt 禁止抓取的页面（当 `respect_robots=true` 时）

### URL 导入参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `URL_IMPORT_TIMEOUT_SECONDS` | 20 | 请求超时时间 |
| `URL_IMPORT_MAX_SIZE_MB` | 20 | 最大内容大小 |
| `URL_IMPORT_USER_AGENT` | EconEvidence/0.1 | User-Agent 标识 |
| `respect_robots` | true | 是否遵守 robots.txt |

## 商业数据库边界

EconEvidence **不是**以下商业数据库/终端的替代品：

| 产品 | 类型 | 边界说明 |
|------|------|----------|
| Wind 终端 | 金融数据终端 | 不提供 Wind 专有数据的采集功能 |
| Choice | 金融数据终端 | 不提供 Choice 专有数据的采集功能 |
| 同花顺 iFinD | 金融数据终端 | 不提供 iFinD 专有数据的采集功能 |
| 知网 (CNKI) | 学术数据库 | 不提供绕过知网付费墙的功能 |
| 万方数据 | 学术数据库 | 不提供绕过万方付费墙的功能 |
| 维普资讯 | 学术数据库 | 不提供绕过维普付费墙的功能 |

### 用户自有授权内容

如果用户通过合法渠道获得了上述数据库的访问权限（如机构订阅），可以：

1. 手动下载文件后通过文件上传功能导入
2. 标记数据源为 `licensed` 类型
3. 设置适当的 `access_level` 和 `redistribution_policy`

## 文件上传策略

### 允许的文件格式

| 格式 | 扩展名 | 说明 |
|------|--------|------|
| PDF | `.pdf` | 支持文本型 PDF |
| Markdown | `.md` | Markdown 文档 |
| 纯文本 | `.txt` | 纯文本文档 |
| HTML | `.html`, `.htm` | 网页文档 |
| CSV | `.csv` | 表格数据 |

### 限制

- 最大文件大小: 100MB（可通过 `MAX_UPLOAD_SIZE_MB` 配置）
- 不支持扫描型 PDF（图片 PDF）
- 不支持 Office 格式（.docx, .xlsx 等，需先转换）

## 数据保留与删除

- 文档删除采用软删除（`is_deleted = true`）
- 原始文件不会被自动删除
- 用户可手动清理存储目录中的文件
- 来源追溯记录永久保留，确保审计完整性

## 政策来源适配器策略

### 适配器类型

| 类型 | 说明 |
|------|------|
| 正式官方适配器 | GovCN、PBOC、NDRC，针对特定官方来源 |
| 通用适配器 | GenericPolicySiteAdapter，YAML 配置驱动 |
| 手动导入 | ManualPolicyImportAdapter，用户手动提交 |
| Fixture 适配器 | FixturePolicyAdapter，离线测试和演示 |

### 限速与安全

| 参数 | 默认值 | 说明 |
|------|--------|------|
| POLICY_SYNC_DEFAULT_RATE_LIMIT_PER_MINUTE | 20 | 每分钟请求数 |
| POLICY_SYNC_DEFAULT_CONCURRENCY | 2 | 并发数 |
| POLICY_FETCH_TIMEOUT_SECONDS | 20 | 超时 |
| POLICY_FETCH_MAX_REDIRECTS | 5 | 最大重定向 |
| POLICY_FETCH_MAX_HTML_SIZE_MB | 20 | 最大 HTML 响应 |
| POLICY_ATTACHMENT_MAX_SIZE_MB | 100 | 最大附件 |

### robots.txt 策略

- 记录 robots 检查结果
- 如果明确禁止，则默认不自动采集
- 可以允许用户手动上传
- 不绕过 robots
- robots 失败时返回 unknown

### 合规边界

- 正式来源适配器依赖公开网页结构，来源网站改版后可能需要更新
- 不保证完整收录所有政策文件
- 不替代官方政策数据库
- 研究使用时应以官方原文为准
