#!/usr/bin/env python3
"""Safe Issue-driven mutation handler for the Living Mind constellation.

Reads untrusted GitHub Issue metadata strictly from environment variables
(ISSUE_TITLE, ISSUE_AUTHOR, ISSUE_NUMBER), sanitizes all inputs, updates
data/mind_state.json, and writes structured output to /tmp/mind_result.json
and /tmp/mind_comment.md. Never executes shell commands.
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
STATE_PATH = ROOT_DIR / "data" / "mind_state.json"
RESULT_PATH = pathlib.Path("/tmp/mind_result.json")
COMMENT_PATH = pathlib.Path("/tmp/mind_comment.md")

TOPOLOGIES = ["ORBITAL", "HELIX", "LATTICE", "VORTEX"]
MAX_IMPRINTS = 12


def sanitize_concept(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9 ._\-/+]", "", raw)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:22].upper()


def sanitize_author(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9\-]", "", raw).strip()
    return cleaned[:39] or "anonymous"


def write_output(handled: bool, comment: str = "") -> None:
    RESULT_PATH.write_text(
        json.dumps({"handled": handled, "comment": comment}, indent=2),
        encoding="utf-8",
    )
    if comment:
        COMMENT_PATH.write_text(comment, encoding="utf-8")


def main() -> int:
    title = os.environ.get("ISSUE_TITLE", "").strip()
    author = sanitize_author(os.environ.get("ISSUE_AUTHOR", ""))
    issue_num_raw = os.environ.get("ISSUE_NUMBER", "0").strip()
    issue_num = int(issue_num_raw) if issue_num_raw.isdigit() else 0

    if not STATE_PATH.exists():
        print(f"ERROR: missing {STATE_PATH}", file=sys.stderr)
        return 1

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    now_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lower = title.lower()

    if lower.startswith("imprint:"):
        concept = sanitize_concept(title[len("imprint:") :])
        if not concept or concept in ("YOUR-CONCEPT", "CONCEPT"):
            comment = (
                f"Hey @{author} — replace `YOUR-CONCEPT` in the issue title with 1–3 real words "
                f"(e.g. `imprint: LOCAL-AGI`) and reopen/open a new issue to imprint your synapse."
            )
            write_output(False, comment)
            print("Skipped placeholder or empty imprint.")
            return 0

        gen = int(state.get("generation", 1)) + 1
        digest = hashlib.sha256(f"{gen}:{author}:{concept}:{now_utc}".encode("utf-8")).hexdigest()[:12]

        imprints: list[dict] = list(state.get("imprints") or [])
        # Deduplicate exact same author+concept if repeated
        imprints = [
            imp for imp in imprints
            if not (imp.get("author") == author and imp.get("concept") == concept)
        ]
        imprints.append(
            {
                "concept": concept,
                "author": author,
                "hash": digest,
                "utc": now_utc,
                "issue": issue_num,
                "generation": gen,
            }
        )
        state["imprints"] = imprints[-MAX_IMPRINTS:]
        state["generation"] = gen
        STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

        comment = (
            f"### ◈ Synapse Imprinted — `GEN #{gen:03d}`\n\n"
            f"- **Concept:** `{concept}`\n"
            f"- **Imprinted by:** @{author}\n"
            f"- **Topology:** `{state['topology']}`\n"
            f"- **SHA-256 Receipt:** `{digest}`\n"
            f"- **Timestamp:** `{now_utc}`\n\n"
            f"The neural constellation on [github.com/Shiuglen](https://github.com/Shiuglen) has been regenerated and committed automatically. Closing this issue."
        )
        write_output(True, comment)
        print(f"Imprinted {concept} by @{author} (GEN #{gen:03d}, hash={digest})")
        return 0

    if lower.startswith("mutate:"):
        requested = sanitize_concept(title[len("mutate:") :])
        current = str(state.get("topology", "ORBITAL")).upper()
        if requested in TOPOLOGIES and requested != current:
            next_topo = requested
        else:
            idx = TOPOLOGIES.index(current) if current in TOPOLOGIES else 0
            next_topo = TOPOLOGIES[(idx + 1) % len(TOPOLOGIES)]

        gen = int(state.get("generation", 1)) + 1
        digest = hashlib.sha256(f"{gen}:{author}:MUTATE:{next_topo}:{now_utc}".encode("utf-8")).hexdigest()[:12]

        state["topology"] = next_topo
        state["generation"] = gen
        STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

        comment = (
            f"### ⚡ Topology Mutated — `GEN #{gen:03d}`\n\n"
            f"- **Previous:** `{current}` → **Active:** `{next_topo}`\n"
            f"- **Triggered by:** @{author}\n"
            f"- **SHA-256 Receipt:** `{digest}`\n"
            f"- **Timestamp:** `{now_utc}`\n\n"
            f"The neural constellation on [github.com/Shiuglen](https://github.com/Shiuglen) has re-crystallized in `{next_topo}` topology. Closing this issue."
        )
        write_output(True, comment)
        print(f"Mutated topology {current} -> {next_topo} (GEN #{gen:03d})")
        return 0

    write_output(False, "")
    print("Issue title did not match imprint:/mutate: — ignored safely.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
