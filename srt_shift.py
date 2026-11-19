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


