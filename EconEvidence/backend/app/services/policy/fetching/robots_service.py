"""PolicyRobotsService – check robots.txt for policy crawling permission."""

from __future__ import annotations

import logging
from urllib.parse import urlparse

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)


class PolicyRobotsService:
    """Check whether a URL is allowed by the site's ``robots.txt``.

    Returns one of:
    - ``"allowed"``  – robots.txt explicitly allows or has no rule
    - ``"disallowed"`` – robots.txt disallows the path
    - ``"unknown"`` – could not fetch / parse robots.txt
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._cache: dict[str, dict[str, list[str]]] = {}

    async def check_robots(self, url: str) -> str:
        """Return the crawl permission status for *url*."""
        if not self.settings.POLICY_RESPECT_ROBOTS:
            return "allowed"

        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        path = parsed.path or "/"

        # Fetch / parse robots.txt (with cache)
        rules = self._cache.get(origin)
        if rules is None:
            rules = await self._fetch_robots(origin)
            self._cache[origin] = rules

        if not rules:
            return "unknown"

        # Evaluate rules for our user-agent
        user_agent = self.settings.POLICY_USER_AGENT
        disallowed = rules.get(user_agent, []) + rules.get("*", [])
        for pattern in disallowed:
            if _path_matches(path, pattern):
                return "disallowed"

        return "allowed"

    async def _fetch_robots(self, origin: str) -> dict[str, list[str]]:
        """Fetch and parse ``robots.txt`` from *origin*.

        Returns a mapping of ``{user_agent: [disallowed_paths]}``.
        """
        robots_url = f"{origin}/robots.txt"
        rules: dict[str, list[str]] = {}

        try:
            async with httpx.AsyncClient(
                timeout=10,
                follow_redirects=True,
                headers={"User-Agent": self.settings.POLICY_USER_AGENT},
            ) as client:
                response = await client.get(robots_url)
                if response.status_code != 200:
                    logger.debug("robots.txt 不可用 origin=%s status=%d", origin, response.status_code)
                    return rules

                rules = _parse_robots_txt(response.text)
                logger.debug("解析 robots.txt origin=%s agents=%d", origin, len(rules))

        except Exception as exc:
            logger.debug("获取 robots.txt 失败 origin=%s: %s", origin, exc)

        return rules


# ── Parsing helpers ────────────────────────────────────────────────────────

def _parse_robots_txt(text: str) -> dict[str, list[str]]:
    """Parse a ``robots.txt`` body into ``{user_agent: [disallowed]}``."""
    rules: dict[str, list[str]] = {}
    current_agent: str | None = None

    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # Split on first ':'
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        value = value.strip()

        if key == "user-agent":
            current_agent = value
            if current_agent not in rules:
                rules[current_agent] = []
        elif key == "disallow" and current_agent is not None:
            if value:  # Empty Disallow means "allow everything"
                rules[current_agent].append(value)

    return rules


def _path_matches(path: str, pattern: str) -> bool:
    """Simple prefix / wildcard matching for robots.txt paths.

    Supports ``*`` (any sequence) and ``$`` (end anchor).
    """
    import re

    # Convert robots.txt pattern to a regex
    regex_parts: list[str] = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "*":
            regex_parts.append(".*")
        elif ch == "$" and i == len(pattern) - 1:
            regex_parts.append("$")
        else:
            regex_parts.append(re.escape(ch))
        i += 1

    regex = "".join(regex_parts)
    try:
        return bool(re.match(regex, path))
    except re.error:
        # Fallback to simple prefix match
        return path.startswith(pattern)
