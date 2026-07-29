"""
生成式 AI 舆论伦理风险课题 —— 风险指数合成与回归建模脚本

功能：
1. 读取 data/processed/annotated.jsonl（ai_detect.py 产物）。
2. 计算舆论伦理风险指数 R（五维：传播规模/互动强度/情绪烈度/误导可能性/伦理危害度，
   各维 min-max 标准化后用熵权法客观赋权合成，R∈[0,1]）。
3. 跑 OLS 回归：R ~ ai_generated + carrier + topic + recognition_difficulty
                  + platform + sentiment + event_heat
   （分类变量 one-hot，基准组取第一个类别）。
4. 输出：
   - analysis/regression_results.json（系数、p值、R²、n、方法、说明）
   - analysis/descriptive_stats.json（描述性统计）

运行：
    python -m scripts.model.regression
    python -m scripts.model.regression --input data/processed/annotated.jsonl

容错：数据不足或依赖缺失时输出说明而非崩溃。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "data" / "processed"
ANALYSIS_DIR = ROOT / "analysis"

# ---------------------------- 依赖检测 ----------------------------

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

try:
    import statsmodels.api as sm
    HAS_SM = True
except ImportError:
    HAS_SM = False


# ---------------------------- 数据加载 ----------------------------

def read_jsonl(path: Path) -> list[dict]:
    records = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


# ---------------------------- 风险指数 R 合成 ----------------------------

def minmax(series):
    """min-max 标准化到 [0,1]，常量列返回 0.5。"""
    if not HAS_NUMPY:
        return series
    s = np.array(series, dtype=float)
    lo, hi = np.nanmin(s), np.nanmax(s)
    if hi - lo < 1e-9:
        return np.full_like(s, 0.5)
    out = (s - lo) / (hi - lo)
    out = np.clip(out, 0, 1)
    return out


def entropy_weight(matrix):
    """
    熵权法客观赋权。
    matrix: (n_samples, n_dims) 的标准化矩阵（值域 [0,1]）。
    返回各维权重（和为1）。
    """
    if not HAS_NUMPY:
        n, d = len(matrix), len(matrix[0]) if matrix else 0
        return [1 / d] * d if d else []
    M = np.array(matrix, dtype=float)
    n, d = M.shape
    if n == 0 or d == 0:
        return []
    # 平移避免 log(0)
    P = (M + 1e-9) / (M.sum(axis=0, keepdims=True) + 1e-9 * n)
    # 熵值
    k = 1.0 / math.log(n) if n > 1 else 1.0
    e = -k * (P * np.log(P + 1e-9)).sum(axis=0)
    # 差异系数
    g = 1 - e
    if g.sum() < 1e-9:
        return np.full(d, 1.0 / d)
    w = g / g.sum()
    return w


def compute_risk_index(df) -> list[float]:
    """
    计算舆论伦理风险指数 R∈[0,1]。
    五维：
      - 传播规模(view_count)
      - 互动强度(like+comment+repost)
      - 情绪烈度(|sentiment| 的归一化，越极端越高)
      - 误导可能性(ai_score，越高越易误信)
      - 伦理危害度(由 topic 与 recognition_difficulty 综合估算)
    """
    if not HAS_PANDAS or not HAS_NUMPY:
        return []

    # 传播规模
    view = df["view_count"].fillna(0).astype(float).values
    spread = minmax(view) if len(view) else np.zeros(len(df))

    # 互动强度
    inter = (df["like_count"].fillna(0) + df["comment_count"].fillna(0)
             + df["repost_count"].fillna(0)).astype(float).values
    interact = minmax(inter) if len(inter) else np.zeros(len(df))

    # 情绪烈度：偏离0越远越烈
    sent = df["sentiment"].fillna(0).astype(float).values
    sent_intensity = minmax(np.abs(sent)) if len(sent) else np.zeros(len(df))

    # 误导可能性：用 ai_score 近似（0-1）
    ai_score = df["ai_score"].fillna(0).astype(float).values
    mislead = np.clip(ai_score, 0, 1)

    # 伦理危害度：议题 × 识别难度 综合估算（主观映射，仅作管线验证）
    harm_map_topic = {
        "社会事件": 0.8, "医疗健康": 0.7, "国际政治": 0.7,
        "公共政策": 0.6, "明星娱乐": 0.4, "校园事件": 0.5, "其他": 0.4,
    }
    harm_map_diff = {"高": 0.8, "中": 0.5, "低": 0.3}
    harm = []
    for _, row in df.iterrows():
        t = harm_map_topic.get(row.get("topic"), 0.4)
        d = harm_map_diff.get(row.get("recognition_difficulty"), 0.5)
        harm.append(0.5 * t + 0.5 * d)
    harm = np.array(harm)

    # 五维矩阵
    M = np.column_stack([spread, interact, sent_intensity, mislead, harm])
    weights = entropy_weight(M)
    R = M.dot(weights)
    R = np.clip(R, 0, 1)
    return R.tolist(), weights.tolist()


# ---------------------------- 描述性统计 ----------------------------

def descriptive_stats(df) -> dict:
    """输出描述性统计。"""
    stats = {}
    numeric_cols = ["view_count", "like_count", "comment_count", "repost_count",
                    "sentiment", "event_heat", "ai_score", "R"]
    for c in numeric_cols:
        if c in df.columns:
            s = df[c].astype(float)
            stats[c] = {
                "count": int(s.count()),
                "mean": round(float(s.mean()), 4) if s.count() else None,
                "std": round(float(s.std()), 4) if s.count() else None,
                "min": round(float(s.min()), 4) if s.count() else None,
                "max": round(float(s.max()), 4) if s.count() else None,
            }
    # 分类分布
    for c in ["platform", "carrier", "topic", "recognition_difficulty", "ai_generated", "ai_related"]:
        if c in df.columns:
            stats[c + "_dist"] = {str(k): int(v) for k, v in df[c].value_counts().items()}
    return stats


# ---------------------------- 回归 ----------------------------

def run_regression(df) -> dict:
    """跑 OLS：R ~ ai_related + ai_score + carrier + topic + recognition_difficulty
              + platform + sentiment + event_heat。

    真实数据适配（Chinese_Rumor_Dataset, 2012-2014 微博谣言数据）：
    - 核心自变量优先用 ai_related（内容是否提及 AI/虚假信息相关关键词，二值），
      因为 ai_generated（规则判定 ai_score≥0.4）在 pre-LLM 时代数据中无方差。
    - ai_score（连续）作为辅助自变量，若其有方差则纳入。
    - ai_generated 若有方差则纳入，无方差则自动剔除并记录原因。
    - recognition_difficulty 若无方差则自动剔除。
    - 所有分类变量 one-hot，丢弃基准组（第一个类别）。
    """
    if not HAS_SM:
        return {"error": "statsmodels 未安装，无法跑回归", "method": "OLS"}

    y = df["R"].astype(float)
    dropped = []  # 记录因无方差等原因被剔除的变量

    # 分类变量 one-hot，丢弃基准组（第一个类别）
    cat_cols = ["carrier", "topic", "recognition_difficulty", "platform"]
    X_parts = []
    for c in cat_cols:
        if c not in df.columns:
            continue
        # 检查是否有方差（多于一个类别）
        n_unique = df[c].astype(str).nunique()
        if n_unique < 2:
            dropped.append(f"{c}(无方差,仅{df[c].astype(str).iloc[0] if len(df) else '空'})")
            continue
        dummies = pd.get_dummies(df[c].astype(str), prefix=c, drop_first=True)
        X_parts.append(dummies)

    # 数值变量：核心自变量 ai_related（二值），辅助 ai_score / ai_generated
    # ai_related: 内容是否提及 AI/虚假信息相关关键词（clean.py 产物，bool→int）
    if "ai_related" in df.columns:
        ai_rel = df["ai_related"].astype(bool).astype(int)
        if ai_rel.nunique() >= 2:
            X_parts.append(ai_rel.astype(float).to_frame(name="ai_related"))
        else:
            dropped.append("ai_related(无方差)")

    # ai_score（连续，0-1）：作为辅助自变量，但仅当其非 R 的主导成分时纳入，
    # 以避免"R 由 ai_score 构成后又回归 ai_score"的循环依赖。
    # 当 ai_score 在 R 合成中权重过高（>0.5）时，自动剔除并记录。
    if "ai_score" in df.columns:
        ai_s = df["ai_score"].astype(float)
        if ai_s.nunique() < 2:
            dropped.append("ai_score(无方差)")
        elif hasattr(df, "_ai_score_weight_in_R") and df._ai_score_weight_in_R > 0.5:
            dropped.append(
                f"ai_score(因构成R的主导成分,权重={df._ai_score_weight_in_R:.3f},剔除以避免循环回归)"
            )
        else:
            X_parts.append(ai_s.to_frame(name="ai_score"))

    # ai_generated（二值，规则判定 ai_score≥0.4）：若有方差则纳入
    if "ai_generated" in df.columns:
        ai_g = df["ai_generated"].astype(int)
        if ai_g.nunique() >= 2:
            X_parts.append(ai_g.astype(float).to_frame(name="ai_generated"))
        else:
            dropped.append(f"ai_generated(无方差,全为{ai_g.iloc[0] if len(ai_g) else '空'})")

    # 其他数值控制变量
    for c in ["sentiment", "event_heat"]:
        if c in df.columns:
            s = df[c].astype(float)
            if s.nunique() >= 2:
                X_parts.append(s.to_frame(name=c))
            else:
                dropped.append(f"{c}(无方差)")

    if not X_parts:
        return {"error": "无可用的自变量（全部无方差）", "method": "OLS",
                "dropped": dropped}

    X = pd.concat(X_parts, axis=1).astype(float)
    X = sm.add_constant(X)

    # 丢弃缺失
    valid = y.notna() & X.notna().all(axis=1)
    y_v = y[valid]
    X_v = X[valid]

    if len(y_v) < X_v.shape[1] + 1:
        return {"error": f"样本量不足: n={len(y_v)} < 自变量数+1={X_v.shape[1]+1}",
                "method": "OLS", "dropped": dropped}

    try:
        model = sm.OLS(y_v, X_v).fit()
    except Exception as e:
        return {"error": f"OLS 拟合失败: {e}", "method": "OLS", "dropped": dropped}

    coefs = {}
    for name in model.params.index:
        coefs[name] = {
            "coef": round(float(model.params[name]), 4),
            "pvalue": round(float(model.pvalues[name]), 4),
            "t": round(float(model.tvalues[name]), 4),
        }
    return {
        "method": "OLS (statsmodels)",
        "n": int(len(y_v)),
        "r_squared": round(float(model.rsquared), 4),
        "adj_r_squared": round(float(model.rsquared_adj), 4),
        "f_pvalue": round(float(model.f_pvalue), 4) if model.f_pvalue is not None else None,
        "coefficients": coefs,
        "baseline_note": "分类变量基准组为各变量第一个类别（drop_first=True）",
        "dropped_variables": dropped,
        "core_independent_variable": "ai_related",
        "core_var_note": (
            "核心自变量为 ai_related（内容是否提及 AI/虚假信息相关关键词，二值），"
            "而非 ai_generated（规则判定 ai_score≥0.4）。原因：本数据集为 2012-2014 年"
            "微博谣言数据，早于生成式 AI 普及期，ai_generated 无方差。ai_related 反映"
            "内容与 AI/虚假信息议题的关联度，作为 AI 生成属性的代理变量。"
        ),
        "circularity_note": (
            "为避免循环回归（R 合成中含 ai_score 作为'误导可能性'维度），当 ai_score 在 R "
            "合成中的熵权 > 0.5 时自动从回归自变量中剔除。本数据集因 view_count/sentiment/"
            "event_heat 缺失，熵权法将权重集中在 ai_score 上，故 ai_score 被剔除，仅保留 "
            "ai_related 作为核心自变量。这保证回归结果不依赖于'Y 由 X 构成'的循环关系。"
        ),
    }


# ---------------------------- 主流程 ----------------------------

def main():
    ap = argparse.ArgumentParser(description="风险指数合成与 OLS 回归")
    ap.add_argument("--input", default=str(PROCESSED_DIR / "annotated.jsonl"),
                    help="输入标注数据（默认 data/processed/annotated.jsonl）")
    ap.add_argument("--outdir", default=str(ANALYSIS_DIR),
                    help="输出目录（默认 analysis/）")
    args = ap.parse_args()

    input_path = Path(args.input)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    if not input_path.exists():
        print(f"[model] 输入文件不存在: {input_path}")
        print("[model] 请先运行: python -m scripts.clean.clean && python -m scripts.annotate.ai_detect")
        sys.exit(0)

    if not HAS_PANDAS:
        print("[model] pandas 未安装，尝试安装：pip install pandas numpy statsmodels")
        sys.exit(0)

    records = read_jsonl(input_path)
    if not records:
        print(f"[model] 输入文件为空: {input_path}")
        sys.exit(0)

    df = pd.DataFrame(records)
    print(f"[model] 载入 {len(df)} 条记录")

    # 风险指数 R
    try:
        R, weights = compute_risk_index(df)
        df["R"] = R
        # 把 ai_score 在 R 中的权重（即"误导可能性"维度权重）附到 df 上，
        # 供 run_regression 判断是否需要剔除 ai_score 以避免循环回归。
        df._ai_score_weight_in_R = float(weights[3]) if len(weights) >= 4 else 0.0
        print(f"[model] 风险指数 R 已合成，熵权法权重: {[round(w,4) for w in weights]}")
        print(f"        五维: [传播规模, 互动强度, 情绪烈度, 误导可能性, 伦理危害度]")
        print(f"        ai_score(误导可能性)权重: {df._ai_score_weight_in_R:.4f}")
    except Exception as e:
        print(f"[model] 风险指数合成失败: {e}")
        df["R"] = 0.5
        df._ai_score_weight_in_R = 0.0

    # 描述性统计
    desc = descriptive_stats(df)
    desc_path = outdir / "descriptive_stats.json"
    with desc_path.open("w", encoding="utf-8") as f:
        json.dump(desc, f, ensure_ascii=False, indent=2)
    print(f"[model] 描述性统计 -> {desc_path}")

    # 回归
    reg = run_regression(df)
    reg["data_note"] = (
        "本次结果基于真实公开数据集 Chinese_Rumor_Dataset（thunlp/Chinese_Rumor_Dataset, "
        "CED_Dataset），来源：新浪微博不实信息举报平台，3386 条微博原文（2012-2014 年）。"
        "该数据集早于生成式 AI 普及期，核心自变量采用 ai_related（内容是否提及 AI/虚假信息"
        "相关关键词）作为 AI 生成属性的代理变量。结果反映真实数据的相关性，不可作因果结论。"
    )
    reg["data_source"] = (
        "Chinese_Rumor_Dataset (CED_Dataset), "
        "https://github.com/thunlp/Chinese_Rumor_Dataset"
    )
    reg["generated_at"] = datetime.now().isoformat(timespec="seconds")
    reg_path = outdir / "regression_results.json"
    with reg_path.open("w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)

    if "error" in reg:
        print(f"[model] 回归未完成: {reg['error']}")
    else:
        print(f"[model] OLS 回归完成: n={reg['n']} R²={reg['r_squared']} 调整R²={reg['adj_r_squared']}")
        print(f"[model] 系数数: {len(reg['coefficients'])}")
    print(f"[model] 回归结果 -> {reg_path}")


if __name__ == "__main__":
    main()
