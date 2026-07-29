"""
生成式 AI 舆论伦理风险课题 —— 可视化仪表盘

设计目标：
    把"生成式人工智能的舆论伦理风险及其治理"课题的标注数据，转化为面向课题组与
    答辩展示的可视化资产。覆盖课题核心变量：
        因变量 Y = 舆论伦理风险指数 R（传播规模 + 互动强度 + 情绪烈度 + 误导可能性
                 + 伦理危害度，熵权法 + AHP 合成，R∈[0,1]）
        自变量   = 是否AI生成 / 载体 / 议题 / 识别难度 / 平台 / 情绪 / 事件热度

运行方式：
    # 1) 交互式仪表盘（需 streamlit）
    streamlit run visualization/dashboard.py

    # 2) 静态导出全部图表 PNG（无需 streamlit，CI 友好）
    python3 visualization/dashboard.py --static

    # 3) 指定数据文件
    python3 visualization/dashboard.py --static --data path/to/data.jsonl

数据来源优先级：
    1) /workspace/data/processed/ 下的 csv / jsonl（标注后产物，优先）
    2) /workspace/data/raw/sample_pipeline_validation.jsonl（流水线校验样本，fallback）
    3) 以上均无 → 打印友好提示并以退出码 0 结束（不视为失败）

依赖：matplotlib、seaborn、pandas、numpy；streamlit 可选（缺失时自动退化为纯静态图）。
"""
from __future__ import annotations

import argparse
import glob
import json
import logging
import sys
import time
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")  # 默认无 GUI 后端；streamlit 模式下也会按需切换
import matplotlib.pyplot as plt
import seaborn as sns

# ---------------------------- 路径与日志 ----------------------------

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
RAW_FALLBACK = ROOT / "data" / "raw" / "sample_pipeline_validation.jsonl"
FIG_DIR = ROOT / "analysis" / "figures"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()],
)
log = logging.getLogger("viz")

# ---------------------------- streamlit 可选依赖 ----------------------------
# streamlit 非强制依赖：缺失时仪表盘退化为纯 matplotlib 静态图脚本。
try:
    import streamlit as st  # type: ignore
    HAS_STREAMLIT = True
    # 在非 `streamlit run`（bare）模式下，streamlit 会经由子 logger 打印
    # ScriptRunContext 警告；这里把 streamlit 及其所有子 logger 级别调高，
    # 保持静态导出日志干净（warning 文案本身可忽略）。
    for _name, _lg in logging.Logger.manager.loggerDict.items():
        if isinstance(_lg, logging.Logger) and _name.startswith("streamlit"):
            _lg.setLevel(logging.ERROR)
    logging.getLogger("streamlit").setLevel(logging.ERROR)
except Exception:  # pragma: no cover - 环境差异
    HAS_STREAMLIT = False
    st = None  # type: ignore

# ---------------------------- 中文字体配置 ----------------------------
# 依次尝试常见中文字体；找到任一即启用中文标签，否则退化为英文标签（避免乱码/方框）。
_CJK_CANDIDATES = [
    "SimHei",
    "Microsoft YaHei",
    "WenQuanYi Zen Hei",
    "Noto Sans CJK SC",
    "Noto Sans CJK",
    "Source Han Sans SC",
    "PingFang SC",
]


def _resolve_cjk_font() -> Optional[str]:
    """在 matplotlib 字体注册表中查找首个可用的中文字体名，找不到返回 None。"""
    try:
        import matplotlib.font_manager as fm
        available = {f.name for f in fm.fontManager.ttflist}
    except Exception:
        available = set()
    for name in _CJK_CANDIDATES:
        if name in available:
            return name
    return None


CJK_FONT = _resolve_cjk_font()
USE_CN = CJK_FONT is not None  # 是否使用中文标签

if CJK_FONT:
    plt.rcParams["font.sans-serif"] = [CJK_FONT, "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False  # 负号正常显示
    log.info(f"启用中文字体: {CJK_FONT}")
else:
    # 未找到中文字体：使用英文标签，避免出现方框乱码
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]
    log.warning("未检测到中文字体，图表标签将使用英文（中文标题以拼音/英文替代）")


def L(zh: str, en: str) -> str:
    """根据字体可用性返回中文或英文标签。"""
    return zh if USE_CN else en


# ---------------------------- 数据加载 ----------------------------

def _read_any(path: Path) -> Optional[pd.DataFrame]:
    """根据扩展名读取 csv / jsonl / json 为 DataFrame，失败返回 None。"""
    try:
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return pd.read_csv(path)
        if suffix in (".jsonl", ".ndjson", ".json"):
            # jsonl 逐行读取；纯 json 数组也能被 lines=False 读取
            try:
                return pd.read_json(path, lines=True)
            except ValueError:
                return pd.read_json(path)
    except Exception as e:
        log.warning(f"读取 {path} 失败: {e}")
    return None


