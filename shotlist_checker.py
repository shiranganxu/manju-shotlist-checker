#!/usr/bin/env python3
"""Validate an AI-video / animated-comic (manju) shot list before generation.

Image-to-video clips fail in predictable ways: the prompt asks for "subtle
motion" and the result is a near-static paper cut-out; a shot runs 10 seconds
and the action dissolves; nobody wrote down how shot N connects to shot N+1.
This checker catches those problems in the shot-list JSON *before* you spend
generation credits.

Zero third-party dependencies: Python 3.9+ standard library only.

Exit codes: 0 = no errors (warnings allowed unless --strict),
            1 = errors found (or warnings with --strict),
            2 = file could not be read / parsed.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

# Phrases that tell a video model to barely move. English + Chinese.
WEAK_MOTION_PHRASES = (
    "subtle motion", "small motion", "slight movement", "gentle sway",
    "almost static", "mostly static", "static image", "paper cutout",
    "微动", "轻微晃动", "小幅动作", "静态", "纸片", "几乎不动", "微微动",
    "静镜", "微推", "缓推", "缓拉", "定格", "灯晃",
)
ACTION_FIELDS = ("start", "action", "end")


@dataclass
class Issue:
    level: str  # "error" | "warning"
    shot: str
    message: str

    def __str__(self) -> str:
        return f"[{self.level.upper()}] {self.shot}: {self.message}"


def _text(shot: dict, *keys: str) -> str:
    for k in keys:
        v = shot.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def check_shot(shot: dict, index: int) -> list[Issue]:
    label = str(shot.get("id") or f"shot-{index + 1}")
    issues: list[Issue] = []

    duration = shot.get("duration")
    if not isinstance(duration, (int, float)) or isinstance(duration, bool):
        issues.append(Issue("error", label, "missing numeric 'duration' (seconds)"))
    elif duration <= 0:
        issues.append(Issue("error", label, f"duration must be > 0, got {duration}"))
    elif duration > 8:
        issues.append(Issue("warning", label,
                            f"duration {duration}s > 8s: long clips tend to lose the action; split it"))
    elif duration > 5:
        issues.append(Issue("warning", label,
                            f"duration {duration}s > 5s (3-5s per shot is the sweet spot)"))
    elif duration < 3:
        issues.append(Issue("warning", label,
                            f"duration {duration}s < 3s: hard to complete a full action chain"))

    for field in ACTION_FIELDS:
        if not _text(shot, field):
            issues.append(Issue("error", label,
                                f"missing action-chain field '{field}' (start -> action -> end)"))
    if not _text(shot, "camera", "camera_movement"):
        issues.append(Issue("warning", label, "missing 'camera' movement field"))
    if index > 0 and not _text(shot, "continuity", "continuity_from_prev"):
        issues.append(Issue("warning", label,
                            "missing 'continuity' describing the link from the previous shot"))

    blob = " ".join(str(v) for v in shot.values() if isinstance(v, str)).lower()
    for phrase in WEAK_MOTION_PHRASES:
        if phrase in blob:
            issues.append(Issue("warning", label,
                                f"weak-motion phrase {phrase!r} invites a near-static clip; "
                                "describe one clear, complete action instead"))
    return issues


def check_shotlist(data) -> list[Issue]:
    shots = data.get("shots") if isinstance(data, dict) else data
    if not isinstance(shots, list) or not shots:
        return [Issue("error", "<file>", "expected a non-empty 'shots' list")]
    issues: list[Issue] = []
    seen_ids = set()
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            issues.append(Issue("error", f"shot-{i + 1}", "shot must be a JSON object"))
            continue
        sid = shot.get("id")
        if sid is not None:
            if sid in seen_ids:
                issues.append(Issue("warning", str(sid), "duplicate shot id"))
            seen_ids.add(sid)
        issues.extend(check_shot(shot, i))
    return issues


def report(issues: list[Issue], shot_count: int) -> str:
    errors = [i for i in issues if i.level == "error"]
    warnings = [i for i in issues if i.level == "warning"]
    lines = [str(i) for i in issues]
    verdict = "FAIL" if errors else ("PASS with warnings" if warnings else "PASS")
    lines.append(f"{verdict}: {shot_count} shot(s), {len(errors)} error(s), {len(warnings)} warning(s)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="shotlist_checker", description=__doc__)
    p.add_argument("file", help="shot-list JSON file")
    p.add_argument("--strict", action="store_true", help="treat warnings as failures")
    args = p.parse_args(argv)
    try:
        data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read {args.file}: {exc}", file=sys.stderr)
        return 2
    shots = data.get("shots") if isinstance(data, dict) else data
    issues = check_shotlist(data)
    print(report(issues, len(shots) if isinstance(shots, list) else 0))
    if any(i.level == "error" for i in issues):
        return 1
    if args.strict and issues:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
