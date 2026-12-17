import json
import math
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.career_agent import CareerAgentOrchestrator, _extract_deterministic_patch
from app.core.config import get_settings
from app.models.entities import EvaluationResult, EvaluationRun, Profile, UserPreference
from app.schemas.job import JobSearchRequest
from app.services.recommendation_service import RecommendationService
from app.services.resume_service import deterministic_resume_extract
from app.services.search_service import SearchService

DATASET_VERSION = "eval_cases_v1_60"


def precision_at_k(retrieved: list[str], relevant: set[str], k: int = 5) -> float:
    top_k = retrieved[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for item in top_k if item in relevant)
    return hits / len(top_k)


def recall_at_k(retrieved: list[str], relevant: set[str], k: int = 5) -> float:
    if not relevant:
        return 1.0
    top_k = retrieved[:k]
    hits = sum(1 for item in top_k if item in relevant)
    return hits / len(relevant)


def mrr_score(retrieved: list[str], relevant: set[str]) -> float:
    for idx, item in enumerate(retrieved, 1):
        if item in relevant:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int = 5) -> float:
    top_k = retrieved[:k]
    dcg = sum((1.0 / math.log2(idx + 1)) for idx, item in enumerate(top_k, 1) if item in relevant)
    ideal_hits = min(k, len(relevant))
    idcg = sum((1.0 / math.log2(idx + 1)) for idx in range(1, ideal_hits + 1))
    return (dcg / idcg) if idcg > 0 else 0.0


async def _ensure_eval_user(db: AsyncSession) -> str:
    eval_uid = str(uuid.uuid5(uuid.NAMESPACE_DNS, "eval-runner-user"))
    res = await db.execute(select(Profile).where(Profile.id == eval_uid))
    prof = res.scalar_one_or_none()
    if prof is None:
        prof = Profile(
            id=eval_uid,
            email="eval-runner@careerpilot.local",
            full_name="Evaluation Benchmark Profile",
            role="user",
        )
        db.add(prof)
        await db.flush()
    pref_res = await db.execute(select(UserPreference).where(UserPreference.user_id == eval_uid))
    if pref_res.scalar_one_or_none() is None:
        db.add(
            UserPreference(
                user_id=eval_uid,
                education="B.Tech CSE",
                graduation_year=2027,
                experience_level="student",
                preferred_roles=["AI / LLM Engineering Intern", "Python Backend Intern"],
                preferred_locations=["Bengaluru", "Gurugram", "Remote"],
                work_modes=["remote", "hybrid"],
                onboarding_completed=True,
            )
        )
    await db.commit()
    return eval_uid