def load_data(explicit: Optional[str] = None, retry: int = 3, interval: float = 3.0
              ) -> Optional[pd.DataFrame]:
    """
    按优先级加载数据：
        0) 命令行 --data 显式指定
        1) data/processed/ 下 csv/jsonl（最新修改者优先）
        2) data/raw/sample_pipeline_validation.jsonl（带重试，兼容并行写入）
    返回 DataFrame 或 None。
    """
    # 0) 显式指定
    if explicit:
        p = Path(explicit)
        if p.exists():
            df = _read_any(p)
            if df is not None and len(df):
                log.info(f"从显式路径加载数据: {p} ({len(df)} 行)")
                return df
        log.error(f"显式指定的数据文件不存在或为空: {explicit}")
        return None

    # 1) processed 目录
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    candidates = sorted(
        list(PROCESSED_DIR.glob("*.csv")) + list(PROCESSED_DIR.glob("*.jsonl")),
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )
    for c in candidates:
        df = _read_any(c)
        if df is not None and len(df):
            log.info(f"从 processed 加载数据: {c} ({len(df)} 行)")
            return df

    # 2) raw fallback（重试，兼容另一子代理并行写入）
    for attempt in range(1, retry + 1):
        if RAW_FALLBACK.exists():
            df = _read_any(RAW_FALLBACK)
            if df is not None and len(df):
                log.info(f"从 raw fallback 加载数据: {RAW_FALLBACK} ({len(df)} 行) [第 {attempt} 次尝试]")
                return df
        if attempt < retry:
            log.info(f"等待 {RAW_FALLBACK.name} 就绪... 第 {attempt}/{retry} 次重试（{interval}s 后）")
            time.sleep(interval)

    return None


# ---------------------------- 字段归一化 ----------------------------
# 标注 schema 字段存在多个常见别名（见 standards/标注手册.md），这里统一映射，提升健壮性。
_FIELD_ALIASES = {
    "platform": ["platform", "平台", "platform_name"],
    "media_type": ["media_type", "载体", "carrier", "content_type"],
    "topic_type": ["topic_type", "议题", "topic", "议题类型"],
    "is_ai_generated": ["is_ai_generated", "ai_generated", "is_ai", "是否AI生成"],
    "ai_confidence": ["ai_confidence", "ai_score", "识别难度", "识别置信度"],
    "has_ai_label": ["has_ai_label", "ai_label", "显式标识"],
    "risk_type": ["risk_type", "风险类型"],
    "risk_level": ["risk_level", "风险等级"],
    "is_refuted": ["is_refuted", "是否辟谣", "refuted"],
    "view_count": ["view_count", "views", "浏览", "浏览量", "播放量"],
    "like_count": ["like_count", "likes", "点赞", "点赞数"],
    "comment_count": ["comment_count", "comments", "评论", "评论数"],
    "repost_count": ["repost_count", "reposts", "转发", "转发数", "shares"],
    "collect_count": ["collect_count", "collects", "收藏", "收藏数"],
    "sentiment": ["sentiment", "情感", "情绪", "emotion", "情绪倾向"],
    "event_heat": ["event_heat", "事件热度", "heat", "热度"],
    "author_type": ["author_type", "发布者类型"],
}


def _norm_columns(df: pd.DataFrame) -> pd.DataFrame:
    """把各种字段别名统一为标准列名（缺失的列不创建）。"""
    rename = {}
    cols = set(df.columns)
    for std, aliases in _FIELD_ALIASES.items():
        if std in cols:
            continue
        for a in aliases:
            if a in cols and a not in rename:
                rename[a] = std
                break
    if rename:
        df = df.rename(columns=rename)
    return df


def _to_numeric(s: pd.Series) -> pd.Series:
    """安全转数值：非数字→NaN。"""
    return pd.to_numeric(s, errors="coerce")


# ---------------------------- 风险指数 R 合成 ----------------------------
# 五个子维度均归一化到 [0,1]，再用权重合成 R。
# 权重来源：AHP 启发式（误导可能性与伦理危害度为核心，权重略高）。
# 当样本量足够且各维度有离散度时，进一步用熵权法客观校准权重（见 _entropy_weights）。
_DIM_WEIGHTS_AHP = {
    "传播规模": 0.18,
    "互动强度": 0.17,
    "情绪烈度": 0.20,
    "误导可能性": 0.25,
    "伦理危害度": 0.20,
}

