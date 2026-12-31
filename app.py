"""
Persistent Agent Memory with Evidence Verification
===================================================

A small, runnable Agentic AI demo built around three ideas that
dominated agent engineering at the end of 2026:

1. Persistent agents  - an agent that keeps goals over time, wakes up
   on a schedule, and only speaks when something is worth saying
   (an "attention budget": at most one unsolicited update per day).
2. Memory with evidence - every remembered fact carries its source,
   so the agent can show *why* it believes something, and facts can
   be selectively forgotten on request.
3. "Done" is not evidence - a task is only marked complete when the
   agent can point to concrete evidence that matches the success
   criteria, not just because a model said it finished.

No API key is needed: the demo is deterministic and uses only the
Python standard library, so anyone can run it and read every step.

Run:  python app.py
Test: python -m pytest tests/ -q   (or: python -m unittest discover tests)
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field, asdict
from typing import Optional


# ---------------------------------------------------------------------------
# 1) Memory with evidence + selective forgetting
# ---------------------------------------------------------------------------

@dataclass
class Memory:
    """One remembered fact, always tied to the evidence it came from."""
    text: str
    source: str                      # e.g. "email from HR", "user message"
    tags: list = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    id: int = 0


class MemoryStore:
    """Keyword-searchable memory where nothing is stored without a source."""

    def __init__(self) -> None:
        self._items: list[Memory] = []
        self._next_id = 1

    def remember(self, text: str, source: str, tags: Optional[list] = None) -> Memory:
        if not source.strip():
            raise ValueError("Refusing to remember a fact without a source/evidence.")
        item = Memory(text=text.strip(), source=source.strip(),
                      tags=[t.lower() for t in (tags or [])], id=self._next_id)
        self._next_id += 1
        self._items.append(item)
        return item

    def recall(self, query: str) -> list[Memory]:
        """Return memories whose text or tags share a word with the query."""
        words = {w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2}
        hits = []
        for item in self._items:
            haystack = set(re.findall(r"[a-z0-9]+", item.text.lower())) | set(item.tags)
            if words & haystack:
                hits.append(item)
        return hits

    def forget(self, tag: Optional[str] = None, memory_id: Optional[int] = None) -> int:
        """Selective forgetting: delete by tag or by id. Returns count removed."""
        before = len(self._items)
        if memory_id is not None:
            self._items = [m for m in self._items if m.id != memory_id]
        elif tag is not None:
            self._items = [m for m in self._items if tag.lower() not in m.tags]
        else:
            raise ValueError("forget() needs a tag or a memory_id.")
        return before - len(self._items)

    def all(self) -> list[Memory]:
        return list(self._items)


# ---------------------------------------------------------------------------
# 2) "Done" is not evidence - completion verification
# ---------------------------------------------------------------------------

@dataclass
class Verification:
    verified: bool
    reasons: list


def verify_completion(criteria: list, evidence: dict) -> Verification:
    """
    A task counts as done only if every success criterion has matching
    evidence. `criteria` is a list of required evidence keys, e.g.
    ["repo_url", "files_uploaded"]; `evidence` maps key -> proof value.
    Empty / missing proof means NOT done, however confident the claim.
    """
    reasons = []
    for key in criteria:
        value = evidence.get(key)
        if value is None or (isinstance(value, str) and not value.strip()) or value is False:
            reasons.append(f"missing evidence for: {key}")
        else:
            reasons.append(f"evidence ok: {key} = {value!r}")
    verified = all(not r.startswith("missing") for r in reasons)
    return Verification(verified=verified, reasons=reasons)


# ---------------------------------------------------------------------------
# 3) Persistent agent: scheduled wake-ups + an attention budget
# ---------------------------------------------------------------------------

@dataclass
class Goal:
    title: str
    priority: int = 1                # higher = more important
    done: bool = False
    last_notified_at: Optional[float] = None


class PersistentAgent:
    """
    Keeps goals across wake-ups. On each wake-up it checks memory for
    relevant updates and decides whether anything is worth saying,
    respecting an attention budget of one unsolicited update per day
    per goal (so it never spams the user).
    """

    ATTENTION_BUDGET_SECONDS = 24 * 60 * 60

    def __init__(self, memory: MemoryStore) -> None:
        self.memory = memory
        self.goals: list[Goal] = []

    def add_goal(self, title: str, priority: int = 1) -> Goal:
        goal = Goal(title=title, priority=priority)
        self.goals.append(goal)
        return goal

    def wake_up(self, now: Optional[float] = None) -> list[str]:
        """One scheduled check. Returns the updates worth sending (maybe none)."""
        now = time.time() if now is None else now
        updates = []
        for goal in sorted(self.goals, key=lambda g: -g.priority):
            if goal.done:
                continue
            relevant = self.memory.recall(goal.title)
            if not relevant:
                continue
            if (goal.last_notified_at is not None
                    and now - goal.last_notified_at < self.ATTENTION_BUDGET_SECONDS):
                continue  # attention budget: already spoke about this today
            newest = relevant[-1]
            updates.append(
                f"[{goal.title}] {newest.text} (source: {newest.source})"
            )
            goal.last_notified_at = now
        return updates

    def complete_goal(self, title: str, criteria: list, evidence: dict) -> Verification:
        """Mark a goal done ONLY if the evidence verifies."""
        result = verify_completion(criteria, evidence)
        if result.verified:
            for goal in self.goals:
                if goal.title == title:
                    goal.done = True
        return result


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

def demo() -> dict:
    memory = MemoryStore()
    agent = PersistentAgent(memory)
    agent.add_goal("junior agentic ai job applications", priority=2)
    agent.add_goal("github portfolio project", priority=1)

    memory.remember("A remote Agentic AI role opened for Egypt-based applicants",
                    source="job board alert, 2026-12-31",
                    tags=["job", "agentic", "applications"])
    memory.remember("Daily GitHub project uploaded and verified public",
                    source="repo page check, 2026-12-31",
                    tags=["github", "portfolio", "project"])

    first_wake = agent.wake_up(now=1_800_000_000)
    second_wake_same_day = agent.wake_up(now=1_800_000_000 + 3600)

    weak_claim = agent.complete_goal(
        "github portfolio project",
        criteria=["repo_url", "files_uploaded"],
        evidence={"repo_url": "", "files_uploaded": True},
    )
    strong_claim = agent.complete_goal(
        "github portfolio project",
        criteria=["repo_url", "files_uploaded"],
        evidence={
            "repo_url": "https://github.com/mahmoudmerhan41-lang/persistent-agent-memory",
            "files_uploaded": True,
        },
    )

    removed = memory.forget(tag="job")

    return {
        "first_wake_updates": first_wake,
        "second_wake_same_day_updates": second_wake_same_day,
        "weak_claim_verified": weak_claim.verified,
        "weak_claim_reasons": weak_claim.reasons,
        "strong_claim_verified": strong_claim.verified,
        "memories_forgotten_by_tag_job": removed,
        "remaining_memories": [asdict(m) for m in memory.all()],
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2, ensure_ascii=False))
