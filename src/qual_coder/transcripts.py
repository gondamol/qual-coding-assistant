"""Transcripts and codebook: load, segment into participant turns, scrub.

Transcript format (plain text, as typed from an audio recording):

    # id: FGD-01
    # type: FGD, adolescent mothers 15-19
    # attendance: Kerubo, Achieng, Mercy        <- names used only to scrub them
    MOD: What stops you from going to the clinic?
    P1: Nauli ni mingi, na hakuna wa kumwangalia mtoto.
    P2: ...

Each participant turn is one segment. The moderator question before it is kept as context.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .pii import scrub, vocabulary_of

TURN = re.compile(r"^(MOD|INT|P\d+|R\d*|KI)\s*:\s*(.+)$")


@dataclass
class Code:
    id: str
    label: str
    definition: str
    use_when: str
    not_when: str
    keywords: list[str]


@dataclass
class Codebook:
    name: str
    codes: list[Code]

    @property
    def ids(self) -> list[str]:
        return [c.id for c in self.codes]

    def as_text(self) -> str:
        return "\n".join(
            f"- {c.id} ({c.label}): {c.definition} Use when: {c.use_when} Not when: {c.not_when}"
            for c in self.codes
        )


def load_codebook(path: Path) -> Codebook:
    raw = yaml.safe_load(path.read_text())
    return Codebook(raw["name"], [Code(**c) for c in raw["codes"]])


@dataclass
class Segment:
    id: str
    transcript_id: str
    speaker: str
    question: str
    text: str  # scrubbed: the only text any model sees
    scrubbed_items: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Transcript:
    id: str
    meta: dict
    segments: list[Segment]


def parse(text: str, fallback_id: str = "T", vocabulary: set[str] | None = None) -> Transcript:
    meta: dict = {}
    segments: list[Segment] = []
    question = ""
    lines = text.splitlines()
    for line in lines:
        if line.startswith("#") and ":" in line:
            k, v = line[1:].split(":", 1)
            meta[k.strip().lower()] = v.strip()
    tid = meta.get("id", fallback_id)
    roster = [n.strip() for n in meta.get("attendance", "").split(",") if n.strip()]
    n = 0
    for line in lines:
        m = TURN.match(line.strip())
        if not m:
            continue
        speaker, said = m.group(1), m.group(2).strip()
        clean = scrub(said, roster, vocabulary if vocabulary is not None else vocabulary_of([text]))
        if speaker in ("MOD", "INT"):
            question = clean.text
            continue
        n += 1
        segments.append(Segment(f"{tid}-{n:02d}", tid, speaker, question, clean.text, clean.found))
    return Transcript(tid, meta, segments)


def load_transcripts(folder: Path) -> list[Transcript]:
    """All transcripts of a study are scrubbed with the study's shared lowercase vocabulary."""
    texts = {p: p.read_text() for p in sorted(folder.glob("*.txt"))}
    vocab = vocabulary_of(list(texts.values()))
    return [parse(t, p.stem, vocab) for p, t in texts.items()]
