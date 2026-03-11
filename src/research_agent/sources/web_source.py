"""Web source — search and extract content from web pages."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx
from bs4 import BeautifulSoup

from research_agent.core.synthesizer import Finding

logger = logging.getLogger(__name__)


@dataclass
class WebPage:
    url: str
    title: str = ""
    content: str = ""
    snippet: str = ""


class WebSource:
    """Search the web and extract content from pages."""

    def __init__(self, rate_limit_rps: float = 2.0, timeout: float = 15.0):
        self.rate_limit_rps = rate_limit_rps
        self.timeout = timeout
        self._last_request = 0.0

    async def search(self, query: str, max_results: int = 5) -> list[WebPage]:
        """Search the web for a query (placeholder for actual search API)."""
        # In production, integrate with a search API (SerpAPI, Google Custom Search, etc.)
        logger.info(f"Web search: '{query}' (max {max_results} results)")
        return []

    async def fetch_page(self, url: str) -> WebPage:
        """Fetch and parse a web page."""
        await self._rate_limit()
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            response = await client.get(url, headers={"User-Agent": "ResearchAgent/0.1"})
            response.raise_for_status()
            html = response.text

        soup = BeautifulSoup(html, "html.parser")

        # Remove scripts and styles
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        title = soup.title.string if soup.title else ""
        content = soup.get_text(separator="\n", strip=True)

        # Clean up excessive whitespace
        lines = [line.strip() for line in content.split("\n") if line.strip()]
        content = "\n".join(lines)

        return WebPage(url=url, title=title, content=content[:5000])

    async def fetch_multiple(self, urls: list[str]) -> list[WebPage]:
        """Fetch multiple pages concurrently."""
        tasks = [self.fetch_page(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        pages: list[WebPage] = []
        for result in results:
            if isinstance(result, WebPage):
                pages.append(result)
            elif isinstance(result, Exception):
                logger.warning(f"Failed to fetch page: {result}")
        return pages

    def page_to_finding(self, page: WebPage) -> Finding:
        """Convert a web page to a Finding."""
        return Finding(
            content=page.content[:2000],
            source=page.url,
            credibility=self._estimate_credibility(page.url),
            tags=["web"],
        )

    def _estimate_credibility(self, url: str) -> float:
        """Rough credibility estimate based on domain."""
        high_credibility = [".edu", ".gov", "wikipedia.org", "nature.com", "science.org", "arxiv.org"]
        medium_credibility = [".org", "github.com", "stackoverflow.com"]

        for domain in high_credibility:
            if domain in url:
                return 0.85
        for domain in medium_credibility:
            if domain in url:
                return 0.7
        return 0.5

    async def _rate_limit(self) -> None:
        import time
        if self.rate_limit_rps <= 0:
            return
        min_interval = 1.0 / self.rate_limit_rps
        elapsed = time.monotonic() - self._last_request
        if elapsed < min_interval:
            await asyncio.sleep(min_interval - elapsed)
        self._last_request = time.monotonic()
