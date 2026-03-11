# Research Agent

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Autonomous research assistant** — Plan, search, verify, synthesize, and produce cited research reports.

## Architecture

```
┌──────────────────────────────────────────────┐
│           Research Agent                     │
│  Plan → Search → Verify → Synthesize → Write │
├──────────────────────────────────────────────┤
│  ┌─────────────┐  ┌───────────────────────┐  │
│  │ Planner     │  │ Synthesizer           │  │
│  │ Decompose   │  │ Merge findings        │  │
│  │ Sub-tasks   │  │ Resolve conflicts     │  │
│  └─────────────┘  └───────────────────────┘  │
│  ┌─────────────┐  ┌───────────────────────┐  │
│  │ Sources     │  │ Fact Verifier         │  │
│  │ Web / arXiv │  │ Cross-reference       │  │
│  │ Semantic S. │  │ Credibility scoring   │  │
│  └─────────────┘  └───────────────────────┘  │
├──────────────────────────────────────────────┤
│  Report Writer │ Citation Manager │ FastAPI  │
└──────────────────────────────────────────────┘
```

## Features

- **Research Planning** — Decompose questions into sub-tasks with search strategies
- **Multi-Source Search** — Web, arXiv, Semantic Scholar
- **Fact Verification** — Cross-reference claims across sources
- **Synthesis** — Merge findings, resolve contradictions, score confidence
- **Report Writing** — Structured Markdown with citations and bibliography
- **Citation Management** — APA/MLA formatting, deduplication

## Quick Start

```python
from research_agent import ResearchAgent

agent = ResearchAgent()
report = await agent.research("What are the latest advances in protein folding?")
print(report.markdown)
```

## License

MIT
