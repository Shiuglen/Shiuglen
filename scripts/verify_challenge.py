#!/usr/bin/env python3
"""Deterministic oracle for the @Shiuglen Falsification Gauntlet.

Reads untrusted GitHub Issue metadata strictly from environment variables
(ISSUE_TITLE, ISSUE_AUTHOR, ISSUE_NUMBER). Evaluates the proposed diagnosis
against esme-platform's formal boundary & portable-memory contracts.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
LEDGER_PATH = ROOT_DIR / "data" / "gauntlet_ledger.json"
RESULT_PATH = pathlib.Path("/tmp/gauntlet_result.json")
COMMENT_PATH = pathlib.Path("/tmp/gauntlet_comment.md")

MAX_SOLVERS = 15


def sanitize_author(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9\-]", "", raw).strip()
    return cleaned[:39] or "anonymous"


def write_out(handled: bool, ledger_updated: bool, comment: str) -> None:
    RESULT_PATH.write_text(
        json.dumps(
            {"handled": handled, "ledger_updated": ledger_updated},
            indent=2,
        ),
        encoding="utf-8",
    )
    if comment:
        COMMENT_PATH.write_text(comment, encoding="utf-8")


def main() -> int:
    title = os.environ.get("ISSUE_TITLE", "").strip()
    author = sanitize_author(os.environ.get("ISSUE_AUTHOR", ""))
    issue_num_raw = os.environ.get("ISSUE_NUMBER", "0").strip()
    issue_num = int(issue_num_raw) if issue_num_raw.isdigit() else 0

    m = re.match(r"^verify\s*:\s*([A-Ca-c])\b", title, re.IGNORECASE)
    if not m:
        write_out(False, False, "")
        print("Issue title does not start with 'verify: A|B|C' — ignored cleanly.")
        return 0

    choice = m.group(1).upper()
    now_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    receipt = hashlib.sha256(
        f"ESME-BOUNDARY-01:{issue_num}:{author}:{choice}:{now_utc}".encode("utf-8")
    ).hexdigest()[:12]

    if choice == "B":
        verdict = "PASS"
        ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        solvers = list(ledger.get("verified_solvers") or [])
        solvers = [s for s in solvers if s.get("author") != author]
        solvers.append(
            {
                "author": author,
                "challenge": "ESME-BOUNDARY-01",
                "verdict": verdict,
                "receipt": receipt,
                "utc": now_utc,
                "issue": issue_num,
            }
        )
        ledger["verified_solvers"] = solvers[-MAX_SOLVERS:]
        LEDGER_PATH.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")

        comment = (
            f"### Verification Receipt — `PASS`\n\n"
            f"- **Challenge:** `ESME-BOUNDARY-01`\n"
            f"- **Engineer / Agent:** @{author}\n"
            f"- **Diagnosis:** `Option B` — **Exact match**\n"
            f"- **SHA-256 Receipt:** `{receipt}`\n"
            f"- **Timestamp:** `{now_utc}`\n\n"
            f"**Why Option B is the contract violation:**\n"
            f"1. `estandar/cerebro-frontera.spec.yaml` enforces a single-door boundary: the renderer process **must never** receive the loopback URL or bearer token of the Python brain (`daimon/server.py`).\n"
            f"2. `estandar/mind-format.spec.yaml` mandates `exclusion_must_include: [\"work/**\", \"company/**\", \".env*\", \"*.pem\", \"*.key\"]`; omitting `*.key` violates portable `.mind` export invariants.\n\n"
            f"Your verified diagnosis has been recorded in the [profile ledger](https://github.com/Shiuglen). Closing this issue."
        )
        write_out(True, True, comment)
        print(f"Verified PASS for @{author} (receipt={receipt})")
        return 0

    reason = (
        "Option A misses both hard contract failures: a renderer process may never receive the brain's loopback bearer token (`cerebro-frontera.spec.yaml`), and `*.key` cannot be omitted from `exclusion_must_include` (`mind-format.spec.yaml`)."
        if choice == "A"
        else "Option C is wrong: `schema_version: 1` is intentionally an integer in both `cerebro-frontera.spec.yaml` and `mind-format.spec.yaml`. The actual violations are exposing the loopback bearer token to the renderer and omitting `*.key` from mandatory exclusions."
    )
    comment = (
        f"### Verification Receipt — `FAIL`\n\n"
        f"- **Challenge:** `ESME-BOUNDARY-01`\n"
        f"- **Engineer / Agent:** @{author}\n"
        f"- **Diagnosis:** `Option {choice}` — **Rejected by oracle**\n"
        f"- **SHA-256 Receipt:** `{receipt}`\n\n"
        f"**Oracle note:** {reason}\n\n"
        f"Inspect the source contracts directly in [`Shiuglen/esme-platform/estandar`](https://github.com/Shiuglen/esme-platform/tree/main/estandar) and retry anytime. Closing this issue."
    )
    write_out(True, False, comment)
    print(f"Recorded FAIL for @{author} choice={choice}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
