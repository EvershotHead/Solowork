# 课题成果对照方案自检与优化 Spec

## Why

用户转述了原始要求，核心诉求：**所有产物必须完完全全按照《总体方案》执行，严禁合成数据，不自作主张更改方案；如有更好办法须先告知用户审核**。需对现有初步成果做一次对照方案的自检，针对偏离项做最小必要修复，并推送至 GitHub 分支核验持久化。本 spec 遵循"先自检、再优化、后推送"的最小必要路径，不过度展开方案中属后续阶段（P6 深挖/P9 论文/第三层采购）的项。

## What Changes

### 1. 自检对照（首要）
- 新增 `docs/自检对照矩阵.md`，逐条对照方案第13条（数据三层）/第14条（交付物7类）/第11条（指标体系）/第16条（P0-P9 阶段）与用户原始要求，标注每项"方案要求/现状/符合度/处置"。属后续阶段的项（学术论文、第三层采购、P6 深挖）如实标注"后续阶段"，不伪造。

### 2. 清理合成数据残留（用户最强调）
- 移除 `scripts/clean/clean.py`、`visualization/dashboard.py`、`visualization/README.md`、`data/raw/README.md`、`.gitignore` 中对 `sample_pipeline_validation.jsonl` 的 fallback 与显式保留，**消除合成数据在管线中的任何兜底路径**，改为无真实数据时友好退出。
- `data/raw/sample_pipeline_validation.jsonl` 删除或移至 `data/external/方法学历史/` 加 README 说明，不再参与管线。
- 清理结题报告末尾指向合成样本的残留 checklist 项。

### 3. 方法学局限性披露（用户要求2明确要求）
- 结题报告第三部分新增 **"3.5 方法学选择与局限性说明"**：风险指数 R 合成（熵权法+AHP）的选择理由/优点/缺点/适用边界；OLS 回归的选择理由/优点/缺点/前提假设及本数据集违反情况；AI 判定（规则两步法）误判来源与三层方案差距；循环回归规避与 `ai_related` 代理变量选择的方法学依据与外效度损失。

### 4. 国内同类研究文献对照（用户要求1末段明确要求）
- 文献综述新增 **"第七节 国内同类研究检索与对照"**：WebSearch 检索知网/万方/维普等渠道同类课题，列出已研究方向、代表性成果、异同、可借鉴之处、差异化贡献，补充规范参考文献条目。

### 5. 爬虫质量实测（用户要求1-D3、要求2明确要求）
- 对 `scripts/collect/run.py` 做一次短时受限运行测试，产出 `scripts/collect/TEST_REPORT.md`（环境/时长/抓取条数/字段完整度/反爬命中/质量评估）；沙箱受限无法运行则如实记录失败原因与所需运行条件，标注"待交由课题组云服务器运行"，**不伪造结果**。

### 6. 推送与远端自检（用户要求4明确要求）
- `git add` + `git commit` + `git push origin trae/agent-GZi07o`，用 `git ls-tree`/GitHub API 核验全部文件（含原始数据集）远端可见，补录到 `docs/自查报告.md`。

### 不纳入本 spec（诚实标注于自检矩阵）
- 学术论文（P9 阶段）、第三层采购（需前两层分析后输出缺口清单）、P6 深挖（当前 pre-LLM 数据 AI 生成属性无方差，不具备深挖条件）。
- 表情符号判别规则、Cohen's Kappa 双标注、交互式仪表盘 streamlit 实测：在自检矩阵中标注"部分交付/待完善"，属方案要求但非本次自检核心阻塞项，待课题组反馈后优先级排序。

## Impact

- **Affected code**: `scripts/clean/clean.py`、`visualization/dashboard.py`、`scripts/collect/`（新增 TEST_REPORT.md）、`.gitignore`
- **Affected docs**: 新增 `docs/自检对照矩阵.md`；改 `docs/报告/结题报告_初稿.md`（3.5 节+清理）、`docs/文献综述.md`（第七节）、`docs/自查报告.md`（补录）、`visualization/README.md`、`data/raw/README.md`
- **合规边界**：严格在方案框架内；如需偏离方案先告知用户审核。

## ADDED Requirements

### Requirement: 自检对照矩阵
产出 `docs/自检对照矩阵.md`，逐条对照方案第11/13/14/16条与用户原始要求，标注"方案要求/现状/符合度/处置"。

#### Scenario: 课题组审视对齐度
- **WHEN** 课题组审阅自检对照矩阵
- **THEN** 一目了然看到每条方案要求的现状与处置，后续阶段项如实标注不伪造

### Requirement: 方法学局限性披露
结题报告新增"3.5 方法学选择与局限性说明"，对每个方法学决策说明选择理由/优点/缺点/适用边界/前提假设违反情况。

#### Scenario: 审视方法严谨性
- **WHEN** 评审审阅结题报告
- **THEN** 能看到每个方法的选择理由与已知局限，不存在"用了不说明为什么/不说明缺漏"

### Requirement: 国内同类研究文献对照
文献综述新增"第七节 国内同类研究检索与对照"，基于知网/万方/维普实际检索，列出方向/成果/异同/借鉴/差异化贡献。

#### Scenario: 评估创新性
- **WHEN** 评估本课题相对国内已有研究的贡献
- **THEN** 第七节提供对照表与差异化论述

### Requirement: 爬虫质量实测报告
`scripts/collect/TEST_REPORT.md` 记录爬虫实测结果或如实记录无法运行的原因与所需运行条件，不伪造。

#### Scenario: 沙箱不可运行
- **WHEN** 沙箱因反爬/网络/登录墙无法运行
- **THEN** TEST_REPORT.md 如实记录失败原因，标注"待交由课题组云服务器运行"

## MODIFIED Requirements

### Requirement: 数据管线无合成数据兜底
`scripts/clean/clean.py` 与 `visualization/dashboard.py` 无真实数据时 SHALL 友好退出，**不再 fallback 到合成样本**。

#### Scenario: 真实数据缺失
- **WHEN** 无真实数据且未指定 --input
- **THEN** 脚本打印友好提示并以退出码 0 结束，不读取任何合成样本

## REMOVED Requirements

### Requirement: 合成样本兜底路径
**Reason**: 方案要求实际数据，用户明确指出合成数据"在方案里完全没有提及"。**Migration**: 管线改为无真实数据则友好退出；合成样本删除或移至方法学历史目录，不再参与管线。
