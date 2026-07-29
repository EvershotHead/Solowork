# 采集脚本沙箱测试报告

- **测试对象**：`/workspace/scripts/collect/run.py`
- **测试时间**：2026-07-29（Asia/Shanghai）
- **测试者**：Trae 沙箱子代理（非交互、无 TTY）
- **测试方式**：受限短时运行（`timeout 60`），命令行实测

---

## 1. 运行环境

| 项目 | 实测值 |
| --- | --- |
| 操作系统 | Linux（沙箱，CI=true，无 TTY） |
| Python 版本 | 3.14.4（`/root/.pyenv/versions/3.14.4/bin/python3`） |
| 工作目录 | `/workspace` |
| 标准库依赖 | `argparse` / `json` / `logging` / `urllib.robotparser` 等均已就绪（脚本仅用标准库） |
| 第三方爬虫库 | **未安装**（无 `requests` / `httpx` / `beautifulsoup4` / `lxml` / `selenium` / `scrapy`） |
| 网络 | 沙箱受限网络，未实测外网连通性 |

---

## 2. 爬虫配置摘要（基于源码审阅）

| 项 | 内容 |
| --- | --- |
| 目标平台 | `web`（搜索引擎/公开网页）、`weibo`（微博公开内容）、`bilibili`（B 站公开视频/评论）、`zhihu`（知乎公开问答） |
| 采集字段（`Post` dataclass） | `post_id`、`platform`、`post_url`、`publish_time`、`collect_time`、`author_type`（官方/自媒体/普通用户/疑似机器人）、`content_text`、`media_type`（text/image/video/audio/mixed/screenshot）、`has_ai_label`（有显式 AI 标识/无/未知）、`view_count`、`like_count`、`comment_count`、`repost_count`、`raw`（原始响应留痕） |
| 速率限制 | `polite_sleep(min_s=2.0, max_s=5.0)` 随机延迟 2–5 秒；`RobotsGuard` 缓存并查询 robots.txt，禁止路径不采集，读取失败按禁止处理 |
| 是否需登录 | 设计上**仅采集公开可见内容**，不绕过登录墙/反爬；当前未使用 cookie/API key |
| 合规留痕 | 日志落 `data/raw/_logs/collect_YYYYMMDD.log`；每条 Post 带 `collect_time` 与 `raw` 原始响应；落盘路径 `data/raw/<source>/<时间戳>_<query>.jsonl` |
| 命令行入口 | `python -m scripts.collect.run --source <web|weibo|bilibili|zhihu> --query "<关键词>" --max <N>` |

---

## 3. 实测结果

### 3.1 运行命令与输出

**命令 1（web 源）**

```
timeout 60 python3 -m scripts.collect.run --source web --query "AI换脸 谣言" --max 50
```

实际输出：

```
2026-07-29 15:54:39,525 [INFO] 开始采集 source=web query='AI换脸 谣言' max=50
2026-07-29 15:54:39,526 [INFO] [web] 检索: AI换脸 谣言 (max=50)
2026-07-29 15:54:39,527 [INFO] 落盘 0 条 -> /workspace/data/raw/web/20260729_155439_AI换脸 谣言.jsonl
2026-07-29 15:54:39,527 [INFO] 采集结束
=== EXIT_CODE=0 ===
```

**命令 2（weibo 源）**

```
timeout 60 python3 -m scripts.collect.run --source weibo --query "AI生成" --max 100
```

实际输出：

```
2026-07-29 15:54:40,006 [INFO] 开始采集 source=weibo query='AI生成' max=100
2026-07-29 15:54:40,006 [INFO] [weibo] 采集: AI生成 (max=100)
2026-07-29 15:54:40,007 [INFO] 落盘 0 条 -> /workspace/data/raw/weibo/20260729_155440_AI生成.jsonl
2026-07-29 15:54:40,007 [INFO] 采集结束
=== EXIT_CODE=0 ===
```

### 3.2 运行时长

- 两次运行均约 **1 秒内**结束（远未触及 60 秒上限），进程退出码 0，未触发 `timeout` 杀进程。

### 3.3 抓取条数与字段完整度

| 源 | 落盘文件 | 文件大小 | 抓取条数 | 字段完整度 |
| --- | --- | --- | --- | --- |
| web | `data/raw/web/20260729_155439_AI换脸 谣言.jsonl` | **0 字节** | **0 条** | 不适用（无数据） |
| weibo | `data/raw/weibo/20260729_155440_AI生成.jsonl` | **0 字节** | **0 条** | 不适用（无数据） |

落盘文件经 `od -c` 校验为完全空文件，无任何 JSONL 行。

### 3.4 反爬命中情况

