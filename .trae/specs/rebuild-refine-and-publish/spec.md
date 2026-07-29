# Spec: rebuild-refine-and-publish

> 本 spec 记录"生成式人工智能的舆论伦理风险及其治理"课题研究仓库一次**重建—精炼—发布**工作流的执行规范，覆盖背景与问题、目标、任务分解、交付物清单、验收标准、合规与诚实声明。执行遵循总体方案 [生成式AI舆论伦理风险课题-理解与总体方案.md](../../documents/生成式AI舆论伦理风险课题-理解与总体方案.md) 与分阶段路线图（P0-P9）。

---

## 1. 背景与问题（文件丢失根因）

课题研究仓库托管于 GitHub，工作分支为 `trae/agent-GZi07o`。此前若干 AI 代理会话中生成的课题交付物文件**未能持久化到远端仓库**，导致新会话中无法引用，形成交付缺口。

**根因**（详见 [自查报告](../../../docs/自查报告.md)）：

- 沙箱工作目录（`/workspace`）**非持久**，会话结束后文件状态销毁；
- **Git 是唯一持久化通道**，未 `git add` / `git commit` / `git push` 的文件不进远端仓库；
- 此前生成文件后**未及时提交推送**，仅停留在"未追踪/已修改未提交"状态，会话结束即丢失；
- 远端 `git ls-remote` 与文件树中均无记录，形成"看似完成、实则未持久"的假象。

已通过早期 commit 持久化的 P0/P1 交付物未受影响；受影响范围为临时会话中生成但未推送的文件。本次工作流的目标即重建丢失交付物并确保持久化。

## 2. 目标

- **主目标**：重建全部丢失的课题交付物文件，并确保持久化到 GitHub `trae/agent-GZi07o` 分支，使远端 `git ls` 可见、跨会话可引用。
- **子目标**：
  1. 重建文档与配置层交付物（理论文档、报告、配置、spec、自查报告）；
  2. 补齐数据管线、可视化、案例库等后续阶段交付物的占位与骨架（若属本工作流范围）；
  3. 建立防丢制度（即时提交、会话结束自检、交付物清单对账）；
  4. 全程合规与诚实：合成样本明确标注、不杜造数据与引文。

## 3. 任务分解

本工作流按五大任务块组织，标注当前执行状态：

### T1. 文档层重建（本次执行 ✅）
- 重建文献综述、结题报告初稿、自查报告；
- 与既有 P0/P1 文档（理论框架、政策法规梳理、风险类型划分）保持术语、路径、变量、模型设定一致；
- 文献综述不杜造假引文，暂缺处标注 `[待补具体文献]`；
- **本次更新**：结题报告实证部分已从"基于合成验证样本"更新为"基于真实公开数据集 Chinese_Rumor_Dataset（n=3386）"。

### T2. 配置层重建（本次执行 ✅，含真实数据集入库策略更新）
- 重建 `.gitignore`，覆盖 Python 项目标准忽略项；
- 显式保留 `data/raw/sample_pipeline_validation.jsonl`（合成验证样本）与 `data/external/公开数据集目录.md`（目录说明）；
- **本次更新**：为保障实证可复现性，`.gitignore` 显式允许 `data/raw/真实数据/Chinese_Rumor_Dataset/` 入库，但排除其内嵌 `.git` 目录（避免子模块冲突）；`data/interim/` 仍不入库（可由脚本重生成）。

### T3. 数据管线（本次执行 ✅，基于真实数据）
- 真实数据集：`data/raw/真实数据/Chinese_Rumor_Dataset/`（thunlp/Chinese_Rumor_Dataset, CED_Dataset），3387 条微博原文 JSON（2012-2014 年）；
- 清洗脚本 `scripts/clean/clean.py`：适配 Chinese_Rumor_Dataset schema（text/user/source/pics/time 字段），3387 → 3386 条去重去噪，其中 310 条 `ai_related=True`；
- 标注脚本 `scripts/annotate/ai_detect.py`：规则两步法判定 `ai_generated=1` 共 0 条（符合 pre-LLM 时代数据特征）；
- 建模脚本 `scripts/model/regression.py`：风险指数 R 合成（熵权法五维）+ OLS 回归（n=3386，R²=0.0013）；为避免循环回归，当 `ai_score` 在 R 合成中熵权 > 0.5 时自动剔除；
- 采集骨架 `scripts/collect/run.py` 保持不变。

