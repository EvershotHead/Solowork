# 方法学历史

本目录存放课题早期方法学验证阶段产生的、已不再参与当前管线的历史产物，仅作历史记录保留。

## sample_pipeline_validation.jsonl

此为早期方法学验证用的**合成样本**（非真实采集数据），曾用于跑通 `scripts/clean/clean.py` → `scripts/annotate/ai_detect.py` → `scripts/model/regression.py` → `visualization/dashboard.py` 全链路。

- **现状**：已不再参与管线，管线代码无任何 fallback 读取本文件。
- **保留原因**：仅作历史记录，便于回溯方法学验证的演进过程。
- **不可用于**：任何研究结论、图表产出、回归分析。真实研究须使用 `data/processed/annotated.jsonl` 等真实数据产物。

> 基于该合成样本曾经产出的 `analysis/regression_results.json`、`analysis/descriptive_stats.json` 及 `analysis/figures/*.png` **不可作为真实研究结论**；真实数据采集并清洗后须重跑全管线以获得可发表的结果。
