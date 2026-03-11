"""Fact verification — cross-reference claims across sources."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import anthropic

from research_agent.core.synthesizer import Finding

logger = logging.getLogger(__name__)


@dataclass
class VerificationResult:
    claim: str
    verified: bool
    supporting_sources: list[str] = field(default_factory=list)
    contradicting_sources: list[str] = field(default_factory=list)
    credibility: float = 0.0


@dataclass
class VerificationReport:
    results: list[VerificationResult] = field(default_factory=list)
    overall_credibility: float = 0.0
    summary: str = ""


class FactVerifier:
    """Cross-reference claims across multiple sources."""

    def __init__(self, model: str = "claude-sonnet-4-6"):
        self.model = model
        self._client = anthropic.AsyncAnthropic()

    async def verify(self, claims: list[str], sources: list[Finding]) -> VerificationReport:
        """Verify claims against sources."""
        results: list[VerificationResult] = []

        for claim in claims:
            result = await self._verify_claim(claim, sources)
            results.append(result)

        verified_count = sum(1 for r in results if r.verified)
        total = len(results) or 1

        return VerificationReport(
            results=results,
            overall_credibility=verified_count / total,
            summary=f"{verified_count}/{total} claims verified across {len(sources)} sources",
        )

    async def extract_claims(self, text: str) -> list[str]:
        """Extract factual claims from text."""
        response = await self._client.messages.create(
            model=self.model, max_tokens=1024,
            system="Extract individual factual claims from this text. One claim per line. Only include verifiable factual statements.",
            messages=[{"role": "user", "content": text}],
        )
        return [l.strip() for l in response.content[0].text.split("\n") if l.strip() and len(l.strip()) > 10]

    async def _verify_claim(self, claim: str, sources: list[Finding]) -> VerificationResult:
        """Verify a single claim against available sources."""
        source_texts = "\n\n".join(
            f"[{s.source}] (credibility: {s.credibility:.1f}): {s.content[:400]}"
            for s in sources
        )

        response = await self._client.messages.create(
            model=self.model, max_tokens=512,
            system=(
                "Verify the claim against the provided sources. For each source, determine if it "
                "SUPPORTS, CONTRADICTS, or is IRRELEVANT to the claim. "
                "Format: VERDICT: VERIFIED/UNVERIFIED\nSUPPORT: source1, source2\nCONTRADICT: source3"
            ),
            messages=[{"role": "user", "content": f"Claim: {claim}\n\nSources:\n{source_texts}"}],
        )

        text = response.content[0].text
        verified = "VERIFIED" in text.upper() and "UNVERIFIED" not in text.upper()

        supporting: list[str] = []
        contradicting: list[str] = []
        for line in text.split("\n"):
            line_upper = line.upper().strip()
            if line_upper.startswith("SUPPORT"):
                supporting = [s.strip() for s in line.split(":", 1)[-1].split(",") if s.strip()]
            elif line_upper.startswith("CONTRADICT"):
                contradicting = [s.strip() for s in line.split(":", 1)[-1].split(",") if s.strip()]

        support_count = len(supporting)
        contradict_count = len(contradicting)
        total = support_count + contradict_count or 1
        credibility = support_count / total

        return VerificationResult(
            claim=claim,
            verified=verified,
            supporting_sources=supporting,
            contradicting_sources=contradicting,
            credibility=credibility,
        )
