"""FastAPI server for the research agent."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from research_agent.agents.research_agent import ResearchAgent

app = FastAPI(title="Research Agent API", version="0.1.0")
agent = ResearchAgent()
_tasks: dict[str, Any] = {}


class ResearchRequest(BaseModel):
    question: str
    depth: str = "moderate"


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/research")
async def start_research(request: ResearchRequest):
    task_id = f"task_{len(_tasks) + 1}"
    _tasks[task_id] = {"status": "in_progress", "report": None}

    async def run():
        report = await agent.research(request.question, depth=request.depth)
        _tasks[task_id] = {"status": "completed", "report": report.markdown}

    asyncio.create_task(run())
    return {"task_id": task_id, "status": "started"}


@app.get("/status/{task_id}")
async def get_status(task_id: str):
    task = _tasks.get(task_id)
    if not task:
        return {"error": "Task not found"}
    return {"task_id": task_id, "status": task["status"]}


@app.get("/report/{task_id}")
async def get_report(task_id: str):
    task = _tasks.get(task_id)
    if not task:
        return {"error": "Task not found"}
    if task["status"] != "completed":
        return {"task_id": task_id, "status": task["status"]}
    return {"task_id": task_id, "report": task["report"]}