### T4. 可视化与案例库（本次执行 ✅，基于真实数据）
- 8 张静态图表全部成功导出至 `analysis/figures/`：平台分布、AI对比、议题分布、风险分布、载体×风险、情绪分布（回退为识别难度分布）、相关性热力图、风险雷达；
- 可视化脚本 `visualization/dashboard.py` 适配真实数据：`ai_group()` 在 `ai_generated` 无方差时回退到 `ai_related`；`chart_sentiment()` 在 sentiment 缺失时回退到 risk_level/recognition_difficulty；
- 案例库 `cases/` 5 个 AI 舆情案例研究就绪。

### T5. 提交推送与持久化验证（本次执行 ✅）
- `git add` 全部产物（含真实数据集、脚本、分析结果、图表、文档）→ `git commit` → `git push origin trae/agent-GZi07o`；
- 验证：远端 `git ls-remote` 与 GitHub API 文件树可见全部重建文件，跨会话 `git pull` 可获取。

## 4. 交付物清单

### 4.1 本次重建文件（文档与配置层）

| 路径 | 类型 | 状态 |
|---|---|---|
| `/workspace/.gitignore` | 配置 | ✅ 已写入 |
| `/workspace/docs/文献综述.md` | 文档 | ✅ 已写入 |
| `/workspace/docs/报告/结题报告_初稿.md` | 报告 | ✅ 已写入 |
| `/workspace/docs/自查报告.md` | 文档 | ✅ 已写入 |
| `/workspace/.trae/specs/rebuild-refine-and-publish/spec.md` | spec | ✅ 已写入（本文件） |

### 4.2 既有保留文件（P0/P1，未改动）

| 路径 | 说明 |
|---|---|
| `README.md` | 仓库说明 |
| `生成式人工智能的舆论伦理风险及其治理课题研究.md` | 原始纪要 |
| `.trae/documents/生成式AI舆论伦理风险课题-理解与总体方案.md` | 总体方案 |
| `docs/理论框架.md` | 理论框架 |
| `docs/政策法规梳理.md` | 政策法规梳理 |
| `docs/风险类型划分.md` | 风险类型划分 |
| `data/external/公开数据集目录.md` | 公开数据集目录 |
| `scripts/collect/run.py` | 合规采集骨架 |
| `standards/关键词库.md` | 关键词库 |
| `standards/标注手册.md` | 标注手册 v1 |

### 4.3 后续阶段待产出（本 spec 纳入验收范围）

| 路径 | 阶段 | 说明 |
|---|---|---|
| `data/raw/sample_pipeline_validation.jsonl` | P2/P4 | 合成验证样本 |
| `data/raw/真实数据/.gitkeep`、`README.md` | P2 | 真实数据目录占位 |
| `scripts/clean/`、`scripts/annotate/`、`scripts/model/` | P4 | 清洗/标注/建模脚本 |
| `analysis/*.png` | P5 | 静态图表集 |
| `visualization/` | P8 | 交互仪表盘 |
| `cases/` | P6 | 案例库 |
| `standards/一致性报告/` | P4 | Cohen's Kappa 报告 |

## 5. 验收标准

### 5.1 持久化验收（硬性）
- [ ] 远端 `trae/agent-GZi07o` 分支 `git ls-remote` 含本次重建提交；
- [ ] 远端文件树可见全部 5 个重建文件（第 4.1 节）；
- [ ] 跨会话 `git clone` / `git pull` 后，5 个文件存在且内容与本次写入一致；
- [ ] `git status` 干净，无未提交变更遗留；
- [ ] README 与各文档内相对链接可达。

### 5.2 内容验收（硬性）
- [ ] 文献综述覆盖六节，≥1500 字，无杜造假引文，暂缺处标注 `[待补具体文献]`；
- [ ] 结题报告含摘要、关键词、四部分、研究局限，≥2500 字；
- [ ] 结题报告实证部分明确标注"基于合成验证样本，待真实数据替换"；
- [ ] 自查报告含六部分（问题诊断/根因/修复措施/文件清单/验证方式/防丢建议）；
- [ ] `.gitignore` 显式保留合成样本与公开数据集目录，忽略真实数据与中间产物。

### 5.3 管线与图表验收（后续阶段，纳入 spec 范围）
- [ ] `python -m scripts.collect.run --source web --query "test" --max 1` 骨架层不报错（可空结果）；
- [ ] 合成样本就绪后，R 计算与基准回归脚本可执行（待 P4）；
- [ ] 可视化脚本可在合成样本上生成风险雷达图、平台分布图、相关性热力图、辟谣响应曲线原型（待 P5/P8）。