- **未发生任何网络请求**，因此**未实际触达**反爬机制（无 403 / 验证码 / 登录墙可观测）。
- 原因：四个 `collect_*` 函数体均为 `yield from ()`（空生成器），仅打印一行 INFO 日志后立即返回，根本未发起任何 HTTP 请求。

### 3.5 质量评估

- **数据质量**：无数据产出，无法评估字段完整度、去重率、文本质量等指标。
- **代码质量**：骨架结构清晰，合规设计（robots 守卫、礼貌延迟、留痕）合理；但**采集逻辑 0% 实现**。

---

## 4. 结论

### 4.1 沙箱是否可运行爬虫

**部分可运行（脚本能跑通入口与落盘流程），但实际无法抓取任何数据。**

- ✅ 脚本入口、参数解析、日志、落盘流程在沙箱中可正常运行（退出码 0）。
- ❌ **`run.py` 当前为骨架代码，实际抓取逻辑未实现**——四个采集源函数（`collect_web_search` / `collect_weibo_public` / `collect_bilibili_public` / `collect_zhihu_public`）体内均为 `yield from ()` + TODO 注释，未发起任何 HTTP 请求、未解析任何页面。
- ❌ 因此"沙箱能否抓到数据"这一问题在当前代码下**不成立**——并非被反爬/登录墙拦截，而是**根本未实现抓取**。

### 4.2 失败原因（如实记录）

| 类别 | 详情 |
| --- | --- |
| 根本原因 | 采集逻辑未实现（骨架代码），无任何网络请求发出 |
| 反爬 | 未触发（无请求） |
| 登录墙 | 未触发（无请求）；设计上不绕过登录墙 |
| 网络 | 沙箱网络受限，但因骨架未发请求，未构成实际阻塞 |
| 依赖 | 第三方爬虫库（requests/bs4 等）未安装；骨架当前仅用标准库即可运行，但若后续实现采集器则需补装 |

### 4.3 是否可继续在沙箱运行

- **不建议**在沙箱继续尝试：即便后续补全采集逻辑，沙箱受限网络与缺失的登录凭据大概率会被微博/B 站/知乎反爬拦截，且本任务纪律要求不绕过反爬。
- **标注：待交由课题组云服务器运行**（先在云服务器补全采集逻辑，再运行真实采集）。

---

## 5. 给课题组的建议

1. **先补全采集逻辑再上云**。当前 `run.py` 仅是合规骨架，需在云服务器上逐源实现：
   - `collect_web_search`：接入搜索 API（如 Bing Search API，需 API key）或受控网页读取。
   - `collect_weibo_public`：实现公开话题页/超话页 HTML 解析，或移动端公开接口；遇反爬即停，不绕过。
   - `collect_bilibili_public` / `collect_zhihu_public`：用公开搜索接口实现。
2. **云服务器运行前准备**：
   - 安装依赖：`pip install requests beautifulsoup4 lxml`（或 `httpx`）。
   - 如需登录态访问（部分公开接口也可能要求 cookie），在云服务器配置 `cookie` 环境变量或配置文件；本骨架当前未读取任何凭据，需在实现时新增配置入口。
   - 注意：本骨架设计原则是**仅采集公开可见内容、不绕过登录墙**，请课题组在补全实现时遵守此原则。
3. **速率限制建议**：现有 `polite_sleep(2.0, 5.0)` 偏保守，建议保留；对微博/B 站可考虑进一步降至单页 5–10 秒，并设置单次最大条数上限与异常重试退避。
4. **合规留痕**：保持 `raw` 字段留痕与日志写入；建议在云服务器加入采集批次号、运行主机标识，便于追溯。
5. **数据回传**：云服务器采集后，将 `data/raw/<source>/*.jsonl` 回传至本仓库，后续清洗分析脚本可继续在本地或云上运行。
6. **建议小步验证**：每实现一个采集源，先 `--max 10` 小规模验证字段完整度与反爬表现，再放量。

---

## 6. 附：实测命令汇总

```bash
# 环境
python3 --version                    # → Python 3.14.4
pip3 list | grep -iE "requests|bs4"  # → 无

# 受限运行（均秒退，0 条数据）
timeout 60 python3 -m scripts.collect.run --source web   --query "AI换脸 谣言" --max 50
timeout 60 python3 -m scripts.collect.run --source weibo --query "AI生成"       --max 100

# 落盘校验
find data/raw -type f -name "*.jsonl" -printf "%s bytes\t%p\n"
# → 0 bytes  data/raw/web/20260729_155439_AI换脸 谣言.jsonl
# → 0 bytes  data/raw/weibo/20260729_155440_AI生成.jsonl
```

---

**报告结论一句话**：`run.py` 为合规骨架代码，沙箱中可正常跑通入口/日志/落盘流程但抓取逻辑未实现（0 条数据），并非被反爬/登录墙拦截；建议交课题组云服务器补全各平台采集器后再运行真实采集。
