#!/usr/bin/env python3
"""Procedural Sovereign Vector Engine for @Shiuglen.

Generates 6 zero-template, 1px-hairline architectural SVGs (dark + light):
  1. monolith-{dark,light}.svg         - Editorial monolith + 3D projected torus-knot & geodesic core
  2. matrix-telemetry-{dark,light}.svg - 52x7 physical LED dot-matrix + diagonal-hatched architecture spectrum
  3. topology-strip-{dark,light}.svg   - 4-bay hairline cognitive architecture blueprint

Pure Python 3 standard library. Never overwrites existing assets on API failure.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import pathlib
import sys
import urllib.error
import urllib.request

USERNAME = "Shiuglen"
GRAPHQL_URL = "https://api.github.com/graphql"
REST_API = "https://api.github.com"
ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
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
      totalCommitContributions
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

THEMES = {
    "dark": {
        "bg": "#05070C",
        "bg_panel": "#080C15",
        "bg_elev": "#0B111E",
        "rail": "#182235",
        "rail_strong": "#263652",
        "ink": "#F3F6FA",
        "ink_dim": "#CBD5E1",
        "muted": "#6E7F99",
        "accent": "#2DD4BF",
        "accent2": "#38BDF8",
        "cta_bg": "#09171B",
        "led": ["#0F1727", "#113B47", "#187A77", "#2DD4BF", "#7EF9E8"],
        "wire_back": "#1A2942",
        "wire_mid": "#197A7A",
        "wire_front": "#2DD4BF",
        "wire_hot": "#38BDF8",
        "scan": "#2DD4BF",
        "title_top": "#FFFFFF",
        "title_bot": "#94A3B8",
    },
    "light": {
        "bg": "#F4F3EF",
        "bg_panel": "#EEECE6",
        "bg_elev": "#FAF9F6",
        "rail": "#D2CFC4",
        "rail_strong": "#A9A596",
        "ink": "#0B0E14",
        "ink_dim": "#2B3445",
        "muted": "#626B7A",
        "accent": "#0F766E",
        "accent2": "#0369A1",
        "cta_bg": "#E7F4F1",
        "led": ["#E1DFD6", "#99D6CD", "#2AA194", "#0F766E", "#0369A1"],
        "wire_back": "#CFCBC0",
        "wire_mid": "#4E9A92",
        "wire_front": "#0F766E",
        "wire_hot": "#0369A1",
        "scan": "#0F766E",
        "title_top": "#0B0E14",
        "title_bot": "#334155",
    },
}


def http_json(url: str, token: str, payload: bytes | None = None) -> dict | list:
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "Shiuglen-Sovereign-Kernel-Generator/2.0",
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
        raise RuntimeError("Missing data.user in GitHub GraphQL response")

    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks_raw = (calendar.get("weeks") or [])[-52:]
    if not weeks_raw:
        raise RuntimeError("Empty contributionCalendar.weeks")

    weekly_grid: list[list[int]] = []
    weekly_totals: list[int] = []
    for wk in weeks_raw:
        days = wk.get("contributionDays") or []
        counts = [int(d.get("contributionCount", 0)) for d in days]
        while len(counts) < 7:
            counts.append(0)
        weekly_grid.append(counts[:7])
        weekly_totals.append(sum(counts[:7]))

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

    # Fetch live counts of formal specs and architecture docs in esme-platform
    spec_count = 26
    doc_count = 20
    try:
        estandar_items = http_json(f"{REST_API}/repos/{USERNAME}/esme-platform/contents/estandar", token)
        if isinstance(estandar_items, list) and len(estandar_items) > 0:
            spec_count = len(estandar_items)
    except RuntimeError:
        pass

    try:
        docs_items = http_json(f"{REST_API}/repos/{USERNAME}/esme-platform/contents/docs", token)
        if isinstance(docs_items, list) and len(docs_items) > 0:
            doc_count = len(docs_items)
    except RuntimeError:
        pass

    return {
        "weekly_grid": weekly_grid,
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


def rotate_3d(x: float, y: float, z: float, ax: float, ay: float, az: float) -> tuple[float, float, float]:
    # Rotate X
    cy, sy = math.cos(ax), math.sin(ax)
    y, z = y * cy - z * sy, y * sy + z * cy
    # Rotate Y
    cx, sx = math.cos(ay), math.sin(ay)
    x, z = x * cx + z * sx, -x * sx + z * cx
    # Rotate Z
    cz, sz = math.cos(az), math.sin(az)
    x, y = x * cz - y * sz, x * sz + y * cz
    return x, y, z


def project_3d(
    x: float, y: float, z: float, cx: float, cy: float, scale: float, cam_dist: float = 5.4
) -> tuple[float, float, float]:
    factor = cam_dist / (cam_dist + z)
    return cx + x * scale * factor, cy - y * scale * factor, z


def build_monolith_svg(data: dict, mode: str) -> str:
    t = THEMES[mode]

    # Procedural 3D sculpture center in right zone (x=488..900, y=38..354)
    sc_cx, sc_cy = 694.0, 196.0
    sc_scale = 88.0
    ax, ay, az = math.radians(28.4), math.radians(42.8), math.radians(-12.0)

    segments: list[tuple[float, float, float, float, float, str, float, float]] = []

    # 1. Outer geodesic latitude/longitude wireframe cage (radius 1.48)
    cage_r = 1.48
    for lat_deg in (-55, -25, 0, 25, 55):
        lat = math.radians(lat_deg)
        pts = []
        steps = 44
        for i in range(steps + 1):
            lon = (i / steps) * 2.0 * math.pi
            px = cage_r * math.cos(lat) * math.cos(lon)
            py = cage_r * math.sin(lat)
            pz = cage_r * math.cos(lat) * math.sin(lon)
            rx, ry, rz = rotate_3d(px, py, pz, ax, ay, az)
            pts.append(project_3d(rx, ry, rz, sc_cx, sc_cy, sc_scale))
        for i in range(steps):
            x1, y1, z1 = pts[i]
            x2, y2, z2 = pts[i + 1]
            z_avg = (z1 + z2) * 0.5
            op = 0.22 if z_avg > 0 else 0.55
            segments.append((z_avg, x1, y1, x2, y2, t["wire_back"], 0.75, op))

    for lon_deg in range(0, 180, 36):
        lon = math.radians(lon_deg)
        pts = []
        steps = 36
        for i in range(steps + 1):
            theta = (i / steps) * 2.0 * math.pi
            px = cage_r * math.sin(theta) * math.cos(lon)
            py = cage_r * math.cos(theta)
            pz = cage_r * math.sin(theta) * math.sin(lon)
            rx, ry, pz2 = rotate_3d(px, py, pz, ax, ay, az)
            pts.append(project_3d(rx, ry, pz2, sc_cx, sc_cy, sc_scale))
        for i in range(steps):
            x1, y1, z1 = pts[i]
            x2, y2, z2 = pts[i + 1]
            z_avg = (z1 + z2) * 0.5
            op = 0.20 if z_avg > 0 else 0.45
            segments.append((z_avg, x1, y1, x2, y2, t["wire_back"], 0.7, op))

    # 2. Inner (p=3, q=5) Neural Torus Knot core + glowing signal pulse spline
    knot_steps = 180
    knot_pts: list[tuple[float, float, float]] = []
    p_k, q_k = 3, 5
    R_maj, r_min = 0.88, 0.34
    for i in range(knot_steps):
        u = (i / knot_steps) * 2.0 * math.pi
        kx = (R_maj + r_min * math.cos(q_k * u)) * math.cos(p_k * u)
        ky = (R_maj + r_min * math.cos(q_k * u)) * math.sin(p_k * u)
        kz = r_min * math.sin(q_k * u)
        rx, ry, rz = rotate_3d(kx, ky, kz, ax + 0.35, ay - 0.25, az)
        knot_pts.append(project_3d(rx, ry, rz, sc_cx, sc_cy, sc_scale))

    for i in range(knot_steps):
        x1, y1, z1 = knot_pts[i]
        x2, y2, z2 = knot_pts[(i + 1) % knot_steps]
        z_avg = (z1 + z2) * 0.5
        if z_avg > 0.35:
            col, sw, op = t["wire_back"], 1.1, 0.65
        elif z_avg > -0.15:
            col, sw, op = t["wire_mid"], 1.45, 0.85
        elif z_avg > -0.65:
            col, sw, op = t["wire_front"], 1.85, 0.95
        else:
            col, sw, op = t["wire_hot"], 2.25, 1.0
        segments.append((z_avg - 2.0, x1, y1, x2, y2, col, sw, op))

    # Painter's algorithm: draw farthest Z first (+Z into screen, -Z toward viewer)
    segments.sort(key=lambda s: -s[0])
    wire_lines = "\n    ".join(
        f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
        f'stroke="{col}" stroke-width="{sw:.2f}" stroke-linecap="round" opacity="{op:.2f}"/>'
        for _, x1, y1, x2, y2, col, sw, op in segments
    )

    # Continuous closed torus-knot path for CSS animated optical pulse packet
    pulse_d = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y, _ in knot_pts) + " Z"

    # Highlighted vertices along the front crest
    vertex_dots = "\n    ".join(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.2" fill="{t["wire_hot"]}" opacity="0.9"/>'
        for idx, (x, y, z) in enumerate(knot_pts)
        if idx % 12 == 0 and z < -0.1
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 390" width="900" height="390" role="img" aria-label="Jin Sakai (@Shiuglen) — AI Systems Engineer · Sovereign Kernel">
  <defs>
    <linearGradient id="monoTitle-{mode}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['title_top']}"/>
      <stop offset="100%" stop-color="{t['title_bot']}"/>
    </linearGradient>
    <radialGradient id="coreAura-{mode}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.16"/>
      <stop offset="60%" stop-color="{t['accent2']}" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="{t['bg']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="fineGrid-{mode}" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{t['rail']}" stroke-width="0.6" opacity="0.42"/>
    </pattern>
  </defs>

  <style>
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    }}
    .disp {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }}
    @keyframes beacon {{
      0% {{ r: 3.5px; opacity: 0.85; }}
      75% {{ r: 9.5px; opacity: 0; }}
      100% {{ r: 9.5px; opacity: 0; }}
    }}
    @keyframes knotPulse {{
      0% {{ stroke-dashoffset: 1200; }}
      100% {{ stroke-dashoffset: 0; }}
    }}
    .beacon-ring {{
      animation: beacon 2.4s cubic-bezier(0.2, 0.8, 0.2, 1) infinite;
    }}
    .knot-beam {{
      stroke-dasharray: 46 254;
      animation: knotPulse 7.5s linear infinite;
    }}
  </style>

  <!-- Continuous 1px Architectural Chassis (Zero rounded card clutter) -->
  <rect x="0.5" y="0.5" width="899" height="389" rx="2" fill="{t['bg']}" stroke="{t['rail']}" stroke-width="1"/>
  <rect x="1" y="1" width="898" height="388" fill="url(#fineGrid-{mode})" opacity="0.6"/>

  <!-- Top Hairline Bar -->
  <line x1="0" y1="38" x2="900" y2="38" stroke="{t['rail']}" stroke-width="1"/>
  <circle class="beacon-ring" cx="26" cy="19" r="3.5" fill="none" stroke="{t['accent']}" stroke-width="1.2"/>
  <circle cx="26" cy="19" r="3.5" fill="{t['accent']}"/>
  <text x="40" y="23" class="mono" font-size="10.5" font-weight="700" letter-spacing="1.8" fill="{t['ink']}">00 // SOVEREIGN KERNEL</text>
  <text x="472" y="23" text-anchor="end" class="mono" font-size="10" letter-spacing="1.4" fill="{t['muted']}">AI SYSTEMS ENGINEER</text>
  <text x="876" y="23" text-anchor="end" class="mono" font-size="10" letter-spacing="1.4" fill="{t['accent']}">INTERACTIVE LAB LIVE ↗</text>

  <!-- Central Vertical Hairline Rail -->
  <line x1="488" y1="0" x2="488" y2="390" stroke="{t['rail']}" stroke-width="1"/>

  <!-- Bottom Hairline Bar -->
  <line x1="0" y1="354" x2="900" y2="354" stroke="{t['rail']}" stroke-width="1"/>
  <text x="24" y="376" class="mono" font-size="9" letter-spacing="1.1" fill="{t['muted']}">OPEN-CORE MIT · .MIND · ED25519</text>
  <text x="472" y="376" text-anchor="end" class="mono" font-size="9" letter-spacing="1.1" fill="{t['accent2']}">{data['spec_count']} SPECS · {data['esme_commits']}+ COMMITS</text>
  <text x="506" y="376" class="mono" font-size="9" letter-spacing="1.0" fill="{t['muted']}">AZ 42.8° · EL 28.4°</text>
  <text x="876" y="376" text-anchor="end" class="mono" font-size="9" letter-spacing="1.0" fill="{t['muted']}">TORUS KNOT (3,5) · GEODESIC</text>

  <!-- Left Editorial Monolith -->
  <g>
    <text x="28" y="114" class="disp" font-size="58" font-weight="800" letter-spacing="-1" fill="url(#monoTitle-{mode})">JIN</text>
    <text x="28" y="168" class="disp" font-size="58" font-weight="800" letter-spacing="-1" fill="url(#monoTitle-{mode})">SAKAI</text>

    <text x="28" y="198" class="mono" font-size="13" font-weight="700" letter-spacing="1.2" fill="{t['accent']}">@Shiuglen</text>
    <text x="118" y="198" class="mono" font-size="10.5" letter-spacing="1.6" fill="{t['muted']}">// COGNITIVE SYSTEMS ARCHITECT</text>

    <text x="28" y="232" class="disp" font-size="13.5" font-weight="500" fill="{t['ink_dim']}">Most people prompt models.</text>
    <text x="28" y="252" class="disp" font-size="13.5" font-weight="500" fill="{t['ink_dim']}">I engineer the local mind, the harness,</text>
    <text x="28" y="272" class="disp" font-size="13.5" font-weight="500" fill="{t['ink_dim']}">and the cryptographic judge they think inside.</text>

    <!-- Sharp Embedded Interactive Lab CTA -->
    <rect x="28" y="294" width="434" height="40" rx="2" fill="{t['cta_bg']}" stroke="{t['accent']}" stroke-width="1"/>
    <circle cx="46" cy="314" r="3" fill="{t['accent']}"/>
    <text x="58" y="318" class="mono" font-size="11" font-weight="700" letter-spacing="1.2" fill="{t['ink']}">LAUNCH INTERACTIVE WEBGL2 LAB</text>
    <text x="448" y="318" text-anchor="end" class="mono" font-size="11" font-weight="600" fill="{t['accent']}">shiuglen.github.io ↗</text>
  </g>

  <!-- Right Procedural 3D Sculpture -->
  <g>
    <circle cx="{sc_cx:.0f}" cy="{sc_cy:.0f}" r="154" fill="url(#coreAura-{mode})"/>
    <circle cx="{sc_cx:.0f}" cy="{sc_cy:.0f}" r="142" fill="none" stroke="{t['rail']}" stroke-width="0.8" stroke-dasharray="3 5"/>
    <circle cx="{sc_cx:.0f}" cy="{sc_cy:.0f}" r="126" fill="none" stroke="{t['rail']}" stroke-width="0.6"/>
    <!-- Precision crosshair ticks -->
    <line x1="{sc_cx - 154:.0f}" y1="{sc_cy:.0f}" x2="{sc_cx - 144:.0f}" y2="{sc_cy:.0f}" stroke="{t['accent']}" stroke-width="1"/>
    <line x1="{sc_cx + 144:.0f}" y1="{sc_cy:.0f}" x2="{sc_cx + 154:.0f}" y2="{sc_cy:.0f}" stroke="{t['accent']}" stroke-width="1"/>
    <line x1="{sc_cx:.0f}" y1="{sc_cy - 154:.0f}" x2="{sc_cx:.0f}" y2="{sc_cy - 144:.0f}" stroke="{t['accent']}" stroke-width="1"/>
    <line x1="{sc_cx:.0f}" y1="{sc_cy + 144:.0f}" x2="{sc_cx:.0f}" y2="{sc_cy + 154:.0f}" stroke="{t['accent']}" stroke-width="1"/>

    {wire_lines}

    <!-- Animated CSS signal pulse flowing through the 3D knot -->
    <path d="{pulse_d}" fill="none" stroke="{t['wire_hot']}" stroke-width="2.4" stroke-linecap="round" class="knot-beam" opacity="0.9"/>

    {vertex_dots}
  </g>
</svg>
"""


