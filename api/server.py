"""FastAPI server exposing the unified SAGE multi-agent learning platform."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from orchestrator.app_orchestrator import SAGEAppOrchestrator


class StudentUpsertRequest(BaseModel):
    student_id: Optional[str] = None
    name: str
    academic_level: str = "Undergraduate"
    branch: str = "Computer Science"
    background_experience: str = "Beginner"
    learning_style: str = "VISUAL"
    pace_preference: str = "STANDARD"
    learning_goals: List[str] = Field(default_factory=list)
    target_concepts: List[str] = Field(default_factory=lambda: ["bst_deletion"])
    known_concepts: List[str] = Field(default_factory=list)
    weak_concepts: List[str] = Field(default_factory=list)


class SessionStartRequest(BaseModel):
    student_id: str
    target_concepts: Optional[List[str]] = None
    goal: Optional[str] = None
    force_regenerate: bool = True


class NextQuestionRequest(BaseModel):
    student_id: str
    concept_id: Optional[str] = None
    question_type: Optional[str] = None


class HintRequest(BaseModel):
    student_id: str
    problem_id: str


class SubmitAnswerRequest(BaseModel):
    student_id: str
    problem_id: str
    user_answer: str
    confidence_self_rating: float = Field(default=0.8, ge=0.0, le=1.0)
    completion_time_seconds: float = Field(default=60.0, ge=0.0)


class ChatRequest(BaseModel):
    student_id: str
    message: str


class LLMConfigRequest(BaseModel):
    provider: str = "auto"  # auto | gemini | openai | mock
    model: Optional[str] = None


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    track: str = "dsa"  # "dsa" or "ml"
    background_experience: str = "Beginner"
    learning_style: str = "VISUAL"


class LoginRequest(BaseModel):
    email: str
    password: str


def create_app(data_dir: str | Path = "data") -> FastAPI:
    app = FastAPI(
        title="SAGE — Adaptive AI Learning & Mastery System",
        version="1.0.0",
        description="Unified multi-agent backend for SAGE (DSA & Python/ML tracks).",
    )

    # In production set ALLOWED_ORIGINS to a comma-separated list of your
    # frontend domains, e.g. "https://myapp.com,https://www.myapp.com".
    # Leaving it unset keeps the wildcard, which is fine for local dev.
    _raw_origins = os.getenv("ALLOWED_ORIGINS", "")
    _origins: list[str] = (
        [o.strip() for o in _raw_origins.split(",") if o.strip()]
        if _raw_origins
        else ["*"]
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins,
        allow_credentials=False if "*" in _origins else True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    orchestrator = SAGEAppOrchestrator(data_dir=data_dir)
    app.state.orchestrator = orchestrator

    @app.get("/api/health")
    def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "llm_provider": orchestrator.llm_provider_name,
            "has_gemini_key": bool(os.getenv("GEMINI_API_KEY")),
            "has_openai_key": bool(os.getenv("OPENAI_API_KEY")),
            "rag_backend": orchestrator.rag.retriever.backend,
            "indexed_chunks": orchestrator.rag.retriever.count(),
        }

    @app.post("/api/config/llm")
    def configure_llm(req: LLMConfigRequest) -> Dict[str, Any]:
        resolved = orchestrator.set_llm_provider(req.provider, req.model)
        return {
            "requested": req.provider,
            "active_provider": resolved,
            "has_gemini_key": bool(os.getenv("GEMINI_API_KEY")),
            "has_openai_key": bool(os.getenv("OPENAI_API_KEY")),
        }

    @app.get("/api/concepts")
    def get_concepts() -> List[Dict[str, Any]]:
        return orchestrator.get_concepts()

    @app.get("/api/students")
    def list_students() -> List[Dict[str, Any]]:
        return orchestrator.list_students()

    @app.post("/api/students")
    def upsert_student(req: StudentUpsertRequest) -> Dict[str, Any]:
        return orchestrator.create_or_update_student(req.model_dump())

    @app.get("/api/students/{student_id}/dashboard")
    def get_dashboard(student_id: str) -> Dict[str, Any]:
        try:
            return orchestrator.get_student_dashboard(student_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/session/start")
    def start_session(req: SessionStartRequest) -> Dict[str, Any]:
        try:
            return orchestrator.start_session(
                student_id=req.student_id,
                target_concepts=req.target_concepts,
                goal=req.goal,
                force_regenerate=req.force_regenerate,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/practice/next")
    def next_question(req: NextQuestionRequest) -> Dict[str, Any]:
        try:
            return orchestrator.generate_next_question(
                student_id=req.student_id,
                concept_id=req.concept_id,
                question_type=req.question_type,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/practice/hint")
    def request_hint(req: HintRequest) -> Dict[str, Any]:
        try:
            return orchestrator.request_hint(student_id=req.student_id, problem_id=req.problem_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/practice/submit")
    def submit_answer(req: SubmitAnswerRequest) -> Dict[str, Any]:
        try:
            return orchestrator.submit_answer(
                student_id=req.student_id,
                problem_id=req.problem_id,
                user_answer=req.user_answer,
                confidence_self_rating=req.confidence_self_rating,
                completion_time_seconds=req.completion_time_seconds,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/chat")
    def chat(req: ChatRequest) -> Dict[str, Any]:
        try:
            return orchestrator.chat(student_id=req.student_id, message=req.message)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/chat/{student_id}")
    def get_chat_history(student_id: str) -> Dict[str, Any]:
        bucket = orchestrator.store.get_student_bucket(student_id)
        if bucket is None:
            raise HTTPException(status_code=404, detail=f"Student '{student_id}' not found")
        return {"student_id": student_id, "history": bucket.get("chat_history", [])}

    @app.get("/api/analytics/{student_id}")
    def get_analytics(student_id: str) -> Dict[str, Any]:
        try:
            return orchestrator.get_analytics(student_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # ── Auth: register & login ─────────────────────────────────────────────────
    # Credentials are stored as a hashed entry inside each student's profile.
    # This is intentionally lightweight — not a production auth system.

    def _hash_pw(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    @app.post("/api/auth/register")
    def register(req: RegisterRequest) -> Dict[str, Any]:
        # Check if email already taken
        for s in orchestrator.store.list_students():
            if s.get("email") == req.email.lower().strip():
                raise HTTPException(status_code=409, detail="An account with that email already exists.")

        dsa_concepts = [
            "arrays_and_complexity", "binary_search",
            "binary_search_trees", "bst_deletion", "avl_balanced_trees",
        ]
        ml_concepts = [
            "python_basics", "math_linear_algebra",
            "data_manipulation_numpy_pandas", "supervised_learning_foundations",
            "classification_eval_metrics",
        ]
        is_dsa = req.track.lower() == "dsa"

        payload = {
            "name": req.name.strip(),
            "email": req.email.lower().strip(),
            "password_hash": _hash_pw(req.password),
            "background_experience": req.background_experience,
            "learning_style": req.learning_style.upper(),
            "track": "dsa" if is_dsa else "ml",
            "learning_goals": [
                "Master Binary Search Tree Deletion" if is_dsa
                else "Master Python & Supervised Machine Learning"
            ],
            "target_concepts": dsa_concepts if is_dsa else ml_concepts,
        }
        try:
            dash = orchestrator.create_or_update_student(payload)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        profile = dash["profile"]
        return {
            "student_id": profile["student_id"],
            "name": profile["name"],
            "email": profile.get("email", ""),
            "track": profile.get("track", "dsa"),
        }

    @app.post("/api/auth/login")
    def login(req: LoginRequest) -> Dict[str, Any]:
        email = req.email.lower().strip()
        pw_hash = _hash_pw(req.password)
        for s in orchestrator.store.list_students():
            if s.get("email") == email and s.get("password_hash") == pw_hash:
                return {
                    "student_id": s["student_id"],
                    "name": s["name"],
                    "email": s.get("email", ""),
                    "track": s.get("track", "dsa"),
                }
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    # ── Serve the built React frontend ────────────────────────────────────────
    # `frontend/dist` is populated by running `npm run build` inside `frontend/`.
    # When present, FastAPI serves the static assets and falls back to index.html
    # for all non-API routes so that React Router works correctly.
    _dist = Path(__file__).parent.parent / "frontend" / "dist"
    if _dist.exists():
        app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str) -> FileResponse:  # noqa: ARG001
            return FileResponse(_dist / "index.html")

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    _port = int(os.getenv("PORT", "8000"))
    _dev = os.getenv("SAGE_DEV", "").lower() in {"1", "true", "yes"}
    uvicorn.run("api.server:app", host="0.0.0.0", port=_port, reload=_dev)

