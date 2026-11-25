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


