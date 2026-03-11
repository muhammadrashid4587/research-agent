"""Example: Research a topic and generate a report."""

import asyncio
from research_agent.agents.research_agent import ResearchAgent


async def main():
    agent = ResearchAgent()

    question = "What are the latest advances in protein folding prediction using AI?"
    print(f"Researching: {question}\n")

    report = await agent.research(question, depth="moderate")

    print(f"Confidence: {report.confidence:.0%}")
    print(f"Sections: {len(report.sections)}")
    print(f"References: {len(report.bibliography)}")
    print(f"\n{'='*60}\n")
    print(report.markdown)


if __name__ == "__main__":
    asyncio.run(main())
