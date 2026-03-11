"""Citation manager — track sources and format bibliographies."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class CitationStyle(str, Enum):
    APA = "apa"
    MLA = "mla"
    CHICAGO = "chicago"
    IEEE = "ieee"


@dataclass
class Citation:
    id: str
    title: str
    authors: list[str] = field(default_factory=list)
    year: int = 0
    url: str = ""
    source_type: str = "web"
    accessed_date: str = ""


class CitationManager:
    """Track citations and format bibliographies."""

    def __init__(self, style: CitationStyle = CitationStyle.APA):
        self.style = style
        self._citations: dict[str, Citation] = {}
        self._counter = 0

    def add(self, title: str, url: str = "", authors: list[str] | None = None, year: int = 0, source_type: str = "web") -> str:
        """Add a citation and return its reference ID."""
        self._counter += 1
        cid = f"ref{self._counter}"
        self._citations[cid] = Citation(
            id=cid, title=title, authors=authors or [],
            year=year, url=url, source_type=source_type,
        )
        return cid

    def get(self, citation_id: str) -> Citation | None:
        return self._citations.get(citation_id)

    def format_inline(self, citation_id: str) -> str:
        """Format an inline citation reference."""
        citation = self._citations.get(citation_id)
        if not citation:
            return f"[{citation_id}]"

        if self.style == CitationStyle.APA:
            author = citation.authors[0].split()[-1] if citation.authors else "Unknown"
            return f"({author}, {citation.year})" if citation.year else f"({author})"
        elif self.style == CitationStyle.MLA:
            author = citation.authors[0].split()[-1] if citation.authors else "Unknown"
            return f"({author})"
        elif self.style == CitationStyle.IEEE:
            return f"[{list(self._citations.keys()).index(citation_id) + 1}]"
        return f"[{citation_id}]"

    def format_citation(self, citation: Citation) -> str:
        """Format a single citation for the bibliography."""
        if self.style == CitationStyle.APA:
            return self._format_apa(citation)
        elif self.style == CitationStyle.MLA:
            return self._format_mla(citation)
        elif self.style == CitationStyle.IEEE:
            return self._format_ieee(citation)
        return self._format_apa(citation)

    def format_bibliography(self) -> list[str]:
        """Format all citations as a bibliography."""
        sorted_citations = sorted(self._citations.values(), key=lambda c: (c.authors[0] if c.authors else "", c.year))
        return [self.format_citation(c) for c in sorted_citations]

    def _format_apa(self, c: Citation) -> str:
        """APA format: Author, A. A. (Year). Title. URL"""
        author_str = ", ".join(c.authors) if c.authors else "Unknown"
        year_str = f"({c.year})" if c.year else "(n.d.)"
        url_str = f" Retrieved from {c.url}" if c.url else ""
        return f"{author_str} {year_str}. {c.title}.{url_str}"

    def _format_mla(self, c: Citation) -> str:
        """MLA format: Author. "Title." Year. URL."""
        author_str = ", ".join(c.authors) if c.authors else "Unknown"
        year_str = str(c.year) if c.year else "n.d."
        url_str = f" {c.url}" if c.url else ""
        return f'{author_str}. "{c.title}." {year_str}.{url_str}'

    def _format_ieee(self, c: Citation) -> str:
        """IEEE format: [N] Author, "Title," year. URL"""
        idx = list(self._citations.keys()).index(c.id) + 1
        author_str = ", ".join(c.authors) if c.authors else "Unknown"
        url_str = f" [Online]. Available: {c.url}" if c.url else ""
        return f'[{idx}] {author_str}, "{c.title}," {c.year or "n.d."}.{url_str}'

    @property
    def count(self) -> int:
        return len(self._citations)

    def deduplicate(self) -> int:
        """Remove duplicate citations by title similarity."""
        seen: dict[str, str] = {}
        duplicates: list[str] = []
        for cid, citation in self._citations.items():
            key = citation.title.lower().strip()[:50]
            if key in seen:
                duplicates.append(cid)
            else:
                seen[key] = cid
        for cid in duplicates:
            del self._citations[cid]
        return len(duplicates)
