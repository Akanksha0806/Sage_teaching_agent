
"""Unified persistent state repository for SAGE students, plans, practice, and analytics."""

from __future__ import annotations

import json
import os
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from supabase import create_client


DEFAULT_PROFILES_SEED: Dict[str, Dict[str, Any]] = {
    "STU028": {
        "student_id": "STU028",
        "name": "Tanushree",
        "academic_level": "3rd Year",
        "branch": "Computer Science",
        "background_experience": "Intermediate",
        "learning_style": "VISUAL",
        "pace_preference": "STANDARD",
        "learning_goals": [
            "Master Binary Search Tree Deletion",
            "Build strong DSA problem-solving independence",
        ],
        "target_concepts": [
            "arrays_and_complexity",
            "binary_search",
            "binary_search_trees",
            "bst_deletion",
            "avl_balanced_trees",
        ],
        "known_concepts": [
            "arrays_and_complexity",
            "binary_search",
            "binary_search_trees",
        ],
        "weak_concepts": [
            "In-order Successor Identification",
            "Leaf node pointers",
        ],
        "learning_preferences": {"style": "visual", "practice": "yes"},
        "performance_history": {
            "arrays_and_complexity": 92,
            "binary_search": 88,
            "binary_search_trees": 86,
            "bst_deletion": 55,
        },
    },
    "STU027": {
        "student_id": "STU027",
        "name": "Rahul",
        "academic_level": "3rd Year",
        "branch": "Computer Science",
        "background_experience": "Beginner",
        "learning_style": "HANDS_ON",
        "pace_preference": "STANDARD",
        "learning_goals": [
            "Improve Machine Learning skills",
            "Prepare for technical interviews",
            "Build a Machine Learning project",
        ],
        "target_concepts": [
            "python_basics",
            "math_linear_algebra",
            "data_manipulation_numpy_pandas",
            "supervised_learning_foundations",
            "classification_eval_metrics",
        ],
        "known_concepts": ["python_basics"],
        "weak_concepts": [
            "math_linear_algebra",
            "supervised_learning_foundations",
        ],
        "learning_preferences": {"style": "visual", "practice": "yes"},
        "performance_history": {
            "python_basics": 88,
            "data_manipulation_numpy_pandas": 76,
            "supervised_learning_foundations": 62,
        },
    },
}


