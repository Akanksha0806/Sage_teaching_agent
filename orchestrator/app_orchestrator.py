"""Unified SAGE Multi-Agent Application Orchestrator."""

from __future__ import annotations
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import json

from active_recall.generator import ActiveRecallGenerator
from active_recall.models import (
    DifficultyLevel,
    GenerationConfig,
    Question,
    QuestionType,
    RecallEvaluation,
    StudentMistake,
)
from analytics.models import AnalyticsRecord
from analytics.reports import build_system_report
from core.llm_provider import resolve_llm_client
from core.store import SAGEStateStore
from diagnostic.agent import DiagnosticAgent
from evaluation.agent import EvaluationMasteryAgent
from nudge.agent import NudgeDependencyAgent
from planner.agent import StrategyCurriculumAgent
from planner.models import (
    LearnerProfile,
    LearningStyle,
    PacePreference,
)
from rag.rag_pipeline import RAGPipeline


def web_search_enrichment(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """Enrich context with web search results using DuckDuckGo instant answer API.
    
    Returns a list of dicts with 'source' and 'content' keys, compatible with RAG chunks.
    Falls back gracefully if the search fails or no results are found.
    """
    import urllib.request
    import urllib.parse
    import urllib.error
    
    results = []
    try:
        # Use DuckDuckGo instant answer API (no API key required)
        encoded_query = urllib.parse.quote(query)
        url = f"https://api.duckduckgo.com/?q={encoded_query}&format=json&no_html=1&skip_disambig=1"
        
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "SAGE-Learning-System/1.0"}
        )
        
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))
            
            # Extract abstract if available
            if data.get("Abstract"):
                results.append({
                    "source": "DuckDuckGo Summary",
                    "content": data["Abstract"]
                })
            
            # Extract related topics
            for topic in data.get("RelatedTopics", [])[:max_results]:
                if isinstance(topic, dict) and topic.get("Text"):
                    results.append({
                        "source": topic.get("FirstURL", "Web Resource"),
                        "content": topic["Text"]
                    })
                    
    except Exception:
        # Silently fail - web search is optional enrichment
        pass
    
    return results


