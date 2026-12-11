"""Verify numbers in an AWS Bedrock Converse RAG response using figcheck."""

from figcheck import check


def ask_bedrock_verified(bedrock_client, model_id: str, question: str, docs: list[str]) -> dict:
    sources = {str(i + 1): doc for i, doc in enumerate(docs)}
    context = "\n".join(f"[{sid}] {text}" for sid, text in sources.items())
    resp = bedrock_client.converse(
        modelId=model_id,
        messages=[
            {
                "role": "user",
                "content": [{"text": f"Answer with [n] citations.\n\nSources:\n{context}\n\nQuestion: {question}"}],
            }
        ],
    )
    answer = resp["output"]["message"]["content"][0]["text"]
    report = check(answer, sources)
    return {
        "answer": answer,
        "ok": report.ok,
        "findings": [f.describe() for f in report.findings],
    }