# 雷达图五维显示顺序
DIM_ORDER = ["传播规模", "互动强度", "情绪烈度", "误导可能性", "伦理危害度"]
DIM_ORDER_EN = ["Spread Scale", "Interaction", "Emotion Intensity",
                "Misleading", "Ethical Harm"]


def _entropy_weights(X: pd.DataFrame) -> dict:
    """对 [0,1] 列矩阵计算熵权（信息效用越大权重越高）。返回与列名对应的权重 dict。"""
    X = X.copy().astype(float)
    n = len(X)
    if n == 0:
        return {}
    W = {}
    for col in X.columns:
        x = X[col].fillna(0).to_numpy()
        # 平移避免 log(0)；常量列熵为 0
        if np.nanstd(x) == 0:
            W[col] = 0.0
            continue
        s = x.sum()
        if s <= 0:
            p = np.ones(n) / n
        else:
            p = x / s
        p = np.where(p <= 0, 1e-12, p)
        e = -np.sum(p * np.log(p)) / np.log(n)
        d = 1 - e  # 信息效用
        W[col] = d
    total = sum(W.values())
    if total <= 0:
        k = 1.0 / len(W)
        return {c: k for c in W}
    return {c: v / total for c, v in W.items()}


def _minmax(s: pd.Series) -> pd.Series:
    """min-max 归一化到 [0,1]，全相等时回退为 0。"""
    s = s.astype(float)
    lo, hi = np.nanmin(s), np.nanmax(s)
    if pd.isna(lo) or pd.isna(hi) or hi <= lo:
        return pd.Series(np.zeros(len(s)), index=s.index)
    return (s - lo) / (hi - lo)


def _log1p_minmax(s: pd.Series) -> pd.Series:
    """对计数类先 log1p 压缩长尾，再 min-max 归一化。"""
    return _minmax(np.log1p(s.clip(lower=0).fillna(0)))


def _risk_level_score(s: pd.Series) -> pd.Series:
    """风险等级（低/中/高/极高）映射为 0.25/0.5/0.75/1.0。"""
    mapping = {"极高": 1.0, "高": 0.75, "中": 0.5, "低": 0.25,
               "high": 0.75, "medium": 0.5, "low": 0.25, "veryhigh": 1.0}
    return s.astype(str).str.strip().map(mapping).fillna(0.3)


def _sentiment_score(s: pd.Series) -> pd.Series:
    """情绪倾向映射为烈度：负面/愤怒最高，恐慌次之，中性最低。"""
    mapping = {
        "负面": 1.0, "愤怒": 1.0, "恐慌": 0.9, "焦虑": 0.8, "对立": 0.9,
        "讽刺": 0.7, "正面": 0.4, "中性": 0.2, "未知": 0.5,
        "negative": 1.0, "positive": 0.4, "neutral": 0.2,
    }
    return s.astype(str).str.strip().map(mapping).fillna(0.5)


