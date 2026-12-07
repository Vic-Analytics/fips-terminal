"""Small helpers shared by the Stage 2 prep scripts.

write_log_block() keeps output/cleaning_log.md tidy when a script is re-run:
each script owns one block between two marker lines and rewrites only that
block, so running a script twice never duplicates its log lines.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # the project folder
LOG = ROOT / "output" / "cleaning_log.md"


def write_log_block(name, lines):
    """Replace this script's block in the cleaning log with `lines` (one line per step)."""
    start, end = f"<!-- {name} start -->", f"<!-- {name} end -->"
    text = LOG.read_text(encoding="utf-8") if LOG.exists() else "# Cleaning log\n"
    block = "\n".join([start] + lines + [end])
    if start in text and end in text:
        before = text.split(start)[0]
        after = text.split(end)[1]
        text = before + block + after
    else:
        text = text.rstrip("\n") + "\n\n" + block + "\n"
    LOG.write_text(text, encoding="utf-8")


def examples(series, n=3):
    """Up to n example values, as a plain list, for the unmatched-row reports."""
    return series.head(n).tolist()
