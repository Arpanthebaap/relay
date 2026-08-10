"""Persists the conversation_id <-> conversation_id mapping between the two
sides of a bridge, so a relayed thread survives a process restart instead of
re-cold-starting (and re-introducing itself) every time.
"""

from __future__ import annotations

import json
import os
import threading


class ThreadStore:
    def __init__(self, path: str = "relay_threads.json"):
        self._path = path
        self._lock = threading.Lock()
        self._map: dict[str, str] = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self._map = json.load(f)

    def get(self, conversation_id: str) -> str | None:
        return self._map.get(conversation_id)

    def link(self, conversation_id_a: str, conversation_id_b: str) -> None:
        with self._lock:
            self._map[conversation_id_a] = conversation_id_b
            self._map[conversation_id_b] = conversation_id_a
            self._flush()

    def _flush(self) -> None:
        tmp = f"{self._path}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._map, f, indent=2)
        os.replace(tmp, self._path)
