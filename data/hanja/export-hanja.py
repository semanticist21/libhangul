#!/usr/bin/env python3
"""Export the extended dictionary in libhangul's native text format."""

from pathlib import Path
import re
import sys


folder = Path(__file__).resolve().parent
wiki = {}
revision_url = re.compile(
    r"https://(?:(?:ko|en|ja|zh|fr)\.wiktionary\.org|ko\.wikisource\.org)"
    r"/w/index\.php\?oldid=[0-9]+"
)
for line in (folder / "wiki-glosses.tsv").read_text(encoding="utf-8").splitlines():
    if not line or line.startswith("#"):
        continue
    reading, hanja, gloss, source_url = line.split("\t")
    key = (reading, hanja)
    if (
        key in wiki
        or len(reading) != 1
        or not "가" <= reading <= "힣"
        or len(hanja) != 1
        or not gloss.strip()
        or any(mark in gloss for mark in ":|")
        or not revision_url.fullmatch(source_url)
    ):
        raise ValueError(f"Invalid gloss record: {line}")
    wiki[key] = (gloss, source_url)

notices = [
    "# Additional Korean glosses adapted from Wiktionary and Wikisource contributors.\n",
    "# Extracted and normalized from the explicit Korean gloss and reading fields.\n",
    "# Wiki glosses are licensed under CC BY-SA 4.0.\n",
    "# https://creativecommons.org/licenses/by-sa/4.0/\n",
]
rows = []
matched = set()
for line in (folder / "hanja.txt").read_text(encoding="utf-8").splitlines(keepends=True):
    if line.strip() and not line.startswith("#"):
        reading, hanja, existing = line.removesuffix("\n").split(":", 2)
        key = (reading, hanja)
        if key in wiki:
            matched.add(key)
            gloss, source_url = wiki[key]
            if existing:
                gloss += f", {existing}"
            line = f"{reading}:{hanja}:{gloss}\n"
            if len(line.encode("utf-8")) > 511:
                raise ValueError(f"Gloss row exceeds libhangul's buffer: {key}")
            notices.append(f"# {reading}:{hanja} {source_url}\n")
    rows.append(line)

if wiki.keys() - matched:
    raise ValueError(f"Glosses lack dictionary candidates: {sorted(wiki.keys() - matched)}")
sys.stdout.buffer.write("".join(notices + rows).encode("utf-8"))
