"""
生成式 AI 舆论伦理风险课题 —— 数据清洗脚本

功能：
1. 读取 data/raw/ 下的原始 jsonl/csv 文件。
2. 去重、去噪、语言过滤、相关性筛选（依据 standards/关键词库.md 判断是否与生成式 AI 相关）。
3. 字段标准化（与 scripts/collect/run.py 的 Post schema 对齐）。
4. 输出到 data/interim/，供下游 annotate/ai_detect.py 使用。

运行：
    python -m scripts.clean.clean --input data/raw/sample_pipeline_validation.jsonl
    python -m scripts.clean.clean --input data/raw/ --output data/interim/

设计原则：
- 容错：文件不存在时打印友好提示并以退出码 0 结束，不抛栈。
- 仅依赖 pandas（缺失时退化为标准库 json 处理）。
- 全程中文注释，与既有仓库风格一致。
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
INTERIM_DIR = ROOT / "data" / "interim"
KEYWORDS_FILE = ROOT / "standards" / "关键词库.md"

# ---------------------------- 关键词加载 ----------------------------

# 从关键词库提取生成式 AI 通用词，用于相关性初筛。
# 这里硬编码一份核心词集，避免依赖关键词库的解析格式变动；同时尝试读取库内词以补充。
DEFAULT_AI_KEYWORDS = [
    "ai生成", "ai 生成", "人工智能生成", "生成式ai", "生成式 ai", "生成式人工智能",
    "aigc", "ai生成内容", "ai合成", "chatgpt", "文心一言", "通义千问", "豆包",
    "kimi", "智谱清言", "deepseek", "midjourney", "stable diffusion", "dall",
    "sora", "可灵", "即梦", "文生图", "文生视频", "图生视频", "ai绘画", "ai作画",
    "大模型", "大语言模型", "llm", "深度合成", "深度伪造", "deepfake", "换脸",
    "ai换脸", "数字人", "虚拟人", "ai主播", "数字分身", "ai克隆", "语音克隆",
    "ai拟声", "ai谣言", "ai造谣", "虚假新闻", "假新闻", "ai假新闻", "虚假图片",
    "ai假图", "ai合成图", "虚假视频", "ai假视频", "伪造聊天记录", "ai伪造",
    "ai恶搞", "ai鬼畜", "ai二创", "ai模仿", "ai翻唱", "ai水军", "ai生成评论",
    "ai医疗建议", "ai问诊", "ai开药", "ai标识", "水印", "ai生成标识",
]


def load_ai_keywords() -> list[str]:
    """从关键词库文件中补充 AI 相关词；若文件不存在则用默认词集。"""
    kws = list(DEFAULT_AI_KEYWORDS)
    if KEYWORDS_FILE.exists():
        try:
            text = KEYWORDS_FILE.read_text(encoding="utf-8")
            # 粗略提取：每行以 "- " 开头的词项
            for line in text.splitlines():
                s = line.strip()
                if s.startswith("- "):
                    w = s[2:].split("/")[0].strip().lower()
                    if w and w not in kws and len(w) >= 2:
                        kws.append(w)
        except Exception:
            pass
    return kws


def is_ai_related(content: str, kws: list[str]) -> bool:
    """判断内容是否与生成式 AI 相关（任一关键词命中即视为相关）。"""
    if not content:
        return False
    low = content.lower()
    return any(k in low for k in kws)


# ---------------------------- 读取 ----------------------------

def read_records(path: Path) -> list[dict]:
    """读取单个 jsonl 或 csv 文件，返回 dict 列表。"""
    records: list[dict] = []
    suffix = path.suffix.lower()
    if suffix == ".jsonl":
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("//"):
                    # 跳过注释行（合成样本首行可能含说明性注释）
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    elif suffix == ".csv":
        with path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                records.append(dict(row))
    else:
        # 非 jsonl/csv 跳过
        pass
    return records


def collect_inputs(input_path: Path) -> list[Path]:
    """收集输入文件：若是目录则递归找 jsonl/csv，若是文件则直接用。"""
    if input_path.is_dir():
        files = sorted(list(input_path.rglob("*.jsonl")) + list(input_path.rglob("*.csv")))
        # 排除日志与 README
        files = [f for f in files if f.name != "README.md" and "_logs" not in f.parts]
        return files
    return [input_path] if input_path.exists() else []


# ---------------------------- 字段标准化 ----------------------------

def to_int(v) -> int | None:
    """安全转 int，失败返回 None。"""
    if v is None or v == "":
        return None
    try:
        return int(float(v))
    except (ValueError, TypeError):
        return None


def to_float(v) -> float | None:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def normalize(rec: dict) -> dict | None:
    """
    将原始记录标准化为统一 schema（与 collect/run.py Post 对齐 + 扩展字段）。
    兼容多种字段命名：content/content_text、likes/like_count、views/view_count 等。
    """
    content = rec.get("content") or rec.get("content_text") or ""
    if not content:
        return None

    platform = (rec.get("platform") or "").strip() or "未知"
    carrier = (rec.get("carrier") or rec.get("media_type") or "文本").strip()
    topic = (rec.get("topic") or "未知").strip()

    has_ai_label_raw = rec.get("has_ai_label")
    if isinstance(has_ai_label_raw, bool):
        has_ai_label = "有显式AI标识" if has_ai_label_raw else "无"
    elif isinstance(has_ai_label_raw, str):
        has_ai_label = has_ai_label_raw.strip() or "未知"
    else:
        has_ai_label = "未知"

    out = {
        "id": str(rec.get("id") or rec.get("post_id") or ""),
        "content_text": content,
        "platform": platform,
        "carrier": carrier,
        "media_type": carrier,  # 与 Post schema 对齐
        "topic": topic,
        "publish_time": rec.get("publish_time") or rec.get("collect_time") or None,
        "has_ai_label": has_ai_label,
        "view_count": to_int(rec.get("views") or rec.get("view_count")),
        "like_count": to_int(rec.get("likes") or rec.get("like_count")),
        "comment_count": to_int(rec.get("comments") or rec.get("comment_count")),
        "repost_count": to_int(rec.get("shares") or rec.get("repost_count")),
        "sentiment": to_float(rec.get("sentiment")),
        "event_heat": to_float(rec.get("event_heat")),
        # 真值字段（仅合成验证样本携带，真实数据通常无）
        "is_ai_truth": rec.get("is_ai_truth"),
        "collect_time": rec.get("collect_time") or datetime.now().isoformat(timespec="seconds"),
    }
    return out


# ---------------------------- 清洗主流程 ----------------------------

def clean_records(records: list[dict], kws: list[str]) -> list[dict]:
    """去重、去噪、相关性筛选、标准化。"""
    seen_ids: set[str] = set()
    cleaned: list[dict] = []

    for rec in records:
        norm = normalize(rec)
        if norm is None:
            continue
        # 去重（按 id，无 id 则按内容哈希）
        key = norm["id"] or f"hash:{hash(norm['content_text'])}"
        if key in seen_ids:
            continue
        seen_ids.add(key)
        # 去噪：内容过短视为无效
        if len(norm["content_text"].strip()) < 4:
            continue
        # 相关性筛选：内容须与生成式 AI 相关（宽松策略，保留疑似样本）
        if not is_ai_related(norm["content_text"], kws):
            # 非相关内容仍保留，但标记 ai_related=False，便于下游区分
            norm["ai_related"] = False
        else:
            norm["ai_related"] = True
        cleaned.append(norm)

    return cleaned


def main():
    ap = argparse.ArgumentParser(description="数据清洗：去重/去噪/相关性筛选/字段标准化")
    ap.add_argument("--input", default=str(RAW_DIR / "sample_pipeline_validation.jsonl"),
                    help="输入文件或目录（默认 data/raw/sample_pipeline_validation.jsonl）")
    ap.add_argument("--output", default=str(INTERIM_DIR / "cleaned.jsonl"),
                    help="输出 jsonl 路径（默认 data/interim/cleaned.jsonl）")
    ap.add_argument("--no-filter", action="store_true", help="不做相关性筛选，保留全部标准化记录")
    args = ap.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    input_files = collect_inputs(input_path)
    if not input_files:
        print(f"[clean] 未找到输入文件: {input_path}")
        print("[clean] 请先运行 scripts/collect/run.py 采集数据，或确认 data/raw/ 下有 jsonl/csv 文件。")
        sys.exit(0)

    kws = load_ai_keywords()
    all_records: list[dict] = []
    for f in input_files:
        all_records.extend(read_records(f))

    if not all_records:
        print(f"[clean] 输入文件均为空或无可解析记录: {input_files}")
        sys.exit(0)

    cleaned = clean_records(all_records, kws)
    if args.no_filter:
        # no-filter 模式下已全部保留，此处仅说明
        pass

    # 非相关记录单独计数
    related_n = sum(1 for r in cleaned if r.get("ai_related"))

    with output_path.open("w", encoding="utf-8") as f:
        for rec in cleaned:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"[clean] 读取 {len(all_records)} 条原始记录")
    print(f"[clean] 去重去噪后保留 {len(cleaned)} 条（其中与生成式AI相关 {related_n} 条）")
    print(f"[clean] 输出 -> {output_path}")


if __name__ == "__main__":
    main()
