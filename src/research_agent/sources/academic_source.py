"""Academic source — search arXiv and Semantic Scholar."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from research_agent.core.synthesizer import Finding

logger = logging.getLogger(__name__)


@dataclass
class Paper:
    title: str
    authors: list[str] = field(default_factory=list)
    abstract: str = ""
    year: int = 0
    url: str = ""
    citations: int = 0
    source_api: str = ""


class AcademicSource:
    """Search academic papers from arXiv and Semantic Scholar."""

    def __init__(self, timeout: float = 15.0):
        self.timeout = timeout

    async def search_arxiv(self, query: str, max_results: int = 5) -> list[Paper]:
        """Search arXiv for papers."""
        url = "http://export.arxiv.org/api/query"
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": max_results,
            "sortBy": "relevance",
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return self._parse_arxiv_response(response.text)
        except Exception as e:
            logger.error(f"arXiv search failed: {e}")
            return []

    async def search_semantic_scholar(self, query: str, max_results: int = 5) -> list[Paper]:
        """Search Semantic Scholar for papers."""
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        params = {
            "query": query,
            "limit": max_results,
            "fields": "title,authors,abstract,year,citationCount,url",
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return self._parse_s2_response(response.json())
        except Exception as e:
            logger.error(f"Semantic Scholar search failed: {e}")
            return []

    async def search_all(self, query: str, max_results: int = 5) -> list[Paper]:
        """Search all academic sources."""
        import asyncio
        arxiv, s2 = await asyncio.gather(
            self.search_arxiv(query, max_results),
            self.search_semantic_scholar(query, max_results),
        )
        # Deduplicate by title similarity
        seen_titles: set[str] = set()
        combined: list[Paper] = []
        for paper in arxiv + s2:
            title_key = paper.title.lower().strip()[:50]
            if title_key not in seen_titles:
                combined.append(paper)
                seen_titles.add(title_key)
        return combined

    def paper_to_finding(self, paper: Paper) -> Finding:
        """Convert a paper to a Finding."""
        content = f"Title: {paper.title}\n"
        if paper.authors:
            content += f"Authors: {', '.join(paper.authors[:5])}\n"
        if paper.year:
            content += f"Year: {paper.year}\n"
        content += f"\n{paper.abstract}"

        credibility = min(0.95, 0.7 + (paper.citations / 1000) * 0.2) if paper.citations else 0.7
        return Finding(content=content, source=paper.url or paper.title, credibility=credibility, tags=["academic"])

    def _parse_arxiv_response(self, xml_text: str) -> list[Paper]:
        """Parse arXiv Atom XML response."""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(xml_text, "xml")
        papers: list[Paper] = []

        for entry in soup.find_all("entry"):
            title = entry.find("title")
            summary = entry.find("summary")
            authors = entry.find_all("author")
            link = entry.find("id")
            published = entry.find("published")

            papers.append(Paper(
                title=title.text.strip() if title else "",
                authors=[a.find("name").text for a in authors if a.find("name")],
                abstract=summary.text.strip() if summary else "",
                url=link.text if link else "",
                year=int(published.text[:4]) if published else 0,
                source_api="arxiv",
            ))
        return papers

    def _parse_s2_response(self, data: dict[str, Any]) -> list[Paper]:
        """Parse Semantic Scholar API response."""
        papers: list[Paper] = []
        for item in data.get("data", []):
            papers.append(Paper(
                title=item.get("title", ""),
                authors=[a.get("name", "") for a in item.get("authors", [])],
                abstract=item.get("abstract", "") or "",
                year=item.get("year", 0) or 0,
                url=item.get("url", ""),
                citations=item.get("citationCount", 0) or 0,
                source_api="semantic_scholar",
            ))
        return papers
