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
    for c in ["platform", "carrier", "topic", "recognition_difficulty", "ai_generated"]:
        if c in df.columns:
            stats[c + "_dist"] = {str(k): int(v) for k, v in df[c].value_counts().items()}
    return stats


# ---------------------------- 回归 ----------------------------

def run_regression(df) -> dict:
    """跑 OLS：R ~ ai_generated + carrier + topic + recognition_difficulty + platform + sentiment + event_heat。"""
    if not HAS_SM:
        return {"error": "statsmodels 未安装，无法跑回归", "method": "OLS"}

    y = df["R"].astype(float)
    # 分类变量 one-hot，丢弃基准组（第一个类别）
    cat_cols = ["carrier", "topic", "recognition_difficulty", "platform"]
    X_parts = []
    for c in cat_cols:
        if c in df.columns:
            dummies = pd.get_dummies(df[c].astype(str), prefix=c, drop_first=True)
            X_parts.append(dummies)
    # 数值变量
    num_cols = ["ai_generated", "sentiment", "event_heat"]
    for c in num_cols:
        if c in df.columns:
            X_parts.append(df[c].astype(float).to_frame(name=c))
    if not X_parts:
        return {"error": "无可用的自变量", "method": "OLS"}

    X = pd.concat(X_parts, axis=1).astype(float)
    X = sm.add_constant(X)

    # 丢弃缺失
    valid = y.notna() & X.notna().all(axis=1)
    y_v = y[valid]
    X_v = X[valid]

    if len(y_v) < X_v.shape[1] + 1:
        return {"error": f"样本量不足: n={len(y_v)} < 自变量数+1={X_v.shape[1]+1}", "method": "OLS"}

    try:
        model = sm.OLS(y_v, X_v).fit()
    except Exception as e:
        return {"error": f"OLS 拟合失败: {e}", "method": "OLS"}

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
        print(f"[model] 风险指数 R 已合成，熵权法权重: {[round(w,4) for w in weights]}")
        print(f"        五维: [传播规模, 互动强度, 情绪烈度, 误导可能性, 伦理危害度]")
    except Exception as e:
        print(f"[model] 风险指数合成失败: {e}")
        df["R"] = 0.5

    # 描述性统计
    desc = descriptive_stats(df)
    desc_path = outdir / "descriptive_stats.json"
    with desc_path.open("w", encoding="utf-8") as f:
        json.dump(desc, f, ensure_ascii=False, indent=2)
    print(f"[model] 描述性统计 -> {desc_path}")

    # 回归
    reg = run_regression(df)
    reg["data_note"] = (
        "本次结果基于合成验证样本（data/raw/sample_pipeline_validation.jsonl），"
        "仅用于跑通方法学管线，不可作为真实研究结论。真实数据替换后须重跑。"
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
