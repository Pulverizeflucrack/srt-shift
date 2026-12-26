# srt-shift

Reads a SubRip (`.srt`) subtitle file, adds or subtracts a fixed millisecond offset from every cue's start and end time, and writes the renumbered, re-timed cues out as SRT. Useful when subtitles are consistently early or late relative to the audio and need a uniform correction.

Requires Python 3.12; no third-party packages.

Create `sample.srt`:

```
1
00:00:01,000 --> 00:00:02,500
First line
```

Shift every cue one and a half seconds later:

```
python srt_shift.py --input sample.srt --offset +1.5s
```

```
1
00:00:02,500 --> 00:00:04,000
First line

```

Output goes to stdout by default. Use `--output FILE` to write elsewhere, or `--in-place` to replace the input atomically (mutually exclusive).

## Offsets

`--offset` accepts a signed value in `ms`, `s`, `m`, or `h` (e.g. `-1.25s`, `+300ms`, `90s`, `-1m`). A bare number is milliseconds. Positive values move cues later; negative values move them earlier. Fractional values are rounded to the nearest millisecond.

## Clamping and dropping

When shifting earlier, a cue whose start would fall below zero is clamped to `00:00:00,000`; its end time keeps the same relative span. Cues whose end falls at or before zero are dropped, and the surviving cues are renumbered sequentially.

## Format and limits

- Each cue block is an index line, a `HH:MM:SS,mmm --> HH:MM:SS,mmm` timing line, and one or more text lines, separated by blank lines.
- Trailing positioning fields after the end timestamp are preserved verbatim.
- Input is read as UTF-8 (`utf-8-sig`, so a leading BOM is stripped); CRLF and CR line endings are normalized to `\n`.
- Hours are not capped at 99; `100:00:00,000` is valid output.
- Malformed cues (missing timing line, non-numeric index, invalid timestamp, or end before start) stop the run with an error on stderr and a non-zero exit code.
- `--in-place` writes through a temporary file in the same directory and replaces the original with `os.replace`.

<!-- checked: 2026-12-26 -->
