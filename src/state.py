import json
import os
import uuid
from datetime import datetime
from typing import Optional


class StateManager:
    def __init__(self, path: str = "state.json"):
        self.path = path
        self._data = self._load()

    def _load(self) -> dict:
        if not os.path.exists(self.path):
            return {
                "processed": {},
                "pending_errata": [],
                "failed_ids": [],
            }
        with open(self.path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "failed_ids" not in data:
            data["failed_ids"] = []
        return data

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get_processed_ids(self) -> set:
        return set(self._data["processed"].keys())

    def mark_processed(self, post_id: str, topic: str, article: str):
        self._data["processed"][post_id] = {
            "topic": topic,
            "article": article,
            "processed_at": datetime.now().isoformat(),
        }

    def get_post_assignment(self, post_id: str) -> tuple[Optional[str], Optional[str]]:
        entry = self._data["processed"].get(post_id)
        if entry:
            return entry["topic"], entry["article"]
        return None, None

    def get_topic_map(self) -> dict[str, list[str]]:
        result = {}
        for post_id, entry in self._data["processed"].items():
            topic = entry["topic"]
            article = entry["article"]
            if topic not in result:
                result[topic] = []
            if article not in result[topic]:
                result[topic].append(article)
        return result

    def add_failed_id(self, post_id: str):
        if post_id not in self._data["failed_ids"]:
            self._data["failed_ids"].append(post_id)

    def get_failed_ids(self) -> set:
        return set(self._data["failed_ids"])

    def add_pending_errata(self, post_id: str, topic: str, description: str):
        self._data["pending_errata"].append({
            "id": str(uuid.uuid4())[:8],
            "post_id": post_id,
            "topic": topic,
            "description": description,
            "created_at": datetime.now().isoformat(),
        })

    def get_pending_errata(self) -> list[dict]:
        return self._data["pending_errata"]

    def resolve_errata(self, errata_id: str, confirmed: bool):
        self._data["pending_errata"] = [
            e for e in self._data["pending_errata"] if e["id"] != errata_id
        ]
