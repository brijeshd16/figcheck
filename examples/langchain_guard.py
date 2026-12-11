"""Wrap a LangChain RAG runnable with figcheck deterministic number verification."""

from figcheck import check


def verified_rag_call(chain, question: str, docs: list[str]) -> dict:
    sources = {str(i + 1): doc for i, doc in enumerate(docs)}
    answer = chain.invoke({"question": question, "sources": sources})
    report = check(answer, sources)
    return {
        "answer": answer,
        "ok": report.ok,
        "findings": [f.describe() for f in report.findings],
    }
