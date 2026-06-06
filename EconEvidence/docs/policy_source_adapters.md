# 政策来源适配器文档

## 概述

Policy Intelligence 通过适配器（Adapter）模式对接不同的政策数据来源。每个适配器封装了特定来源的发现、获取和解析逻辑，对上层服务提供统一的接口。

---

## Adapter 接口说明

所有适配器继承自 `BasePolicySourceAdapter`，必须实现以下三个方法：

### `discover()` — 政策发现

```python
async def discover(
    self,
    date_from: date | None = None,
    date_to: date | None = None,
    cursor: dict | None = None,
    limit: int = 100,
) -> PolicyDiscoveryResult
```

从来源发现政策条目。参数说明：

| 参数 | 类型 | 说明 |
|------|------|------|
| `date_from` | date | 仅发现此日期之后发布的政策 |
| `date_to` | date | 仅发现此日期之前发布的政策 |
| `cursor` | dict | 上一次发现的游标，用于增量同步 |
| `limit` | int | 最大返回条数 |

返回 `PolicyDiscoveryResult`：

| 字段 | 类型 | 说明 |
|------|------|------|
| `items` | list[DiscoveredPolicyItem] | 发现的政策条目 |
| `next_cursor` | dict \| None | 下一页游标 |
| `has_more` | bool | 是否还有更多条目 |
| `warnings` | list[str] | 警告信息 |

### `fetch_detail()` — 获取详情

```python
async def fetch_detail(
    self,
    discovered_item: DiscoveredPolicyItem,
) -> FetchedPolicyDocument
```

获取已发现条目的完整内容。返回 `FetchedPolicyDocument`，包含 HTML 内容、纯文本、发文机构、文号、日期、附件等。

### `test_connection()` — 连接测试

```python
async def test_connection(self) -> PolicyAdapterTestResult
```

测试与来源的连通性。返回 `PolicyAdapterTestResult`，包含状态、延迟、发现条目数等信息。

---

## 正式适配器

### GovCNAdapter — 中国政府网

| 属性 | 值 |
|------|-----|
| `adapter_name` | `gov_cn` |
| `display_name` | 中国政府网 |
| `supports_incremental_sync` | true |
| `supports_attachments` | true |

**功能说明**：

- 从中国政府网（www.gov.cn）发现和获取国务院及各部委政策文件
- 支持按日期范围筛选
- 自动解析政策列表页和详情页
- 提取附件链接

**目录页解析**：

- 解析列表页中的政策条目（标题、链接、发布日期）
- 支持分页发现

**详情页解析**：

- 提取标题、正文、发文机构、文号、发布日期
- 提取附件链接

### PBOCAdapter — 中国人民银行

| 属性 | 值 |
|------|-----|
| `adapter_name` | `pboc` |
| `display_name` | 中国人民银行 |
| `supports_incremental_sync` | true |
| `supports_attachments` | true |

**功能说明**：

- 从中国人民银行官网（www.pbc.gov.cn）发现和获取货币政策、金融监管文件
- 支持按政策类型分类发现
- 自动解析公告、通知、意见等不同文种

### NDRCAdapter — 国家发改委

| 属性 | 值 |
|------|-----|
| `adapter_name` | `ndrc` |
| `display_name` | 国家发改委 |
| `supports_incremental_sync` | true |
| `supports_attachments` | true |

**功能说明**：

- 从国家发改委官网（www.ndrc.gov.cn）发现和获取产业政策、投资政策文件
- 支持按政策领域分类发现
- 自动解析通知、意见、规划等不同文种

---

## GenericAdapter 配置说明

GenericAdapter 是一个通用网页适配器，通过配置文件适配不同网站，无需编写代码。

### 配置参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `base_url` | str | 来源网站基础 URL |
| `list_url_template` | str | 列表页 URL 模板（支持 `{page}` 占位符） |
| `detail_url_template` | str | 详情页 URL 模板 |
| `list_item_selector` | str | 列表项 CSS 选择器 |
| `title_selector` | str | 标题 CSS 选择器 |
| `link_selector` | str | 链接 CSS 选择器 |
| `date_selector` | str | 日期 CSS 选择器 |
| `content_selector` | str | 正文 CSS 选择器 |
| `issuer_selector` | str | 发文机构 CSS 选择器 |
| `doc_number_selector` | str | 文号 CSS 选择器 |
| `attachment_selector` | str | 附件 CSS 选择器 |
| `date_format` | str | 日期格式 |
| `start_page` | int | 起始页码 |
| `max_pages` | int | 最大页数 |

