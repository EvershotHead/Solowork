# 自检 Checkpoint

## Task 1: 自检对照矩阵
- [ ] `docs/自检对照矩阵.md` 存在
- [ ] 对照方案第13条数据三层、第14条交付物7类、第11条指标体系、第16条P0-P9阶段
- [ ] 对照用户原始要求7项（严禁合成/爬虫自测/表情符号/方法局限/知网对照/原始数据集推送/检查文件在分支）
- [ ] 后续阶段项与待完善项如实标注，未伪造

## Task 2: 合规性修复（严禁合成数据）
- [ ] `scripts/clean/clean.py` 无合成样本 fallback，无真实数据时友好退出（退出码 0）
- [ ] `visualization/dashboard.py` 无合成样本 fallback，无真实数据时友好退出
- [ ] `visualization/README.md`、`data/raw/README.md` 不再提及合成样本作为管线输入
- [ ] `.gitignore` 不再显式保留 `sample_pipeline_validation.jsonl`
- [ ] `data/raw/sample_pipeline_validation.jsonl` 已删除或移至方法学历史目录，不参与管线
- [ ] `docs/报告/结题报告_初稿.md` 无指向合成样本的残留 checklist 项
- [ ] 全仓库 grep `sample_pipeline_validation` 无任何 fallback 代码路径

## Task 3: 方法学局限性披露
- [ ] 结题报告存在"3.5 方法学选择与局限性说明"章节
- [ ] 论述 R 合成（熵权法+AHP）选择理由/优点/缺点/适用边界
- [ ] 论述 OLS 回归选择理由/优点/缺点/前提假设及违反情况
- [ ] 论述 AI 判定（规则两步法）误判来源与三层方案差距
- [ ] 论述循环回归规避与 ai_related 代理变量的方法学依据与外效度损失

## Task 4: 国内同类研究文献对照
- [ ] 文献综述存在"第七节 国内同类研究检索与对照"
- [ ] 基于 WebSearch 实际检索知网/万方/维普等渠道（非杜撰）
- [ ] 列出方向/成果/异同/借鉴/差异化贡献
- [ ] 补充规范参考文献条目

## Task 5: 爬虫质量实测
- [ ] `scripts/collect/TEST_REPORT.md` 存在
- [ ] 记录运行环境/时长/抓取条数/字段完整度/反爬命中/质量评估
- [ ] 沙箱无法运行时如实记录失败原因与所需运行条件，标注"待交由课题组云服务器运行"，未伪造

## Task 6: 推送与远端自检
- [ ] 本轮修改已 `git commit` 并 `git push origin trae/agent-GZi07o` 成功
- [ ] `git ls-tree`/GitHub API 核验全部文件远端可见
- [ ] `docs/自查报告.md` 补录本轮自检结论
- [ ] 本地 `git status` 干净

## 方案对齐性（核心纪律）
- [ ] 全程未使用合成数据作为实证输入
- [ ] 未自作主张引入方案未提及的新方法学路线（偏离已先告知用户审核）
- [ ] 爬虫层遵循"先自测、不行交用户云服务器"策略
- [ ] 方案目录下产物基本都已推送
- [ ] 后续阶段项在自检矩阵中如实标注，未伪造
