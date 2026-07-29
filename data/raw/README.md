# data/ 数据目录说明

本目录存放课题研究的全部数据，分为四个子目录。**真实采集数据不入库**（仅保留目录结构与说明），合成验证样本与外部公开数据集目录说明除外。

## 目录结构

| 子目录 | 用途 | 是否入库 |
|---|---|---|
| `raw/` | 原始数据（公开采集 + 合规爬虫 + 采购） | **不入库**（真实数据），但 `sample_pipeline_validation.jsonl` 合成样本入库 |
| `interim/` | 清洗中间产物（clean.py 输出） | 不入库（`.gitignore` 忽略） |
| `processed/` | 最终分析数据集（ai_detect.py 输出，含标注） | 入库（小样本验证产物 `annotated.jsonl`）；真实大规模数据运行时生成、不入库 |
| `external/` | 外部公开数据集与目录说明 | 入库（仅目录说明 `公开数据集目录.md`） |

## 合成验证样本说明

`raw/sample_pipeline_validation.jsonl` 是**为跑通方法学管线而构造的合成样本**，非真实采集数据。其用途：

1. 验证 `scripts/clean/clean.py` → `scripts/annotate/ai_detect.py` → `scripts/model/regression.py` 全链路可用。
2. 验证 `visualization/dashboard.py` 图表生成正常。
3. 验证风险指数 R 合成与 OLS 回归流程可执行。

> **重要声明**：基于合成样本产出的 `analysis/regression_results.json`、`analysis/descriptive_stats.json` 及 `analysis/figures/*.png` **不可作为真实研究结论**。真实数据采集并清洗后，须重跑全管线以获得可发表的结果。

样本字段（与 `scripts/collect/run.py` 的 `Post` schema 对齐 + 扩展）：

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | str | 记录ID |
| `content` | str | 文本内容 |
| `platform` | str | 平台（微博/抖音/B站/小红书/知乎） |
| `carrier` | str | 载体（文本/图片/视频/图文） |
| `topic` | str | 议题类型 |
| `likes`/`comments`/`shares`/`views` | int | 互动数据 |
| `publish_time` | str(ISO) | 发布时间 |
| `has_ai_label` | bool | 是否有平台AI标识 |
| `sentiment` | float(-1~1) | 情绪倾向 |
| `event_heat` | float(0~1) | 事件热度 |
| `is_ai_truth` | bool | 真值标签（仅合成样本携带，用于一致性检验） |

## 真实数据采集合规要求

- 仅采集公开可见内容，不绕过登录墙/反爬，不抓取非公开个人信息。
- 尊重各平台 `robots.txt` 与服务条款。
- 保留采集日志与处理凭证，做到可追溯、可说明。
- 遵守《网络安全法》《个人信息保护法》《数据安全法》《互联网信息服务深度合成管理规定》等要求。

详见仓库根目录 `README.md` 的"合规声明"与 `.trae/documents/生成式AI舆论伦理风险课题-理解与总体方案.md` 的数据获取三层策略。