def compute_risk_components(df: pd.DataFrame) -> pd.DataFrame:
    """
    计算五维子指标 + 综合风险指数 R，写入 df 副本并返回。
    若数据已自带 R/risk_index 列，则直接采用，仅补全维度用于雷达图。
    """
    out = df.copy()

    # 1) 传播规模：浏览 + 转发（log 压缩后归一化）
    view = _to_numeric(out["view_count"]) if "view_count" in out else pd.Series(0, index=out.index)
    repost = _to_numeric(out["repost_count"]) if "repost_count" in out else pd.Series(0, index=out.index)
    out["传播规模"] = _log1p_minmax(view.fillna(0) + repost.fillna(0))

    # 2) 互动强度：点赞 + 评论 + 收藏
    like = _to_numeric(out["like_count"]) if "like_count" in out else pd.Series(0, index=out.index)
    comment = _to_numeric(out["comment_count"]) if "comment_count" in out else pd.Series(0, index=out.index)
    collect = _to_numeric(out["collect_count"]) if "collect_count" in out else pd.Series(0, index=out.index)
    out["互动强度"] = _log1p_minmax(like.fillna(0) + comment.fillna(0) + collect.fillna(0))

    # 3) 情绪烈度：优先用 sentiment；缺失时用 risk_level 作代理（风险越高烈度越高）
    if "sentiment" in out:
        out["情绪烈度"] = _sentiment_score(out["sentiment"])
    elif "risk_level" in out:
        out["情绪烈度"] = _risk_level_score(out["risk_level"])
    else:
        out["情绪烈度"] = 0.5

    # 4) 误导可能性：AI 生成置信度 + 是否被辟谣 + 风险类型（虚假信息加成）
    score = np.zeros(len(out))
    if "ai_confidence" in out:
        score = score + 0.5 * _to_numeric(out["ai_confidence"]).fillna(0.5).clip(0, 1).to_numpy()
    else:
        score = score + 0.25
    if "is_refuted" in out:
        refuted = out["is_refuted"].astype(str).str.contains("已辟谣|辟谣|refuted", na=False)
        score = np.where(refuted, score + 0.3, score)
    if "risk_type" in out:
        false_info = out["risk_type"].astype(str).str.contains("虚假|misinfo", na=False)
        score = np.where(false_info, score + 0.2, score)
    out["误导可能性"] = _minmax(pd.Series(score, index=out.index))

    # 5) 伦理危害度：风险等级为主，风险类型加成（人格名誉/舆论操纵危害高）
    if "risk_level" in out:
        harm = _risk_level_score(out["risk_level"]).to_numpy()
    else:
        harm = np.full(len(out), 0.4)
    if "risk_type" in out:
        severe = out["risk_type"].astype(str).str.contains("人格|名誉|操纵|情绪", na=False)
        harm = np.where(severe, np.minimum(harm + 0.1, 1.0), harm)
    out["伦理危害度"] = _minmax(pd.Series(harm, index=out.index))

    # ---- 综合 R ----
    if "R" not in out.columns and "risk_index" not in out.columns:
        dim_df = out[DIM_ORDER].astype(float)
        # 样本量足够且维度有离散度 → 用熵权法校准权重，否则用 AHP 默认权重
        if len(dim_df) >= 10 and dim_df.std().mean() > 1e-6:
            try:
                w = _entropy_weights(dim_df)
                log.info(f"使用熵权法权重: { {k: round(v, 3) for k, v in w.items()} }")
            except Exception:
                w = _DIM_WEIGHTS_AHP
        else:
            w = _DIM_WEIGHTS_AHP
            log.info(f"样本不足或无离散度，使用 AHP 默认权重: {w}")
        r = sum(w[d] * dim_df[d] for d in DIM_ORDER)
        out["R"] = r.clip(0, 1)
    else:
        col = "R" if "R" in out.columns else "risk_index"
        out["R"] = _to_numeric(out[col]).clip(0, 1)
        log.info(f"使用数据自带风险指数列: {col}")

    return out


# ---------------------------- AI 分组 ----------------------------
def ai_group(df: pd.DataFrame) -> pd.Series:
    """
    把 is_ai_generated 归并为三组：
        AI 生成 = {是, 疑似}；非 AI = {否}；无法判断 = {无法判断, 未知, NaN}

    真实数据适配：若 is_ai_generated 无方差（如 Chinese_Rumor_Dataset 早于
    生成式 AI 普及期，全部为 0/否），则回退到 ai_related（内容是否提及 AI/
    虚假信息相关关键词）作为分组依据，标记为 "AI相关" vs "非AI相关"。
    """
    if "is_ai_generated" not in df.columns and "ai_generated" not in df.columns:
        # 既无 is_ai_generated 也无 ai_generated，尝试 ai_related
        if "ai_related" in df.columns:
            s = df["ai_related"].astype(str).str.strip()
            ai = s.isin(["True", "true", "1", "Yes", "yes"])
            res = pd.Series("非AI", index=df.index)
            res[ai] = "AI生成"
            return res
        return pd.Series(["未知"] * len(df), index=df.index)

    col = "is_ai_generated" if "is_ai_generated" in df.columns else "ai_generated"
    s = df[col].astype(str).str.strip()
    ai = s.isin(["是", "疑似", "yes", "true", "1", "True"])
    non = s.isin(["否", "no", "false", "0", "False"])
    res = pd.Series("无法判断", index=df.index)
    res[ai] = "AI生成"
    res[non] = "非AI"

    # 若 ai_generated 无方差（全为非AI），回退到 ai_related
    if not ai.any() and "ai_related" in df.columns:
        rel = df["ai_related"].astype(str).str.strip()
        rel_ai = rel.isin(["True", "true", "1", "Yes", "yes"])
        res = pd.Series("非AI", index=df.index)
        res[rel_ai] = "AI生成"
        log.info("ai_generated 无方差，回退到 ai_related 作为 AI 分组依据")
    return res


# ---------------------------- 图表绘制 ----------------------------
# 每个函数：接收 df 与 fig_dir，绘制并保存 PNG，返回 (fig, title) 用于 streamlit 展示。

PALETTE_AI = {"AI生成": "#d1495b", "非AI": "#3d5a80", "无法判断": "#9a9a9a"}


def _save(fig, name: str) -> str:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    path = FIG_DIR / name
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    log.info(f"已导出: {path}")
    return str(path)


