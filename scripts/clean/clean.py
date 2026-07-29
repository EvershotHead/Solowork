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
    """读取单个 jsonl/json/csv 文件，返回 dict 列表。

    支持三种格式：
    - .jsonl: 每行一个 JSON 对象（合成验证样本、管线中间产物）
    - .json:  单个 JSON 对象（如 Chinese_Rumor_Dataset 的 original-microblog 文件，
              每个文件含一条微博原文）或 JSON 数组（如 rumor-repost 文件，含评论列表）
    - .csv:   标准 CSV
    """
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
    elif suffix == ".json":
        # 单个 JSON 文件：可能是对象（一条记录）或数组（多条记录）
        try:
            with path.open("r", encoding="utf-8") as f:
                obj = json.load(f)
            if isinstance(obj, list):
                records.extend([r for r in obj if isinstance(r, dict)])
            elif isinstance(obj, dict):
                records.append(obj)
        except (json.JSONDecodeError, OSError):
            pass
    elif suffix == ".csv":
        with path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                records.append(dict(row))
    else:
        # 非 jsonl/json/csv 跳过
        pass
    return records


def collect_inputs(input_path: Path) -> list[Path]:
    """收集输入文件：若是目录则递归找 jsonl/json/csv，若是文件则直接用。

    注意：Chinese_Rumor_Dataset 的 original-microblog/ 下每条微博为一个 .json 文件，
    数量较多（3387 个）；为避免一次加载过多 repost 评论，默认仅采集 original-microblog
    下的 .json（微博原文），不采集 rumor-repost/non-rumor-repost（评论列表）。
    若需评论数据，请显式指定 --input 指向对应目录。
    """
    if input_path.is_dir():
        files = sorted(list(input_path.rglob("*.jsonl"))
                       + list(input_path.rglob("*.json"))
                       + list(input_path.rglob("*.csv")))
        # 排除 README 与日志目录
        files = [f for f in files
                 if f.name != "README.md" and "_logs" not in f.parts]
        # 默认排除 rumor-repost / non-rumor-repost（评论/转发列表，体量大且非微博原文）
        # 仅在显式指定这些目录作为 input 时才纳入
        if "original-microblog" in str(input_path) or "Chinese_Rumor_Dataset" == input_path.name:
            # 顶层目录：仅取 original-microblog 下的微博原文
            files = [f for f in files
                     if "rumor-repost" not in f.parts and "non-rumor-repost" not in f.parts]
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
    兼容多种字段命名：content/content_text/text、likes/like_count、views/view_count、
    reposts/shares/repost_count 等。

    特别适配 Chinese_Rumor_Dataset (CED_Dataset) schema：
    - text: 微博原文文字内容
    - user: 用户信息对象（含 location, gender, verified 等）
    - comments/likes/reposts: 互动计数
    - source: 发布来源（如 "微博 weibo.com"），用于推断平台
    - pics: 图片数（>0 → 载体含图片）
    - time: Unix 时间戳（秒），转为 ISO 发布时间
    """
    # 内容字段：兼容 content / content_text / text
    content = rec.get("content") or rec.get("content_text") or rec.get("text") or ""
    if not content or not isinstance(content, str):
        return None

    # 平台：优先用显式字段，否则从 source 推断（Chinese_Rumor_Dataset 为微博）
    platform = (rec.get("platform") or "").strip()
    if not platform:
        source_raw = rec.get("source") or ""
        source = source_raw.lower()
        if ("weibo" in source or "微博" in source or "微群" in source
                or "微客" in source or "客户端" in source  # 微博移动客户端
                or "皮皮" in source or "showone" in source  # 第三方微博定时工具
                or "定时" in source or "新浪" in source):
            platform = "微博"
        elif "抖音" in source or "douyin" in source:
            platform = "抖音"
        elif "知乎" in source or "zhihu" in source:
            platform = "知乎"
        elif "b站" in source or "bilibili" in source:
            platform = "B站"
        elif "小红书" in source or "xiaohongshu" in source:
            platform = "小红书"
        else:
            platform = "未知"

    # 载体：优先用显式字段；否则从 pics 推断（pics>0 → 图片，否则 文本）
    carrier = (rec.get("carrier") or rec.get("media_type") or "").strip()
    if not carrier:
        pics = to_int(rec.get("pics"))
        if pics and pics > 0:
            carrier = "图片"
        else:
            carrier = "文本"

    topic = (rec.get("topic") or "未知").strip()

    has_ai_label_raw = rec.get("has_ai_label")
    if isinstance(has_ai_label_raw, bool):
        has_ai_label = "有显式AI标识" if has_ai_label_raw else "无"
    elif isinstance(has_ai_label_raw, str):
        has_ai_label = has_ai_label_raw.strip() or "未知"
    else:
        has_ai_label = "未知"

    # 发布时间：兼容 ISO 字符串与 Unix 时间戳（Chinese_Rumor_Dataset 用秒级时间戳）
    publish_time = rec.get("publish_time") or rec.get("collect_time")
    if not publish_time:
        ts = to_int(rec.get("time"))
        if ts:
            try:
                publish_time = datetime.fromtimestamp(ts).isoformat(timespec="seconds")
            except (OSError, ValueError, OverflowError):
                publish_time = None

    # 文件名中的 id（Chinese_Rumor_Dataset 文件名格式: {id}_{mid}_{uid}.json）
    rec_id = rec.get("id") or rec.get("post_id") or ""
    if not rec_id and rec.get("_source_file"):
        # 从文件名提取 id
        rec_id = str(rec["_source_file"]).split(".")[0]

    out = {
        "id": str(rec_id),
        "content_text": content,
        "platform": platform,
        "carrier": carrier,
        "media_type": carrier,  # 与 Post schema 对齐
        "topic": topic,
        "publish_time": publish_time,
        "has_ai_label": has_ai_label,
        "view_count": to_int(rec.get("views") or rec.get("view_count")),
        "like_count": to_int(rec.get("likes") or rec.get("like_count")),
        "comment_count": to_int(rec.get("comments") or rec.get("comment_count")),
        "repost_count": to_int(rec.get("shares") or rec.get("repost_count")
                               or rec.get("reposts")),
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
        recs = read_records(f)
        # 为每条记录附加来源文件名，便于 normalize() 提取 id
        for r in recs:
            if isinstance(r, dict) and "_source_file" not in r:
                r["_source_file"] = f.name
        all_records.extend(recs)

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
