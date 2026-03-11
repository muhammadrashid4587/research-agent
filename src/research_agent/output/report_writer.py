"""Report writer — produce structured research reports in Markdown."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from research_agent.core.synthesizer import SynthesisResult
from research_agent.output.citation_manager import CitationManager, Citation

logger = logging.getLogger(__name__)


@dataclass
class ResearchReport:
    title: str
    executive_summary: str = ""
    sections: list[ReportSection] = field(default_factory=list)
    bibliography: list[str] = field(default_factory=list)
    confidence: float = 0.0
    markdown: str = ""


@dataclass
class ReportSection:
    heading: str
    content: str
    citations: list[str] = field(default_factory=list)


class ReportWriter:
    """Generate structured research reports in Markdown."""

    def __init__(self, citation_manager: CitationManager | None = None):
        self.citations = citation_manager or CitationManager()

    def write(self, question: str, synthesis: SynthesisResult, findings_by_section: dict[str, list[str]] | None = None) -> ResearchReport:
        """Write a research report from synthesis results."""
        report = ResearchReport(title=f"Research Report: {question}", confidence=synthesis.confidence)

        # Executive summary
        report.executive_summary = self._write_executive_summary(synthesis)

        # Main sections
        report.sections.append(ReportSection(
            heading="Key Findings",
            content=synthesis.summary,
        ))

        if synthesis.key_points:
            points_content = "\n".join(f"- {p}" for p in synthesis.key_points)
            report.sections.append(ReportSection(heading="Key Points", content=points_content))

        if synthesis.consensus_items:
            consensus_content = "\n".join(f"- {c}" for c in synthesis.consensus_items)
            report.sections.append(ReportSection(heading="Areas of Consensus", content=consensus_content))

        if synthesis.contradictions:
            contradictions_content = "\n".join(f"- {c}" for c in synthesis.contradictions)
            report.sections.append(ReportSection(heading="Contradictions & Open Questions", content=contradictions_content))

        # Additional sections from findings
        if findings_by_section:
            for heading, findings in findings_by_section.items():
                content = "\n\n".join(findings)
                report.sections.append(ReportSection(heading=heading, content=content))

        # Bibliography
        report.bibliography = self.citations.format_bibliography()

        # Render Markdown
        report.markdown = self._render_markdown(report)
        return report

    def _write_executive_summary(self, synthesis: SynthesisResult) -> str:
        """Generate an executive summary."""
        parts: list[str] = []
        parts.append(f"This report synthesizes findings from {synthesis.source_count} sources.")
        if synthesis.key_points:
            parts.append(f"Key findings include: {'; '.join(synthesis.key_points[:3])}.")
        if synthesis.contradictions:
            parts.append(f"Notable contradictions were found in {len(synthesis.contradictions)} areas.")
        parts.append(f"Overall confidence: {synthesis.confidence:.0%}.")
        return " ".join(parts)

    def _render_markdown(self, report: ResearchReport) -> str:
        """Render the report as Markdown."""
        lines: list[str] = []
        lines.append(f"# {report.title}\n")
        lines.append(f"**Confidence:** {report.confidence:.0%}\n")
        lines.append(f"## Executive Summary\n\n{report.executive_summary}\n")

        for section in report.sections:
            lines.append(f"## {section.heading}\n\n{section.content}\n")

        if report.bibliography:
            lines.append("## References\n")
            for ref in report.bibliography:
                lines.append(f"- {ref}")
            lines.append("")

        return "\n".join(lines)