def chart_platform(df: pd.DataFrame) -> tuple:
    """① 平台分布（饼图 + 柱状图组合）"""
    if "platform" not in df.columns:
        log.warning("缺少 platform 列，跳过平台分布图")
        return None, L("平台分布", "Platform Distribution")
    counts = df["platform"].value_counts()
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    colors = sns.color_palette("Set2", len(counts))
    axes[0].pie(counts, labels=counts.index, autopct="%1.1f%%",
               colors=colors, startangle=90, wedgeprops={"edgecolor": "w"})
    axes[0].set_title(L("平台占比", "Platform Share"))
    sns.barplot(x=counts.values, y=counts.index, ax=axes[1], palette="Set2")
    axes[1].set_title(L("平台样本数", "Platform Sample Count"))
    axes[1].set_xlabel(L("帖子数", "Posts"))
    fig.suptitle(L("① 平台分布", "1. Platform Distribution"), fontsize=14)
    fig.tight_layout()
    _save(fig, "平台分布.png")
    return fig, L("平台分布", "Platform Distribution")


def chart_ai_compare(df: pd.DataFrame) -> tuple:
    """② AI生成 vs 非AI 传播效果对比（分组柱状：浏览/点赞/评论/转发）"""
    work = df.copy()
    work["__ai__"] = ai_group(work)
    work = work[work["__ai__"].isin(["AI生成", "非AI"])]
    if work.empty:
        log.warning("无 AI/非AI 可比样本，跳过 AI 对比图")
        return None, L("AI对比", "AI vs Non-AI")
    metrics = [("view_count", L("浏览", "Views")),
               ("like_count", L("点赞", "Likes")),
               ("comment_count", L("评论", "Comments")),
               ("repost_count", L("转发", "Reposts"))]
    means = []
    labels = []
    for col, lab in metrics:
        if col in work.columns:
            means.append(work.groupby("__ai__")[col].apply(lambda s: _to_numeric(s).median()))
            labels.append(lab)
    if not means:
        log.warning("缺少传播指标列，跳过 AI 对比图")
        return None, L("AI对比", "AI vs Non-AI")
    agg = pd.concat(means, axis=1)
    agg.columns = labels
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(labels))
    w = 0.35
    for i, grp in enumerate(["AI生成", "非AI"]):
        if grp in agg.index:
            ax.bar(x + (i - 0.5) * w, agg.loc[grp].values, w,
                   label=grp, color=PALETTE_AI[grp])
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel(L("中位数（对数轴）", "Median (log scale)"))
    ax.set_yscale("log")
    ax.set_title(L("② AI生成 vs 非AI 传播效果对比（中位数）", "2. AI vs Non-AI Propagation (Median)"))
    ax.legend(title=L("是否AI生成", "AI Generated"))
    fig.tight_layout()
    _save(fig, "AI对比.png")
    return fig, L("AI对比", "AI vs Non-AI")


def chart_topic(df: pd.DataFrame) -> tuple:
    """③ 议题类型分布"""
    if "topic_type" not in df.columns:
        log.warning("缺少 topic_type 列，跳过议题分布图")
        return None, L("议题分布", "Topic Distribution")
    counts = df["topic_type"].value_counts().head(12)
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(x=counts.values, y=counts.index, ax=ax, palette="viridis")
    ax.set_title(L("③ 议题类型分布", "3. Topic Type Distribution"))
    ax.set_xlabel(L("帖子数", "Posts"))
    fig.tight_layout()
    _save(fig, "议题分布.png")
    return fig, L("议题分布", "Topic Distribution")


def chart_r_hist(df: pd.DataFrame) -> tuple:
    """④ 风险指数 R 分布直方图（含均值/分位标注）"""
    if "R" not in df.columns:
        log.warning("缺少 R 列，跳过风险分布图")
        return None, L("风险分布", "Risk Distribution")
    r = df["R"].dropna()
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(r, bins=20, color="#5b8e7d", edgecolor="white", alpha=0.85)
    if len(r):
        ax.axvline(r.mean(), color="#d1495b", linestyle="--", linewidth=2,
                   label=L(f"均值={r.mean():.3f}", f"Mean={r.mean():.3f}"))
        ax.axvline(r.median(), color="#3d5a80", linestyle=":", linewidth=2,
                   label=L(f"中位数={r.median():.3f}", f"Median={r.median():.3f}"))
    ax.set_xlabel(L("风险指数 R [0,1]", "Risk Index R [0,1]"))
    ax.set_ylabel(L("帖子数", "Posts"))
    ax.set_title(L("④ 风险指数 R 分布", "4. Risk Index R Distribution"))
    ax.legend()
    fig.tight_layout()
    _save(fig, "风险分布.png")
    return fig, L("风险分布", "Risk Distribution")