class SAGEStateStore:
    """Supabase-backed persistent store, with JSON storage for local development."""

    TABLE_NAME = "sage_student_state"

    def __init__(
        self,
        state_path: str | Path = "data/sage_state.json",
        legacy_profiles_path: str | Path = "student_profiles.json",
    ):
        self.state_path = Path(state_path)
        self.legacy_profiles_path = Path(legacy_profiles_path)
        self._data: Dict[str, Any] = {"students": {}}

        supabase_url = os.getenv("SUPABASE_URL")
        supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

        is_vercel = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))

        self.supabase = None

        if supabase_url and supabase_key:
            self.supabase = create_client(supabase_url, supabase_key)
            self._load_or_seed()
        elif is_vercel:
            raise RuntimeError(
                "Supabase is required on Vercel. Configure "
                "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY "
                "in Vercel Environment Variables."
            )
        else:
            self._load_or_seed()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _normalize_legacy_profile(prof: Dict[str, Any]) -> Dict[str, Any]:
        style_raw = str(
            prof.get("learning_preferences", {}).get("style", "HANDS_ON")
        ).upper()

        style_map = {
            "VISUAL": "VISUAL",
            "SOCRATIC": "SOCRATIC",
            "HANDS_ON": "HANDS_ON",
            "DIRECT": "DIRECT",
            "PROJECT_BASED": "PROJECT_BASED",
        }

        return {
            "student_id": prof["student_id"],
            "name": prof.get("name", prof["student_id"]),
            "academic_level": prof.get("academic_level", ""),
            "branch": prof.get("branch", ""),
            "background_experience": prof.get("background_experience", "Beginner"),
            "learning_style": style_map.get(style_raw, "HANDS_ON"),
            "pace_preference": prof.get("pace_preference", "STANDARD"),
            "learning_goals": list(prof.get("learning_goals", [])),
            "target_concepts": list(prof.get("target_concepts", [])),
            "known_concepts": list(prof.get("known_concepts", [])),
            "weak_concepts": list(prof.get("weak_concepts", [])),
            "learning_preferences": dict(prof.get("learning_preferences", {})),
            "performance_history": dict(prof.get("performance_history", {})),
        }

    @staticmethod
    def _new_student_bucket(profile: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "profile": deepcopy(profile),
            "plan": None,
            "active_question": None,
            "seen_questions": [],
            "mistakes": [],
            "eval_history": [],
            "analytics_records": [],
            "chat_history": [],
            "updated_at": SAGEStateStore._now(),
        }

    # -------------------- SUPABASE STORAGE --------------------

    def _remote_get_all(self) -> Dict[str, Any]:
        response = (
            self.supabase.table(self.TABLE_NAME)
            .select("student_id,state")
            .execute()
        )

        students = {}
        for row in response.data or []:
            state = row.get("state")
            if isinstance(state, dict):
                students[row["student_id"]] = state

        return {"students": students}

    def _remote_get_student(self, student_id: str) -> Optional[Dict[str, Any]]:
        response = (
            self.supabase.table(self.TABLE_NAME)
            .select("state")
            .eq("student_id", student_id)
            .limit(1)
            .execute()
        )

        if not response.data:
            return None

        state = response.data[0].get("state")
        return deepcopy(state) if isinstance(state, dict) else None

    def _remote_save_student(
        self, student_id: str, bucket: Dict[str, Any]
    ) -> None:
        self.supabase.table(self.TABLE_NAME).upsert(
            {
                "student_id": student_id,
                "state": bucket,
                "updated_at": self._now(),
            },
            on_conflict="student_id",
        ).execute()

    def _load_remote_or_seed(self) -> None:
        self._data = self._remote_get_all()

        if self._data["students"]:
            return

        # Seed default profiles only when the Supabase table is empty.
        for sid, profile in DEFAULT_PROFILES_SEED.items():
            bucket = self._new_student_bucket(profile)
            self._remote_save_student(sid, bucket)
            self._data["students"][sid] = bucket

        if self.legacy_profiles_path.exists():
            try:
                legacy = json.loads(
                    self.legacy_profiles_path.read_text(encoding="utf-8")
                )
                for sid, prof in legacy.items():
                    if sid not in self._data["students"]:
                        normalized = self._normalize_legacy_profile(prof)
                        bucket = self._new_student_bucket(normalized)
                        self._remote_save_student(sid, bucket)
                        self._data["students"][sid] = bucket
            except Exception:
                pass

    # -------------------- LOCAL JSON STORAGE --------------------

    def _load_or_seed(self) -> None:
        if self.supabase is not None:
            self._load_remote_or_seed()
            return

        if self.state_path.exists():
            try:
                loaded = json.loads(
                    self.state_path.read_text(encoding="utf-8")
                )
                if isinstance(loaded, dict) and isinstance(
                    loaded.get("students"), dict
                ):
                    self._data = loaded
                    return
            except Exception:
                pass

        for sid, profile in DEFAULT_PROFILES_SEED.items():
            self._data["students"][sid] = self._new_student_bucket(profile)

        if self.legacy_profiles_path.exists():
            try:
                legacy = json.loads(
                    self.legacy_profiles_path.read_text(encoding="utf-8")
                )
                for sid, prof in legacy.items():
                    if sid not in self._data["students"]:
                        normalized = self._normalize_legacy_profile(prof)
                        self._data["students"][sid] = self._new_student_bucket(
                            normalized
                        )
            except Exception:
                pass

        self._save()

    def _save(self) -> None:
        if self.supabase is not None:
            return

        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(self.state_path.suffix + ".tmp")
        tmp.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
        tmp.replace(self.state_path)

    # -------------------- PUBLIC STORE METHODS --------------------

    def list_students(self) -> List[Dict[str, Any]]:
        if self.supabase is not None:
            data = self._remote_get_all()
        else:
            data = self._data

        return [
            deepcopy(bucket["profile"])
            for bucket in data["students"].values()
            if isinstance(bucket, dict) and "profile" in bucket
        ]

    def get_student_bucket(self, student_id: str) -> Optional[Dict[str, Any]]:
        if self.supabase is not None:
            return self._remote_get_student(student_id)

        bucket = self._data["students"].get(student_id)
        return deepcopy(bucket) if bucket is not None else None

    def upsert_student(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        sid = profile["student_id"]

        if self.supabase is not None:
            existing = self._remote_get_student(sid)

            if existing is not None:
                existing["profile"] = deepcopy(profile)
                existing["updated_at"] = self._now()
                bucket = existing
            else:
                bucket = self._new_student_bucket(profile)

            self._remote_save_student(sid, bucket)
            return deepcopy(bucket)

        if sid in self._data["students"]:
            self._data["students"][sid]["profile"] = deepcopy(profile)
            self._data["students"][sid]["updated_at"] = self._now()
        else:
            self._data["students"][sid] = self._new_student_bucket(profile)

        self._save()
        return deepcopy(self._data["students"][sid])

    def update_bucket(self, student_id: str, **updates: Any) -> Dict[str, Any]:
        if self.supabase is not None:
            bucket = self._remote_get_student(student_id)

            if bucket is None:
                raise KeyError(f"Student '{student_id}' not found")

            for key, value in updates.items():
                bucket[key] = deepcopy(value)

            bucket["updated_at"] = self._now()
            self._remote_save_student(student_id, bucket)
            return deepcopy(bucket)

        if student_id not in self._data["students"]:
            raise KeyError(f"Student '{student_id}' not found")

        bucket = self._data["students"][student_id]

        for key, value in updates.items():
            bucket[key] = deepcopy(value)

        bucket["updated_at"] = self._now()
        self._save()
        return deepcopy(bucket)

    def all_analytics_records(self) -> List[Dict[str, Any]]:
        if self.supabase is not None:
            data = self._remote_get_all()
        else:
            data = self._data

        records: List[Dict[str, Any]] = []

        for bucket in data["students"].values():
            records.extend(deepcopy(bucket.get("analytics_records", [])))

        return records
