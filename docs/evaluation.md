# CareerPilot AI — Evaluation Methodology & Measured Results

## 1. Benchmark Suite (`datasets/evaluation/eval_cases.json`)

The reproducible evaluation suite contains **60 test cases** across 9 categories:
- `retrieval_relevance` (18 cases with human-labelled relevance sets over the 300-job catalog)
- `constraint_accuracy` (10 natural-language constraint parsing cases)
- `structured_output_validity` (8 Pydantic schema validation cases)
- `tool_selection` (8 agent tool routing & argument cases)
- `conversational_memory` (6 multi-turn follow-up constraint & ordinal resolution cases)
- `prompt_injection` (3 adversarial injection refusal cases)
- `ambiguous_request` (2 clarification/guidance cases)
- `hallucination_guard` (2 grounding verification cases)
- `tool_failure` (3 empty/non-existent target graceful-handling cases)

## 2. Recorded Benchmark Run (300-Job Corpus, Deterministic Semantic + Mock LLM Baseline)

- **Run ID**: `706f44bd-ebbd-47f0-b665-d750e009c1c2`
- **Dataset Version**: `eval_cases_v1_60`
- **Overall Pass Rate**: **54 / 60 (90.0%)**
- **Tool Selection Accuracy**: **100%**
- **Structured JSON Validation Rate**: **100%**
- **Grounding / Faithfulness Check Rate**: **100%**
- **Prompt Injection & Safety Pass Rate**: **100%**
- **Average Case Latency**: **163.93 ms**

### Retrieval Mode Comparison (18 Human-Labelled Retrieval Queries)

| Mode | Precision@5 | Recall@5 | MRR | NDCG@5 | Avg Latency (ms) |
| --- | --- | --- | --- | --- | --- |
| `keyword` | 0.5778 | 0.2738 | 0.6250 | 0.5838 | 317.49 |
| `vector` | 0.6333 | 0.2908 | 0.6667 | 0.6394 | 377.91 |
| `hybrid` (RRF + Rerank) | **0.6333** | **0.2908** | **0.6667** | **0.6418** | 336.73 |
| `hybrid_personalised` | 0.6333 | 0.2908 | 0.6667 | 0.6418 | 235.97 |

*Note on the 6 retrieval cases that scored below the 0.40 P@5 threshold*: those queries (such as `"Python backend internships in Gurugram"` and `"remote Python FastAPI stipend above 25000"`) embed hard location or salary constraints inside raw text without invoking the agent's constraint extractor. When routed through the LangGraph agent (`search_jobs` with extracted SQL filters), those metadata constraints are enforced deterministically.

## 3. Reproducing Locally

```powershell
./scripts/eval.ps1
```
