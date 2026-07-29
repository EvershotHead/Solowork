# Tasks

- [ ] Task 1: 全面自检对照（首要，产出对照矩阵）
  - [ ] SubTask 1.1: 新增 `docs/自检对照矩阵.md`，对照方案第13条数据三层（第一层公开免费真实数据/第二层爬虫自测/第三层采购缺口清单）
  - [ ] SubTask 1.2: 对照方案第14条交付物7类（结题报告/学术论文/数据集/可视化静态+交互/案例库/标注手册含Kappa/可复现脚本），标注已交付/部分/缺失/后续阶段
  - [ ] SubTask 1.3: 对照方案第11条指标体系（五维R+自变量11项+控制变量2项）
  - [ ] SubTask 1.4: 对照方案第16条P0-P9阶段路线图，标注当前阶段与各阶段状态
  - [ ] SubTask 1.5: 对照用户原始要求（严禁合成数据/爬虫先自测/表情符号/方法优缺点局限/知网对照/原始数据集推送/检查文件在分支）

- [ ] Task 2: 清理合成数据 fallback 残留（对齐"严禁合成数据"）
  - [ ] SubTask 2.1: 修改 `scripts/clean/clean.py`，默认输入不再指向 `sample_pipeline_validation.jsonl`，无真实数据时友好退出
  - [ ] SubTask 2.2: 修改 `visualization/dashboard.py`，移除 `RAW_FALLBACK` 指向合成样本逻辑，无真实数据时友好退出
  - [ ] SubTask 2.3: 更新 `visualization/README.md`、`data/raw/README.md`，移除对合成样本的说明
  - [ ] SubTask 2.4: 更新 `.gitignore`，移除对 `sample_pipeline_validation.jsonl` 的显式保留
  - [ ] SubTask 2.5: 评估 `data/raw/sample_pipeline_validation.jsonl` 去留：删除，或移至 `data/external/方法学历史/` 加 README 说明、不再参与管线
  - [ ] SubTask 2.6: 清理 `docs/报告/结题报告_初稿.md` 末尾残留的未完成 checklist 项

- [ ] Task 3: 补齐方法学局限性披露（对齐"为什么用这种方法？优缺点？"）
  - [ ] SubTask 3.1: 在结题报告第三部分新增"3.5 方法学选择与局限性说明"章节
  - [ ] SubTask 3.2: 论述风险指数 R 合成（熵权法+AHP）选择理由/优点/缺点/适用边界
  - [ ] SubTask 3.3: 论述 OLS 回归选择理由/优点/缺点/前提假设及本数据集违反情况
  - [ ] SubTask 3.4: 论述 AI 判定（规则两步法）误判来源与三层方案差距
  - [ ] SubTask 3.5: 论述循环回归规避逻辑与 ai_related 代理变量选择的方法学依据与外效度损失

- [ ] Task 4: 补齐国内同类研究文献对照（对齐"到知网等权威渠道看类似课题"）
  - [ ] SubTask 4.1: 用 WebSearch 检索知网/万方/维普等渠道同类课题（生成式AI舆论风险/AIGC检测/AI谣言/标识制度实效）
  - [ ] SubTask 4.2: 在 `docs/文献综述.md` 新增"第七节 国内同类研究检索与对照"
  - [ ] SubTask 4.3: 列出已研究方向、代表性成果、与本课题异同、可借鉴之处、差异化贡献
  - [ ] SubTask 4.4: 补充规范参考文献条目，替换可补的 `[待补具体文献]` 占位

- [ ] Task 5: 爬虫质量实测与报告（对齐"先试运行测试质量"+"产物里没见到爬虫文件"）
  - [ ] SubTask 5.1: 审阅 `scripts/collect/run.py`，确认目标平台、字段、速率限制配置
  - [ ] SubTask 5.2: 在沙箱环境短时受限运行 `scripts/collect/run.py`（初次不运行太长时间）
  - [ ] SubTask 5.3: 产出 `scripts/collect/TEST_REPORT.md`：运行环境/时长/抓取条数/字段完整度/反爬命中/质量评估；若无法运行如实记录失败原因与所需运行条件，标注"待交由课题组云服务器运行"，不伪造结果

- [ ] Task 6: 表情符号判别与标注一致性检验补齐（对齐 D1"表情符号"与 D2"Cohen's Kappa"）
  - [ ] SubTask 6.1: 在 `standards/关键词库.md` 或 `standards/标注手册.md` 补充各平台表情文字符号识别正则（微博 `[愤怒]`、B站 `[tv_doge]`、知乎 `:emoji:`、小红书 `[笑哭]` 等）
  - [ ] SubTask 6.2: 建立表情符号到情感分类的映射表，说明不依赖 OCR/图像识别的方法学立场
  - [ ] SubTask 6.3: 在 `standards/标注手册.md` 补充 Cohen's Kappa 一致性检验流程（双标注/Kappa计算/≥0.7达标/不达标处理）；无第二标注人则如实标注"待课题组双标注后计算"，不伪造 Kappa 值

- [ ] Task 7: 交互式仪表盘补齐（对齐方案第14条"交互式仪表盘"+第12条 streamlit/dash）
  - [ ] SubTask 7.1: 确认 `visualization/dashboard.py` 的 streamlit 交互分支可用
  - [ ] SubTask 7.2: 在 `visualization/README.md` 补充交互式运行说明；若 streamlit 未实际验证则如实标注"待 streamlit 环境验证"，不伪造截图

- [ ] Task 8: 推送与远端自检（对齐"检查产物是否成功保存到分支"）
  - [ ] SubTask 8.1: `git add` 全部修改/新增文件 → `git commit`（规范信息）→ `git push origin trae/agent-GZi07o`
  - [ ] SubTask 8.2: 用 `git ls-tree` / GitHub API 核验全部新增/修改文件已在远端可见
  - [ ] SubTask 8.3: 补录本轮自检结论到 `docs/自查报告.md`

# Task Dependencies
- [Task 1] 首要，为其他任务提供对照基准（可先行）
- [Task 3] 依赖 [Task 2]（清理后再补章节，避免冲突）
- [Task 4] 独立，可并行
- [Task 5] 独立，可并行
- [Task 6] 独立，可并行
- [Task 7] 独立，可并行
- [Task 8] 依赖 [Task 1]-[Task 7] 全部完成
