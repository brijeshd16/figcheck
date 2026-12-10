"""Drop-in FastAPI response guardrail using figcheck."""

from fastapi import FastAPI
from pydantic import BaseModel

from figcheck import check

app = FastAPI()


class RagRequest(BaseModel):
    answer: str
    sources: dict[str, str]


@app.post("/verify")
def verify_rag_answer(payload: RagRequest):
    report = check(payload.answer, payload.sources)
    return {
        "ok": report.ok,
        "findings": [f.describe() for f in report.findings],
        "report": report.to_dict(),
    }
