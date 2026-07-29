# 可视化模块 (visualization)

> 生成式人工智能的舆论伦理风险及其治理 —— 课题可视化仪表盘。
> 把标注数据转化为面向课题组与答辩展示的可视化资产，覆盖课题核心变量。

## 一、变量对应

| 角色 | 变量 | 说明 |
|---|---|---|
| 因变量 Y | 风险指数 R | 传播规模 + 互动强度 + 情绪烈度 + 误导可能性 + 伦理危害度，熵权法 + AHP 合成，R∈[0,1] |
| 自变量 | 是否AI生成 / 载体 / 议题 / 识别难度 / 平台 / 情绪 / 事件热度 | 见 [standards/标注手册.md](../standards/标注手册.md) |

风险指数 R 的合成逻辑见 `dashboard.py` 中 `compute_risk_components()`：
- 五维子指标各自归一化到 [0,1]（计数类先 log1p 压缩长尾，再 min-max）；
- 当样本量 ≥ 10 且各维度有离散度时，用**熵权法**客观校准权重；否则退化为 **AHP 启发式默认权重**（误导可能性 0.25、情绪烈度 0.20、伦理危害度 0.20、传播规模 0.18、互动强度 0.17）；
- 若数据自带 `R` / `risk_index` 列，直接采用，仅补全五维用于雷达图。

## 二、运行方式

```bash
# 1) 交互式仪表盘（需 streamlit）
streamlit run visualization/dashboard.py

# 2) 静态导出全部图表 PNG（无需 streamlit，CI 友好）
python3 visualization/dashboard.py --static

# 3) 指定数据文件
python3 visualization/dashboard.py --static --data path/to/data.jsonl
```

> 不带 `--static` 直接 `python3 visualization/dashboard.py` 同样会执行静态导出，
> 保证无 streamlit 环境下也可用。

## 三、数据来源优先级

`load_data()` 按以下顺序查找数据：

1. `data/processed/` 下的 `csv` / `jsonl`（标注后产物，按修改时间最新者优先）
2. `data/raw/sample_pipeline_validation.jsonl`（流水线校验样本，带重试 3 次，兼容并行写入）
3. 以上均无 → 打印友好提示并以**退出码 0** 结束（不视为失败）

字段别名映射见 `_FIELD_ALIASES`，兼容标注 schema 的中英文字段名。

## 四、依赖

| 依赖 | 用途 | 是否必需 |
|---|---|---|
| matplotlib | 绑图后端 | 必需 |
| seaborn | 统计可视化 | 必需 |
| pandas | 数据处理 | 必需 |
| numpy | 数值计算 | 必需 |
| streamlit | 交互仪表盘 | 可选（缺失时自动退化为纯静态图） |

安装：

```bash
pip install matplotlib seaborn pandas numpy
pip install streamlit   # 可选
```

## 五、中文字体处理

依次尝试 `SimHei` / `Microsoft YaHei` / `WenQuanYi Zen Hei` / `Noto Sans CJK SC` 等字体：

- 找到任一 → 启用中文标签；
- 全部缺失 → 自动退化为**英文标签**（避免方框乱码），脚本不会崩溃。

建议在 Linux 环境安装中文字体以获得中文图表：

```bash
apt-get install -y fonts-wqy-zenhei   # 或 fonts-noto-cjk
```

## 六、图表清单

仪表盘包含 8 个图表，全部同步导出 PNG 至 `analysis/figures/`：

| 序号 | 图表 | 文件名 | 说明 |
|---|---|---|---|
| ① | 平台分布 | `平台分布.png` | 饼图 + 柱状图 |
| ② | AI生成 vs 非AI 传播效果对比 | `AI对比.png` | 分组柱状：浏览/点赞/评论/转发（中位数，对数轴） |
| ③ | 议题类型分布 | `议题分布.png` | 横向柱状 |
| ④ | 风险指数 R 分布 | `风险分布.png` | 直方图 + 均值/中位数标注 |
| ⑤ | 载体类型 × 风险 | `载体×风险.png` | 箱线 + 散点 |
| ⑥ | 情绪倾向分布 | `情绪分布.png` | 饼图 |
| ⑦ | 相关性热力图 | `相关性热力图.png` | 数值变量 Pearson 相关 |
| ⑧ | 风险五维雷达 | `风险雷达.png` | AI vs 非AI 五维均值对比 |

## 七、与课题范式的衔接

对应 [理论框架](../docs/理论框架.md) 中"五位一体"范式的**可视化呈现**环节：

```
理论框架 ──→ 数据实证 ──→ 量化建模 ──→ 可视化呈现  ← 本模块
     │            │            │            │
     └──────── 案例研究（锚点）────────┘
                    ↓
              治理建议（出口）
```

本模块消费标注数据与建模产物（R），为治理建议提供可视化证据。

---
版本：v1.0 | 日期：2026-07-29 | 维护：课题组可视化组
