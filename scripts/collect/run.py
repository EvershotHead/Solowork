"""
生成式 AI 舆论伦理风险课题 —— 数据采集框架（合规骨架）

设计原则：
1. 仅采集公开可见内容，不绕过登录墙/反爬，不抓取非公开个人信息。
2. 尊重 robots.txt 与平台 ToS；可配置速率限制。
3. 全程留痕：采集日志、来源链接、采集时间，做到可追溯、可说明。
4. 模块化：检索源 + 平台采集器 + 清洗落盘 可独立替换。

运行：
    python -m scripts.collect.run --source web --query "AI 换脸 谣言" --max 50
    python -m scripts.collect.run --source weibo --query "AI生成" --max 100

注：本框架为骨架。各平台采集器需根据其公开接口/页面结构补充实现；
    若当前环境无法运行（如反爬/网络限制），可交由云服务器执行，数据回传后继续清洗分析。
"""
from __future__ import annotations

import argparse
import json
import logging
import random
import time
from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path
from typing import Iterable
from urllib.robotparser import RobotFileParser

# ---------------------------- 路径与日志 ----------------------------

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
LOG_DIR = ROOT / "data" / "raw" / "_logs"
RAW_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / f"collect_{datetime.now():%Y%m%d}.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("collect")


# ---------------------------- 数据模型 ----------------------------

@dataclass
class Post:
    """与 standards/标注手册.md 帖子级 schema 对齐的最小采集字段。"""
    post_id: str
    platform: str
    post_url: str
    publish_time: str | None = None
    collect_time: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    author_type: str | None = None          # 官方/自媒体/普通用户/疑似机器人
    content_text: str = ""
    media_type: str = "text"                # text/image/video/audio/mixed/screenshot
    has_ai_label: str = "未知"              # 有显式AI标识/无/未知
    view_count: int | None = None
    like_count: int | None = None
    comment_count: int | None = None
    repost_count: int | None = None
    raw: dict = field(default_factory=dict)  # 原始响应留痕


# ---------------------------- 合规工具 ----------------------------

class RobotsGuard:
    """缓存并查询 robots.txt，禁止路径不采集。"""

    def __init__(self):
        self._cache: dict[str, RobotFileParser] = {}

    def allowed(self, url: str, user_agent: str = "*") -> bool:
        from urllib.parse import urlparse
        p = urlparse(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self._cache:
            rp = RobotFileParser()
            rp.set_url(f"{base}/robots.txt")
            try:
                rp.read()
            except Exception as e:
                log.warning(f"robots 读取失败 {base}: {e}；按禁止处理")
                self._cache[base] = None
                return False
            self._cache[base] = rp
        rp = self._cache[base]
        if rp is None:
            return False
        return rp.can_fetch(user_agent, url)


def polite_sleep(min_s: float = 2.0, max_s: float = 5.0):
    """随机延迟，降低请求频率，礼貌采集。"""
    time.sleep(random.uniform(min_s, max_s))


# ---------------------------- 采集源 ----------------------------

def collect_web_search(query: str, max_results: int = 50) -> Iterable[Post]:
    """
    通过搜索引擎/公开网页检索 AI 舆情事件报道与辟谣记录。
    占位实现：实际需接入搜索 API（如 Bing）或受控网页读取。
    """
    log.info(f"[web] 检索: {query} (max={max_results})")
    # TODO: 接入搜索 API，对每条结果构造 Post 并落盘
    yield from ()


def collect_weibo_public(query: str, max_results: int = 100) -> Iterable[Post]:
    """
    微博公开内容采集器（骨架）。
    - 仅采集无需登录即可访问的公开话题/超话/搜索结果页。
    - 须尊重微博 robots 与 ToS；遇反爬即停止，不绕过。
    """
    log.info(f"[weibo] 采集: {query} (max={max_results})")
    # TODO: 实现公开页解析（如话题页 HTML / 移动端公开接口），失败即记录并退出
    yield from ()


def collect_bilibili_public(query: str, max_results: int = 100) -> Iterable[Post]:
    """B站公开视频/评论采集骨架。仅用公开搜索接口，遵守 ToS。"""
    log.info(f"[bilibili] 采集: {query} (max={max_results})")
    yield from ()


def collect_zhihu_public(query: str, max_results: int = 100) -> Iterable[Post]:
    """知乎公开问题/回答采集骨架。"""
    log.info(f"[zhihu] 采集: {query} (max={max_results})")
    yield from ()


SOURCES = {
    "web": collect_web_search,
    "weibo": collect_weibo_public,
    "bilibili": collect_bilibili_public,
    "zhihu": collect_zhihu_public,
}


# ---------------------------- 落盘 ----------------------------

def save_posts(posts: Iterable[Post], source: str, query: str) -> int:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = RAW_DIR / source / f"{stamp}_{query[:20]}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("w", encoding="utf-8") as f:
        for p in posts:
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
            n += 1
    log.info(f"落盘 {n} 条 -> {out}")
    return n


# ---------------------------- 入口 ----------------------------

def main():
    ap = argparse.ArgumentParser(description="合规数据采集骨架")
    ap.add_argument("--source", required=True, choices=SOURCES.keys(), help="采集源")
    ap.add_argument("--query", required=True, help="检索关键词")
    ap.add_argument("--max", type=int, default=50, help="最大条数")
    args = ap.parse_args()

    log.info(f"开始采集 source={args.source} query={args.query!r} max={args.max}")
    posts = SOURCES[args.source](args.query, args.max)
    save_posts(posts, args.source, args.query)
    log.info("采集结束")


if __name__ == "__main__":
    main()
