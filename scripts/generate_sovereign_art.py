#!/usr/bin/env python3
"""Borderless Sovereign Vector & Living Mind Engine for @Shiuglen (v3).

Generates 4 seamless, borderless SVGs matching GitHub's native canvas
(#0d1117 dark / #ffffff light) with ZERO boxed cards:
  1. assets/mind-constellation-{dark,light}.svg - Interactive neural graph driven by data/mind_state.json
  2. assets/kernel-fetch-{dark,light}.svg       - Native-stealth neofetch terminal + 52-wk micro-equalizer

Also updates the marked <!-- MIND_LOG_START --> block inside README.md.
Pure Python 3 standard library. Never overwrites existing SVGs on API failure.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

USERNAME = "Shiuglen"
GRAPHQL_URL = "https://api.github.com/graphql"
REST_API = "https://api.github.com"
ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
STATE_PATH = ROOT_DIR / "data" / "mind_state.json"
README_PATH = ROOT_DIR / "README.md"

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(privacy: PUBLIC, first: 20, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
        defaultBranchRef {
          target {
            ... on Commit {
              history { totalCount }
            }
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

# Exact GitHub native page canvas colors — ZERO seams, ZERO borders
THEMES = {
    "dark": {
        "bg": "#0d1117",
        "ink": "#f0f6fc",
        "ink_dim": "#c9d1d9",
        "muted": "#7d8590",
        "faint": "#21262d",
        "accent": "#2dd4bf",
        "accent2": "#38bdf8",
        "hot": "#ccfbf1",
        "edge_core": "#1f4e56",
        "edge_visitor": "#1e4b75",
        "node_bg": "#0d1117",
        "bar_dim": "#161b22",
        "bar_mid": "#1a6d6c",
        "bar_hi": "#2dd4bf",
        "swatches": ["#0d1117", "#1f4e56", "#2dd4bf", "#38bdf8", "#f0f6fc"],
    },
    "light": {
        "bg": "#ffffff",
        "ink": "#0f172a",
        "ink_dim": "#334155",
        "muted": "#64748b",
        "faint": "#e2e8f0",
        "accent": "#0f766e",
        "accent2": "#0369a1",
        "hot": "#0284c7",
        "edge_core": "#99d6cd",
        "edge_visitor": "#7dd3fc",
        "node_bg": "#ffffff",
        "bar_dim": "#f1f5f9",
        "bar_mid": "#4e9a92",
        "bar_hi": "#0f766e",
        "swatches": ["#0f172a", "#0f766e", "#0369a1", "#64748b", "#e2e8f0"],
    },
}


def http_json(url: str, token: str, payload: bytes | None = None) -> dict | list:
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "Shiuglen-Living-Mind-Engine/3.0",
        "Accept": "application/vnd.github+json",
    }
    if payload is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST" if payload else "GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status} from {url}")
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error calling {url}: {exc}") from exc


def fetch_telemetry(token: str) -> dict:
    body = http_json(
        GRAPHQL_URL,
        token,
        json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
    )
    if not isinstance(body, dict) or body.get("errors"):
        raise RuntimeError(f"GraphQL errors: {body}")

    user = (body.get("data") or {}).get("user")
    if not user:
        raise RuntimeError("Missing data.user in GraphQL response")

    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks_raw = (calendar.get("weeks") or [])[-52:]
    weekly_totals = [
        sum(int(d.get("contributionCount", 0)) for d in (wk.get("contributionDays") or []))
        for wk in weeks_raw
    ]
    total_contribs = int(calendar.get("totalContributions", sum(weekly_totals)))
    peak_week = max(weekly_totals) if weekly_totals else 0

    repos = user["repositories"].get("nodes") or []
    esme_commits = 167
    ts_bytes = 2180267
    total_public_commits = 0
    for r in repos:
        hist = ((r.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}
        c = int(hist.get("totalCount", 0))
        total_public_commits += c
        if r.get("name") == "esme-platform":
            esme_commits = max(c, esme_commits)
            for edge in (r.get("languages") or {}).get("edges") or []:
                if (edge.get("node") or {}).get("name") == "TypeScript":
                    ts_bytes = int(edge.get("size", ts_bytes))

    spec_count = 24
    doc_count = 20
    try:
        items = http_json(f"{REST_API}/repos/{USERNAME}/esme-platform/contents/estandar", token)
        if isinstance(items, list) and items:
            n = sum(1 for i in items if str(i.get("name", "")).endswith(".spec.yaml"))
            spec_count = n or spec_count
    except RuntimeError:
        pass
    try:
        items = http_json(f"{REST_API}/repos/{USERNAME}/esme-platform/contents/docs", token)
        if isinstance(items, list) and items:
            doc_count = len(items)
    except RuntimeError:
        pass

    return {
        "weekly_totals": weekly_totals,
        "total_contribs": total_contribs,
        "peak_week": peak_week,
        "total_public_commits": max(total_public_commits, esme_commits),
        "esme_commits": esme_commits,
        "ts_mb": f"{ts_bytes / 1_000_000:.2f}",
        "spec_count": spec_count,
        "doc_count": doc_count,
        "public_repos": int(user["repositories"].get("totalCount", 4)),
        "synced_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def layout_nodes(
    core_nodes: list[dict], imprints: list[dict], topology: str
) -> tuple[list[tuple[float, float, dict]], list[tuple[float, float, dict]]]:
    cx, cy = 450.0, 162.0
    core_pos: list[tuple[float, float, dict]] = []
    imp_pos: list[tuple[float, float, dict]] = []

    n_core = max(len(core_nodes), 1)
    n_imp = len(imprints)

    if topology == "HELIX":
        # Double sinusoidal strand across x=78..822
        all_items = [("core", n) for n in core_nodes] + [("imp", im) for im in imprints]
        total = max(len(all_items), 1)
        for i, (kind, node) in enumerate(all_items):
            frac = i / max(total - 1, 1)
            x = 76.0 + frac * 748.0
            strand = 1 if i % 2 == 0 else -1
            y = cy + strand * (54.0 + 28.0 * math.sin(frac * math.pi * 2.5))
            if kind == "core":
                core_pos.append((x, y, node))
            else:
                imp_pos.append((x, y, node))

    elif topology == "LATTICE":
        # Clean symmetric crystalline rows around central core
        left_core = core_nodes[: n_core // 2]
        right_core = core_nodes[n_core // 2 :]
        for idx, node in enumerate(left_core):
            x = 120.0 + (idx % 2) * 140.0
            y = 92.0 + (idx // 2) * 136.0
            core_pos.append((x, y, node))
        for idx, node in enumerate(right_core):
            x = 640.0 + (idx % 2) * 140.0
            y = 92.0 + (idx // 2) * 136.0
            core_pos.append((x, y, node))
        for idx, imp in enumerate(imprints):
            side = -1 if idx % 2 == 0 else 1
            col = idx // 2
            x = cx + side * (165.0 + (col % 3) * 115.0)
            y = 66.0 if col % 2 == 0 else 258.0
            imp_pos.append((max(68.0, min(832.0, x)), y, imp))

    elif topology == "VORTEX":
        # Golden-angle Fibonacci spiral radiating outward from core
        golden_angle = 2.399963229728653
        all_items = [("core", n) for n in core_nodes] + [("imp", im) for im in imprints]
        for idx, (kind, node) in enumerate(all_items):
            r = 86.0 + idx * 14.5
            ang = idx * golden_angle - 0.6
            x = cx + math.cos(ang) * min(r * 1.48, 378.0)
            y = cy + math.sin(ang) * min(r * 0.56, 108.0)
            if kind == "core":
                core_pos.append((x, y, node))
            else:
                imp_pos.append((x, y, node))

    else:
        # ORBITAL (default): twin concentric elliptical orbits with clean label spacing
        for idx, node in enumerate(core_nodes):
            ang = (idx / n_core) * math.pi * 2.0 - math.pi / 2.0 + 0.22
            x = cx + math.cos(ang) * 218.0
            y = cy + math.sin(ang) * 82.0
            core_pos.append((x, y, node))
        for idx, imp in enumerate(imprints):
            ang = (idx / max(n_imp, 1)) * math.pi * 2.0 + 0.18
            x = cx + math.cos(ang) * 372.0
            y = cy + math.sin(ang) * 102.0
            imp_pos.append((x, y, imp))

    return core_pos, imp_pos


def build_constellation_svg(state: dict, mode: str) -> str:
    t = THEMES[mode]
    gen = int(state.get("generation", 1))
    topology = str(state.get("topology", "ORBITAL")).upper()
    core_nodes = list(state.get("core_nodes") or [])
    imprints = list(state.get("imprints") or [])

    cx, cy = 450.0, 162.0
    core_pos, imp_pos = layout_nodes(core_nodes, imprints, topology)

    # Subtle orbital guide rings (only in ORBITAL/VORTEX, ultra-faint, zero outer box)
    guides = ""
    if topology in ("ORBITAL", "VORTEX"):
        guides = (
            f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="218" ry="82" fill="none" stroke="{t["faint"]}" stroke-width="0.9" stroke-dasharray="3 5"/>'
            f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="372" ry="102" fill="none" stroke="{t["faint"]}" stroke-width="0.7" stroke-dasharray="2 6"/>'
        )

    edges_svg: list[str] = []
    pulses_svg: list[str] = []

    # Curved Bezier synaptic pathways from central nucleus to core nodes
    for idx, (x, y, _) in enumerate(core_pos):
        mx = (cx + x) * 0.5 + (y - cy) * 0.12
        my = (cy + y) * 0.5 - (x - cx) * 0.08
        path_d = f"M {cx:.1f} {cy:.1f} Q {mx:.1f} {my:.1f} {x:.1f} {y:.1f}"
        edges_svg.append(
            f'<path d="{path_d}" fill="none" stroke="{t["edge_core"]}" stroke-width="1.1" opacity="0.85"/>'
        )
        delay = (idx * 0.45) % 3.6
        pulses_svg.append(
            f'<path d="{path_d}" fill="none" stroke="{t["accent"]}" stroke-width="1.8" '
            f'class="syn-pulse" style="animation-delay:{delay:.2f}s"/>'
        )

    # Synaptic pathways to visitor-imprinted nodes (connecting from nearest core node + faint core tether)
    for idx, (x, y, _) in enumerate(imp_pos):
        nearest = min(core_pos, key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2) if core_pos else (cx, cy, {})
        nx, ny = nearest[0], nearest[1]
        mx = (nx + x) * 0.5
        my = (ny + y) * 0.5 - 14.0
        path_d = f"M {nx:.1f} {ny:.1f} Q {mx:.1f} {my:.1f} {x:.1f} {y:.1f}"
        edges_svg.append(
            f'<path d="{path_d}" fill="none" stroke="{t["edge_visitor"]}" stroke-width="1.2" opacity="0.9"/>'
        )
        delay = (idx * 0.55 + 0.3) % 3.6
        pulses_svg.append(
            f'<path d="{path_d}" fill="none" stroke="{t["accent2"]}" stroke-width="2" '
            f'class="syn-pulse" style="animation-delay:{delay:.2f}s"/>'
        )

    # Render core nodes
    nodes_svg: list[str] = []
    for x, y, node in core_pos:
        lbl = html.escape(str(node.get("label", "")))
        anchor = "middle"
        dx = 0.0
        dy = -12.0 if y < cy else 17.0
        nodes_svg.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{t["node_bg"]}" stroke="{t["accent"]}" stroke-width="1.6"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.8" fill="{t["accent"]}"/>'
            f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" class="mono" font-size="9.5" font-weight="600" letter-spacing="0.8" fill="{t["ink_dim"]}">{lbl}</text>'
        )

    # Render visitor-imprinted nodes (electric diamond markers + @author)
    for x, y, imp in imp_pos:
        concept = html.escape(str(imp.get("concept", "")))
        author = html.escape("@" + str(imp.get("author", "")))
        dy_top = -13.0 if y < cy else 16.0
        dy_sub = -24.0 if y < cy else 27.0
        nodes_svg.append(
            f'<polygon points="{x:.1f},{y-6:.1f} {x+6:.1f},{y:.1f} {x:.1f},{y+6:.1f} {x-6:.1f},{y:.1f}" '
            f'fill="{t["node_bg"]}" stroke="{t["accent2"]}" stroke-width="1.6"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="{t["accent2"]}"/>'
            f'<text x="{x:.1f}" y="{y + dy_top:.1f}" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" letter-spacing="0.8" fill="{t["accent2"]}">{concept}</text>'
            f'<text x="{x:.1f}" y="{y + dy_sub:.1f}" text-anchor="middle" class="mono" font-size="8.2" fill="{t["muted"]}">{author}</text>'
        )

    total_synapses = len(core_nodes) + len(imprints)
    empty_hint = (
        f'<text x="450" y="286" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="1.2" fill="{t["muted"]}">'
        f'OUTER ORBIT OPEN — CLICK "IMPRINT A SYNAPSE" BELOW TO ADD YOUR NODE LIVE VIA GITHUB ACTIONS</text>'
        if len(imprints) == 0
        else f'<text x="450" y="286" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="1.2" fill="{t["muted"]}">'
        f'LATEST IMPRINT: {html.escape(imprints[-1]["concept"])} BY @{html.escape(imprints[-1]["author"])} · SHA-256 {html.escape(imprints[-1]["hash"])}</text>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 295" width="900" height="295" role="img" aria-label="Living Mind Neural Constellation — Generation {gen}, Topology {topology}">
  <defs>
    <radialGradient id="nucGlow-{mode}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="{t['accent2']}" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="{t['bg']}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <style>
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    }}
    @keyframes corePing {{
      0% {{ r: 16px; opacity: 0.7; }}
      80% {{ r: 40px; opacity: 0; }}
      100% {{ r: 40px; opacity: 0; }}
    }}
    @keyframes synFlow {{
      0% {{ stroke-dashoffset: 180; opacity: 0; }}
      20% {{ opacity: 0.95; }}
      80% {{ opacity: 0.95; }}
      100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    .core-ring {{
      animation: corePing 3.2s cubic-bezier(0.2, 0.8, 0.2, 1) infinite;
    }}
    .syn-pulse {{
      stroke-dasharray: 14 166;
      animation: synFlow 3.6s linear infinite;
    }}
  </style>

  <!-- Seamless GitHub native background — ZERO borders, ZERO boxes -->
  <rect x="0" y="0" width="900" height="295" fill="{t['bg']}"/>

  <!-- Hairline Header Strip -->
  <circle cx="20" cy="18" r="3" fill="{t['accent']}"/>
  <text x="32" y="22" class="mono" font-size="10.5" font-weight="700" letter-spacing="1.6" fill="{t['ink']}">LIVING MIND CONSTELLATION</text>
  <text x="274" y="22" class="mono" font-size="10" letter-spacing="1.2" fill="{t['muted']}">·  GEN #{gen:03d}  ·  TOPOLOGY: {topology}</text>
  <text x="884" y="22" text-anchor="end" class="mono" font-size="10" letter-spacing="1.2" fill="{t['accent2']}">{total_synapses} SYNAPSES ({len(imprints)} VISITOR)</text>
  <line x1="16" y1="34" x2="884" y2="34" stroke="{t['faint']}" stroke-width="1"/>

  <!-- Subtle Guides & Synaptic Edges -->
  {guides}
  {"".join(edges_svg)}
  {"".join(pulses_svg)}

  <!-- Central Pulsing Nucleus -->
  <circle cx="{cx:.0f}" cy="{cy:.0f}" r="58" fill="url(#nucGlow-{mode})"/>
  <circle class="core-ring" cx="{cx:.0f}" cy="{cy:.0f}" r="18" fill="none" stroke="{t['accent']}" stroke-width="1.2"/>
  <circle cx="{cx:.0f}" cy="{cy:.0f}" r="18" fill="{t['bg']}" stroke="{t['accent']}" stroke-width="1.8"/>
  <circle cx="{cx:.0f}" cy="{cy:.0f}" r="5.5" fill="{t['accent']}"/>
  <text x="{cx:.0f}" y="{cy + 32:.0f}" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" letter-spacing="1.4" fill="{t['ink']}">ESME // GEN #{gen:03d}</text>

  <!-- Core & Visitor Nodes -->
  {"".join(nodes_svg)}

  <!-- Bottom Live Status Line -->
  {empty_hint}
</svg>
"""