### 配置示例

```json
{
    "adapter_name": "custom_source",
    "base_url": "https://example.gov.cn",
    "list_url_template": "/policies/index_{page}.html",
    "list_item_selector": ".policy-list li",
    "title_selector": "a",
    "link_selector": "a",
    "date_selector": ".date",
    "content_selector": ".article-content",
    "issuer_selector": ".source",
    "max_pages": 5
}
```

---

## FixtureAdapter 离线测试

FixtureAdapter 是一个特殊的适配器，从本地文件加载政策数据，不发送任何网络请求。用于测试和演示。

### 目录结构约定

```
fixture_dir/
├── list/
│   ├── page_1.html      # 列表页
│   └── page_2.html      # 列表页（可选）
└── detail/
    ├── item_001.html     # 详情页
    └── item_002.html     # 详情页
```

也可以使用 JSON 索引文件：

```
fixture_dir/
├── index.json            # 条目索引
└── detail/
    ├── item_001.html
    └── item_002.html
```

### index.json 格式

```json
[
    {
        "source_external_id": "fixture:item_001",
        "title": "示例政策文件",
        "detail_url": "fixture://item_001",
        "publish_date": "2024-01-15",
        "issuer_text": "示例机关",
        "document_number_text": "示例〔2024〕1号"
    }
]
```

### 使用方式

```python
from app.services.policy.adapters.fixture import FixturePolicyAdapter

adapter = FixturePolicyAdapter(fixture_dir="data/samples/policy_sources/gov_cn")
result = await adapter.discover()
```

---

## Cursor 增量同步

### 游标机制

增量同步通过游标（cursor）实现，避免每次同步都重新发现所有政策。游标存储在 `policy_source_cursors` 表中。

### 游标数据结构

```json
{
    "last_page": 3,
    "last_item_date": "2024-06-15",
    "last_external_id": "gov_cn:20240615_001"
}
```

### 增量同步流程

1. 读取来源的上一次游标
2. 调用 `discover(cursor=last_cursor)` 发现新条目
3. 对新条目调用 `fetch_detail()` 获取详情
4. 更新游标
5. 记录同步运行结果

### 同步运行记录

每次同步运行都会创建 `PolicySourceSyncRun` 记录，包含：

| 字段 | 说明 |
|------|------|
| `sync_run_id` | 运行 ID |
| `source_id` | 来源 ID |
| `adapter_name` | 适配器名称 |
| `status` | 运行状态 |
| `triggered_by` | 触发方式（manual / scheduled） |
| `date_from` / `date_to` | 日期范围 |
| `discovered_count` | 发现条目数 |
| `created_count` | 新建条目数 |
| `updated_count` | 更新条目数 |
| `duplicate_count` | 重复条目数 |
| `failed_count` | 失败条目数 |
| `cursor_before_json` | 同步前游标 |
| `cursor_after_json` | 同步后游标 |

---

## 限速配置

### 全局配置

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `POLICY_SYNC_DEFAULT_RATE_LIMIT_PER_MINUTE` | 20 | 每分钟默认请求限制 |
| `POLICY_SYNC_DEFAULT_CONCURRENCY` | 2 | 默认并发数 |
| `POLICY_FETCH_TIMEOUT_SECONDS` | 20 | 请求超时时间（秒） |
| `POLICY_FETCH_MAX_REDIRECTS` | 5 | 最大重定向次数 |
| `POLICY_FETCH_MAX_HTML_SIZE_MB` | 20 | HTML 响应最大大小（MB） |
| `POLICY_ATTACHMENT_MAX_SIZE_MB` | 100 | 附件最大大小（MB） |
| `POLICY_MAX_DISCOVERY_PAGES` | 10 | 最大发现页数 |
| `POLICY_MAX_ITEMS_PER_SYNC` | 500 | 单次同步最大条目数 |

