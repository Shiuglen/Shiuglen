#!/usr/bin/env python3
"""Generate self-hosted live engineering telemetry SVGs for @Shiuglen.

Pure Python 3 standard library. Fetches real GitHub GraphQL contribution data
and renders dark + light flight-recorder oscilloscope SVGs. Never overwrites
existing SVG assets on API or network error.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

USERNAME = "Shiuglen"
GRAPHQL_URL = "https://api.github.com/graphql"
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
        description
        primaryLanguage {
          name
          color
        }
        updatedAt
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

MONTH_ABBR = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
]

THEMES = {
    "dark": {
        "bg0": "#07090F",
        "bg1": "#0B1120",
        "border": "#1B2436",
        "panel_bg": "#0A101F",
        "panel_border": "#1E2D45",
        "divider": "#1E293B",
        "grid": "#1E293B",
        "grid_opacity": "0.5",
        "text_primary": "#F8FAFC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#64748B",
        "accent": "#2DD4BF",
        "accent2": "#38BDF8",
        "fill_top": "#2DD4BF",
        "fill_top_opacity": "0.30",
        "fill_bot": "#0EA5E9",
        "fill_bot_opacity": "0.01",
        "sweep": "#2DD4BF",
        "sweep_opacity": "0.14",
        "badge_bg": "#0F1B2E",
        "badge_border": "#2DD4BF",
        "crosshair": "#293952",
    },
    "light": {
        "bg0": "#FFFFFF",
        "bg1": "#F8FAFC",
        "border": "#CBD5E1",
        "panel_bg": "#FFFFFF",
        "panel_border": "#CBD5E1",
        "divider": "#E2E8F0",
        "grid": "#CBD5E1",
        "grid_opacity": "0.65",
        "text_primary": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#64748B",
        "accent": "#0F766E",
        "accent2": "#0284C7",
        "fill_top": "#0D9488",
        "fill_top_opacity": "0.22",
        "fill_bot": "#0284C7",
        "fill_bot_opacity": "0.02",
        "sweep": "#0F766E",
        "sweep_opacity": "0.10",
        "badge_bg": "#F0FDFA",
        "badge_border": "#0F766E",
        "crosshair": "#94A3B8",
    },
}


def fetch_github_telemetry(token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Shiuglen-Sovereign-Kernel-Telemetry/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status != 200:
                raise RuntimeError(f"GitHub GraphQL HTTP {resp.status}")
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error calling GitHub GraphQL: {exc}") from exc

    if body.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")

    user = (body.get("data") or {}).get("user")
    if not user:
        raise RuntimeError("Missing data.user in GitHub GraphQL response")

    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks_raw = calendar.get("weeks") or []
    if not weeks_raw:
        raise RuntimeError("Empty contributionCalendar.weeks")

    # Take the last 52 weeks
    weeks = weeks_raw[-52:]
    weekly_points: list[tuple[str, int]] = []
    for week in weeks:
        days = week.get("contributionDays") or []
        if not days:
            continue
        start_date = days[0]["date"]
        total = sum(int(d.get("contributionCount", 0)) for d in days)
        weekly_points.append((start_date, total))

    if len(weekly_points) < 2:
        raise RuntimeError("Insufficient weekly points to render telemetry curve")

    totals = [c for _, c in weekly_points]
    total_contribs = int(calendar.get("totalContributions", sum(totals)))
    peak_week = max(totals)
    peak_idx = max(range(len(totals)), key=lambda i: (totals[i], i))
    active_weeks = sum(1 for c in totals if c > 0)
    public_repos = int(user["repositories"].get("totalCount", 0))

    now_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return {
        "weekly_points": weekly_points,
        "total_contribs": total_contribs,
        "peak_week": peak_week,
        "peak_idx": peak_idx,
        "active_weeks": active_weeks,
        "public_repos": public_repos,
        "synced_utc": now_utc,
    }


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def build_smooth_paths(
    coords: list[tuple[float, float]], y_top: float, y_bottom: float
) -> tuple[str, str]:
    """Convert points to a clamped Catmull-Rom -> Cubic Bezier SVG path + area path."""
    n = len(coords)
    line_parts = [f"M {coords[0][0]:.2f} {coords[0][1]:.2f}"]
    for i in range(n - 1):
        p0 = coords[i - 1] if i > 0 else coords[i]
        p1 = coords[i]
        p2 = coords[i + 1]
        p3 = coords[i + 2] if i + 2 < n else coords[i + 1]

        cp1_x = p1[0] + (p2[0] - p0[0]) / 6.0
        cp1_y = clamp(p1[1] + (p2[1] - p0[1]) / 6.0, y_top, y_bottom)
        cp2_x = p2[0] - (p3[0] - p1[0]) / 6.0
        cp2_y = clamp(p2[1] - (p3[1] - p1[1]) / 6.0, y_top, y_bottom)

        line_parts.append(
            f"C {cp1_x:.2f} {cp1_y:.2f}, {cp2_x:.2f} {cp2_y:.2f}, {p2[0]:.2f} {p2[1]:.2f}"
        )

    line_d = " ".join(line_parts)
    area_d = (
        f"{line_d} L {coords[-1][0]:.2f} {y_bottom:.2f} "
        f"L {coords[0][0]:.2f} {y_bottom:.2f} Z"
    )
    return line_d, area_d


def render_svg(data: dict, mode: str) -> str:
    t = THEMES[mode]
    weekly_points: list[tuple[str, int]] = data["weekly_points"]
    n = len(weekly_points)

    # Chart geometry inside main oscilloscope box (x=32..624, y=46..190)
    chart_box_x = 32.0
    chart_box_y = 46.0
    chart_box_w = 592.0
    chart_box_h = 144.0

    plot_left = 68.0
    plot_right = 606.0
    plot_top = 66.0
    plot_bottom = 166.0
    plot_w = plot_right - plot_left
    plot_h = plot_bottom - plot_top

    peak_val = max(data["peak_week"], 1)
    y_max = float(peak_val)

    coords: list[tuple[float, float]] = []
    for idx, (_, count) in enumerate(weekly_points):
        x = plot_left + (idx / (n - 1)) * plot_w
        ratio = count / y_max
        y = plot_bottom - ratio * plot_h
        coords.append((x, y))

    line_d, area_d = build_smooth_paths(coords, plot_top, plot_bottom)

    # Subtle vertical reference ticks & month labels
    month_labels: list[str] = []
    last_month = None
    last_label_x = -999.0
    for idx, (date_str, _) in enumerate(weekly_points):
        month_num = int(date_str[5:7])
        if month_num != last_month:
            x = coords[idx][0]
            if x - last_label_x >= 56.0 and x <= plot_right - 16.0:
                abbr = MONTH_ABBR[month_num - 1]
                month_labels.append(
                    f'<line x1="{x:.1f}" y1="{plot_top:.1f}" x2="{x:.1f}" y2="{plot_bottom:.1f}" '
                    f'stroke="{t["grid"]}" stroke-width="0.6" stroke-dasharray="2 4" opacity="{t["grid_opacity"]}"/>'
                )
                month_labels.append(
                    f'<text x="{x:.1f}" y="182" text-anchor="middle" class="mono" '
                    f'font-size="8.5" letter-spacing="0.8" fill="{t["text_muted"]}">{abbr}</text>'
                )
                last_label_x = x
            last_month = month_num

    # Peak marker callout (smart horizontal placement to avoid clipping)
    peak_idx = data["peak_idx"]
    peak_x, peak_y = coords[peak_idx]
    peak_label = f"PEAK {data['peak_week']}"
    pill_w = 64.0
    pill_h = 18.0
    if peak_x + 10 + pill_w <= plot_right:
        pill_x = peak_x + 10
    else:
        pill_x = peak_x - 10 - pill_w
    pill_y = clamp(peak_y - 9, chart_box_y + 6, plot_bottom - pill_h - 4)
    pill_text_x = pill_x + pill_w / 2.0
    pill_text_y = pill_y + 12.2

    # Latest point beacon
    last_x, last_y = coords[-1]

    # Reference horizontal labels
    mid_val = int(round(peak_val / 2.0))
    mid_y = (plot_top + plot_bottom) / 2.0

    synced_esc = html.escape(data["synced_utc"])
    total_str = f"{data['total_contribs']:,}"
    peak_str = f"{data['peak_week']} / wk"
    cadence_str = f"{data['active_weeks']} / {n} wk"
    repos_str = f"{data['public_repos']} repos"

    glow_filter = (
        f'<filter id="sigGlow-{mode}" x="-20%" y="-40%" width="140%" height="180%">'
        f'<feGaussianBlur stdDeviation="2.6" result="blur"/>'
        f'<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
        f"</filter>"
        if mode == "dark"
        else ""
    )
    curve_filter_attr = f' filter="url(#sigGlow-{mode})"' if mode == "dark" else ""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 232" width="900" height="232" role="img" aria-label="Live Engineering Telemetry for @Shiuglen — {total_str} contributions over 52 weeks">
  <defs>
    <linearGradient id="tBg-{mode}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="100%" stop-color="{t['bg1']}"/>
    </linearGradient>

    <linearGradient id="areaGrad-{mode}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['fill_top']}" stop-opacity="{t['fill_top_opacity']}"/>
      <stop offset="100%" stop-color="{t['fill_bot']}" stop-opacity="{t['fill_bot_opacity']}"/>
    </linearGradient>

    <linearGradient id="lineGrad-{mode}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent2']}"/>
      <stop offset="55%" stop-color="{t['accent']}"/>
      <stop offset="100%" stop-color="{t['accent']}"/>
    </linearGradient>

    <linearGradient id="sweepGrad-{mode}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['sweep']}" stop-opacity="0"/>
      <stop offset="75%" stop-color="{t['sweep']}" stop-opacity="{t['sweep_opacity']}"/>
      <stop offset="100%" stop-color="{t['sweep']}" stop-opacity="0"/>
    </linearGradient>

    {glow_filter}

    <clipPath id="chartClip-{mode}">
      <rect x="{chart_box_x:.0f}" y="{chart_box_y:.0f}" width="{chart_box_w:.0f}" height="{chart_box_h:.0f}" rx="10"/>
    </clipPath>
  </defs>

  <style>
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
    }}
    .sans {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }}
    @keyframes pulseDot {{
      0% {{ r: 3px; opacity: 0.85; }}
      75% {{ r: 8.5px; opacity: 0; }}
      100% {{ r: 8.5px; opacity: 0; }}
    }}
    @keyframes scopeSweep {{
      0% {{ transform: translateX(-90px); }}
      100% {{ transform: translateX(610px); }}
    }}
    .ping {{
      animation: pulseDot 2.4s cubic-bezier(0.2, 0.8, 0.2, 1) infinite;
    }}
    .sweep-bar {{
      animation: scopeSweep 5.8s linear infinite;
    }}
  </style>

  <!-- Outer Frame -->
  <rect x="0.5" y="0.5" width="899" height="231" rx="16" fill="url(#tBg-{mode})" stroke="{t['border']}" stroke-width="1"/>

  <!-- Corner crosshairs -->
  <g stroke="{t['crosshair']}" stroke-width="1" opacity="0.75">
    <path d="M14 16 H20 M17 13 V19"/>
    <path d="M880 16 H886 M883 13 V19"/>
    <path d="M14 216 H20 M17 213 V219"/>
    <path d="M880 216 H886 M883 213 V219"/>
  </g>

  <!-- Top Telemetry Header -->
  <g>
    <circle class="ping" cx="40" cy="24" r="3" fill="none" stroke="{t['accent']}" stroke-width="1.2"/>
    <circle cx="40" cy="24" r="3" fill="{t['accent']}"/>
    <text x="53" y="28" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.8" fill="{t['text_primary']}">LIVE TELEMETRY // 52-WEEK ENGINEERING PULSE</text>
    <text x="868" y="28" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.2" fill="{t['text_muted']}">SYNCED {synced_esc}</text>
  </g>

  <!-- Left Main Oscilloscope Panel -->
  <g>
    <rect x="{chart_box_x:.0f}" y="{chart_box_y:.0f}" width="{chart_box_w:.0f}" height="{chart_box_h:.0f}" rx="10" fill="{t['panel_bg']}" stroke="{t['panel_border']}" stroke-width="1"/>

    <!-- Animated oscilloscope scan sweep -->
    <g clip-path="url(#chartClip-{mode})">
      <rect class="sweep-bar" x="{chart_box_x:.0f}" y="{chart_box_y:.0f}" width="72" height="{chart_box_h:.0f}" fill="url(#sweepGrad-{mode})"/>
    </g>

    <!-- Horizontal reference lines -->
    <line x1="{plot_left:.1f}" y1="{plot_top:.1f}" x2="{plot_right:.1f}" y2="{plot_top:.1f}" stroke="{t['grid']}" stroke-width="0.75" stroke-dasharray="3 4" opacity="{t['grid_opacity']}"/>
    <line x1="{plot_left:.1f}" y1="{mid_y:.1f}" x2="{plot_right:.1f}" y2="{mid_y:.1f}" stroke="{t['grid']}" stroke-width="0.75" stroke-dasharray="3 4" opacity="{t['grid_opacity']}"/>
    <line x1="{plot_left:.1f}" y1="{plot_bottom:.1f}" x2="{plot_right:.1f}" y2="{plot_bottom:.1f}" stroke="{t['divider']}" stroke-width="1"/>

    <!-- Y-axis scale labels -->
    <text x="{plot_left - 8:.1f}" y="{plot_top + 3:.1f}" text-anchor="end" class="mono" font-size="8.5" fill="{t['text_muted']}">{peak_val}</text>
    <text x="{plot_left - 8:.1f}" y="{mid_y + 3:.1f}" text-anchor="end" class="mono" font-size="8.5" fill="{t['text_muted']}">{mid_val}</text>
    <text x="{plot_left - 8:.1f}" y="{plot_bottom + 3:.1f}" text-anchor="end" class="mono" font-size="8.5" fill="{t['text_muted']}">0</text>

    <!-- Month ticks & labels -->
    {"".join(month_labels)}

    <!-- Waveform Area + Luminous Stroke -->
    <path d="{area_d}" fill="url(#areaGrad-{mode})"/>
    <path d="{line_d}" fill="none" stroke="url(#lineGrad-{mode})" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"{curve_filter_attr}/>

    <!-- Peak Highlight -->
    <circle cx="{peak_x:.2f}" cy="{peak_y:.2f}" r="3.8" fill="{t['panel_bg']}" stroke="{t['accent']}" stroke-width="2"/>
    <rect x="{pill_x:.1f}" y="{pill_y:.1f}" width="{pill_w:.0f}" height="{pill_h:.0f}" rx="4" fill="{t['badge_bg']}" stroke="{t['badge_border']}" stroke-width="0.8"/>
    <text x="{pill_text_x:.1f}" y="{pill_text_y:.1f}" text-anchor="middle" class="mono" font-size="8.5" font-weight="700" letter-spacing="0.6" fill="{t['accent']}">{peak_label}</text>

    <!-- Latest Week Pulsing Beacon -->
    <circle class="ping" cx="{last_x:.2f}" cy="{last_y:.2f}" r="3" fill="none" stroke="{t['accent2']}" stroke-width="1.2"/>
    <circle cx="{last_x:.2f}" cy="{last_y:.2f}" r="3" fill="{t['accent2']}"/>
  </g>

  <!-- Right Telemetry HUD Card (x=644..868, y=46..190) -->
  <g>
    <rect x="644" y="46" width="224" height="144" rx="10" fill="{t['panel_bg']}" stroke="{t['panel_border']}" stroke-width="1"/>

    <!-- Row 1: 12M SIGNAL -->
    <text x="660" y="68" class="mono" font-size="9" letter-spacing="1.2" fill="{t['text_muted']}">12M SIGNAL</text>
    <text x="852" y="70" text-anchor="end" class="mono" font-size="14" font-weight="700" fill="{t['accent']}">{total_str}</text>
    <line x1="660" y1="81" x2="852" y2="81" stroke="{t['divider']}" stroke-width="0.8"/>

    <!-- Row 2: PEAK BURST -->
    <text x="660" y="103" class="mono" font-size="9" letter-spacing="1.2" fill="{t['text_muted']}">PEAK BURST</text>
    <text x="852" y="105" text-anchor="end" class="mono" font-size="13" font-weight="700" fill="{t['text_primary']}">{peak_str}</text>
    <line x1="660" y1="116" x2="852" y2="116" stroke="{t['divider']}" stroke-width="0.8"/>

    <!-- Row 3: ACTIVE CADENCE -->
    <text x="660" y="138" class="mono" font-size="9" letter-spacing="1.2" fill="{t['text_muted']}">ACTIVE CADENCE</text>
    <text x="852" y="140" text-anchor="end" class="mono" font-size="13" font-weight="700" fill="{t['text_primary']}">{cadence_str}</text>
    <line x1="660" y1="151" x2="852" y2="151" stroke="{t['divider']}" stroke-width="0.8"/>

    <!-- Row 4: PUBLIC ARTIFACTS -->
    <text x="660" y="173" class="mono" font-size="9" letter-spacing="1.2" fill="{t['text_muted']}">PUBLIC ARTIFACTS</text>
    <text x="852" y="175" text-anchor="end" class="mono" font-size="13" font-weight="700" fill="{t['accent2']}">{repos_str}</text>
  </g>

  <!-- Bottom Micro-Strip -->
  <g>
    <text x="32" y="214" class="mono" font-size="9.5" letter-spacing="1.3" fill="{t['text_muted']}">SOURCE: GITHUB GRAPHQL · SELF-HOSTED ACTION</text>
    <text x="868" y="214" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.3" fill="{t['text_muted']}">ZERO EXTERNAL WIDGETS</text>
  </g>
</svg>
"""


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("ERROR: GH_TOKEN or GITHUB_TOKEN environment variable is required.", file=sys.stderr)
        return 1

    data = fetch_github_telemetry(token)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for mode in ("dark", "light"):
        svg_content = render_svg(data, mode)
        out_path = ASSETS_DIR / f"telemetry-{mode}.svg"
        tmp_path = ASSETS_DIR / f".telemetry-{mode}.svg.tmp"
        tmp_path.write_text(svg_content, encoding="utf-8")
        tmp_path.replace(out_path)
        print(f"Wrote {out_path}")

    print(
        f"Telemetry synced: {data['total_contribs']} contribs, "
        f"peak {data['peak_week']}/wk, {data['active_weeks']} active weeks, "
        f"{data['public_repos']} public repos."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
