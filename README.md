# Persistent Agent Memory — with Evidence Verification

An Agentic AI project built around three ideas that shaped agent
engineering at the end of 2026: **persistent agents**, **memory with
evidence**, and **"done" is not evidence**.

Most demo agents forget everything between runs, remember facts with
no source, and mark tasks complete because a model said so. This
project does the opposite, in code you can run and read end to end —
plus an importable **n8n workflow** version of the same logic.

## What it does

1. **Memory with evidence** — every remembered fact must carry its
   source (e.g. *"job board alert, 2026-12-31"*). Facts without a
   source are refused. Memories can be recalled by keyword and
   **selectively forgotten** by tag or id.
2. **Persistent agent + attention budget** — the agent keeps goals
   across scheduled wake-ups, checks memory for relevant updates,
   and sends at most **one unsolicited update per goal per day**, so
   it never spams the user.
3. **Completion verification** — a goal is marked done only when
   every success criterion has concrete, non-empty evidence
   (e.g. a real repo URL + `files_uploaded: true`). A confident
   claim with missing proof stays **not done**.

## How it works (walkthrough)

```
remember(fact + source) ──► MemoryStore ──► recall(query) / forget(tag)
                                │
schedule wake-up ──► PersistentAgent.wake_up()
                                │  relevant update? within attention budget?
                                ▼
                         update with its source
complete_goal(criteria, evidence) ──► verify_completion()
                                │  all evidence present?
                                ├── yes ──► goal done
                                └── no  ──► goal stays open + reasons
```

- **Input:** facts with sources, goals with priorities, and
  completion claims with evidence.
- **Steps:** store → recall → decide whether to speak → verify
  before marking done.
- **Output:** sourced updates, and a verified / not-verified verdict
  with a reason for every criterion.

## Run it

No API key and no dependencies — Python 3.10+ standard library only.

```bash
python app.py                      # deterministic demo, prints JSON
python -m unittest discover tests  # 9 tests
```

Example output (trimmed):

```json
{
  "first_wake_updates": [
    "[junior agentic ai job applications] A remote Agentic AI role opened... (source: job board alert, 2026-12-31)"
  ],
  "second_wake_same_day_updates": [],
  "weak_claim_verified": false,
  "strong_claim_verified": true
}
```

The empty second wake-up is the attention budget working: the agent
already spoke today, so it stays quiet.

## n8n version

`workflow.json` is the same idea as an n8n automation you can import
(n8n → Workflows → Import from File):

**Schedule Trigger (agent wake-up, every 6 hours) → Code node
(recall memory + verify evidence) → IF (evidence verified?) →
Mark Done + Prepare Update / Keep Open + Report Missing Evidence**

Swap the sample memory/evidence in the Code node for your real data
source (a sheet, a database, an API) and connect the last nodes to
your notification channel.

## Files

| File | What it is |
|---|---|
| `app.py` | Memory store, verifier, persistent agent, demo |
| `tests/test_agent.py` | 9 unit tests covering all three ideas |
| `workflow.json` | Importable n8n workflow of the same logic |
| `requirements.txt` | Empty on purpose — standard library only |

## Why this design

- **Trust:** sourced memory means every claim can be audited.
- **Safety:** verification stops "the agent said it's done" failures.
- **Respect:** the attention budget keeps a persistent agent helpful
  instead of noisy.
- **Privacy:** selective forgetting lets users delete what the agent
  knows about a topic, on request.

Built by **Merhan Mahmoud** — Agentic AI Engineer.
