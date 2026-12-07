#!/usr/bin/env python3
"""Generate a compact achievements card from verified public GitHub metrics."""

from __future__ import annotations

import html
import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATS_PATH = ROOT / "profile" / "stats.svg"
OUTPUT_PATH = ROOT / "profile" / "achievements.svg"
USERNAME = "whojahir"


def fetch_json(url: str) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-profile-achievements",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def read_stats_description() -> str:
    stats_svg = STATS_PATH.read_text(encoding="utf-8")
    match = re.search(r"<desc[^>]*>(.*?)</desc>", stats_svg, flags=re.DOTALL)
    if not match:
        raise RuntimeError("Could not read the generated GitHub stats description.")
    return html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()


def metric(description: str, label: str) -> int:
    match = re.search(rf"{re.escape(label)}\s*:\s*([0-9,]+)", description)
    if not match:
        raise RuntimeError(f"Could not read '{label}' from profile/stats.svg.")
    return int(match.group(1).replace(",", ""))


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def icon(name: str, color: str) -> str:
    icons = {
        "repos": f'<path d="M20 25h28v22H20zM25 31h18M25 38h18M25 45h11" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>',
        "commits": f'<circle cx="25" cy="36" r="5" fill="none" stroke="{color}" stroke-width="2.2"/><circle cx="43" cy="25" r="5" fill="none" stroke="{color}" stroke-width="2.2"/><circle cx="43" cy="47" r="5" fill="none" stroke="{color}" stroke-width="2.2"/><path d="M30 34l8-6M30 38l8 6" fill="none" stroke="{color}" stroke-width="2.2"/>',
        "pulls": f'<circle cx="24" cy="26" r="4" fill="none" stroke="{color}" stroke-width="2.2"/><circle cx="24" cy="46" r="4" fill="none" stroke="{color}" stroke-width="2.2"/><circle cx="44" cy="34" r="4" fill="none" stroke="{color}" stroke-width="2.2"/><path d="M24 30v12M28 26h10a6 6 0 0 1 6 6M38 28l4 4-4 4" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
        "stars": f'<path d="m34 21 3.6 7.3 8 1.2-5.8 5.7 1.4 8-7.2-3.8-7.2 3.8 1.4-8-5.8-5.7 8-1.2z" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>',
        "projects": f'<path d="M21 42h10l4-20h10l4 20h10M25 42h30M29 34h22M32 26h16" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><path d="M33 19h14v7H33z" fill="none" stroke="{color}" stroke-width="2.2"/>',
        "calendar": f'<rect x="20" y="25" width="28" height="24" rx="3" fill="none" stroke="{color}" stroke-width="2.2"/><path d="M20 33h28M27 21v8M41 21v8" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>',
    }
    return icons[name]


def build_svg(cards: list[dict[str, str]]) -> str:
    card_width = 184
    gap = 12
    margin = 18
    card_height = 154
    top = 28
    body = []
    for index, card in enumerate(cards):
        x = margin + index * (card_width + gap)
        body.append(
            f'''<g transform="translate({x} {top})">
  <rect width="{card_width}" height="{card_height}" rx="12" fill="#161B22" stroke="#30363D"/>
  <rect width="{card_width}" height="3" rx="1.5" fill="{card['color']}"/>
  <g transform="translate(18 18)">{icon(card['icon'], card['color'])}</g>
  <text x="18" y="82" fill="#8B949E" font-family="Inter,Segoe UI,sans-serif" font-size="10" font-weight="700" letter-spacing="1.25">{escape(card['label'])}</text>
  <text x="18" y="120" fill="#F0F6FC" font-family="Inter,Segoe UI,sans-serif" font-size="30" font-weight="750">{escape(card['value'])}</text>
  <text x="18" y="140" fill="#6E7681" font-family="Inter,Segoe UI,sans-serif" font-size="10">{escape(card['caption'])}</text>
</g>'''
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="210" viewBox="0 0 1200 210" role="img" aria-labelledby="title desc">
  <title id="title">Jahir Hossain — GitHub Achievements and Milestones</title>
  <desc id="desc">Verified GitHub milestones including public repositories, commits, pull requests, stars earned, live projects, and years building in public.</desc>
  <rect width="1200" height="210" rx="14" fill="#0D1117"/>
  <rect x="0.75" y="0.75" width="1198.5" height="208.5" rx="13.25" fill="none" stroke="#30363D"/>
  {''.join(body)}
</svg>
'''


def main() -> None:
    description = read_stats_description()
    user = fetch_json(f"https://api.github.com/users/{USERNAME}")

    joined_at = datetime.fromisoformat(user["created_at"].replace("Z", "+00:00"))
    today = datetime.now(joined_at.tzinfo)
    anniversary_passed = (today.month, today.day) >= (joined_at.month, joined_at.day)
    years_building = max(1, today.year - joined_at.year - (0 if anniversary_passed else 1))
    live_projects = 3

    cards = [
        {"label": "PUBLIC REPOS", "value": user["public_repos"], "caption": "Published on GitHub", "icon": "repos", "color": "#58A6FF"},
        {"label": "TOTAL COMMITS", "value": metric(description, "Total Commits"), "caption": "Across all repositories", "icon": "commits", "color": "#A371F7"},
        {"label": "PULL REQUESTS", "value": metric(description, "Total PRs"), "caption": "Collaborative contributions", "icon": "pulls", "color": "#3FB950"},
        {"label": "STARS EARNED", "value": metric(description, "Total Stars Earned"), "caption": "Recognition from others", "icon": "stars", "color": "#F2CC60"},
        {"label": "LIVE PROJECTS", "value": live_projects, "caption": "Deployed and accessible", "icon": "projects", "color": "#FF7B72"},
        {"label": "YEARS BUILDING", "value": f"{years_building}+", "caption": "Learning in public", "icon": "calendar", "color": "#79C0FF"},
    ]
    OUTPUT_PATH.write_text(build_svg(cards), encoding="utf-8")
    print(f"Generated {OUTPUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
