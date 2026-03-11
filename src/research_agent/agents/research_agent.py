"""Research agent orchestrating the full research workflow."""

from __future__ import annotations

import logging
from typing import Any

import anthropic

from research_agent.core.planner import ResearchPlanner, ResearchPlan, TaskStatus
from research_agent.core.synthesizer import Synthesizer, Finding
from research_agent.core.fact_verifier import FactVerifier
from research_agent.sources.web_source import WebSource
from research_agent.sources.academic_source import AcademicSource
from research_agent.output.report_writer import ReportWriter, ResearchReport
from research_agent.output.citation_manager import CitationManager

logger = logging.getLogger(__name__)


class ResearchAgent:
    """Orchestrate the full research workflow: plan -> search -> verify -> synthesize -> report."""

    def __init__(self, model: str = "claude-sonnet-4-6"):
        self.model = model
        self.planner = ResearchPlanner(model=model)
        self.synthesizer = Synthesizer(model=model)
        self.verifier = FactVerifier(model=model)
        self.web_source = WebSource()
        self.academic_source = AcademicSource()
        self.citation_manager = CitationManager()
        self.report_writer = ReportWriter(self.citation_manager)
        self._client = anthropic.AsyncAnthropic()

    async def research(self, question: str, depth: str = "moderate") -> ResearchReport:
        """Run a full research workflow."""
        logger.info(f"Starting research: {question}")

        # Phase 1: Plan
        plan = await self.planner.plan(question, depth=depth)
        logger.info(f"Research plan: {len(plan.tasks)} tasks")

        # Phase 2: Search
        all_findings: list[Finding] = []
        for task in plan.tasks:
            task.status = TaskStatus.IN_PROGRESS
            findings = await self._execute_task(task.search_queries, task.source_types)
            task.findings = [f.content[:200] for f in findings]
            task.status = TaskStatus.COMPLETED
            all_findings.extend(findings)
            logger.info(f"Task '{task.id}' complete: {len(findings)} findings")

        # Phase 3: Verify
        if all_findings:
            synthesis_preview = await self.synthesizer.synthesize(all_findings[:10], question)
            claims = await self.verifier.extract_claims(synthesis_preview.summary)
            if claims:
                verification = await self.verifier.verify(claims[:10], all_findings)
                logger.info(f"Verification: {verification.summary}")

        # Phase 4: Synthesize
        synthesis = await self.synthesizer.synthesize(all_findings, question)

        # Phase 5: Write report
        report = self.report_writer.write(question, synthesis)
        logger.info(f"Report generated: {len(report.sections)} sections, confidence: {report.confidence:.0%}")
        return report

    async def _execute_task(self, queries: list[str], source_types: list) -> list[Finding]:
        """Execute search queries across specified source types."""
        findings: list[Finding] = []

        for query in queries[:3]:
            source_type_values = [st.value if hasattr(st, "value") else str(st) for st in source_types]

            if "academic" in source_type_values:
                papers = await self.academic_source.search_all(query, max_results=3)
                for paper in papers:
                    finding = self.academic_source.paper_to_finding(paper)
                    self.citation_manager.add(
                        title=paper.title, url=paper.url,
                        authors=paper.authors, year=paper.year,
                        source_type="academic",
                    )
                    findings.append(finding)

            if "web" in source_type_values:
                pages = await self.web_source.search(query, max_results=3)
                for page in pages:
                    finding = self.web_source.page_to_finding(page)
                    self.citation_manager.add(title=page.title, url=page.url, source_type="web")
                    findings.append(finding)

        return findings

    async def quick_answer(self, question: str) -> str:
        """Get a quick answer without full research workflow."""
        response = await self._client.messages.create(
            model=self.model, max_tokens=1024,
            messages=[{"role": "user", "content": question}],
        )
        return response.content[0].text
