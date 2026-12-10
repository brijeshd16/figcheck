"""Score every RAG answer with figcheck in Langfuse.

Each traced answer gets two scores: `figcheck` (1 when every figure is
supported, 0 when not) and `figcheck_problems` (how many figures failed).
The findings go into the score's comment and metadata, so a failing answer
shows which number was wrong and where it came from.

    pip install figcheck langfuse
    export LANGFUSE_PUBLIC_KEY=... LANGFUSE_SECRET_KEY=... LANGFUSE_HOST=...
    python examples/langfuse_score.py

Without the keys it still runs and prints the report; nothing is sent.
"""

from pathlib import Path

from langfuse import get_client, observe

from figcheck import check
from figcheck.cli import load_sources

HERE = Path(__file__).parent

langfuse = get_client()


def generate(question: str, sources: dict[str, str]) -> str:
    """Stand-in for your model call: returns the sample answer in this folder."""
    return (HERE / "answer.md").read_text()


@observe()
def answer_question(question: str, sources: dict[str, str]) -> str:
    answer = generate(question, sources)

    report = check(answer, sources)
    problems = [f"{f.kind}: {f.describe()}" for f in report.findings]
    langfuse.score_current_trace(
        name="figcheck",
        value=1.0 if report.ok else 0.0,
        data_type="BOOLEAN",
        comment="; ".join(problems) or "every figure is in a cited source",
        metadata=report.to_dict(),
    )
    langfuse.score_current_trace(name="figcheck_problems", value=float(len(report.findings)), data_type="NUMERIC")
    return answer


if __name__ == "__main__":
    sources = load_sources(HERE / "sources")
    answer_question("What did the trial show?", sources)
    langfuse.flush()

    report = check((HERE / "answer.md").read_text(), sources)
    for f in report.findings:
        print(f"{f.kind}: {f.describe()}")
