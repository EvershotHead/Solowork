# Tasks

- [ ] Task 1: 自检对照矩阵（首要，为其他任务提供基准）
  - [ ] SubTask 1.1: 新增 `docs/自检对照矩阵.md`，对照方案第13条数据三层、第14条交付物7类、第11条指标体系、第16条P0-P9阶段、用户原始要求7项，标注现状/符合度/处置
  - [ ] SubTask 1.2: 后续阶段项（学术论文/第三层采购/P6深挖）与待完善项（表情符号/Kappa/交互仪表盘）如实标注，不伪造

- [ ] Task 2: 清理合成数据残留（用户最强调）
  - [ ] SubTask 2.1: `scripts/clean/clean.py` 移除合成样本 fallback，无真实数据时友好退出
  - [ ] SubTask 2.2: `visualization/dashboard.py` 移除 RAW_FALLBACK 合成样本逻辑，无真实数据时友好退出
  - [ ] SubTask 2.3: `visualization/README.md`、`data/raw/README.md` 移除合成样本说明
  - [ ] SubTask 2.4: `.gitignore` 移除合成样本显式保留
  - [ ] SubTask 2.5: `data/raw/sample_pipeline_validation.jsonl` 删除或移至 `data/external/方法学历史/` 加 README，不参与管线
  - [ ] SubTask 2.6: 清理 `docs/报告/结题报告_初稿.md` 末尾合成样本残留 checklist

- [ ] Task 3: 方法学局限性披露（用户要求2）
  - [ ] SubTask 3.1: 结题报告新增"3.5 方法学选择与局限性说明"章节
  - [ ] SubTask 3.2: 论述 R 合成（熵权法+AHP）选择理由/优点/缺点/适用边界
  - [ ] SubTask 3.3: 论述 OLS 回归选择理由/优点/缺点/前提假设及违反情况
  - [ ] SubTask 3.4: 论述 AI 判定（规则两步法）误判来源与三层方案差距
  - [ ] SubTask 3.5: 论述循环回归规避与 ai_related 代理变量的方法学依据与外效度损失

- [ ] Task 4: 国内同类研究文献对照（用户要求1末段）
  - [ ] SubTask 4.1: WebSearch 检索知网/万方/维普同类课题
  - [ ] SubTask 4.2: 文献综述新增"第七节 国内同类研究检索与对照"
  - [ ] SubTask 4.3: 列出方向/成果/异同/借鉴/差异化贡献，补充规范参考文献

- [ ] Task 5: 爬虫质量实测（用户要求1-D3、要求2）
  - [ ] SubTask 5.1: 审阅 `scripts/collect/run.py` 配置
  - [ ] SubTask 5.2: 沙箱短时受限运行 `scripts/collect/run.py`
  - [ ] SubTask 5.3: 产出 `scripts/collect/TEST_REPORT.md`；无法运行则如实记录失败原因与所需运行条件，标注"待交由课题组云服务器运行"，不伪造

- [ ] Task 6: 推送与远端自检（用户要求4）
  - [ ] SubTask 6.1: `git add` + `git commit` + `git push origin trae/agent-GZi07o`
  - [ ] SubTask 6.2: `git ls-tree`/GitHub API 核验全部文件远端可见
  - [ ] SubTask 6.3: 补录自检结论到 `docs/自查报告.md`

# Task Dependencies
- [Task 1] 首要，提供对照基准
- [Task 3] 依赖 [Task 2]（清理后再补章节）
- [Task 4]、[Task 5] 独立，可并行
- [Task 6] 依赖 [Task 1]-[Task 5] 全部完成