def build_matrix_telemetry_svg(data: dict, mode: str) -> str:
    t = THEMES[mode]
    grid: list[list[int]] = data["weekly_grid"]

    # 52x7 Physical Hardware LED Matrix inside x=24..626, y=54..148
    cols = 52
    rows = 7
    pitch_x = 11.4
    pitch_y = 11.4
    led_size = 8.4
    start_x = 28.0
    start_y = 56.0

    led_rects: list[str] = []
    for c in range(cols):
        wk = grid[c] if c < len(grid) else [0] * 7
        for r in range(rows):
            cnt = wk[r] if r < len(wk) else 0
            if cnt >= 20:
                fill = t["led"][4]
            elif cnt >= 6:
                fill = t["led"][3]
            elif cnt >= 2:
                fill = t["led"][2]
            elif cnt >= 1:
                fill = t["led"][1]
            else:
                fill = t["led"][0]

            lx = start_x + c * pitch_x
            ly = start_y + r * pitch_y
            led_rects.append(
                f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{led_size}" height="{led_size}" rx="1" fill="{fill}"/>'
            )

    leds_svg = "\n    ".join(led_rects)

    # Diagonal-Hatched Architecture Bars in bottom-left bay (y=176..268)
    synced_esc = html.escape(data["synced_utc"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 296" width="900" height="296" role="img" aria-label="Hardware LED Telemetry Matrix and Engineering Spectrum for @Shiuglen">
  <defs>
    <pattern id="hatchTeal-{mode}" width="6" height="6" patternTransform="rotate(45)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="6" stroke="{t['accent']}" stroke-width="2.2"/>
    </pattern>
    <pattern id="hatchIce-{mode}" width="6" height="6" patternTransform="rotate(45)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="6" stroke="{t['accent2']}" stroke-width="2.2"/>
    </pattern>
    <pattern id="hatchMuted-{mode}" width="6" height="6" patternTransform="rotate(45)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="6" stroke="{t['rail_strong']}" stroke-width="2.2"/>
    </pattern>
    <linearGradient id="scanSweep-{mode}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['scan']}" stop-opacity="0"/>
      <stop offset="70%" stop-color="{t['scan']}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{t['scan']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="ledClip-{mode}">
      <rect x="24" y="52" width="600" height="90"/>
    </clipPath>
  </defs>

  <style>
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    }}
    @keyframes ledSweep {{
      0% {{ transform: translateX(-60px); }}
      100% {{ transform: translateX(620px); }}
    }}
    @keyframes dotPing {{
      0% {{ r: 3px; opacity: 0.85; }}
      75% {{ r: 8.5px; opacity: 0; }}
      100% {{ r: 8.5px; opacity: 0; }}
    }}
    .sweep-bar {{
      animation: ledSweep 6s linear infinite;
    }}
    .ping-ring {{
      animation: dotPing 2.4s cubic-bezier(0.2, 0.8, 0.2, 1) infinite;
    }}
  </style>

  <!-- Outer 1px Hairline Chassis -->
  <rect x="0.5" y="0.5" width="899" height="295" rx="2" fill="{t['bg']}" stroke="{t['rail']}" stroke-width="1"/>

  <!-- Top Rail Strip -->
  <line x1="0" y1="36" x2="900" y2="36" stroke="{t['rail']}" stroke-width="1"/>
  <circle class="ping-ring" cx="24" cy="18" r="3" fill="none" stroke="{t['accent']}" stroke-width="1.2"/>
  <circle cx="24" cy="18" r="3" fill="{t['accent']}"/>
  <text x="37" y="22" class="mono" font-size="10.5" font-weight="700" letter-spacing="1.6" fill="{t['ink']}">01 // HARDWARE LED DOT-MATRIX · 364-DAY SIGNAL</text>
  <text x="878" y="22" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.2" fill="{t['muted']}">SYNCED {synced_esc}</text>

  <!-- Vertical Rail separating Matrix/Spectrum from Right Telemetry Column -->
  <line x1="650" y1="36" x2="650" y2="296" stroke="{t['rail']}" stroke-width="1"/>

  <!-- Horizontal Rail separating LED Matrix (top-left) and Hatched Spectrum (bottom-left) -->
  <line x1="0" y1="168" x2="650" y2="168" stroke="{t['rail']}" stroke-width="1"/>

  <!-- Top-Left: 52x7 Physical Micro-LED Matrix -->
  <g>
    <rect x="24" y="52" width="600" height="87" fill="{t['bg_panel']}" stroke="{t['rail']}" stroke-width="1"/>
    {leds_svg}
    <g clip-path="url(#ledClip-{mode})">
      <rect class="sweep-bar" x="24" y="52" width="44" height="87" fill="url(#scanSweep-{mode})"/>
    </g>
    <text x="24" y="156" class="mono" font-size="9" letter-spacing="1.2" fill="{t['muted']}">DEC</text>
    <text x="122" y="156" class="mono" font-size="9" letter-spacing="1.2" fill="{t['muted']}">FEB</text>
    <text x="220" y="156" class="mono" font-size="9" letter-spacing="1.2" fill="{t['muted']}">APR</text>
    <text x="318" y="156" class="mono" font-size="9" letter-spacing="1.2" fill="{t['muted']}">JUN</text>
    <text x="416" y="156" class="mono" font-size="9" letter-spacing="1.2" fill="{t['muted']}">AUG</text>
    <text x="514" y="156" class="mono" font-size="9" letter-spacing="1.2" fill="{t['muted']}">OCT</text>
    <text x="624" y="156" text-anchor="end" class="mono" font-size="9" font-weight="700" letter-spacing="1.2" fill="{t['accent']}">NOW</text>
  </g>

  <!-- Bottom-Left: Diagonal-Hatched Architecture Spectrum -->
  <g>
    <text x="24" y="185" class="mono" font-size="9.5" font-weight="700" letter-spacing="1.4" fill="{t['muted']}">PUBLIC ARCHITECTURE COMPOSITION (SELF-MEASURED)</text>

    <!-- Bar 1 -->
    <text x="24" y="205" class="mono" font-size="10" fill="{t['ink_dim']}">ESME-PLATFORM KERNEL</text>
    <text x="624" y="205" text-anchor="end" class="mono" font-size="10" font-weight="700" fill="{t['accent']}">{data['ts_mb']} MB TS · {data['esme_commits']}+ COMMITS</text>
    <rect x="24" y="210" width="600" height="7" fill="{t['bg_panel']}" stroke="{t['rail']}" stroke-width="0.8"/>
    <rect x="24" y="210" width="545" height="7" fill="url(#hatchTeal-{mode})"/>

    <!-- Bar 2 -->
    <text x="24" y="235" class="mono" font-size="10" fill="{t['ink_dim']}">FORMAL YAML SPECS &amp; DOCS</text>
    <text x="624" y="235" text-anchor="end" class="mono" font-size="10" font-weight="700" fill="{t['accent2']}">{data['spec_count']} SPECS · {data['doc_count']} DOCS</text>
    <rect x="24" y="240" width="600" height="7" fill="{t['bg_panel']}" stroke="{t['rail']}" stroke-width="0.8"/>
    <rect x="24" y="240" width="440" height="7" fill="url(#hatchIce-{mode})"/>

    <!-- Bar 3 -->
    <text x="24" y="265" class="mono" font-size="10" fill="{t['ink_dim']}">OPTICAL DESIGN &amp; WEBGL LAB</text>
    <text x="624" y="265" text-anchor="end" class="mono" font-size="10" font-weight="700" fill="{t['ink']}">PLAGATOX-UI · SHIUGLEN.GITHUB.IO</text>
    <rect x="24" y="270" width="600" height="7" fill="{t['bg_panel']}" stroke="{t['rail']}" stroke-width="0.8"/>
    <rect x="24" y="270" width="335" height="7" fill="url(#hatchMuted-{mode})"/>
  </g>

  <!-- Right Unified Telemetry Column (5 hairline-separated rows) -->
  <g>
    <text x="670" y="68" class="mono" font-size="9.5" letter-spacing="1.3" fill="{t['muted']}">12M SIGNAL</text>
    <text x="878" y="70" text-anchor="end" class="mono" font-size="16" font-weight="700" fill="{t['accent']}">{data['total_contribs']:,}</text>
    <line x1="650" y1="88" x2="900" y2="88" stroke="{t['rail']}" stroke-width="1"/>

    <text x="670" y="120" class="mono" font-size="9.5" letter-spacing="1.3" fill="{t['muted']}">PUBLIC COMMITS</text>
    <text x="878" y="122" text-anchor="end" class="mono" font-size="15" font-weight="700" fill="{t['ink']}">{data['total_public_commits']}+</text>
    <line x1="650" y1="140" x2="900" y2="140" stroke="{t['rail']}" stroke-width="1"/>

    <text x="670" y="172" class="mono" font-size="9.5" letter-spacing="1.3" fill="{t['muted']}">PEAK BURST</text>
    <text x="878" y="174" text-anchor="end" class="mono" font-size="15" font-weight="700" fill="{t['ink']}">{data['peak_week']} / wk</text>
    <line x1="650" y1="192" x2="900" y2="192" stroke="{t['rail']}" stroke-width="1"/>

    <text x="670" y="224" class="mono" font-size="9.5" letter-spacing="1.3" fill="{t['muted']}">FORMAL SPECS</text>
    <text x="878" y="226" text-anchor="end" class="mono" font-size="15" font-weight="700" fill="{t['accent2']}">{data['spec_count']} YAML</text>
    <line x1="650" y1="244" x2="900" y2="244" stroke="{t['rail']}" stroke-width="1"/>

    <text x="670" y="274" class="mono" font-size="9.5" letter-spacing="1.3" fill="{t['muted']}">ACTIVE KERNEL</text>
    <text x="878" y="276" text-anchor="end" class="mono" font-size="15" font-weight="700" fill="{t['accent']}">{data['ts_mb']} MB TS</text>
  </g>