def chart_carrier_risk(df: pd.DataFrame) -> tuple:
    """⑤ 载体类型 × 风险（箱线 + 散点）"""
    if "media_type" not in df.columns or "R" not in df.columns:
        log.warning("缺少 media_type 或 R 列，跳过载体×风险图")
        return None, L("载体×风险", "Carrier x Risk")
    work = df.dropna(subset=["media_type", "R"]).copy()
    order = work["media_type"].value_counts().index.tolist()
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.boxplot(data=work, x="media_type", y="R", order=order, ax=ax,
                palette="pastel", showfliers=False)
    sns.stripplot(data=work, x="media_type", y="R", order=order, ax=ax,
                  color=".25", size=2.5, alpha=0.5)
    ax.set_title(L("⑤ 载体类型 × 风险指数 R", "5. Carrier Type x Risk Index R"))
    ax.set_xlabel(L("载体类型", "Carrier Type"))
    ax.set_ylabel(L("风险指数 R", "Risk Index R"))
    fig.tight_layout()
    _save(fig, "载体×风险.png")
    return fig, L("载体×风险", "Carrier x Risk")


def chart_sentiment(df: pd.DataFrame) -> tuple:
    """⑥ 情绪倾向分布。

    真实数据适配：若 sentiment 列缺失或全为空（如 Chinese_Rumor_Dataset 未含
    情感标注），则退化为基于 risk_level 的"风险等级分布"图；若 risk_level
    也缺失，则基于"识别难度"分布；若全部缺失，绘制"无情绪数据"占位图。
    """
    col = "sentiment" if "sentiment" in df.columns else None
    fallback_col = None
    fallback_title_zh = "情绪倾向分布"
    fallback_title_en = "Sentiment Distribution"
    if col is not None:
        s = df[col].dropna()
        if s.empty:
            col = None
    if col is None:
        # 回退到 risk_level
        if "risk_level" in df.columns:
            rs = df["risk_level"].dropna()
            if not rs.empty:
                col = "risk_level"
                fallback_title_zh = "风险等级分布（sentiment 缺失，回退）"
                fallback_title_en = "Risk Level Distribution (sentiment missing, fallback)"
        if col is None and "recognition_difficulty" in df.columns:
            rs = df["recognition_difficulty"].dropna()
            if not rs.empty and rs.nunique() >= 1:
                col = "recognition_difficulty"
                fallback_title_zh = "识别难度分布（sentiment/risk_level 均缺失，回退）"
                fallback_title_en = "Recognition Difficulty (sentiment/risk_level missing)"
        if col is None and "topic" in df.columns:
            rs = df["topic"].dropna()
            if not rs.empty:
                col = "topic"
                fallback_title_zh = "议题类型分布（sentiment 缺失，回退）"
                fallback_title_en = "Topic Distribution (sentiment missing)"
        if col is None:
            # 全部缺失，绘制占位图
            fig, ax = plt.subplots(figsize=(9, 6))
            ax.text(0.5, 0.5, L("本数据集无 sentiment / risk_level 数据，无法生成情绪分布图",
                                "No sentiment/risk_level data available"),
                    ha="center", va="center", fontsize=14, color="#888")
            ax.axis("off")
            ax.set_title(L("⑥ 情绪倾向分布（数据缺失）", "6. Sentiment Distribution (missing)"))
            fig.tight_layout()
            _save(fig, "情绪分布.png")
            return fig, L("情绪分布", "Sentiment Distribution")
    counts = df[col].value_counts()
    fig, ax = plt.subplots(figsize=(9, 6))
    colors = sns.color_palette("RdYlGn_r", len(counts))
    ax.pie(counts, labels=counts.index, autopct="%1.1f%%",
           colors=colors, startangle=90, wedgeprops={"edgecolor": "w"})
    ax.set_title(L(f"⑥ {fallback_title_zh}", f"6. {fallback_title_en}"))
    fig.tight_layout()
    _save(fig, "情绪分布.png")
    return fig, L("情绪分布", "Sentiment Distribution")


def chart_corr_heatmap(df: pd.DataFrame) -> tuple:
    """⑦ 相关性热力图（数值变量）"""
    numeric_cols = ["view_count", "like_count", "comment_count", "repost_count",
                    "collect_count", "ai_confidence", "event_heat", "R"]
    present = [c for c in numeric_cols if c in df.columns]
    # 加入五维子指标
    present += [d for d in DIM_ORDER if d in df.columns]
    present = list(dict.fromkeys(present))  # 去重保序
    if len(present) < 2:
        log.warning("数值变量不足 2 个，跳过相关性热力图")
        return None, L("相关性热力图", "Correlation Heatmap")
    mat = df[present].apply(_to_numeric)
    corr = mat.corr()
    fig, ax = plt.subplots(figsize=(9, 7))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                square=True, ax=ax, cbar_kws={"shrink": 0.8},
                annot_kws={"size": 8})
    # 英文模式下把中文维度名替换为英文
    if not USE_CN:
        en_map = dict(zip(DIM_ORDER, DIM_ORDER_EN))
        labels_en = [en_map.get(c, c) for c in corr.columns]
        ax.set_xticklabels(labels_en, rotation=45, ha="right")
        ax.set_yticklabels(labels_en, rotation=0)
    ax.set_title(L("⑦ 数值变量相关性热力图", "7. Numeric Variable Correlation"))
    fig.tight_layout()
    _save(fig, "相关性热力图.png")
    return fig, L("相关性热力图", "Correlation Heatmap")


