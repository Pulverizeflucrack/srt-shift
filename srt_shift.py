"""Shift SubRip (.srt) subtitle timestamps by a fixed offset."""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path

TS_RE = re.compile(r"^(\d+):(\d{2}):(\d{2}),(\d{3})$")
OFFSET_RE = re.compile(r"^([+-]?)(\d+(?:\.\d+)?)(ms|s|m|h)?$")
UNIT_MS = {"ms": 1, "s": 1000, "m": 60_000, "h": 3_600_000}
TIMING_RE = re.compile(r"^(\S+)\s+-->\s+(\S+)(.*)$")


class SrtError(Exception):
    """Raised for malformed SRT input or bad CLI values."""


def parse_offset(text: str) -> int:
    """Turn an offset like '-1.25s' or '+300ms' into milliseconds."""
    raw = text.strip()
    m = OFFSET_RE.match(raw)
    if not m:
        raise ValueError(f"invalid offset: {text!r}")
    sign, number, unit = m.groups()
    multiplier = UNIT_MS[unit or "ms"]
    value = float(number) * multiplier
    ms = int(round(value))
    return -ms if sign == "-" else ms


def parse_timestamp(text: str) -> int:
    """Parse HH:MM:SS,mmm into total milliseconds."""
    m = TS_RE.match(text.strip())
    if not m:
        raise ValueError(f"invalid timestamp: {text!r}")
    hours, minutes, seconds, millis = (int(g) for g in m.groups())
    if minutes >= 60 or seconds >= 60:
        raise ValueError(f"timestamp out of range: {text!r}")
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def format_timestamp(ms: int) -> str:
    """Format milliseconds as HH:MM:SS,mmm. Hours aren't capped."""
    if ms < 0:
        raise ValueError(f"can't format negative timestamp: {ms}")
    millis = ms % 1000
    total_seconds = ms // 1000
    seconds = total_seconds % 60
    total_minutes = total_seconds // 60
    minutes = total_minutes % 60
    hours = total_minutes // 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def read_srt(text: str) -> list:
    """Parse SRT text into cues: dicts with start, end, settings and lines."""
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    blocks = [b for b in re.split(r"\n\s*\n", text.strip("\n")) if b.strip()]
    cues: list[dict] = []
    for block in blocks:
        lines = block.split("\n")
        if len(lines) < 2:
            raise SrtError("cue block is missing its timing line")
        index_line, timing = lines[0], lines[1]
        if not index_line.strip().isdigit():
            raise SrtError(f"expected a cue index, got {index_line!r}")
        m = TIMING_RE.match(timing.strip())
        if not m:
            raise SrtError(f"malformed timing line: {timing!r}")
        start_s, end_s, settings = m.groups()
        try:
            start = parse_timestamp(start_s)
            end = parse_timestamp(end_s)
        except ValueError as exc:
            raise SrtError(f"malformed timing line: {timing!r} ({exc})") from exc
        if end < start:
            raise SrtError(f"cue ends before it starts: {timing!r}")
        cues.append({
            "start": start,
            "end": end,
            "settings": settings,
            "lines": lines[2:],
        })
    return cues


def shift_cues(cues: list, delta_ms: int) -> list:
    """Shift cue times by delta_ms, clamping at zero and dropping dead cues."""
    shifted: list[dict] = []
    for cue in cues:
        start = cue["start"] + delta_ms
        end = cue["end"] + delta_ms
        if end <= 0:
            continue
        if start < 0:
            start = 0
        shifted.append({
            "start": start,
            "end": end,
            "settings": cue["settings"],
            "lines": list(cue["lines"]),
        })
    return shifted


def write_srt(cues: list) -> str:
    """Render cues back to SRT text with sequential numbering."""
    out: list[str] = []
    for n, cue in enumerate(cues, start=1):
        out.append(str(n))
        out.append(
            f"{format_timestamp(cue['start'])} --> {format_timestamp(cue['end'])}{cue['settings']}"
        )
        out.extend(cue["lines"])
        out.append("")
    return "\n".join(out)


