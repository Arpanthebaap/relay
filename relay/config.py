"""Loads pairs.yaml: who is being bridged to whom, on which channels."""

from __future__ import annotations

import os
from dataclasses import dataclass

import yaml


@dataclass(frozen=True)
class Endpoint:
    channel: str
    recipient: str
    identity: str | None
    language: str
    style: str


@dataclass(frozen=True)
class Pair:
    name: str
    translate: bool
    a: Endpoint
    b: Endpoint

    def other(self, endpoint: Endpoint) -> Endpoint:
        return self.b if endpoint is self.a else self.a


def _parse_endpoint(raw: dict) -> Endpoint:
    return Endpoint(
        channel=raw["channel"],
        recipient=str(raw["recipient"]),
        identity=str(raw["identity"]) if raw.get("identity") is not None else None,
        language=raw.get("language", "en"),
        style=raw.get("style", "neutral"),
    )


def load_pairs(path: str) -> list[Pair]:
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    pairs = []
    for entry in raw.get("pairs", []):
        endpoints = entry["endpoints"]
        pairs.append(
            Pair(
                name=entry.get("name", f"{endpoints['a']['channel']}-{endpoints['b']['channel']}"),
                translate=bool(entry.get("translate", True)),
                a=_parse_endpoint(endpoints["a"]),
                b=_parse_endpoint(endpoints["b"]),
            )
        )
    if not pairs:
        raise ValueError(f"No bridge pairs found in {path}")
    return pairs


def channels_in_use(pairs: list[Pair]) -> set[str]:
    channels = set()
    for pair in pairs:
        channels.add(pair.a.channel)
        channels.add(pair.b.channel)
    return channels


def default_pairs_path() -> str:
    return os.environ.get("RELAY_PAIRS_FILE", "pairs.yaml")
