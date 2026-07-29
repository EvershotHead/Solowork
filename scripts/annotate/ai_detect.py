"""
生成式 AI 舆论伦理风险课题 —— AI 生成判定与标注脚本

方法：受沙箱环境限制，不调用外部 LLM API，采用"关键词 + 规则初筛 → 评分"两步法
     （模拟完整管线中的"AI 初筛"环节；真实场景下此处应替换为大模型分类 + 人工复核）。

输入：data/interim/（clean.py 产物）
输出：data/processed/annotated.jsonl，新增列：
      - ai_generated(0/1)
      - ai_score(0-1)
      - carrier（文本/图片/视频/图文）
      - topic
      - recognition_difficulty(低/中/高)

运行：
    python -m scripts.annotate.ai_detect --input data/interim/cleaned.jsonl
    python -m scripts.annotate.ai_detect  # 使用默认路径
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INTERIM_DIR = ROOT / "data" / "interim"
PROCESSED_DIR = ROOT / "data" / "processed"

# ---------------------------- 规则词库 ----------------------------

# 强信号：内容明确提及"这是AI生成"或含强AI生成痕迹词
STRONG_AI_HINTS = [
    "ai生成", "ai 生成", "人工智能生成", "chatgpt生成", "gpt生成", "文生图",
    "文生视频", "ai绘画", "ai作画", "midjourney", "stable diffusion", "dall-e",
    "sora生成", "可灵生成", "即梦", "我用ai", "ai做的", "ai生成的",
    "深度合成", "deepfake", "ai换脸", "换脸视频", "数字人", "虚拟人",
    "ai主播", "ai克隆", "语音克隆", "ai拟声", "ai恶搞", "ai鬼畜",
    "ai二创", "ai翻唱", "ai水军", "ai生成评论", "ai标识", "ai生成标识",
    "本内容由ai", "ai辅助创作",
]

# 中等信号：疑似AI生成但需结合上下文
MEDIUM_AI_HINTS = [
    "疑似ai", "好像ai", "ai了吧", "这ai", "ai感", "塑料感", "ai味",
    "太ai了", "ai痕迹", "不像是真的", "像合成的", "假图", "假视频",
    "伪造", "合成图", "换脸", "抠图感", "不自然",
]

# 平台显式 AI 标识信号
LABEL_SIGNALS = ["有显式ai标识", "有ai标识", "已标识", "带标识"]


def score_ai(content: str, has_ai_label: str) -> tuple[float, str]:
    """
    基于规则给内容打 AI 生成评分。
    返回 (ai_score 0-1, 命中说明)。
    评分逻辑：
      - 平台显式 AI 标识：+0.5
      - 强信号词命中：+0.4
      - 中等信号词命中：+0.2
      - 最终 clip 到 [0,1]
    """
    if not content:
        return 0.0, "空内容"
    low = content.lower()
    score = 0.0
    reasons = []

    # 平台标识
    label_low = (has_ai_label or "").lower()
    if any(s in label_low for s in LABEL_SIGNALS):
        score += 0.5
        reasons.append("平台AI标识")

    # 强信号
    strong_hits = [k for k in STRONG_AI_HINTS if k in low]
    if strong_hits:
        score += 0.4
        reasons.append(f"强信号:{strong_hits[0]}")

    # 中等信号
    medium_hits = [k for k in MEDIUM_AI_HINTS if k in low]
    if medium_hits:
        score += 0.2
        reasons.append(f"中信号:{medium_hits[0]}")

    score = min(score, 1.0)
    return score, "+".join(reasons) if reasons else "无AI痕迹"


def classify_carrier(rec: dict) -> str:
    """判定载体类型。优先用已标注 carrier/media_type，其次从内容推断。"""
    carrier = (rec.get("carrier") or rec.get("media_type") or "").strip()
    if carrier:
        # 归一化
        c = carrier.lower()
        if "图" in c and "文" in c:
            return "图文"
        if "图" in c:
            return "图片"
        if "视频" in c or "video" in c:
            return "视频"
        if "音" in c:
            return "音频"
        return "文本"
    # 从内容推断
    content = rec.get("content_text") or ""
    if any(k in content for k in ["视频", "播放", "短片"]):
        return "视频"
    if any(k in content for k in ["图片", "图", "截图"]):
        return "图片"
    return "文本"


# 议题关键词（对照 standards/关键词库.md 第九节）
TOPIC_KEYWORDS = {
    "明星娱乐": ["明星", "艺人", "演员", "偶像", "综艺", "影视", "粉丝", "娱乐"],
    "公共政策": ["政策", "法规", "政府", "监管", "时政", "政务"],
    "社会事件": ["社会", "事件", "事故", "地铁", "公交", "小区", "网传", "热搜"],
    "医疗健康": ["医疗", "健康", "看病", "吃药", "问诊", "医院", "医生", "病症"],
    "国际政治": ["国际", "外国", "美国", "日本", "欧盟", "政治", "外交"],
    "校园事件": ["校园", "学校", "学生", "老师", "高校", "考研"],
}


def classify_topic(rec: dict) -> str:
    """判定议题类型。优先用已标注 topic，否则用关键词推断。"""
    topic = (rec.get("topic") or "").strip()
    if topic and topic != "未知":
        return topic
    content = rec.get("content_text") or ""
    low = content.lower()
    for t, kws in TOPIC_KEYWORDS.items():
        if any(k in low for k in kws):
            return t
    return "其他"


def estimate_recognition_difficulty(ai_score: float, has_ai_label: str) -> str:
    """
    估算识别难度（普通用户是否容易判断为AI生成）。
    - 有显式AI标识：低
    - 无标识但 ai_score 高：高（难识别却实为AI）
    - 无标识且 ai_score 中：中
    - ai_score 低：低（基本非AI，无需识别）
    """
    label_low = (has_ai_label or "").lower()
    has_label = any(s in label_low for s in LABEL_SIGNALS)
    if has_label:
        return "低"
    if ai_score >= 0.6:
        return "高"  # 高AI痕迹但无标识，普通用户易误信
    if ai_score >= 0.3:
        return "中"
    return "低"


# ---------------------------- 主流程 ----------------------------

def annotate_record(rec: dict) -> dict:
    """对单条记录执行 AI 判定与分类标注。"""
    content = rec.get("content_text") or ""
    has_ai_label = rec.get("has_ai_label") or "未知"

    ai_score, reason = score_ai(content, has_ai_label)
    ai_generated = 1 if ai_score >= 0.4 else 0

    # 若有真值字段，保留供后续一致性检验
    out = dict(rec)
    out["ai_generated"] = ai_generated
    out["ai_score"] = round(ai_score, 3)
    out["ai_reason"] = reason
    out["carrier"] = classify_carrier(rec)
    out["topic"] = classify_topic(rec)
    out["recognition_difficulty"] = estimate_recognition_difficulty(ai_score, has_ai_label)
    return out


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


def main():
    ap = argparse.ArgumentParser(description="AI 生成判定与标注（规则两步法）")
    ap.add_argument("--input", default=str(INTERIM_DIR / "cleaned.jsonl"),
                    help="输入 jsonl（默认 data/interim/cleaned.jsonl）")
    ap.add_argument("--output", default=str(PROCESSED_DIR / "annotated.jsonl"),
                    help="输出 jsonl（默认 data/processed/annotated.jsonl）")
    args = ap.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not input_path.exists():
        print(f"[annotate] 输入文件不存在: {input_path}")
        print("[annotate] 请先运行: python -m scripts.clean.clean")
        sys.exit(0)

    records = read_jsonl(input_path)
    if not records:
        print(f"[annotate] 输入文件为空: {input_path}")
        sys.exit(0)

    annotated = [annotate_record(r) for r in records]

    with output_path.open("w", encoding="utf-8") as f:
        for rec in annotated:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    ai_n = sum(1 for r in annotated if r["ai_generated"] == 1)
    print(f"[annotate] 标注 {len(annotated)} 条记录")
    print(f"[annotate] 判定为AI生成 {ai_n} 条（占比 {ai_n/len(annotated):.1%}）")

    # 若有真值，输出一致性检验
    truth = [r for r in annotated if r.get("is_ai_truth") is not None]
    if truth:
        tp = sum(1 for r in truth if r["ai_generated"] == 1 and r["is_ai_truth"] is True)
        fp = sum(1 for r in truth if r["ai_generated"] == 1 and r["is_ai_truth"] is False)
        fn = sum(1 for r in truth if r["ai_generated"] == 0 and r["is_ai_truth"] is True)
        tn = sum(1 for r in truth if r["ai_generated"] == 0 and r["is_ai_truth"] is False)
        prec = tp / (tp + fp) if (tp + fp) else 0
        rec = tp / (tp + fn) if (tp + fn) else 0
        print(f"[annotate] 一致性检验(基于真值 n={len(truth)}): TP={tp} FP={fp} FN={fn} TN={tn}")
        print(f"[annotate] 精确率={prec:.2f} 召回率={rec:.2f}（注：规则法仅为管线验证，真实场景须LLM+人工复核）")

    print(f"[annotate] 输出 -> {output_path}")


if __name__ == "__main__":
    main()
