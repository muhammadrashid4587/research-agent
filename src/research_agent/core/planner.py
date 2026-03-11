"""Research planner — decompose questions into sub-tasks with strategies."""

from __future__ import annotations

import json
import logging
from enum import Enum
from typing import Any

import anthropic
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class SourceType(str, Enum):
    WEB = "web"
    ACADEMIC = "academic"
    NEWS = "news"
    ENCYCLOPEDIA = "encyclopedia"


class ResearchTask(BaseModel):
    id: str
    question: str
    source_types: list[SourceType] = Field(default_factory=lambda: [SourceType.WEB])
    search_queries: list[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    findings: list[str] = Field(default_factory=list)
    priority: int = 1


class ResearchPlan(BaseModel):
    original_question: str
    tasks: list[ResearchTask] = Field(default_factory=list)
    synthesis_strategy: str = "comprehensive"
    estimated_sources: int = 0

    @property
    def completed(self) -> bool:
        return all(t.status == TaskStatus.COMPLETED for t in self.tasks)

    @property
    def progress(self) -> float:
        if not self.tasks:
            return 0.0
        done = sum(1 for t in self.tasks if t.status == TaskStatus.COMPLETED)
        return done / len(self.tasks)


class ResearchPlanner:
    """Decompose research questions into actionable sub-tasks."""

    def __init__(self, model: str = "claude-sonnet-4-6"):
        self.model = model
        self._client = anthropic.AsyncAnthropic()

    async def plan(self, question: str, depth: str = "moderate") -> ResearchPlan:
        """Create a research plan from a question."""
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=(
                "You are a research strategist. Decompose the question into 3-7 sub-tasks.\n"
                "Return JSON: {\"tasks\": [{\"id\": \"t1\", \"question\": \"...\", "
                "\"source_types\": [\"web\"|\"academic\"|\"news\"], "
                "\"search_queries\": [\"q1\", \"q2\"], \"priority\": 1}], "
                "\"synthesis_strategy\": \"comprehensive|comparative|chronological\"}"
            ),
            messages=[{"role": "user", "content": f"Research question: {question}\nDepth: {depth}"}],
        )
        return self._parse_plan(response.content[0].text, question)

    async def refine_plan(self, plan: ResearchPlan, feedback: str) -> ResearchPlan:
        """Refine a research plan based on initial findings."""
        current = json.dumps([{"id": t.id, "question": t.question, "status": t.status.value} for t in plan.tasks])
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=1024,
            system="Refine the research plan based on feedback. Add or modify tasks as needed. Return the same JSON format.",
            messages=[{
                "role": "user",
                "content": f"Current plan: {current}\nFeedback: {feedback}\nOriginal question: {plan.original_question}",
            }],
        )
        refined = self._parse_plan(response.content[0].text, plan.original_question)
        # Preserve completed tasks
        completed = {t.id: t for t in plan.tasks if t.status == TaskStatus.COMPLETED}
        for task in refined.tasks:
            if task.id in completed:
                task.status = TaskStatus.COMPLETED
                task.findings = completed[task.id].findings
        return refined

    def _parse_plan(self, text: str, question: str) -> ResearchPlan:
        """Parse LLM output into a ResearchPlan."""
        try:
            start = text.index("{")
            end = text.rindex("}") + 1
            data = json.loads(text[start:end])
        except (ValueError, json.JSONDecodeError):
            return ResearchPlan(
                original_question=question,
                tasks=[ResearchTask(id="t1", question=question, search_queries=[question])],
            )

        tasks: list[ResearchTask] = []
        for t in data.get("tasks", []):
            source_types: list[SourceType] = []
            for st in t.get("source_types", ["web"]):
                try:
                    source_types.append(SourceType(st))
                except ValueError:
                    source_types.append(SourceType.WEB)

            tasks.append(ResearchTask(
                id=t.get("id", f"t{len(tasks)+1}"),
                question=t.get("question", ""),
                source_types=source_types,
                search_queries=t.get("search_queries", []),
                priority=t.get("priority", 1),
            ))

        return ResearchPlan(
            original_question=question,
            tasks=tasks,
            synthesis_strategy=data.get("synthesis_strategy", "comprehensive"),
            estimated_sources=len(tasks) * 3,
        )
