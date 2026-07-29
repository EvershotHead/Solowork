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

## 交互式仪表盘运行说明（方案第14条）

> 对应总体方案第 14 条"交互式仪表盘"要求；技术栈见方案第 12 条（streamlit/dash）。
> `dashboard.py` 已内置 streamlit 可选依赖分支（`HAS_STREAMLIT` 标志 + `run_streamlit_app()`），
> 在 `streamlit run` 上下文中自动进入交互模式，缺失时退化为纯静态图脚本。

### 1. 运行命令

```bash
streamlit run visualization/dashboard.py
```

启动后 streamlit 默认在本地 `http://localhost:8501` 提供交互式页面；浏览器通常会自动打开。
若在远程服务器/沙箱运行，可通过 `--server.port`、`--server.address` 调整监听，或用 SSH 端口转发访问。

### 2. 前置依赖

```bash
pip install streamlit pandas numpy matplotlib seaborn
```

- `matplotlib` / `seaborn` / `pandas` / `numpy`：图表渲染与数据处理（必需）
- `streamlit`：交互仪表盘后端（仅交互模式需要；缺失时 `dashboard.py` 会自动回退到 `--static` 静态导出，不会报错）

### 3. 数据要求

需有真实标注数据 `data/processed/annotated.jsonl`（约 2.7 MB，本仓库已包含）。
`load_data()` 默认按修改时间最新者优先扫描 `data/processed/` 下的 `csv` / `jsonl`；
若该目录为空，仪表盘会在页面顶部给出友好提示，并以退出码 0 结束（不视为失败）。
也可通过命令行参数显式指定：`streamlit run visualization/dashboard.py -- --data path/to/other.jsonl`
（注意 `--` 用于分隔 streamlit 自身参数与脚本参数）。

### 4. 交互功能说明

进入交互模式后，`run_streamlit_app(df)` 会基于真实数据提供：

- **顶部概览指标**：样本量、AI 生成占比、平均风险 R、高风险（R≥0.6）占比四个 `st.metric` 卡片；
- **侧边栏筛选**：按平台下拉过滤（`st.selectbox`），并实时展示 AI 分组样本数（`st.dataframe`）；
- **八张交互式图表**（与静态导出一致，两列网格布局，`st.pyplot`）：
  ① 平台分布 ② AI vs 非AI 传播效果对比 ③ 议题分布 ④ 风险指数 R 分布
  ⑤ 载体×风险 ⑥ 情绪倾向分布 ⑦ 相关性热力图 ⑧ 风险五维雷达；
- 每张图表在交互展示的同时，**同步导出 PNG 至 `analysis/figures/`**，便于答辩材料复用；
- 字段缺失或样本不足的图表会以 `st.info` / `st.warning` 友好提示，不会让页面崩溃。

### 5. 验证状态

| 项 | 状态 | 说明 |
|---|---|---|
| streamlit 交互分支代码 | ✅ 已就绪 | `dashboard.py` 含 `HAS_STREAMLIT`、`run_streamlit_app()`、`_in_streamlit_runtime()`，模块导入后 `HAS_STREAMLIT=True`，`run_streamlit_app` 可调用 |
| streamlit 依赖安装 | ✅ 已安装 | 沙箱内 `pip install streamlit` 成功，版本 `1.60.0`；`import streamlit` 通过 |
| 其他依赖 | ✅ 已就绪 | pandas `3.0.5`、numpy `2.5.1`、matplotlib `3.11.1`、seaborn `0.13.2` |
| 真实数据 | ✅ 已存在 | `data/processed/annotated.jsonl`（约 2.7 MB） |
| 中文字体 | ✅ 已检测 | 沙箱内检测到 `WenQuanYi Zen Hei`，启用中文标签 |
| `streamlit run` 实测运行 | ⚠️ 未实测 | 沙箱无 GUI/浏览器，无法执行 `streamlit run` 端到端验证；本次未伪造运行截图 |

> 说明：streamlit 交互模式代码已就绪且依赖与数据齐备；`streamlit run` 端到端页面渲染待在有 GUI/浏览器的本地或答辩机环境实测确认。本仓库不提供任何伪造的运行截图。

## 三、数据来源

`load_data()` 从以下位置加载真实数据：

1. `data/processed/` 下的 `csv` / `jsonl`（标注后产物，按修改时间最新者优先；典型为 `data/processed/annotated.jsonl`）
2. 以上均无 → 打印友好提示并以**退出码 0** 结束（不视为失败）

也可通过 `--data` 显式指定任意 `csv` / `jsonl` 路径，覆盖默认查找顺序。

字段别名映射见 `_FIELD_ALIASES`，兼容标注 schema 的中英文字段名。

> 仓库不再保留任何合成样本作为管线兜底输入。早期方法学验证用的合成样本已移至 `data/external/方法学历史/`，仅作历史记录，不参与管线。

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