class SAGEAppOrchestrator:
    """Coordinates all 9 SAGE modules into a stateful, mastery-oriented learning loop."""

    def __init__(
        self,
        data_dir: str | Path = "data",
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
        rag_pipeline: Optional[RAGPipeline] = None,
    ):
        is_vercel = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))

        if is_vercel:
            self.data_dir = Path("/tmp/sage_data")
        else:
            self.data_dir = Path(data_dir)

        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.store = SAGEStateStore(
            state_path=self.data_dir / "sage_state.json"
        )

        self.llm_client, self.llm_provider_name = resolve_llm_client(
            provider=llm_provider,
            model=llm_model,
            fallback_to_mock=True,
        )

        self.planner_agent = StrategyCurriculumAgent()
        self.rag = rag_pipeline or RAGPipeline()
        self.recall_generator = ActiveRecallGenerator(llm_client=self.llm_client)
        self.diagnostic_agent = DiagnosticAgent()
        self.evaluation_agent = EvaluationMasteryAgent(
            recall_generator=self.recall_generator,
            diagnostic_agent=self.diagnostic_agent,
        )
        self.nudge_agent = NudgeDependencyAgent(storage_path=self.data_dir / "nudge_state.json")

    def set_llm_provider(self, provider: str, model: Optional[str] = None) -> str:
        """Dynamically reconfigure the LLM backend (auto | gemini | openai | mock)."""
        self.llm_client, self.llm_provider_name = resolve_llm_client(
            provider=provider,
            model=model,
            fallback_to_mock=True,
        )
        self.recall_generator.llm_client = self.llm_client
        return self.llm_provider_name

    # ---------------------------------------------------------
    # Student & Curriculum Context
    # ---------------------------------------------------------

    def list_students(self) -> List[Dict[str, Any]]:
        return self.store.list_students()

    def get_concepts(self) -> List[Dict[str, Any]]:
        return self.planner_agent.get_available_concepts()

    def create_or_update_student(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        student_id = str(payload.get("student_id") or f"STU_{uuid.uuid4().hex[:6].upper()}")
        existing = self.store.get_student_bucket(student_id)
        base = existing["profile"] if existing else {}

        profile = {
            "student_id": student_id,
            "name": payload.get("name") or base.get("name") or student_id,
            "academic_level": payload.get("academic_level", base.get("academic_level", "Undergraduate")),
            "branch": payload.get("branch", base.get("branch", "Computer Science")),
            "background_experience": payload.get("background_experience", base.get("background_experience", "Beginner")),
            "learning_style": str(payload.get("learning_style", base.get("learning_style", "HANDS_ON"))).upper(),
            "pace_preference": str(payload.get("pace_preference", base.get("pace_preference", "STANDARD"))).upper(),
            "learning_goals": payload.get("learning_goals", base.get("learning_goals", [])),
            "target_concepts": payload.get("target_concepts", base.get("target_concepts", ["bst_deletion"])),
            "known_concepts": payload.get("known_concepts", base.get("known_concepts", [])),
            "weak_concepts": payload.get("weak_concepts", base.get("weak_concepts", [])),
            "learning_preferences": payload.get("learning_preferences", base.get("learning_preferences", {})),
            "performance_history": payload.get("performance_history", base.get("performance_history", {})),
        }
        self.store.upsert_student(profile)
        return self.get_student_dashboard(student_id)

    def _to_learner_profile(self, profile: Dict[str, Any]) -> LearnerProfile:
        prior: Dict[str, float] = {}
        for cid in profile.get("known_concepts", []):
            if cid in self.planner_agent.graph.nodes:
                prior[cid] = 0.90

        for cid, raw_score in profile.get("performance_history", {}).items():
            if cid in self.planner_agent.graph.nodes:
                val = float(raw_score)
                normalized = val / 100.0 if val > 1.0 else val
                prior[cid] = max(prior.get(cid, 0.0), max(0.0, min(1.0, normalized)))

        try:
            style = LearningStyle(str(profile.get("learning_style", "HANDS_ON")).upper())
        except ValueError:
            style = LearningStyle.HANDS_ON

        try:
            pace = PacePreference(str(profile.get("pace_preference", "STANDARD")).upper())
        except ValueError:
            pace = PacePreference.STANDARD

        goals = profile.get("learning_goals") or ["Concept Mastery"]
        return LearnerProfile(
            learner_id=profile["student_id"],
            name=profile.get("name", profile["student_id"]),
            target_goal=goals[0],
            background_experience=profile.get("background_experience", "Beginner"),
            learning_style=style,
            pace_preference=pace,
            prior_knowledge=prior,
        )

    def _ensure_plan(
        self,
        student_id: str,
        target_concepts: Optional[List[str]] = None,
        force_regenerate: bool = False,
    ) -> Dict[str, Any]:
        bucket = self.store.get_student_bucket(student_id)
        if bucket is None:
            raise KeyError(f"Student '{student_id}' not found")

        profile = bucket["profile"]
        plan = bucket.get("plan")
        targets = target_concepts or profile.get("target_concepts") or ["bst_deletion"]
        valid_targets = [c for c in targets if c in self.planner_agent.graph.nodes] or ["bst_deletion"]

        if plan is None or force_regenerate:
            learner_profile = self._to_learner_profile(profile)
            plan = self.planner_agent.generate_learning_path(
                learner_profile=learner_profile,
                target_concept_ids=valid_targets,
            )
            if target_concepts:
                profile["target_concepts"] = valid_targets
                self.store.upsert_student(profile)
            self.store.update_bucket(student_id, plan=plan, active_question=None)
        return plan

    @staticmethod
    def _active_step(plan: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        steps = plan.get("steps", [])
        idx = plan.get("current_step_index", 0)
        if 0 <= idx < len(steps):
            return steps[idx]
        return None

    @staticmethod
    def _overall_mastery_percent(plan: Dict[str, Any]) -> int:
        steps = plan.get("steps", [])
        if not steps:
            return 0
        total = 0.0
        for s in steps:
            if s.get("status") == "MASTERED":
                total += max(float(s.get("current_mastery", 0.85)), float(s.get("target_mastery", 0.85)))
            else:
                total += float(s.get("current_mastery", 0.0))
        return round((total / len(steps)) * 100)

    def get_student_dashboard(self, student_id: str) -> Dict[str, Any]:
        plan = self._ensure_plan(student_id)
        bucket = self.store.get_student_bucket(student_id)
        assert bucket is not None
        profile = bucket["profile"]
        active_step = self._active_step(plan)

        rag_resources: List[Dict[str, Any]] = []
        if active_step:
            rag_resources = self.rag.retrieve_context(
                query=f"{active_step['concept_title']} {active_step.get('teaching_strategy', '')}",
                top_k=2,
                concept_id=active_step["concept_id"],
            )

        analytics_summary = self.get_analytics(student_id)
        goal_completed = active_step is None and len(plan.get("steps", [])) > 0

        return {
            "profile": profile,
            "plan": plan,
            "active_step": active_step,
            "overall_mastery": self._overall_mastery_percent(plan),
            "goal_completed": goal_completed,
            "study_brief": rag_resources,
            "active_question": bucket.get("active_question"),
            "analytics": analytics_summary,
            "llm_provider": self.llm_provider_name,
            "rag_backend": self.rag.retriever.backend,
        }

    # ---------------------------------------------------------
    # Session Start, Study Brief & Active Recall Generation
    # ---------------------------------------------------------

    def start_session(
        self,
        student_id: str,
        target_concepts: Optional[List[str]] = None,
        goal: Optional[str] = None,
        force_regenerate: bool = True,
    ) -> Dict[str, Any]:
        bucket = self.store.get_student_bucket(student_id)
        if bucket is None:
            raise KeyError(f"Student '{student_id}' not found")

        if goal:
            profile = bucket["profile"]
            goals = [goal] + [g for g in profile.get("learning_goals", []) if g != goal]
            profile["learning_goals"] = goals
            self.store.upsert_student(profile)

        self._ensure_plan(student_id, target_concepts=target_concepts, force_regenerate=force_regenerate)
        return self.get_student_dashboard(student_id)

    def _difficulty_for_step(self, step: Optional[Dict[str, Any]]) -> DifficultyLevel:
        if not step:
            return DifficultyLevel.INTERMEDIATE
        lvl = int(step.get("difficulty_level", 2))
        if lvl <= 1:
            return DifficultyLevel.BEGINNER
        if lvl <= 3:
            return DifficultyLevel.INTERMEDIATE
        return DifficultyLevel.ADVANCED

    def generate_next_question(
        self,
        student_id: str,
        concept_id: Optional[str] = None,
        question_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        plan = self._ensure_plan(student_id)
        bucket = self.store.get_student_bucket(student_id)
        assert bucket is not None

        active_step = self._active_step(plan)
        if concept_id and concept_id in self.planner_agent.graph.nodes:
            target_cid = concept_id
            concept_node = self.planner_agent.graph.get_concept(target_cid)
            target_title = concept_node.title if concept_node else target_cid
        elif active_step:
            target_cid = active_step["concept_id"]
            target_title = active_step["concept_title"]
        else:
            # Goal completed; offer a retention check on the last step
            last_step = plan["steps"][-1]
            target_cid = last_step["concept_id"]
            target_title = last_step["concept_title"]

        # Ground question generation in RAG material
        rag_chunks = self.rag.retrieve_context(
            query=f"{target_title} key concepts edge cases",
            top_k=3,
            concept_id=target_cid,
        )
        
        # Enrich with web search for additional context and question variety
        web_results = web_search_enrichment(f"{target_title} computer science tutorial examples")
        if web_results:
            rag_chunks.extend(web_results)
        
        source_text = "\n\n".join(c["content"] for c in rag_chunks) or target_title

        # --- Difficulty: rotate through all three levels across the question bank ---
        # We want at least 5 questions per concept that vary in difficulty.
        # Count how many questions have been seen for this concept and cycle:
        # Q1→BEGINNER, Q2→INTERMEDIATE, Q3→ADVANCED, Q4→INTERMEDIATE, Q5→BEGINNER, ...
        seen = bucket.get("seen_questions", [])
        concept_seen_count = sum(
            1 for s in seen
            if isinstance(s, str) or (isinstance(s, dict) and s.get("concept_id") == target_cid)
        )
        # Rotating difficulty schedule: 5-question cycle spanning all three levels
        _difficulty_cycle = [
            DifficultyLevel.BEGINNER,
            DifficultyLevel.INTERMEDIATE,
            DifficultyLevel.ADVANCED,
            DifficultyLevel.INTERMEDIATE,
            DifficultyLevel.BEGINNER,
        ]
        base_difficulty = _difficulty_cycle[concept_seen_count % len(_difficulty_cycle)]

        # Optionally override with eval-history adaptation (but only after 3+ answers)
        eval_history = [
            RecallEvaluation.from_dict(e) for e in bucket.get("eval_history", [])
        ]
        if len(eval_history) >= 3:
            base_difficulty = self.recall_generator.adapt_difficulty(base_difficulty, eval_history[-5:])

        mistakes = [
            StudentMistake.from_dict(m)
            for m in bucket.get("mistakes", [])
            if m.get("concept") == target_cid
        ]
        gaps = bucket["profile"].get("weak_concepts", [])

        # --- Question type: when explicitly requested, force ONLY that type ---
        # True/false removed per user request — only MCQ and open-ended remain.
        if question_type:
            try:
                qt = QuestionType.from_string(question_type)
                if qt == QuestionType.TRUE_FALSE:
                    qt = QuestionType.MULTIPLE_CHOICE  # fallback
                q_types = [qt]
            except ValueError:
                q_types = [QuestionType.OPEN_ENDED, QuestionType.MULTIPLE_CHOICE]
        else:
            q_types = [QuestionType.OPEN_ENDED, QuestionType.MULTIPLE_CHOICE]

        # Generate a batch of 5+ questions with varying difficulty to ensure variety
        # The user wants at least 5 different questions per topic
        cfg = GenerationConfig(
            difficulty=base_difficulty,
            question_types=q_types,
            num_questions=5,  # Generate 5 questions at once for variety
            target_concept=target_cid,
            focus_areas=[target_title],
            learning_gaps=gaps or None,
            previous_mistakes=mistakes or None,
            exclude_questions=seen[-10:] or None,
        )

        questions = self.recall_generator.generate_questions(source_text, config=cfg)
        if not questions:
            # Retry without exclude filter if bank exhausted
            cfg.exclude_questions = None
            questions = self.recall_generator.generate_questions(source_text, config=cfg)

        if not questions:
            raise ValueError("Failed to generate any questions for this concept.")

        # Store all generated questions and select one to return now
        all_question_prompts = [q.prompt for q in questions]
        stored_questions = [q.to_dict() for q in questions]

        # Select the first question (or rotate based on seen count)
        q_index = concept_seen_count % len(questions)
        q = questions[q_index]
        problem_id = f"{student_id}_{target_cid}_{uuid.uuid4().hex[:8]}"

        # Get concept notes from RAG to show before the first question
        concept_notes = "\n\n".join(
            f"**{c['source']}**: {c['content'][:500]}{'...' if len(c['content']) > 500 else ''}"
            for c in rag_chunks[:3]
        ) if rag_chunks else None

        # Public view omits correct_answer until submitted
        q_dict = q.to_dict()
        q_payload = {
            "problem_id": problem_id,
            "concept_id": target_cid,
            "concept_title": target_title,
            "question": q_dict,
            "study_context": rag_chunks,
            "hints_available": len(q.hints),
            "all_questions": stored_questions,  # Store all 5 questions
            "current_q_index": q_index,
        }

        seen.extend(all_question_prompts)
        self.store.update_bucket(
            student_id,
            active_question=q_payload,
            seen_questions=seen[-25:],
        )

        return {
            "problem_id": problem_id,
            "concept_id": target_cid,
            "concept_title": target_title,
            "id": q.id,
            "prompt": q.prompt,
            "question_type": q.question_type.value,
            "difficulty": q.difficulty.value,
            "options": q.options,
            "hints_available": len(q.hints),
            "targeted_gap": q.targeted_gap,
            "study_context": rag_chunks,
            "concept_notes": concept_notes,  # Notes to show before questions
            "questions_remaining": len(questions) - 1,  # How many more questions available
        }

    # ---------------------------------------------------------
    # Nudge & Scaffolding (Attempt-First + Progressive Hints)
    # ---------------------------------------------------------

    def request_hint(self, student_id: str, problem_id: str) -> Dict[str, Any]:
        bucket = self.store.get_student_bucket(student_id)
        if bucket is None:
            raise KeyError(f"Student '{student_id}' not found")

        active = bucket.get("active_question")
        if not active or active.get("problem_id") != problem_id:
            raise ValueError("Active question not found for this problem_id; generate a question first.")

        q = Question.from_dict(active["question"])
        hints = list(q.hints)
        if not hints:
            hints = [
                self.recall_generator.get_hint(q, hint_level=1),
                self.recall_generator.get_hint(q, hint_level=2),
            ]
            active["question"]["hints"] = hints
            self.store.update_bucket(student_id, active_question=active)

        nudge_result = self.nudge_agent.process({
            "student_id": student_id,
            "concept": active["concept_id"],
            "problem_id": problem_id,
            "action": "hint",
            "hints": hints,
        })
        return nudge_result

    # ---------------------------------------------------------
    # Evaluation, Diagnostic, Plan Adaptation & Analytics
    # ---------------------------------------------------------

    def submit_answer(
        self,
        student_id: str,
        problem_id: str,
        user_answer: str,
        confidence_self_rating: float = 0.8,
        completion_time_seconds: float = 60.0,
    ) -> Dict[str, Any]:
        plan = self._ensure_plan(student_id)
        bucket = self.store.get_student_bucket(student_id)
        assert bucket is not None

        active = bucket.get("active_question")
        if not active or active.get("problem_id") != problem_id:
            raise ValueError("Active question not found for this problem_id.")

        q = Question.from_dict(active["question"])
        concept_id = active["concept_id"]
        active_step = self._active_step(plan)
        step_id = active_step["step_id"] if active_step else f"review_{concept_id}"
        target_mastery = float(active_step.get("target_mastery", 0.85)) if active_step else 0.85

        # Count hints delivered so far for this problem
        nudge_state = self.nudge_agent.students.get(student_id, {}).get("problems", {}).get(problem_id, {})
        hints_used = int(nudge_state.get("hints_delivered", 0))
        prev_attempts = int(nudge_state.get("attempts", 0))

        eval_history = [RecallEvaluation.from_dict(e) for e in bucket.get("eval_history", [])]

        eval_res = self.evaluation_agent.evaluate(
            student_id=student_id,
            question=q,
            user_answer=user_answer,
            concept_id=concept_id,
            step_id=step_id,
            target_mastery=target_mastery,
            confidence_self_rating=confidence_self_rating,
            hints_used=hints_used,
            completion_time_seconds=completion_time_seconds,
            previous_attempts=prev_attempts,
            history=eval_history,
        )

        # Update NudgeDependencyAgent (complete on correct, attempt on incorrect so retry/hint works)
        nudge_action = "complete" if eval_res.is_correct else "attempt"
        nudge_res = self.nudge_agent.process({
            "student_id": student_id,
            "concept": concept_id,
            "problem_id": problem_id,
            "action": nudge_action,
            "is_correct": eval_res.is_correct,
        })

        # Adapt learning plan when step matches active step
        adapted_plan = plan
        if active_step and active_step.get("concept_id") == concept_id:
            adapted_plan = self.planner_agent.adapt_learning_path(
                current_plan=plan,
                feedback={
                    "learner_id": student_id,
                    "step_id": step_id,
                    "concept_id": concept_id,
                    "score": eval_res.score,
                    "confidence_self_rating": confidence_self_rating,
                    "completion_time_seconds": completion_time_seconds,
                    "hints_used": hints_used,
                    "error_tags": eval_res.error_tags,
                    "user_feedback_comments": eval_res.feedback,
                },
            )

        # Update student profile & mistakes
        profile = bucket["profile"]
        perf = dict(profile.get("performance_history", {}))
        perf[concept_id] = eval_res.score_percent
        profile["performance_history"] = perf

        known = list(profile.get("known_concepts", []))
        weak = list(profile.get("weak_concepts", []))
        if eval_res.mastery_achieved:
            if concept_id not in known:
                known.append(concept_id)
            if concept_id in weak:
                weak.remove(concept_id)
        elif not eval_res.is_correct:
            if concept_id not in weak:
                weak.append(concept_id)
        profile["known_concepts"] = known
        profile["weak_concepts"] = weak

        mistakes = list(bucket.get("mistakes", []))
        if not eval_res.is_correct:
            mistakes.append(
                StudentMistake(
                    concept=concept_id,
                    incorrect_answer=user_answer,
                    misconception=eval_res.misconception or eval_res.knowledge_gap,
                    question_prompt=q.prompt,
                    question_type=q.question_type,
                ).to_dict()
            )

        eval_history.append(
            RecallEvaluation(
                question_id=q.id,
                user_answer=user_answer,
                is_correct=eval_res.is_correct,
                score=eval_res.score,
                feedback=eval_res.feedback,
                suggested_review=eval_res.suggested_review,
                next_recommended_difficulty=DifficultyLevel.from_string(eval_res.next_recommended_difficulty),
            )
        )

        # Record analytics observation
        analytics_records = list(bucket.get("analytics_records", []))
        prior_scores = [r["score"] for r in analytics_records if r.get("concept_id") == concept_id and r.get("score") is not None]
        pre_score = prior_scores[0] if prior_scores else None
        concept_node = self.planner_agent.graph.get_concept(concept_id)

        record = AnalyticsRecord(
            learner_id=student_id,
            concept_id=concept_id,
            session_id=adapted_plan.get("plan_id"),
            topic=concept_node.title if concept_node else concept_id,
            pre_test_score=pre_score,
            post_test_score=eval_res.score if pre_score is not None else None,
            score=eval_res.score,
            attempts=1,
            correct_attempts=1 if eval_res.is_correct else 0,
            incorrect_attempts=0 if eval_res.is_correct else 1,
            hints_used=hints_used,
            mastery=eval_res.effective_mastery,
            mastery_threshold=target_mastery,
            timestamp=datetime.now(timezone.utc).isoformat(),
            time_spent_seconds=completion_time_seconds,
            error_tags=eval_res.error_tags,
        )
        analytics_records.append(record.to_dict())

        next_active_step = self._active_step(adapted_plan)
        goal_completed = next_active_step is None and len(adapted_plan.get("steps", [])) > 0

        self.store.upsert_student(profile)
        self.store.update_bucket(
            student_id,
            plan=adapted_plan,
            active_question=None if eval_res.is_correct else active,
            mistakes=mistakes[-20:],
            eval_history=[e.to_dict() for e in eval_history[-30:]],
            analytics_records=analytics_records,
        )

        return {
            "evaluation": eval_res.to_dict(),
            "correct_answer": q.correct_answer,
            "explanation": q.explanation,
            "nudge": nudge_res,
            "plan": adapted_plan,
            "active_step": next_active_step,
            "overall_mastery": self._overall_mastery_percent(adapted_plan),
            "goal_completed": goal_completed,
            "independence_message": (
                "You have mastered the target concepts independently. End your session and try solving new problems on your own!"
                if goal_completed
                else nudge_res.get("message")
            ),
        }

    # ---------------------------------------------------------
    # Interactive Tutor Chat (Non-Spoon-Feeding)
    # ---------------------------------------------------------

    def chat(self, student_id: str, message: str) -> Dict[str, Any]:
        plan = self._ensure_plan(student_id)
        bucket = self.store.get_student_bucket(student_id)
        assert bucket is not None

        active_step = self._active_step(plan)
        concept_id = active_step["concept_id"] if active_step else None
        concept_title = active_step["concept_title"] if active_step else "Independent Mastery"

        text = message.lower()
        if any(w in text for w in ["diagnose", "mistake", "weak", "gap"]):
            route = "diagnostic"
        elif any(w in text for w in ["practice", "quiz", "question", "test"]):
            route = "practice"
        elif any(w in text for w in ["hint", "stuck", "help"]):
            route = "nudge"
        elif any(w in text for w in ["note", "notes", "material", "example", "explain", "learn", "understand"]):
            route = "rag"
        elif any(w in text for w in ["mastery", "progress", "score", "analytics"]):
            route = "analytics"
        else:
            route = "strategy"

        rag_chunks = self.rag.retrieve_context(message, top_k=2, concept_id=concept_id)
        rag_summary = "\n".join(f"- {c['content'][:260]}" for c in rag_chunks)

        if route == "nudge" and bucket.get("active_question"):
            prob_id = bucket["active_question"]["problem_id"]
            nudge_res = self.request_hint(student_id, prob_id)
            reply = nudge_res.get("hint") or nudge_res.get("message")
        elif route == "diagnostic":
            weak = bucket["profile"].get("weak_concepts", [])
            mistakes = bucket.get("mistakes", [])
            if mistakes:
                latest = mistakes[-1]
                reply = (
                    f"Recent focus gap on {latest['concept']}: {latest.get('misconception') or 'conceptual mismatch'}. "
                    "Try a targeted recall problem on this gap rather than re-reading notes."
                )
            elif weak:
                reply = f"Your profile highlights {', '.join(weak)} as areas to strengthen. Let's test your recall on {concept_title}."
            else:
                reply = f"No unresolved misconceptions logged yet. Let's test your understanding of {concept_title}."
        elif route == "analytics":
            report = self.get_analytics(student_id)["student_report"]
            avg_score = report.get("average_score")
            hint_dep = report.get("average_hint_dependency")
            reply = (
                f"Current Mastery Index: {self._overall_mastery_percent(plan)}%. "
                f"Assessments completed: {report.get('assessment_count', 0)}. "
                f"Average score: {round(avg_score * 100) if avg_score is not None else 'N/A'}%. "
                f"Hint dependency: {round(hint_dep, 2) if hint_dep is not None else 'N/A'}."
            )
        elif route == "practice":
            reply = (
                f"Ready for active recall on {concept_title}. Click 'Next Practice Question' in the Practice view, "
                "and attempt it on your own before requesting a nudge."
            )
        else:
            # RAG + Strategy prompt via configured LLM (or offline concise pedagogical synthesis)
            if self.llm_provider_name != "mock":
                prompt = (
                    f"Student ({bucket['profile']['name']}, style={bucket['profile'].get('learning_style')}) "
                    f"is working on '{concept_title}'.\n"
                    f"Reference material:\n{rag_summary}\n\n"
                    f"Student message: {message}\n\n"
                    "Respond concisely as SAGE: clarify the core principle using the reference material, "
                    "do NOT give away answers to active problems, and end with 1 short active-recall check question."
                )
                reply = self.llm_client.generate(
                    prompt=prompt,
                    system_prompt="You are SAGE, a non-addictive, mastery-oriented AI tutor that builds learner independence.",
                )
            else:
                excerpt = rag_chunks[0]["content"] if rag_chunks else f"Focus on the core invariant of {concept_title}."
                reply = (
                    f"[{concept_title}] {excerpt}\n\n"
                    f"Active recall check: Can you summarize in one sentence why this invariant matters for {concept_title}?"
                )

        history = list(bucket.get("chat_history", []))
        now = datetime.now(timezone.utc).isoformat()
        history.append({"role": "user", "message": message, "timestamp": now})
        history.append({"role": "sage", "message": reply, "route": route, "timestamp": now, "sources": [c["source"] for c in rag_chunks]})
        self.store.update_bucket(student_id, chat_history=history[-40:])

        return {
            "student_id": student_id,
            "route": route,
            "reply": reply,
            "sources": rag_chunks,
            "active_step": active_step,
            "history": history[-20:],
        }

    # ---------------------------------------------------------
    # System & Learner Analytics
    # ---------------------------------------------------------

    def get_analytics(self, student_id: str) -> Dict[str, Any]:
        bucket = self.store.get_student_bucket(student_id)
        if bucket is None:
            raise KeyError(f"Student '{student_id}' not found")

        raw_records = bucket.get("analytics_records", [])
        student_objs = [AnalyticsRecord(**r) for r in raw_records]
        student_report = build_system_report(student_objs).to_dict()

        all_raw = self.store.all_analytics_records()
        system_objs = [AnalyticsRecord(**r) for r in all_raw]
        system_report = build_system_report(system_objs).to_dict()

        # Compute concept-level nudge independence metrics
        nudge_by_concept: Dict[str, Any] = {}
        nudge_state = self.nudge_agent.students.get(student_id, {"problems": {}, "events": {}})
        for cid in bucket["profile"].get("target_concepts", []):
            nudge_by_concept[cid] = NudgeDependencyAgent._metrics(nudge_state, cid)

        return {
            "student_report": student_report,
            "system_report": system_report,
            "recent_records": raw_records[-15:],
            "nudge_metrics_by_concept": nudge_by_concept,
        }