def build_kernel_fetch_svg(data: dict, state: dict, mode: str) -> str:
    t = THEMES[mode]
    gen = int(state.get("generation", 1))
    topo = str(state.get("topology", "ORBITAL")).upper()
    imprints_cnt = len(state.get("imprints") or [])

    # Borderless native-stealth neofetch readout lines
    rows = [
        ("role", "AI Systems Engineer · Cognitive Systems Architect", t["ink"]),
        ("flagship", f"Esme (MIT open-core · {data['spec_count']} YAML specs · {data['doc_count']} docs)", t["accent"]),
        ("memory", "Local-first .mind+zip · 160–290 ms recall · zero cloud", t["ink_dim"]),
        ("proof", "Ed25519 signed store · Prueba 0 benchmark gate", t["ink_dim"]),
        ("codebase", f"{data['ts_mb']} MB TypeScript · {data['total_public_commits']}+ public commits", t["accent2"]),
        ("pulse 12m", f"{data['total_contribs']:,} signals · peak burst {data['peak_week']}/wk", t["ink_dim"]),
        ("mind state", f"GEN #{gen:03d} · topology {topo} · {imprints_cnt} visitor imprints", t["accent"]),
        ("web lab", "https://shiuglen.github.io  (WebGL2 + ECDSA P-256)", t["accent2"]),
        ("agents", "llms.txt · agent.json  (machine-readable endpoints)", t["muted"]),
    ]

    info_lines: list[str] = []
    start_y = 58
    for idx, (k, v, val_col) in enumerate(rows):
        y = start_y + idx * 17
        info_lines.append(
            f'<text x="252" y="{y}" class="mono" font-size="11.5" font-weight="700" fill="{t["accent"]}">{html.escape(k.ljust(11))}</text>'
            f'<text x="344" y="{y}" class="mono" font-size="11.5" fill="{t["muted"]}">::</text>'
            f'<text x="366" y="{y}" class="mono" font-size="11.5" fill="{val_col}">{html.escape(v)}</text>'
        )

    # 52-week borderless luminous micro-equalizer bars along bottom (y=214..242)
    weekly = data["weekly_totals"]
    max_w = max(max(weekly, default=1), 1)
    eq_bars: list[str] = []
    bar_x0 = 16.0
    bar_span = 868.0
    pitch = bar_span / max(len(weekly), 1)
    bar_w = max(4.0, pitch * 0.56)
    base_y = 240.0
    max_h = 26.0
    for i, val in enumerate(weekly):
        h = 2.5 if val == 0 else max(5.0, (val / max_w) * max_h)
        fill = t["bar_dim"] if val == 0 else (t["bar_hi"] if val >= max_w * 0.4 else t["bar_mid"])
        bx = bar_x0 + i * pitch
        eq_bars.append(
            f'<rect x="{bx:.1f}" y="{base_y - h:.1f}" width="{bar_w:.1f}" height="{h:.1f}" rx="1" fill="{fill}"/>'
        )

    # Geometric ASCII/vector emblem on left (x=16..226, ZERO outer card border)
    swatches = "".join(
        f'<rect x="{56 + i * 24}" y="182" width="18" height="7" rx="1" fill="{col}" stroke="{t["faint"]}" stroke-width="0.6"/>'
        for i, col in enumerate(t["swatches"])
    )

    synced_esc = html.escape(data["synced_utc"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 250" width="900" height="250" role="img" aria-label="Stealth Kernel Telemetry for @Shiuglen">
  <style>
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .cursor {{
      animation: blink 1.1s steps(1, end) infinite;
    }}
  </style>

  <!-- Seamless GitHub native background — ZERO borders -->
  <rect x="0" y="0" width="900" height="250" fill="{t['bg']}"/>

  <!-- Left: Minimalist Geometric Sovereign Emblem -->
  <g>
    <polygon points="116,28 182,94 116,160 50,94" fill="none" stroke="{t['accent']}" stroke-width="1.3"/>
    <polygon points="116,46 164,94 116,142 68,94" fill="none" stroke="{t['faint']}" stroke-width="1"/>
    <line x1="116" y1="18" x2="116" y2="34" stroke="{t['accent']}" stroke-width="1"/>
    <line x1="116" y1="154" x2="116" y2="170" stroke="{t['accent']}" stroke-width="1"/>
    <line x1="40" y1="94" x2="56" y2="94" stroke="{t['accent2']}" stroke-width="1"/>
    <line x1="176" y1="94" x2="192" y2="94" stroke="{t['accent2']}" stroke-width="1"/>
    <text x="116" y="92" text-anchor="middle" class="mono" font-size="17" font-weight="700" letter-spacing="2" fill="{t['ink']}">S//01</text>
    <text x="116" y="109" text-anchor="middle" class="mono" font-size="9" letter-spacing="1.6" fill="{t['accent']}">SHIUGLEN</text>
    {swatches}
  </g>

  <!-- Right: Native-Stealth Terminal Readout -->
  <g>
    <text x="252" y="28" class="mono" font-size="13" font-weight="700" fill="{t['ink']}">shiu</text>
    <text x="285" y="28" class="mono" font-size="13" fill="{t['muted']}">@</text>
    <text x="295" y="28" class="mono" font-size="13" font-weight="700" fill="{t['accent']}">sovereign-kernel</text>
    <rect x="430" y="17" width="7" height="13" fill="{t['accent']}" class="cursor"/>
    <text x="884" y="28" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1" fill="{t['muted']}">SYNCED {synced_esc}</text>
    <line x1="252" y1="38" x2="884" y2="38" stroke="{t['faint']}" stroke-width="1"/>
    {"".join(info_lines)}
  </g>

  <!-- Bottom: Borderless 52-Week Micro-Equalizer -->
  <g>
    {"".join(eq_bars)}
  </g>
</svg>
"""


def update_readme_mind_log(state: dict) -> None:
    if not README_PATH.exists():
        return
    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- MIND_LOG_START -->.*?<!-- MIND_LOG_END -->", re.DOTALL)
    if not pattern.search(content):
        return

    imprints = list(state.get("imprints") or [])
    if not imprints:
        block = (
            "<!-- MIND_LOG_START -->\n"
            "<sub>No external synapses imprinted yet — click **Imprint a Synapse** above to leave the first cryptographic node on this profile.</sub>\n"
            "<!-- MIND_LOG_END -->"
        )
    else:
        rows = [
            "| Gen | Synapse | Imprinted By | SHA-256 Receipt | Timestamp |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
        for imp in reversed(imprints[-6:]):
            g = int(imp.get("generation", 1))
            c = imp.get("concept", "")
            a = imp.get("author", "")
            h = imp.get("hash", "")
            u = imp.get("utc", "")
            rows.append(f"| `#{g:03d}` | **`{c}`** | [@{a}](https://github.com/{a}) | `{h}` | `{u}` |")
        block = "<!-- MIND_LOG_START -->\n" + "\n".join(rows) + "\n<!-- MIND_LOG_END -->"

    updated = pattern.sub(block, content, count=1)
    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")
        print("Updated README.md live synaptic log")


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("ERROR: GH_TOKEN or GITHUB_TOKEN is required.", file=sys.stderr)
        return 1

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    data = fetch_telemetry(token)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for mode in ("dark", "light"):
        for prefix, svg in (
            ("mind-constellation", build_constellation_svg(state, mode)),
            ("kernel-fetch", build_kernel_fetch_svg(data, state, mode)),
        ):
            out = ASSETS_DIR / f"{prefix}-{mode}.svg"
            tmp = ASSETS_DIR / f".{prefix}-{mode}.svg.tmp"
            tmp.write_text(svg, encoding="utf-8")
            tmp.replace(out)
            print(f"Wrote {out}")

    update_readme_mind_log(state)
    print(
        f"Living Mind synced: GEN #{state.get('generation', 1):03d} ({state.get('topology')}), "
        f"{len(state.get('imprints') or [])} visitor imprints, {data['total_contribs']} contribs."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
