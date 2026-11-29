#!/usr/bin/env python3
"""Export the extended dictionary in libhangul's native text format."""

from pathlib import Path
import re
import sys


folder = Path(__file__).resolve().parent
sources = (
    (
        "wiki-glosses.tsv",
        re.compile(
            r"https://(?:(?:ko|en|ja|zh|fr)\.wiktionary\.org|ko\.wikisource\.org)"
            r"/w/index\.php\?oldid=[0-9]+"
        ),
    ),
    (
        "nikl-glosses.tsv",
        re.compile(r"https://opendict\.korean\.go\.kr/dictionary/view\?sense_no=[0-9]+"),
    ),
    (
        "cedict-glosses.tsv",
        re.compile(r"https://www\.mdbg\.net/chinese/dictionary\?page=cedict"),
    ),
    (
        "reference-glosses.tsv",
        re.compile(
            r"https://(?:www\.edrdg\.org/pub/Nihongo/kanjidic2\.xml\.gz"
            r"|github\.com/shikeda/HDIC/blob/7ea5874c2cf7a8e11b7d3e2f76f3d5d24fb6f752/"
            r"(?:SYP|YYP|KTB|YQF|KRM_definitions|TSJ_definitions)\.tsv\#L[0-9]+)"
        ),
    ),
)
glosses = {}
for filename, allowed_url in sources:
    for line in (folder / filename).read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        reading, hanja, gloss, source_url = line.split("\t")
        key = (reading, hanja)
        if (
            key in glosses
            or len(reading) != 1
            or not "가" <= reading <= "힣"
            or len(hanja) != 1
            or not gloss.strip()
            or any(mark in gloss for mark in ":|")
            or not allowed_url.fullmatch(source_url)
        ):
            raise ValueError(f"Invalid gloss record in {filename}: {line}")
        glosses[key] = (gloss, source_url, filename)

notices = [
    "# Additional Korean glosses adapted from Wiktionary and Wikisource contributors.\n",
    "# Extracted from gloss fields or translated from the cited sense.\n",
    "# Wiki glosses are licensed under CC BY-SA 4.0.\n",
    "# https://creativecommons.org/licenses/by-sa/4.0/\n",
    "# Additional Korean glosses adapted from the National Institute of Korean Language (국립국어원), 우리말샘.\n",
    "# Shortened from the definitions at the cited entry URLs.\n",
    "# NIKL glosses are licensed under CC BY-SA 2.0 KR.\n",
    "# https://creativecommons.org/licenses/by-sa/2.0/kr/\n",
    "# Additional definitions and variant links from CC-CEDICT contributors, published by MDBG.\n",
    "# Referenced work: CEDICT, Copyright (C) 1997, 1998 Paul Andrew Denisowski.\n",
    "# CC-CEDICT glosses are licensed under CC BY-SA 4.0.\n",
    "# https://www.mdbg.net/chinese/dictionary?page=cedict\n",
]
notices.extend(
    line for line in (folder / "reference-glosses.tsv").read_text(encoding="utf-8").splitlines(keepends=True)
    if line.startswith("#")
)
rows = []
matched = set()
for line in (folder / "hanja.txt").read_text(encoding="utf-8").splitlines(keepends=True):
    if line.strip() and not line.startswith("#"):
        reading, hanja, existing = line.removesuffix("\n").split(":", 2)
        key = (reading, hanja)
        if key in glosses:
            matched.add(key)
            gloss, source_url, filename = glosses[key]
            if existing:
                if filename != "wiki-glosses.tsv":
                    raise ValueError(f"{filename} gloss has an existing definition: {key}")
                gloss += f", {existing}"
            line = f"{reading}:{hanja}:{gloss}\n"
            if len(line.encode("utf-8")) > 511:
                raise ValueError(f"Gloss row exceeds libhangul's buffer: {key}")
            notices.append(f"# {reading}:{hanja} {source_url}\n")
    rows.append(line)

if glosses.keys() - matched:
    raise ValueError(f"Glosses lack dictionary candidates: {sorted(glosses.keys() - matched)}")
sys.stdout.buffer.write("".join(notices + rows).encode("utf-8"))
