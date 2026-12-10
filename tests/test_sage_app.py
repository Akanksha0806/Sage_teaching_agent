"""End-to-end tests for the unified SAGE app backend, RAG, Evaluation, and FastAPI API."""

from __future__ import annotations

import inspect
from fastapi import HTTPException
from fastapi.routing import APIRoute
from pydantic import BaseModel

from api.server import create_app
from core.llm_provider import resolve_llm_client
from orchestrator.app_orchestrator import SAGEAppOrchestrator
from rag.rag_pipeline import RAGPipeline
from rag.retriever import Retriever


def _invoke_fastapi_route(app, method: str, path: str, json_body: dict | None = None):
    """Invoke a matching FastAPI APIRoute synchronously (avoids Windows sandbox socketpair)."""
    for route in app.routes:
        if not isinstance(route, APIRoute) or method.upper() not in route.methods:
            continue
        match, scope = route.matches({"type": "http", "method": method.upper(), "path": path})
        if match.name != "FULL":
            continue
        path_params = scope.get("path_params", {})
        sig = inspect.signature(route.endpoint)
        kwargs = dict(path_params)
        for param_name, param in sig.parameters.items():
            if param_name in kwargs:
                continue
            ann = route.dependant.body_params[0].field_info.annotation if route.dependant.body_params else None
            if ann and isinstance(ann, type) and issubclass(ann, BaseModel):
                kwargs[param_name] = ann(**(json_body or {}))
        try:
            return 200, route.endpoint(**kwargs)
        except HTTPException as exc:
            return exc.status_code, {"detail": exc.detail}
    raise AssertionError(f"Route not found: {method} {path}")


def test_llm_provider_offline_fallback(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    client, name = resolve_llm_client(provider="auto")
    assert name == "mock"
    assert "step by step" in client.generate("Help me learn BST deletion").lower()

    _, gem_name = resolve_llm_client(provider="gemini")
    assert gem_name == "mock"


def test_rag_indexes_dsa_and_python_ml(tmp_path):
    retriever = Retriever(fallback_index_path=tmp_path / "index.json", use_vector_db=False)
    rag = RAGPipeline(retriever=retriever, auto_index=True)

    assert rag.retriever.count() >= 12
    bst_hits = rag.retrieve_context("in-order successor two children deletion", top_k=2, concept_id="bst_deletion")
    assert bst_hits
    assert bst_hits[0]["concept_id"] == "bst_deletion"

    ml_hits = rag.retrieve_context("precision recall class imbalance accuracy", top_k=2, concept_id="classification_eval_metrics")
    assert ml_hits
    assert ml_hits[0]["concept_id"] == "classification_eval_metrics"


def test_orchestrator_end_to_end_dsa_and_ml_flow(tmp_path):
    retriever = Retriever(fallback_index_path=tmp_path / "rag.json", use_vector_db=False)
    rag = RAGPipeline(retriever=retriever, auto_index=True)
    orch = SAGEAppOrchestrator(data_dir=tmp_path / "data", llm_provider="mock", rag_pipeline=rag)

    # Verify seeded DSA & ML learners exist
    students = {s["student_id"] for s in orch.list_students()}
    assert "STU028" in students  # Tanushree (DSA)
    assert "STU027" in students  # Rahul (Python/ML)

    # Start DSA session on bst_deletion
    dash = orch.start_session("STU028", target_concepts=["bst_deletion"], goal="Master BST Deletion")
    assert dash["active_step"]["concept_id"] == "bst_deletion"

    # Generate active recall question
    q = orch.generate_next_question("STU028", concept_id="bst_deletion", question_type="open_ended")
    assert q["problem_id"]
    assert "successor" in q["prompt"].lower() or "two children" in q["prompt"].lower()

    # First hint request must trigger attempt_first nudge
    first_nudge = orch.request_hint("STU028", q["problem_id"])
    assert first_nudge["trigger"] == "attempt_first"
    assert first_nudge["hint"] is None

    # Second hint request delivers progressive level-1 hint
    second_nudge = orch.request_hint("STU028", q["problem_id"])
    assert second_nudge["hint_level"] == 1
    assert second_nudge["hint"]

    # Submit strong answer -> evaluation + mastery + analytics update
    submit_res = orch.submit_answer(
        student_id="STU028",
        problem_id=q["problem_id"],
        user_answer=(
            "Find the in-order successor (minimum node in the right subtree), copy its value "
            "into the node being deleted, and recursively delete the successor while re-linking "
            "its right child to its parent."
        ),
        confidence_self_rating=0.9,
        completion_time_seconds=45.0,
    )
    assert submit_res["evaluation"]["is_correct"] is True
    assert submit_res["evaluation"]["score"] >= 0.7

    analytics = orch.get_analytics("STU028")
    assert analytics["student_report"]["assessment_count"] == 1

    # Tutor chat works across routes
    chat_res = orch.chat("STU028", "Explain binary search trees with examples")
    assert chat_res["route"] == "rag"
    assert chat_res["reply"]


def test_fastapi_endpoints(tmp_path):
    app = create_app(data_dir=tmp_path / "api_data")

    status, health = _invoke_fastapi_route(app, "GET", "/api/health")
    assert status == 200
    assert health["status"] == "ok"

    status, concepts = _invoke_fastapi_route(app, "GET", "/api/concepts")
    assert status == 200
    concept_ids = {c["concept_id"] for c in concepts}
    assert {"bst_deletion", "binary_search", "python_basics", "transformers_llms"}.issubset(concept_ids)

    status, created = _invoke_fastapi_route(
        app,
        "POST",
        "/api/students",
        {
            "name": "API Learner",
            "learning_style": "VISUAL",
            "target_concepts": ["binary_search"],
        },
    )
    assert status == 200
    sid = created["profile"]["student_id"]

    status, q_data = _invoke_fastapi_route(
        app, "POST", "/api/practice/next", {"student_id": sid, "question_type": "multiple_choice"}
    )
    assert status == 200

    status, hint_res = _invoke_fastapi_route(
        app, "POST", "/api/practice/hint", {"student_id": sid, "problem_id": q_data["problem_id"]}
    )
    assert status == 200
    assert hint_res["trigger"] == "attempt_first"

    status, submit_res = _invoke_fastapi_route(
        app,
        "POST",
        "/api/practice/submit",
        {
            "student_id": sid,
            "problem_id": q_data["problem_id"],
            "user_answer": "wrong answer",
            "confidence_self_rating": 0.5,
            "completion_time_seconds": 30,
        },
    )
    assert status == 200
    assert submit_res["evaluation"]["is_correct"] is False
    assert submit_res["evaluation"]["error_type"] != "NONE"

    status, chat_res = _invoke_fastapi_route(
        app, "POST", "/api/chat", {"student_id": sid, "message": "Check my mastery progress"}
    )
    assert status == 200
    assert chat_res["route"] == "analytics"

    status, missing = _invoke_fastapi_route(app, "GET", "/api/analytics/DOES_NOT_EXIST")
    assert status == 404