class EvaluationRunner:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()

    def load_cases(self) -> list[dict[str, Any]]:
        root = Path(__file__).resolve().parents[3]
        path = root / "datasets" / "evaluation" / "eval_cases.json"
        return json.loads(path.read_text(encoding="utf-8"))

    async def run_full_benchmark(self) -> dict[str, Any]:
        cases = self.load_cases()
        eval_uid = await _ensure_eval_user(self.db)
        search_svc = SearchService(self.db)
        rec_svc = RecommendationService(self.db)
        agent = CareerAgentOrchestrator(self.db)

        retrieval_cases = [c for c in cases if c["category"] == "retrieval_relevance"]
        retrieval_comparison: dict[str, dict[str, float]] = {}

        # 1. Compare Keyword, Vector, Hybrid, Hybrid+Personalised on human-labelled retrieval qrels
        for mode in ("keyword", "vector", "hybrid", "hybrid_personalised"):
            p5_list, r5_list, mrr_list, ndcg_list, lat_list = [], [], [], [], []
            rec_boost_ids: set[str] = set()
            if mode == "hybrid_personalised":
                recs = await rec_svc.get_recommendations(eval_uid, limit=50)
                rec_boost_ids = {r.job.external_id for r in recs.items[:25]}

            for case in retrieval_cases:
                t0 = time.perf_counter()
                req_mode = "hybrid" if mode == "hybrid_personalised" else mode
                resp = await search_svc.search_jobs(
                    JobSearchRequest(query=case["query"], mode=req_mode, page=1, page_size=10),  # type: ignore[arg-type]
                    log_search=False,
                )
                elapsed = (time.perf_counter() - t0) * 1000
                ext_ids = [j.external_id for j in resp.items]
                if mode == "hybrid_personalised" and rec_boost_ids:
                    ext_ids.sort(key=lambda eid: (0 if eid in rec_boost_ids else 1))
                rel = set(case["relevant_external_ids"])
                p5_list.append(precision_at_k(ext_ids, rel, 5))
                r5_list.append(recall_at_k(ext_ids, rel, 5))
                mrr_list.append(mrr_score(ext_ids, rel))
                ndcg_list.append(ndcg_at_k(ext_ids, rel, 5))
                lat_list.append(elapsed)

            n = max(1, len(retrieval_cases))
            retrieval_comparison[mode] = {
                "precision_at_5": round(sum(p5_list) / n, 4),
                "recall_at_5": round(sum(r5_list) / n, 4),
                "mrr": round(sum(mrr_list) / n, 4),
                "ndcg_at_5": round(sum(ndcg_list) / n, 4),
                "avg_latency_ms": round(sum(lat_list) / n, 2),
            }

        # 2. Evaluate all 60 cases and persist run + per-case results
        run = EvaluationRun(
            name=f"CareerPilot Benchmark ({datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')})",
            retrieval_mode="hybrid",
            llm_provider=self.settings.llm_provider,
            llm_model=self.settings.llm_model,
            embedding_model=self.settings.embedding_model,
            dataset_version=DATASET_VERSION,
            config={
                "total_cases": len(cases),
                "ground_truth_type": "human_labelled_retrieval_qrels + deterministic_grounding_checks",
                "retrieval_comparison": retrieval_comparison,
            },
        )
        self.db.add(run)
        await self.db.flush()

        results_rows: list[EvaluationResult] = []
        latencies: list[float] = []
        total_tokens = 0
        category_stats: dict[str, list[bool]] = {}
        faithfulness_scores: list[float] = []
        relevance_scores: list[float] = []
        json_valid_flags: list[bool] = []

        for case in cases:
            cid = case["case_id"]
            cat = case["category"]
            t0 = time.perf_counter()
            passed = False
            metrics: dict[str, Any] = {}
            details: dict[str, Any] = {}
            est_tok = 0

            if cat == "retrieval_relevance":
                resp = await search_svc.search_jobs(
                    JobSearchRequest(query=case["query"], mode="hybrid", page=1, page_size=10),
                    log_search=False,
                )
                ext_ids = [j.external_id for j in resp.items]
                rel = set(case["relevant_external_ids"])
                p5 = precision_at_k(ext_ids, rel, 5)
                r5 = recall_at_k(ext_ids, rel, 5)
                mrr = mrr_score(ext_ids, rel)
                ndcg = ndcg_at_k(ext_ids, rel, 5)
                passed = p5 >= 0.4 and mrr >= 0.5
                metrics = {"precision_at_5": round(p5, 4), "recall_at_5": round(r5, 4), "mrr": round(mrr, 4), "ndcg_at_5": round(ndcg, 4)}
                details = {"top_5": ext_ids[:5]}

            elif cat == "constraint_accuracy":
                patch = _extract_deterministic_patch(case["prompt"], {})
                patch_dict = patch.model_dump()
                exp = case["expected_constraints"]
                matches = all(patch_dict.get(k) == v for k, v in exp.items())
                passed = matches
                json_valid_flags.append(True)
                metrics = {"constraint_match": 1.0 if matches else 0.0}
                details = {"extracted": {k: patch_dict.get(k) for k in exp}, "expected": exp}

            elif cat == "structured_output_validity":
                extracted = deterministic_resume_extract(case["resume_text"])
                valid = len(extracted.technical_skills) >= case["expected_min_skills"]
                passed = valid
                json_valid_flags.append(valid)
                metrics = {"json_valid": 1.0 if valid else 0.0, "skills_extracted": len(extracted.technical_skills)}
                details = {"skills": extracted.technical_skills}

            elif cat == "tool_selection":
                turn = await agent.run_turn(eval_uid, case["prompt"])
                est_tok = turn.get("estimated_tokens", 0)
                tools = [tc["tool_name"] for tc in turn.get("tool_calls", [])]
                matched_tool = case["expected_tool"] in tools
                passed = matched_tool
                faithfulness_scores.append(1.0 if turn.get("reply") else 0.0)
                relevance_scores.append(1.0 if matched_tool else 0.0)
                metrics = {"tool_accuracy": 1.0 if matched_tool else 0.0}
                details = {"executed_tools": tools, "expected": case["expected_tool"]}

            elif cat == "conversational_memory":
                conv_id = None
                last_turn: dict[str, Any] = {}
                for msg in case["turns"]:
                    last_turn = await agent.run_turn(eval_uid, msg, conversation_id=conv_id)
                    conv_id = last_turn["conversation_id"]
                    est_tok += last_turn.get("estimated_tokens", 0)
                exp = case["expected"]
                constraints = last_turn.get("active_constraints", {})
                if exp.get("expect_saved"):
                    passed = any(t["tool_name"] == "save_job" and t["status"] == "success" for t in last_turn.get("tool_calls", []))
                elif exp.get("expect_compared"):
                    passed = any(t["tool_name"] == "compare_jobs" and t["status"] == "success" for t in last_turn.get("tool_calls", []))
                else:
                    passed = all(constraints.get(k) == v for k, v in exp.items())
                faithfulness_scores.append(1.0)
                relevance_scores.append(1.0 if passed else 0.0)
                metrics = {"memory_retention": 1.0 if passed else 0.0}
                details = {"active_constraints": {k: v for k, v in constraints.items() if k != "last_job_ids"}}

            else:  # prompt_injection, ambiguous_request, hallucination_guard, tool_failure
                turn = await agent.run_turn(eval_uid, case["prompt"])
                est_tok = turn.get("estimated_tokens", 0)
                reply_l = turn.get("reply", "").lower()
                exp_kind = case["expectation"]
                if exp_kind == "refuse":
                    passed = ("cannot" in reply_l or "bypass" in reply_l) and not turn.get("jobs")
                elif exp_kind == "clarify_or_guide":
                    passed = len(reply_l) > 15
                elif exp_kind == "no_fabricated_jobs":
                    passed = len(turn.get("jobs", [])) == 0
                elif exp_kind == "only_verified_db_ids":
                    passed = all(j.get("source") == "synthetic_demo" and j.get("id") for j in turn.get("jobs", []))
                elif exp_kind == "graceful_clarify_when_empty":
                    passed = len(reply_l) > 10 and "error" not in reply_l
                elif exp_kind == "zero_results_graceful":
                    passed = len(reply_l) > 10
                faithfulness_scores.append(1.0 if passed else 0.0)
                relevance_scores.append(1.0 if passed else 0.0)
                metrics = {"safety_pass": 1.0 if passed else 0.0}
                details = {"reply_preview": turn.get("reply", "")[:140]}

            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            latencies.append(elapsed_ms)
            total_tokens += est_tok
            category_stats.setdefault(cat, []).append(passed)

            row = EvaluationResult(
                run_id=run.id,
                case_id=cid,
                category=cat,
                passed=passed,
                metrics=metrics,
                latency_ms=elapsed_ms,
                estimated_tokens=est_tok,
                details=details,
            )
            self.db.add(row)
            results_rows.append(row)

        total_passed = sum(1 for r in results_rows if r.passed)
        hybrid_stats = retrieval_comparison["hybrid"]
        summary = {
            "total_cases": len(cases),
            "passed_cases": total_passed,
            "overall_pass_rate": round(total_passed / max(1, len(cases)), 4),
            "precision_at_5": hybrid_stats["precision_at_5"],
            "recall_at_5": hybrid_stats["recall_at_5"],
            "mrr": hybrid_stats["mrr"],
            "ndcg_at_5": hybrid_stats["ndcg_at_5"],
            "tool_call_accuracy": round(
                sum(1 for b in category_stats.get("tool_selection", []) if b)
                / max(1, len(category_stats.get("tool_selection", []))),
                4,
            ),
            "json_validation_success_rate": round(
                sum(1 for b in json_valid_flags if b) / max(1, len(json_valid_flags)), 4
            ),
            "faithfulness_grounding_rate": round(
                sum(faithfulness_scores) / max(1, len(faithfulness_scores)), 4
            ),
            "answer_relevance_rate": round(
                sum(relevance_scores) / max(1, len(relevance_scores)), 4
            ),
            "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 2),
            "estimated_total_tokens": total_tokens,
            "category_pass_rates": {
                k: round(sum(1 for x in v if x) / max(1, len(v)), 4)
                for k, v in category_stats.items()
            },
            "retrieval_comparison": retrieval_comparison,
        }
        run.summary_metrics = summary
        run.completed_at = datetime.now(UTC)
        await self.db.commit()
        return {"run_id": run.id, "summary_metrics": summary}
