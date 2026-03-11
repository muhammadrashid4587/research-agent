"""Tests for research planner, synthesizer, and citation manager."""

import pytest
from research_agent.core.planner import ResearchPlan, ResearchTask, TaskStatus, SourceType
from research_agent.core.synthesizer import Synthesizer, Finding, SynthesisResult
from research_agent.output.citation_manager import CitationManager, CitationStyle


class TestResearchPlan:
    def test_plan_progress(self):
        plan = ResearchPlan(
            original_question="test",
            tasks=[
                ResearchTask(id="t1", question="q1", status=TaskStatus.COMPLETED),
                ResearchTask(id="t2", question="q2", status=TaskStatus.PENDING),
            ],
        )
        assert plan.progress == 0.5
        assert not plan.completed

    def test_plan_completed(self):
        plan = ResearchPlan(
            original_question="test",
            tasks=[
                ResearchTask(id="t1", question="q1", status=TaskStatus.COMPLETED),
                ResearchTask(id="t2", question="q2", status=TaskStatus.COMPLETED),
            ],
        )
        assert plan.completed
        assert plan.progress == 1.0


class TestCitationManager:
    def test_add_citation(self):
        cm = CitationManager()
        cid = cm.add("Test Paper", url="http://example.com", authors=["Alice Smith"], year=2024)
        assert cm.count == 1
        assert cm.get(cid) is not None

    def test_apa_format(self):
        cm = CitationManager(style=CitationStyle.APA)
        cid = cm.add("Deep Learning", authors=["John Doe"], year=2024)
        bib = cm.format_bibliography()
        assert len(bib) == 1
        assert "2024" in bib[0]
        assert "John Doe" in bib[0]

    def test_ieee_format(self):
        cm = CitationManager(style=CitationStyle.IEEE)
        cm.add("Paper A", authors=["Alice"], year=2023)
        cm.add("Paper B", authors=["Bob"], year=2024)
        bib = cm.format_bibliography()
        assert "[1]" in bib[0]

    def test_inline_citation(self):
        cm = CitationManager(style=CitationStyle.APA)
        cid = cm.add("Test", authors=["Smith, John"], year=2024)
        inline = cm.format_inline(cid)
        assert "Smith" in inline

    def test_deduplicate(self):
        cm = CitationManager()
        cm.add("Same Paper Title")
        cm.add("Same Paper Title")
        cm.add("Different Paper")
        removed = cm.deduplicate()
        assert removed == 1
        assert cm.count == 2


class TestSynthesizer:
    def test_extract_key_points(self):
        s = Synthesizer()
        summary = "Key findings:\n- Point one\n- Point two\n* Point three\nSome paragraph text."
        points = s._extract_key_points(summary)
        assert len(points) == 3

    def test_confidence_calculation(self):
        s = Synthesizer()
        findings = [
            Finding(content="A", source="s1", credibility=0.9),
            Finding(content="B", source="s2", credibility=0.8),
        ]
        conf = s._calculate_confidence(findings, [])
        assert 0.0 < conf <= 1.0

    def test_confidence_with_contradictions(self):
        s = Synthesizer()
        findings = [Finding(content="A", source="s1", credibility=0.9)]
        high = s._calculate_confidence(findings, [])
        low = s._calculate_confidence(findings, ["contradiction1", "contradiction2"])
        assert high > low