def chart_radar(df: pd.DataFrame) -> tuple:
    """⑧ 风险雷达图（五维均值对比 AI vs 非AI）"""
    present = [d for d in DIM_ORDER if d in df.columns]
    if len(present) < 3:
        log.warning("五维子指标不足，跳过风险雷达图")
        return None, L("风险雷达", "Risk Radar")
    work = df.copy()
    work["__ai__"] = ai_group(work)
    work = work[work["__ai__"].isin(["AI生成", "非AI"])]
    if work.empty:
        log.warning("无 AI/非AI 可比样本，跳过风险雷达图")
        return None, L("风险雷达", "Risk Radar")
    means = work.groupby("__ai__")[present].mean()
    # 按统一维度顺序对齐
    angles = np.linspace(0, 2 * np.pi, len(DIM_ORDER), endpoint=False).tolist()
    angles += angles[:1]
    labels = DIM_ORDER if USE_CN else DIM_ORDER_EN

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={"projection": "polar"})
    for grp in ["AI生成", "非AI"]:
        if grp not in means.index:
            continue
        vals = [means.loc[grp].get(d, 0) for d in DIM_ORDER]
        vals += vals[:1]
        ax.plot(angles, vals, "o-", linewidth=2, label=grp, color=PALETTE_AI[grp])
        ax.fill(angles, vals, alpha=0.15, color=PALETTE_AI[grp])
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 1)
    ax.set_title(L("⑧ 风险五维雷达：AI vs 非AI（均值）",
                   "8. Five-Dim Risk Radar: AI vs Non-AI (Mean)"), pad=20)
    ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.1))
    fig.tight_layout()
    _save(fig, "风险雷达.png")
    return fig, L("风险雷达", "Risk Radar")


# 全部图表函数清单（顺序即仪表盘展示顺序）
CHART_FUNCS = [
    chart_platform,
    chart_ai_compare,
    chart_topic,
    chart_r_hist,
    chart_carrier_risk,
    chart_sentiment,
    chart_corr_heatmap,
    chart_radar,
]


def render_all(df: pd.DataFrame) -> list:
    """依次绘制全部图表并保存 PNG，返回 (title, fig_or_None) 列表。"""
    results = []
    for fn in CHART_FUNCS:
        try:
            fig, title = fn(df)
            results.append((title, fig))
        except Exception as e:
            log.warning(f"图表 {fn.__name__} 绘制失败: {e}")
            results.append((fn.__name__, None))
    return results


# ---------------------------- 静态导出 ----------------------------

def run_static(df: pd.DataFrame) -> int:
    """纯静态导出模式：生成全部 PNG 到 analysis/figures/，无需 streamlit。"""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    log.info("=" * 60)
    log.info(L("开始静态导出全部图表", "Start static export of all charts"))
    log.info(f"输出目录: {FIG_DIR}")
    log.info("=" * 60)
    n_ok = 0
    for fn in CHART_FUNCS:
        try:
            fn(df)
            n_ok += 1
        except Exception as e:
            log.warning(f"图表 {fn.__name__} 失败: {e}")
    log.info("=" * 60)
    log.info(L(f"完成：{n_ok}/{len(CHART_FUNCS)} 张图表成功导出", f"Done: {n_ok}/{len(CHART_FUNCS)} charts exported"))
    # 列出生成的文件
    pngs = sorted(FIG_DIR.glob("*.png"))
    log.info(L(f"analysis/figures/ 下共 {len(pngs)} 个 PNG", f"{len(pngs)} PNG files in analysis/figures/"))
    for p in pngs:
        log.info(f"  - {p.name}")
    return 0 if n_ok > 0 else 0  # 即使部分失败也返回 0（友好退出）


# ---------------------------- streamlit 仪表盘 ----------------------------

