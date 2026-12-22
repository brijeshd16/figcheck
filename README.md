# figcheck

[![PyPI](https://img.shields.io/pypi/v/figcheck)](https://pypi.org/project/figcheck/)
[![test](https://github.com/brijeshd16/figcheck/actions/workflows/test.yml/badge.svg)](https://github.com/brijeshd16/figcheck/actions/workflows/test.yml)
[![Python 3.10 to 3.13](https://img.shields.io/badge/python-3.10%20to%203.13-3776ab)](https://github.com/brijeshd16/figcheck/blob/main/pyproject.toml)
[![No dependencies](https://img.shields.io/badge/dependencies-none-2ea44f)](https://github.com/brijeshd16/figcheck/blob/main/pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/brijeshd16/figcheck/blob/main/LICENSE)

Catch made-up numbers in RAG answers.

**[Try it in your browser](https://brijeshd16.github.io/figcheck/)**: paste an answer and its sources, and the wrong numbers light up. Nothing leaves the page.

A model answering from retrieved documents will now and then write a figure that isn't in any of them. A response rate one point off, a hazard ratio borrowed from another trial, a sample size from nowhere. The sentence reads fine and the citation looks right, so nobody notices. In most products that's embarrassing. In pharma, insurance or finance it's a compliance problem.

figcheck takes an answer and the sources it cites, finds every number in each sentence and checks that it appears in one of the sources that sentence cites. It doesn't call a model, has no dependencies and runs in a few milliseconds, so you can put it in front of every answer before a user sees it.

## Install

Run without installing using [`uvx`](https://docs.astral.sh/uv/guides/tools/):

```
uvx figcheck examples/answer.md --sources examples/sources
```

Or install with pip:

```
pip install figcheck
```

Python 3.10 or newer.

## Try it

The `examples` folder has three short trial summaries and an answer written from them:

```
$ figcheck examples/answer.md --sources examples/sources
unsupported     9.4 is not in [2]
                > Median progression-free survival was 9.4 months (HR 0.72; 95% CI 0.61 to 0.89) [2].
wrong_source    21% is not in [1] but appears in [3]
                > Serious adverse events were seen in 21% of patients [1].
uncited         figures with no citation: 6%
                > Around 6% stopped treatment early.

10 figures in 4 sentences: 3 problem(s)
```

The source says 9.2 months, not 9.4. The 21% is real but it came from source 3, and the answer cites source 1. The last sentence has a figure and no citation at all.

The exit code is 1 when anything is found, so it works as a gate in a pipeline or in CI. Add `--json` for a machine readable report.

## In Python

```python
from figcheck import check

sources = {
    "1": "412 patients were randomised. The response rate was 38.5% with the study drug.",
    "2": "Median progression-free survival was 9.2 months (HR 0.72; 95% CI 0.61-0.89).",
}
answer = "The response rate was 38.5% [1]. Median PFS was 9.4 months [2]."

report = check(answer, sources)
report.ok  # False
for f in report.findings:
    print(f.kind, f.describe())
# unsupported 9.4 is not in [2]
```

Source ids are whatever your citation markers use. Integer keys work too.

## Score answers in Langfuse

Run figcheck on every answer and send the result to [Langfuse](https://langfuse.com) as a score on the trace. Failing answers then show up in the trace list with the exact figure that was wrong:

```python
from langfuse import get_client, observe
from figcheck import check

langfuse = get_client()

@observe()
def answer_question(question, sources):
    answer = generate(question, sources)  # your model call
    report = check(answer, sources)
    langfuse.score_current_trace(
        name="figcheck",
        value=1.0 if report.ok else 0.0,
        data_type="BOOLEAN",
        comment="; ".join(f.describe() for f in report.findings) or "every figure is in a cited source",
        metadata=report.to_dict(),
    )
    return answer
```

[`examples/langfuse_score.py`](https://github.com/brijeshd16/figcheck/blob/main/examples/langfuse_score.py) is a runnable version that also records how many figures failed. The `examples/` folder also includes [`fastapi_guard.py`](https://github.com/brijeshd16/figcheck/blob/main/examples/fastapi_guard.py), [`langchain_guard.py`](https://github.com/brijeshd16/figcheck/blob/main/examples/langchain_guard.py), and [`bedrock_guard.py`](https://github.com/brijeshd16/figcheck/blob/main/examples/bedrock_guard.py), plus `check_batch()` for CI suites.

## What it reports

| kind | meaning |
| --- | --- |
| `unsupported` | the figure is in none of the sources the sentence cites |
| `wrong_source` | the figure is missing from the cited sources but appears in another source you passed in |
| `uncited` | the sentence has figures and no citation (turn off with `--allow-uncited`) |
| `missing_source` | a marker points at a source id you didn't provide |

## How matching works

For decimal commas, pass `decimal_comma=True` to `find_numbers` or `check`. This reads
`0,72` as 0.72 and `9,4%` as 9.4% in both answers and sources. A comma followed by exactly
three digits still marks a thousands group, so `1,200` remains 1200. The default is unchanged.

- **Citation markers.** `[1]`, `[1, 2]`, `[1-3]` and `[2,4-6]`. A marker placed right after the full stop (`...in 2021.[3]`) is attached to the sentence before it. Pass your own regex to `check(..., marker=...)` if you use another style.
- **Numbers.** Thousands separators, Unicode minus signs, ranges written with a hyphen or an en dash (`0.61-0.89` is two numbers, not a negative one), percentages, `p<0.001` and scientific notation. Numbers that belong to names, like IL-13 or PD-1, are ignored.
- **Rounding.** A figure written with fewer decimals matches a source value that rounds to it, so `39%` is supported by `38.5%`. It never works the other way: `38.5%` is not supported by `39%`. Use `--exact` to turn rounding off.
- **Percentages.** A percentage in the answer only matches a percentage in the source. `21%` is not supported by "21 centres".
- **Years.** Four digit years are checked like any other number. `--skip-years` leaves them out.

## Benchmark

`benchmarks/cases.json` holds 40 clinical, insurance and finance RAG cases (20 clean answers with rounding, ranges, `p<0.001` and identifiers like `PD-1`/`IL-13`; 20 faulty answers split across `unsupported`, `wrong_source` and `uncited` errors).

| Metric | Result |
| --- | --- |
| Precision | 100.0% (20/20, 0 false positives) |
| Recall | 100.0% (20/20, 20/20 kind match) |
| Median latency | 0.041 ms/answer |
| p95 latency | 0.074 ms/answer |

Reproduce locally:

```
python benchmarks/run_benchmark.py
```

## What it doesn't do

figcheck checks that a number is there, not that it means the same thing. If the source says 38.5% for placebo and the answer says 38.5% for the drug, it will pass. Treat it as a fast first filter that catches the common failure, and keep a slower check (a second model, or a person) for meaning.

It also doesn't read decimal commas (`0,72`) or numbers written as words, and sentence splitting is rule based, so very unusual formatting can confuse it. Issues and pull requests with real examples are welcome.

## Development

```
pip install -e ".[test]"
pytest
```

## Regulated AI toolkit

Full hub and live demos: [brijeshd16.com/toolkit](https://brijeshd16.com/toolkit)

- [pkgqual](https://brijeshd16.com/pkgqual): qualify Python packages for GxP / regulated use
- [figcheck](https://github.com/brijeshd16/figcheck): catch made-up numbers in RAG answers
- [releaseproof](https://brijeshd16.com/releaseproof): bundle git history, `pkgqual`, and `figcheck` into a signable release evidence pack
- [regai-mcp](https://github.com/brijeshd16/regai-mcp): MCP server exposing all three tools to Claude Code, Cursor, and Windsurf
- [regulated-rag-blueprint](https://github.com/brijeshd16/regulated-rag-blueprint): starter FastAPI + RAG repo wiring all four together in CI

## License

MIT