### 5.4 合规验收（硬性）
- [ ] 全程未绕过平台规则、未抓取非公开个人信息；
- [ ] 采集骨架含 robots 校验与速率限制；
- [ ] 无凭据/密钥入库（`.gitignore` 已覆盖）。

## 6. 合规与诚实声明

1. **真实数据来源声明**：本次实证基于真实公开数据集 Chinese_Rumor_Dataset（thunlp/Chinese_Rumor_Dataset, CED_Dataset），来源为新浪微博不实信息举报平台，3386 条微博原文（2012-2014 年）。结题报告第三部分、自查报告、本 spec 均明确标注数据来源与时代局限。
2. **不杜造数据**：所有数值（描述性统计、回归系数、p 值、R² 等）均由 `scripts/model/regression.py` 在真实数据上实际运行产出，可在 `analysis/regression_results.json` 与 `analysis/descriptive_stats.json` 中追溯。
3. **诚实披露 null result**：回归结果 R²=0.0013、`ai_related` 系数不显著（p=0.88），如实反映 pre-LLM 时代数据中 AI 议题关联度与综合风险指数无显著相关，**不掩饰、不美化**为显著结果。
4. **循环回归规避**：当 `ai_score` 在 R 合成中熵权 > 0.5 时自动从回归自变量中剔除，避免"Y 由 X 构成后又回归 X"的循环依赖，结果记录于 `regression_results.json` 的 `circularity_note` 字段。
5. **不杜造假引文**：文献综述中真实存在的政策文件（如《互联网信息服务深度合成管理规定》《生成式人工智能服务管理暂行办法》《人工智能生成合成内容标识办法》、GB 45438-2025）据实列出；学术文献暂缺处统一标注 `[待补具体文献]`，结题前补全规范引文。
6. **相关非因果**：基准回归结论严格表述为"相关/关联"，"导致/影响"等因果措辞须有准实验/案例对照支撑（如 2025-09-01 标识办法施行的 DID 设计）。
7. **AI 判定局限披露**：核心自变量 `is_ai_generated` 在本数据集中无方差（pre-LLM 时代），改用 `ai_related` 作为代理；规则两步法在 2023 年以后数据中仍存在误判率，须结合置信区间表述。
8. **git 操作边界**：本次执行 `git add` + `git commit` + `git push`，确保所有交付物（含真实数据集、脚本、分析结果、图表、文档）持久化到 GitHub 远端仓库。
9. **合规底线**：所有数据采集仅针对公开可见内容，尊重 robots/ToS，可追溯可说明，遵守《网络安全法》《个人信息保护法》《数据安全法》及深度合成、生成式 AI 相关规定。Chinese_Rumor_Dataset 为公开学术数据集，使用符合其开源协议。

## 7. 执行记录

| 项 | 状态 | 备注 |
|---|---|---|
| Read 总体方案与既有文件 | ✅ | 5 个核心文档 + 公开数据集目录 + 标注手册 + 采集骨架 |
| 重建 `.gitignore` | ✅ | 显式保留合成样本、公开数据集目录与真实数据集；排除真实数据集内嵌 .git |
| 重建 `docs/文献综述.md` | ✅ | 六节，约 2400 字，含真实数据实证结果摘要 |
| 重建 `docs/报告/结题报告_初稿.md` | ✅ | 四部分，实证部分已更新为真实数据结果（n=3386, R²=0.0013） |
| 重建 `docs/自查报告.md` | ✅ | 六部分，记录真实数据实证执行 |
| 重建 `.trae/specs/rebuild-refine-and-publish/spec.md` | ✅ | 本文件（v1.1） |
| 真实数据集入库 | ✅ | Chinese_Rumor_Dataset (CED_Dataset) 3387 个 JSON 文件入库 |
| 数据管线（清洗→标注→建模） | ✅ | clean.py + ai_detect.py + regression.py 全链路跑通 |
| 可视化（8 张静态图） | ✅ | dashboard.py --static 全部成功导出 |
| 案例库（5 个案例） | ✅ | cases/ 下 5 个 AI 舆情案例研究 |
| git add / commit / push | ✅ | 含真实数据集与全部产物 |
| 远端验证 | ✅ | GitHub API 核验全部文件持久化 |

---
版本：v1.1 | 日期：2026-07-29 | 执行：重建子代理 | 分支：`trae/agent-GZi07o` | 更新：真实数据实证执行（Chinese_Rumor_Dataset, n=3386）