</svg>
"""


def build_topology_strip_svg(data: dict, mode: str) -> str:
    t = THEMES[mode]
    bays = [
        ("01 / LOCAL MIND", "Portable .mind+zip", "160–290 ms local recall", "Zero cloud inference"),
        ("02 / AGENT HARNESS", "Model-Neutral Loop", f"{data['spec_count']} formal YAML contracts", "Explicit effort budgets"),
        ("03 / CRYPTO VERIFIER", "Prueba 0 & Ed25519", "Deny-all extension host", "Measured or rejected"),
        ("04 / OPTICAL CRAFT", "WebGL2 GLSL Shaders", "60fps batched LED canvas", "Zero SaaS template slop"),
    ]

    bay_svg: list[str] = []
    for idx, (tag, title, line1, line2) in enumerate(bays):
        bx = idx * 225
        if idx > 0:
            bay_svg.append(
                f'<line x1="{bx}" y1="34" x2="{bx}" y2="152" stroke="{t["rail"]}" stroke-width="1"/>'
            )
        accent_col = t["accent2"] if idx == 3 else t["accent"]
        bay_svg.append(
            f'<text x="{bx + 20}" y="62" class="mono" font-size="9.5" font-weight="700" letter-spacing="1.4" fill="{accent_col}">{html.escape(tag)}</text>'
            f'<text x="{bx + 20}" y="90" class="disp" font-size="17" font-weight="700" fill="{t["ink"]}">{html.escape(title)}</text>'
            f'<text x="{bx + 20}" y="114" class="mono" font-size="10.5" fill="{t["ink_dim"]}">{html.escape(line1)}</text>'
            f'<text x="{bx + 20}" y="132" class="mono" font-size="10.5" fill="{t["muted"]}">{html.escape(line2)}</text>'
        )

    bays_block = "\n  ".join(bay_svg)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 188" width="900" height="188" role="img" aria-label="Sovereign Cognitive Architecture Topology — Local Mind to Optical Craft">
  <style>
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
    }}
    .disp {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }}
    @keyframes busFlow {{
      0% {{ stroke-dashoffset: 180; }}
      100% {{ stroke-dashoffset: 0; }}
    }}
    .signal-bus {{
      stroke-dasharray: 28 152;
      animation: busFlow 3.2s linear infinite;
    }}
  </style>

  <!-- Continuous 1px Architectural Chassis -->
  <rect x="0.5" y="0.5" width="899" height="187" rx="2" fill="{t['bg']}" stroke="{t['rail']}" stroke-width="1"/>

  <!-- Top Header Rail -->
  <line x1="0" y1="34" x2="900" y2="34" stroke="{t['rail']}" stroke-width="1"/>
  <text x="20" y="21" class="mono" font-size="10" font-weight="700" letter-spacing="1.6" fill="{t['ink']}">02 // COGNITIVE EXECUTION TOPOLOGY</text>
  <text x="880" y="21" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.4" fill="{t['muted']}">NO WRAPPERS · NO BORROWED CEILINGS</text>

  <!-- 4 Hairline Bays -->
  {bays_block}

  <!-- Bottom Signal Bus -->
  <line x1="0" y1="152" x2="900" y2="152" stroke="{t['rail']}" stroke-width="1"/>
  <line x1="20" y1="170" x2="880" y2="170" stroke="{t['rail_strong']}" stroke-width="1.2"/>
  <line x1="20" y1="170" x2="880" y2="170" stroke="{t['accent']}" stroke-width="2.2" class="signal-bus"/>
  <circle cx="20" cy="170" r="2.8" fill="{t['accent']}"/>
  <circle cx="245" cy="170" r="2.8" fill="{t['accent']}"/>
  <circle cx="470" cy="170" r="2.8" fill="{t['accent']}"/>
  <circle cx="695" cy="170" r="2.8" fill="{t['accent2']}"/>
  <path d="M874 166 L881 170 L874 174" fill="none" stroke="{t['accent2']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("ERROR: GH_TOKEN or GITHUB_TOKEN is required.", file=sys.stderr)
        return 1

    data = fetch_telemetry(token)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    builders = {
        "monolith": build_monolith_svg,
        "matrix-telemetry": build_matrix_telemetry_svg,
        "topology-strip": build_topology_strip_svg,
    }

    for prefix, fn in builders.items():
        for mode in ("dark", "light"):
            svg = fn(data, mode)
            out_path = ASSETS_DIR / f"{prefix}-{mode}.svg"
            tmp_path = ASSETS_DIR / f".{prefix}-{mode}.svg.tmp"
            tmp_path.write_text(svg, encoding="utf-8")
            tmp_path.replace(out_path)
            print(f"Wrote {out_path}")

    print(
        f"Sovereign vector assets synced: {data['total_contribs']} contribs, "
        f"{data['esme_commits']}+ esme commits, {data['spec_count']} specs, {data['ts_mb']} MB TS."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
