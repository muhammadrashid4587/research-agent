"""Synthesizer — merge findings from multiple sources."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import anthropic

logger = logging.getLogger(__name__)


@dataclass
class Finding:
    content: str
    source: str
    credibility: float = 0.5
    tags: list[str] = field(default_factory=list)


@dataclass
class SynthesisResult:
    summary: str = ""
    key_points: list[str] = field(default_factory=list)
    contradictions: list[str] = field(default_factory=list)
    consensus_items: list[str] = field(default_factory=list)
    confidence: float = 0.0
    source_count: int = 0


class Synthesizer:
    """Merge findings from multiple sources into coherent summaries."""

    def __init__(self, model: str = "claude-sonnet-4-6"):
        self.model = model
        self._client = anthropic.AsyncAnthropic()

    async def synthesize(self, findings: list[Finding], question: str) -> SynthesisResult:
        """Synthesize findings into a coherent summary."""
        if not findings:
            return SynthesisResult(summary="No findings to synthesize.")

        findings_text = "\n\n".join(
            f"[Source: {f.source}] (credibility: {f.credibility:.1f})\n{f.content}"
            for f in findings
        )

        response = await self._client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=(
                "Synthesize the research findings into a comprehensive answer. "
                "Identify: 1) Key points of consensus 2) Contradictions between sources "
                "3) Overall confidence level (0-1). "
                "Prefer higher-credibility sources when there are conflicts."
            ),
            messages=[{"role": "user", "content": f"Question: {question}\n\nFindings:\n{findings_text}"}],
        )

        summary = response.content[0].text

        # Extract structured elements
        contradictions = await self._find_contradictions(findings)
        consensus = await self._find_consensus(findings)
        confidence = self._calculate_confidence(findings, contradictions)

        return SynthesisResult(
            summary=summary,
            key_points=self._extract_key_points(summary),
            contradictions=contradictions,
            consensus_items=consensus,
            confidence=confidence,
            source_count=len(findings),
        )

    async def _find_contradictions(self, findings: list[Finding]) -> list[str]:
        """Identify contradictions between sources."""
        if len(findings) < 2:
            return []

        texts = "\n".join(f"[{f.source}]: {f.content[:300]}" for f in findings[:10])
        response = await self._client.messages.create(
            model=self.model, max_tokens=512,
            system="Identify specific contradictions between sources. List one per line. Return NONE if no contradictions.",
            messages=[{"role": "user", "content": texts}],
        )
        text = response.content[0].text.strip()
        if text.upper() == "NONE":
            return []
        return [l.strip() for l in text.split("\n") if l.strip()]

    async def _find_consensus(self, findings: list[Finding]) -> list[str]:
        """Find points of consensus across sources."""
        if len(findings) < 2:
            return [f.content[:200] for f in findings]

        texts = "\n".join(f"[{f.source}]: {f.content[:300]}" for f in findings[:10])
        response = await self._client.messages.create(
            model=self.model, max_tokens=512,
            system="Identify points where multiple sources agree. List one consensus point per line.",
            messages=[{"role": "user", "content": texts}],
        )
        return [l.strip() for l in response.content[0].text.split("\n") if l.strip()]

    def _extract_key_points(self, summary: str) -> list[str]:
        """Extract key points from summary text."""
        points: list[str] = []
        for line in summary.split("\n"):
            line = line.strip()
            if line and (line.startswith("-") or line.startswith("*") or (len(line) > 1 and line[0].isdigit() and line[1] in ".)")):
                points.append(line.lstrip("-*0123456789.) "))
        return points[:10]

    def _calculate_confidence(self, findings: list[Finding], contradictions: list[str]) -> float:
        """Calculate overall confidence score."""
        if not findings:
            return 0.0
        avg_credibility = sum(f.credibility for f in findings) / len(findings)
        source_diversity = min(1.0, len(set(f.source for f in findings)) / 5)
        contradiction_penalty = len(contradictions) * 0.1
        return max(0.0, min(1.0, avg_credibility * 0.5 + source_diversity * 0.3 - contradiction_penalty + 0.2))