### 来源级别配置

每个来源可以在 `metadata_json` 中覆盖全局配置：

```json
{
    "rate_limit_per_minute": 10,
    "concurrency": 1,
    "timeout_seconds": 30
}
```

### 限速实现

`RateLimiter` 基于令牌桶算法实现，确保请求频率不超过配置限制。

---

## robots 检查

### 检查逻辑

当 `POLICY_RESPECT_ROBOTS=true` 时，系统在获取网页内容前会检查目标网站的 robots.txt：

1. 获取 `https://{domain}/robots.txt`
2. 解析 User-Agent 和 Disallow 规则
3. 检查目标 URL 是否被禁止抓取
4. 如果被禁止，跳过该 URL 并记录警告

### 配置

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `POLICY_RESPECT_ROBOTS` | true | 是否遵守 robots.txt |
| `POLICY_USER_AGENT` | EconEvidence/0.2 Policy Research Importer | User-Agent 标识 |

---

## 失败处理

### 发现阶段失败

- 单个条目发现失败：跳过该条目，记录警告，继续处理其他条目
- 整页解析失败：记录错误，尝试下一页
- 连接失败：标记同步运行为 `failed`，记录错误信息

### 获取阶段失败

- HTTP 错误（4xx/5xx）：记录警告，标记条目为 `failed`
- 超时：记录警告，标记条目为 `failed`
- 内容过大：跳过，记录警告
- SSRF 保护拦截：跳过，记录警告

### 重试策略

- 不自动重试失败的请求
- 研究者可以手动重新触发同步
- 游标确保下次同步从上次成功位置继续

---

## 如何开发新 Adapter

### 步骤

1. **创建适配器类**：继承 `BasePolicySourceAdapter`

```python
from app.services.policy.adapters.base import (
    BasePolicySourceAdapter,
    DiscoveredPolicyItem,
    FetchedPolicyDocument,
    PolicyAdapterTestResult,
    PolicyDiscoveryResult,
)

class MyAdapter(BasePolicySourceAdapter):
    adapter_name: str = "my_source"
    adapter_version: str = "0.1.0"
    display_name: str = "我的数据源"
    supports_incremental_sync: bool = True
    supports_attachments: bool = True
```

2. **实现 `discover()` 方法**：从来源网站发现政策条目

```python
async def discover(
    self,
    date_from: date | None = None,
    date_to: date | None = None,
    cursor: dict | None = None,
    limit: int = 100,
) -> PolicyDiscoveryResult:
    # 实现发现逻辑
    items = [...]
    return PolicyDiscoveryResult(items=items, next_cursor=None, has_more=False)
```

3. **实现 `fetch_detail()` 方法**：获取条目详情

```python
async def fetch_detail(
    self,
    discovered_item: DiscoveredPolicyItem,
) -> FetchedPolicyDocument:
    # 使用 self._fetch_url() 获取网页内容
    html, final_url, warnings = await self._fetch_url(discovered_item.detail_url)
    # 解析并返回
    return FetchedPolicyDocument(...)
```

4. **实现 `test_connection()` 方法**：测试连通性

```python
async def test_connection(self) -> PolicyAdapterTestResult:
    try:
        result = await self.discover(limit=1)
        return PolicyAdapterTestResult(
            adapter_name=self.adapter_name,
            status="success",
            discovered_count=len(result.items),
        )
    except Exception as exc:
        return PolicyAdapterTestResult(
            adapter_name=self.adapter_name,
            status="failed",
            message=str(exc),
        )
```

5. **注册适配器**：在 `AdapterRegistry` 中注册

```python
from app.services.policy.adapters.registry import AdapterRegistry

registry = AdapterRegistry()
registry.register("my_source", MyAdapter)
```

### 注意事项

- 必须遵守来源网站的 robots.txt
- 不得绕过任何访问限制（登录、付费墙、验证码等）
- 使用 `self._fetch_url()` 获取网页，自动处理 SSRF 保护、超时、大小限制
- 使用 `self._parse_chinese_date()` 解析中文日期格式
- 使用 `self.build_external_id()` 生成唯一外部 ID
- 在 `close()` 中关闭 HTTP 客户端