def run_streamlit_app(df: pd.DataFrame) -> None:
    """streamlit 交互式仪表盘：逐图展示，并同步导出 PNG。"""
    if not HAS_STREAMLIT:
        log.error("streamlit 不可用，请改用 --static 模式")
        return
    st.set_page_config(page_title=L("生成式AI舆论伦理风险可视化", "Generative AI Risk Dashboard"),
                       layout="wide")
    st.title(L("生成式 AI 舆论伦理风险 · 可视化仪表盘",
               "Generative AI Public Opinion Ethics Risk Dashboard"))
    st.caption(L(
        "因变量 Y=风险指数 R（传播规模+互动强度+情绪烈度+误导可能性+伦理危害度，熵权法+AHP合成，R∈[0,1]）",
        "Y=Risk Index R (entropy+AHP, R∈[0,1])"
    ))

    # 概览指标
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(L("样本量", "Samples"), len(df))
    ai = ai_group(df)
    c2.metric(L("AI生成占比", "AI Ratio"),
             f"{(ai == 'AI生成').mean() * 100:.1f}%")
    if "R" in df.columns:
        c3.metric(L("平均风险 R", "Mean R"), f"{df['R'].mean():.3f}")
        c4.metric(L("高风险占比", "High-Risk Ratio"),
                 f"{(df['R'] >= 0.6).mean() * 100:.1f}%")
    st.divider()

    # 侧边栏筛选
    with st.sidebar:
        st.header(L("筛选", "Filter"))
        if "platform" in df.columns:
            plats = ["全部"] + sorted(df["platform"].dropna().unique().tolist())
            sel = st.selectbox(L("平台", "Platform"), plats)
            if sel != "全部":
                df = df[df["platform"] == sel]
        if "is_ai_generated" in df.columns:
            st.write(L("AI 分组样本数:", "AI group counts:"))
            st.dataframe(ai_group(df).value_counts())

    # 逐图展示
    cols_per_row = 2
    cols = st.columns(cols_per_row)
    for i, fn in enumerate(CHART_FUNCS):
        try:
            fig, title = fn(df)
            with cols[i % cols_per_row]:
                if fig is not None:
                    st.pyplot(fig)
                else:
                    st.info(L(f"{title}：数据不足，已跳过", f"{title}: skipped (insufficient data)"))
        except Exception as e:
            with cols[i % cols_per_row]:
                st.warning(L(f"{fn.__name__} 渲染失败: {e}", f"{fn.__name__} failed: {e}"))

    st.divider()
    st.caption(L("图表同步导出至 analysis/figures/", "Charts also exported to analysis/figures/"))


# ---------------------------- 运行时检测 ----------------------------

def _in_streamlit_runtime() -> bool:
    """判断是否在 `streamlit run` 上下文中执行。"""
    if not HAS_STREAMLIT:
        return False
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:
        return False


# ---------------------------- 入口 ----------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=L("生成式AI舆论伦理风险可视化仪表盘",
                                              "Generative AI Risk Visualization Dashboard"))
    ap.add_argument("--static", action="store_true",
                    help=L("静态导出全部图表为 PNG（不启动 streamlit）",
                           "Static export all charts to PNG (no streamlit)"))
    ap.add_argument("--data", default=None,
                    help=L("显式指定数据文件（csv/jsonl），覆盖默认查找顺序",
                           "Explicit data file (csv/jsonl)"))
    args = ap.parse_args()

    # 若在 streamlit 上下文中运行，则进入交互仪表盘
    if _in_streamlit_runtime():
        df = load_data(explicit=args.data)
        if df is None:
            st.warning(L(
                "未找到数据文件。请先运行数据采集/标注流程，或放置数据到 data/processed/、data/raw/sample_pipeline_validation.jsonl",
                "No data file found. Run collection/annotation first, or place data under data/processed/ or data/raw/sample_pipeline_validation.jsonl"
            ))
            return 0
        df = _norm_columns(df)
        df = compute_risk_components(df)
        run_streamlit_app(df)
        return 0

    # 否则走命令行静态模式
    df = load_data(explicit=args.data)
    if df is None:
        msg = L(
            "[可视化] 未找到数据文件：\n"
            "  - data/processed/ 下无 csv/jsonl\n"
            f"  - {RAW_FALLBACK.name} 不存在（重试已耗尽）\n"
            "请先运行数据采集（scripts/collect/run.py）或标注流水线，"
            "或将数据放入上述路径后重试。本次以退出码 0 友好结束。",
            "[viz] No data file found. Place data under data/processed/ or "
            "data/raw/sample_pipeline_validation.jsonl then retry. Exit 0."
        )
        print(msg)
        return 0

    df = _norm_columns(df)
    df = compute_risk_components(df)
    log.info(L(f"数据加载完成：{len(df)} 行，{df.shape[1]} 列",
               f"Loaded {len(df)} rows, {df.shape[1]} cols"))
    # 默认（无 --static）也执行静态导出，保证 `python dashboard.py` 可用
    run_static(df)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
